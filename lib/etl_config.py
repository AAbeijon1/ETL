import json
import os
from lib.etl_shared import TABLEROS_DIR


def load_tablero_config(tablero_name):
    """Carga config.json de un tablero con fallback utf-8/latin-1.

    Si el JSON es invalido devuelve None y deja un [ERROR] visible: antes el
    'except: continue' hacia que un tablero con config roto corriera sin hacer
    nada y con exit 0 (caso repuestos, MEMORIA 2026-12-09).
    """
    config_file = os.path.join(TABLEROS_DIR, tablero_name, "config.json")
    if not os.path.exists(config_file):
        return None
    last_error = None
    for enc in ['utf-8', 'latin-1']:
        try:
            with open(config_file, 'r', encoding=enc) as f:
                return json.load(f)
        except (ValueError, OSError) as e:
            last_error = e
    print(f"[ERROR] config.json invalido en '{tablero_name}': {last_error}")
    return None


def filter_tableros_by_source(source_filter):
    result = []
    for tablero in os.listdir(TABLEROS_DIR):
        config = load_tablero_config(tablero)
        if not config:
            continue
        if source_filter == 'sap' and config.get('queries'):
            result.append(tablero)
        elif source_filter == 'sheets' and config.get('google_sheets'):
            result.append(tablero)
        elif source_filter == 'siomaa' and (config.get('siomaa_queries') or tablero in ['siomaa', 'siomaavs']):
            result.append(tablero)
        elif source_filter == 'depc' and config.get('depc_queries'):
            result.append(tablero)
        elif source_filter == 'sqlserver' and config.get('sqlserver_queries'):
            result.append(tablero)
        elif source_filter == 'sqlite' and config.get('sqlite_queries'):
            result.append(tablero)
        elif source_filter == 'cifs' and config.get('cifs_queries'):
            result.append(tablero)
    return result
