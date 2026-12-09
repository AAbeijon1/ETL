import gc
import time
import pandas as pd
from lib.etl_shared import clean_name, _format_elapsed, load_local_transformer
from lib.etl_pg import psql_insert_copy, record_load
from lib.sqlserver_conn import get_sqlserver_engine, fetch_sqlserver_to_dataframe
from lib.gsheet_write import upload_dataframe_to_gsheet
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_query_ok, log_info, log_source_progress,
    log_export_start, log_export_ok
)


def process_sqlserver_tablero(engine, config, tablero_name, incremental_mode=False):
    sqlserver_queries = config.get("sqlserver_queries", [])
    if not sqlserver_queries:
        return {'tables': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    if incremental_mode:
        log_info("[INCREMENTAL] Modo incremental activado")

    local_transform = load_local_transformer(tablero_name)
    total_tables = 0

    for sq in sqlserver_queries:
        query_name = sq["query"] if isinstance(sq, dict) else sq
        table_name = sq.get("table_name", clean_name(query_name)) if isinstance(sq, dict) else clean_name(query_name)

        connection = sq.get("connection", "default") if isinstance(sq, dict) else "default"

        log_query_start(query_name, "SQL Server")
        log_table_mapping(query_name, table_name)
        sqlserver_start = time.time()

        try:
            sqlserver_engine = get_sqlserver_engine(connection)
            if not sqlserver_engine:
                log_info(f"[ERR] No se pudo conectar a SQL Server ({connection})")
                continue

            query = sq.get("sql", "") if isinstance(sq, dict) else ""
            if not query:
                log_info("[ERR] Query vacia")
                continue

            df_batch = fetch_sqlserver_to_dataframe(sqlserver_engine, query)

            if df_batch.empty:
                log_info("[WARN] Sin datos")
                continue

            df_batch.columns = [c.upper() for c in df_batch.columns]

            if local_transform:
                df_batch = local_transform(df_batch)

            if df_batch is None or df_batch.empty:
                log_info("[WARN] Sin datos después del transformer; se conserva la tabla")
                continue

            log_table_prepared(table_name, len(df_batch.columns))
            with engine.begin() as conn:
                df_batch.to_sql(
                    table_name,
                    con=conn,
                    if_exists='replace',
                    index=False,
                    method=psql_insert_copy,
                    chunksize=5000
                )
            record_load(engine, table_name, status="ok", rows=len(df_batch), source="sqlserver")

            elapsed = time.time() - sqlserver_start
            log_source_progress("SQL Server", len(df_batch))
            log_query_ok(query_name, len(df_batch), _format_elapsed(elapsed))
            total_tables += 1

            if isinstance(sq, dict) and sq.get("gsheet"):
                folder_id = sq["gsheet"]
                file_name = sq.get("file_name", clean_name(query_name))
                log_export_start("GSHEET", file_name)
                if upload_dataframe_to_gsheet(df_batch, folder_id, file_name, sheet_name=sq.get("tab")):
                    log_export_ok("GSHEET", file_name, len(df_batch))

            del df_batch
            gc.collect()

        except Exception as e:
            log_info(f"[ERR] {e}")

    return {'tables': total_tables, 'rows': 0, 'elapsed': '0s', 'errors': []}
