#!/usr/bin/env python3
"""
Query final para Auditoría de Stock - Con columna Cantidad.
"""
import os
from hdbcli import dbapi
from dotenv import load_dotenv
from datetime import date

load_dotenv('conf/sap.env')

QUERY_STOCK_AUDIT = """
SELECT 
    T0."ItemCode" AS "Número de artículo",
    T0."Dscription" AS "Descripción",
    T0."TaxDate" AS "Fecha del sistema",
    T0."DocDate" AS "Fecha de contabilización",
    T0."BASE_REF" AS "Documento",
    T0."Warehouse" AS "Almacén",
    T0."InQty" - T0."OutQty" AS "Cantidad",
    T0."Price" AS "Costos",
    T0."TransValue" AS "Valor trans."
FROM "OINM" T0
WHERE T0."DocDate" BETWEEN '[%0]' AND '[%1]'
  AND T0."Warehouse" IN ('01', '79', '1', '999')
  AND (T0."InQty" <> 0 OR T0."OutQty" <> 0)
"""

def main():
    conn = dbapi.connect(
        address=os.getenv('SAP_ADDRESS'),
        port=int(os.getenv('SAP_PORT')),
        user=os.getenv('SAP_USER'),
        password=os.getenv('SAP_PASSWORD')
    )
    cursor = conn.cursor()
    cursor.execute("SET SCHEMA LESA")
    
    # Test con fechas del usuario
    start = "20260429"
    end = "20260430"
    query = QUERY_STOCK_AUDIT.replace("[%0]", start).replace("[%1]", end)
    
    cursor.execute(query)
    rows = cursor.fetchall()
    
    print(f"=== Encontrados {len(rows)} registros ===\n")
    print("Columnas:", [d[0] for d in cursor.description])
    
    for row in rows[:5]:
        print(row)
    
    conn.close()

if __name__ == '__main__':
    main()