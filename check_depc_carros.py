import os
from dotenv import load_dotenv
load_dotenv('/srv/etl/conf/postgre.env')
load_dotenv('/srv/etl/conf/depc.env')

import psycopg2

user = os.getenv('POSTGRE_USER')
password = os.getenv('POSTGRE_PASSWORD')
host = os.getenv('POSTGRE_ADDRESS')
port = os.getenv('POSTGRE_PORT', '5432')

try:
    # Connect to carros database
    conn = psycopg2.connect(
        host=host,
        port=port,
        dbname='carros',
        user=user,
        password=password
    )
    conn.autocommit = True
    
    with conn.cursor() as cursor:
        # List all tables
        cursor.execute('SELECT table_name FROM information_schema.tables WHERE table_schema = %s', ['public'])
        tables = [row[0] for row in cursor.fetchall()]
        print('All tables in carros database:')
        for table in tables:
            if 'PEDIDOS' in table.upper():
                print(f'  - {table}')
                # Try to count rows with quoted name
                try:
                    cursor.execute(f'SELECT COUNT(*) FROM \"{table}\"')
                    count = cursor.fetchone()[0]
                    print(f'    Row count: {count}')
                    
                    # Get sample data
                    cursor.execute(f'SELECT * FROM \"{table}\" LIMIT 3')
                    rows = cursor.fetchall()
                    if rows:
                        columns = [desc[0] for desc in cursor.description]
                        print(f'    Sample data:')
                        for row in rows:
                            print(f'      {dict(zip(columns, row))}')
                except Exception as e:
                    print(f'    Error: {e}')
                    
except Exception as e:
    print(f'ERROR: {e}')
    import traceback
    traceback.print_exc()
