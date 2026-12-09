import json
import time
import pandas as pd
import requests
from urllib.parse import quote
from lib.gsheet_conn import get_access_token
from lib.etl_logger import log_info


def _lookup_pinned_spreadsheet(spreadsheet_id, headers):
    resp = requests.get(
        f"https://www.googleapis.com/drive/v3/files/{spreadsheet_id}",
        headers=headers,
        params={"fields": "id,name,mimeType", "supportsAllDrives": "true"},
    )
    if resp.status_code != 200:
        log_info(f"[ERROR] spreadsheet_id '{spreadsheet_id}' no se pudo leer ({resp.status_code}).")
        return None
    meta = resp.json()
    if meta.get("mimeType") != "application/vnd.google-apps.spreadsheet":
        log_info(f"[ERROR] spreadsheet_id '{spreadsheet_id}' no es un Google Sheet ({meta.get('mimeType')}).")
        return None
    return meta


def upload_dataframe_to_gsheet(df, folder_id, spreadsheet_name, sheet_name=None, chunk_size=10000, throttle_seconds=0,
                               spreadsheet_id=None, create_if_missing=True):
    """Escribe df en un Google Sheet.

    spreadsheet_id: si viene, el destino queda FIJADO y no se busca por nombre.
    create_if_missing: si es False (default del path export SAP) y el archivo no
    existe por nombre, falla con [ERROR] en vez de crear un duplicado silencioso.
    """
    try:
        log_info(f"[GSHEET EXPORT] Preparando Google Sheet '{spreadsheet_name}'...")

        access_token = get_access_token()
        if not access_token:
            log_info("[ERROR] No se pudo obtener el token de acceso.")
            return False

        headers = {"Authorization": f"Bearer {access_token}"}

        if spreadsheet_id:
            meta = _lookup_pinned_spreadsheet(spreadsheet_id, headers)
            if not meta:
                log_info(f"[ERROR] Export CANCELADO para '{spreadsheet_name}': no se escribe ni se crea nada.")
                return False
            log_info(
                f"[GSHEET EXPORT] Destino fijado por spreadsheet_id={spreadsheet_id} "
                f"('{meta.get('name')}')"
            )
        else:
            search_url = "https://www.googleapis.com/drive/v3/files"
            query = f"name = '{spreadsheet_name}' and '{folder_id}' in parents and mimeType = 'application/vnd.google-apps.spreadsheet' and trashed = false"
            params = {
                "q": query,
                "fields": "files(id, name)",
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true"
            }

            resp = requests.get(search_url, headers=headers, params=params)
            if resp.status_code != 200:
                log_info(f"[ERROR] Error buscando spreadsheet: {resp.status_code}")
                return False

            files = resp.json().get('files', [])
            if len(files) > 1:
                log_info(
                    f"[WARN] Hay {len(files)} spreadsheets llamados '{spreadsheet_name}' en la carpeta "
                    f"'{folder_id}': se usa {files[0]['id']} (ambiguedad; conviene pinear spreadsheet_id)"
                )
            spreadsheet_id = files[0]['id'] if files else None

        if not spreadsheet_id:
            if not create_if_missing:
                log_info(
                    f"[ERROR] No existe el spreadsheet '{spreadsheet_name}' en la carpeta '{folder_id}' "
                    f"y create_if_missing=False: NO se crea ninguno. Si alguien renombro el archivo en "
                    f"Drive, la busqueda por nombre ya no lo encuentra (ver MEMORIA 2026-12-09)."
                )
                return False
            log_info(f"[GSHEET EXPORT] Creando nuevo spreadsheet en folder '{folder_id}'...")
            metadata = {
                "name": spreadsheet_name,
                "parents": [folder_id],
                "mimeType": "application/vnd.google-apps.spreadsheet"
            }

            boundary = "-------314159265358979323846"
            headers["Content-Type"] = f"multipart/related; boundary={boundary}"

            body = (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata)}\r\n"
                f"--{boundary}--".encode('utf-8')
            )

            resp = requests.post(
                "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true",
                headers=headers, data=body
            )

            if resp.status_code not in [200, 201]:
                log_info(f"[ERROR] Error creando spreadsheet: {resp.status_code} - {resp.text}")
                return False

            spreadsheet_id = resp.json().get('id')
            log_info(f"[GSHEET EXPORT] Spreadsheet creado con ID: {spreadsheet_id}")

        max_attempts = 3
        for attempt in range(max_attempts):
            result = _write_dataframe_to_sheet(
                df, spreadsheet_id, access_token, spreadsheet_name,
                sheet_name=sheet_name, chunk_size=chunk_size, throttle_seconds=throttle_seconds
            )
            if result:
                return True
            if attempt < max_attempts - 1:
                wait = 5 * (2 ** attempt)
                log_info(f"[WARN] Reintentando en {wait}s (intento {attempt+2}/{max_attempts})...")
                time.sleep(wait)
        return False

    except Exception as e:
        log_info(f"[ERROR] Exception en upload_dataframe_to_gsheet: {e}")
        import traceback
        traceback.print_exc()
        return False


def _escape_sheet_name(sheet_name):
    return sheet_name.replace("'", "''")


def _list_sheets(spreadsheet_id, headers):
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}?fields=sheets.properties(sheetId,title,gridProperties)"
    resp = requests.get(url, headers=headers)
    if resp.status_code != 200:
        return []
    return resp.json().get('sheets', [])


def _ensure_tab(spreadsheet_id, sheet_name, headers):
    sheets = _list_sheets(spreadsheet_id, headers)
    for s in sheets:
        props = s['properties']
        if props.get('title') == sheet_name:
            return props
    if len(sheets) == 1 and sheets[0]['properties'].get('title') == 'Sheet1':
        props = sheets[0]['properties']
        batch_url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate"
        body = {"requests": [{
            "updateSheetProperties": {
                "properties": {"sheetId": props.get('sheetId'), "title": sheet_name},
                "fields": "title"
            }
        }]}
        resp = requests.post(batch_url, headers=headers, json=body)
        if resp.status_code in [200, 204]:
            props['title'] = sheet_name
            return props
    batch_url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate"
    body = {"requests": [{"addSheet": {"properties": {"title": sheet_name}}}]}
    resp = requests.post(batch_url, headers=headers, json=body)
    if resp.status_code == 200:
        return resp.json()['replies'][0]['addSheet']['properties']
    log_info(f"[GSHEET EXPORT] ERROR: no se pudo crear/renombrar pestaña '{sheet_name}' ({resp.status_code})")
    return None


def _write_dataframe_to_sheet(df, spreadsheet_id, access_token, spreadsheet_name, sheet_name=None, chunk_size=10000, throttle_seconds=0):
    try:
        from decimal import Decimal
        from datetime import datetime, date

        def convert_value(v):
            if isinstance(v, Decimal):
                return float(v)
            try:
                import numpy as np
                if isinstance(v, (np.integer, np.floating)):
                    return v.item()
                if isinstance(v, np.bool_):
                    return bool(v)
                if isinstance(v, np.ndarray):
                    return v.tolist()
            except ImportError:
                pass
            try:
                import pandas as pd
                if v is pd.NaT:
                    return ''
                if isinstance(v, (pd.Timestamp, pd.Timedelta)):
                    return str(v)
            except ImportError:
                pass
            if isinstance(v, (datetime, date)):
                return str(v)
            return v

        def convert_row(row):
            return [convert_value(v) for v in row]

        header = [list(df.columns)]
        rows = [convert_row(row) for row in df.fillna('').values.tolist()]
        values = header + rows

        cols_count = len(df.columns)

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        resolve = None
        if sheet_name:
            resolve = _ensure_tab(spreadsheet_id, sheet_name, headers)
            if not resolve:
                return False
        else:
            sheets = _list_sheets(spreadsheet_id, headers)
            if sheets:
                resolve = sheets[0]['properties']

        sheet_id = resolve.get('sheetId', 0) if resolve else 0
        sheet_ref = f"'{_escape_sheet_name(sheet_name)}'!" if sheet_name else ""

        base_url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}"
        params = {"valueInputOption": "RAW"}

        total_rows = len(values)
        total_cols = cols_count
        range_end_col = _col_number_to_letter(total_cols)

        grid_rows = resolve.get('gridProperties', {}).get('rowCount', 0)
        grid_cols = resolve.get('gridProperties', {}).get('columnCount', 0)

        target_total_cells = total_rows * total_cols
        if target_total_cells > 10_000_000:
            log_info(
                f"[ERROR] Export no realizado: {total_rows} filas x {total_cols} "
                f"columnas = {target_total_cells:,} celdas superan el límite de "
                f"10M celdas de Google Sheets."
            )
            return False

        if total_rows > grid_rows or total_cols > grid_cols:
            expand_url = f"{base_url}:batchUpdate"

            def _expand(row_count, col_count):
                payload = {
                    "requests": [{
                        "updateSheetProperties": {
                            "properties": {
                                "sheetId": sheet_id,
                                "gridProperties": {
                                    "rowCount": row_count,
                                    "columnCount": col_count
                                }
                            },
                            "fields": "gridProperties.rowCount,gridProperties.columnCount"
                        }
                    }]
                }
                resp = requests.post(expand_url, headers=headers, json=payload)
                if resp.status_code not in [200, 204]:
                    log_info(
                        f"[WARN] No se pudo expandir el grid a {row_count} filas x "
                        f"{col_count} cols: {resp.status_code} - {resp.text}"
                    )
                    return False
                return True

            if total_cols < grid_cols:
                if not _expand(grid_rows, total_cols):
                    return False
            if total_rows > grid_rows or total_cols > grid_cols:
                if not _expand(total_rows, total_cols):
                    return False

        header_written = False

        chunks = list(range(0, total_rows, chunk_size))
        for idx, start in enumerate(chunks):
            chunk = values[start:start + chunk_size]
            if not chunk:
                continue
            if not header_written:
                chunk_range = f"{sheet_ref}A1:{range_end_col}{len(chunk)}"
                header_written = True
            else:
                data_start = start + 1
                data_end = start + len(chunk)
                chunk_range = f"{sheet_ref}A{data_start}:{range_end_col}{data_end}"

            url = f"{base_url}/values/{quote(chunk_range, safe='')}"
            body = {"values": chunk, "majorDimension": "ROWS"}

            resp = None
            for attempt in range(6):
                resp = requests.put(url, headers=headers, params=params, json=body)
                if resp.status_code == 200:
                    break
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < 5:
                    wait = min(60, 2 ** attempt * 2)
                    log_info(f"[WARN] Sheets API {resp.status_code} en bloque ({chunk_range}); reintento en {wait}s ({attempt+2}/6)...")
                    time.sleep(wait)
                    continue
                break

            if resp is None or resp.status_code != 200:
                log_info(f"[ERROR] Error escribiendo bloque ({chunk_range}): {resp.status_code if resp else 'sin respuesta'} - {resp.text if resp else ''}")
                return False

            if throttle_seconds and idx < len(chunks) - 1:
                time.sleep(throttle_seconds)

        current_rows = resolve.get('gridProperties', {}).get('rowCount', 0)
        if current_rows > total_rows:
            batch_url = f"{base_url}:batchUpdate"
            batch_body = {
                "requests": [{
                    "deleteDimension": {
                        "range": {
                            "sheetId": sheet_id,
                            "dimension": "ROWS",
                            "startIndex": total_rows,
                            "endIndex": current_rows
                        }
                    }
                }]
            }
            del_resp = requests.post(batch_url, headers=headers, json=batch_body)
            if del_resp.status_code not in [200, 204]:
                log_info(f"[WARN] No se pudieron eliminar filas sobrantes: {del_resp.status_code}")

        log_info(f"[GSHEET EXPORT] OK: '{spreadsheet_name}'{'/' + sheet_name if sheet_name else ''} actualizado con {len(df)} filas.")
        _apply_currency_format(df, spreadsheet_id, access_token, cols_count, sheet_id)
        return True

    except Exception as e:
        log_info(f"[ERROR] Exception escribiendo hoja: {e}")
        import traceback
        traceback.print_exc()
        return False


def _apply_currency_format(df, spreadsheet_id, access_token, cols_count, sheet_id=0):
    try:
        currency_cols = [
            'Importe Cheques', 'Transferencias', 'Efectivo', 'Total Retenciones',
            'Límite de Crédito', 'Saldo de Cuenta', 'Valores en CA',
            'Crédito Utilizado', 'Excedente Sin Pendiente', 'Pendiente',
            'Excedente Con Pendiente'
        ]

        requests_list = []

        for i, col in enumerate(df.columns):
            if col in currency_cols:
                requests_list.append({
                    "repeatCell": {
                        "range": {
                            "sheetId": sheet_id,
                            "startRowIndex": 1,
                            "startColumnIndex": i,
                            "endColumnIndex": i + 1
                        },
                        "cell": {
                            "userEnteredFormat": {
                                "numberFormat": {
                                    "type": "CURRENCY",
                                    "pattern": "$,##0.00"
                                }
                            }
                        },
                        "fields": "userEnteredFormat.numberFormat"
                    }
                })

        if requests_list:
            url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate"
            headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
            body = {"requests": requests_list}
            resp = requests.post(url, headers=headers, json=body)
            if resp.status_code == 200:
                log_info(f"[GSHEET FORMAT] Formato de moneda aplicado a {len(requests_list)} columnas.")

    except Exception as e:
        log_info(f"[WARN] No se pudo aplicar formato de moneda: {e}")


def _col_number_to_letter(n):
    """Convierte número de columna a letra (1=A, 2=B, ..., 26=Z, 27=AA, ...)."""
    result = ""
    while n > 0:
        n -= 1
        result = chr(65 + (n % 26)) + result
        n //= 26
    return result