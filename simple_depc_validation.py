import os
import sys
import pandas as pd
import psycopg2
from datetime import datetime, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'etl.settings')

from main_validador import fetch_depc_pedidos, depc_rows_to_df, classify_columns, sum_column
from sqlalchemy import create_engine, text

load_dotenv = os.environ.get

print("=== VALIDACIÓN SIMPLE DE DEPC ===")

# PostgreSQL connection
user = os.getenv('POSTGRE_USER')
password = os.getenv('POSTGRE_PASSWORD')
host = os.getenv('POSTGRE_ADDRESS')
port = os.getenv('POSTGRE_PORT', '5432')

con = psycopg2.connect(
    host=host,
    port=port,
    dbname='contables',
    user=user,
    password=password
)
con.autocommit = True

def validate_depc_simple(tablero_name, db_name):
    print(f"\n--- Validando {tablero_name} ---")
    
    # Get companies from config
    if tablero_name == 'contables':
        companies = [
            {'companydb': 'LESA', 'base_url': 'https://pedidos.motomel.com.ar', 'api_key_env': 'DEPC_API_KEY'},
            {'companydb': 'MAGNY', 'base_url': 'https://pedidos.magny.com.ar', 'api_key_env': 'DEPC_MAGNY_API_KEY'}
        ]
    else:  # carros
        companies = [
            {'companydb': 'LESA', 'base_url': 'https://pedidos.motomel.com.ar', 'api_key_env': 'DEPC_API_KEY'},
            {'companydb': 'MAGNY', 'base_url': 'https://pedidos.magny.com.ar', 'api_key_env': 'DEPC_MAGNY_API_KEY'}
        ]
    
    # Fetch data from API for the last 30 days
    start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')
    
    print(f"Obteniendo datos de API desde {start_date} hasta {end_date}")
    pedidos = fetch_depc_pedidos(start_date, end_date, estado=None, companies=companies)
    
    if not pedidos:
        print(f"  No hay datos en la API")
        return
    
    df_api = depc_rows_to_df(pedidos)
    print(f"  API API: {len(df_api)} registros")
    print(f"  API columnas: {list(df_api.columns)}")
    
    # Conectar a PostgreSQL
    conn_pg = psycopg2.connect(
        host=host,
        port=port,
        dbname=db_name,
        user=user,
        password=password
    )
    conn_pg.autocommit = True
    
    with conn_pg.cursor() as cursor:
        # Get table info
        cursor.execute(f'SELECT COUNT(*) FROM Pedidos')
        pg_count = cursor.fetchone()[0]
        print(f"  PG Pedidos: {pg_count} registros")
        
        # Check if data is in the same date range
        cursor.execute(f'SELECT COUNT(*) FROM Pedidos WHERE "FECHA" >= %s AND "FECHA" <= %s', [start_date, end_date])
        pg_recent = cursor.fetchone()[0]
        print(f"  PG Pedidos últimos {start_date}-{end_date}: {pg_recent} registros")
        
        if len(df_api) != pg_count:
            print(f"  ⚠️  DIFERENCIA DE REGISTROS: API ({len(df_api)}) vs PG ({pg_count})")
        else:
            print(f"  ✅ Mismo número de registros")
    
    conn_pg.close()

# Validate both tableros
validate_depc_simple("contables", "contables")
validate_depc_simple("carros", "carros")

print("\n=== VALIDACIÓN SIMPLE COMPLETADA ===")
