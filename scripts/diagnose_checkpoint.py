"""
scripts/diagnose_checkpoint.py
Diagnóstico de diferencias entre SAP y PostgreSQL.
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, '/srv/etl')

from dotenv import load_dotenv
load_dotenv('/srv/etl/conf/sap.env')
load_dotenv('/srv/etl/conf/postgre.env')

from lib.sap_conn import get_query_from_manager
from lib.pg_conn import get_pg_engine
from sqlalchemy import text


EMPRESAS = ["LESA", "RUTA6", "MELL", "MMSA"]


def count_sap_rows(empresa, query_name):
    """Cuenta filas en SAP ejecutando la query completa."""
    query_sql = get_query_from_manager(empresa, query_name)
    if not query_sql:
        return None

    from hdbcli import dbapi
    try:
        conn = dbapi.connect(
            address=os.getenv('SAP_ADDRESS'),
            port=int(os.getenv('SAP_PORT')),
            user=os.getenv('SAP_USER'),
            password=os.getenv('SAP_PASSWORD')
        )
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {empresa}")

        if "[%0]" in query_sql or "[%1]" in query_sql:
            query_sql = query_sql.replace("[%0]", "'2020-01-01'").replace("[%1]", "'2099-12-31'")

        cursor.execute(f"SELECT COUNT(*) FROM ({query_sql}) AS t")
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else 0
    except Exception as e:
        print(f"      Error SAP {empresa}: {e}")
        return None


def count_pg_rows(engine, table_name, empresa):
    """Cuenta filas en PostgreSQL para una empresa."""
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text(f'SELECT COUNT(*) FROM "{table_name}" WHERE "CompanyDB" = :emp'),
                {"emp": empresa}
            )
            return result.fetchone()[0]
    except Exception as e:
        print(f"      Error PG: {e}")
        return None


def sum_column_pg(engine, table_name, empresa, column):
    """Suma una columna en PostgreSQL."""
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text(f'SELECT SUM(CAST("{column}" AS NUMERIC)) FROM "{table_name}" WHERE "CompanyDB" = :emp'),
                {"emp": empresa}
            )
            val = result.fetchone()[0]
            return float(val) if val else 0
    except:
        return None


def diagnose_tablero(tablero, queries):
    """Diagnostica un tablero completo."""
    print(f"\n{'='*70}")
    print(f"DIAGNÓSTICO: {tablero.upper()}")
    print(f"{'='*70}")

    engine = get_pg_engine(tablero)
    if not engine:
        print(f"  No se pudo conectar a PostgreSQL para {tablero}")
        return

    for q in queries:
        if isinstance(q, str):
            query_name = q
            table_name = q.lower().replace(" ", "_")[:63]
        else:
            query_name = q.get("query", "")
            table_name = q.get("table_name", query_name.lower().replace(" ", "_")[:63])

        print(f"\n  Query: {query_name}")
        print(f"  Tabla: {table_name}")

        total_sap = 0
        total_pg = 0
        empresa_counts = []

        for empresa in EMPRESAS:
            sap_count = count_sap_rows(empresa, query_name)
            pg_count = count_pg_rows(engine, table_name, empresa)

            if sap_count is not None and pg_count is not None:
                diff = sap_count - pg_count
                status = "✅" if diff == 0 else f"❌ DIF({diff:+d})"
                print(f"    {empresa}: SAP={sap_count:,} | PG={pg_count:,} | {status}")
                empresa_counts.append((empresa, sap_count, pg_count))
                total_sap += sap_count
                total_pg += pg_count
            elif sap_count is not None:
                print(f"    {empresa}: SAP={sap_count:,} | PG=ERROR")

        if total_sap > 0:
            diff_total = total_sap - total_pg
            status = "✅" if diff_total == 0 else f"❌ TOTAL DIF({diff_total:+d})"
            print(f"    TOTAL: SAP={total_sap:,} | PG={total_pg:,} | {status}")

            if diff_total != 0:
                print(f"    ⚠️  FILAS DIFERENTES - La diferencia está en la cantidad de datos")

                for empresa, sap, pg in empresa_counts:
                    if sap != pg:
                        print(f"      → {empresa}: {pg-sap:+d} filas extra en PG")

        engine.dispose()


def main():
    import json
    import os

    tableros_to_check = []

    tableros_dir = "tableros"

    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            config_path = os.path.join(tableros_dir, arg, "config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                queries = config.get("queries", [])
                if queries:
                    tableros_to_check.append((arg, queries))
            else:
                print(f"Tablero no encontrado: {arg}")
    else:
        print("Uso: python scripts/diagnose_checkpoint.py [tablero1] [tablero2] ...")
        print("Ejemplo: python scripts/diagnose_checkpoint.py ventas contables")
        return

    for tablero, queries in tableros_to_check:
        diagnose_tablero(tablero, queries)

    print(f"\n{'='*70}")
    print("DIAGNÓSTICO COMPLETADO")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
