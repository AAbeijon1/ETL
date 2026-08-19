import pandas as pd
import sqlalchemy as sa
from datetime import datetime, timedelta
import os

CACHE_FILE = '/tmp/vinnes_cache.txt'
CACHE_TTL_HOURS = 6

def get_vinnes_vins_cached(engine_vinnes):
    cache_mtime = os.path.getmtime(CACHE_FILE) if os.path.exists(CACHE_FILE) else 0
    cache_age = (datetime.now().timestamp() - cache_mtime) / 3600
    
    if os.path.exists(CACHE_FILE) and cache_age < CACHE_TTL_HOURS:
        print(f"  - [CACHE] Usando cache de VINs (edad: {cache_age:.1f}h)", flush=True)
        with open(CACHE_FILE, 'r') as f:
            return set(line.strip() for line in f if line.strip())
    
    print(f"  - [VINNES] Recargando VINs desde DB (cache expired)", flush=True)
    with engine_vinnes.connect() as conn:
        result = conn.execute(sa.text(
            'SELECT DISTINCT "internalSN" FROM public.detalle_de_vines_entregados WHERE "internalSN" IS NOT NULL'
        ))
        vinnes_set = {str(row[0]) for row in result.fetchall()}
    
    with open(CACHE_FILE, 'w') as f:
        for vin in vinnes_set:
            f.write(f"{vin}\n")
    
    print(f"  - [CACHE] Guardados {len(vinnes_set)} VINs en cache", flush=True)
    return vinnes_set


def transform(df: pd.DataFrame, engine=None, table_name=None) -> pd.DataFrame:
    """Función de transformación vacía - el enriquecimiento se hace en _load_siomaavs."""
    if df is None or df.empty:
        return df
    return df


def enrich_with_vinnes_sql(engine_siomaavs, table_name='patentamientos_vinnes_enriquecida'):
    from sqlalchemy import inspect
    print(f"  - [SIOMAAVS] Enrichment CROSS-DB via temp table...", flush=True)

    from lib.pg_conn import get_pg_engine
    engine_vinnes = get_pg_engine("vinnes")
    if not engine_vinnes:
        print(f"  - [!] No se pudo conectar a vinnes", flush=True)
        return

    inspector_vinnes = inspect(engine_vinnes)
    if 'detalle_de_vines_entregados' not in inspector_vinnes.get_table_names():
        print(f"  - [WARN] Tabla vinnes no existe, saltando", flush=True)
        return

    try:
        with engine_siomaavs.connect() as conn:
            conn.execute(sa.text('SELECT 1'))
        print(f"  - [SIOMAAVS] Conexion OK", flush=True)
        
        with engine_siomaavs.connect() as conn:
            conn.execute(sa.text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS coincide INTEGER DEFAULT 0'
            ))
            conn.execute(sa.text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS "CompanyDB" TEXT'
            ))
            conn.execute(sa.text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS "itemName" TEXT'
            ))
            conn.execute(sa.text(
                f'ALTER TABLE public."{table_name}" ADD COLUMN IF NOT EXISTS "custmrName" TEXT'
            ))
            conn.commit()
        print(f"  - [SIOMAAVS] Columnas 'coincide', 'CompanyDB', 'itemName' y 'custmrName' listas", flush=True)
        
        print(f"  - [SIOMAAVS] Creando tabla temporal de VINs en siomaavs...", flush=True)
        with engine_vinnes.connect() as conn:
            result = conn.execute(sa.text(
                'SELECT DISTINCT ON ("internalSN") "internalSN", "CompanyDB", "itemName", "custmrName" '
                'FROM public.detalle_de_vines_entregados '
                'WHERE "internalSN" IS NOT NULL AND "CompanyDB" IS NOT NULL '
                'ORDER BY "internalSN", "dlvryDate" DESC NULLS LAST'
            ))
            vin_list = [(str(row[0]), str(row[1]), str(row[2]), str(row[3])) for row in result.fetchall()]
        print(f"  - [SIOMAAVS] {len(vin_list)} VINs cargados desde vinnes", flush=True)

        temp_table = '_temp_vinnes_match'
        with engine_siomaavs.connect() as conn:
            conn.execute(sa.text(f'DROP TABLE IF EXISTS public.{temp_table}'))
            conn.execute(sa.text(f'CREATE TEMP TABLE {temp_table} (vin TEXT, companydb TEXT, itemname TEXT, custmrname TEXT)'))
            conn.commit()
        
        if vin_list:
            chunks = [vin_list[i:i+5000] for i in range(0, len(vin_list), 5000)]
            with engine_siomaavs.begin() as conn:
                cursor = conn.connection.cursor()
                for chunk in chunks:
                    values = ','.join([
                        f"('{v.replace(chr(39), chr(39)+chr(39))}','{c.replace(chr(39), chr(39)+chr(39))}',"
                        f"'{i.replace(chr(39), chr(39)+chr(39))}','{cu.replace(chr(39), chr(39)+chr(39))}')"
                        for v, c, i, cu in chunk
                    ])
                    cursor.execute(f'INSERT INTO {temp_table} (vin, companydb, itemname, custmrname) VALUES {values}')
                cursor.close()
            print(f"  - [SIOMAAVS] VINs insertados en tabla temporal", flush=True)
        else:
            print(f"  - [WARN] No hay VINs para comparar", flush=True)
            return

        print(f"  - [SIOMAAVS] Ejecutando UPDATE con JOIN a temp table...", flush=True)
        update_query = sa.text(f"""
            UPDATE public."{table_name}" t
            SET coincide = 1,
                "CompanyDB" = v.companydb,
                "itemName" = v.itemname,
                "custmrName" = v.custmrname
            FROM {temp_table} v
            WHERE v.vin = t."VIN"
              AND (t."CompanyDB" IS NULL OR t."itemName" IS NULL)
        """)
        
        with engine_siomaavs.connect() as conn:
            result = conn.execute(update_query)
            conn.commit()
        
        print(f"  - [SIOMAAVS] Enrichment completado", flush=True)
        
        with engine_siomaavs.connect() as conn:
            stats = conn.execute(sa.text(
                f'SELECT coincide, COUNT(*) as cnt FROM public."{table_name}" GROUP BY coincide'
            ))
            for row in stats:
                print(f"  - [STATS] coincide={row[0]}: {row[1]} registros", flush=True)
        
        with engine_siomaavs.connect() as conn:
            conn.execute(sa.text(f'DROP TABLE {temp_table}'))
            conn.commit()
        
    except Exception as e:
        print(f"  - [!] Error en enrich_with_vinnes_sql: {e}", flush=True)
        import traceback
        traceback.print_exc()


def transform_with_sql_enrichment(engine_siomaavs):
    enrich_with_vinnes_sql(engine_siomaavs)


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv('conf/postgre.env')
    engine_siomaavs = sa.create_engine(
        f"postgresql://{os.getenv('POSTGRE_USER')}:{os.getenv('POSTGRE_PASSWORD')}"
        f"@{os.getenv('POSTGRE_ADDRESS')}:{os.getenv('POSTGRE_PORT', '5432')}/siomaavs"
    )
    enrich_with_vinnes_sql(engine_siomaavs)
