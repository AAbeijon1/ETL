from sqlalchemy import create_engine, text
from dotenv import dotenv_values
from urllib.parse import quote

ENV_FILES = {
    "default": "conf/sqlserver.env",
    "imrp": "conf/imrp.env",
    "wms": "conf/wms.env",
}

def get_sqlserver_engine(connection="default"):
    if connection not in ENV_FILES:
        print(f"[ERROR] Conexion SQL Server desconocida: '{connection}'")
        return None
    env_file = ENV_FILES[connection]
    env = dotenv_values(env_file)
    server = env.get('SQLSERVER_ADDRESS')
    port = env.get('SQLSERVER_PORT', '1433')
    user = env.get('SQLSERVER_USER')
    password = env.get('SQLSERVER_PASSWORD')
    database = env.get('SQLSERVER_DATABASE', 'master')

    if not server or not user or password is None:
        print(f"[ERROR] Faltan variables de conexion SQL Server en {env_file}")
        return None
    
    connection_url = f"mssql+pymssql://{quote(user, safe='')}:{quote(password, safe='')}@{server}:{port}/{database}"
    
    try:
        engine = create_engine(connection_url)
        return engine
    except Exception as e:
        print(f"[ERROR] No se pudo crear motor SQL Server ({connection}): {e}")
        return None

def execute_sqlserver_query(engine, query, params=None):
    with engine.begin() as conn:
        result = conn.execute(text(query), params or {})
        return result.fetchall()

def fetch_sqlserver_to_dataframe(engine, query, params=None):
    import pandas as pd
    with engine.begin() as conn:
        df = pd.read_sql(text(query), conn, params=params)
    return df