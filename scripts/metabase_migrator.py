#!/usr/bin/env python3
"""
MIGRATOR DE COLECCIONES METABASE AUTOMÁTICO (TRANSPORTE ID 324)
Detecta automáticamente los IDs de las bases de datos relacionando los nombres en ambos servidores.
"""

import requests
import json
import sys
import urllib3
import argparse
import os
from dotenv import load_dotenv
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv('/srv/etl/conf/metabase.env')

class MetabaseAutoMigrator:
    def __init__(self, src_url, src_user, src_pass, dst_url, dst_user, dst_pass, manual_db_map=None):
        self.src_url = src_url.rstrip('/')
        self.dst_url = dst_url.rstrip('/')
        self.manual_db_map = manual_db_map or {}
        
        self.src_session = requests.Session()
        self.dst_session = requests.Session()
        
        headers_base = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        self.src_session.headers.update(headers_base)
        self.dst_session.headers.update(headers_base)
        
        print("[*] Conectando y autenticando en servidor ORIGEN...")
        self._authenticate(self.src_session, self.src_url, src_user, src_pass)
        print("[*] Conectando y autenticando en servidor DESTINO...")
        self._authenticate(self.dst_session, self.dst_url, dst_user, dst_pass)
        
        self.db_map = {}
        self.card_map = {}
        self.src_databases = []
        self.dst_databases = []

    def _authenticate(self, session, base_url, username, password):
        try:
            auth_url = f"{base_url}/api/session"
            res = session.post(auth_url, json={"username": username, "password": password}, timeout=15, verify=False)
            if res.status_code == 200:
                token = res.json().get('id')
                session.headers.update({'X-Metabase-Session': token})
                print(f"  ✅ Autenticación exitosa en {base_url}")
            else:
                print(f"  ❌ Error de credenciales en {base_url}: {res.text}")
                sys.exit(1)
        except Exception as e:
            print(f"  ❌ Fallo crítico al conectar con {base_url}: {e}")
            sys.exit(1)

    def _extract_db_list(self, response):
        if isinstance(response, list):
            return response
        elif isinstance(response, dict):
            if 'data' in response and isinstance(response['data'], list):
                # Estructura paginada: {'data': [...], 'total': N}
                return response['data']
            elif 'databases' in response:
                return response['databases']
            elif 'persisted_models' in response:
                return response['persisted_models']
        return []

    def auto_detectar_y_mapear_databases(self, src_collection_id):
        print("\n🔍 Detectando bases de datos de forma automática...")
        
        url_items = f"{self.src_url}/api/collection/{src_collection_id}/items?models=card"
        res = self.src_session.get(url_items, verify=False)
        if res.status_code != 200:
            print("  ❌ No se pudieron leer los items de la colección origen para analizar las DBs.")
            return False
            
        cards = res.json().get('data', [])
        src_db_ids = set()
        
        print(f"  [+] Encontradas {len(cards)} cards en la colección")
        
        for item in cards:
            c_id = item['id']
            card_detail = self.src_session.get(f"{self.src_url}/api/card/{c_id}", verify=False).json()
            
            dataset_query = card_detail.get("dataset_query", {})
            src_db = dataset_query.get("database")
            
            if src_db is not None:
                src_db_int = int(src_db)
                src_db_ids.add(src_db_int)
            else:
                print(f"  ⚠️ Card {c_id} sin database en dataset_query")
        
        print(f"  [+] DB IDs encontradas en cards: {src_db_ids}")
        
        if not src_db_ids:
            print("  ⚠️ No se detectaron consultas a bases de datos en las preguntas de esta colección.")
            return True

        src_databases_raw = self.src_session.get(f"{self.src_url}/api/database", verify=False).json()
        dst_databases_raw = None
        try:
            dst_databases_raw = self.dst_session.get(f"{self.dst_url}/api/database", verify=False).json()
        except:
            print("  ⚠️ No se pudo obtener lista de BD del destino (posible error SSL)")
            dst_databases_raw = []
        
        self.src_databases = self._extract_db_list(src_databases_raw)
        self.dst_databases = self._extract_db_list(dst_databases_raw)
        
        print(f"  [+] Origen tiene {len(self.src_databases)} bases de datos")
        print(f"  [+] Destino tiene {len(self.dst_databases)} bases de datos")
        
        src_id_to_name = {db['id']: db['name'] for db in self.src_databases if 'id' in db}
        dst_name_to_id = {db['name']: db['id'] for db in self.dst_databases if 'id' in db}
        
        print(f"  [+] Mapeo BD origen: {src_id_to_name}")
        print(f"  [+] Mapeo BD destino: {dst_name_to_id}")
        
        for s_id in src_db_ids:
            db_name = src_id_to_name.get(s_id)
            if not db_name:
                print(f"  ❌ No se encontró el nombre para la DB Origen ID {s_id}")
                continue
            
            # Primero intentar con mapeo manual
            if db_name in self.manual_db_map:
                d_id = self.manual_db_map[db_name]
                self.db_map[s_id] = d_id
                print(f"  🔗 Mapeo MANUAL: Base de Datos '{db_name}' (ID Origen: {s_id} -> ID Destino: {d_id})")
                continue
                
            if db_name in dst_name_to_id:
                d_id = dst_name_to_id[db_name]
                self.db_map[s_id] = d_id
                print(f"  🔗 Mapeo Automático: Base de Datos '{db_name}' (ID Origen: {s_id} -> ID Destino: {d_id})")
            else:
                fallback_id = self.dst_databases[0]['id'] if self.dst_databases else None
                fallback_name = self.dst_databases[0]['name'] if self.dst_databases else "N/A"
                if fallback_id:
                    self.db_map[s_id] = fallback_id
                    print(f"  ⚠️ Alerta: No se encontró la BD '{db_name}' en el destino.")
                    print(f"     Se usará por defecto: '{fallback_name}' (ID {fallback_id})")
                else:
                    print(f"  ❌ Error Crítico: El servidor destino no tiene ninguna Base de Datos configurada.")
                    return False
        return True

    def migrar_estructura_coleccion(self, src_collection_id):
        res = self.src_session.get(f"{self.src_url}/api/collection/{src_collection_id}")
        if res.status_code != 200:
            print(f"❌ No se pudo leer la colección {src_collection_id} en el origen.")
            return None
        
        src_data = res.json()
        nombre = src_data.get("name")
        descripcion = src_data.get("description", "")
        color = src_data.get("color", "#509EE3")
        
        print(f"\n[+] Replicando estructura de colección '{nombre}' en el destino...")
        payload = {"name": nombre, "description": descripcion, "color": color, "parent_id": None}
        
        dst_res = self.dst_session.post(f"{self.dst_url}/api/collection", json=payload, verify=False)
        if dst_res.status_code in [200, 202]:
            dst_id = dst_res.json().get("id")
            print(f"  ✅ Colección creada con éxito. Nuevo ID en Destino: {dst_id}")
            return dst_id
        else:
            print(f"  ❌ Error al crear colección en destino: {dst_res.text}")
            return None

    def migrar_preguntas_y_modelos(self, src_col_id, dst_col_id):
        print("\n[*] Copiando preguntas y modelos (cards)...")
        url_items = f"{self.src_url}/api/collection/{src_col_id}/items?models=card"
        res = self.src_session.get(url_items, verify=False)
        if res.status_code != 200: return
        
        cards = res.json().get('data', [])
        for item in cards:
            c_id = item['id']
            detail = self.src_session.get(f"{self.src_url}/api/card/{c_id}", verify=False).json()
            
            dataset_query = detail.get("dataset_query", {})
            src_db = dataset_query.get("database")
            
            if src_db is not None:
                src_db_int = int(src_db)
                if src_db_int in self.db_map:
                    dataset_query["database"] = self.db_map[src_db_int]
                    print(f"  🔧 Reemapando BD: {src_db_int} -> {self.db_map[src_db_int]}")
                else:
                    # Usar primera BD disponible como fallback
                    if self.dst_databases:
                        fallback_id = self.dst_databases[0]['id']
                        dataset_query["database"] = fallback_id
                        print(f"  ⚠️ BD origen {src_db_int} no encontrada, usando fallback: {fallback_id}")

            payload = {
                "name": detail.get("name"),
                "description": detail.get("description"),
                "dataset_query": dataset_query,
                "display": detail.get("display"),
                "visualization_settings": detail.get("visualization_settings"),
                "collection_id": dst_col_id,
                "dataset": detail.get("dataset", False)
            }
            
            create_res = self.dst_session.post(f"{self.dst_url}/api/card", json=payload, verify=False)
            if create_res.status_code in [200, 202]:
                new_id = create_res.json().get("id")
                self.card_map[int(c_id)] = int(new_id)
                tipo = "Modelo" if payload["dataset"] else "Pregunta"
                print(f"  ✅ [{tipo}] '{payload['name']}' (ID Origen: {c_id} -> ID Destino: {new_id})")
            else:
                print(f"  ❌ Error al migrar '{payload['name']}': {create_res.text}")

    def migrar_dashboards(self, src_col_id, dst_col_id):
        print("\n[*] Copiando cuadros de mando (dashboards) y remapeando filtros...")
        url_items = f"{self.src_url}/api/collection/{src_col_id}/items?models=dashboard"
        res = self.src_session.get(url_items, verify=False)
        if res.status_code != 200: return
        
        dashboards = res.json().get('data', [])
        for item in dashboards:
            d_id = item['id']
            detail = self.src_session.get(f"{self.src_url}/api/dashboard/{d_id}", verify=False).json()
            
            payload_dash = {
                "name": detail.get("name"),
                "description": detail.get("description"),
                "collection_id": dst_col_id,
                "parameters": detail.get("parameters", [])
            }
            
            dash_res = self.dst_session.post(f"{self.dst_url}/api/dashboard", json=payload_dash, verify=False)
            if dash_res.status_code not in [200, 202]: continue
                
            new_dash_id = dash_res.json().get("id")
            print(f"  ✅ Tablero: '{payload_dash['name']}' (ID Destino: {new_dash_id})")
            
            ordered_cards = detail.get("ordered_cards", [])
            for dashcard in ordered_cards:
                old_card_id = dashcard.get("card_id")
                
                if old_card_id:
                    if int(old_card_id) not in self.card_map: continue
                    new_card_id = self.card_map[int(old_card_id)]
                    
                    parameter_mappings = dashcard.get("parameter_mappings", [])
                    for mapping in parameter_mappings:
                        mapping["card_id"] = new_card_id
                        
                    card_payload = {
                        "card_id": new_card_id,
                        "row": dashcard.get("row"),
                        "col": dashcard.get("col"),
                        "size_x": dashcard.get("size_x"),
                        "size_y": dashcard.get("size_y"),
                        "parameter_mappings": parameter_mappings
                    }
                else:
                    card_payload = {
                        "card_id": None,
                        "row": dashcard.get("row"),
                        "col": dashcard.get("col"),
                        "size_x": dashcard.get("size_x"),
                        "size_y": dashcard.get("size_y"),
                        "visualization_settings": dashcard.get("visualization_settings", {})
                    }
                
                self.dst_session.post(f"{self.dst_url}/api/dashboard/{new_dash_id}/cards", json=card_payload, verify=False)

    def ejecutar_migracion(self, src_collection_id):
        print("="*80)
        print("🚀 INICIANDO MIGRACIÓN COMPLETAMENTE AUTOMATIZADA")
        print("="*80)
        
        if not self.auto_detectar_y_mapear_databases(src_collection_id):
            print("❌ Proceso abortado debido a problemas con el mapeo automático de Bases de Datos.")
            return
            
        dst_collection_id = self.migrar_estructura_coleccion(src_collection_id)
        if dst_collection_id:
            self.migrar_preguntas_y_modelos(src_collection_id, dst_collection_id)
            self.migrar_dashboards(src_collection_id, dst_collection_id)
            print("\n" + "="*80)
            print("🎉 ¡MIGRACIÓN DE LA COLECCIÓN TRANSPORTE FINALIZADA CON ÉXITO!")
            print("="*80)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Migrador de colecciones Metabase')
    parser.add_argument('--collection', type=int, default=324, help='ID de la colección a migrar')
    parser.add_argument('--db-map', type=str, help='Ruta al archivo JSON con mapeo manual de BD (origen:destino)')
    parser.add_argument('--src-url', type=str, default="http://reportes.lesa.ba:3000", help='URL del servidor origen')
    parser.add_argument('--dst-url', type=str, default="https://indicadores.lesa.ba", help='URL del servidor destino')
    parser.add_argument('--user', type=str, default=os.getenv('METABASE_USER'), help='Usuario Metabase')
    parser.add_argument('--password', dest='password', type=str, default=os.getenv('METABASE_PASSWORD'), help='Contraseña Metabase')
    args = parser.parse_args()
    
    manual_db_map = {}
    if args.db_map and os.path.exists(args.db_map):
        with open(args.db_map, 'r') as f:
            manual_db_map = json.load(f)
        print(f"[*] Cargado mapeo manual de BD: {manual_db_map}")
    
    migrador = MetabaseAutoMigrator(
        src_url=args.src_url, src_user=args.user, src_pass=args.password,
        dst_url=args.dst_url, dst_user=args.user, dst_pass=args.password,
        manual_db_map=manual_db_map
    )
    
    migrador.ejecutar_migracion(args.collection)