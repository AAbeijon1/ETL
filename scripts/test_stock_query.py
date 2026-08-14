#!/usr/bin/env python3
"""
Test de query corregida para auditoría de stock.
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
    cursor.execute("SET SCHEMA LESA")
    
    # Query CORREGIDA usando los nombres reales de columnas
    print("=== Query de prueba CORREGIDA ===")
    query = """
        SELECT TOP 10
            "ItemCode" AS "Número de artículo",
            "Dscription" AS "Descripción",
            "DocDate" AS "Fecha de contabilización",
            "Warehouse" AS "Almacén",
            "InQty" AS "Entrada",
            "OutQty" AS "Salida",
            "Price" AS "Costos",
            "TransValue" AS "Valor trans."
        FROM "OINM"
        WHERE "DocDate" >= '20260429' AND "DocDate" <= '20260430'
          AND "Warehouse" IN ('01', '500', '67', '999')
    """
    
    try:
        cursor.execute(query)
        rows = cursor.fetchall()
        cols = [d[0] for d in cursor.description]
        print(f"Columnas: {cols}")
        print(f"\nEncontrados {len(rows)} registros")
        for row in rows:
            print(row)
    except Exception as e:
        print(f"Error: {e}")
    
    conn.close()

if __name__ == '__main__':
    main()