#!/usr/bin/env python3
"""
Listar todas las columnas de OINM.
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
    
    # Obtener todas las columnas
    cursor.execute("SELECT TOP 1 * FROM OINM")
    all_cols = [d[0] for d in cursor.description]
    
    print("=== Todas las columnas de OINM ===")
    for i, col in enumerate(all_cols, 1):
        print(f"{i:3}. {col}")
    
    # Buscar columnas que contengan palabras clave
    keywords = ['item', 'whs', 'qty', 'warehouse', 'stock', 'value', 'price', 'almacen']
    print("\n=== Columnas relacionadas con stock/item/almacen ===")
    for col in all_cols:
        if any(kw in col.lower() for kw in keywords):
            print(f"  {col}")
    
    conn.close()

if __name__ == '__main__':
    main()