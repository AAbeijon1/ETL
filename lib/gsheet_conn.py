import os
import json
import time
import pandas as pd
import requests
import gspread
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials as OAuth2Credentials
from google.auth.transport.requests import Request
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from lib.gsheet_excel import (
    discover_hojas_from_excel,
    get_columns_from_excel,
    fetch_dataframe_from_excel,
)

_token = {'credentials': None, 'client': None, 'access_token': None}
SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
CREDS_PATH = 'conf/credentials.json'
SA_PATH = os.getenv('GSHEET_SA_PATH') or 'conf/service_account.json'


def _load_creds_data():
    if not os.path.exists(CREDS_PATH):
        return None
    with open(CREDS_PATH, 'r') as f:
        return json.load(f)


def _save_creds_data(data):
    with open(CREDS_PATH, 'w') as f:
        json.dump(data, f, indent=2)


def _make_oauth_creds(creds_data):
    return OAuth2Credentials(
        token=creds_data.get('access_token'),
        refresh_token=creds_data.get('refresh_token'),
        client_id=creds_data.get('client_id'),
        client_secret=creds_data.get('client_secret'),
        token_uri=creds_data.get('token_uri'),
        scopes=SCOPES
    )


def _refresh_oauth():
    data = _load_creds_data()
    if not data:
        return None
    creds = _make_oauth_creds(data)
    if creds.expired:
        print('[INFO] Token expirado, refrescando...')
        creds.refresh(Request())
        data['access_token'] = creds.token
        data['refresh_token'] = creds.refresh_token
        _save_creds_data(data)
        print('[OK] Token refrescado')
    _token['access_token'] = creds.token
    _token['client'] = gspread.authorize(creds)
    return creds


def get_access_token():
    if os.path.exists(SA_PATH):
        max_retries = 3
        for attempt in range(max_retries):
            try:
                sa_creds = ServiceAccountCredentials.from_service_account_file(SA_PATH, scopes=SCOPES)
                sa_creds.refresh(Request())
                _token['access_token'] = sa_creds.token
                _token['client'] = gspread.authorize(sa_creds)
                return sa_creds.token
            except Exception as e:
                if attempt < max_retries - 1:
                    delay = 5 * (2 ** attempt)
                    print(f"[WARN] Service-account credentials: {e} — reintentando en {delay}s (intento {attempt+2}/{max_retries})")
                    time.sleep(delay)
                else:
                    print(f"[ERROR] Service-account credentials: {e}")
    creds = _refresh_oauth()
    return creds.token if creds else None


def _do_request_with_retry(url, headers, params=None, method='GET', max_retries=2):
    for attempt in range(max_retries):
        resp = requests.get(url, headers=headers, params=params) if method == 'GET' else requests.post(url, headers=headers, params=params)
        if resp.status_code == 401 and attempt < max_retries - 1:
            print(f"    - [WARN] 401 recibido, refrescando token y reintentando...")
            get_access_token()
            headers['Authorization'] = f"Bearer {_token['access_token']}"
            continue
        return resp
    return resp


def download_excel_from_drive(document_id, local_path=None, use_cache=True):
    access_token = get_access_token()
    if not access_token:
        return False
    if local_path is None:
        local_path = f'cache/excel/{document_id}.xlsx'
    if use_cache and os.path.exists(local_path):
        try:
            resp = requests.get(
                f'https://www.googleapis.com/drive/v3/files/{document_id}?fields=modifiedTime&supportsAllDrives=true',
                headers={'Authorization': f'Bearer {access_token}'}
            )
            if resp.status_code == 200:
                remote_mod = resp.json().get('modifiedTime', '')
                # Obtenemos mtime y redondeamos a milisegundos para evitar discrepancias de precisión
                mtime = os.path.getmtime(local_path)
                local_mod = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
                
                # Si el remoto es estrictamente mayor que el local, procedemos a descargar
                if remote_mod <= local_mod:
                    return True
                else:
                    print(f"    - [CACHE] Archivo desactualizado ({remote_mod} > {local_mod}). Descargando...")
        except Exception as e:
            print(f"    - [CACHE] Error verificando cache: {e}")
            pass
    try:
        resp = requests.get(
            f'https://www.googleapis.com/drive/v3/files/{document_id}?alt=media&supportsAllDrives=true',
            headers={'Authorization': f'Bearer {access_token}'}, stream=True
        )
        if resp.status_code != 200:
            print(f"[ERROR] Download: {resp.status_code}")
            return False
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        with open(local_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        return True
    except Exception as e:
        print(f"[ERROR] Download: {e}")
        return False


def discover_all_hojas_from_spreadsheet(document_id):
    access_token = get_access_token()
    if not access_token:
        return []
    headers = {'Authorization': f'Bearer {access_token}'}
    try:
        resp = _do_request_with_retry(
            f'https://www.googleapis.com/drive/v3/files/{document_id}',
            headers, params={'supportsAllDrives': 'true', 'fields': 'name,mimeType'}
        )
        if resp.status_code != 200:
            print(f"[ERROR] Discover: {resp.status_code}")
            return []
        
        data = resp.json()
        mime = data.get('mimeType', '')
        
        if mime == 'application/vnd.google-apps.folder':
            print(f"    - [DRIVE] Carpeta detectada, buscando archivos internos...")
            files_resp = _do_request_with_retry(
                f'https://www.googleapis.com/drive/v3/files',
                headers, params={
                    'q': f"'{document_id}' in parents and trashed = false and (mimeType = 'application/vnd.google-apps.spreadsheet' or mimeType = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')",
                    'supportsAllDrives': 'true',
                    'includeItemsFromAllDrives': 'true',
                    'fields': 'files(id, name, mimeType)'
                }
            )
            if files_resp.status_code != 200:
                print(f"[ERROR] List folder: {files_resp.status_code}")
                return []
            
            all_hojas = []
            for f in files_resp.json().get('files', []):
                all_hojas.extend(discover_all_hojas_from_spreadsheet(f['id']))
            return all_hojas

        if mime == 'application/vnd.google-apps.spreadsheet':
            return [{'document_id': document_id, 'tabla': ws.get('properties', {}).get('title'), 'hoja': ws.get('properties', {}).get('title')} for ws in _discover_gsheet_hojas(document_id, headers)]
        
        if mime == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' or mime == 'application/vnd.ms-excel':
            local_path = f'cache/excel/{document_id}.xlsx' if mime.endswith('sheet') else f'cache/excel/{document_id}.xls'
            if not os.path.exists(local_path):
                print(f"    - Descargando Excel desde Drive...")
                if not download_excel_from_drive(document_id, local_path):
                    return []
            hojas = discover_hojas_from_excel(local_path)
            return [{'document_id': document_id, 'tabla': h, 'hoja': h, 'local_path': local_path} for h in hojas]
        
        if mime == 'text/csv':
            # Para CSV, lo tratamos como una sola hoja con el nombre del archivo o "data"
            return [{'document_id': document_id, 'tabla': data.get('name', 'csv_data'), 'hoja': 'csv_data'}]
        
        return []
    except Exception as e:
        print(f"[ERROR] Discover: {e}")
        return []


def _discover_gsheet_hojas(document_id, headers):
    url = f'https://sheets.googleapis.com/v4/spreadsheets/{document_id}?fields=sheets(properties(title))'
    resp = requests.get(url, headers=headers)
    return resp.json().get('sheets', []) if resp.status_code == 200 else []


def _get_sheet_data(document_id, hoja_nombre, mode, use_cache=True):
    access_token = get_access_token()
    if not access_token:
        return None if mode == 'data' else set()
    headers = {'Authorization': f'Bearer {access_token}'}
    for attempt in range(2):
        resp = requests.get(
            f'https://www.googleapis.com/drive/v3/files/{document_id}',
            headers=headers, params={'supportsAllDrives': 'true', 'fields': 'mimeType'}
        )
        if resp.status_code == 200:
            mime = resp.json().get('mimeType')
            if mime in ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/vnd.ms-excel']:
                local_path = f'cache/excel/{document_id}.xlsx' if mime.endswith('sheet') else f'cache/excel/{document_id}.xls'
                download_excel_from_drive(document_id, local_path, use_cache=use_cache)
                return get_columns_from_excel(local_path, hoja_nombre) if mode == 'cols' else fetch_dataframe_from_excel(local_path, hoja_nombre)
            
            if mime == 'text/csv':
                resp_csv = requests.get(
                    f'https://www.googleapis.com/drive/v3/files/{document_id}?alt=media&supportsAllDrives=true',
                    headers=headers
                )
                if resp_csv.status_code == 200:
                    import io
                    # Intentamos detectar delimitador común en finanzas (punto y coma o coma)
                    content = resp_csv.text
                    sep = ';' if content.count(';') > content.count(',') else ','
                    df = pd.read_csv(io.StringIO(content), sep=sep)
                    if mode == 'cols':
                        return set(str(c) for c in df.columns)
                    return df
                return set() if mode == 'cols' else None

        range_encoded = hoja_nombre.replace("'", "''")
        url = f"https://sheets.googleapis.com/v4/spreadsheets/{document_id}/values/'{range_encoded}'{'!1:1' if mode == 'cols' else ''}"
        resp = requests.get(url, headers=headers, params={'fields': 'values'} if mode == 'cols' else None)
        if resp.status_code == 401 and attempt < 1:
            print(f"    - [WARN] 401, refrescando token...")
            get_access_token()
            headers['Authorization'] = f"Bearer {_token['access_token']}"
            continue
        if resp.status_code != 200:
            return set() if mode == 'cols' else None
        values = resp.json().get('values', [])
        if not values:
            return set() if mode == 'cols' else pd.DataFrame()
        if mode == 'cols':
            return set(str(c).strip() for c in values[0] if str(c).strip())
        headers_list, rows = values[0], values[1:]
        max_cols = max(len(headers_list), max((len(r) for r in rows), default=0))
        headers_list = headers_list[:max_cols]
        rows = [r[:max_cols] + [''] * (max_cols - len(r)) for r in rows]
        df = pd.DataFrame(rows, columns=headers_list)
        return df.loc[:, df.columns.astype(str).str.strip() != '']
    return set() if mode == 'cols' else None


def get_columns_direct(document_id, hoja_nombre, use_cache=True):
    return _get_sheet_data(document_id, hoja_nombre, 'cols', use_cache=use_cache)


def fetch_sheet_dataframe_direct(document_id, hoja_nombre, use_cache=True):
    return _get_sheet_data(document_id, hoja_nombre, 'data', use_cache=use_cache)


def _load_gsheets_config():
    path = 'conf/gsheets.json'
    if not os.path.exists(path):
        return []
    with open(path, 'r') as f:
        return json.load(f).get('sheets', [])


def get_all_sheets_from_config():
    return _load_gsheets_config()


def get_sheet_config(query_name):
    for sheet in _load_gsheets_config():
        if sheet.get('tabla') == query_name:
            return sheet
    return None
