#!/usr/bin/env python3
"""Diagnosticar almacenes con movimientos."""
import os
from hdbcli import dbapi
from dotenv import load_dotenv

load_dotenv('conf/sap.env')

conn = dbapi.connect(
    address=os.getenv('SAP_ADDRESS'),
    port=int(os.getenv('SAP_PORT')),
    user=os.getenv('SAP_USER'),
    password=os.getenv('SAP_PASSWORD')
)
cursor = conn.cursor()
cursor.execute("SET SCHEMA LESA")

# Ver conteo por almacén
print("=== Registros por almacén (29-30/04/2026) ===")
cursor.execute("""
    SELECT "Warehouse", COUNT(*) as Cant
    FROM "OINM"
    WHERE "DocDate" >= '20260429' AND "DocDate" <= '20260430'
    GROUP BY "Warehouse"
    ORDER BY Cant DESC
""")
for row in cursor.fetchall():
    print(f"  {row[0]}: {row[1]} registros")

# Verificar almacenes específicos
print("\n=== Almacenes solicitados ===")
for whs in ['01', '500', '67', '999']:
    cursor.execute(f"""
        SELECT COUNT(*) FROM "OINM"
        WHERE "DocDate" >= '20260429' AND "DocDate" <= '20260430'
          AND "Warehouse" = '{whs}'
    """)
    count = cursor.fetchone()[0]
    print(f"  Almacén {whs}: {count} registros")

conn.close()