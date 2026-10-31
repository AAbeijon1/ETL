#!/usr/bin/env python3
"""Full reload semanal de la cadena SIOMAA.

Causa: la API de Siomaa incorpora registros con FECHA pasada durante ~60 días
y el incremental diario (lookback 3) no los vuelve a buscar, por lo que los
meses recientes quedaban con subconteo. Este runner recrea:
  1. siomaa.patentamientos                     (descarga completa desde la API)
  2. tiers.patentamientos_tiers                (full + transformer tiers + refresh MVs)
  3. siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA (full + enrich VINNES + exports Drive/GS)

Lock propio. Mientras corre, difiere siomaavs_inc/tiers_inc en scheduler_state.json
(no usan lock de pipeline) para que no pisen las tablas a mitad de rebuild.
"""
import sys
import os
import json
import time
import pathlib
import threading
from datetime import datetime

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

LOCK_DIR = BASE_DIR / ".locks"
LOCK_FILE = LOCK_DIR / "etl_siomaa_full.lock"
LOCK_EXPIRATION_MINUTES = 240  # el reload completo dura ~30 min; margen amplio
STATE_FILE = LOCK_DIR / "scheduler_state.json"
# Tareas del scheduler que escriben sobre la misma cadena SIOMAA y no comparten
# lock de pipeline con este runner: siomaa (diario 00-06, escribe patentamientos),
# siomaavs_inc y tiers_inc (horarias, escriben las tablas derivadas).
DEFERRED_JOBS = ("siomaa", "siomaavs_inc", "tiers_inc")

from lib.etl_logger import log_tablero_start, log_info
from lib.etl_pg import psql_insert_copy
from lib.pg_conn import get_pg_engine
from lib.siomaa_conn import fetch_and_save_siomaa
from lib.etl_siomal import (
    get_sioma_engine, get_siomaavs_engine,
    _read_from_source_table, _enrich_siomaavs, _handle_siomaa_drive_exports,
)
from lib.etl_config import load_tablero_config
from lib.etl_shared import load_local_transformer
from sqlalchemy import text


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


def defer_hourly_jobs():
    """Pisa last_run de siomaa/siomaavs_inc/tiers_inc a futuro para que el scheduler
    no los corra durante el reload (no usan lock de pipeline). Devuelve los
    valores originales para restaurarlos al final."""
    original = {}
    try:
        with open(STATE_FILE) as f:
            state = json.load(f)
    except Exception as e:
        log_info(f"[WARN] No se pudo leer scheduler_state: {e}")
        return original
    future = time.time() + 7200
    for job in DEFERRED_JOBS:
        if job in state:
            original[job] = state[job]
        state[job] = future
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2)
        log_info(f"[DEFER] {', '.join(DEFERRED_JOBS)} diferidos 2h ({', '.join(original.keys())})")
    except Exception as e:
        log_info(f"[WARN] No se pudo diferir: {e}")
    return original


def keep_deferred(original, stop_event):
    """Re-afirma los timestamps futuros cada 60s: el scheduler reescribe
    scheduler_state.json tras cada tick y podría pisar un write puntual.
    Despierta cada 1s para detectar stop_event rápido (evita que un último
    reafirmado pise el restore_hourly_jobs del finally)."""
    future = time.time() + 7200
    counter = 0
    while not stop_event.is_set():
        time.sleep(1)
        counter += 1
        if counter < 60:
            continue
        counter = 0
        try:
            with open(STATE_FILE) as f:
                state = json.load(f)
        except Exception:
            continue
        modified = False
        if all(state.get(job, 0) >= future for job in DEFERRED_JOBS):
            continue
        for job in DEFERRED_JOBS:
            state[job] = future
            modified = True
        if modified:
            try:
                with open(STATE_FILE, "w") as f:
                    json.dump(state, f, indent=2)
                log_info("[DEFER] reafirmado en scheduler_state.json")
            except Exception as e:
                log_info(f"[WARN] No se pudo reafirmar: {e}")


def restore_hourly_jobs(original):
    if not original:
        return
    try:
        with open(STATE_FILE) as f:
            state = json.load(f)
    except Exception as e:
        log_info(f"[WARN] No se pudo restaurar scheduler_state: {e}")
        return
    for job, val in original.items():
        state[job] = val
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2)
        log_info(f"[RESTORE] {', '.join(original.keys())} restaurados al valor original")
    except Exception as e:
        log_info(f"[WARN] No se pudo restaurar: {e}")


def step1_patentamientos(engine_siomaa):
    log_info("PASO 1/3: Full reload siomaa.patentamientos desde API...")
    with engine_siomaa.begin() as c:
        c.execute(text('TRUNCATE TABLE public.patentamientos'))
    n = fetch_and_save_siomaa(engine_siomaa, 'patentamientos', psql_insert_copy, start_date='2021-01-02')
    log_info(f"  patentamientos cargados: {n} filas")
    if not n:
        raise RuntimeError("API SIOMAA devolvió 0 filas en el full reload: ABORTO para no propalar un vaciado a tiers/siomaavs")
    return n


def refresh_existing_mvs(engine_tiers):
    """Refresca solo las MVs que existen; omite con WARN las que falten."""
    with engine_tiers.connect() as c:
        existing_mvs = {r[0] for r in c.execute(text(
            "SELECT matviewname FROM pg_matviews WHERE schemaname = 'public'"
        ))}
    for mv in ['mv_patentamiento_fecha', 'mv_stock_base', 'mv_market_share_mensual']:
        if mv not in existing_mvs:
            log_info(f"  [WARN] MV {mv} no existe en tiers; se omite el REFRESH")
            continue
        with engine_tiers.begin() as c:
            c.execute(text(f'REFRESH MATERIALIZED VIEW "{mv}"'))
        log_info(f"  MV {mv} refrescada")


def step2_tiers(engine_tiers, engine_siomaa):
    log_info("PASO 2/3: Rebuild tiers.patentamientos_tiers full...")
    transform_tiers = load_local_transformer('tiers')
    df = _read_from_source_table(engine_siomaa, 'patentamientos', 'siomaa', transform_tiers)
    if df is None or df.empty:
        raise RuntimeError("patentamientos vacío al leer para tiers: ABORTO")
    log_info(f"  leido siomaa.patentamientos: {len(df)} filas")
    with engine_tiers.begin() as c:
        c.execute(text('TRUNCATE TABLE public.patentamientos_tiers CASCADE'))
    log_info("  truncada patentamientos_tiers (CASCADE; MVs con datos viejos hasta el REFRESH posterior)")
    with engine_tiers.begin() as c:
        df.to_sql('patentamientos_tiers', con=c, if_exists='append', index=False,
                  method=psql_insert_copy, chunksize=5000)
    log_info(f"  patentamientos_tiers: {len(df)} filas")
    del df
    refresh_existing_mvs(engine_tiers)


def step3_siomaavs(engine_siomaavs, engine_siomaa):
    log_info("PASO 3/3: Rebuild siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA full...")
    transform_svs = load_local_transformer('siomaavs')
    df = _read_from_source_table(engine_siomaa, 'patentamientos', 'siomaa', transform_svs)
    if df is None or df.empty:
        raise RuntimeError("patentamientos vacío al leer para siomaavs: ABORTO")
    log_info(f"  leido siomaa.patentamientos: {len(df)} filas")
    with engine_siomaavs.begin() as c:
        c.execute(text('TRUNCATE TABLE public."PATENTAMIENTOS_VINNES_ENRIQUECIDA"'))
    with engine_siomaavs.begin() as c:
        df.to_sql('PATENTAMIENTOS_VINNES_ENRIQUECIDA', con=c, if_exists='append', index=False,
                  method=psql_insert_copy, chunksize=5000)
    log_info(f"  PATENTAMIENTOS_VINNES_ENRIQUECIDA: {len(df)} filas")
    del df
    log_info("  Enriquecimiento con VINNES...")
    _enrich_siomaavs(engine_siomaavs, 'PATENTAMIENTOS_VINNES_ENRIQUECIDA')
    log_info("  Enrichment completo | exports Drive/GS...")
    config_svs = load_tablero_config('siomaavs')
    _handle_siomaa_drive_exports(engine_siomaavs, config_svs)


def main():
    if not check_lock():
        sys.exit(0)
    acquire_lock()
    original_state = {}
    stop_event = threading.Event()
    keeper = None
    try:
        start = time.time()
        log_tablero_start("siomaa_full")
        original_state = defer_hourly_jobs()
        keeper = threading.Thread(target=keep_deferred, args=(original_state, stop_event), daemon=True)
        keeper.start()

        engine_siomaa = get_sioma_engine()
        step1_patentamientos(engine_siomaa)

        engine_tiers = get_pg_engine('tiers')
        step2_tiers(engine_tiers, engine_siomaa)

        engine_siomaavs = get_siomaavs_engine()
        step3_siomaavs(engine_siomaavs, engine_siomaa)

        log_info(f"Duracion: {time.time() - start:.0f}s")
        log_info("DONE")
    except Exception as e:
        log_info(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        stop_event.set()
        if keeper and keeper.is_alive():
            keeper.join(timeout=2)
        restore_hourly_jobs(original_state)
        release_lock()


if __name__ == "__main__":
    main()