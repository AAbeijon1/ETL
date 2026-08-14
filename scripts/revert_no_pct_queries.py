#!/usr/bin/env python3
"""
Revierte 27 queries sin [%0]/[%1] a su estado original (sin incremental).
Mantiene incremental solo en las 8 queries CON parametros de fecha.
"""
import json
import os
import sys

sys.path.insert(0, '/srv/etl')
BACKUP_DIR = '/srv/etl/cache/config_backups'


def load_config(tablero_name):
    config_path = f'/srv/etl/tableros/{tablero_name}/config.json'
    for enc in ['utf-8', 'latin-1']:
        try:
            with open(config_path, 'r', encoding=enc) as f:
                return json.load(f), enc
        except:
            continue
    return None, None


def save_config(tablero_name, config, encoding):
    config_path = f'/srv/etl/tableros/{tablero_name}/config.json'
    with open(config_path, 'w', encoding=encoding) as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def main():
    with open('/srv/etl/cache/analyze_incremental_result.json') as f:
        analysis = json.load(f)

    # Queries to KEEP incremental (have [%0])
    pct_queries = {(r['tablero'], r['query']) for r in analysis if r.get('has_pct0')}
    # Queries to REVERT (no [%0])
    no_pct_queries = {(r['tablero'], r['query']) for r in analysis if not r.get('has_pct0')}

    print("MANTENIENDO incremental en 8 queries CON [%0]/[%1]:")
    for t, q in sorted(pct_queries):
        print(f"  {t:30s} | {q[:55]}")
    print()

    # Process each tablero
    tableros_affected = set()
    for t, q in no_pct_queries:
        tableros_affected.add(t)

    for tablero in sorted(tableros_affected):
        config, encoding = load_config(tablero)
        if config is None:
            print(f"[ERROR] No se pudo cargar {tablero}")
            continue

        queries = config.get('queries', [])
        modified = False

        for idx, q in enumerate(queries):
            if isinstance(q, str):
                continue
            qname = q.get('query', '')
            if not qname:
                continue

            # Is this a query to revert?
            if (tablero, qname) in no_pct_queries:
                if 'incremental' in q:
                    del q['incremental']
                    # If only query field remains, convert back to string
                    if list(q.keys()) == ['query']:
                        queries[idx] = qname
                    modified = True
                    print(f"  [REVERT] {tablero:25s} | {qname[:55]}")

        if modified:
            config['queries'] = queries
            save_config(tablero, config, encoding)
            print(f"  -> Guardado {tablero}/config.json\n")

    print("\n Queries con incremental mantenido:")
    total_inc = 0
    for tablero in sorted(set(t[0] for t in pct_queries) | set(t[0] for t in no_pct_queries)):
        config, _ = load_config(tablero)
        if not config:
            continue
        for q in config.get('queries', []):
            if isinstance(q, dict) and 'incremental' in q:
                total_inc += 1
                qname = q.get('query', '?')
                print(f"  [INC] {tablero:25s} | {qname[:55]:55s} | {json.dumps(q['incremental'])}")

    print(f"\nTotal con incremental: {total_inc}")


if __name__ == '__main__':
    main()
