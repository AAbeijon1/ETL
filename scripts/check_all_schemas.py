#!/usr/bin/env python3
"""
Diagnosticar en TODOS los schemas para encontrar movimientos.
"""
import os
from hdbcli import dbapi
from dotenv import load_dotenv

load_dotenv('conf/sap.env')

SCHEMAS = ['LESA', 'MELL', 'MMSA', 'RUTA6']

conn = dbapi.connect(
    address=os.getenv('SAP_ADDRESS'),
    port=int(os.getenv('SAP_PORT')),
    user=os.getenv('SAP_USER'),
    password=os.getenv('SAP_PASSWORD')
)
cursor = conn.cursor()

print("=== Buscando movimientos 29-30/04/2026 en TODOS los schemas ===")

for schema in SCHEMAS:
    cursor.execute(f"SET SCHEMA {schema}")
    
    # Verificar si hay datos
    try:
        cursor.execute("""
            SELECT "Warehouse", COUNT(*) 
            FROM "OINM"
            WHERE "DocDate" >= '20260429' AND "DocDate" <= '20260430'
            GROUP BY "Warehouse"
            ORDER BY COUNT(*) DESC
            LIMIT 5
        """)
        rows = cursor.fetchall()
        if rows:
            print(f"\n{schema}:")
            for whs, cnt in rows:
                print(f"  Almacén '{whs}': {cnt} registros")
    except Exception as e:
        print(f"{schema}: Error - {e}")

conn.close()