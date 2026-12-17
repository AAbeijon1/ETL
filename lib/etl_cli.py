import os
import sys
import pathlib
from datetime import datetime
from lib.etl_shared import TABLEROS_DIR
from lib.etl_config import load_tablero_config, filter_tableros_by_source
from lib.pg_conn import get_pg_engine
from lib.etl_sap import process_sap_tablero
from lib.etl_sheets import process_sheets_tablero
from lib.etl_siomal import process_siomal_tablero
from lib.etl_depc import process_depc_tablero
from lib.etl_sqlserver import process_sqlserver_tablero
from lib.etl_sqlite import process_sqlite_tablero
from lib.etl_cifs import process_cifs_tablero

# Errores no fatales acumulados durante la corrida (ej. un export a Google Sheets que
# devolvio False). Si queda algo aca, run() termina con exit 1 para que el scheduler
# y el monitor se enteren (antes se perdian: el dict de retorno se descartaba).
_TABLERO_ERRORS = []


LOCK_DIR = pathlib.Path("/srv/etl/.locks")
# TTL de lock por EDAD. 2026-12-04: 15 -> 90. sap_full tarda 51-60 min y el full
# de contables ~26 min: con 15 el lock expiraba a mitad de corrida y el scheduler
# podía lanzar otro pipeline en paralelo sobre las mismas tablas. Un PID muerto
# se libera igual al instante (check_lock verifica os.kill(pid, 0)).
LOCK_EXPIRATION_MINUTES = 90

LOCK_MAP = {
    'sap': LOCK_DIR / "etl_sap.lock",
    'siomaa': LOCK_DIR / "etl_siomal.lock",
    'sheets': LOCK_DIR / "etl_sheets.lock",
    'depc': LOCK_DIR / "etl_depc.lock",
    'carros': LOCK_DIR / "etl_carros.lock",
    'contables': LOCK_DIR / "etl_contables.lock",
    'calidad': LOCK_DIR / "etl_calidad.lock",
    'sqlserver': LOCK_DIR / "etl_sqlserver.lock",
    'imrp': LOCK_DIR / "etl_imrp.lock",
    'sqlite': LOCK_DIR / "etl_sqlite.lock",
    'incremental': LOCK_DIR / "etl_incremental.lock",
    'sap_incremental': LOCK_DIR / "etl_sap_incremental.lock",
    'crediticios': LOCK_DIR / "etl_crediticios.lock",
    'transporteplanta': LOCK_DIR / "etl_transporteplanta.lock",
    'gestioncompras': LOCK_DIR / "etl_gestioncompras.lock",
    'asignaciones': LOCK_DIR / "etl_asignaciones.lock",
    'biciscargapedidos': LOCK_DIR / "etl_biciscargapedidos.lock",
    'bicicletas_datos': LOCK_DIR / "etl_bicicletas_datos.lock",
    'cifs': LOCK_DIR / "etl_cifs.lock",
    'transportes': LOCK_DIR / "etl_transportes.lock",
    'auditoria': LOCK_DIR / "etl_auditoria.lock",
    'wms': LOCK_DIR / "etl_wms.lock",
    'ameller': LOCK_DIR / "etl_sap.lock",
    'programa_produccion': LOCK_DIR / "etl_programa_produccion.lock",
    'dario_gomez': LOCK_DIR / "etl_dario_gomez.lock",
}


def check_lock(lock_file):
    """Verifica lock con expiración automática por timestamp."""
    if not lock_file.exists():
        return True

    content = lock_file.read_text().strip()
    if '|' not in content:
        lock_file.unlink(missing_ok=True)
        return True

    try:
        pid, timestamp_str = content.split('|')
        lock_time = datetime.fromisoformat(timestamp_str)
        age_minutes = (datetime.now() - lock_time).total_seconds() / 60
        pid = int(pid)

        # Expiración por edad: si el lock tiene más de LOCK_EXPIRATION_MINUTES,
        # se considera abandonado independientemente del PID.
        if age_minutes > LOCK_EXPIRATION_MINUTES:
            print(f"    - [LOCK] Lock expirado ({age_minutes:.0f}min > {LOCK_EXPIRATION_MINUTES}min). Eliminando...")
            lock_file.unlink(missing_ok=True)
            return True

        # PID vivo: bloquear para evitar carreras contra proceso activo.
        try:
            os.kill(pid, 0)
            return False
        except OSError:
            print(f"    - [LOCK] Proceso {pid} muerto, eliminando...")
            lock_file.unlink(missing_ok=True)
            return True
    except (ValueError, TypeError):
        lock_file.unlink(missing_ok=True)
        return True


def run(args=None):
    _TABLERO_ERRORS.clear()
    if args is None:
        args = sys.argv[1:]

    lock_file = None
    filter_arg = args[0].lower() if args else None
    incremental_mode = False
    
    if len(args) >= 3 and args[2].lower() == 'incremental':
        incremental_mode = True
        print(f">>> MODO INCREMENTAL ACTIVADO <<<")
        if filter_arg == 'sap':
            filter_arg = 'sap_incremental'
    
    if len(args) >= 2 and args[1].lower() == 'incremental' and not incremental_mode:
        incremental_mode = True
        print(f">>> MODO INCREMENTAL ACTIVADO <<<")
    
    lock_key = filter_arg
    if filter_arg == 'ameller' and len(args) >= 2 and args[1].lower() == 'sqlserver':
        lock_key = 'programa_produccion'
    if lock_key in LOCK_MAP:
        lock_file = LOCK_MAP[lock_key]
        if not check_lock(lock_file):
            print(f"[SKIP] Proceso en curso ({lock_file.name}). Saliendo.")
            sys.exit(0)
        try:
            # O_EXCL cierra la carrera entre check_lock() y el write: si otro
            # proceso tomó el lock en ese instante, este sale en vez de correr
            # en paralelo sobre las mismas tablas.
            fd = os.open(lock_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            print(f"[SKIP] Otro proceso tomó {lock_file.name} en paralelo. Saliendo.")
            sys.exit(0)
        try:
            os.write(fd, f"{os.getpid()}|{datetime.now().isoformat()}".encode())
        finally:
            os.close(fd)

    source_filter = None
    if filter_arg in ['cifs', 'sap', 'sheets', 'siomaa', 'depc', 'sqlserver', 'sqlite', 'sap_incremental']:
        source_filter = filter_arg if filter_arg != 'sap_incremental' else 'sap'

    start_time = datetime.now()
    print(f"\n>>> INICIO: {start_time.strftime('%Y-%m-%d %H:%M')}")
    print("-" * 40)

    tableros = []
    query_filter = None
    if incremental_mode and len(args) >= 4:
        query_filter = args[3].lower().strip('"\'')
        print(f">>> Filtro de query incremental: '{query_filter}'\n")

    if args:
        if filter_arg in ['sap', 'sheets', 'siomaa', 'depc', 'sqlserver', 'sqlite', 'cifs', 'sap_incremental']:
            print(f"\n>>> Filtrando por fuente: {filter_arg.upper()}")
            tableros = filter_tableros_by_source(source_filter)
            if not tableros:
                print(f"Error: No se encontraron tableros con fuente '{source_filter}'")
                sys.exit(1)
            print(f">>> Tableros a procesar: {', '.join(tableros)}\n")
        else:
            tablero_arg = args[0]
            if os.path.isdir(os.path.join(TABLEROS_DIR, tablero_arg)):
                tableros = [tablero_arg]
                if len(args) >= 2:
                    second_arg = args[1].lower().strip('"\'')
                    if second_arg in ['sap', 'siomaa', 'sheets', 'depc', 'sqlserver', 'sqlite', 'cifs', 'incremental']:
                        source_filter = second_arg
                        print(f">>> Filtro de fuente para tablero: '{source_filter}'\n")
                        if len(args) >= 3 and not incremental_mode:
                            query_filter = args[2].lower().strip('"\'')
                            print(f">>> Filtro de query: '{query_filter}'\n")
                    else:
                        query_filter = second_arg
                        print(f">>> Filtro de query: '{query_filter}'\n")
            else:
                tableros = args
    else:
        tableros = [d for d in os.listdir(TABLEROS_DIR) if os.path.isdir(os.path.join(TABLEROS_DIR, d))]

    for tb in tableros:
        if not os.path.isdir(os.path.join(TABLEROS_DIR, tb)):
            print(f"Error: Tablero '{tb}' no existe")
            sys.exit(1)
        print(f"\n>>> {tb}")
        try:
            _run_tablero(tb, source_filter, query_filter, incremental_mode)
        except Exception as e:
            # Un tablero que falla no debe abortar el resto del barrido
            # (ej: 'main.py sap' procesa decenas de tableros).
            msg = f"{tb}: excepción no controlada: {e}"
            print(f"    - [ERROR] {msg}")
            _TABLERO_ERRORS.append(msg)

    end_time = datetime.now()
    end_ts = end_time.strftime('%Y-%m-%d %H:%M')
    duration = end_time - start_time
    mins = duration.seconds // 60
    secs = duration.seconds % 60
    print("\n" + "-" * 40)
    print(f">>> FIN: {end_ts} | Duracion: {mins}m {secs}s")

    if lock_file:
        lock_file.unlink(missing_ok=True)

    if _TABLERO_ERRORS:
        print(f"\n[ERROR] {len(_TABLERO_ERRORS)} error(es) en esta corrida → exit 1")
        for err in _TABLERO_ERRORS:
            print(f"    * {err}")
        sys.exit(1)


def _run_tablero(tablero_name, source_filter=None, query_filter=None, incremental_mode=False):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{ts}] >>> Iniciando proceso para tablero: {tablero_name}")

    config = load_tablero_config(tablero_name)
    if config is None:
        msg = f"No se pudo cargar tableros/{tablero_name}/config.json (JSON invalido o ilegible)"
        print(f"    - [ERROR] {msg}")
        _TABLERO_ERRORS.append(f"{tablero_name}: {msg}")
        return

    cifs_queries = config.get("cifs_queries", [])
    google_sheets = config.get("google_sheets", [])
    queries = config.get("queries", [])
    siomaa_queries = config.get("siomaa_queries", [])
    depc_queries = config.get("depc_queries", [])
    sqlserver_queries = config.get("sqlserver_queries", [])
    sqlite_queries = config.get("sqlite_queries", [])

    needs_pg = bool(google_sheets or queries or siomaa_queries or depc_queries or sqlserver_queries or sqlite_queries)
    engine = get_pg_engine(tablero_name) if needs_pg else None
    if needs_pg and not engine:
        return

    if incremental_mode:
        print(f"    - [INCREMENTAL] Procesando en modo incremental")

    has_any_source = bool(cifs_queries or google_sheets or queries or siomaa_queries or depc_queries or sqlserver_queries or sqlite_queries)
    if not has_any_source:
        return

    if google_sheets and (source_filter is None or source_filter == 'sheets'):
        process_sheets_tablero(engine, config, tablero_name)

    if source_filter == 'sheets':
        return

    if source_filter is None or source_filter == 'siomaa':
        if siomaa_queries:
            process_siomal_tablero(engine, config, tablero_name, incremental_mode=incremental_mode)
        if source_filter == 'siomaa' and not queries and not depc_queries and not cifs_queries:
            return

    if source_filter is None or source_filter == 'depc':
        if depc_queries:
            process_depc_tablero(engine, config, tablero_name, incremental_mode=incremental_mode)
        if source_filter == 'depc' and not cifs_queries:
            return

    if source_filter is None or source_filter == 'sqlserver':
        if sqlserver_queries:
            result = process_sqlserver_tablero(engine, config, tablero_name,
                                               query_filter=query_filter,
                                               incremental_mode=incremental_mode)
            if isinstance(result, dict) and result.get("errors"):
                print(f"    - [ERROR] {len(result['errors'])} fallo(s) en el pipeline SQL Server de '{tablero_name}':")
                for err in result["errors"]:
                    print(f"        * {err}")
                _TABLERO_ERRORS.extend(f"{tablero_name}: {err}" for err in result["errors"])
        if source_filter == 'sqlserver' and not cifs_queries:
            return

    if sqlite_queries and (source_filter is None or source_filter == 'sqlite'):
        process_sqlite_tablero(engine, config, tablero_name, incremental_mode=incremental_mode)

    if source_filter == 'sqlite' and not cifs_queries:
        return

    if cifs_queries and (source_filter is None or source_filter == 'cifs'):
        process_cifs_tablero(engine, config, tablero_name, query_filter, incremental_mode=incremental_mode)

    if source_filter == 'cifs':
        return

    if queries and (source_filter is None or source_filter == 'sap'):
        result = process_sap_tablero(engine, config, tablero_name, query_filter, incremental_mode=incremental_mode)
        if isinstance(result, dict) and result.get("errors"):
            print(f"    - [ERROR] {len(result['errors'])} fallo(s) en el pipeline SAP de '{tablero_name}':")
            for err in result["errors"]:
                print(f"        * {err}")
            _TABLERO_ERRORS.extend(f"{tablero_name}: {err}" for err in result["errors"])
