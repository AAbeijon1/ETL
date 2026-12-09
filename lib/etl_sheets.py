import time
import logging
import pandas as pd
from lib.etl_shared import clean_name, _format_elapsed
from lib.etl_pg import sync_database_tables, psql_insert_copy, record_load
from lib.gsheet_conn import discover_all_hojas_from_spreadsheet, get_columns_direct, fetch_sheet_dataframe_direct
from lib.etl_drive_export import upload_to_drive
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_source_progress, log_query_ok, log_info, log_export_start, log_export_ok
)

logger = logging.getLogger(__name__)


def clean_columns(cols):
    import datetime

    MESES = {
        1: 'ene', 2: 'feb', 3: 'mar', 4: 'abr', 5: 'may', 6: 'jun',
        7: 'jul', 8: 'ago', 9: 'sep', 10: 'oct', 11: 'nov', 12: 'dic'
    }

    seen = {}
    new_cols = []
    for c in cols:
        if isinstance(c, (datetime.datetime, datetime.date, pd.Timestamp)):
            try:
                mes = MESES.get(c.month, c.strftime('%m'))
                anio = c.strftime('%y')
                c_clean = f"{mes}-{anio}"
            except:
                c_clean = c.strftime('%Y-%m-%d')
        else:
            c_clean = str(c).strip()
            if ' 00:00:00' in c_clean:
                try:
                    dt = datetime.datetime.strptime(c_clean.split(' ')[0], '%Y-%m-%d')
                    mes = MESES.get(dt.month, dt.strftime('%m'))
                    anio = dt.strftime('%y')
                    c_clean = f"{mes}-{anio}"
                except:
                    pass

        if not c_clean or c_clean.lower() == 'nan':
            c_clean = "unnamed"

        base = c_clean[:60]
        if base in seen:
            seen[base] += 1
            final = f"{base}_{seen[base]}"
        else:
            seen[base] = 0
            final = base
        new_cols.append(final)
    return new_cols


def process_sheets_tablero(engine, config, tablero_name):
    google_sheets = config.get("google_sheets", [])
    use_checkpoint = config.get("use_checkpoint", True)
    if not google_sheets:
        return {'hojas': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    all_table_names = []
    total_hojas = 0
    total_rows = 0
    errors = []
    for sheet_config in google_sheets:
        if isinstance(sheet_config, dict) and "queryexcel_sheets" in sheet_config:
            doc_id = sheet_config["queryexcel_sheets"]
            hoja_name = sheet_config.get("hoja")
            folder_id = sheet_config["excel"]
            file_name = sheet_config.get("file_name", clean_name(doc_id, preserve_case=True))

            log_export_start("EXCEL", f"{doc_id} / {hoja_name}")
            df = fetch_sheet_dataframe_direct(doc_id, hoja_name, use_cache=use_checkpoint)
            if df is not None and not df.empty:
                upload_to_drive(df, folder_id, file_name)
            continue

        doc_id = sheet_config.get('document_id')

        if not doc_id:
            continue

        log_info(f"[GOOGLE SHEETS] Procesando documento {doc_id}...")
        hojas = discover_all_hojas_from_spreadsheet(doc_id)

        for hoja in hojas:
            nombre_tabla = clean_name(hoja['tabla'], preserve_case=True)
            if not nombre_tabla:
                continue

            hoja_name_display = hoja['tabla']
            log_query_start(hoja_name_display, "Sheets")
            log_table_mapping(hoja_name_display, nombre_tabla)
            hoja_start = time.time()
            raw_cols = get_columns_direct(doc_id, hoja['hoja'], use_cache=use_checkpoint)

            if not raw_cols:
                log_info("Sin columnas.")
                continue

            clean_cols_list = clean_columns(list(raw_cols))

            unique_cols = list(dict.fromkeys(clean_cols_list))
            empty_df = pd.DataFrame(columns=unique_cols)
            try:
                with engine.begin() as conn:
                    empty_df.to_sql(nombre_tabla, con=conn, if_exists='replace', index=False)
            except Exception as e:
                log_info(f"[WARN] Error creando tabla: {e}")
                continue

            log_table_prepared(nombre_tabla, len(unique_cols))
            df = fetch_sheet_dataframe_direct(doc_id, hoja['hoja'], use_cache=use_checkpoint)
            if df is not None and not df.empty:
                df.columns = clean_columns(list(df.columns))

                for c in set(unique_cols) - set(df.columns):
                    df[c] = ''
                df = df.reindex(columns=unique_cols)

                try:
                    with engine.begin() as conn:
                        df.to_sql(nombre_tabla, con=conn, if_exists='replace', index=False, method=psql_insert_copy)
                except Exception as e:
                    logger.error(f"[ERROR] Fallo carga transaccional para {nombre_tabla}: {e}")
                    record_load(engine, nombre_tabla, status="error", source="sheets", error=str(e))
                    raise
                record_load(engine, nombre_tabla, status="ok", rows=len(df), source="sheets")
                elapsed = time.time() - hoja_start
                log_query_ok(hoja_name_display, len(df), _format_elapsed(elapsed))
                total_hojas += 1
                total_rows += len(df)
            else:
                elapsed = time.time() - hoja_start
                log_info(f"Sin datos ({_format_elapsed(elapsed)})")
                record_load(engine, nombre_tabla, status="ok", rows=0, source="sheets")

    return {'hojas': total_hojas, 'rows': total_rows, 'elapsed': '0s', 'errors': errors}
