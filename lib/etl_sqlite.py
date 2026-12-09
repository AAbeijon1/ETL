import os
import gc
import time
import sqlite3
import pandas as pd
from lib.etl_shared import clean_name, _format_elapsed, load_local_transformer
from lib.etl_pg import psql_insert_copy, record_load
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_query_ok, log_info, log_source_progress
)


def process_sqlite_tablero(engine, config, tablero_name, incremental_mode=False):
    sqlite_queries = config.get("sqlite_queries", [])
    if not sqlite_queries:
        return {'tables': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    local_transform = load_local_transformer(tablero_name)
    total_tables = 0
    total_rows = 0
    errors = []
    start = time.time()

    for sq in sqlite_queries:
        db_path = sq["query_iframe"] if isinstance(sq, dict) else sq
        table_name = sq.get("table_name", None) if isinstance(sq, dict) else None
        table_filter = sq.get("table", None) if isinstance(sq, dict) else None

        if not os.path.exists(db_path):
            err = f"DB no encontrada: {db_path}"
            log_info(f"[ERR] {err}")
            errors.append(err)
            continue

        log_info(f"Procesando SQLite: {db_path}")

        try:
            sqlite_conn = sqlite3.connect(db_path)
            cursor = sqlite_conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            tables = [r[0] for r in cursor.fetchall()]

            for tbl in tables:
                if table_filter and tbl != table_filter:
                    continue
                df = pd.read_sql_query(f"SELECT * FROM [{tbl}]", sqlite_conn)
                if df.empty:
                    continue

                df.columns = [c.upper() for c in df.columns]

                final_table = table_name if table_name else tbl

                log_query_start(final_table, "SQLite")
                log_table_mapping(final_table, final_table)
                log_table_prepared(final_table, len(df.columns))

                if local_transform:
                    df = local_transform(df)

                with engine.begin() as conn:
                    df.to_sql(final_table, con=conn, if_exists='replace',
                              index=False, method=psql_insert_copy, chunksize=5000)
                record_load(engine, final_table, status="ok", rows=len(df), source="sqlite")

                total_rows += len(df)
                log_source_progress("SQLite", len(df))
                log_query_ok(final_table, len(df), _format_elapsed(time.time() - start))
                del df
                gc.collect()

            sqlite_conn.close()
            total_tables += 1
        except Exception as e:
            err = f"{db_path}: {str(e)}"
            log_info(f"[ERR] {err}")
            errors.append(err)

    elapsed = _format_elapsed(time.time() - start)
    return {'tables': total_tables, 'rows': total_rows, 'elapsed': elapsed, 'errors': errors}
