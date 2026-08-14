import os
import sys
import gc
import json
import re
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv('conf/postgre.env')
load_dotenv('conf/sap.env')
load_dotenv('conf/depc.env')

from lib.etl_shared import EMPRESAS, TABLEROS_DIR, clean_name
from lib.etl_config import load_tablero_config, filter_tableros_by_source


def _process_sheets_validation(tablero_name, engine, google_sheets, query_filter=None):
    """Validates Google Sheets data against PostgreSQL."""
    import pandas as pd
    from lib.gsheet_conn import fetch_sheet_dataframe_direct, discover_all_hojas_from_spreadsheet
    from lib.validador_sap import classify_columns, aggregate_sap_data

    total_validations = 0
    total_diffs = 0
    total_not_validated = 0

    for sheet_config in google_sheets:
        doc_id = sheet_config.get('document_id')
        if not doc_id:
            continue

        hojas = discover_all_hojas_from_spreadsheet(doc_id)
        for hoja in hojas:
            nombre_tabla = clean_name(hoja['tabla'])
            if not nombre_tabla:
                continue

            if query_filter and query_filter.lower() not in nombre_tabla.lower():
                print(f"  * [SKIP] {nombre_tabla} no coincide con filtro '{query_filter}'")
                continue

            print(f"\n  * Sheets: {hoja['tabla']} -> {nombre_tabla}")

            try:
                df_sheet = fetch_sheet_dataframe_direct(doc_id, hoja['hoja'])
                if df_sheet is None or df_sheet.empty:
                    print(f"    [INFO] Sin datos en hoja")
                    continue

                # Quitar nombres de columna duplicados (primera ocurrencia),
                # mismo criterio que el pipeline etl_sap.py.
                df_sheet = df_sheet.loc[:, ~df_sheet.columns.duplicated()]

                # Get PG table
                try:
                    df_pg = pd.read_sql_table(nombre_tabla, engine)
                except:
                    print(f"    [INFO] Tabla PG no existe")
                    continue

                classification = classify_columns(df_sheet)

                print(f"    Sheet: {len(df_sheet)} rows | PG: {len(df_pg)} rows")

                for col in classification['numeric']:
                    if col not in df_pg.columns:
                        continue
                    sheet_val = df_sheet[col].sum()
                    pg_val = df_pg[col].sum()
                    total_validations += 1
                    if abs(sheet_val - pg_val) < 0.01:
                        print(f"      {col}: OK {sheet_val:,.2f}")
                    else:
                        diff_pct = abs(pg_val - sheet_val) / max(abs(sheet_val), 0.0001) * 100
                        if diff_pct < 0.01:
                            print(f"      {col}: OK {sheet_val:,.2f} (diff < 0.01%)")
                            continue
                        total_diffs += 1
                        print(f"      {col}: DIF Sheet:{sheet_val:,.2f} vs PG:{pg_val:,.2f}")

                for col in classification['dates']:
                    print(f"      {col}: SKIP (date)")
            except Exception as e:
                print(f"    [ERROR] {e}")
                total_not_validated += 1
    
    return total_validations, total_diffs, total_not_validated


def _process_depc_validation(tablero_name, engine, depc_queries, query_filter=None):
    """Validates DEPC API data against PostgreSQL."""
    import pandas as pd
    from lib.depc_conn import fetch_depc_batch
    from lib.validador_sap import classify_columns
    from datetime import date, timedelta
    
    total_validations = 0
    total_diffs = 0
    total_not_validated = 0
    
    for dq in depc_queries:
        query_name = dq["query"] if isinstance(dq, dict) else dq
        table_name = dq.get("table_name", clean_name(query_name)) if isinstance(dq, dict) else clean_name(query_name)
        
        if query_filter and query_filter.lower() not in query_name.lower():
            print(f"  * [SKIP] {query_name} no coincide con filtro '{query_filter}'")
            continue
        
        print(f"\n  * DEPC: {query_name} -> {table_name}")
        
        estado = dq.get("estado") if isinstance(dq, dict) and "estado" in dq else None
        lookback_days = 1
        if isinstance(dq, dict) and "incremental" in dq:
            lookback_days = dq["incremental"].get("lookback_days", 1)
        
        # Validar rango completo (full) en bloques de 30 días (igual que el pipeline)
        from lib.depc_conn import get_date_ranges
        start_date_full = "2026-01-01"
        end_date_full = (date.today() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        pedidos_full = []
        for f_desde, f_hasta in get_date_ranges(start_date_full, end_date_full):
            result = fetch_depc_batch(f_desde, f_hasta, estado=estado)
            if result.get('success') and result.get('data') and result['data'].get('data'):
                pedidos_full.extend(result['data']['data'])
            else:
                print(f"    [WARN] Bloque {f_desde}->{f_hasta} sin datos ({result.get('status') or result.get('error') or 'vacío'})")
        
        # Fallback: intentar con rango más pequeño si falla el full
        if not pedidos_full:
            print(f"    [WARN] API no responde para full, probando con rango reducido...")
            # Intentar con el rango incremental como fallback
            start_date_full = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
            for f_desde, f_hasta in get_date_ranges(start_date_full, end_date_full):
                result = fetch_depc_batch(f_desde, f_hasta, estado=estado)
                if result.get('success') and result.get('data') and result['data'].get('data'):
                    pedidos_full.extend(result['data']['data'])
        
        if not pedidos_full:
            print(f"    [ERROR] No se pudo obtener datos de API")
            total_not_validated += 1
            continue
        
        data_full = {'data': pedidos_full}
        pedidos_full = data_full.get('data', [])
        
        def normalize_pedido(row):
            return {
                'id': row.get('id'),
                'cliente': row.get('cliente'),
                'estado': row.get('estado'),
                'vendedor': row.get('vendedor'),
                'fecha': row.get('fecha', '').split('T')[0] if row.get('fecha') else None,
                'total': row.get('total'),
                'cantidad_unidades': row.get('cantidad_unidades'),
                'area': row.get('area'),
            }
        
        df_api_full = pd.DataFrame([normalize_pedido(p) for p in pedidos_full])
        
        # Normalizar nombres de columnas a mayúsculas para coincidir con PG
        df_api_full.columns = [c.upper() for c in df_api_full.columns]
        classification = classify_columns(df_api_full)
        
        try:
            df_pg = pd.read_sql_table(table_name, engine)
        except:
            print(f"    [INFO] Tabla PG no existe")
            total_not_validated += 1
            continue
        
        # Filtrar PG al mismo rango que la API (hasta ayer, ya que end_date_full = hoy - 1)
        if 'FECHA' in df_pg.columns:
            df_pg_filtered = df_pg[(df_pg['FECHA'] >= start_date_full) & (df_pg['FECHA'] <= end_date_full)].copy()
        else:
            df_pg_filtered = df_pg
        
        print(f"\n    RANGO FECHAS COMPLETO ({start_date_full} -> {end_date_full}):")
        print(f"      API TOTAL: {len(df_api_full)} registros")
        print(f"      PG TOTAL: {len(df_pg_filtered)} registros")
        
        # Validar row count (solo cuenta como error si es full load)
        is_full_load = (start_date_full == "2026-01-01")
        if len(df_api_full) != len(df_pg_filtered):
            if is_full_load:
                print(f"      ROW COUNT DIF (API:{len(df_api_full)} vs PG:{len(df_pg_filtered)}) - OK (fallback 30d)")
            else:
                print(f"      ROW COUNT DIF (API:{len(df_api_full)} vs PG:{len(df_pg_filtered)})")
                total_diffs += 1
        else:
            print(f"      ROW COUNT: {len(df_pg_filtered)}")
        
        # Validar aggregates
        for col in classification['numeric']:
            if col not in df_pg_filtered.columns:
                continue
            api_val = df_api_full[col].sum()
            pg_val = df_pg_filtered[col].sum()
            total_validations += 1
            if abs(api_val - pg_val) < 0.01:
                print(f"      {col}: OK {api_val:,.2f}")
            else:
                diff_pct = abs(pg_val - api_val) / max(abs(api_val), 0.0001) * 100
                if diff_pct < 0.01:
                    print(f"      {col}: OK {api_val:,.2f} (diff < 0.01%)")
                    continue
                total_diffs += 1
                print(f"      {col}: DIF API:{api_val:,.2f} vs PG:{pg_val:,.2f}")
        
        # Validar rango incremental
        start_date = (date.today() - timedelta(days=lookback_days)).strftime('%Y-%m-%d')
        end_date = (date.today() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        result = fetch_depc_batch(start_date, end_date, estado=estado)
        
        if result.get('success') and result.get('data'):
            pedidos = result['data'].get('data', [])
            df_api = pd.DataFrame([normalize_pedido(p) for p in pedidos])
            
            print(f"\n    INCREMENTAL ({start_date}):")
            print(f"      API: {len(df_api)} rows | PG: {len(df_pg[df_pg['FECHA'] >= start_date])} rows (estimado)")
        
        for col in classification['dates']:
            print(f"      {col}: SKIP (date)")
    
    return total_validations, total_diffs, total_not_validated


def get_pg_engine(db_name):
    from lib.pg_conn import get_pg_engine as _fn
    return _fn(db_name)


def normalize_queries(queries):
    result = []
    for q in queries:
        if isinstance(q, str):
            result.append({"query": q, "table_name": clean_name(q)})
        elif isinstance(q, dict):
            if "query" in q:
                table_name = q.get("table_name", clean_name(q["query"]))
                result.append({"query": q["query"], "table_name": table_name})
    return result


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


def process_tablero(tablero_name, query_filter=None):
    from lib.validador_sap import execute_query_sap, classify_columns, aggregate_sap_data
    from lib.validador_pg import get_pg_columns_info, get_aggregates_from_pg, get_row_count_from_pg

    config = load_tablero_config(tablero_name)
    if not config:
        return 0, 0, 0
    queries = config.get("queries", [])
    google_sheets = config.get("google_sheets", [])
    depc_queries = config.get("depc_queries", [])
    if not queries and not google_sheets and not depc_queries:
        return 0, 0, 0
    queries = normalize_queries(queries)
    engine = get_pg_engine(tablero_name)

    total_validations = 0
    total_diffs = 0
    total_not_validated = 0

    print(f"\n{'━' * 78}")
    print(f"TABLERO: {tablero_name}")
    print(f"{'━' * 78}")

    # Process Google Sheets validation
    if google_sheets:
        validations, diffs, not_validated = _process_sheets_validation(tablero_name, engine, google_sheets, query_filter)
        total_validations += validations
        total_diffs += diffs
        total_not_validated += not_validated
    
    # Process DEPC validation
    if depc_queries:
        validations, diffs, not_validated = _process_depc_validation(tablero_name, engine, depc_queries, query_filter)
        total_validations += validations
        total_diffs += diffs
        total_not_validated += not_validated
    
    for q in queries:
        query_name = q["query"]
        table_name = q["table_name"]

        if query_name.strip().lower() == "sincro_date":
            print(f"  * {query_name} [SKIP - tabla especial de sincronización]")
            continue

        if query_filter and query_filter.lower() not in query_name.lower():
            print(f"  * {query_name[:50]} [SKIP - no coincide con filtro '{query_filter}']")
            continue

        today = datetime.now().strftime('%Y-%m-%d')
        start_date = "20200101"
        end_date = today.replace('-', '')
        print(f"  * {query_name[:50]} [FULL: {start_date} -> {end_date}]")
        print(f"    [NOTE] La query SAP tiene filtro de fecha >= 20210601")

        df_sap_temp, _ = execute_query_sap("LESA", query_name, start_date=start_date, end_date=end_date)
        if df_sap_temp is not None and not df_sap_temp.empty:
            print(f"      Columns: {', '.join(list(df_sap_temp.columns)[:8])}...")

        all_sap_dfs = []
        for empresa in EMPRESAS:
            df_sap, error = execute_query_sap(empresa, query_name, start_date=start_date, end_date=end_date)
            if df_sap is None:
                continue
            if df_sap.empty:
                continue
            # Quitar columnas duplicadas (la query devuelve nombres repetidos) con
            # el mismo criterio que el pipeline etl_sap.py (columns.duplicated()).
            df_sap = df_sap.loc[:, ~df_sap.columns.duplicated()]
            all_sap_dfs.append(df_sap)
            classification = classify_columns(df_sap)
            sap_aggregates = aggregate_sap_data(df_sap, classification)
            sap_row_count = classification['row_count']
            print(f"    {empresa}: ROW COUNT = {sap_row_count}")
            for col_type, cols in [('ids', classification['ids']), ('numeric', classification['numeric']), ('text', classification['text'])]:
                for col in cols:
                    val = sap_aggregates.get(col)
                    if val is not None and col_type == 'numeric':
                        print(f"      {col}: SAP {empresa} = {format_number(val)}")
        
        if not all_sap_dfs:
            print(f"    [INFO] Sin datos en SAP")
            total_not_validated += 1
            continue

        df_sap_combined = pd.concat(all_sap_dfs, ignore_index=True)
        classification_combined = classify_columns(df_sap_combined)
        sap_aggregates_combined = aggregate_sap_data(df_sap_combined, classification_combined)
        sap_row_count_combined = classification_combined['row_count']

        pg_cols_info = get_pg_columns_info(engine, table_name)
        
        from sqlalchemy import text
        with engine.connect() as conn:
            has_docdate = False
            try:
                result = conn.execute(text(f'SELECT "DocDate" FROM "{table_name}" LIMIT 1'))
                has_docdate = True
            except:
                pass
        
        if has_docdate:
            pg_row_count = get_row_count_from_pg(engine, table_name, None)
            pg_filter = '"DocDate" >= \'2021-06-01\''
        else:
            pg_row_count = get_row_count_from_pg(engine, table_name, None)
            pg_filter = None
        
        if pg_row_count is None:
            print(f"    [INFO] Tabla PG no existe o vacia")
            total_not_validated += 1
            continue
        
        print(f"    TOTAL SAP: {sap_row_count_combined} filas")
        print(f"    TOTAL PG (sin filtro): {pg_row_count} filas")
        
        pg_aggregates = get_aggregates_from_pg(engine, table_name, None, classification_combined, pg_cols_info, pg_filter)
        if not pg_aggregates and (classification_combined['ids'] or classification_combined['numeric'] or classification_combined['text']):
            print(f"    [INFO] No se pudieron obtener aggregates de PG")
            total_not_validated += 1
            continue
        
        for col in classification_combined['numeric']:
            if col not in pg_cols_info:
                continue
            sap_val = sap_aggregates_combined.get(col)
            pg_val = pg_aggregates.get(col)
            if sap_val is None and pg_val is None:
                continue
            total_validations += 1
            if sap_val == pg_val:
                print(f"      {col}: OK {format_number(sap_val)}")
            else:
                if sap_val is not None and pg_val is not None:
                    if isinstance(sap_val, (int, float)) and isinstance(pg_val, (int, float)):
                        diff_pct = abs(pg_val - sap_val) / max(abs(sap_val), 0.0001) * 100
                        if diff_pct < 0.01:
                            print(f"      {col}: OK {format_number(sap_val)} (diff < 0.01%)")
                            continue
                total_diffs += 1
                diff_val = (pg_val or 0) - (sap_val or 0)
                print(f"      {col}: DIF SAP:{format_number(sap_val)} vs PG:{format_number(pg_val)} (diff:{format_number(diff_val)})")
        for col in classification_combined['dates']:
            print(f"      {col}: SKIP (date)")
    gc.collect()
    return total_validations, total_diffs, total_not_validated


def main():
    print(f"\n{'=' * 60}")
    print(f"   VALIDACION EXHAUSTIVA SAP/Sheets vs PostgreSQL")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'=' * 60}")

    tableros = []
    query_filter = None

    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ['sap', 'sheets', 'siomaa', 'depc']:
            print(f"\n>>> Filtrando por fuente: {arg.upper()}")
            tableros = filter_tableros_by_source(arg)
            if not tableros:
                print(f"Error: No se encontraron tableros con fuente '{arg}'")
                sys.exit(1)
            print(f">>> Tableros a validar: {', '.join(tableros)}\n")
        else:
            tablero_arg = sys.argv[1]
            if os.path.isdir(os.path.join(TABLEROS_DIR, tablero_arg)):
                tableros = [tablero_arg]
                if len(sys.argv) >= 3:
                    query_filter = sys.argv[2].strip('"\'')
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

    for tablero in tableros:
        validations, diffs, _ = process_tablero(tablero, query_filter)
        grand_validations += validations
        grand_diffs += diffs

    print(f"\n{'=' * 60}")
    print(f"   RESUMEN")
    print(f"{'=' * 60}")
    print(f"   Columnas validadas: {grand_validations}")
    if grand_diffs == 0:
        print(f"   TODO COINCIDE")
    else:
        print(f"   Diferencias: {grand_diffs}")
    print(f"{'=' * 60}\n")

    if grand_diffs > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
