import os
import gc
import logging
import requests
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from lib.etl_logger import log_batch, log_batch_warn, log_batch_err, log_source_total, log_info

logger = logging.getLogger(__name__)

load_dotenv('conf/depc.env')

from sqlalchemy import text, inspect

MAX_LIMIT = 1000

DETALLE_FILTRADO_TABLE = "Detalle_Pedidos_Filtrados"
EXCLUDE_MODELOS = ("FLETE", "FLETES", "BAULERA", "VARIOS")
STG_SUFFIX = "__stg"
OLD_SUFFIX = "__old"


def get_date_ranges(start_date_str, end_date_str, days_per_block=30):
    """Genera rangos de fechas para batching."""
    start = datetime.strptime(start_date_str, '%Y-%m-%d')
    end = datetime.strptime(end_date_str, '%Y-%m-%d')
    curr = start
    while curr <= end:
        c_end = min(curr + timedelta(days=days_per_block - 1), end)
        yield curr.strftime('%Y-%m-%d'), c_end.strftime('%Y-%m-%d')
        curr = c_end + timedelta(days=1)


DEFAULT_BASE_URL = "https://pedidos.motomel.com.ar"


def fetch_depc_batch(f_desde, f_hasta, estado=None, limit=1000, base_url=None, api_key='', page=1):
    """Obtiene un batch de pedidos desde la API.
    
    Args:
        f_desde: Fecha desde (YYYY-MM-DD)
        f_hasta: Fecha hasta (YYYY-MM-DD)
        estado: ID del estado (si None, no filtra por estado)
        limit: Límite de registros por request
        base_url: Host base de la API (por defecto Motomel)
        api_key: API key de la empresa (por defecto DEPC_API_KEY)
        page: Número de página (paginación)
    """
    api_key = api_key or os.getenv('DEPC_API_KEY', '')
    base = (base_url or DEFAULT_BASE_URL).rstrip('/')
    url = f"{base}/api/motomel/reporte/pedidos"
    
    headers = {
        "X-API-KEY": api_key
    }
    
    params = {
        "limit": limit,
        "fecha_desde": f_desde,
        "fecha_hasta": f_hasta,
        "page": page,
    }
    
    if estado is not None:
        params["estado"] = estado
    
    try:
        r = requests.get(url, headers=headers, params=params, timeout=60)
        if r.status_code == 200:
            data = r.json()
            return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': data, 'success': True, 'page': page}
        else:
            return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'status': r.status_code, 'page': page}
    except Exception as e:
        return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'error': str(e), 'page': page}


def _clean_unicode(text):
    """Reemplaza caracteres Unicode problemáticos."""
    if not text:
        return text
    return text.replace('\xa0', ' ').replace('\u00a0', ' ')


def normalize_pedido(row):
    """Normaliza un registro de pedido para DataFrame."""
    import json
    detalles_json = row.get('detalles', [])
    detalles_text = json.dumps(detalles_json, ensure_ascii=False) if detalles_json else None
    detalles_text = _clean_unicode(detalles_text)
    
    return {
        'id': row.get('id'),
        'cliente': _clean_unicode(row.get('cliente')),
        'estado': _clean_unicode(row.get('estado')),
        'vendedor': _clean_unicode(row.get('vendedor')),
        'fecha': row.get('fecha'),
        'total': row.get('total'),
        'cantidad_unidades': row.get('cantidad_unidades'),
        'area': _clean_unicode(row.get('area')),
        'detalles': detalles_text
    }


def rebuild_detalle_filtrado(engine, view_name):
    """Reconstruye la tabla filtrada (solo motos) desde la vista desanidada.

    Misma metodología que la vista {table}_Detalle: se comparte entre todos los
    tableros DEPC (carros y contables) sin config por tablero.
    """
    exclude = ", ".join(f"'{m}'" for m in EXCLUDE_MODELOS)
    with engine.connect() as conn:
        exists = conn.execute(text(
            "SELECT EXISTS (SELECT 1 FROM information_schema.views "
            "WHERE table_schema = 'public' AND table_name = :v)"
        ), {"v": view_name}).scalar()
    if not exists:
        log_info(f"[DEPC] Vista {view_name} no encontrada, se omite {DETALLE_FILTRADO_TABLE}")
        return
    with engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS "{DETALLE_FILTRADO_TABLE}" CASCADE'))
        conn.execute(text(f'''
            CREATE TABLE "{DETALLE_FILTRADO_TABLE}" AS
            SELECT * FROM "{view_name}"
            WHERE modelo NOT IN ({exclude})
        '''))
    log_info(f"[OK] Tabla {DETALLE_FILTRADO_TABLE} reconstruida desde {view_name} (solo motos)")


def build_pedidos_view_sql(table_name, include_companydb):
    """SQL para la vista de-nidada de pedidos sobre la tabla base."""
    companydb_select = '\n            p."COMPANYDB",  ' if include_companydb else ''
    return f'''
        CREATE OR REPLACE VIEW "{table_name}_Detalle" AS
        SELECT
            p."ID" as pedido_id,
            p."CLIENTE",
            p."ESTADO",
            p."VENDEDOR",
            p."FECHA",
            p."TOTAL",
            p."CANTIDAD_UNIDADES",
            p."AREA",{companydb_select}
            json_array_elements(p."DETALLES"::json)->>'producto' as producto,
            json_array_elements(p."DETALLES"::json)->>'nombre_modelo' as modelo,
            json_array_elements(p."DETALLES"::json)->>'codigo_sap' as codigo_sap,
            (json_array_elements(p."DETALLES"::json)->>'cantidad')::int as cantidad,
            (json_array_elements(p."DETALLES"::json)->>'subtotal')::numeric as subtotal
        FROM "{table_name}" p
        '''


def atomic_swap_depc(engine, table_name, include_companydb):
    """Promueve la tabla staging a la vigente en UNA transaccion atómica.

    Los lectores ven el estado viejo completo o el nuevo completo; la tabla y su
    vista nunca faltan a mitad de carga. Maneja el first-run (sin tabla vigente).
    """
    old_name = f"{table_name}{OLD_SUFFIX}"
    stg_name = f"{table_name}{STG_SUFFIX}"
    insp = inspect(engine)
    live_exists = table_name in insp.get_table_names()
    with engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS "{old_name}" CASCADE'))
        conn.execute(text(f'DROP VIEW IF EXISTS "{table_name}_Detalle" CASCADE'))
        if live_exists:
            conn.execute(text(f'ALTER TABLE "{table_name}" RENAME TO "{old_name}"'))
        conn.execute(text(f'ALTER TABLE "{stg_name}" RENAME TO "{table_name}"'))
        conn.execute(text(build_pedidos_view_sql(table_name, include_companydb)))
        if live_exists:
            conn.execute(text(f'DROP TABLE "{old_name}" CASCADE'))
    log_info(f"[OK] Swap atómico: {stg_name} -> {table_name} (vista {table_name}_Detalle recreada)")


def fetch_and_save_depc(engine, table_name, psql_method, start_date=None, end_date=None,
                        estado=None, transform_func=None, base_url=None, api_key='',
                        companydb=None, reset=True, include_companydb=False):
    if not start_date:
        start_date = "2026-01-01"
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')

    is_initial_load = (start_date == "2026-01-01")
    api_key_final = api_key or os.getenv('DEPC_API_KEY', '')
    # Full loads van a una staging y al final el orquestador hace swap atómico;
    # así la tabla vigente y su vista nunca faltan a mitad de carga. Incremental
    # escribe directo sobre la vigente (el caller hizo el DELETE de ventana).
    target = f"{table_name}{STG_SUFFIX}" if is_initial_load else table_name

    log_info(f"[API DEPC] Descargando {'total (staging)' if is_initial_load else 'incremental'} desde {start_date}...")

    date_ranges = list(get_date_ranges(start_date, end_date))
    log_info(f"[API DEPC] Bloques a procesar: {len(date_ranges)}")

    total_records = 0
    failed_blocks = 0
    first_batch = True

    if is_initial_load and reset:
        with engine.begin() as conn:
            conn.execute(text(f'DROP TABLE IF EXISTS "{target}" CASCADE'))

    for f_desde, f_hasta in date_ranges:
        page = 1
        accumulated = 0
        total = None

        while True:
            result = fetch_depc_batch(f_desde, f_hasta, estado=estado, limit=MAX_LIMIT,
                                      base_url=base_url, api_key=api_key_final, page=page)

            if not result.get('success') or not result.get('data'):
                failed_blocks += 1
                if result.get('status'):
                    log_batch_err("DEPC", f_desde, f"Status {result['status']}")
                elif result.get('error'):
                    log_batch_err("DEPC", f_desde, result['error'])
                break

            data = result['data']
            pedidos = data.get('data', [])

            if not pedidos:
                if first_batch and page == 1:
                    log_batch_warn("DEPC", f_desde, f_hasta)
                break

            if total is None:
                total = data.get('recordsFiltered') or data.get('recordsTotal') or len(pedidos)

            df_batch = pd.DataFrame([normalize_pedido(p) for p in pedidos])

            if 'fecha' in df_batch.columns:
                df_batch['fecha'] = df_batch['fecha'].str.split('T').str[0]

            df_batch.columns = [c.upper() for c in df_batch.columns]

            if companydb:
                df_batch['COMPANYDB'] = companydb

            if transform_func:
                df_batch = transform_func(df_batch)

            mode = 'replace' if (is_initial_load and reset and first_batch) else 'append'

            try:
                with engine.begin() as conn:
                    df_batch.to_sql(
                        target,
                        con=conn,
                        if_exists='fail' if mode == 'replace' else 'append',
                        index=False,
                        method=psql_method,
                        chunksize=5000
                    )
            except Exception as e:
                logger.error(f"[ERROR] Fallo carga transaccional para {target}: {e}")
                raise

            log_batch("DEPC", f_desde, f_hasta, len(pedidos))
            total_records += len(pedidos)
            accumulated += len(pedidos)
            del df_batch
            gc.collect()
            first_batch = False

            if total and accumulated >= total:
                break
            page += 1

    log_source_total("DEPC", total_records)
    return total_records, failed_blocks