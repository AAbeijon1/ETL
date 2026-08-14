#!/usr/bin/env python3
"""
Diagnostico: Verificar disponibilidad de queries en cada esquema SAP.
"""
import os
from hdbcli import dbapi
from dotenv import load_dotenv

load_dotenv('conf/sap.env')

QUERY_NAMES = [
    "Universo de Cobranzas - Apertura de valores y Retenciones (XLSX)",
    "Informe Crediticio (XLSX)"
]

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
    
    schemas = ['LESA', 'RUTA6', 'MELL', 'MMSA']
    
    for schema in schemas:
        print(f"\n=== {schema} ===")
        cursor.execute(f'SET SCHEMA {schema}')
        
        for query_name in QUERY_NAMES:
            cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
            result = cursor.fetchone()
            status = "ENCONTRADA" if result else "NO ENCONTRADA"
            print(f"  {query_name[:50]}... -> {status}")
    
    conn.close()

if __name__ == '__main__':
    main()