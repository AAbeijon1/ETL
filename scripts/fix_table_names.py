import sys
sys.path.insert(0, '/srv/etl')
import re
from sqlalchemy import inspect, text
from lib.pg_conn import get_pg_engine

def to_snake_case(name):
    if not name:
        return name
    # Convert non-alphanumeric to underscores, then lowercase
    cleaned = re.sub(r'[^a-zA-Z0-9]', '_', name)
    # Replace multiple underscores with single
    cleaned = re.sub(r'_+', '_', cleaned)
    # Remove leading/trailing underscores
    cleaned = cleaned.strip('_')
    # Handle pure symbols case
    if not cleaned:
        import hashlib
        h = hashlib.md5(name.encode()).hexdigest()[:6]
        cleaned = f"tbl_{h}"
    if cleaned and cleaned[0].isdigit():
        cleaned = 'v' + cleaned
    return cleaned[:63].lower() if cleaned else 'tbl_unknown'

def migrate_tablero(db_name):
    engine = get_pg_engine(db_name)
    if not engine:
        print(f"[ERROR] No se pudo conectar a {db_name}")
        return
    
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    for old_name in tables:
        new_name = to_snake_case(old_name)
        if old_name != new_name:
            print(f"Renombrando: {old_name} -> {new_name}")
            with engine.begin() as conn:
                conn.execute(text(f'DROP TABLE IF EXISTS "{new_name}" CASCADE'))
                conn.execute(text(f'ALTER TABLE "{old_name}" RENAME TO "{new_name}"'))
    
    print(f"[{db_name}] Migración completada")

if __name__ == "__main__":
    for db in ['vendedores', 'lys', 'tiers', 'unificacion', 'bicicletas', 'transportes', 'vinnes', 'series_retenidas_y_en_proceso', 'repuestos', 'contables']:
        migrate_tablero(db)