import gc
import os
import re
import time
import pandas as pd
from datetime import date, timedelta
from dotenv import load_dotenv
from smbclient import register_session, open_file

from lib.etl_shared import EMPRESAS, clean_name, _format_elapsed, load_local_transformer
from lib.sap_conn import get_query_from_manager, execute_query_to_df_chunks
from lib.transformer import transform_global
from lib.etl_logger import (
    log_query_start, log_table_mapping, log_table_prepared,
    log_source_progress, log_query_ok, log_query_skip, log_info,
    log_incremental, log_export_ok
)

load_dotenv('conf/cifs.env')

CIFS_USER = os.getenv('CIFS_USER', '')
CIFS_PASSWORD = os.getenv('CIFS_PASSWORD', '')


def _register_session(server):
    register_session(
        server,
        username=CIFS_USER,
        password=CIFS_PASSWORD
    )


def _upload_file(local_bytes, smb_full_path):
    with open_file(smb_full_path, mode='wb') as f:
        f.write(local_bytes)


def _export_to_txt(df, columns, separator):
    try:
        missing = [c for c in columns if c not in df.columns]
        if missing:
            log_info(f"[EXPORT] Faltan columnas: {missing}")
            return None
        df_out = df[columns]
        buf = df_out.to_csv(sep=separator, index=False, header=False)
        return buf.encode('utf-8')
    except Exception as e:
        log_info(f"[EXPORT] Error: {e}")
        return None


def process_cifs_tablero(engine, config, tablero_name, query_filter=None, incremental_mode=False):
    cifs_queries = config.get("cifs_queries", [])
    if not cifs_queries:
        return {'queries': 0, 'rows': 0, 'elapsed': '0s', 'errors': []}

    if incremental_mode:
        log_info("[INCREMENTAL] Activado - usando fechas reducidas")

    local_transform = load_local_transformer(tablero_name)
    total_queries = 0
    total_rows = 0
    errors = []

    for q in cifs_queries:
        query_name = q["query"] if isinstance(q, dict) else q
        table_name = q.get("table_name", clean_name(query_name)) if isinstance(q, dict) else clean_name(query_name)

        export_columns = q.get("columns", ["DistNumber", "MODELO", "U_N_MOTOR"])
        separator = q.get("separator", "|")
        cifs_share = q.get("cifs_share", "")
        output_file = q.get("output_file", "VINES.txt")

        if query_filter and query_filter.lower() not in query_name.lower():
            log_query_skip(query_name, f"no coincide con filtro '{query_filter}'")
            continue

        log_query_start(query_name, "CIFS")
        log_table_mapping(query_name, table_name)
        query_start = time.time()

        inc_start_date = None
        inc_end_date = None
        has_incremental = isinstance(q, dict) and "incremental" in q
        use_incremental = incremental_mode or has_incremental

        if has_incremental:
            inc_conf = q["incremental"]
            lookback = inc_conf.get("lookback_days", 2)
            end = date.today()
            start = end - timedelta(days=lookback)
            inc_start_date = start.strftime('%Y%m%d')
            inc_end_date = end.strftime('%Y%m%d')

        if use_incremental and inc_start_date and inc_end_date:
            log_incremental(query_name, inc_start_date, inc_end_date)

        match = re.match(r'^//([^/]+)/(.+)$', cifs_share)
        if not match:
            errors.append(f"Formato de share invalido: {cifs_share}")
            continue
        server = match.group(1).rstrip('.')
        share_name = match.group(2)

        _register_session(server)
        smb_remote_path = f"\\\\{server}\\{share_name}\\{output_file}"

        all_chunks = []
        empresa_rows = {}
        has_data = False

        for empresa in EMPRESAS:
            query_sql = get_query_from_manager(empresa, query_name)
            if not query_sql:
                continue

            empresa_total = 0
            for df_chunk in execute_query_to_df_chunks(empresa, query_sql, chunk_size=5000, start_date=inc_start_date, end_date=inc_end_date):
                if df_chunk is not None and not df_chunk.empty:
                    has_data = True
                    df_chunk['CompanyDB'] = empresa
                    df_chunk = transform_global(df_chunk, empresa)
                    if local_transform:
                        df_chunk = local_transform(df_chunk)
                    all_chunks.append(df_chunk)
                    empresa_total += len(df_chunk)
                    del df_chunk
                    gc.collect()

            suffix = f"(incremental)" if use_incremental else ""
            log_source_progress(empresa, empresa_total, suffix)
            if empresa_total > 0:
                empresa_rows[empresa] = empresa_total
            time.sleep(0.5)

        if has_data:
            try:
                df_all = pd.concat(all_chunks, ignore_index=True)
                log_table_prepared(table_name, len(df_all))
                data_bytes = _export_to_txt(df_all, export_columns, separator)
                if data_bytes:
                    try:
                        _upload_file(data_bytes, smb_remote_path)
                        log_export_ok("CIFS", f"{cifs_share}/{output_file}", len(df_all))
                    except Exception as e:
                        backup_path = os.path.join(os.getcwd(), f"VINES_{table_name}_BACKUP.txt")
                        with open(backup_path, 'wb') as f:
                            f.write(data_bytes)
                        log_info(f"[CIFS] Error SMB: {e}")
                        log_info(f"[CIFS] Escrito localmente: {backup_path}")
                        errors.append(str(e))
                total_rows += len(df_all)
                del df_all
            except Exception as e:
                log_info(f"[ERROR] Export TXT: {e}")
                errors.append(str(e))
            finally:
                del all_chunks
                gc.collect()
        else:
            log_info("[CIFS] Sin datos para exportar")

        elapsed = time.time() - query_start
        log_query_ok(query_name, total_rows or 0, _format_elapsed(elapsed))
        total_queries += 1
        time.sleep(1.5)

    gc.collect()
    return {'queries': total_queries, 'rows': total_rows, 'elapsed': '0s', 'errors': errors}
