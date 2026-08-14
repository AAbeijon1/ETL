import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv('conf/sqlserver.env')

def get_sqlserver_engine():
    server = os.getenv('SQLSERVER_ADDRESS')
    port = os.getenv('SQLSERVER_PORT', '1433')
    user = os.getenv('SQLSERVER_USER')
    password = os.getenv('SQLSERVER_PASSWORD')
    database = os.getenv('SQLSERVER_DATABASE', 'master')
    
    connection_url = f"mssql+pymssql://{user}:{password}@{server}:{port}/{database}"
    
    try:
        engine = create_engine(connection_url)
        return engine
    except Exception as e:
        print(f"[ERROR] No se pudo crear motor SQL Server: {e}")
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