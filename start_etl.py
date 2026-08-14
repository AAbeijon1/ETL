#!/usr/bin/env python3
"""Start all ETL synchronizations.

Habilita el cron del scheduler, resetea el estado a vacío
(para forzar ejecución completa) y limpia locks huérfanos.
"""

import os
import sys
import json
import signal
import pathlib
import subprocess

BASE_DIR = pathlib.Path("/srv/etl")
LOCK_DIR = BASE_DIR / ".locks"
STATE_FILE = LOCK_DIR / "scheduler_state.json"
BACKUP_FILE = LOCK_DIR / "scheduler_state.backup"

SCHEDULER_PATTERN = r'scheduler[.]py'
ETL_PATTERN = r'main[.]py'

# Línea canónica del scheduler para crear si no existe
SCHEDULER_CRON_LINE = '* * * * * cd /srv/etl && .venv/bin/python scheduler.py >> /srv/etl/cron_scheduler.log 2>&1'


def _log(msg):
    print(f"  {msg}")


def _get_crontab():
    try:
        r = subprocess.run(['crontab', '-l'], capture_output=True, text=True, timeout=10)
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""


def _set_crontab(content):
    try:
        r = subprocess.run(['crontab', '-'], input=content, capture_output=True, text=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return False


def _find_pids(pattern, exclude_pattern=None):
    try:
        r = subprocess.run(['pgrep', '-f', pattern], capture_output=True, text=True, timeout=10)
        if r.returncode != 0:
            return set()
        pids = set(int(p) for p in r.stdout.strip().split() if p.strip())

        if exclude_pattern and pids:
            to_remove = set()
            for pid in pids:
                try:
                    cmdline = pathlib.Path(f'/proc/{pid}/cmdline').read_text().replace('\0', ' ')
                    if exclude_pattern in cmdline:
                        to_remove.add(pid)
                except OSError:
                    pass
            pids -= to_remove

        return pids
    except Exception:
        return set()


def _kill_pids(pids, sig=signal.SIGTERM):
    for pid in pids:
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            pass


def main():
    print("=" * 55)
    print("  START ETL \u2014 Iniciando sincronizaciones")
    print("=" * 55)

    # ── 1. Habilitar cron ────────────────────────────────────────
    crontab = _get_crontab()
    lines = crontab.splitlines()

    commented_idx = None
    active_idx = None
    for i, line in enumerate(lines):
        if 'scheduler.py' not in line:
            continue
        if line.strip().startswith('#'):
            commented_idx = i
        else:
            active_idx = i

    if active_idx is not None:
        _log("[INFO] Cron del scheduler ya est\u00e1 habilitado.")
    elif commented_idx is not None:
        raw = lines[commented_idx].lstrip('#').strip()
        lines[commented_idx] = raw
        if _set_crontab('\n'.join(lines) + '\n'):
            _log("[OK] Cron del scheduler HABILITADO")
        else:
            _log("[ERROR] No se pudo modificar el crontab")
            sys.exit(1)
    else:
        lines.append('')
        lines.append('# ETL Cron Jobs - Sequential Scheduler')
        lines.append(SCHEDULER_CRON_LINE)
        if _set_crontab('\n'.join(lines) + '\n'):
            _log("[OK] Cron del scheduler creado desde cero")
        else:
            _log("[ERROR] No se pudo crear el crontab")
            sys.exit(1)

    # ── 2. Resetear estado del scheduler ─────────────────────────
    STATE_FILE.write_text('{}\n')
    _log("[OK] scheduler_state.json reseteado a vac\u00edo "
         "(todas las tareas pendientes)")

    if BACKUP_FILE.exists():
        BACKUP_FILE.unlink()
        _log("[INFO] Backup de estado anterior eliminado")

    # ── 3. Limpiar locks huérfanos ───────────────────────────────
    cleaned = 0
    if LOCK_DIR.exists():
        for f in sorted(LOCK_DIR.iterdir()):
            if f.name.endswith('.lock'):
                f.unlink()
                cleaned += 1
                _log(f"[LOCK] Eliminado: {f.name}")

    # ── 4. Verificar procesos zombies ────────────────────────────
    zombies = (
        _find_pids(SCHEDULER_PATTERN)
        | _find_pids(ETL_PATTERN, exclude_pattern='backend/')
    )
    if zombies:
        _log(f"[WARN] Procesos remanentes detectados: {sorted(zombies)}")
        print()
        answer = input("  \u00bfMatarlos antes de continuar? [S/n]: ").strip().lower()
        if answer in ('', 's', 'si', 'y', 'yes'):
            _kill_pids(zombies, signal.SIGKILL)
            _log("[OK] Procesos remanentes eliminados")
        else:
            _log("[WARN] Procesos remanentes contin\u00faan ejecut\u00e1ndose")

    print(f"\n  [START] Completo. En el pr\u00f3ximo minuto cron ejecutar\u00e1 "
          f"el scheduler.\n")


if __name__ == "__main__":
    main()
