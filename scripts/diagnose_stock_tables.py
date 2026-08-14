#!/usr/bin/env python3
"""
Diagnóstico de estructura de tablas SAP HANA para el informe de auditoría de stock.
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

def explore_table(conn, schema, table_name):
    """Explora las columnas de una tabla en SAP HANA."""
    cursor = conn.cursor()
    cursor.execute(f"SET SCHEMA {schema}")
    
    # Obtener columnas
    cursor.execute(f"""
        SELECT COLUMN_NAME 
        FROM TABLE_COLUMNS 
        WHERE SCHEMA_NAME = '{schema}' AND TABLE_NAME = '{table_name}'
        ORDER BY POSITION
    """)
    
    columns = [row[0] for row in cursor.fetchall()]
    print(f"\n=== Columnas de {schema}.{table_name} ===")
    for col in columns:
        print(f"  - {col}")
    
    return columns

def main():
    print("Conectando a SAP HANA...")
    conn = get_sap_connection()
    
    # Explorar las tablas relevantes
    tables = [
        ('LESA', 'OINM'),  # Movimientos de inventario
        ('LESA', 'OITM'),  # Maestro de artículos
        ('LESA', 'OITW'),  # Stock por almacén
    ]
    
    for schema, table in tables:
        try:
            explore_table(conn, schema, table)
        except Exception as e:
            print(f"Error explorando {schema}.{table}: {e}")
    
    # Hacer un query de prueba simple
    print("\n=== Query de prueba OINM (5 filas) ===")
    cursor = conn.cursor()
    cursor.execute("SET SCHEMA LESA")
    
    try:
        cursor.execute("""
            SELECT TOP 5 
                "ItemCode",
                "WhsCode",
                "DocDate",
                "InQty",
                "OutQty",
                "TransValue"
            FROM "OINM"
            WHERE "DocDate" >= '20260429' AND "DocDate" <= '20260430'
        """)
        rows = cursor.fetchall()
        print(f"Encontrados {len(rows)} registros")
        if rows:
            print("Columnas:", [desc[0] for desc in cursor.description])
            for row in rows[:3]:
                print(row)
    except Exception as e:
        print(f"Error en query: {e}")
    
    conn.close()
    print("\nListo.")

if __name__ == '__main__':
    main()