import sqlite3
import pandas as pd
from hdbcli import dbapi
from datetime import datetime, date

def create_connection(db_file):
    try:
        conn = sqlite3.connect(db_file)
        return conn
    except sqlite3.Error as e:
        print(f"Error connecting to database: {e}")
        return None

def get_query_from_manager(query_name):
    """Obtiene la consulta del Query Manager.
    
    Busca primero en OUQR (queries compartidas/globales), luego en OWTR (queries personales).
    """
    connection_info = {
    }
    try:
        conn = dbapi.connect(**connection_info)
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA LESA")
        
        cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
        result = cursor.fetchone()
        if result is not None:
            print("\nConsulta obtenida exitosamente desde OUQR")
            return result[0]
        
        for col in ['"QString"', '"QueryText"', '"QuerySQL"', '"SQL"', '"Query"']:
            try:
                cursor.execute(f'SELECT {col} FROM "OWTR" WHERE "QName" = ?', (query_name,))
                result = cursor.fetchone()
                if result is not None:
                    print(f"[WARNING] Query '{query_name}' encontrada en OWTR (query personal)")
                    print("\nConsulta obtenida exitosamente desde OWTR")
                    return result[0]
            except:
                continue
        
        print(f"\nNo se encontró la consulta '{query_name}' en Query Manager")
        print("Verifique que el nombre sea exactamente igual al que aparece en SAP")
        return None
    except Exception as e:
        print(f"\nError obteniendo consulta desde Query Manager: {e}")
        return None
    finally:
        if conn:
            conn.close()

def execute_hana_query(query):
    """Ejecuta la consulta en HANA"""
    connection_info = {

    }
    try:
        conn = dbapi.connect(**connection_info)
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA LESA")  # Mantiene LESA
        
        if "[%0]" in query or "[%1]" in query:
            start_date = "20210601"
            end_date = date.today().strftime('%Y%m%d')
            query = query.replace("[%0]", f"'{start_date}'")
            query = query.replace("[%1]", f"'{end_date}'")
        
        print("\nEjecutando consulta...")
        df = pd.read_sql(query, conn)
        
        print(f"\nRegistros obtenidos: {len(df)}")
        print("\nColumnas en el resultado:")
        for col in df.columns:
            print(f"  - {col}")
            nunique = df[col].nunique()
            print(f"    Valores únicos: {nunique}")
        return df
    except Exception as e:
        print(f"\nError al ejecutar la consulta: {str(e)}")
        return None
    finally:
        if conn:
            conn.close()

def insert_data(conn, table_name, df):
    """Guarda los datos en SQLite"""
    try:
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].dt.strftime('%Y-%m-%d')
        
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"\nDatos guardados en tabla '{table_name}'")
        print(f"Total de registros en la base de datos: {count}")
    except Exception as e:
        print(f"\nError al guardar los datos: {e}")

def main():
    print("\n=== SAP Query Manager ETL (LESA) ===")
    print("Este programa extrae datos desde SAP Query Manager")
    
    query_name = "INFORME DE FACTURACION"
    table_name = "FACTURACION"
    database = "FACTURACIONV.db"  # Mantiene nombre original
    
    conn = create_connection(database)
    if conn is None:
        return
    
    try:
        query = get_query_from_manager(query_name)
        if query is not None:
            df = execute_hana_query(query)
            if df is not None and not df.empty:
                insert_data(conn, table_name, df)
                print("\n¡Proceso completado con éxito!")
            else:
                print("\nError: No se obtuvieron datos")
    except Exception as e:
        print(f"\nError durante la ejecución: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    main()
