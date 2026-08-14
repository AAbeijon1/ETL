#!/usr/bin/env python3
"""
Diagnóstico profundo de la tabla OINM en SAP HANA.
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
    print("Conectando a SAP HANA...")
    conn = get_sap_connection()
    cursor = conn.cursor()
    cursor.execute("SET SCHEMA LESA")
    
    # 1. Ver qué schemas tienen OINM
    print("\n=== Schemas con tabla OINM ===")
    cursor.execute("""
        SELECT DISTINCT SCHEMA_NAME 
        FROM TABLES 
        WHERE TABLE_NAME = 'OINM'
    """)
    for row in cursor.fetchall():
        print(f"  Schema: {row[0]}")
    
    # 2. Ver estructura con sys.columns
    print("\n=== Columnas usando sys.column_columns ===")
    cursor.execute("""
        SELECT COLUMN_NAME, POSITION, DATA_TYPE_NAME 
        FROM SYS.COLUMNS 
        WHERE SCHEMA_NAME = 'LESA' AND TABLE_NAME = 'OINM'
        ORDER BY POSITION
    """)
    cols = cursor.fetchall()
    if cols:
        for col in cols[:20]:
            print(f"  {col[1]}: {col[0]} ({col[2]})")
        print(f"  ... total: {len(cols)} columnas")
    else:
        print("  No se encontraron columnas")
    
    # 3. Intentar query simple sin ninguna columna específica
    print("\n=== Prueba básica COUNT ===")
    try:
        cursor.execute("SELECT COUNT(*) FROM OINM")
        count = cursor.fetchone()[0]
        print(f"  Total registros en OINM: {count}")
    except Exception as e:
        print(f"  Error COUNT: {e}")
    
    # 4. Listar todos los schemas para ver cuál tiene los movimientos
    print("\n=== Tablas con movimientos de stock (OINM/OITM) ===")
    cursor.execute("""
        SELECT SCHEMA_NAME, TABLE_NAME, RECORD_COUNT 
        FROM M_TABLES 
        WHERE TABLE_NAME IN ('OINM', 'OITM', 'OITW')
        ORDER BY SCHEMA_NAME
    """)
    for row in cursor.fetchall():
        print(f"  {row[0]}.{row[1]}: {row[2]} registros")
    
    conn.close()
    print("\nListo.")

if __name__ == '__main__':
    main()