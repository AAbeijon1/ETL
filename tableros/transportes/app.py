# ⚠️ Silenciar warnings
import warnings
import os
os.environ['PYTHONWARNINGS'] = 'ignore'
warnings.filterwarnings('ignore')

import sqlite3
import pandas as pd
from hdbcli import dbapi
from datetime import date, datetime
import argparse
import glob
import pyodbc
import json
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# --- 1. CONFIGURACIÓN ---
from dotenv import load_dotenv
load_dotenv('/srv/etl/conf/sap.env')
load_dotenv('/srv/etl/conf/sqlserver.env')

DIRECTORIO_TRABAJO = "/home/motomel/Reportes/Transportes"
HANA_CONF = {
    "address": os.getenv('SAP_ADDRESS'),
    "port": int(os.getenv('SAP_PORT', '30015')),
    "user": os.getenv('SAP_USER'),
    "password": os.getenv('SAP_PASSWORD')
}

INDICADORES_SHEET_ID = "1-96I_iSlI0ZZpBhrGu-5CvhmRgN81HO8T5Y1Wy9Zo1A"

EMPRESAS_REMITOS = {
    "LESA": {"schema": "LESA", "db": "INFOREMIGENE.db"},
    "MELL": {"schema": "MELL", "db": "INFOREMIGENEMELL.db"},
    "MMSA": {"schema": "MMSA", "db": "INFOREMIGENEMMSA.db"},
    "MAGNY": {"schema": "RUTA6", "db": "INFOREMIGENEMAGNY.db"}
}

SERIE_DEPOSITOS = {
    "LESA": {"schema": "LESA", "db": "SERIEXDEPO.db"},
    "MELL": {"schema": "MELL", "db": "SERIEXDEPOMELL.db"},
    "MMSA": {"schema": "MMSA", "db": "SERIEXDEPOMMSA.db"},
    "MAGNY": {"schema": "RUTA6", "db": "SERIEXDEPOMAGNY.db"}
}

STOCK_ALMACEN = {
    "LESA": {"schema": "LESA", "db": "stock_almacen_LESA.db"},
    "MELL": {"schema": "MELL", "db": "stock_almacen_MELL.db"},
    "MMSA": {"schema": "MMSA", "db": "stock_almacen_MMSA.db"},
    "MAGNY": {"schema": "RUTA6", "db": "stock_almacen_MAGNY.db"}
}

ORDENES_VENTA = {
    "LESA": {"schema": "LESA", "db": "ordenes_venta_LESA.db"},
    "MELL": {"schema": "MELL", "db": "ordenes_venta_MELL.db"},
    "MMSA": {"schema": "MMSA", "db": "ordenes_venta_MMSA.db"},
    "MAGNY": {"schema": "RUTA6", "db": "ordenes_venta_MAGNY.db"}
}

REMITOS_DETALLE = {
    "LESA": {"schema": "LESA", "db": "remitos_detalle_LESA.db"},
    "MELL": {"schema": "MELL", "db": "remitos_detalle_MELL.db"},
    "MMSA": {"schema": "MMSA", "db": "remitos_detalle_MMSA.db"},
    "MAGNY": {"schema": "RUTA6", "db": "remitos_detalle_MAGNY.db"}
}

SQL_SERVER_CONF = {
    "server": os.getenv('SQLSERVER_ADDRESS'),
    "database": os.getenv('SQLSERVER_DATABASE', 'SYNC_PROD'),
    "user": os.getenv('SQLSERVER_USER'),
    "password": os.getenv('SQLSERVER_PASSWORD')
}

# Archivos que NO se deben escanear (ya se procesan especial)
ARCHIVOS_EXCLUIDOS = {
    "union.db",
    "INFOREMIGENE.db", "INFOREMIGENEMELL.db", "INFOREMIGENEMMSA.db", "INFOREMIGENEMAGNY.db",
    "SERIEXDEPO.db", "SERIEXDEPOMELL.db", "SERIEXDEPOMMSA.db", "SERIEXDEPOMAGNY.db",
    "stock_almacen_LESA.db", "stock_almacen_MELL.db", "stock_almacen_MMSA.db", "stock_almacen_MAGNY.db",
    "ordenes_venta_LESA.db", "ordenes_venta_MELL.db", "ordenes_venta_MMSA.db", "ordenes_venta_MAGNY.db",
    "remitos_detalle_LESA.db", "remitos_detalle_MELL.db", "remitos_detalle_MMSA.db", "remitos_detalle_MAGNY.db",
    "DocumentosRuteados.db"
}

# --- 2. FUNCIONES DE AUTENTICACIÓN ---

def clean_json_keys(data):
    if isinstance(data, dict):
        return {k.strip(): clean_json_keys(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [clean_json_keys(item) for item in data]
    elif isinstance(data, str):
        return data.strip()
    return data

def get_google_credentials(scopes):
    sa_file = os.path.join(DIRECTORIO_TRABAJO, 'service_account.json')
    if not os.path.exists(sa_file):
        sa_file = os.path.join(DIRECTORIO_TRABAJO, 'transportes-etl-dd82aa18fbe5.json')
    
    if os.path.exists(sa_file):
        try:
            with open(sa_file, 'r') as f:
                data = clean_json_keys(json.load(f))
            return service_account.Credentials.from_service_account_info(data, scopes=scopes)
        except Exception:
            pass
    
    creds_file = os.path.join(DIRECTORIO_TRABAJO, 'credentials.json')
    if os.path.exists(creds_file):
        with open(creds_file, 'r') as f:
            data = clean_json_keys(json.load(f))
        creds = Credentials(
            token=data.get('access_token'),
            refresh_token=data.get('refresh_token'),
            token_uri=data.get('token_uri'),
            client_id=data.get('client_id'),
            client_secret=data.get('client_secret'),
            scopes=scopes
        )
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        return creds
    
    raise FileNotFoundError("No se encontraron credenciales válidas")

# --- 3. UTILIDADES ---

def get_last_date(db_path, table_name, date_column="DocDate"):
    if not os.path.exists(db_path):
        return "20210601"
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
        if not cursor.fetchone():
            conn.close()
            return "20210601"
        last_date = pd.read_sql(f"SELECT MAX({date_column}) FROM {table_name}", conn).iloc[0, 0]
        conn.close()
        return last_date.replace("-", "") if last_date else "20210601"
    except Exception:
        return "20210601"

def replace_placeholders(raw_query, start_date, end_date):
    today_str = end_date
    if "[%0]" in raw_query:
        if "'[%0]'" in raw_query or '"[%0]"' in raw_query:
            return raw_query.replace("[%0]", start_date).replace("[%1]", today_str)
        return raw_query.replace("[%0]", f"'{start_date}'").replace("[%1]", f"'{today_str}'")
    elif "{0}" in raw_query:
        if "'{0}'" in raw_query or '"{0}"' in raw_query:
            return raw_query.replace("{0}", start_date).replace("{1}", today_str)
        return raw_query.replace("{0}", f"'{start_date}'").replace("{1}", f"'{today_str}'")
    return raw_query

def fetch_query_from_hana(cursor, query_name):
    cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
    result = cursor.fetchone()
    return result[0] if result else None

def convertir_todo_a_string(df):
    """Convierte TODAS las columnas a string (para que Metabase las formatee)."""
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime('%Y-%m-%d')
        else:
            df[col] = df[col].astype(str).replace('nan', '')
    return df

def parse_date_columns(df):
    """Detecta columnas con nombre de fecha y las convierte a datetime nativo."""
    keywords = ['fecha', 'date']
    for col in df.columns:
        col_clean = col.lower().replace(' ', '').replace('_', '').replace('-', '')
        if any(kw in col_clean for kw in keywords):
            try:
                df[col] = pd.to_datetime(df[col].astype(str), errors='coerce', format='%Y/%m/%d')
            except:
                try:
                    df[col] = pd.to_datetime(df[col].astype(str), errors='coerce')
                except:
                    pass
    return df

# --- 4. PROCESOS ETL ---

def etl_remitos(full_load=False):
    mode = "FULL" if full_load else "INC"
    conn_hana = dbapi.connect(**HANA_CONF)
    total = 0
    
    try:
        for emp, conf in EMPRESAS_REMITOS.items():
            try:
                db_path = os.path.join(DIRECTORIO_TRABAJO, conf['db'])
                start_date = "20210601" if full_load else get_last_date(db_path, "INFOREMIGENE")
                
                cursor = conn_hana.cursor()
                cursor.execute(f"SET SCHEMA {conf['schema']}")
                raw_query = fetch_query_from_hana(cursor, "Informe de Remitos generados")
                
                if not raw_query: continue
                
                query = replace_placeholders(raw_query, start_date, date.today().strftime('%Y%m%d'))
                df = convertir_todo_a_string(pd.read_sql(query, conn_hana))
                
                if not df.empty:
                    with sqlite3.connect(db_path) as sqlite_conn:
                        if not full_load:
                            try:
                                f_date = datetime.strptime(start_date, '%Y%m%d').strftime('%Y-%m-%d')
                                sqlite_conn.execute(f"DELETE FROM INFOREMIGENE WHERE DocDate >= '{f_date}'")
                            except: pass
                        df.to_sql("INFOREMIGENE", sqlite_conn, if_exists=('replace' if full_load else 'append'), index=False)
                    total += len(df)
            except: pass
    finally:
        conn_hana.close()
    
    print(f"📦 Remitos [{mode}]: {total:,} registros")
    return total

def etl_asignaciones():
    conn_hana = dbapi.connect(**HANA_CONF)
    all_dfs = []
    
    try:
        for emp, conf in EMPRESAS_REMITOS.items():
            try:
                cursor = conn_hana.cursor()
                cursor.execute(f"SET SCHEMA {conf['schema']}")
                raw_query = fetch_query_from_hana(cursor, "Qy Asignaciones (OV sin Ofertas) - Logística")
                
                if not raw_query: continue
                
                query = replace_placeholders(raw_query, "20210601", date.today().strftime('%Y%m%d'))
                df = pd.read_sql(query, conn_hana) # Leemos el dataframe nativo primero
                
                if not df.empty:
                    df['Empresa'] = emp
                    
                    # ➜ REINTRODUCCIÓN DE LA LÓGICA DEL BACKUP (Antes de convertir a string)
                    if 'FechaOrdenVta' in df.columns:
                        df['Anio'] = pd.to_datetime(df['FechaOrdenVta'], errors='coerce').dt.year
                        df['Anio'] = df['Anio'].fillna(0).astype(int)
                        
                    if 'Fecha Actualización' in df.columns:
                        f_act = pd.to_datetime(df['Fecha Actualización'], errors='coerce')
                        df['Dias de Diferencia'] = (pd.Timestamp.now() - f_act).dt.days
                        df['Dias de Diferencia'] = df['Dias de Diferencia'].fillna(0).astype(int)
                    
                    # Ahora sí, convertimos todo a string para el formato uniforme de Metabase
                    df = convertir_todo_a_string(df)
                    all_dfs.append(df)
            except Exception as e:
                print(f"⚠️ Error en Asignaciones de {emp}: {e}")
        
        if all_dfs:
            final_df = pd.concat(all_dfs, ignore_index=True)
            output_path = os.path.join(DIRECTORIO_TRABAJO, "AsignacionesLogistica.db")
            with sqlite3.connect(output_path) as conn:
                final_df.to_sql("Asignaciones", conn, if_exists='replace', index=False)
    finally:
        conn_hana.close()
    
    total = len(final_df) if all_dfs else 0
    print(f"📋 Asignaciones: {total:,} registros (con Días de Diferencia)")
    return total

def etl_series_deposito(full_load=False):
    mode = "FULL" if full_load else "INC"
    conn_hana = dbapi.connect(**HANA_CONF)
    total = 0
    
    try:
        for emp, conf in SERIE_DEPOSITOS.items():
            try:
                db_path = os.path.join(DIRECTORIO_TRABAJO, conf['db'])
                table_name = "SeriesxDeposito"
                start_date = "20210601" if full_load else get_last_date(db_path, table_name)
                
                cursor = conn_hana.cursor()
                cursor.execute(f"SET SCHEMA {conf['schema']}")
                
                raw_query = None
                for qname in ["Series x Depósito", "Series x Deposito"]:
                    raw_query = fetch_query_from_hana(cursor, qname)
                    if raw_query: break
                
                if not raw_query: continue
                
                query = replace_placeholders(raw_query, start_date, date.today().strftime('%Y%m%d'))
                df = convertir_todo_a_string(pd.read_sql(query, conn_hana))
                
                if not df.empty:
                    with sqlite3.connect(db_path) as sqlite_conn:
                        if not full_load:
                            try:
                                f_date = datetime.strptime(start_date, '%Y%m%d').strftime('%Y-%m-%d')
                                sqlite_conn.execute(f"DELETE FROM {table_name} WHERE DocDate >= '{f_date}'")
                            except:
                                sqlite_conn.execute(f"DROP TABLE IF EXISTS {table_name}")
                        df.to_sql(table_name, sqlite_conn, if_exists=('replace' if full_load else 'append'), index=False)
                    total += len(df)
            except: pass
    finally:
        conn_hana.close()
    
    print(f"🔢 Series [{mode}]: {total:,} registros")
    return total

def etl_stock_almacen():
    conn_hana = dbapi.connect(**HANA_CONF)
    total = 0
    
    try:
        for emp, conf in STOCK_ALMACEN.items():
            try:
                db_path = os.path.join(DIRECTORIO_TRABAJO, conf['db'])
                cursor = conn_hana.cursor()
                cursor.execute(f"SET SCHEMA {conf['schema']}")
                raw_query = fetch_query_from_hana(cursor, "Stock x Almacén_Todos los Artículos")
                
                if not raw_query: continue
                
                df = convertir_todo_a_string(pd.read_sql(raw_query, conn_hana))
                
                if not df.empty:
                    with sqlite3.connect(db_path) as sqlite_conn:
                        df.to_sql("StockAlmacen", sqlite_conn, if_exists='replace', index=False)
                    total += len(df)
            except: pass
    finally:
        conn_hana.close()
    
    print(f"📊 Stock [FULL]: {total:,} registros")
    return total

def etl_ordenes_venta(full_load=False):
    mode = "FULL" if full_load else "INC"
    conn_hana = dbapi.connect(**HANA_CONF)
    total = 0
    
    try:
        for emp, conf in ORDENES_VENTA.items():
            try:
                db_path = os.path.join(DIRECTORIO_TRABAJO, conf['db'])
                start_date = "20210601" if full_load else get_last_date(db_path, "OrdenesVenta")
                
                cursor = conn_hana.cursor()
                cursor.execute(f"SET SCHEMA {conf['schema']}")
                raw_query = fetch_query_from_hana(cursor, "Listado de Órdendes de Venta (todas las Unidades de Negocio)")
                
                if not raw_query: continue
                
                query = replace_placeholders(raw_query, start_date, date.today().strftime('%Y%m%d'))
                df = convertir_todo_a_string(pd.read_sql(query, conn_hana))
                
                if not df.empty:
                    with sqlite3.connect(db_path) as sqlite_conn:
                        if not full_load:
                            try:
                                f_date = datetime.strptime(start_date, '%Y%m%d').strftime('%Y-%m-%d')
                                sqlite_conn.execute(f"DELETE FROM OrdenesVenta WHERE DocDate >= '{f_date}'")
                            except: pass
                        df.to_sql("OrdenesVenta", sqlite_conn, if_exists=('replace' if full_load else 'append'), index=False)
                    total += len(df)
            except: pass
    finally:
        conn_hana.close()
    
    print(f"🛒 Órdenes [{mode}]: {total:,} registros")
    return total

def etl_remitos_detalle(full_load=False):
    mode = "FULL" if full_load else "INC"
    conn_hana = dbapi.connect(**HANA_CONF)
    total = 0
    
    try:
        for emp, conf in REMITOS_DETALLE.items():
            try:
                db_path = os.path.join(DIRECTORIO_TRABAJO, conf['db'])
                start_date = "20240101"
                
                cursor = conn_hana.cursor()
                cursor.execute(f"SET SCHEMA {conf['schema']}")
                raw_query = fetch_query_from_hana(cursor, "Detalle de Remitos por fecha con unidad de negocio (test)")
                
                if not raw_query: continue
                
                query = replace_placeholders(raw_query, start_date, date.today().strftime('%Y%m%d'))
                df = convertir_todo_a_string(pd.read_sql(query, conn_hana))
                
                if not df.empty:
                    with sqlite3.connect(db_path) as sqlite_conn:
                        if not full_load:
                            try:
                                f_date = datetime.strptime(start_date, '%Y%m%d').strftime('%Y-%m-%d')
                                sqlite_conn.execute(f"DELETE FROM RemitosDetalle WHERE DocDate >= '{f_date}'")
                            except: pass
                        df.to_sql("RemitosDetalle", sqlite_conn, if_exists=('replace' if full_load else 'append'), index=False)
                    total += len(df)
            except: pass
    finally:
        conn_hana.close()
    
    print(f"📄 RemitosDet [{mode}]: {total:,} registros")
    return total

def etl_documentos_ruteados(full_load=False):
    mode = "FULL" if full_load else "INC"
    db_path = os.path.join(DIRECTORIO_TRABAJO, "DocumentosRuteados.db")
    table_name = "DocumentosRuteados"
    start_date = "20210601" if full_load else get_last_date(db_path, table_name, "[FECHA DESPACHO]")
    
    try:
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SQL_SERVER_CONF['server']};DATABASE={SQL_SERVER_CONF['database']};UID={SQL_SERVER_CONF['user']};PWD={SQL_SERVER_CONF['password']};TrustServerCertificate=yes"
        conn_sql = pyodbc.connect(conn_str, timeout=30)
        
        query = f"SELECT * FROM dbo.Documentos_ruteados WHERE [FECHA DESPACHO] >= CAST('{start_date}' AS DATE)"
        df = convertir_todo_a_string(pd.read_sql(query, conn_sql))
        
        if not df.empty:
            with sqlite3.connect(db_path) as sqlite_conn:
                df.to_sql(table_name, sqlite_conn, if_exists='replace' if full_load else 'append', index=False)
        
        conn_sql.close()
        print(f"🚚 Ruteados [{mode}]: {len(df):,} registros")
        return len(df)
    except Exception as e:
        print(f"🚚 Ruteados: ❌ {e}")
        return 0

def etl_tarifario():
    FILE_ID = "16-pyOfIE15pyqINd1eCIFvMzpY0wCxe-"
    xlsx_path = os.path.join(DIRECTORIO_TRABAJO, "Tarifario para Metabase.xlsx")
    
    try:
        service = build('drive', 'v3', credentials=get_google_credentials(['https://www.googleapis.com/auth/drive.readonly']))
        request = service.files().get_media(fileId=FILE_ID)
        with open(xlsx_path, 'wb') as f:
            downloader = MediaIoBaseDownload(f, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        
        xl = pd.ExcelFile(xlsx_path, engine='openpyxl')
        total = 0
        
        for sheet_name in xl.sheet_names:
            df = pd.read_excel(xl, sheet_name=sheet_name)
            df.columns = [c.strip().replace(" ", "_") for c in df.columns]
            
            for col in df.columns:
                if any(x in col for x in ["COSTO", "CAJÓN", "AFORO", "ESTADÍA", "CLIENTE"]):
                    df[col] = pd.to_numeric(
                        df[col].astype(str).str.replace("$", "").str.replace(".", "").str.replace(",", ".").str.strip(),
                        errors="coerce"
                    )
            
            db_path = os.path.join(DIRECTORIO_TRABAJO, f"tarifario_{sheet_name.lower().replace(' ', '_')}.db")
            with sqlite3.connect(db_path) as conn:
                df.to_sql(sheet_name.replace(" ", "_"), conn, if_exists="replace", index=False)
            total += len(df)
        
        print(f"💰 Tarifario: {total:,} registros")
        return total
    except Exception as e:
        print(f"💰 Tarifario: ❌ {e}")
        return 0

# --- 5. ETL DINÁMICO DE INDICADORES ---

def read_sheet_data(service, sheet_id, sheet_name):
    try:
        result = service.spreadsheets().values().get(
            spreadsheetId=sheet_id,
            range=f"{sheet_name}!A:ZZ",
            valueRenderOption='FORMATTED_VALUE'
        ).execute()
        values = result.get('values', [])
        
        if not values:
            return pd.DataFrame()
        
        max_cols = max(len(row) for row in values)
        normalized = [row + [''] * (max_cols - len(row)) for row in values]
        
        header = normalized[0]
        for i in range(len(header)):
            if not header[i] or header[i].strip() == '':
                header[i] = f"Columna_{i+1}"
        
        seen = {}
        for i, col in enumerate(header):
            if col in seen:
                seen[col] += 1
                header[i] = f"{col}_{seen[col]}"
            else:
                seen[col] = 0
        
        df = pd.DataFrame(normalized[1:], columns=header).dropna(how='all')
        df = parse_date_columns(df)
        for col in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].astype(str).replace('nan', '')
        return df
        
    except Exception as e:
        print(f"❌ Error leyendo hoja {sheet_name}: {e}")
        return pd.DataFrame()

def etl_indicadores():
    try:
        service = build('sheets', 'v4', credentials=get_google_credentials(['https://www.googleapis.com/auth/spreadsheets.readonly']))
        
        spreadsheet = service.spreadsheets().get(spreadsheetId=INDICADORES_SHEET_ID).execute()
        sheets = spreadsheet.get('sheets', [])
        
        hojas_procesadas = []
        total = 0
        
        for sheet in sheets:
            sheet_name = sheet['properties']['title']
            try:
                df = read_sheet_data(service, INDICADORES_SHEET_ID, sheet_name)
                
                if not df.empty:
                    safe_name = sheet_name.strip().replace(" ", "_").replace("-", "_")
                    db_path = os.path.join(DIRECTORIO_TRABAJO, f"indicadores_{safe_name}.db")
                    
                    with sqlite3.connect(db_path) as conn:
                        df.to_sql(safe_name, conn, if_exists='replace', index=False)
                    
                    hojas_procesadas.append((f"indicadores_{safe_name}.db", safe_name))
                    total += len(df)
            except Exception as e:
                print(f"⚠️ Error en {sheet_name}: {e}")
        
        print(f"📈 Indicadores: {len(sheets)} hojas → {total:,} registros")
        return hojas_procesadas
        
    except Exception as e:
        print(f"📈 Indicadores: ❌ {e}")
        return []

# --- 6. UNIFICACIÓN GLOBAL (CORREGIDA) ---

def union_global(hojas_indicadores=None):
    """Genera union.db escaneando TODOS los archivos .db"""
    output_db = os.path.join(DIRECTORIO_TRABAJO, "union.db")
    if os.path.exists(output_db): os.remove(output_db)
    
    tablas_cargadas = 0
    total_registros = 0
    
    with sqlite3.connect(output_db) as conn_union:
        # A. Consolidar tablas multi-empresa
        consolidaciones = [
            ("INFOREMIGENE", EMPRESAS_REMITOS, "INFOREMIGENE"),
            ("SERIEXDEPO", SERIE_DEPOSITOS, "SeriesxDeposito"),
            ("StockAlmacen", STOCK_ALMACEN, "StockAlmacen"),
            ("OrdenesVenta", ORDENES_VENTA, "OrdenesVenta"),
            ("RemitosDetalle", REMITOS_DETALLE, "RemitosDetalle"),
        ]
        
        for tabla_final, empresas_dict, tabla_origen in consolidaciones:
            for emp, conf in empresas_dict.items():
                path_src = os.path.join(DIRECTORIO_TRABAJO, conf['db'])
                if os.path.exists(path_src):
                    try:
                        with sqlite3.connect(path_src) as src:
                            df = pd.read_sql(f"SELECT * FROM {tabla_origen}", src)
                            if not df.empty:
                                df['Empresa'] = emp
                                df.to_sql(tabla_final, conn_union, if_exists='append', index=False)
                                tablas_cargadas += 1
                                total_registros += len(df)
                    except Exception as e:
                        print(f"⚠️ Error en {tabla_final} ({emp}): {e}")
        
        # B. Documentos Ruteados
        path_src = os.path.join(DIRECTORIO_TRABAJO, "DocumentosRuteados.db")
        if os.path.exists(path_src):
            try:
                with sqlite3.connect(path_src) as src:
                    df = pd.read_sql("SELECT * FROM DocumentosRuteados", src)
                    if not df.empty:
                        df.to_sql("DocumentosRuteados", conn_union, if_exists='append', index=False)
                        tablas_cargadas += 1
                        total_registros += len(df)
            except Exception as e:
                print(f"⚠️ Error en DocumentosRuteados: {e}")
        
        # C. Hojas de indicadores
        if hojas_indicadores:
            for db_file, table_name in hojas_indicadores:
                path_src = os.path.join(DIRECTORIO_TRABAJO, db_file)
                if os.path.exists(path_src):
                    try:
                        with sqlite3.connect(path_src) as src:
                            df = pd.read_sql(f"SELECT * FROM {table_name}", src)
                            if not df.empty:
                                df.to_sql(table_name, conn_union, if_exists='append', index=False)
                                tablas_cargadas += 1
                                total_registros += len(df)
                    except Exception as e:
                        print(f"⚠️ Error en {table_name}: {e}")
        
        # D. ESCANEO AUTOMÁTICO DE TODOS LOS DEMÁS ARCHIVOS .db
        todos_dbs = glob.glob(os.path.join(DIRECTORIO_TRABAJO, "*.db"))
        
        for db_path in todos_dbs:
            db_name = os.path.basename(db_path)
            
            # Excluir union.db y los que ya procesamos
            if db_name in ARCHIVOS_EXCLUIDOS:
                continue
            
            # Excluir indicadores (ya se procesaron arriba)
            if hojas_indicadores and any(db_name == db for db, _ in hojas_indicadores):
                continue
            
            prefix = os.path.splitext(db_name)[0]
            
            try:
                with sqlite3.connect(db_path) as src:
                    tables = src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
                    
                    for t in tables:
                        tabla_origen = t[0]
                        try:
                            df = pd.read_sql(f"SELECT * FROM [{tabla_origen}]", src)
                            if not df.empty:
                                # Mantener nombre: prefix_tabla
                                nombre_final = f"{prefix}_{tabla_origen}"
                                df.to_sql(nombre_final, conn_union, if_exists='append', index=False)
                                tablas_cargadas += 1
                                total_registros += len(df)
                        except Exception:
                            pass
            except Exception as e:
                print(f"⚠️ Error escaneando {db_name}: {e}")
    
    print(f"✅ union.db: {tablas_cargadas} tablas | {total_registros:,} registros")

# --- MAIN ---

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-full", action="store_true", help="Carga completa")
    args = parser.parse_args()
    
    print(f"\n🚀 ETL Transportes | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("─" * 50)
    
    resultados = {}
    
    resultados['Remitos'] = etl_remitos(full_load=args.full)
    resultados['Asignaciones'] = etl_asignaciones()
    resultados['Series'] = etl_series_deposito(full_load=args.full)
    resultados['Ruteados'] = etl_documentos_ruteados(full_load=args.full)
    resultados['Stock'] = etl_stock_almacen()
    resultados['Órdenes'] = etl_ordenes_venta(full_load=args.full)
    resultados['RemitosDet'] = etl_remitos_detalle(full_load=args.full)
    resultados['Tarifario'] = etl_tarifario()
    hojas = etl_indicadores()
    
    union_global(hojas_indicadores=hojas)
    
    print("─" * 50)
    total_general = sum(v for v in resultados.values() if isinstance(v, int))
    print(f"📊 TOTAL: {total_general:,} registros")
    print(f"✅ union.db generado\n")