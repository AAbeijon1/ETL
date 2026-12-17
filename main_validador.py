"""
main_validador.py
Validador único unificado: compara agregados (SUM por columna numérica + row count)
entre CADA fuente (SAP, Google Sheets, Siomaa, DEPC, SQL Server, SQLite) y su tabla
en PostgreSQL. El objetivo es asegurar que PG iguala exactamente a la fuente (sin
duplicados): si PG tiene filas de más, el row count y los SUM difieren.

Detecta columnas numéricas aunque la fuente las traiga como texto
('$1.234,56', '1,234.56', etc.).

Uso:
    python main_validador.py                       # todos los tableros
    python main_validador.py ventas                # un tablero
    python main_validador.py ventas "Ofertas"      # tablero + filtro de query
    python main_validador.py sap | sheets | siomaa | depc | sqlserver | sqlite
"""
import os
import sys
import gc
import re
import sqlite3
import pandas as pd
from sqlalchemy import text, inspect
from datetime import datetime, date, timedelta

from dotenv import load_dotenv

load_dotenv('conf/postgre.env')
load_dotenv('conf/sap.env')
load_dotenv('conf/siomaa.env')
load_dotenv('conf/depc.env')
load_dotenv('conf/sqlserver.env')

from lib.etl_shared import EMPRESAS, TABLEROS_DIR, clean_name
from lib.etl_config import load_tablero_config, filter_tableros_by_source
from lib.etl_sqlserver import resolve_sqlserver_sql

VALIDATION_TOLERANCE = 0.01


# ═══════════════════════════════════════════════════════════════════════════════
# 1. UTILIDADES NUMÉRICAS (detección robusta: números que vienen como texto)
# ═══════════════════════════════════════════════════════════════════════════════

def _parse_local_number(v):
    """Convierte un valor a float tolerando formatos localizados
    ('$1.234,56', '1,234.56', '1.234', '1.234,5', '%12,3'). Devuelve None si no es numérico."""
    if v is None:
        return None
    s = str(v).strip().replace('$', '').replace('%', '').replace(' ', '')
    low = s.lower()
    if not s or low in ('nan', 'none', 'null', 'n/a', 'na', '-', '--'):
        return None
    try:
        return float(s)
    except ValueError:
        pass
    if ',' in s and '.' in s:
        # El separador decimal es el que aparece último
        if s.rfind(',') > s.rfind('.'):
            s = s.replace('.', '').replace(',', '.')
        else:
            s = s.replace(',', '')
    elif ',' in s:
        # Solo coma: grupos de miles (1,234,567) vs decimal (12,5)
        if re.fullmatch(r'-?\d{1,3}(,\d{3})+(\.\d+)?', s):
            s = s.replace(',', '')
        else:
            s = s.replace(',', '.')
    elif s.count('.') > 1:
        # Puntos múltiples: miles con punto (1.234.567,89)
        idx = s.rfind('.')
        s = s[:idx].replace('.', '') + s[idx:]
    try:
        return float(s)
    except ValueError:
        return None


def to_numeric_series(series):
    """Coerce una Series a numérico tolerando que los números vengan como texto."""
    try:
        if pd.api.types.is_numeric_dtype(series):
            return pd.to_numeric(series, errors='coerce')
    except Exception:
        pass
    return series.apply(_parse_local_number)


def is_numeric_column(series):
    """True si >= 80% de los valores no nulos de la muestra son numéricos."""
    sample = series.dropna().head(100)
    if len(sample) == 0:
        return False
    valid = sample.apply(_parse_local_number).notna().sum()
    return valid >= max(1, int(len(sample) * 0.8))


def _series(df, col):
    """Primera ocurrencia de la columna (tolera nombres duplicados de queries SAP)."""
    serie = df[col]
    if isinstance(serie, pd.DataFrame):
        serie = serie.iloc[:, 0]
    return serie


def is_date_column(col_name, sample_values=None):
    """Detecta una columna de fecha por nombre y/o valores."""
    date_keywords = [
        'date', 'fecha', 'hora', 'time', 'created', 'updated',
        'docdate', 'taxdate', 'duedate', 'invdate', 'postingdate',
        'carddate', 'referdate', 'expiredate', 'validfrom', 'dlvry'
    ]
    if any(k in col_name.lower() for k in date_keywords):
        return True
    if sample_values:
        try:
            for val in sample_values[:5]:
                if pd.isna(val):
                    continue
                if isinstance(val, (datetime, date)):
                    return True
                val_str = str(val)
                if re.match(r'\d{4}-\d{2}-\d{2}', val_str) or re.match(r'\d{2}/\d{2}/\d{4}', val_str):
                    return True
        except Exception:
            pass
    return False


def is_id_column(col_name):
    """Detecta columnas ID por nombre. Excluye códigos de texto como ItemCode/CardCode."""
    col_lower = col_name.lower()
    if col_lower in ('docentry', 'linenum'):
        return True
    if 'code' in col_lower or 'id' in col_lower or 'key' in col_lower or col_lower == 'num':
        return False
    if col_lower == 'u_mm_nrotomador':
        return False
    if any(x in col_lower for x in ('tomador', 'nro', 'número', 'numero')):
        return True
    return False


def classify_columns(df):
    """Clasifica TODAS las columnas del DataFrame. {'row_count','ids','numeric','text','dates'}."""
    result = {'row_count': len(df), 'ids': [], 'numeric': [], 'text': [], 'dates': []}
    for col in dict.fromkeys(df.columns):
        serie = _series(df, col)
        sample = serie.dropna().head(5).tolist()
        if is_date_column(col, sample):
            result['dates'].append(col)
        elif is_numeric_column(serie):
            result['numeric'].append(col)
        elif is_id_column(col):
            result['ids'].append(col)
        else:
            result['text'].append(col)
    return result


def sum_column(df, col):
    """Suma una columna coercionando a numérico. None si falla."""
    try:
        num = to_numeric_series(_series(df, col))
        val = num.sum()
        if pd.isna(val) or abs(val) == float('inf'):
            return None
        return float(val)
    except Exception:
        return None


def format_number(val):
    if val is None:
        return "None"
    if isinstance(val, (int, float)):
        if abs(val) >= 1_000_000_000:
            return f"{val:,.0f}"
        elif abs(val) >= 1_000_000:
            return f"{val:,.0f}"
        elif abs(val) >= 1000:
            return f"{val:,.0f}"
        elif abs(val) == int(val):
            return f"{int(val):,}"
        else:
            return f"{val:,.2f}"
    return str(val)


def compare_and_report(col, src_label, src_val, pg_val, validations, diffs, tolerance=VALIDATION_TOLERANCE):
    """Compara un valor de fuente vs PG y reporta OK/DIF. Retorna (validations, diffs)."""
    if src_val is None and pg_val is None:
        return validations, diffs
    validations += 1
    if src_val == pg_val:
        print(f"      {col}: OK {format_number(src_val)}")
        return validations, diffs
    if isinstance(src_val, (int, float)) and isinstance(pg_val, (int, float)):
        diff_pct = abs(pg_val - src_val) / max(abs(src_val), 0.0001) * 100
        if diff_pct < VALIDATION_TOLERANCE:
            print(f"      {col}: OK {format_number(src_val)} (diff < 0.01%)")
            return validations, diffs
    diffs += 1
    diff_val = (pg_val or 0) - (src_val or 0)
    print(f"      {col}: DIF {src_label}:{format_number(src_val)} vs PG:{format_number(pg_val)} (diff:{format_number(diff_val)})")
    return validations, diffs


# ═══════════════════════════════════════════════════════════════════════════════
# 2. HELPERS DE POSTGRESQL
# ═══════════════════════════════════════════════════════════════════════════════

def get_pg_engine(db_name):
    from lib.pg_conn import get_pg_engine as _fn
    return _fn(db_name)


def pg_table_exists(engine, table_name):
    try:
        return table_name in inspect(engine).get_table_names()
    except Exception:
        return False


def pg_column_exists(engine, table_name, col):
    try:
        return col in {c['name'] for c in inspect(engine).get_columns(table_name)}
    except Exception:
        return False


def pg_row_count(engine, table_name, where=None):
    sql = f'SELECT COUNT(*) FROM "{table_name}"'
    if where:
        sql += f' WHERE {where}'
    try:
        with engine.connect() as conn:
            return int(conn.execute(text(sql)).fetchone()[0])
    except Exception:
        return None


def pg_sum_column(engine, table_name, col, where=None):
    """SUM de una columna PG. Intenta CAST NUMERIC (rápido); si falla (texto
    localizado tipo '$1.234,56') lee la columna y coerce en pandas."""
    where_sql = f'WHERE {where}' if where else ''
    try:
        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT SUM(CAST("{col}" AS NUMERIC)) FROM "{table_name}" {where_sql}'))
            val = result.fetchone()[0]
            return float(val) if val is not None else 0.0
    except Exception:
        pass
    try:
        df_col = pd.read_sql(text(f'SELECT "{col}" FROM "{table_name}" {where_sql}'), engine)
        num = to_numeric_series(df_col[col])
        val = num.sum()
        if pd.isna(val) or abs(val) == float('inf'):
            return None
        return float(val)
    except Exception:
        return None


def filter_df_by_docdate(df, min_date_str="2021-06-01"):
    """Filtra un DataFrame de SAP por 'DocDate' >= min_date_str para que la fuente
    use la misma ventana que el filtro aplicado a PG. Mantiene filas sin fecha/parseables."""
    if "DocDate" not in df.columns:
        return df
    try:
        docdate = pd.to_datetime(df["DocDate"], errors="coerce")
        min_ts = pd.Timestamp(min_date_str)
        mask = (docdate >= min_ts) | docdate.isna()
        return df[mask].copy()
    except Exception:
        return df


def normalize_queries(queries):
    result = []
    for q in queries:
        if isinstance(q, str):
            result.append({"query": q, "table_name": clean_name(q)})
        elif isinstance(q, dict):
            if "query" in q and q["query"]:
                result.append({"query": q["query"], "table_name": q.get("table_name", clean_name(q["query"]))})
    return result


# ═══════════════════════════════════════════════════════════════════════════════
# 3. FETCH DE FUENTES (reutiliza los conectores del pipeline, no duplica conexiones)
# ═══════════════════════════════════════════════════════════════════════════════

def fetch_sap_df(query_name, start_date="20210601", end_date=None):
    """Trae la query de SAP de las 4 empresas concatenada."""
    from lib.sap_conn import get_query_from_manager, execute_query_to_df_chunks
    if end_date is None:
        end_date = datetime.now().strftime('%Y%m%d')
    dfs = []
    for empresa in EMPRESAS:
        query_sql = get_query_from_manager(empresa, query_name)
        if not query_sql:
            continue
        for chunk in execute_query_to_df_chunks(empresa, query_sql, chunk_size=5000,
                                                start_date=start_date, end_date=end_date):
            if chunk is not None and not chunk.empty:
                chunk = chunk.loc[:, ~chunk.columns.duplicated()]
                dfs.append(chunk)
    if not dfs:
        return None
    df = pd.concat(dfs, ignore_index=True)
    return df


def fetch_sheets_df(doc_id, hoja_name):
    from lib.gsheet_conn import fetch_sheet_dataframe_direct
    df = fetch_sheet_dataframe_direct(doc_id, hoja_name)
    if df is not None and not df.empty:
        df = df.loc[:, ~df.columns.duplicated()]
    return df


def fetch_depc_pedidos(start_date_str, end_date_str, estado=None, companies=None):
    """Descarga pedidos de DEPC por bloques de 30 días, paginando todas las páginas.

    Si `companies` se pasa (lista con companydb/base_url/api_key_env) itera TODAS
    las empresas (el pipeline carga multi-empresa; validar solo una generaba un
    falso positivo). Cada registro se etiqueta con _companydb para el DataFrame.
    """
    from lib.depc_conn import get_date_ranges, fetch_depc_batch, MAX_LIMIT
    if not companies:
        companies = [{}]  # empresa por defecto
    pedidos = []
    for comp in companies:
        companydb = comp.get("companydb")
        base_url = comp.get("base_url")
        api_key = os.getenv(comp.get("api_key_env", ""), "") if comp.get("api_key_env") else ''
        for f_desde, f_hasta in get_date_ranges(start_date_str, end_date_str):
            page = 1
            while True:
                result = fetch_depc_batch(f_desde, f_hasta, estado=estado, limit=MAX_LIMIT,
                                          page=page, base_url=base_url, api_key=api_key)
                if not result.get('success') or not result.get('data'):
                    if result.get('status'):
                        print(f"    [WARN] Bloque {f_desde}->{f_hasta} status {result['status']} page {page}")
                    elif result.get('error'):
                        print(f"    [WARN] Bloque {f_desde}->{f_hasta} error: {result['error']}")
                    break
                data = result['data']
                batch_pedidos = data.get('data', [])
                if not batch_pedidos:
                    break
                if companydb:
                    for p in batch_pedidos:
                        p["_companydb"] = companydb
                pedidos.extend(batch_pedidos)
                total = data.get('recordsFiltered') or data.get('recordsTotal') or len(batch_pedidos)
                if len(pedidos) >= total:
                    break
                page += 1
    return pedidos


def depc_rows_to_df(pedidos):
    from lib.depc_conn import normalize_pedido
    norm = [normalize_pedido(p) for p in pedidos]
    df = pd.DataFrame(norm)
    # normalize_pedido descarta el key extra; reconstruir la columna de empresa
    if pedidos and "_companydb" in pedidos[0]:
        df["COMPANYDB"] = [p.get("_companydb") for p in pedidos]
    if df is not None and not df.empty:
        df.columns = [c.upper() for c in df.columns]
    return df


def fetch_sqlserver_df(sql, connection="default"):
    from lib.sqlserver_conn import get_sqlserver_engine, fetch_sqlserver_to_dataframe
    engine = get_sqlserver_engine(connection)
    if not engine:
        return None
    df = fetch_sqlserver_to_dataframe(engine, sql)
    if df is not None and not df.empty:
        df.columns = [c.upper() for c in df.columns]
    return df


def fetch_sqlite_df(db_path, table_filter=None):
    if not os.path.exists(db_path):
        print(f"    [WARN] DB SQLite no encontrada: {db_path}")
        return None
    conn = sqlite3.connect(db_path)
    try:
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
        for tbl in tables:
            if table_filter and tbl != table_filter:
                continue
            df = pd.read_sql_query(f"SELECT * FROM [{tbl}]", conn)
            if df is not None and not df.empty:
                df.columns = [c.upper() for c in df.columns]
                return df
        print(f"    [WARN] Tabla '{table_filter}' no encontrada en {db_path}")
        return None
    finally:
        conn.close()


def fetch_siomaa_df(start_date="2021-01-01"):
    """Descarga patentamientos completos de Siomaa (bloques de 30 días)."""
    import requests
    from lib.siomaa_conn import get_date_ranges
    end_date = (date.today() - timedelta(days=1)).strftime('%Y-%m-%d')
    dfs = []
    for f_desde, f_hasta in get_date_ranges(start_date, end_date):
        try:
            r = requests.get(
                "https://siomaa.com/V2/aPI/MotosApi/ObtenerPatentamientos",
                params={'FechaDesde': f_desde, 'FechaHasta': f_hasta,
                        'Usuario': os.getenv('SIOMAA_USER', ''),
                        'Password': os.getenv('SIOMAA_PASSWORD', '')},
                timeout=60
            )
            if r.status_code == 200:
                batch = r.json()
                if batch:
                    df = pd.DataFrame(batch)
                    df.columns = [c.upper() for c in df.columns]
                    if 'FECHA' in df.columns:
                        df['FECHA'] = df['FECHA'].str.split('T').str[0]
                    dfs.append(df)
        except Exception as e:
            pwd = os.getenv('SIOMAA_PASSWORD', '')
            msg = str(e).replace(pwd, '***') if pwd else str(e)
            print(f"    [WARN] Bloque {f_desde}->{f_hasta}: {type(e).__name__}: {msg}")
    if not dfs:
        return None
    return pd.concat(dfs, ignore_index=True)


# ═══════════════════════════════════════════════════════════════════════════════
# 4. VALIDACIÓN GENÉRICA SOURCE vs PG
# ═══════════════════════════════════════════════════════════════════════════════

def validate_table_against_pg(tablero_name, engine, table_name, source_df, source_label,
                              count_row_diff=False, date_filter=None):
    """Compara source_df contra la tabla PG. Retorna (validations, diffs, not_validated)."""
    validations = diffs = not_validated = 0
    if source_df is None or source_df.empty:
        print(f"    [INFO] Sin datos en {source_label}")
        return 0, 0, 1
    if not pg_table_exists(engine, table_name):
        print(f"    [INFO] Tabla PG no existe: {table_name}")
        return 0, 0, 1

    classification = classify_columns(source_df)
    src_row = len(source_df)
    pg_row = pg_row_count(engine, table_name, where=date_filter)

    print(f"    ROW COUNT: {source_label} {src_row} vs PG {pg_row}")
    if count_row_diff and pg_row is not None and src_row != pg_row:
        print(f"      ROW COUNT DIF (src:{src_row} vs PG:{pg_row})")
        diffs += 1

    src_sums = {col: sum_column(source_df, col) for col in classification['numeric']}
    for col in classification['numeric']:
        if not pg_column_exists(engine, table_name, col):
            continue
        pg_val = pg_sum_column(engine, table_name, col, where=date_filter)
        validations, diffs = compare_and_report(col, source_label, src_sums.get(col), pg_val, validations, diffs)

    for col in classification['dates']:
        print(f"      {col}: SKIP (date)")
    return validations, diffs, not_validated


def iter_export_queries(queries):
    """Si una query es solo exportación (querygsheet_sap/queryexcel_sap) se salta."""
    for q in queries:
        if isinstance(q, dict) and ("querygsheet_sap" in q or "queryexcel_sap" in q):
            continue
        yield q


# ═══════════════════════════════════════════════════════════════════════════════
# 5. VALIDADORES POR FUENTE
# ═══════════════════════════════════════════════════════════════════════════════

def validate_sap(tablero_name, engine, queries, query_filter):
    total_validations = total_diffs = total_not_validated = 0
    for q in normalize_queries(iter_export_queries(queries)):
        query_name = q["query"]
        table_name = q["table_name"]

        if query_name.strip().lower() == "sincro_date":
            print(f"  * {query_name} [SKIP - tabla especial de sincronización]")
            continue
        if query_filter and query_filter.lower() not in query_name.lower():
            print(f"  * {query_name[:50]} [SKIP - no coincide con filtro '{query_filter}']")
            continue

        today = datetime.now().strftime('%Y-%m-%d')
        start_date = "20210601"
        end_date = today.replace('-', '')
        print(f"  * {query_name[:50]} [FULL: {start_date} -> {end_date}]")

        df_sap = fetch_sap_df(query_name, start_date, end_date)
        if df_sap is None or df_sap.empty:
            print(f"    [INFO] Sin datos en SAP")
            total_not_validated += 1
            continue

        # Mismo criterio histórico: comparar PG desde 2021-06-01 (filtro interno de SAP).
        # Se aplica el MISMO filtro a la fuente para evitar asimetría (falsos DIF).
        date_filter = None
        if pg_table_exists(engine, table_name) and pg_column_exists(engine, table_name, "DocDate"):
            date_filter = '"DocDate" >= \'2021-06-01\''
            df_sap = filter_df_by_docdate(df_sap, "2021-06-01")

        v, d, n = validate_table_against_pg(tablero_name, engine, table_name, df_sap, "SAP",
                                            count_row_diff=False, date_filter=date_filter)
        total_validations += v
        total_diffs += d
        total_not_validated += n
        gc.collect()
    return total_validations, total_diffs, total_not_validated


def validate_sheets(tablero_name, engine, google_sheets, query_filter):
    from lib.gsheet_conn import discover_all_hojas_from_spreadsheet
    total_validations = total_diffs = total_not_validated = 0
    for sheet_config in google_sheets:
        doc_id = sheet_config.get('document_id')
        if not doc_id:
            continue
        hojas = discover_all_hojas_from_spreadsheet(doc_id)
        for hoja in hojas:
            nombre_tabla = clean_name(hoja['tabla'], preserve_case=True)
            if not nombre_tabla:
                continue
            if query_filter and query_filter.lower() not in nombre_tabla.lower():
                print(f"  * [SKIP] {nombre_tabla} no coincide con filtro '{query_filter}'")
                continue
            print(f"\n  * Sheets: {hoja['tabla']} -> {nombre_tabla}")
            df_sheet = fetch_sheets_df(doc_id, hoja['hoja'])
            v, d, n = validate_table_against_pg(tablero_name, engine, nombre_tabla, df_sheet,
                                                "Sheet", count_row_diff=False)
            total_validations += v
            total_diffs += d
            total_not_validated += n
    return total_validations, total_diffs, total_not_validated


def validate_depc(tablero_name, engine, depc_queries, query_filter):
    total_validations = total_diffs = total_not_validated = 0
    for dq in depc_queries:
        query_name = dq["query"] if isinstance(dq, dict) else dq
        table_name = dq.get("table_name", clean_name(query_name)) if isinstance(dq, dict) else clean_name(query_name)

        if query_filter and query_filter.lower() not in query_name.lower():
            print(f"  * [SKIP] {query_name} no coincide con filtro '{query_filter}'")
            continue
        print(f"\n  * DEPC: {query_name} -> {table_name}")

        estado = dq.get("estado") if isinstance(dq, dict) and "estado" in dq else None
        lookback_days = 1
        companies = dq.get("companies") if isinstance(dq, dict) else None
        if isinstance(dq, dict) and "incremental" in dq:
            lookback_days = dq["incremental"].get("lookback_days", 1)

        # Validar rango completo (full) en bloques de 30 días (igual que el
        # pipeline, que carga hasta HOY). Iterar TODAS las empresas del config
        # (el pipeline es multi-empresa; validar solo la por defecto daba un
        # falso positivo de "PG tiene filas de más").
        start_date_full = "2026-01-01"
        end_date_full = date.today().strftime('%Y-%m-%d')

        pedidos_full = fetch_depc_pedidos(start_date_full, end_date_full, estado, companies)
        if not pedidos_full:
            print(f"    [WARN] API no responde para full, probando con rango reducido...")
            start_date_full = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
            pedidos_full = fetch_depc_pedidos(start_date_full, end_date_full, estado, companies)
        if not pedidos_full:
            print(f"    [ERROR] No se pudo obtener datos de API")
            total_not_validated += 1
            continue

        df_api_full = depc_rows_to_df(pedidos_full)

        if not pg_table_exists(engine, table_name):
            print(f"    [INFO] Tabla PG no existe: {table_name}")
            total_not_validated += 1
            continue

        # Filtrar PG al mismo rango que la API (hasta ayer)
        has_fecha = pg_column_exists(engine, table_name, "FECHA")
        range_where = None
        if has_fecha:
            range_where = f'"FECHA" >= \'{start_date_full}\' AND "FECHA" <= \'{end_date_full}\''
        pg_row = pg_row_count(engine, table_name, where=range_where)

        print(f"\n    RANGO FECHAS COMPLETO ({start_date_full} -> {end_date_full}):")
        print(f"      API TOTAL: {len(df_api_full)} registros")
        print(f"      PG TOTAL: {pg_row} registros")

        # Row count: en full load una diferencia es real (PG no iguala a la fuente).
        # En fallback (rango 30d vs PG histórico completo) la diferencia es esperada.
        is_full_load = (start_date_full == "2026-01-01")
        if len(df_api_full) != pg_row:
            if is_full_load:
                print(f"      ROW COUNT DIF (API:{len(df_api_full)} vs PG:{pg_row})")
                total_diffs += 1
            else:
                print(f"      ROW COUNT DIF (API:{len(df_api_full)} vs PG:{pg_row}) - OK (fallback 30d)")
        else:
            print(f"      ROW COUNT: {pg_row}")

        # Conteo por empresa (multi-empresa): detecta desbalance entre tenants
        if "COMPANYDB" in df_api_full.columns and pg_column_exists(engine, table_name, "COMPANYDB"):
            where_sql = f" WHERE {range_where}" if range_where else ""
            with engine.connect() as c:
                pg_by = {r[0]: r[1] for r in c.execute(
                    text(f'SELECT "COMPANYDB", COUNT(*) FROM "{table_name}"{where_sql} GROUP BY "COMPANYDB"'))}
            for comp, n in df_api_full.groupby("COMPANYDB").size().items():
                pgn = pg_by.get(comp, 0)
                if n != pgn:
                    print(f"      ROW COUNT DIF {comp}: API:{n} vs PG:{pgn}")
                    total_diffs += 1
                else:
                    print(f"      ROW COUNT {comp}: {n}")

        # Comparar SUM por columna numérica en el mismo rango
        classification = classify_columns(df_api_full)
        for col in classification['numeric']:
            if not pg_column_exists(engine, table_name, col):
                continue
            api_val = sum_column(df_api_full, col)
            pg_val = pg_sum_column(engine, table_name, col, where=range_where)
            total_validations, total_diffs = compare_and_report(col, "API", api_val, pg_val,
                                                                total_validations, total_diffs)
        for col in classification['dates']:
            print(f"      {col}: SKIP (date)")

        # Rango incremental (info): el pipeline incremental cubre hasta HOY
        start_date = (date.today() - timedelta(days=lookback_days)).strftime('%Y-%m-%d')
        end_date = date.today().strftime('%Y-%m-%d')
        pedidos_inc = fetch_depc_pedidos(start_date, end_date, estado, companies)
        if pedidos_inc:
            df_api_inc = depc_rows_to_df(pedidos_inc)
            print(f"\n    INCREMENTAL ({start_date}):")
            print(f"      API: {len(df_api_inc)} rows | PG (estimado): {pg_row_count(engine, table_name, where=f'\"FECHA\" >= \'{start_date}\'') if has_fecha else 'N/A'} rows")
        gc.collect()
    return total_validations, total_diffs, total_not_validated


def validate_siomaa(tablero_name, engine, siomaa_queries, query_filter):
    """Valida solo las siomaa_queries directas (sin source_table/source_db, que son derivadas)."""
    total_validations = total_diffs = total_not_validated = 0
    for sq in siomaa_queries:
        if isinstance(sq, dict) and (sq.get('source_table') or sq.get('source_db')):
            query_name = sq.get('query', '')
            print(f"  * {query_name} [SKIP - tabla derivada, se valida contra su fuente]")
            continue
        query_name = sq["query"] if isinstance(sq, dict) else sq
        table_name = sq.get("table_name", clean_name(query_name)) if isinstance(sq, dict) else clean_name(query_name)

        if query_filter and query_filter.lower() not in query_name.lower():
            print(f"  * [SKIP] {query_name} no coincide con filtro '{query_filter}'")
            continue
        print(f"\n  * Siomaa: {query_name} -> {table_name}")

        df_siomaa = fetch_siomaa_df()
        v, d, n = validate_table_against_pg(tablero_name, engine, table_name, df_siomaa,
                                            "Siomaa", count_row_diff=True)
        total_validations += v
        total_diffs += d
        total_not_validated += n
        gc.collect()
    return total_validations, total_diffs, total_not_validated


def validate_sqlserver(tablero_name, engine, sqlserver_queries, query_filter):
    total_validations = total_diffs = total_not_validated = 0
    for sq in sqlserver_queries:
        query_name = sq["query"] if isinstance(sq, dict) else sq
        table_name = sq.get("table_name", clean_name(query_name)) if isinstance(sq, dict) else clean_name(query_name)
        sql = resolve_sqlserver_sql(sq)

        if query_filter and query_filter.lower() not in query_name.lower():
            print(f"  * [SKIP] {query_name} no coincide con filtro '{query_filter}'")
            continue
        if isinstance(sq, dict) and sq.get("validate") is False:
            print(f"  * SQL Server: {query_name} [SKIP - validate=false]")
            total_not_validated += 1
            continue
        print(f"\n  * SQL Server: {query_name} -> {table_name}")

        if not sql:
            print(f"    [INFO] Query SQL vacía")
            total_not_validated += 1
            continue
        try:
            connection = sq.get("connection", "default") if isinstance(sq, dict) else "default"
            df_sqlserver = fetch_sqlserver_df(sql, connection)
            v, d, n = validate_table_against_pg(tablero_name, engine, table_name, df_sqlserver,
                                                "SQL Server", count_row_diff=True)
        except Exception as e:
            print(f"    [ERROR] SQL Server no validada: {e}")
            v, d, n = 0, 0, 1
        total_validations += v
        total_diffs += d
        total_not_validated += n
        gc.collect()
    return total_validations, total_diffs, total_not_validated


def validate_sqlite(tablero_name, engine, sqlite_queries, query_filter):
    total_validations = total_diffs = total_not_validated = 0
    for sq in sqlite_queries:
        db_path = sq["query_iframe"] if isinstance(sq, dict) else sq
        table_filter = sq.get("table", None) if isinstance(sq, dict) else None
        table_name = sq.get("table_name", clean_name(table_filter)) if isinstance(sq, dict) else clean_name(db_path)

        label = f"{db_path}:{table_filter}"
        if query_filter and query_filter.lower() not in label.lower():
            print(f"  * [SKIP] {label} no coincide con filtro '{query_filter}'")
            continue
        print(f"\n  * SQLite: {label} -> {table_name}")

        df_sqlite = fetch_sqlite_df(db_path, table_filter)
        v, d, n = validate_table_against_pg(tablero_name, engine, table_name, df_sqlite,
                                            "SQLite", count_row_diff=True)
        total_validations += v
        total_diffs += d
        total_not_validated += n
        gc.collect()
    return total_validations, total_diffs, total_not_validated


# ═══════════════════════════════════════════════════════════════════════════════
# 6. ORQUESTACIÓN
# ═══════════════════════════════════════════════════════════════════════════════

SOURCE_HANDLERS = {
    'sap': validate_sap,
    'sheets': validate_sheets,
    'siomaa': validate_siomaa,
    'depc': validate_depc,
    'sqlserver': validate_sqlserver,
    'sqlite': validate_sqlite,
}


def process_tablero(tablero_name, source_filter=None, query_filter=None):
    config = load_tablero_config(tablero_name)
    if not config:
        return 0, 0, 0

    # Fuentes solo-exportación (asignaciones_magny, stockmotos): sin tabla PG, no se validan
    if "drive_folder_id" in config and "file_name" in config:
        print(f"  * [SKIP] Tablero solo exportación a Drive (sin tabla PG)")
        return 0, 0, 0

    google_sheets = config.get("google_sheets", [])
    queries = config.get("queries", [])
    siomaa_queries = config.get("siomaa_queries", [])
    depc_queries = config.get("depc_queries", [])
    sqlserver_queries = config.get("sqlserver_queries", [])
    sqlite_queries = config.get("sqlite_queries", [])

    has_any_source = bool(google_sheets or queries or siomaa_queries or depc_queries or sqlserver_queries or sqlite_queries)
    if not has_any_source:
        return 0, 0, 0

    engine = get_pg_engine(tablero_name)
    if not engine:
        print(f"    [INFO] No se pudo crear engine para {tablero_name}")
        return 0, 0, len([q for q in [queries, google_sheets, siomaa_queries, depc_queries, sqlserver_queries, sqlite_queries] if q])

    total_validations = 0
    total_diffs = 0
    total_not_validated = 0

    print(f"\n{'━' * 78}")
    print(f"TABLERO: {tablero_name}")
    print(f"{'━' * 78}")

    for source, handler in SOURCE_HANDLERS.items():
        if source_filter and source_filter != source:
            continue
        source_cfg = None
        if source == 'sap':
            source_cfg = queries
        elif source == 'sheets':
            source_cfg = google_sheets
        elif source == 'siomaa':
            source_cfg = siomaa_queries
        elif source == 'depc':
            source_cfg = depc_queries
        elif source == 'sqlserver':
            source_cfg = sqlserver_queries
        elif source == 'sqlite':
            source_cfg = sqlite_queries
        if not source_cfg:
            continue
        v, d, n = handler(tablero_name, engine, source_cfg, query_filter)
        total_validations += v
        total_diffs += d
        total_not_validated += n

    gc.collect()
    return total_validations, total_diffs, total_not_validated


def main():
    print(f"\n{'=' * 60}")
    print(f"   VALIDACION UNIFICADA FUENTES vs PostgreSQL")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'=' * 60}")

    tableros = []
    query_filter = None
    source_filter = None

    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in SOURCE_HANDLERS:
            print(f"\n>>> Filtrando por fuente: {arg.upper()}")
            tableros = filter_tableros_by_source(arg)
            if not tableros:
                print(f"Error: No se encontraron tableros con fuente '{arg}'")
                sys.exit(1)
            source_filter = arg
            print(f">>> Tableros a validar: {', '.join(tableros)}\n")
        else:
            tablero_arg = sys.argv[1]
            if os.path.isdir(os.path.join(TABLEROS_DIR, tablero_arg)):
                tableros = [tablero_arg]
                if len(sys.argv) >= 3:
                    second = sys.argv[2].lower().strip('"\'')
                    if second in SOURCE_HANDLERS:
                        source_filter = second
                        print(f">>> Filtro de fuente: '{source_filter}'\n")
                        if len(sys.argv) >= 4:
                            query_filter = sys.argv[3].strip('"\'')
                            print(f">>> Filtro de query: '{query_filter}'\n")
                    else:
                        query_filter = second
                        print(f">>> Filtro de query: '{query_filter}'\n")
            else:
                tableros = sys.argv[1:]
    else:
        tableros = [d for d in os.listdir(TABLEROS_DIR) if os.path.isdir(os.path.join(TABLEROS_DIR, d))]

    for tb in tableros:
        if not os.path.isdir(os.path.join(TABLEROS_DIR, tb)):
            print(f"Error: Tablero '{tb}' no existe")
            sys.exit(1)

    grand_validations = 0
    grand_diffs = 0
    grand_not_validated = 0

    for tablero in tableros:
        validations, diffs, not_validated = process_tablero(tablero, source_filter, query_filter)
        grand_validations += validations
        grand_diffs += diffs
        grand_not_validated += not_validated

    print(f"\n{'=' * 60}")
    print(f"   RESUMEN")
    print(f"{'=' * 60}")
    print(f"   Columnas validadas: {grand_validations}")
    print(f"   No validadas: {grand_not_validated}")
    if grand_diffs == 0:
        print(f"   TODO COINCIDE")
    else:
        print(f"   Diferencias: {grand_diffs}")
    print(f"{'=' * 60}\n")

    if grand_diffs > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()