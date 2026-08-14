#!/usr/bin/env python3
"""
Script para consultar la disponibilidad de Queries en diferentes empresas/schemas de SAP HANA.
NO modifica datos, solo consulta metadatos de Query Manager.
"""

import os
import sys
from dotenv import load_dotenv
from hdbcli import dbapi

# Conexion a SAP HANA (credenciales desde conf/sap.env)
load_dotenv('conf/sap.env')
CONNECTION_INFO = {
    "address": os.getenv('SAP_ADDRESS'),
    "port": int(os.getenv('SAP_PORT', '30015')),
    "user": os.getenv('SAP_USER'),
    "password": os.getenv('SAP_PASSWORD')
}

# Lista de Queries a buscar (extraida de todos los .py del proyecto)
QUERIES_TO_CHECK = [
    "Qy Asignaciones (OV + Ofertas) - Comercial",
    "INFORME DE FACTURACION",
    "INFORME DE VENTAS",
    "PENDIENTES DE ENTREGA",
    "QY Stock Motos",
    "Stock Motos Almacenes 1 y 80 - Tableros",
    "Stock x Almacen Motos"
]

# Empresas/Esquemas a verificar
EMPRESAS = ["LESA", "MELL", "MMSA", "RUTA6"]


def check_query_exists(schema, query_name):
    """Verifica si un query existe en el Query Manager del schema especificado."""
    try:
        conn = dbapi.connect(**CONNECTION_INFO)
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {schema}")
        cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
        result = cursor.fetchone()
        conn.close()
        return result is not None
    except Exception as e:
        print(f"[ERROR] Schema {schema}, Query '{query_name}': {e}")
        return False


def main():
    print("=== Verificacion de Queries en Query Manager (SAP HANA) ===\n")
    print(f"Conectando a: {CONNECTION_INFO['address']}:{CONNECTION_INFO['port']}")
    print(f"Usuario: {CONNECTION_INFO['user']}\n")

    # Resultados: dict[empresa][query] = bool
    resultados = {emp: {q: False for q in QUERIES_TO_CHECK} for emp in EMPRESAS}

    # Procesar cada empresa
    for empresa in EMPRESAS:
        print(f"\n* Verificando empresa: {empresa}")
        print("-" * 50)
        for query in QUERIES_TO_CHECK:
            exists = check_query_exists(empresa, query)
            resultados[empresa][query] = exists
            status = "[ENCONTRADO]" if exists else "[No encontrado]"
            print(f"  {status}: {query}")
        print()

    # Tabla resumen final
    print("\n" + "="*80)
    print(" RESUMEN DE DISPONIBILIDAD DE QUERIES POR EMPRESA")
    print("="*80)
    print(f"{'Query':<45} | {' | '.join(EMPRESAS):<30}")
    print("-" * 80)
    
    for query in QUERIES_TO_CHECK:
        row = f"{query:<45} | "
        row += " | ".join(
            "X" if resultados[emp][query] else " " * 1
            for emp in EMPRESAS
        )
        print(row)
    
    print("-" * 80)
    print("Leyenda: X = Query encontrado en esa empresa")
    print("="*80)

    # Solo empresas donde hay al menos un query encontrado
    print("\n\nEMPRESAS CON INFORMACION DISPONIBLE:")
    print("-" * 40)
    empresas_con_info = []
    for empresa in EMPRESAS:
        if any(resultados[empresa][q] for q in QUERIES_TO_CHECK):
            empresas_con_info.append(empresa)
    
    if empresas_con_info:
        for emp in empresas_con_info:
            count = sum(1 for q in QUERIES_TO_CHECK if resultados[emp][q])
            print(f"  * {emp} ({count} queries)")
    else:
        print("  (Ninguna empresa tiene queries disponibles)")

    print("\n✅ Verificacion completada.\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrumpido por el usuario.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        sys.exit(1)
