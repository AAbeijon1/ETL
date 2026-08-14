"""
lib/validador_sap.py
Funciones de conexión y query a SAP.
"""
import pandas as pd
import re
from datetime import date, datetime


def get_sap_connection():
    """Obtiene conexión a SAP HANA."""
    from hdbcli import dbapi
    from dotenv import load_dotenv
    load_dotenv('conf/sap.env')
    import os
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


def replace_sap_params(query_sql, start_date=None, end_date=None):
    """Reemplaza parámetros [%0] [%1] con fechas específicas."""
    if not query_sql:
        return query_sql
    if "[%0]" in query_sql or "[%1]" in query_sql:
        if start_date is None:
            start_date = "20210601"
        if end_date is None:
            end_date = date.today().strftime('%Y%m%d')
        query_sql = query_sql.replace("[%0]", f"'{start_date}'")
        query_sql = query_sql.replace("[%1]", f"'{end_date}'")
    return query_sql


def get_query_sql(empresa, query_name):
    """Obtiene SQL del query manager.
    
    Busca primero en OUQR (queries compartidas/globales), luego en OWTR (queries personales).
    """
    conn = get_sap_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {empresa}")
        cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
        result = cursor.fetchone()
        if result:
            return result[0]
        
        for col in ['"QString"', '"QueryText"', '"QuerySQL"', '"SQL"', '"Query"']:
            try:
                cursor.execute(f'SELECT {col} FROM "OWTR" WHERE "QName" = ?', (query_name,))
                result = cursor.fetchone()
                if result:
                    return result[0]
            except:
                continue
        return None
    except:
        return None
    finally:
        conn.close()


def has_query_params(empresa, query_name):
    """Verifica si el query tiene parámetros [%0][%1]."""
    query_sql = get_query_sql(empresa, query_name)
    return query_sql and ("[%0]" in query_sql or "[%1]" in query_sql)


def execute_query_sap(empresa, query_name, start_date=None, end_date=None):
    """Ejecuta query de SAP con rango de fechas específico."""
    query_sql = get_query_sql(empresa, query_name)
    if not query_sql:
        return None, "QUERY_NO_EXISTE"

    query_sql = replace_sap_params(query_sql, start_date, end_date)
    conn = get_sap_connection()
    if not conn:
        return None, "CONEXION_SAP_FALLO"
    try:
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {empresa}")
        cursor.execute(query_sql)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        return pd.DataFrame(rows, columns=columns), None
    except Exception as e:
        return None, "ERROR_EJECUCION"
    finally:
        conn.close()


def is_numeric_column(series):
    """Verifica si una columna es numérica."""
    try:
        pd.to_numeric(series.dropna(), errors='raise')
        return True
    except:
        return False


def _series(df, col):
    """Devuelve la columna como Series.

    Si el DataFrame tiene nombres de columna duplicados, ``df[col]`` devuelve
    un DataFrame (todas las columnas con ese nombre) en lugar de una Series,
    lo que rompia classify_columns/aggregate_sap_data. Se toma la PRIMERA
    ocurrencia, mismo criterio que el pipeline (etl_sap.py usa
    ``df.columns.duplicated()``).
    """
    serie = df[col]
    if isinstance(serie, pd.DataFrame):
        serie = serie.iloc[:, 0]
    return serie


def get_numeric_columns_from_df(df):
    """Obtiene lista de columnas numéricas."""
    return [col for col in df.columns if is_numeric_column(_series(df, col))]


def sum_columns_from_df(df, numeric_cols):
    """Calcula la suma de columnas numéricas."""
    result = {}
    for col in numeric_cols:
        try:
            numeric_series = pd.to_numeric(_series(df, col), errors='coerce')
            result[col] = numeric_series.sum()
        except:
            result[col] = None
    return result


def is_date_column(col_name, sample_values=None):
    """Detecta si una columna es fecha según nombre y valores."""
    date_keywords = [
        'date', 'fecha', 'hora', 'time', 'created', 'updated',
        'docdate', 'taxdate', 'duedate', 'invdate', 'postingdate',
        'carddate', 'referdate', 'duedate', 'expiredate', 'validfrom'
    ]
    if any(k in col_name.lower() for k in date_keywords):
        return True
    if sample_values is not None and len(sample_values) > 0:
        try:
            for val in sample_values[:5]:
                if pd.isna(val):
                    continue
                if isinstance(val, (datetime, date)):
                    return True
                val_str = str(val)
                if re.match(r'\d{4}-\d{2}-\d{2}', val_str) or re.match(r'\d{2}/\d{2}/\d{4}', val_str):
                    return True
        except:
            pass
    return False


def is_id_column(col_name):
    """Detecta columnas ID por nombre. Excluye códigos de texto como ItemCode/CardCode."""
    col_lower = col_name.lower()
    
    id_keywords_exact = ['docentry', 'linenum']
    
    for k in id_keywords_exact:
        if k == col_lower:
            return True
    
    if 'code' in col_lower or 'id' in col_lower or 'key' in col_lower or col_lower == 'num':
        return False
    
    if col_lower == 'u_mm_nrotomador':
        return False
    
    if any(x in col_lower for x in ['tomador', 'nro', 'número', 'numero']):
        return True
    
    return False


def classify_columns(df):
    """
    Clasifica TODAS las columnas del DataFrame para validación.
    
    Returns:
        dict: {
            'row_count': int,
            'ids': [(col_name, 'count'), ...],
            'numeric': [(col_name, 'sum'), ...],
            'text': [(col_name, 'count'), ...],
            'dates': [col_name, ...]
        }
    """
    result = {
        'row_count': len(df),
        'ids': [],
        'numeric': [],
        'text': [],
        'dates': []
    }
    
    # dict.fromkeys deduplica preservando orden: evita clasificar dos veces
    # un nombre de columna repetido (nombres duplicados de la query SAP).
    for col in dict.fromkeys(df.columns):
        serie = _series(df, col)
        sample = serie.dropna().head(5).tolist()
        
        if is_date_column(col, sample):
            result['dates'].append(col)
        elif is_numeric_column(serie):
            result['numeric'].append(col)
        elif is_id_column(col):
            result['ids'].append(col)
        else:
            result['text'].append(col)
    
    return result


def aggregate_sap_data(df, classification):
    """
    Calcula agregaciones de SAP según clasificación de columnas.
    - Para numeric: SUM
    - Para IDs: COUNT (no tiene sentido sumar IDs como DocEntry, ItemCode, etc.)
    - Para text: COUNT
    """
    aggregates = {}
    
    for col in classification['numeric']:
        try:
            numeric_series = pd.to_numeric(_series(df, col), errors='coerce')
            val = numeric_series.sum()
            if pd.isna(val) or abs(val) == float('inf'):
                aggregates[col] = None
            else:
                aggregates[col] = val
        except:
            aggregates[col] = None
    
    for col in classification['ids']:
        val = _series(df, col).notna().sum()
        aggregates[col] = val
    
    for col in classification['text']:
        val = _series(df, col).notna().sum()
        aggregates[col] = val
    
    return aggregates