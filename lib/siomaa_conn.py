import asyncio
import aiohttp
import os
import time
import requests
import pandas as pd
import gc
from datetime import datetime, timedelta
from dotenv import load_dotenv
from lib.etl_logger import log_batch, log_batch_warn, log_batch_err, log_source_total, log_info

load_dotenv('conf/siomaa.env')

MAX_CONCURRENT_REQUESTS = 5
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5

def get_date_ranges(start_date_str, end_date_str):
    start = datetime.strptime(start_date_str, '%Y-%m-%d')
    end = datetime.strptime(end_date_str, '%Y-%m-%d')
    curr = start
    while curr <= end:
        c_end = min(curr + timedelta(days=29), end)
        yield curr.strftime('%Y-%m-%d'), c_end.strftime('%Y-%m-%d')
        curr = c_end + timedelta(days=1)


async def fetch_batch_async(session, semaphore, f_desde, f_hasta, u, p):
    """Hace una request async a la API de Siomaa."""
    url = f"https://siomaa.com/V2/aPI/MotosApi/ObtenerPatentamientos?FechaDesde={f_desde}&FechaHasta={f_hasta}&Usuario={u}&Password={p}"
    async with semaphore:
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=60)) as r:
                if r.status == 200:
                    batch = await r.json()
                    return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': batch, 'success': True}
                else:
                    return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'status': r.status}
        except Exception as e:
            return {'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'error': str(e)}


async def fetch_all_batches_async(date_ranges, siomaa_user, siomaa_password):
    """Ejecuta múltiples requests en paralelo (no usado actualmente)."""
    u, p = siomaa_user, siomaa_password
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    
    async with aiohttp.ClientSession() as session:
        tasks = [
            fetch_batch_async(session, semaphore, f_desde, f_hasta, u, p)
            for f_desde, f_hasta in date_ranges
        ]
        results = await asyncio.gather(*tasks)
    return results


def fetch_and_save_siomaa(engine, table_name, psql_method, start_date=None, upsert_callback=None, transform_func=None):
    import logging
    logger = logging.getLogger(__name__)
    if not start_date:
        start_date = "2021-01-01"

    end_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    is_initial_load = (start_date == "2021-01-01")

    log_info(f"[API SIOMAA] Descargando {'total' if is_initial_load else 'incremental'} desde {start_date}...")

    date_ranges = list(get_date_ranges(start_date, end_date))
    total_ranges = len(date_ranges)
    log_info(f"[API SIOMAA] Bloques a procesar: {total_ranges}")
    results = []
    for f_desde, f_hasta in date_ranges:
        url = f"https://siomaa.com/V2/aPI/MotosApi/ObtenerPatentamientos?FechaDesde={f_desde}&FechaHasta={f_hasta}&Usuario={os.getenv('SIOMAA_USER','')}&Password={os.getenv('SIOMAA_PASSWORD','')}"
        success = False
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                r = requests.get(url, timeout=60)
                if r.status_code == 200:
                    data = r.json()
                    results.append({'f_desde': f_desde, 'f_hasta': f_hasta, 'data': data, 'success': True})
                    success = True
                    break
                else:
                    last_error = f"Status {r.status_code}"
                    if attempt < MAX_RETRIES - 1:
                        time.sleep(RETRY_DELAY_SECONDS)
            except Exception as e:
                last_error = str(e)
                if attempt < MAX_RETRIES - 1:
                    log_info(f"[RETRY] {f_desde} intento {attempt+1}/{MAX_RETRIES}: {e}")
                    time.sleep(RETRY_DELAY_SECONDS)
        if not success:
            results.append({'f_desde': f_desde, 'f_hasta': f_hasta, 'data': None, 'success': False, 'error': last_error})

    results_sorted = sorted([r for r in results if r.get('success') and r.get('data')],
                            key=lambda x: x['f_desde'])

    first_batch = True
    total_records = 0

    for r in results_sorted:
        batch = r['data']
        f_desde = r['f_desde']
        f_hasta = r['f_hasta']

        if batch:
            df_batch = pd.DataFrame(batch)
            df_batch.columns = [c.upper() for c in df_batch.columns]
            if 'FECHA' in df_batch.columns:
                df_batch['FECHA'] = df_batch['FECHA'].str.split('T').str[0]

            if transform_func:
                df_batch = transform_func(df_batch)

            if upsert_callback:
                upsert_callback(df_batch, engine, table_name, df_batch.columns)
            else:
                mode = 'replace' if (is_initial_load and first_batch) else 'append'
                try:
                    with engine.begin() as conn:
                        df_batch.to_sql(
                            table_name,
                            con=conn,
                            if_exists=mode,
                            index=False,
                            method=psql_method,
                            chunksize=5000
                        )
                except Exception as e:
                    logger.error(f"[ERROR] Fallo carga transaccional para {table_name}: {e}")
                    raise

            log_batch("SIOMAA", f_desde, f_hasta, len(batch))
            total_records += len(batch)
            del df_batch
            gc.collect()
            first_batch = False
        else:
            log_batch_warn("SIOMAA", f_desde, f_hasta)

    errors = [r for r in results if not r.get('success')]
    if errors:
        for e in errors:
            if 'status' in e:
                log_batch_err("SIOMAA", e['f_desde'], f"Status {e['status']}")
            elif 'error' in e:
                log_batch_err("SIOMAA", e['f_desde'], e['error'])

    log_source_total("SIOMAA", total_records)

    return total_records


def fetch_and_save_siomaa_legacy(engine, table_name, psql_method, start_date=None, upsert_callback=None):
    """Versión secuencial original - mantenida por compatibilidad."""
    if not start_date:
        start_date = "2021-01-01"
    
    end_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    u, p = os.getenv("SIOMAA_USER",""), os.getenv("SIOMAA_PASSWORD","")
    
    is_initial_load = (start_date == "2021-01-01")
    first_batch = True

    print(f"    - [API SIOMAA] Iniciando descarga {'total' if is_initial_load else 'incremental'} desde {start_date}...")
    for f_desde, f_hasta in get_date_ranges(start_date, end_date):
        url = f"https://siomaa.com/V2/aPI/MotosApi/ObtenerPatentamientos?FechaDesde={f_desde}&FechaHasta={f_hasta}&Usuario={u}&Password={p}"
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200:
                batch = r.json()
                if batch:
                    df_batch = pd.DataFrame(batch)
                    df_batch.columns = [c.upper() for c in df_batch.columns]
                    if 'FECHA' in df_batch.columns:
                        df_batch['FECHA'] = df_batch['FECHA'].str.split('T').str[0]
                    
                    if upsert_callback:
                        upsert_callback(df_batch, engine, table_name, df_batch.columns)
                    else:
                        mode = 'replace' if (is_initial_load and first_batch) else 'append'
                        df_batch.to_sql(
                            table_name, 
                            engine, 
                            if_exists=mode, 
                            index=False, 
                            method=psql_method,
                            chunksize=5000
                        )
                    
                    print(f"      > [OK] {f_desde} al {f_hasta}: {len(batch)} registros procesados.")
                    del df_batch
                    gc.collect()
                    first_batch = False
            else:
                print(f"      > [WARN] Status {r.status_code} en {f_desde}")
        except Exception as e:
            print(f"      > [ERR] {f_desde}: {e}")