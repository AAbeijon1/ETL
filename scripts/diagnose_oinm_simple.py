#!/usr/bin/env python3
"""
Query simple a OINM con diferentes sintaxis.
"""
import os
from hdbcli import dbapi
from dotenv import load_dotenv

load_dotenv('conf/sap.env')

def get_sap_connection():
    return dbapi.connect(
        address=os.getenv('SAP_ADDRESS'),
        port=int(os.getenv('SAP_PORT')),
        user=os.getenv('SAP_USER'),
        password=os.getenv('SAP_PASSWORD')
    )

def main():
    conn = get_sap_connection()
    cursor = conn.cursor()
    
    # Probar diferentes esquemas
    schemas = ['LESA', 'RUTA6', 'MELL', 'MMSA']
    
    for schema in schemas:
        print(f"\n=== Probando {schema} ===")
        cursor.execute(f"SET SCHEMA {schema}")
        
        # Query 1: COUNT básico
        try:
            cursor.execute("SELECT COUNT(*) FROM OINM")
            count = cursor.fetchone()[0]
            print(f"  OINM registros: {count}")
        except Exception as e:
            print(f"  OINM COUNT error: {e}")
            continue
        
        # Query 2: TOP 1 con SELECT * (sin comillas)
        try:
            cursor.execute("SELECT TOP 1 * FROM OINM")
            cols = [d[0] for d in cursor.description]
            print(f"  Columnas OINM: {cols[:10]}... (total: {len(cols)})")
        except Exception as e:
            print(f"  OINM SELECT error: {e}")
        
        # Query 3: TOP 1 con comillas dobles
        try:
            cursor.execute('SELECT TOP 1 * FROM "OINM"')
            cols = [d[0] for d in cursor.description]
            print(f"  Columnas OINM (con comillas): {cols[:10]}... (total: {len(cols)})")
        except Exception as e:
            print(f"  OINM SELECT comillas error: {e}")
    
    conn.close()

if __name__ == '__main__':
    main()