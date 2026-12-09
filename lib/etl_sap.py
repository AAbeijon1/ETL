import gc
import time
import json
import logging
import pandas as pd
from datetime import datetime
from sqlalchemy import inspect, text
from lib.etl_shared import EMPRESAS, clean_name, _format_elapsed, load_local_transformer_module
from lib.etl_pg import psql_insert_copy, sync_database_tables, post_load_maintenance, record_load
from lib.sap_conn import get_query_from_manager, execute_query_to_df_chunks, get_all_columns, get_incremental_dates
from lib.transformer import transform_global
from lib.etl_drive_export import upload_to_drive, upload_csv_to_drive, upload_json_to_drive
from lib.gsheet_write import upload_dataframe_to_gsheet
from lib.gsheet_conn import discover_all_hojas_from_spreadsheet
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared, log_table_dropped,
    log_source_progress, log_query_ok, log_query_skip, log_query_error,
    log_info, log_export_start, log_export_ok, log_incremental
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _run_post_export_sheets(local_module, df, folder_id, file_name, query_config):
    hook = getattr(local_module, "post_export_sheets", None) if local_module else None
    if not callable(hook):
        return
    try:
        result = hook(df, folder_id=folder_id, spreadsheet_name=file_name, query_config=query_config)
    except Exception as e:
        logger.error(f"[POST-EXPORT] Error en hook de '{file_name}': {e}")
        return
    if result is False:
        logger.error(f"[POST-EXPORT] El hook de '{file_name}' reporto fallo")


def process_sap_tablero(engine, config, tablero_name, query_filter=None, incremental_mode=False):
    queries = config.get("queries", [])
    siomaa_queries = config.get("siomaa_queries", [])
    sqlite_queries = config.get("sqlite_queries", [])
    google_sheets = config.get("google_sheets", [])

    if incremental_mode:
        log_info("[INCREMENTAL] Activado - usando fechas reducidas")

    expected_tables = []
    total_queries = 0
    total_rows = 0
    errors = []
    sincro_tables = []
    combined_json = {}
    for q in queries:
        if isinstance(q, dict) and q.get("query", "").strip().lower() == "sincro_date":
            sincro_tables.append(q.get("table_name", "sincro_date"))

    try:
        for q in queries:
            if isinstance(q, dict):
                if "query" in q:
                    expected_tables.append(q.get("table_name", clean_name(q["query"])))
            else:
                expected_tables.append(clean_name(q))

        for sq in siomaa_queries:
            if isinstance(sq, dict):
                expected_tables.append(sq.get("table_name", clean_name(sq["query"])))
            else:
                expected_tables.append(clean_name(sq))

        for sqlite_q in sqlite_queries:
            if isinstance(sqlite_q, dict):
                table_name = sqlite_q.get("table_name")
                if table_name:
                    expected_tables.append(table_name)

        for ssq in config.get("sqlserver_queries", []):
            if isinstance(ssq, dict):
                expected_tables.append(ssq.get("table_name", clean_name(ssq.get("query", ""))))
            else:
                expected_tables.append(clean_name(ssq))

        for dq in config.get("depc_queries", []):
            if isinstance(dq, dict):
                expected_tables.append(dq.get("table_name", clean_name(dq.get("query", ""))))
            else:
                expected_tables.append(clean_name(dq))

        for cq in config.get("cifs_queries", []):
            if isinstance(cq, dict):
                expected_tables.append(cq.get("table_name", clean_name(cq.get("query", ""))))
            else:
                expected_tables.append(clean_name(cq))

        for gs in google_sheets:
            doc_id = gs.get("document_id")
            if doc_id:
                try:
                    hojas = discover_all_hojas_from_spreadsheet(doc_id)
                    for hoja in hojas:
                        table_name = clean_name(hoja['tabla'], preserve_case=True)
                        if table_name and table_name not in expected_tables:
                            expected_tables.append(table_name)
                            log_info(f"[GS] Agregada tabla esperada: {table_name}")
                except Exception as e:
                    log_info(f"[GS] Error descubriendo hojas: {e}")

        if not queries and not siomaa_queries and not sqlite_queries:
            return {'queries': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

        if expected_tables and not google_sheets:
            log_info("Sincronizando base de datos (limpiando tablas no deseadas)...")
            sync_database_tables(engine, expected_tables)
        elif expected_tables and google_sheets:
            log_info("Nota: Google Sheets detectado, no se eliminan tablas de GS")

        local_module = load_local_transformer_module(tablero_name)
        local_transform = getattr(local_module, 'transform', None) if local_module else None

        for q in queries:
            if isinstance(q, dict) and "querygsheet_sap" in q:
                query_name = q["querygsheet_sap"]
                folder_id = q["gsheet"]
                file_name = q.get("file_name", clean_name(query_name))
                query_aliases = q.get("query_aliases")
                if not isinstance(query_aliases, dict):
                    query_aliases = {}
                if query_filter and query_filter.lower() not in query_name.lower():
                    continue
                # Override opcional del rango de fechas del export (claves start_date/end_date,
                # formato YYYYMMDD). Se aplica a [%0]/[%1] SOLO en este export, sin afectar la
                # carga PG ni otros exports. Precedencia: entry querygsheet_sap > config raíz.
                export_start_date = q.get("start_date") or config.get("start_date")
                export_end_date = q.get("end_date") or config.get("end_date")
                log_export_start("GSHEET", query_name)
                df_full = []
                export_failed = False
                try:
                    for empresa in EMPRESAS:
                        source_query = query_aliases.get(empresa, query_name)
                        if source_query != query_name:
                            log_info(f"[ALIAS] {empresa}: '{query_name}' -> '{source_query}'")
                        query_sql = get_query_from_manager(empresa, source_query, raise_on_error=True)
                        if not query_sql:
                            log_info(f"[SKIP] {empresa}: la query '{source_query}' no existe en el Query Manager")
                            continue
                        empresa_total = 0
                        for df_chunk in execute_query_to_df_chunks(empresa, query_sql, chunk_size=5000,
                                                                   start_date=export_start_date,
                                                                   end_date=export_end_date,
                                                                   raise_on_error=True):
                            if df_chunk is not None and not df_chunk.empty:
                                df_chunk['CompanyDB'] = empresa
                                df_chunk = transform_global(df_chunk, empresa)
                                if local_transform:
                                    df_chunk = local_transform(df_chunk)
                                df_full.append(df_chunk)
                                empresa_total += len(df_chunk)
                        log_source_progress(empresa, empresa_total)
                except Exception as e:
                    msg = f"EXPORT GSHEET abortado: '{file_name}' (query '{query_name}'): {e}"
                    log_info(f"[ERROR] {msg}")
                    errors.append(msg)
                    export_failed = True
                if df_full and not export_failed:
                    for i, df in enumerate(df_full):
                        df.columns = df.columns.str.upper()
                        df_full[i] = df.loc[:, ~df.columns.duplicated()]
                    reference_cols = list(df_full[0].columns)
                    all_cols_set = set()
                    for df in df_full:
                        all_cols_set.update(df.columns)
                    all_cols = []
                    for c in reference_cols:
                        if c in all_cols_set:
                            all_cols.append(c)
                    for df in df_full:
                        for c in df.columns:
                            if c not in all_cols:
                                all_cols.append(c)
                    for i, df in enumerate(df_full):
                        df_full[i] = df.reindex(columns=all_cols)
                    final_df = pd.concat(df_full, ignore_index=True)
                    export_target_id = q.get("spreadsheet_id") or config.get("spreadsheet_id")
                    create_missing = q.get("create_if_missing", config.get("create_if_missing", False))
                    if upload_dataframe_to_gsheet(final_df, folder_id, file_name, sheet_name=q.get("tab"),
                                                  spreadsheet_id=export_target_id,
                                                  create_if_missing=create_missing):
                        total_queries += 1
                        total_rows += len(final_df)
                        log_export_ok("GSHEET", file_name, len(final_df))
                        _run_post_export_sheets(local_module, final_df, folder_id, file_name, q)
                    else:
                        msg = f"EXPORT GSHEET fallido: '{file_name}' (query '{query_name}')"
                        log_info(f"[ERROR] {msg}")
                        errors.append(msg)
                    if q.get("save_json"):
                        json_name = q.get("json_file_name", file_name)
                        if q.get("json_combined"):
                            combined_json.setdefault((folder_id, json_name), []).append((query_name, final_df.copy()))
                        elif upload_json_to_drive(final_df, folder_id, json_name):
                            log_export_ok("DRIVE JSON", json_name, len(final_df))
                    del final_df
                    del df_full
                    gc.collect()
                continue

            if isinstance(q, dict) and "queryexcel_sap" in q:
                query_name = q["queryexcel_sap"]
                folder_id = q["excel"]
                file_name = q.get("file_name", clean_name(query_name))
                if query_filter and query_filter.lower() not in query_name.lower():
                    continue
                log_export_start("EXCEL", query_name)
                df_full = []
                export_failed = False
                try:
                    for empresa in EMPRESAS:
                        query_sql = get_query_from_manager(empresa, query_name, raise_on_error=True)
                        if not query_sql:
                            log_info(f"[SKIP] {empresa}: la query '{query_name}' no existe en el Query Manager")
                            continue
                        empresa_total = 0
                        for df_chunk in execute_query_to_df_chunks(empresa, query_sql, chunk_size=5000,
                                                                   raise_on_error=True):
                            if df_chunk is not None and not df_chunk.empty:
                                df_chunk['CompanyDB'] = empresa
                                df_chunk = transform_global(df_chunk, empresa)
                                if local_transform:
                                    df_chunk = local_transform(df_chunk)
                                df_full.append(df_chunk)
                                empresa_total += len(df_chunk)
                        log_source_progress(empresa, empresa_total)
                except Exception as e:
                    msg = f"EXPORT EXCEL abortado: '{file_name}' (query '{query_name}'): {e}"
                    log_info(f"[ERROR] {msg}")
                    errors.append(msg)
                    export_failed = True
                if df_full and not export_failed:
                    for i, df in enumerate(df_full):
                        df.columns = df.columns.str.upper()
                        df_full[i] = df.loc[:, ~df.columns.duplicated()]
                    reference_cols = list(df_full[0].columns)
                    all_cols_set = set()
                    for df in df_full:
                        all_cols_set.update(df.columns)
                    all_cols = []
                    for c in reference_cols:
                        if c in all_cols_set:
                            all_cols.append(c)
                    for df in df_full:
                        for c in df.columns:
                            if c not in all_cols:
                                all_cols.append(c)
                    for i, df in enumerate(df_full):
                        df_full[i] = df.reindex(columns=all_cols)
                    final_df = pd.concat(df_full, ignore_index=True)
                    if upload_to_drive(final_df, folder_id, file_name):
                        total_queries += 1
                        total_rows += len(final_df)
                    del final_df
                    del df_full
                    gc.collect()
                continue

            if isinstance(q, dict) and q.get("query", "").strip().lower() == "sincro_date":
                log_info(f"[SINCRO_DATE] tabla especial '{q.get('table_name', 'sincro_date')}' -> se escribe al final")
                continue

            query_name = q["query"] if isinstance(q, dict) else q
            table_name = q.get("table_name", clean_name(query_name)) if isinstance(q, dict) else clean_name(query_name)

            if query_filter and query_filter.lower() not in query_name.lower():
                log_query_skip(query_name, f"no coincide con filtro '{query_filter}'")
                continue

            log_query_start(query_name, "SAP")
            log_table_mapping(query_name, table_name)
            query_start = time.time()

            if incremental_mode and not isinstance(q, dict):
                log_query_skip(query_name, "no tiene configuraci\u00f3n incremental")
                continue
            if incremental_mode and isinstance(q, dict) and "incremental" not in q:
                log_query_skip(query_name, "no tiene configuraci\u00f3n incremental")
                continue
            if incremental_mode and query_filter is None and isinstance(q, dict) and isinstance(q.get("incremental"), dict) and q["incremental"].get("run_separate"):
                log_query_skip(query_name, "programada por separado (run_separate)")
                continue

            all_cols = {"CompanyDB"}
            query_found = False
            cols_error = False
            for empresa in EMPRESAS:
                try:
                    cols = get_all_columns(empresa, query_name, raise_on_error=True)
                except Exception as e:
                    msg = f"No se pudieron obtener columnas de '{query_name}' en {empresa}: {e}"
                    log_info(f"[ERROR] {msg}")
                    errors.append(f"{tablero_name}: {msg}")
                    cols_error = True
                    break
                if cols:
                    query_found = True
                    all_cols.update(cols)

            if cols_error:
                continue

            if len(all_cols) <= 1:
                if query_found:
                    msg = f"Sin columnas para la query '{query_name}' (posible error de SAP)"
                    log_info(f"[ERROR] {msg}")
                    errors.append(f"{tablero_name}: {msg}")
                else:
                    log_info(f"[WARN] La query '{query_name}' no existe en ninguna empresa")
                continue

            # Desde 2026-12-09 el FULL es atómico por defecto: staging + swap
            # para que Metabase nunca vea la tabla ausente/vacía durante la
            # carga y para conservar el snapshot vigente si la carga falla.
            # Opt-out explícito: "atomic_refresh": false (por query o config).
            atomic_refresh = True
            if isinstance(q, dict) and q.get("atomic_refresh") is not None:
                atomic_refresh = bool(q["atomic_refresh"])
            elif config.get("atomic_refresh") is not None:
                atomic_refresh = bool(config["atomic_refresh"])
            staging_name = f"{table_name[:58]}__stg"
            load_table = staging_name if (not incremental_mode and atomic_refresh) else table_name

            if incremental_mode:
                log_info("[INCREMENTAL] Usando append a tabla existente")
                inspector = inspect(engine)
                if not inspector.has_table(table_name):
                    empty_df = pd.DataFrame(columns=list(all_cols))
                    empty_df.to_sql(table_name, engine, if_exists='replace', index=False)
                    log_table_prepared(table_name, len(all_cols))
            elif atomic_refresh:
                empty_df = pd.DataFrame(columns=list(all_cols))
                empty_df.to_sql(load_table, engine, if_exists='replace', index=False)
                log_info(f"[ATOMIC] Cargando en staging '{load_table}'; '{table_name}' sigue visible hasta el swap")
                log_info(f"[ATOMIC] Staging '{load_table}' preparada con {len(all_cols)} columnas (tabla final: '{table_name}')")
            else:
                inspector = inspect(engine)
                if inspector.has_table(table_name):
                    with engine.begin() as conn:
                        conn.execute(text(f'DROP TABLE IF EXISTS "{table_name}" CASCADE'))
                        conn.execute(text(f'DROP TYPE IF EXISTS "{table_name}" CASCADE'))
                    log_table_dropped(table_name)
                empty_df = pd.DataFrame(columns=list(all_cols))
                empty_df.to_sql(table_name, engine, if_exists='replace', index=False)
                log_table_prepared(table_name, len(all_cols))

            has_data = False
            empresa_rows = {}
            csv_frames = []
            try:
                inc_start_date = None
                inc_end_date = None
                dedup_col = None
                dedup_start = None
                dedup_end = None

                if incremental_mode and isinstance(q, dict) and "incremental" in q:
                    inc_conf = q["incremental"]
                    lookback = inc_conf.get("lookback_days", 1)
                    inc_start_date, inc_end_date = get_incremental_dates(lookback)
                    dedup_col = inc_conf.get("date_column")
                    if dedup_col:
                        dedup_start = f"{inc_start_date[:4]}-{inc_start_date[4:6]}-{inc_start_date[6:]}"
                        dedup_end   = f"{inc_end_date[:4]}-{inc_end_date[4:6]}-{inc_end_date[6:]}"

                with engine.begin() as connection:
                    if dedup_col:
                        rows_deleted = connection.execute(text(
                            f'DELETE FROM "{table_name}" WHERE "{dedup_col}" BETWEEN :s AND :e'
                        ), {"s": dedup_start, "e": dedup_end}).rowcount
                        log_info(f"[DEDUP] Limpiadas {rows_deleted} filas entre {dedup_start} y {dedup_end}")

                    for empresa in EMPRESAS:
                        query_sql = get_query_from_manager(empresa, query_name, raise_on_error=True)
                        if not query_sql:
                            log_info(f"[SKIP] {empresa}: la query '{query_name}' no existe en el Query Manager")
                            continue

                        empresa_total = 0
                        for df_chunk in execute_query_to_df_chunks(empresa, query_sql, chunk_size=5000,
                                                                   start_date=inc_start_date, end_date=inc_end_date,
                                                                   raise_on_error=True):
                            if df_chunk is not None and not df_chunk.empty:
                                has_data = True
                                df_chunk['CompanyDB'] = empresa
                                df_chunk = transform_global(df_chunk, empresa)
                                if local_transform:
                                    df_chunk = local_transform(df_chunk)
                                df_chunk = df_chunk.loc[:, ~df_chunk.columns.duplicated()]
                                df_chunk = df_chunk.reindex(columns=list(all_cols))
                                if config.get('csv_drive_folder'):
                                    csv_frames.append(df_chunk.copy())
                                df_chunk.to_sql(load_table, con=connection, if_exists='append', index=False,
                                                method=psql_insert_copy, chunksize=5000)
                                empresa_total += len(df_chunk)
                                del df_chunk
                                gc.collect()

                        suffix = f"(incremental: {inc_start_date} a {inc_end_date})" if incremental_mode and isinstance(q, dict) and "incremental" in q else ""
                        log_source_progress(empresa, empresa_total, suffix)
                        if empresa_total > 0:
                            empresa_rows[empresa] = empresa_total
                        time.sleep(0.5)

                if not incremental_mode and atomic_refresh:
                    inspector = inspect(engine)
                    if has_data or not inspector.has_table(table_name):
                        with engine.begin() as conn:
                            conn.execute(text(f'DROP TABLE IF EXISTS "{table_name}" CASCADE'))
                            conn.execute(text(f'DROP TYPE IF EXISTS "{table_name}" CASCADE'))
                            conn.execute(text(f'ALTER TABLE "{load_table}" RENAME TO "{table_name}"'))
                        log_info(f"[ATOMIC] Swap completado: '{load_table}' -> '{table_name}'")
                    else:
                        with engine.begin() as conn:
                            conn.execute(text(f'DROP TABLE IF EXISTS "{load_table}" CASCADE'))
                        log_info(f"[ATOMIC] Sin datos: se conserva la tabla vigente '{table_name}'")
            except Exception as e:
                msg = f"Fallo carga de '{table_name}': {e}"
                logger.error(f"[ERROR] {msg}")
                if not incremental_mode and atomic_refresh:
                    try:
                        with engine.begin() as conn:
                            conn.execute(text(f'DROP TABLE IF EXISTS "{load_table}" CASCADE'))
                    except Exception:
                        pass
                # No re-lanzar: el contexto 'engine.begin()' ya hizo rollback (el
                # DELETE del incremental no se commitea y los datos viejos quedan
                # intactos). Se acumula el error para que la corrida termine con
                # exit 1 en vez de dar por buena una carga parcial.
                errors.append(f"{tablero_name}: {msg}")
                record_load(engine, table_name, status="error", source="sap", error=str(e))
                continue

            # ANALYZE + índice (CompanyDB, fecha) para el planner y para el
            # DELETE BETWEEN del incremental. No fatal si falla.
            extra_indexes = q.get("indexes") if isinstance(q, dict) else None
            if extra_indexes is None:
                extra_indexes = config.get("indexes")
            post_load_maintenance(engine, table_name, date_column=dedup_col,
                                  extra_indexes=extra_indexes,
                                  rows=sum(empresa_rows.values()) if empresa_rows else 0)

            if empresa_rows:
                total = sum(empresa_rows.values())
                elapsed = time.time() - query_start
                log_query_ok(query_name, total, _format_elapsed(elapsed))
                total_queries += 1
                total_rows += total
            elif has_data:
                elapsed = time.time() - query_start
                log_info(f"{query_name} ({_format_elapsed(elapsed)})")
                total_queries += 1
            else:
                elapsed = time.time() - query_start
                log_query_ok(query_name, 0, _format_elapsed(elapsed))

            csv_drive = q.get('csv_drive_folder') if isinstance(q, dict) else None
            if not csv_drive:
                csv_drive = config.get('csv_drive_folder')
            if csv_drive:
                try:
                    if csv_frames:
                        for i, cf in enumerate(csv_frames):
                            csv_frames[i] = cf.loc[:, ~cf.columns.duplicated()]
                        csv_df = pd.concat(csv_frames, ignore_index=True)
                    else:
                        csv_df = pd.DataFrame(columns=sorted(all_cols))
                        log_info(f"[CSV EXPORT] Sin filas para '{query_name}': se genera CSV vacío con cabeceras")
                    csv_name = q.get('csv_file_name', query_name) if isinstance(q, dict) else table_name
                    if upload_csv_to_drive(csv_df, csv_drive, csv_name):
                        log_export_ok("CSV", csv_name, len(csv_df))
                    del csv_df
                except Exception as e:
                    log_info(f"[CSV EXPORT] Error exportando {table_name}: {e}")

            time.sleep(1.5)

        for (combined_folder, combined_name), entries in combined_json.items():
            records = []
            for q_name, df_item in entries:
                df_export = df_item.copy()
                df_export['Query'] = q_name
                records.extend(json.loads(df_export.to_json(orient="records", date_format="iso", force_ascii=False)))
            if upload_json_to_drive(records, combined_folder, combined_name):
                log_export_ok("DRIVE JSON", combined_name, len(records))

    finally:
        if sincro_tables:
            for tname in dict.fromkeys(sincro_tables):
                try:
                    with engine.begin() as conn:
                        conn.execute(text(f'CREATE TABLE IF NOT EXISTS "{tname}" ("sincro_date" TIMESTAMP)'))
                        conn.execute(text(f'DELETE FROM "{tname}"'))
                        conn.execute(text(f'INSERT INTO "{tname}" ("sincro_date") VALUES (CURRENT_TIMESTAMP)'))
                    log_info(f"[SINCRO_DATE] '{tname}' actualizada")
                except Exception as e:
                    log_info(f"[SINCRO_DATE] Error escribiendo '{tname}': {e}")
    gc.collect()
    return {'queries': total_queries, 'rows': total_rows, 'errors': errors}
