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

from sqlalchemy import text

MAX_LIMIT = 1000


def get_date_ranges(start_date_str, end_date_str, days_per_block=30):
    """Genera rangos de fechas para batching."""
    start = datetime.strptime(start_date_str, '%Y-%m-%d')
    end = datetime.strptime(end_date_str, '%Y-%m-%d')
    curr = start
    while curr <= end:
        c_end = min(curr + timedelta(days=days_per_block - 1), end)
        yield curr.strftime('%Y-%m-%d'), c_end.strftime('%Y-%m-%d')
        curr = c_end + timedelta(days=1)


def fetch_depc_batch(f_desde, f_hasta, estado=None, limit=1000):
    """Obtiene un batch de pedidos desde la API.
    
    Args:
        f_desde: Fecha desde (YYYY-MM-DD)
        f_hasta: Fecha hasta (YYYY-MM-DD)
        estado: ID del estado (si None, no filtra por estado)
        limit: Límite de registros por request
    """
    api_key = os.getenv('DEPC_API_KEY', '')
    url = "https://pedidos.motomel.com.ar/api/motomel/reporte/pedidos"
    
    headers = {
        "X-API-KEY": api_key
    }
    
    params = {
        "limit": limit,
        "fecha_desde": f_desde,
        "fecha_hasta": f_hasta,
    }
    
    if estado is not None:
        params["estado"] = estado
    
    try:
        r = requests.get(url, headers=headers, params=params, timeout=60)
        if r.status_code == 200:
            data = r.json()
            return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': data, 'success': True}
        else:
            return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'status': r.status_code}
    except Exception as e:
        return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'error': str(e)}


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


def fetch_and_save_depc(engine, table_name, psql_method, start_date=None, end_date=None,
                        estado=None, transform_func=None):
    if not start_date:
        start_date = "2026-01-01"
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')

    is_initial_load = (start_date == "2026-01-01")

    log_info(f"[API DEPC] Descargando {'total' if is_initial_load else 'incremental'} desde {start_date}...")

    date_ranges = list(get_date_ranges(start_date, end_date))
    log_info(f"[API DEPC] Bloques a procesar: {len(date_ranges)}")

    results = []
    for f_desde, f_hasta in date_ranges:
        result = fetch_depc_batch(f_desde, f_hasta, estado=estado)
        results.append(result)

    first_batch = True
    total_records = 0

    for r in results:
        if not r.get('success') or not r.get('data'):
            if r.get('status'):
                log_batch_err("DEPC", r['f_desde'], f"Status {r['status']}")
            elif r.get('error'):
                log_batch_err("DEPC", r['f_desde'], r['error'])
            continue

        data = r['data']
        pedidos = data.get('data', [])

        if not pedidos:
            log_batch_warn("DEPC", r['f_desde'], r['f_hasta'])
            continue

        df_batch = pd.DataFrame([normalize_pedido(p) for p in pedidos])

        if 'fecha' in df_batch.columns:
            df_batch['fecha'] = df_batch['fecha'].str.split('T').str[0]

        df_batch.columns = [c.upper() for c in df_batch.columns]

        if transform_func:
            df_batch = transform_func(df_batch)

        mode = 'replace' if (is_initial_load and first_batch) else 'append'

        if mode == 'replace':
            with engine.begin() as conn:
                conn.execute(text(f'DROP VIEW IF EXISTS "{table_name}_Detalle" CASCADE'))
                conn.execute(text(f'DROP TABLE IF EXISTS "{table_name}" CASCADE'))

        try:
            with engine.begin() as conn:
                df_batch.to_sql(
                    table_name,
                    con=conn,
                    if_exists='append' if mode == 'append' else 'fail',
                    index=False,
                    method=psql_method,
                    chunksize=5000
                )
        except Exception as e:
            logger.error(f"[ERROR] Fallo carga transaccional para {table_name}: {e}")
            raise

        log_batch("DEPC", r['f_desde'], r['f_hasta'], len(pedidos))
        total_records += len(pedidos)
        del df_batch
        gc.collect()
        first_batch = False

    if is_initial_load and total_records > 0:
        view_sql = f'''
        CREATE OR REPLACE VIEW "{table_name}_Detalle" AS
        SELECT 
            p."ID" as pedido_id,
            p."CLIENTE",
            p."ESTADO",
            p."VENDEDOR",
            p."FECHA",
            p."TOTAL",
            p."CANTIDAD_UNIDADES",
            p."AREA",
            json_array_elements(p."DETALLES"::json)->>'producto' as producto,
            json_array_elements(p."DETALLES"::json)->>'nombre_modelo' as modelo,
            json_array_elements(p."DETALLES"::json)->>'codigo_sap' as codigo_sap,
            (json_array_elements(p."DETALLES"::json)->>'cantidad')::int as cantidad,
            (json_array_elements(p."DETALLES"::json)->>'subtotal')::numeric as subtotal
        FROM "{table_name}" p
        '''
        with engine.begin() as conn:
            conn.execute(text(view_sql))
        log_info(f"[OK] View {table_name}_Detalle creada ({total_records} filas)")

    log_source_total("DEPC", total_records)
    return total_records