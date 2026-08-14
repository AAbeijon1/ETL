import gc
import time
import pandas as pd
from datetime import date, timedelta
from lib.etl_shared import clean_name, _format_elapsed, load_local_transformer
from lib.etl_pg import psql_insert_copy
from lib.depc_conn import fetch_and_save_depc
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_query_ok, log_info, log_incremental
)


def process_depc_tablero(engine, config, tablero_name, incremental_mode=False):
    depc_queries = config.get("depc_queries", [])
    if not depc_queries:
        return {'tables': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    if incremental_mode:
        log_info("[INCREMENTAL] Modo incremental activado")

    local_transform = load_local_transformer(tablero_name)
    total_tables = 0

    for dq in depc_queries:
        query_name = dq["query"] if isinstance(dq, dict) else dq
        table_name = dq.get("table_name", clean_name(query_name)) if isinstance(dq, dict) else clean_name(query_name)

        estado = None
        lookback_days = 1

        if isinstance(dq, dict):
            if "estado" in dq:
                estado = dq.get("estado")
            if "incremental" in dq:
                lookback_days = dq["incremental"].get("lookback_days", 1)

        log_query_start(query_name, "DEPC")
        log_table_mapping(query_name, table_name)
        log_table_prepared(table_name)
        depc_start = time.time()

        start_date = "2026-01-01"
        if incremental_mode:
            start_date = (date.today() - timedelta(days=lookback_days)).strftime('%Y-%m-%d')
            log_incremental(query_name, start_date, date.today().strftime('%Y-%m-%d'))

        total_records = fetch_and_save_depc(
            engine,
            table_name,
            psql_insert_copy,
            start_date=start_date,
            estado=estado,
            transform_func=local_transform
        )

        elapsed = time.time() - depc_start
        log_query_ok(query_name, total_records, _format_elapsed(elapsed))
        total_tables += 1

    return {'tables': total_tables, 'rows': 0, 'elapsed': '0s', 'errors': []}
