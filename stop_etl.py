#!/usr/bin/env python3
"""Stop all ETL synchronizations.

Deshabilita el cron del scheduler, mata procesos ETL activos
y limpia archivos de lock.
"""

import os
import sys
import time
import signal
import shutil
import pathlib
import subprocess

BASE_DIR = pathlib.Path("/srv/etl")
LOCK_DIR = BASE_DIR / ".locks"
STATE_FILE = LOCK_DIR / "scheduler_state.json"
BACKUP_FILE = LOCK_DIR / "scheduler_state.backup"
CRONTAB_BACKUP = pathlib.Path("/tmp/crontab.stop_etl.backup")

SCHEDULER_PATTERN = r'scheduler[.]py'
ETL_PATTERN = r'main[.]py'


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
    """Find PIDs by command-line regex pattern. Returns set of ints."""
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


def _wait_pids(pids, timeout=5):
    """Wait for processes to die. Returns remaining PIDs."""
    deadline = time.time() + timeout
    remaining = set(pids)
    while time.time() < deadline and remaining:
        for pid in list(remaining):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                remaining.discard(pid)
        if remaining:
            time.sleep(0.5)
    return remaining


def main():
    print("=" * 55)
    print("  STOP ETL \u2014 Deteniendo sincronizaciones")
    print("=" * 55)

    # ── 1. Deshabilitar cron ──────────────────────────────────────
    crontab = _get_crontab()
    lines = crontab.splitlines()

    scheduler_idx = None
    for i, line in enumerate(lines):
        if 'scheduler.py' in line and not line.strip().startswith('#'):
            scheduler_idx = i
            break

    if scheduler_idx is None:
        _log("[INFO] Cron del scheduler ya est\u00e1 deshabilitado o ausente.")
    else:
        CRONTAB_BACKUP.write_text(crontab)
        _log(f"[OK] Crontab respaldado en {CRONTAB_BACKUP}")

        lines[scheduler_idx] = '# ' + lines[scheduler_idx]
        if _set_crontab('\n'.join(lines) + '\n'):
            _log("[OK] Cron del scheduler DESHABILITADO")
        else:
            _log("[ERROR] No se pudo modificar el crontab")
            sys.exit(1)

    # ── 2. Respaldar estado del scheduler ────────────────────────
    if STATE_FILE.exists():
        shutil.copy2(str(STATE_FILE), str(BACKUP_FILE))
        _log(f"[OK] Estado respaldado: {BACKUP_FILE.name}")
    else:
        _log("[INFO] No hay scheduler_state.json para respaldar")

    # ── 3. Detener scheduler ──────────────────────────────────────
    pids = _find_pids(SCHEDULER_PATTERN)
    if pids:
        _log(f"[OK] Enviando SIGTERM a scheduler (PIDs: {sorted(pids)})")
        _kill_pids(pids, signal.SIGTERM)
        remaining = _wait_pids(pids, timeout=5)
        if remaining:
            _log(f"[OK] Forzando SIGKILL a scheduler (PIDs: {sorted(remaining)})")
            _kill_pids(remaining, signal.SIGKILL)
            _wait_pids(remaining, timeout=2)
        _log("[OK] Scheduler detenido")
    else:
        _log("[INFO] No hay proceso scheduler corriendo")

    # ── 4. Detener ETLs activos (excluye backend/) ──────────────
    pids = _find_pids(ETL_PATTERN, exclude_pattern='backend/')
    if pids:
        _log(f"[OK] Enviando SIGTERM a ETLs activos (PIDs: {sorted(pids)})")
        _kill_pids(pids, signal.SIGTERM)
        remaining = _wait_pids(pids, timeout=10)
        if remaining:
            _log(f"[OK] Forzando SIGKILL a ETLs (PIDs: {sorted(remaining)})")
            _kill_pids(remaining, signal.SIGKILL)
            _wait_pids(remaining, timeout=2)
        _log("[OK] ETLs detenidos")
    else:
        _log("[INFO] No hay procesos ETL activos")

    # ── 5. Limpiar locks ──────────────────────────────────────────
    cleaned = 0
    if LOCK_DIR.exists():
        for f in sorted(LOCK_DIR.iterdir()):
            if f.name.endswith('.lock'):
                f.unlink()
                cleaned += 1
                _log(f"[LOCK] Eliminado: {f.name}")

    print(f"\n  [STOP] Completo. {cleaned} locks limpiados.\n")


if __name__ == "__main__":
    main()
