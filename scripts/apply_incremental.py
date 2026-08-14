#!/usr/bin/env python3
"""
Aplica configuracion incremental a todas las queries SAP que no la tienen.

Lee el analisis previo de cache/analyze_incremental_result.json y modifica
los config.json de los tableros.
"""
import json
import os
import sys
import shutil

sys.path.insert(0, '/srv/etl')

ANALYSIS_FILE = '/srv/etl/cache/analyze_incremental_result.json'
BACKUP_DIR = '/srv/etl/cache/config_backups'


def load_config_with_encoding(tablero_name):
    """Load config.json con fallback de encoding."""
    config_path = f'/srv/etl/tableros/{tablero_name}/config.json'
    if not os.path.exists(config_path):
        return None, None
    for enc in ['utf-8', 'latin-1']:
        try:
            with open(config_path, 'r', encoding=enc) as f:
                return json.load(f), enc
        except:
            continue
    return None, None


def save_config_with_encoding(tablero_name, config, encoding):
    """Save config.json preserving original encoding."""
    config_path = f'/srv/etl/tableros/{tablero_name}/config.json'
    
    # Backup
    os.makedirs(BACKUP_DIR, exist_ok=True)
    backup_path = f'{BACKUP_DIR}/{tablero_name}_config_backup.json'
    if os.path.exists(config_path):
        shutil.copy2(config_path, backup_path)
    
    with open(config_path, 'w', encoding=encoding) as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"    [OK] {config_path} (encoding: {encoding})")


def main():
    print("=" * 80)
    print(" APLICANDO CONFIGURACION INCREMENTAL A QUERIES SAP")
    print("=" * 80)
    
    if not os.path.exists(ANALYSIS_FILE):
        print(f"[ERROR] No se encuentra {ANALYSIS_FILE}. Ejecuta primero analyze_incremental.py")
        sys.exit(1)
    
    with open(ANALYSIS_FILE, 'r', encoding='utf-8') as f:
        analysis = json.load(f)
    
    # Agrupar por tablero
    by_tablero = {}
    for r in analysis:
        if r.get('error'):
            print(f"  [SKIP] {r['tablero']}/{r['query'][:40]} - {r['error']}")
            continue
        t = r['tablero']
        if t not in by_tablero:
            by_tablero[t] = []
        by_tablero[t].append(r)
    
    modified_count = 0
    skipped_count = 0
    error_count = 0
    already_had = 0
    
    for tablero, queries in sorted(by_tablero.items()):
        config, encoding = load_config_with_encoding(tablero)
        if config is None:
            print(f"  [ERROR] No se pudo cargar {tablero}/config.json")
            error_count += 1
            continue
        
        print(f"\n>>> {tablero}")
        
        tablero_modified = False
        
        for q_analysis in queries:
            query_name = q_analysis['query']
            suggested = q_analysis.get('suggested')
            lookback = q_analysis.get('lookback', 2)
            has_pct0 = q_analysis.get('has_pct0', False)
            
            # Buscar la query en la config
            queries_list = config.get('queries', [])
            found = False
            
            for idx, q in enumerate(queries_list):
                qname = q['query'] if isinstance(q, dict) else q
                
                if qname != query_name:
                    continue
                
                # Verificar si ya tiene incremental
                if isinstance(q, dict) and 'incremental' in q:
                    print(f"    [YA INC] {query_name[:55]}")
                    already_had += 1
                    found = True
                    break
                
                # Construir el nuevo dict manteniendo campos existentes
                new_q = q if isinstance(q, dict) else {"query": q}
                
                inc_config = {"lookback_days": lookback}
                if suggested and suggested != "null":
                    inc_config["date_column"] = suggested
                
                new_q["incremental"] = inc_config
                
                # Actualizar la lista
                if isinstance(q, str):
                    # Simple string a dict
                    queries_list[idx] = new_q
                else:
                    # Actualizar dict existente
                    queries_list[idx] = new_q
                
                config['queries'] = queries_list
                tablero_modified = True
                found = True
                
                pct_flag = "[PCT]" if has_pct0 else "     "
                date_info = f"date_column={suggested}" if suggested else "sin date_column"
                print(f"    {pct_flag} [ADD] {query_name[:55]:55s} | lookback={lookback}, {date_info}")
                modified_count += 1
                break
            
            if not found:
                print(f"    [WARN] Query no encontrada en config: {query_name[:55]}")
                skipped_count += 1
        
        if tablero_modified:
            save_config_with_encoding(tablero, config, encoding)
    
    print(f"\n{'=' * 80}")
    print(f" RESUMEN")
    print(f"{'=' * 80}")
    print(f"  Configs modificadas: {modified_count}")
    print(f"  Ya tenian incremental: {already_had}")
    print(f"  Saltadas (no encontradas): {skipped_count}")
    print(f"  Errores: {error_count}")
    print(f"\n  Backups guardados en: {BACKUP_DIR}/")


if __name__ == '__main__':
    main()
