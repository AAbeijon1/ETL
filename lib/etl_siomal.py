import time
import pandas as pd
import os
from datetime import date, timedelta
from sqlalchemy import text, create_engine
from dotenv import load_dotenv
from lib.etl_shared import clean_name, _format_elapsed, load_local_transformer
from lib.etl_pg import psql_insert_copy, record_load
from lib.siomaa_conn import fetch_and_save_siomaa
from lib.etl_drive_export import upload_to_drive
from lib.gsheet_write import upload_dataframe_to_gsheet
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_query_ok, log_info,
    log_incremental, log_export_start, log_export_ok
)


def get_siomaavs_engine():
    load_dotenv('conf/postgre.env')
    user = os.getenv('POSTGRE_USER')
    password = os.getenv('POSTGRE_PASSWORD')
    host = os.getenv('POSTGRE_ADDRESS')
    port = os.getenv('POSTGRE_PORT', '5432')
    return create_engine(f'postgresql+psycopg2://{user}:{password}@{host}:{port}/siomaavs')


def get_sioma_engine():
    load_dotenv('conf/postgre.env')
    user = os.getenv('POSTGRE_USER')
    password = os.getenv('POSTGRE_PASSWORD')
    host = os.getenv('POSTGRE_ADDRESS')
    port = os.getenv('POSTGRE_PORT', '5432')
    return create_engine(f'postgresql+psycopg2://{user}:{password}@{host}:{port}/siomaa')


def get_incremental_start_date(lookback_days=1):
    return (date.today() - timedelta(days=lookback_days)).strftime('%Y-%m-%d')


def _read_from_source_table(engine, source_table, source_db, transform_func=None, start_date=None):
    from sqlalchemy import text, inspect

    if source_db == 'siomaa':
        source_engine = get_sioma_engine()
    elif source_db == 'siomaavs':
        source_engine = get_siomaavs_engine()
    else:
        source_engine = engine

    inspector = inspect(source_engine)
    if source_table not in inspector.get_table_names():
        log_info(f"[!] Tabla origen '{source_db}.{source_table}' no existe")
        return None

    with source_engine.connect() as conn:
        if start_date:
            log_info(f"[DERIVADO] Leyendo desde {start_date} (incremental)")
            result = conn.execute(
                text(f'SELECT * FROM public."{source_table}" WHERE "FECHA" >= :s'),
                {"s": start_date}
            )
        else:
            result = conn.execute(text(f'SELECT * FROM public."{source_table}"'))
        df = pd.DataFrame(result.fetchall(), columns=result.keys())

    if transform_func:
        df = transform_func(df)

    return df


def _write_to_target_table(df, engine, table_name, psql_method, if_exists_mode='replace'):
    if df is None or df.empty:
        return 0

    try:
        with engine.begin() as conn:
            df.to_sql(
                table_name,
                con=conn,
                if_exists=if_exists_mode,
                index=False,
                method=psql_method,
                chunksize=5000
            )
    except Exception as e:
        if 'DependentObjectsStillExist' in str(e):
            log_info("[CASCADE] MV dependiente detectada, usando TRUNCATE CASCADE...")
            with engine.begin() as conn:
                result = conn.execute(text("""
                    SELECT dependent_view.relname
                    FROM pg_depend
                    JOIN pg_rewrite ON pg_depend.objid = pg_rewrite.oid
                    JOIN pg_class dependent_view ON pg_rewrite.ev_class = dependent_view.oid
                    JOIN pg_class source_table ON pg_depend.refobjid = source_table.oid
                    WHERE source_table.relname = :tbl
                    AND dependent_view.relkind = 'm'
                """), {"tbl": table_name})
                mvs = [row[0] for row in result]
                conn.execute(text(f'TRUNCATE TABLE "{table_name}" CASCADE'))
                df.to_sql(
                    table_name,
                    con=conn,
                    if_exists='append',
                    index=False,
                    method=psql_method,
                    chunksize=5000
                )
                for mv in mvs:
                    log_info(f"[CASCADE] Refrescando MV: {mv}")
                    conn.execute(text(f'REFRESH MATERIALIZED VIEW "{mv}"'))
        else:
            raise

    return len(df)


def _enrich_siomaavs(engine, table_name):
    """Enriquecimiento cross-DB siomaavs con vinnes."""
    from lib.pg_conn import get_pg_engine
    from sqlalchemy import inspect

    engine_vinnes = get_pg_engine("vinnes")
    if not engine_vinnes:
        log_info("[!] No se pudo conectar a vinnes para enrichment")
        return

    inspector_vinnes = inspect(engine_vinnes)
    if 'detalle_de_vines_entregados' not in inspector_vinnes.get_table_names():
        log_info("[WARN] Tabla vinnes no existe, saltando enrichment")
        return

    log_info("[SIOMAAVS] Ejecutando enriquecimiento con VINNES...")
    try:
        with engine.connect() as conn:
            conn.execute(text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS coincide INTEGER DEFAULT 0'
            ))
            conn.execute(text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS "CompanyDB" TEXT'
            ))
            conn.execute(text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS "itemName" TEXT'
            ))
            conn.execute(text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS "custmrName" TEXT'
            ))
            conn.commit()

        with engine_vinnes.connect() as conn:
            result = conn.execute(text(
                'SELECT DISTINCT ON ("internalSN") "internalSN", "CompanyDB", "itemName", "custmrName" '
                'FROM public.detalle_de_vines_entregados '
                'WHERE "internalSN" IS NOT NULL AND "CompanyDB" IS NOT NULL '
                'ORDER BY "internalSN", "dlvryDate" DESC NULLS LAST'
            ))
            vin_list = [(str(row[0]), str(row[1]), str(row[2]), str(row[3])) for row in result.fetchall()]

        if not vin_list:
            log_info("[WARN] No hay VINs para enrichment")
            return

        temp_table = '_temp_vinnes_match'
        with engine.connect() as conn:
            conn.execute(text(f'DROP TABLE IF EXISTS public.{temp_table}'))
            conn.execute(text(f'CREATE TEMP TABLE {temp_table} (vin TEXT, companydb TEXT, itemname TEXT, custmrname TEXT)'))
            conn.commit()

        chunks = [vin_list[i:i+5000] for i in range(0, len(vin_list), 5000)]
        with engine.begin() as conn:
            cursor = conn.connection.cursor()
            for chunk in chunks:
                values = ','.join([
                    f"('{v.replace(chr(39), chr(39)+chr(39))}','{c.replace(chr(39), chr(39)+chr(39))}',"
                    f"'{i.replace(chr(39), chr(39)+chr(39))}','{cu.replace(chr(39), chr(39)+chr(39))}')"
                    for v, c, i, cu in chunk
                ])
                cursor.execute(f'INSERT INTO {temp_table} (vin, companydb, itemname, custmrname) VALUES {values}')
            cursor.close()

        with engine.connect() as conn:
            conn.execute(text(f"""
                UPDATE public."{table_name}" t
                SET coincide = 1,
                    "CompanyDB" = v.companydb,
                    "itemName" = v.itemname,
                    "custmrName" = v.custmrname
                FROM {temp_table} v
                WHERE v.vin = t."VIN"
                  AND (t."CompanyDB" IS NULL OR t."itemName" IS NULL)
            """))
            conn.commit()

        with engine.connect() as conn:
            stats = conn.execute(text(
                f'SELECT coincide, COUNT(*) as cnt FROM public."{table_name}" GROUP BY coincide'
            ))
            for row in stats:
                log_info(f"[STATS] coincide={row[0]}: {row[1]} registros")

        with engine.connect() as conn:
            conn.execute(text(f'DROP TABLE {temp_table}'))
            conn.commit()

        log_info("[SIOMAAVS] Enrichment completado")
    except Exception as e:
        log_info(f"[!] Error en enrichment: {e}")


def _handle_siomaa_drive_exports(engine, config):
    """Maneja exportaciones a Drive y Google Sheets configuradas en el tablero Siomaa."""
    for export in config.get("drive_exports", []):
        _handle_siomaa_export(engine, export, kind="excel")

    for export in config.get("gsheet_exports", []):
        _handle_siomaa_export(engine, export, kind="gsheet")


def _handle_siomaa_export(engine, export, kind="excel"):
    """Exporta una tabla con filtros a Drive (Excel) o Google Sheets."""
    source_table = export.get("source_table")
    folder_id = export.get("folder_id")
    file_name = export.get("file_name")
    filters = export.get("filter", {})
    exclude_blank_cols = export.get("exclude_blank", [])

    if not source_table or not folder_id or not file_name:
        log_info(f"[EXPORT] Configuración incompleta: {export}")
        return

    label = "GSHEET" if kind == "gsheet" else "DRIVE EXCEL"
    log_export_start(label, file_name)
    try:
        # Leer datos de la tabla
        with engine.connect() as conn:
            df = pd.read_sql(text(f'SELECT * FROM public."{source_table}"'), conn)

        if df.empty:
            log_info(f"Sin datos en tabla '{source_table}' para exportar")
            return

        # Aplicar filtros inclusivos si existen
        for col, val in filters.items():
            if col in df.columns:
                df = df[df[col] == val]
                log_info(f"Aplicado filtro: {col} = {val}")

        # Excluir registros con valores en blanco en las columnas indicadas
        for col in exclude_blank_cols:
            if col in df.columns:
                df = df[df[col].notna() & (df[col].astype(str).str.strip() != '')]
                log_info(f"Excluidos blancos en: {col}")

        if df.empty:
            log_info(f"Sin datos tras aplicar filtros para '{file_name}'")
            return

        # Exportar
        if kind == "gsheet":
            ok = upload_dataframe_to_gsheet(df, folder_id, file_name, sheet_name=export.get("sheet_name", "Datos"))
        else:
            ok = upload_to_drive(df, folder_id, file_name)

        if ok:
            log_export_ok(label, file_name, len(df))
        else:
            log_info(f"Error subiendo '{file_name}' ({kind})")

    except Exception as e:
        log_info(f"Error procesando exportación '{file_name}': {e}")


def process_siomal_tablero(engine, config, tablero_name, incremental_mode=False):
    siomaa_queries = config.get("siomaa_queries", [])
    if not siomaa_queries:
        return {'tables': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    if incremental_mode:
        log_info("[INCREMENTAL] Modo incremental activado")

    local_transform = load_local_transformer(tablero_name)
    total_tables = 0
    total_rows = 0
    errors = []

    for sq in siomaa_queries:
        query_name = sq["query"] if isinstance(sq, dict) else sq
        table_name = sq.get("table_name", clean_name(query_name)) if isinstance(sq, dict) else clean_name(query_name)

        has_incremental_config = isinstance(sq, dict) and "incremental" in sq
        use_incremental = incremental_mode or has_incremental_config

        lookback_days = 1
        if has_incremental_config:
            lookback_days = sq["incremental"].get("lookback_days", 3)

        source_table = sq.get("source_table") if isinstance(sq, dict) else None
        source_db = sq.get("source_db", "siomaa") if isinstance(sq, dict) else "siomaa"
        load_engine = engine

        log_query_start(query_name, "Siomaa")
        log_table_mapping(query_name, table_name)
        siomaa_start = time.time()

        row_count = 0
        inc_start_date = None
        if use_incremental:
            inc_start_date = (date.today() - timedelta(days=lookback_days)).strftime('%Y-%m-%d')
            log_incremental(query_name, inc_start_date, date.today().strftime('%Y-%m-%d'))

        fn = local_transform
        if isinstance(sq, dict) and "transform_fn" in sq:
            fn_name = sq["transform_fn"]
            fn = local_transform.__globals__.get(fn_name, local_transform)

        if source_table:
            log_info(f"[DERIVADO] Leyendo desde {source_db}.{source_table}")

            if use_incremental:
                try:
                    with engine.begin() as conn:
                        conn.execute(text(f'DELETE FROM public."{table_name}" WHERE "FECHA" >= :s'), {"s": inc_start_date})
                except Exception:
                    pass

                df = _read_from_source_table(engine, source_table, source_db, fn, start_date=inc_start_date)
            else:
                df = _read_from_source_table(engine, source_table, source_db, fn)

            if df is not None:
                if_exists_mode = 'append' if use_incremental else 'replace'
                rows = _write_to_target_table(df, engine, table_name, psql_insert_copy, if_exists_mode=if_exists_mode)
                row_count = rows
                total_rows += rows
                log_table_prepared(table_name)

            if tablero_name == "siomaavs" and source_table and row_count > 0:
                _enrich_siomaavs(engine, table_name)
        else:
            log_info("[SIOMAA] Usando API")
            target_engine = engine
            if query_name.lower() == "patentamientos":
                target_engine = get_sioma_engine()
            load_engine = target_engine

            if use_incremental:
                try:
                    with target_engine.begin() as conn:
                        conn.execute(text(f'DELETE FROM public."{table_name}" WHERE "FECHA" >= :s'), {"s": inc_start_date})
                except Exception:
                    pass
                row_count = fetch_and_save_siomaa(
                    target_engine, table_name, psql_insert_copy,
                    start_date=inc_start_date, transform_func=local_transform
                )
            else:
                row_count = fetch_and_save_siomaa(
                    target_engine, table_name, psql_insert_copy,
                    transform_func=local_transform
                )

        if row_count > 0 and load_engine is not None:
            record_load(load_engine, table_name, status="ok", rows=row_count, source="siomaa")

        elapsed = time.time() - siomaa_start
        log_query_ok(query_name, row_count, _format_elapsed(elapsed))
        total_tables += 1

    _handle_siomaa_drive_exports(engine, config)

    return {'tables': total_tables, 'rows': total_rows, 'elapsed': '0s', 'errors': errors}
