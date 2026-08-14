import json
import time
import pandas as pd
import requests
from lib.gsheet_conn import get_access_token
from lib.etl_logger import log_info


def upload_dataframe_to_gsheet(df, folder_id, spreadsheet_name):
    try:
        log_info(f"[GSHEET EXPORT] Preparando Google Sheet '{spreadsheet_name}'...")

        access_token = get_access_token()
        if not access_token:
            log_info("[ERROR] No se pudo obtener el token de acceso.")
            return False

        headers = {"Authorization": f"Bearer {access_token}"}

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
        spreadsheet_id = files[0]['id'] if files else None

        if not spreadsheet_id:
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
            result = _write_dataframe_to_sheet(df, spreadsheet_id, access_token, spreadsheet_name)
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


def _write_dataframe_to_sheet(df, spreadsheet_id, access_token, spreadsheet_name):
    try:
        from decimal import Decimal

        def convert_value(v):
            if isinstance(v, Decimal):
                return float(v)
            return v

        def convert_row(row):
            return [convert_value(v) for v in row]

        header = [list(df.columns)]
        rows = [convert_row(row) for row in df.fillna('').values.tolist()]
        values = header + rows

        rows_count = len(values)
        cols_count = len(df.columns)

        range_end_col = _col_number_to_letter(cols_count)
        range_name = f"A1:{range_end_col}{rows_count}"

        url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{range_name}"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        body = {
            "values": values,
            "majorDimension": "ROWS"
        }

        params = {"valueInputOption": "RAW"}

        resp = requests.put(url, headers=headers, params=params, json=body)

        if resp.status_code == 200:
            get_props_url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}?fields=sheets.properties"
            get_resp = requests.get(get_props_url, headers=headers)
            if get_resp.status_code == 200:
                sheets = get_resp.json().get('sheets', [])
                if sheets:
                    sheet_props = sheets[0]['properties']
                    sheet_id = sheet_props.get('sheetId', 0)
                    current_rows = sheet_props['gridProperties'].get('rowCount', 0)
                    if current_rows > rows_count:
                        batch_url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate"
                        batch_body = {
                            "requests": [{
                                "deleteDimension": {
                                    "range": {
                                        "sheetId": sheet_id,
                                        "dimension": "ROWS",
                                        "startIndex": rows_count,
                                        "endIndex": current_rows
                                    }
                                }
                            }]
                        }
                        del_resp = requests.post(batch_url, headers=headers, json=batch_body)
                        if del_resp.status_code not in [200, 204]:
                            log_info(f"[WARN] No se pudieron eliminar filas sobrantes: {del_resp.status_code}")

            log_info(f"[GSHEET EXPORT] OK: '{spreadsheet_name}' actualizado con {len(df)} filas.")
            _apply_currency_format(df, spreadsheet_id, access_token, cols_count)
            return True
        else:
            log_info(f"[ERROR] Error escribiendo datos: {resp.status_code} - {resp.text}")
            return False

    except Exception as e:
        log_info(f"[ERROR] Exception escribiendo hoja: {e}")
        import traceback
        traceback.print_exc()
        return False


def _apply_currency_format(df, spreadsheet_id, access_token, cols_count):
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
                            "sheetId": 0,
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