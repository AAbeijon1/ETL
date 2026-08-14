#!/usr/bin/env python3
"""
Analiza todas las queries SAP para determinar qué columna fecha usar
como date_column en la configuracion incremental.

Conecta a SAP HANA, obtiene el SQL de cada query (OUQR/OWTR),
analiza los parametros [%0] [%1] y las columnas fecha disponibles.
"""
import json
import os
import re
import sys

from dotenv import load_dotenv
from hdbcli import dbapi

sys.path.insert(0, '/srv/etl')
from lib.etl_shared import clean_name

load_dotenv('conf/sap.env')

SAP_CONFIG = {
    "address": os.getenv('SAP_ADDRESS'),
    "port": int(os.getenv('SAP_PORT', '30015')),
    "user": os.getenv('SAP_USER'),
    "password": os.getenv('SAP_PASSWORD')
}

EMPRESAS = ["LESA", "RUTA6", "MELL", "MMSA"]


def load_config(tablero_name):
    config_path = f'/srv/etl/tableros/{tablero_name}/config.json'
    if not os.path.exists(config_path):
        return None
    for enc in ['utf-8', 'latin-1']:
        try:
            with open(config_path, 'r', encoding=enc) as f:
                return json.load(f)
        except:
            continue
    return None


def get_sap_connection():
    try:
        conn = dbapi.connect(**SAP_CONFIG)
        return conn
    except Exception as e:
        print(f"[ERROR] No se pudo conectar a SAP HANA: {e}")
        return None


def get_query_sql(conn, schema, query_name):
    """Obtiene SQL del Query Manager. Busca OUQR -> OWTR."""
    cursor = conn.cursor()
    cursor.execute(f"SET SCHEMA {schema}")

    cursor.execute('SELECT "QString" FROM "OUQR" WHERE "QName" = ?', (query_name,))
    result = cursor.fetchone()
    if result:
        return result[0], 'OUQR'

    for col in ['"QString"', '"QueryText"', '"QuerySQL"', '"SQL"', '"Query"']:
        try:
            cursor.execute(f'SELECT {col} FROM "OWTR" WHERE "QName" = ?', (query_name,))
            result = cursor.fetchone()
            if result:
                return result[0], f'OWTR({col})'
        except:
            continue

    return None, None


def extract_date_params(sql):
    """Extrae informacion sobre parametros de fecha [%0] [%1] en la query."""
    if not sql:
        return None
    
    info = {
        'has_pct0': '[%0]' in sql,
        'has_pct1': '[%1]' in sql,
        'date_column_in_where': None,
    }
    
    # Buscar la columna fecha en el WHERE alrededor de [%0] y [%1]
    # Patrones tipicos: "T0.\"DocDate\" >= [%0]", "T0.\"FECHA\" between [%0] and [%1]"
    patterns = [
        r'(?:T\d+\.)?"?(\w+)"?\s*(?:>=|<=|between|>|<|BETWEEN)\s*.*?\[%0\]',
        r'\[%0\].*?(?:>=|<=|between|>|<|BETWEEN)\s*(?:T\d+\.)?"?(\w+)"?',
        r'\[%1\].*?(?:>=|<=|between|>|<|BETWEEN)\s*(?:T\d+\.)?"?(\w+)"?',
    ]
    
    # Simplificar SQL para facilitar matching
    sql_flat = re.sub(r'\s+', ' ', sql)
    
    for pat in patterns:
        m = re.search(pat, sql_flat, re.IGNORECASE)
        if m:
            col = m.group(1)
            if col:
                if info['date_column_in_where'] is None:
                    info['date_column_in_where'] = col
                elif col not in info['date_column_in_where']:
                    info['date_column_in_where'] = col
    
    return info


def extract_date_columns(sql):
    """Encuentra columnes que parecen fecha en el SELECT."""
    if not sql:
        return []
    
    date_keywords = [
        'date', 'fecha', 'fech', 'docdate', 'taxdate', 'duedate',
        'invdate', 'postingdate', 'created', 'updated', 'fecha_movimiento',
        'fecha_factura', 'fecha_vencimiento', 'Fecha Movimiento',
        'Fecha Factura', 'DocDate', 'TaxDate', 'FECHA'
    ]
    
    found = set()
    for kw in date_keywords:
        # Buscar en formato T0."col" o "col" o simplemente col
        for pat in [
            rf'(?:T\d+\.)?"?{re.escape(kw)}"?',
            rf'(?:T\d+\.)?"?(\w*{re.escape(kw)}\w*)"?',
        ]:
            for m in re.finditer(pat, sql, re.IGNORECASE):
                col = m.group(0).replace('"', '').split('.')[-1]
                if col:
                    found.add(col)
    
    return sorted(found)


def get_sample_date_values(conn, schema, query_sql, date_col):
    """Obtiene valores muestra de una columna fecha ejecutando la query con LIMIT."""
    try:
        cursor = conn.cursor()
        cursor.execute(f"SET SCHEMA {schema}")
        
        # Reemplazar parametros para poder ejecutar
        test_sql = query_sql
        test_sql = test_sql.replace("[%0]", "'20250101'")
        test_sql = test_sql.replace("[%1]", "'20250131'")
        for i in range(2, 10):
            p = f"[%{i}]"
            if p in test_sql:
                test_sql = test_sql.replace(p, "'DEFAULT'")
        
        if test_sql.rstrip().endswith(';'):
            test_sql = test_sql.rstrip()[:-1]
        
        # No ejecutar, solo analizar columnas con WHERE 1=0
        cursor.execute(f"SELECT * FROM ({test_sql}) AS _t WHERE 1=0")
        cols = [desc[0] for desc in cursor.description]
        
        # Buscar columnes que parezcan fecha
        date_cols = []
        for c in cols:
            cl = c.lower()
            if any(k in cl for k in ['date', 'fecha', 'fech', 'docdate', 'taxdate', 'duedate']):
                date_cols.append(c)
        
        return date_cols
    except Exception as e:
        return []
    finally:
        if cursor:
            cursor.close()


def main():
    print("=" * 80)
    print(" ANALISIS DE QUERIES SAP PARA CONFIGURACION INCREMENTAL")
    print("=" * 80)
    
    conn = get_sap_connection()
    if not conn:
        print("[ERROR] No se pudo conectar a SAP. Saliendo.")
        sys.exit(1)
    
    print(f"[OK] Conectado a {SAP_CONFIG['address']}:{SAP_CONFIG['port']}")
    
    # Recolectar todas las queries SAP sin incremental
    queries_to_analyze = []
    
    tableros_dir = '/srv/etl/tableros'
    for tb in sorted(os.listdir(tableros_dir)):
        config = load_config(tb)
        if not config:
            continue
        queries = config.get('queries', [])
        if not queries:
            continue
        
        for q in queries:
            if isinstance(q, dict) and ('querygsheet_sap' in q or 'queryexcel_sap' in q):
                continue
            query_name = q['query'] if isinstance(q, dict) else q
            has_inc = isinstance(q, dict) and 'incremental' in q
            table_name = q.get('table_name', '') if isinstance(q, dict) else ''
            
            queries_to_analyze.append({
                'tablero': tb,
                'query': query_name,
                'table_name': table_name,
                'has_incremental': has_inc
            })
    
    total = len(queries_to_analyze)
    sin_inc = [q for q in queries_to_analyze if not q['has_incremental']]
    con_inc = [q for q in queries_to_analyze if q['has_incremental']]
    
    print(f"\nTotal queries SAP: {total}")
    print(f"Con incremental: {len(con_inc)}")
    print(f"Sin incremental: {len(sin_inc)}")
    print()
    
    # Primero mostrar las que ya tienen incremental como referencia
    print("-" * 80)
    print(" QUERIES QUE YA TIENEN INCREMENTAL (referencia)")
    print("-" * 80)
    for q in sorted(con_inc, key=lambda x: x['tablero']):
        config = load_config(q['tablero'])
        for qq in config.get('queries', []):
            if isinstance(qq, dict) and qq.get('query') == q['query'] and 'incremental' in qq:
                inc = qq['incremental']
                print(f"  {q['tablero']:25s} | {q['query'][:45]:45s} | lookback={inc.get('lookback_days','?')} | date_column={inc.get('date_column','?')}")
    
    print()
    
    # Ahora analizar las queries SIN incremental
    print("=" * 80)
    print(" ANALISIS DE QUERIES SIN INCREMENTAL")
    print("=" * 80)
    
    results = []
    
    for idx, q in enumerate(sin_inc):
        query_name = q['query']
        tablero = q['tablero']
        
        print(f"\n{idx+1:2d}/{len(sin_inc)} [{tablero:25s}] {query_name}")
        
        # Obtener SQL desde LESA (principal)
        sql, source = get_query_sql(conn, 'LESA', query_name)
        
        if not sql:
            print(f"      >>> [ERROR] Query no encontrada en SAP")
            results.append({**q, 'sql': None, 'error': 'NOT_FOUND', 'suggested': None})
            continue
        
        # Acortar SQL para mostrar
        sql_short = sql[:120].replace('\n', ' ') + ('...' if len(sql) > 120 else '')
        print(f"      Origen: {source}")
        print(f"      SQL: {sql_short}")
        
        # Analizar parametros de fecha
        date_info = extract_date_params(sql)
        date_cols_in_sql = extract_date_columns(sql)
        
        print(f"      Parametros [%0]: {date_info['has_pct0']}  [%1]: {date_info['has_pct1']}")
        if date_info['date_column_in_where']:
            print(f"      Columna fecha en WHERE: {date_info['date_column_in_where']}")
        if date_cols_in_sql:
            print(f"      Columnas fecha en SQL: {', '.join(date_cols_in_sql[:6])}")
        
        # Obtener columnas reales desde la query
        real_cols = get_sample_date_values(conn, 'LESA', sql, None)
        if real_cols:
            print(f"      Columnas fecha en resultado: {', '.join(real_cols[:6])}")
        else:
            print(f"      Columnas fecha en resultado: (no se pudo determinar)")
        
        # Determinar sugerencia
        suggested_date_col = None
        
        # Prioridad 1: columna del WHERE con [%0]
        if date_info['date_column_in_where']:
            suggested_date_col = date_info['date_column_in_where']
        
        # Prioridad 2: columnas fecha en el resultado
        if not suggested_date_col and real_cols:
            # Preferir DocDate, TaxDate, Fecha, FECHA
            for pref in ['DocDate', 'TaxDate', 'Fecha', 'FECHA', 'docdate', 'taxdate', 'fecha']:
                if pref in real_cols:
                    suggested_date_col = pref
                    break
            if not suggested_date_col:
                suggested_date_col = real_cols[0]
        
        # Prioridad 3: columnas fecha en SQL
        if not suggested_date_col and date_cols_in_sql:
            for pref in ['DocDate', 'TaxDate', 'Fecha', 'FECHA', 'DocDate']:
                if pref in date_cols_in_sql:
                    suggested_date_col = pref
                    break
            if not suggested_date_col:
                suggested_date_col = date_cols_in_sql[0]
        
        # Determinar lookback_days sugerido
        suggested_lookback = 2  # default
        
        if suggested_date_col:
            print(f"      >>> SUGERENCIA: date_column='{suggested_date_col}', lookback_days={suggested_lookback}")
        else:
            print(f"      >>> SUGERENCIA: Sin columna fecha detectable - usar incremental sin date_column")
        
        results.append({**q, 'sql': sql, 'source': source, 'date_info': date_info, 'suggested': suggested_date_col, 'lookback': suggested_lookback})
    
    conn.close()
    
    # RESUMEN FINAL
    print("\n" + "=" * 80)
    print(" RESUMEN - CONFIGURACIONES A APLICAR")
    print("=" * 80)
    
    for r in results:
        if r.get('error'):
            print(f"  [SKIP] {r['tablero']:25s} | {r['query'][:45]:45s} | ERROR: {r['error']}")
        elif r['suggested']:
            print(f"  [ADD]  {r['tablero']:25s} | {r['query'][:45]:45s} | date_column={r['suggested']}, lookback_days={r['lookback']}")
        else:
            print(f"  [ADD]  {r['tablero']:25s} | {r['query'][:45]:45s} | lookback_days={r['lookback']} (sin date_column)")
    
    print(f"\nTotal analizadas: {len(results)}")
    print(f"Con sugerencia:  {sum(1 for r in results if r.get('suggested'))}")
    print(f"Sin sugerencia:  {sum(1 for r in results if not r.get('suggested'))}")
    
    # Output JSON para consumo por otros scripts
    output_path = '/srv/etl/cache/analyze_incremental_result.json'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    serializable = []
    for r in results:
        serializable.append({
            'tablero': r['tablero'],
            'query': r['query'],
            'table_name': r['table_name'],
            'has_pct0': r.get('date_info', {}).get('has_pct0', False) if r.get('date_info') else False,
            'date_column_in_where': r.get('date_info', {}).get('date_column_in_where') if r.get('date_info') else None,
            'suggested': r['suggested'],
            'lookback': r.get('lookback', 2),
            'error': r.get('error')
        })
    
    with open(output_path, 'w') as f:
        json.dump(serializable, f, indent=2, ensure_ascii=False)
    print(f"\nResultados guardados en: {output_path}")


if __name__ == '__main__':
    main()
