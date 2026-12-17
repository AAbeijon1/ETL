import gc
import time
from datetime import datetime, timedelta
import pandas as pd
from sqlalchemy import inspect, text
from lib.etl_shared import clean_name, _format_elapsed, load_local_transformer
from lib.etl_pg import psql_insert_copy, record_load
from lib.sqlserver_conn import get_sqlserver_engine, fetch_sqlserver_to_dataframe
from lib.gsheet_write import upload_dataframe_to_gsheet
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_query_ok, log_info, log_source_progress,
    log_export_start, log_export_ok
)


def resolve_sqlserver_sql(sq):
    """Devuelve el SQL de una entrada de sqlserver_queries.

    Acepta 'sql' (texto libre, tiene prioridad) o el atajo 'table'/'view' con
    el nombre de la tabla o vista, opcionalmente con esquema
    (ej. "dbo.LineasEnPreparacion_v2") -> "SELECT * FROM [dbo].[...]".
    """
    if not isinstance(sq, dict):
        return ""
    sql = (sq.get("sql") or "").strip()
    if sql:
        return sql
    source = (sq.get("table") or sq.get("view") or "").strip()
    if not source:
        return ""
    parts = [p.strip().strip("[]") for p in source.split(".") if p.strip()]
    if not parts:
        return ""
    quoted = ".".join("[" + p.replace("]", "]]") + "]" for p in parts)
    return f"SELECT * FROM {quoted}"


def _incremental_since(engine, table_name, date_column, start_date, lookback_minutes=1):
    """Calcula desde qué fecha traer la ventana incremental.

    Usa MAX(date_column) de la tabla en PostgreSQL menos `lookback_minutes` de
    solapamiento (por defecto 1 minuto: no se pierden finalizaciones tardías).
    Si la tabla no existe o está vacía, arranca en `start_date` (backfill).
    """
    since = None
    try:
        if inspect(engine).has_table(table_name):
            with engine.begin() as conn:
                since = conn.execute(
                    text(f'SELECT MAX("{date_column}") FROM "{table_name}"')
                ).scalar()
    except Exception as e:
        log_info(f"[WARN] No se pudo leer MAX({date_column}) de '{table_name}': {e}")

    if since is None:
        return start_date
    if isinstance(since, str):
        try:
            since = datetime.fromisoformat(since)
        except ValueError:
            return start_date
    return since - timedelta(minutes=lookback_minutes)


def _apply_incremental_filter(query, date_column, since):
    """Envuelve el SQL base con el filtro de la ventana incremental."""
    return (
        f'SELECT * FROM (\n{query}\n) AS wms_inc '
        f'WHERE wms_inc.[{date_column}] >= :since'
    )


def process_sqlserver_tablero(engine, config, tablero_name, query_filter=None,
                              incremental_mode=False):
    sqlserver_queries = config.get("sqlserver_queries", [])
    if not sqlserver_queries:
        return {'tables': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    if incremental_mode:
        log_info("[INCREMENTAL] Modo incremental activado")

    local_transform = load_local_transformer(tablero_name)
    total_tables = 0
    errors = []

    for sq in sqlserver_queries:
        query_name = sq["query"] if isinstance(sq, dict) else sq
        table_name = sq.get("table_name", clean_name(query_name)) if isinstance(sq, dict) else clean_name(query_name)

        connection = sq.get("connection", "default") if isinstance(sq, dict) else "default"

        if query_filter and query_filter.lower() not in str(query_name).lower():
            log_info(f"[SKIP] {query_name} no coincide con filtro '{query_filter}'")
            continue

        log_query_start(query_name, "SQL Server")
        log_table_mapping(query_name, table_name)
        sqlserver_start = time.time()

        try:
            sqlserver_engine = get_sqlserver_engine(connection)
            if not sqlserver_engine:
                msg = f"{query_name}: no se pudo conectar a SQL Server ({connection})"
                log_info(f"[ERR] {msg}")
                record_load(engine, table_name, status="error", source="sqlserver", error=msg)
                errors.append(msg)
                continue

            query = resolve_sqlserver_sql(sq)
            if not query:
                msg = f"{query_name}: sin SQL (falta 'sql' o 'table'/'view')"
                log_info(f"[ERR] {msg}")
                record_load(engine, table_name, status="error", source="sqlserver", error=msg)
                errors.append(msg)
                continue

            inc = sq.get("incremental") if (incremental_mode and isinstance(sq, dict)) else None
            params = None
            date_column = None
            since = None
            if inc:
                date_column = inc.get("date_column")
                if not date_column:
                    msg = f"{query_name}: 'incremental' sin 'date_column'"
                    log_info(f"[ERR] {msg}")
                    record_load(engine, table_name, status="error", source="sqlserver", error=msg)
                    errors.append(msg)
                    continue
                lookback = inc.get("lookback_minutes", 1)
                start_date = inc.get("start_date", "2026-01-01")
                since = _incremental_since(engine, table_name, date_column, start_date, lookback)
                query = _apply_incremental_filter(query, date_column, since)
                params = {"since": since}
                log_info(f"[INCREMENTAL] {query_name}: desde {since}")

            df_batch = fetch_sqlserver_to_dataframe(sqlserver_engine, query, params)

            if df_batch.empty:
                log_info("[WARN] Sin datos")
                if inc:
                    # Sin filas nuevas: igual se marca el intento como exitoso
                    # (rows/max_date se conservan con COALESCE en etl_freshness).
                    record_load(engine, table_name, status="ok", source="sqlserver")
                continue

            df_batch.columns = [c.upper() for c in df_batch.columns]

            if local_transform:
                df_batch = local_transform(df_batch)

            if df_batch is None or df_batch.empty:
                log_info("[WARN] Sin datos después del transformer; se conserva la tabla")
                continue

            if inc and date_column.upper() not in df_batch.columns:
                msg = f"{query_name}: la columna incremental '{date_column}' no está en el resultado"
                log_info(f"[ERR] {msg}")
                record_load(engine, table_name, status="error", source="sqlserver", error=msg)
                errors.append(msg)
                continue

            log_table_prepared(table_name, len(df_batch.columns))
            if inc:
                # Ventana incremental: se reemplaza solo el rango traído y se
                # preserva el histórico anterior ("no perder los viejos").
                with engine.begin() as conn:
                    if inspect(conn).has_table(table_name):
                        conn.execute(
                            text(f'DELETE FROM "{table_name}" WHERE "{date_column.upper()}" >= :since'),
                            {"since": since}
                        )
                    df_batch.to_sql(
                        table_name,
                        con=conn,
                        if_exists='append',
                        index=False,
                        method=psql_insert_copy,
                        chunksize=5000
                    )
                max_date = df_batch[date_column.upper()].max()
                record_load(engine, table_name, status="ok", rows=len(df_batch),
                            max_date=str(max_date), source="sqlserver")
            else:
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
            msg = f"{query_name}: {e}"
            log_info(f"[ERR] {msg}")
            record_load(engine, table_name, status="error", source="sqlserver", error=msg)
            errors.append(msg)

    return {'tables': total_tables, 'rows': 0, 'elapsed': '0s', 'errors': errors}
