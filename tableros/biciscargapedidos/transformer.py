import json
import math
import os
import time
import unicodedata
from datetime import date, datetime
from decimal import Decimal
from urllib.parse import quote

import pandas as pd
import requests
import numpy as np

from lib.etl_logger import log_info
from lib.gsheet_conn import get_access_token

DATE_COLUMN = "FECHA DE LA OFERTA"
MAIN_SHEET = "DATA"
SHEETS_API = "https://sheets.googleapis.com/v4/spreadsheets"
DRIVE_API = "https://www.googleapis.com/drive/v3/files"
CHUNK_SIZE = 5000
THROTTLE_SECONDS = 1.2
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
RETRY_STATUS = (429, 500, 502, 503, 504)


def _normalize_header(value):
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.upper().split())


def _find_date_column(df):
    target = _normalize_header(DATE_COLUMN)
    for col in df.columns:
        if _normalize_header(col) == target:
            return col
    return None


def _is_missing(value):
    if value is None or value is pd.NaT:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _parse_dates(series):
    if series is None:
        return pd.Series(dtype="datetime64[ns]")
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")
    values = series.astype("string").str.strip()
    values = values.replace({"": None, "--": None, "NAT": None, "NONE": None})
    parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    iso_mask = values.str.match(r"^\d{4}-\d{1,2}-\d{1,2}", na=False)
    if iso_mask.any():
        parsed.loc[iso_mask] = pd.to_datetime(
            values.loc[iso_mask], errors="coerce", format="ISO8601"
        )
    other_mask = values.notna() & ~iso_mask
    if other_mask.any():
        parsed.loc[other_mask] = pd.to_datetime(
            values.loc[other_mask], errors="coerce", format="mixed", dayfirst=True
        )
    numeric = pd.to_numeric(values, errors="coerce")
    mask = parsed.isna() & numeric.notna()
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(
            numeric.loc[mask], unit="D", origin="1899-12-30", errors="coerce"
        )
    return parsed


def _group_by_month(df):
    col = _find_date_column(df)
    if col is None:
        return {}, 0
    parsed = _parse_dates(df[col])
    valid = parsed.notna()
    skipped = int((~valid).sum())
    if not valid.any():
        return {}, skipped
    work = df.loc[valid].copy()
    work["__MES__"] = parsed.loc[valid].dt.strftime("%Y-%m").values
    groups = {}
    for month in sorted(work["__MES__"].unique()):
        groups[month] = work.loc[work["__MES__"] == month].drop(columns="__MES__")
    return groups, skipped


def transform(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    col = _find_date_column(df)
    if col is None:
        log_info(f"[TRANSFORM] No se encontro la columna '{DATE_COLUMN}'")
        return df
    df = df.copy()
    parsed = _parse_dates(df[col])
    df[col] = parsed.dt.strftime("%Y-%m-%d").where(parsed.notna(), None)
    return df


def _read_export_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as handle:
            config = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None, None, None
    root_id = config.get("spreadsheet_id")
    for query in config.get("queries", []):
        if isinstance(query, dict) and query.get("querygsheet_sap"):
            return query.get("gsheet"), query.get("file_name"), query.get("spreadsheet_id") or root_id
    return None, None, root_id


def _escape_drive_name(value):
    return str(value).replace("\\", "\\\\").replace("'", "\\'")


def _escape_sheet_name(value):
    return str(value).replace("'", "''")


def _serialize_value(value):
    if _is_missing(value):
        return ""
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        number = float(value)
        return "" if math.isnan(number) else number
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, pd.Timestamp):
        if value.hour == 0 and value.minute == 0 and value.second == 0:
            return value.strftime("%Y-%m-%d")
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, datetime):
        if value.hour == 0 and value.minute == 0 and value.second == 0:
            return value.strftime("%Y-%m-%d")
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, float) and math.isnan(value):
        return ""
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _to_values(df):
    header = [[_serialize_value(col) for col in df.columns]]
    rows = [[_serialize_value(value) for value in row] for row in df.itertuples(index=False, name=None)]
    return header + rows


def _retry_wait(response, attempt):
    retry_after = response.headers.get("Retry-After") if response is not None else None
    suggested = 0
    if retry_after:
        try:
            suggested = int(float(retry_after))
        except (TypeError, ValueError):
            suggested = 0
    wait = min(60, max(2 ** attempt, suggested))
    if response is not None and response.status_code == 429:
        wait = max(wait, 30)
    return wait


def _request_with_retry(method, url, headers, **kwargs):
    response = None
    for attempt in range(6):
        try:
            response = requests.request(method, url, headers=headers, timeout=120, **kwargs)
        except requests.RequestException as exc:
            response = None
            if attempt == 5:
                raise exc
            wait = min(60, 2 ** attempt)
            log_info(f"[GSHEET MES] Error de red, reintento en {wait}s ({attempt + 2}/6): {exc}")
            time.sleep(wait)
            continue
        if response.status_code < 300:
            return response
        if response.status_code == 401 and attempt < 5:
            access_token = get_access_token()
            if access_token:
                headers["Authorization"] = f"Bearer {access_token}"
            wait = min(60, 2 ** attempt)
            log_info(f"[GSHEET MES] 401, refrescando token y reintentando en {wait}s ({attempt + 2}/6)...")
            time.sleep(wait)
            continue
        if response.status_code not in RETRY_STATUS or attempt == 5:
            return response
        wait = _retry_wait(response, attempt)
        log_info(
            f"[GSHEET MES] Sheets API {response.status_code}, reintento en {wait}s ({attempt + 2}/6)..."
        )
        time.sleep(wait)
    return response


def _headers():
    access_token = get_access_token()
    if not access_token:
        raise RuntimeError("No se pudo obtener el token de Google Sheets")
    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }


def _resolve_spreadsheet_id(folder_id, spreadsheet_name, headers, spreadsheet_id=None):
    if spreadsheet_id:
        response = _request_with_retry(
            "GET",
            f"{DRIVE_API}/{spreadsheet_id}",
            headers,
            params={"fields": "id,name,mimeType", "supportsAllDrives": "true"},
        )
        if response.status_code != 200:
            log_info(f"[GSHEET MES] spreadsheet_id '{spreadsheet_id}' no se pudo leer ({response.status_code})")
            return None
        if response.json().get("mimeType") != "application/vnd.google-apps.spreadsheet":
            log_info(f"[GSHEET MES] spreadsheet_id '{spreadsheet_id}' no es un Google Sheet")
            return None
        return response.json().get("id")
    conditions = [
        f"name = '{_escape_drive_name(spreadsheet_name)}'",
        "mimeType = 'application/vnd.google-apps.spreadsheet'",
        "trashed = false",
    ]
    if folder_id:
        conditions.insert(1, f"'{folder_id}' in parents")
    response = _request_with_retry(
        "GET",
        DRIVE_API,
        headers,
        params={
            "q": " and ".join(conditions),
            "fields": "files(id, name)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        },
    )
    if response.status_code != 200:
        log_info(f"[GSHEET MES] Error buscando spreadsheet: {response.status_code} - {response.text}")
        return None
    files = response.json().get("files", [])
    return files[0]["id"] if files else None


def _get_sheets(spreadsheet_id, headers):
    response = _request_with_retry(
        "GET",
        f"{SHEETS_API}/{spreadsheet_id}",
        headers,
        params={"fields": "sheets.properties(sheetId,title,index,gridProperties)"},
    )
    if response.status_code != 200:
        log_info(f"[GSHEET MES] Error leyendo pestañas: {response.status_code} - {response.text}")
        return []
    return [sheet.get("properties", {}) for sheet in response.json().get("sheets", [])]


def _batch_update(spreadsheet_id, headers, requests_list):
    if not requests_list:
        return None
    return _request_with_retry(
        "POST",
        f"{SHEETS_API}/{spreadsheet_id}:batchUpdate",
        headers,
        json={"requests": requests_list},
    )


def _ensure_main_sheet(spreadsheet_id, sheets, headers):
    data_sheet = next((sheet for sheet in sheets if sheet.get("title") == MAIN_SHEET), None)
    if data_sheet is not None:
        if data_sheet.get("index", 0) != 0:
            _batch_update(
                spreadsheet_id,
                headers,
                [{
                    "updateSheetProperties": {
                        "properties": {"sheetId": data_sheet.get("sheetId"), "index": 0},
                        "fields": "index",
                    }
                }],
            )
        return
    legacy = next(
        (
            sheet
            for sheet in sheets
            if str(sheet.get("title", "")).strip().lower() in ("sheet1", "hoja 1", "hoja1")
        ),
        None,
    )
    if legacy is not None:
        _batch_update(
            spreadsheet_id,
            headers,
            [{
                "updateSheetProperties": {
                    "properties": {
                        "sheetId": legacy.get("sheetId"),
                        "title": MAIN_SHEET,
                        "index": 0,
                    },
                    "fields": "title,index",
                }
            }],
        )
        return
    _batch_update(
        spreadsheet_id,
        headers,
        [{"addSheet": {"properties": {"title": MAIN_SHEET, "index": 0}}}],
    )


def _ensure_columns(values, column_count):
    if not values:
        return
    for row in values:
        if len(row) < column_count:
            row.extend([""] * (column_count - len(row)))


def _write_month(spreadsheet_id, sheet_name, values, headers, clear_tail_rows=0):
    if not values:
        return True
    column_count = max(len(row) for row in values)
    _ensure_columns(values, column_count)
    range_end = _column_letter(column_count)
    base_url = f"{SHEETS_API}/{spreadsheet_id}"
    sheet_ref = f"'{_escape_sheet_name(sheet_name)}'!"
    chunks = list(range(0, len(values), CHUNK_SIZE))
    for index, start in enumerate(chunks):
        chunk = values[start:start + CHUNK_SIZE]
        start_row = start + 1
        end_row = start + len(chunk)
        chunk_range = f"{sheet_ref}A{start_row}:{range_end}{end_row}"
        response = _request_with_retry(
            "PUT",
            f"{base_url}/values/{quote(chunk_range, safe='')}",
            headers,
            params={"valueInputOption": "RAW"},
            json={"values": chunk, "majorDimension": "ROWS"},
        )
        if response.status_code != 200:
            log_info(
                f"[GSHEET MES] Error escribiendo '{sheet_name}' ({chunk_range}): "
                f"{response.status_code} - {response.text}"
            )
            return False
        if THROTTLE_SECONDS and index < len(chunks) - 1:
            time.sleep(THROTTLE_SECONDS)
    if clear_tail_rows and clear_tail_rows > len(values):
        tail_range = f"{sheet_ref}A{len(values) + 1}:ZZ{clear_tail_rows}"
        response = _request_with_retry(
            "POST",
            f"{base_url}/values/{quote(tail_range, safe='')}:clear",
            headers,
            json={},
        )
        if response.status_code not in (200, 204):
            log_info(
                f"[GSHEET MES] No se pudieron limpiar filas sobrantes de '{sheet_name}' "
                f"({response.status_code})"
            )
            return False
    return True


def _column_letter(number):
    result = ""
    while number > 0:
        number -= 1
        result = chr(65 + (number % 26)) + result
        number //= 26
    return result


def post_export_sheets(df, folder_id=None, spreadsheet_name=None, query_config=None):
    if df is None or df.empty:
        return True
    spreadsheet_id = None
    if isinstance(query_config, dict):
        spreadsheet_id = query_config.get("spreadsheet_id")
    if not folder_id or not spreadsheet_name or not spreadsheet_id:
        config_folder, config_name, config_id = _read_export_config()
        folder_id = folder_id or config_folder
        spreadsheet_name = spreadsheet_name or config_name
        spreadsheet_id = spreadsheet_id or config_id
    if not spreadsheet_name:
        log_info("[GSHEET MES] Sin nombre de spreadsheet para particionar por mes")
        return False
    groups, skipped = _group_by_month(df)
    if skipped:
        log_info(f"[GSHEET MES] {skipped} filas sin fecha valida omitidas de las pestañas mensuales")
    if not groups:
        log_info(f"[GSHEET MES] Sin meses validos en '{DATE_COLUMN}'; no se crean pestañas mensuales")
        return True
    column_count = len(df.columns)
    estimated_cells = (len(df) + 1) * column_count
    estimated_cells += sum((len(group) + 1) * column_count for group in groups.values())
    if estimated_cells > 10_000_000:
        log_info(
            f"[GSHEET MES] Export mensual cancelado: {estimated_cells:,} celdas "
            f"superan el limite de 10M de Google Sheets"
        )
        return False
    try:
        headers = _headers()
    except RuntimeError as exc:
        log_info(f"[ERROR] {exc}")
        return False
    spreadsheet_id = _resolve_spreadsheet_id(folder_id, spreadsheet_name, headers, spreadsheet_id)
    if not spreadsheet_id:
        log_info(f"[GSHEET MES] No se encontro el spreadsheet '{spreadsheet_name}'")
        return False
    sheets = _get_sheets(spreadsheet_id, headers)
    _ensure_main_sheet(spreadsheet_id, sheets, headers)
    sheets = _get_sheets(spreadsheet_id, headers)
    existing = {sheet.get("title"): sheet for sheet in sheets if sheet.get("title") != MAIN_SHEET}
    months = sorted(groups)
    pre_existing = set(existing)
    missing = [month for month in months if month not in existing]
    for attempt in range(3):
        if not missing:
            break
        response = _batch_update(
            spreadsheet_id,
            headers,
            [{"addSheet": {"properties": {"title": month}}} for month in missing],
        )
        if response is not None and response.status_code == 200:
            for reply in response.json().get("replies", []):
                properties = reply.get("addSheet", {}).get("properties", {})
                if properties.get("title"):
                    existing[properties["title"]] = properties
            missing = [month for month in months if month not in existing]
            continue
        sheets = _get_sheets(spreadsheet_id, headers)
        existing.update(
            {
                sheet.get("title"): sheet
                for sheet in sheets
                if sheet.get("title") and sheet.get("title") != MAIN_SHEET
            }
        )
        missing = [month for month in months if month not in existing]
        if missing and response is not None and response.status_code not in (400, 409):
            log_info(
                f"[GSHEET MES] No se pudieron crear pestañas mensuales: {response.status_code}"
            )
            return False
        if missing and attempt == 2:
            status = response.status_code if response is not None else "sin respuesta"
            log_info(f"[GSHEET MES] No se pudieron crear pestañas mensuales: {status}")
            return False
    if missing:
        log_info(f"[GSHEET MES] Quedaron {len(missing)} pestañas mensuales sin crear")
        return False
    expansions = []
    for month in months:
        properties = existing.get(month, {})
        grid = properties.get("gridProperties", {})
        required_rows = len(groups[month]) + 1
        required_cols = len(df.columns)
        row_count = max(required_rows, grid.get("rowCount", 0))
        col_count = max(required_cols, grid.get("columnCount", 0))
        if row_count > grid.get("rowCount", 0) or col_count > grid.get("columnCount", 0):
            expansions.append({
                "updateSheetProperties": {
                    "properties": {
                        "sheetId": properties.get("sheetId"),
                        "gridProperties": {"rowCount": row_count, "columnCount": col_count},
                    },
                    "fields": "gridProperties.rowCount,gridProperties.columnCount",
                }
            })
    if expansions:
        response = _batch_update(spreadsheet_id, headers, expansions)
        if response is None or response.status_code != 200:
            status = response.status_code if response is not None else "sin respuesta"
            log_info(f"[GSHEET MES] No se pudo ampliar el grid: {status}")
            return False
    written_rows = 0
    for index, month in enumerate(months):
        values = _to_values(groups[month])
        clear_tail_rows = 0
        if month in pre_existing:
            clear_tail_rows = existing.get(month, {}).get("gridProperties", {}).get("rowCount", 0)
        if not _write_month(
            spreadsheet_id, month, values, headers, clear_tail_rows=clear_tail_rows
        ):
            return False
        written_rows += len(groups[month])
        if THROTTLE_SECONDS and index < len(months) - 1:
            time.sleep(THROTTLE_SECONDS)
    log_info(
        f"[GSHEET MES] OK: {len(months)} pestañas mensuales actualizadas "
        f"({months[0]} a {months[-1]}, {written_rows} filas)"
    )
    return True
