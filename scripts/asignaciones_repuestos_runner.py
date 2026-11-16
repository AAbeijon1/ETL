#!/usr/bin/env python3
"""Runner independiente para tablero asignaciones_repuestos.
Exporta "Qy Asignaciones (OV + Ofertas) -  REPUESTOS" desde SAP (LESA, RUTA6, MMSA)
a Google Drive como JSON. MELL EXCLUIDA: la query no existe en su Query Manager.
Misma metodologia que pendientes_repuestos: CompanyDB por empresa en cada chunk.
El QName difiere entre empresas por espacios (doble en LESA/MMSA, simple en RUTA6),
por eso se prueba tambien la variante con espacios normalizados.
Lock propio: no interfiere con otros pipelines.
"""
import sys
import os
import json
import gc
import re
import time
import pathlib
import pandas as pd
from datetime import datetime


BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

LOCK_DIR = BASE_DIR / ".locks"
LOCK_FILE = LOCK_DIR / "etl_asignaciones_repuestos.lock"
LOCK_EXPIRATION_MINUTES = 15
CONFIG_FILE = BASE_DIR / "tableros" / "asignaciones_repuestos" / "config.json"
EMPRESAS = ["LESA", "RUTA6", "MMSA"]


from lib.etl_logger import (
    log_tablero_start, log_info, log_source_progress,
    log_export_ok, log_export_start
)


def check_lock():
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    if LOCK_FILE.exists():
        content = LOCK_FILE.read_text().strip()
        if "|" in content:
            pid, ts_str = content.split("|")
            try:
                pid = int(pid)
                try:
                    os.kill(pid, 0)
                except OSError:
                    print(f"[LOCK] Proceso {pid} muerto, eliminando...")
                    LOCK_FILE.unlink(missing_ok=True)
                    return True
                try:
                    age_minutes = (datetime.now() - datetime.fromisoformat(ts_str)).total_seconds() / 60
                except (ValueError, TypeError):
                    age_minutes = 0
                if age_minutes > LOCK_EXPIRATION_MINUTES:
                    print(f"[LOCK] Lock expirado ({age_minutes:.0f} min), eliminando...")
                    LOCK_FILE.unlink(missing_ok=True)
                    return True
                print(f"[LOCK] Otra instancia en curso (PID {pid}). Saliendo.")
                return False
            except (ValueError, TypeError):
                LOCK_FILE.unlink(missing_ok=True)
                return True
    return True


def acquire_lock():
    LOCK_FILE.write_text(f"{os.getpid()}|{datetime.now().isoformat()}")


def release_lock():
    LOCK_FILE.unlink(missing_ok=True)


def get_query_variants(query_name):
    variants = [query_name]
    normalized = re.sub(r"\s+", " ", query_name).strip()
    if normalized not in variants:
        variants.append(normalized)
    return variants


def main():
    if not check_lock():
        sys.exit(0)
    acquire_lock()

    try:
        start = time.time()
        log_tablero_start("asignaciones_repuestos")

        if not CONFIG_FILE.exists():
            log_info(f"[ERROR] No existe {CONFIG_FILE}")
            return

        config = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
        query_name = config["query"]
        folder_id = config["drive_folder_id"]
        file_name = config["file_name"]

        log_export_start("DRIVE JSON", file_name)
        log_info(f"Query SAP: {query_name}")
        log_info(f"Folder Drive: {folder_id}")

        from lib.sap_conn import get_query_from_manager, execute_query_to_df_chunks
        from lib.transformer import transform_global
        from lib.etl_drive_export import upload_json_to_drive

        df_full = []
        for empresa in EMPRESAS:
            query_sql = None
            for variant in get_query_variants(query_name):
                query_sql = get_query_from_manager(empresa, variant)
                if query_sql:
                    if variant != query_name:
                        log_info(f"[INFO] {empresa}: query encontrada como '{variant}'")
                    break
            if not query_sql:
                log_info(f"[SKIP] {empresa}: query no encontrada")
                continue

            empresa_total = 0
            for df_chunk in execute_query_to_df_chunks(empresa, query_sql, chunk_size=5000):
                if df_chunk is not None and not df_chunk.empty:
                    df_chunk['CompanyDB'] = empresa
                    df_chunk = transform_global(df_chunk, empresa)
                    df_full.append(df_chunk)
                    empresa_total += len(df_chunk)

            log_source_progress(empresa, empresa_total)
            time.sleep(0.5)

        if df_full:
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
            total_filas = len(final_df)

            if upload_json_to_drive(final_df, folder_id, file_name):
                log_export_ok("DRIVE JSON", file_name, total_filas)
            else:
                log_info("[ERROR] Fallo la subida a Drive")

            del final_df
            del df_full
            gc.collect()
        else:
            log_info("[WARN] Sin datos de ninguna empresa")

        elapsed = time.time() - start
        log_info(f"Duracion: {elapsed:.1f}s")

    except Exception as e:
        log_info(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        release_lock()


if __name__ == "__main__":
    main()
