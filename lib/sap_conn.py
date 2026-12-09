import os
import re
import pandas as pd
from datetime import date
from hdbcli import dbapi
from dotenv import load_dotenv

# Cargar variables de entorno de SAP
load_dotenv('conf/sap.env')

def get_incremental_dates(lookback_days=1):
    """Calcula fechas para modo incremental basado en lookback."""
    from datetime import date, timedelta
    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)
    return start_date.strftime('%Y%m%d'), end_date.strftime('%Y%m%d')


def replace_sap_parameters(query_sql, start_date=None, end_date=None):
    """Reemplaza todos los parámetros de SAP Query Manager por valores por defecto.
    
    Args:
        query_sql: Consulta SQL de SAP
        start_date: Fecha inicio (formato YYYYMMDD) o None para default 20210601
        end_date: Fecha fin (formato YYYYMMDD) o None para default hoy
    """
    if not query_sql:
        return query_sql
    
    if start_date is None:
        start_date = "20210601"
    if end_date is None:
        end_date = date.today().strftime('%Y%m%d')
    
    def replace_param(sql, param, value):
        if f"'{param}'" in sql:
            return sql.replace(f"'{param}'", f"'{value}'")
        elif f'"{param}"' in sql:
            return sql.replace(f'"{param}"', f"'{value}'")
        elif param in sql:
            return sql.replace(param, f"'{value}'")
        return sql
    
    if "[%0]" in query_sql or "'[%0]'" in query_sql or '"[%0]' in query_sql:
        query_sql = replace_param(query_sql, "[%0]", start_date)
    if "[%1]" in query_sql or "'[%1]'" in query_sql or '"[%1]' in query_sql:
        query_sql = replace_param(query_sql, "[%1]", end_date)
    
    if "[%2]" in query_sql or "'[%2]'" in query_sql or '"[%2]' in query_sql:
        account_start = "1"
        query_sql = replace_param(query_sql, "[%2]", account_start)
    if "[%3]" in query_sql or "'[%3]'" in query_sql or '"[%3]' in query_sql:
        account_end = "999999"
        query_sql = replace_param(query_sql, "[%3]", account_end)
    
    import re
    other_params = re.findall(r'\[%\d+\]', query_sql)
    for param in other_params:
        if param not in ["[%0]", "[%1]", "[%2]", "[%3]"]:
            if f"'{param}'" in query_sql:
                query_sql = query_sql.replace(f"'{param}'", "'DEFAULT'")
            elif f'"{param}"' in query_sql:
                query_sql = query_sql.replace(f'"{param}"', "'DEFAULT'")
            elif param in query_sql:
                query_sql = query_sql.replace(param, "'DEFAULT'")
    
    return query_sql

def get_sap_connection():
    """Establece una conexión con SAP HANA"""
    try:
        conn = dbapi.connect(
            address=os.getenv('SAP_ADDRESS'),
            port=int(os.getenv('SAP_PORT')),
            user=os.getenv('SAP_USER'),
            password=os.getenv('SAP_PASSWORD')
        )
        return conn
    except Exception as e:
        print(f"[ERROR] No se pudo conectar a SAP HANA: {e}")
        return None

def get_query_from_manager(schema, query_name, raise_on_error=False):
    """Obtiene la consulta SQL del Query Manager para un esquema específico.

    Busca primero en OUQR (queries compartidas/globales), luego en OWTR (queries personales).
    OWTR contiene queries de usuarios individuales que pueden perderse si el propietario cambia.

    raise_on_error=True distingue "la query no existe" (devuelve None) de "no se
    pudo conectar/consultar SAP" (levanta SapQueryError). Sin eso, una caida de
    SAP se veia igual que una query ausente y el pipeline la salteaba en silencio.
    """
    conn = get_sap_connection()
    if not conn:
        if raise_on_error:
            raise SapQueryError(f"{schema}: no se pudo conectar a SAP HANA")
        return None
    try:
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {schema}")
        
        cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
        result = cursor.fetchone()
        if result:
            return result[0]

        # Fallback case-insensitive: el QName en SAP puede diferir en mayúsculas
        # entre empresas (p.ej. "Despachos de Importacion" en LESA/MELL/MMSA vs
        # "Despachos de importacion" en RUTA6). Evita omitir una empresa.
        cursor.execute('SELECT "QString" FROM "OUQR" WHERE UPPER("QName") = UPPER(?)', (query_name,))
        result = cursor.fetchone()
        if result:
            return result[0]

        for col in ['"QString"', '"QueryText"', '"QuerySQL"', '"SQL"', '"Query"']:
            try:
                cursor.execute(f'SELECT {col} FROM "OWTR" WHERE "QName" = ?', (query_name,))
                result = cursor.fetchone()
                if not result:
                    cursor.execute(f'SELECT {col} FROM "OWTR" WHERE UPPER("QName") = UPPER(?)', (query_name,))
                    result = cursor.fetchone()
                if result:
                    print(f"[WARNING] Query '{query_name}' encontrada en OWTR (query personal). Considere migrar a OUQR.")
                    return result[0]
            except:
                continue
        
        return None
    except Exception as e:
        if raise_on_error:
            raise SapQueryError(f"{schema}: error buscando query '{query_name}': {e}") from e
        print(f"[ERROR] Error buscando query '{query_name}' en {schema}: {e}")
        return None
    finally:
        conn.close()

class SapQueryError(RuntimeError):
    """Falla al ejecutar una query en HANA (conexión, timeout o error SQL)."""


def execute_query_to_df_chunks(schema, query_sql, chunk_size=5000, start_date=None, end_date=None,
                               raise_on_error=False):
    """Ejecuta una consulta SQL en HANA y genera DataFrames en trozos (chunks)

    Args:
        schema: Esquema SAP
        query_sql: Consulta SQL
        chunk_size: Tamaño de chunk
        start_date: Fecha inicio para parámetros (formato YYYYMMDD)
        end_date: Fecha fin para parámetros (formato YYYYMMDD)
        raise_on_error: si True, propaga la falla como SapQueryError en vez de
            imprimirla y terminar el generador como si no hubiera datos. Los
            pipelines que borran/reemplazan datos DEBEN usar True para no
            commitear un borrado sin recarga (ver MEMORIA 2026-12-09).
    """
    import gc
    conn = get_sap_connection()
    if not conn:
        if raise_on_error:
            raise SapQueryError(f"{schema}: no se pudo conectar a SAP HANA")
        return
    try:
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {schema}")
        
        query_sql = replace_sap_parameters(query_sql, start_date, end_date)
        
        if query_sql.rstrip().endswith(';'):
            query_sql = query_sql.rstrip()[:-1].rstrip()
        
        cursor.execute(query_sql)
        
        columns = [desc[0] for desc in cursor.description]
        
        while True:
            data = cursor.fetchmany(chunk_size)
            if not data:
                break
            df = pd.DataFrame(data, columns=columns)
            yield df
            gc.collect()
            
    except Exception as e:
        if raise_on_error:
            raise SapQueryError(f"{schema}: {e}") from e
        print(f"[ERROR] Ejecutando consulta en {schema} por trozos: {e}")
    finally:
        conn.close()
        gc.collect()

def get_all_columns(schema, query_name, raise_on_error=False):
    """Obtiene solo los nombres de las columnas de una query en SAP."""
    query_sql = get_query_from_manager(schema, query_name, raise_on_error=raise_on_error)
    if not query_sql: return set()
    
    query_sql = replace_sap_parameters(query_sql)
    
    if query_sql.rstrip().endswith(';'):
        query_sql = query_sql.rstrip()[:-1].rstrip()
    
    conn = get_sap_connection()
    if not conn:
        if raise_on_error:
            raise SapQueryError(f"{schema}: no se pudo conectar a SAP HANA")
        return set()
    try:
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {schema}")
        try:
            cursor.execute(f"SELECT * FROM ({query_sql}) AS t WHERE 1=0")
            return {desc[0] for desc in cursor.description}
        except:
            cursor.execute(query_sql)
            cursor.fetchone()
            return {desc[0] for desc in cursor.description}
    except Exception as e:
        if raise_on_error:
            raise SapQueryError(f"{schema}: error obteniendo columnas de '{query_name}': {e}") from e
        print(f"[ERROR] get_all_columns para '{query_name}': {e}")
        return set()
    finally:
        conn.close()
