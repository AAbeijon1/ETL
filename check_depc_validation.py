import os
from dotenv import load_dotenv
load_dotenv('/srv/etl/conf/postgre.env')

import psycopg2

user = os.getenv('POSTGRE_USER')
password = os.getenv('POSTGRE_PASSWORD')
host = os.getenv('POSTGRE_ADDRESS')
port = os.getenv('POSTGRE_PORT', '5432')

try:
    # Connect to default database first to check what databases exist
    conn = psycopg2.connect(
        host=host,
        port=port,
        dbname='postgres',
        user=user,
        password=password
    )
    conn.autocommit = True
    
    with conn.cursor() as cursor:
        # List all databases
        cursor.execute("SELECT datname FROM pg_database WHERE datistemplate = false")
        databases = [row[0] for row in cursor.fetchall()]
        print(f'All databases: {databases}')
        
        # Check if contables and carros exist
        for db in ['contables', 'carros']:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db,))
            exists = cursor.fetchone()
            print(f'{db} database exists: {exists is not None}')
            
    # Now connect to contables
    conn = psycopg2.connect(
        host=host,
        port=port,
        dbname='contables',
        user=user,
        password=password
    )
    conn.autocommit = True
    
    with conn.cursor() as cursor:
        # Check if Pedidos table exists in contables
        cursor.execute('SELECT tablename FROM pg_tables WHERE schemaname = %s AND tablename = %s', ('public', 'Pedidos'))
        table = cursor.fetchone()
        print(f'\nPedidos table exists in contables: {table is not None}')
        
        if table:
            # Try to query with different casing
            test_queries = [
                'SELECT * FROM Pedidos LIMIT 3',
                'SELECT * FROM "Pedidos" LIMIT 3',
                'SELECT * FROM \"Pedidos\" LIMIT 3',
                'SELECT * FROM \"pedidos\" LIMIT 3'
            ]
            
            for query in test_queries:
                try:
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    if rows:
                        print(f'\nQuery succeeded: {query}')
                        columns = [desc[0] for desc in cursor.description]
                        print(f'Columns: {columns}')
                        print(f'Rows: {rows}')
                        break
                except Exception as e:
                    print(f'Query failed: {query} - Error: {e}')
        
except Exception as e:
    print(f'ERROR: {e}')
    import traceback
    traceback.print_exc()
