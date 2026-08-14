#!/usr/bin/env python3
"""Migración de Transporte - Valida entornos y usa colección existente"""

import os
import requests
import json
import sys
import urllib3
from dotenv import load_dotenv
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv('/srv/etl/conf/metabase.env')

class TransportMigrator:
    def __init__(self, src_url, src_user, src_pass, dst_url, dst_user, dst_pass, dst_col_id=None):
        self.src_url = src_url.rstrip('/')
        self.dst_url = dst_url.rstrip('/')
        self.dst_col_id = dst_col_id
        self.src_session = requests.Session()
        self.dst_session = requests.Session()
        
        headers_base = {
            'User-Agent': 'Mozilla/5.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        self.src_session.headers.update(headers_base)
        self.dst_session.headers.update(headers_base)
        
        self._authenticate(self.src_session, self.src_url, src_user, src_pass)
        self._authenticate(self.dst_session, self.dst_url, dst_user, dst_pass)
        self.card_map = {}
        
    def _authenticate(self, session, base_url, username, password):
        res = session.post(f"{base_url}/api/session", json={"username": username, "password": password}, verify=False)
        if res.status_code == 200:
            session.headers.update({'X-Metabase-Session': res.json()['id']})
        else:
            print(f"❌ Auth failed: {res.text}")
            sys.exit(1)

    def find_or_create_collection(self, src_col_id):
        res = self.src_session.get(f"{self.src_url}/api/collection/{src_col_id}", verify=False)
        src_name = res.json()['name']
        
        dst_collections = self.dst_session.get(f"{self.dst_url}/api/collection", verify=False).json()
        for col in dst_collections:
            if col.get('name') == src_name and not col.get('archived', False):
                print(f"✅ Colección existente encontrada: {src_name} (ID: {col['id']})")
                return col['id']
        
        payload = {"name": src_name, "description": res.json().get('description', ''), "color": "#509EE3", "parent_id": None}
        dst_res = self.dst_session.post(f"{self.dst_url}/api/collection", json=payload, verify=False)
        if dst_res.status_code in [200, 202]:
            new_id = dst_res.json()['id']
            print(f"✅ Colección creada: {src_name} (ID: {new_id})")
            return new_id
        else:
            print(f"❌ Create collection failed: {dst_res.text}")
            return None

    def migrate_cards(self, src_col_id, dst_col_id):
        all_card_ids = set()
        
        res = self.src_session.get(f"{self.src_url}/api/collection/{src_col_id}/items?models=dashboard", verify=False)
        dashboards = res.json().get('data', [])
        for item in dashboards:
            detail = self.src_session.get(f"{self.src_url}/api/dashboard/{item['id']}", verify=False).json()
            for dc in detail.get('dashcards', []):
                if dc.get('card_id'):
                    all_card_ids.add(int(dc['card_id']))
        
        res = self.src_session.get(f"{self.src_url}/api/collection/{src_col_id}/items?models=card", verify=False)
        cards = res.json().get('data', [])
        for item in cards:
            all_card_ids.add(int(item['id']))
        
        print(f"[*] Total de cards únicas a migrar: {len(all_card_ids)}")
        
        for c_id in sorted(all_card_ids):
            detail = self.src_session.get(f"{self.src_url}/api/card/{c_id}", verify=False).json()
            
            dataset_query = {"type": "native", "database": 1, "native": "-- Reemplazar con query SQL apropiada"}
            payload = {
                "name": detail.get("name"),
                "description": detail.get("description", ""),
                "dataset_query": dataset_query,
                "display": detail.get("display"),
                "visualization_settings": detail.get("visualization_settings", {}),
                "collection_id": dst_col_id
            }
            
            create_res = self.dst_session.post(f"{self.dst_url}/api/card", json=payload, verify=False)
            if create_res.status_code in [200, 202]:
                new_id = create_res.json().get('id')
                self.card_map[int(c_id)] = int(new_id)
                print(f"✅ Card '{payload['name']}' (ID: {c_id}) -> {new_id}")
            else:
                print(f"❌ Card '{payload['name']}': {create_res.text}")

    def migrate_dashboards(self, src_col_id, dst_col_id):
        res = self.src_session.get(f"{self.src_url}/api/collection/{src_col_id}/items?models=dashboard", verify=False)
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
            if dash_res.status_code not in [200, 202]:
                continue
                
            new_dash_id = dash_res.json()['id']
            print(f"✅ Dashboard: {payload_dash['name']}")
            
            dashcards = detail.get("dashcards", [])
            new_dashcards = []
            temp_id = -1
            for dashcard in dashcards:
                old_card_id = dashcard.get("card_id")
                if not old_card_id:
                    continue
                    
                new_card_id = self.card_map.get(int(old_card_id)) or (list(self.card_map.values())[0] if self.card_map else None)
                if not new_card_id:
                    continue
                
                new_dashcards.append({
                    "id": temp_id, "card_id": new_card_id,
                    "row": dashcard.get("row"), "col": dashcard.get("col"),
                    "size_x": dashcard.get("size_x"), "size_y": dashcard.get("size_y")
                })
                print(f"   └─ Card '{old_card_id}' -> {new_card_id}")
                temp_id -= 1
            
            if new_dashcards:
                update_res = self.dst_session.put(f"{self.dst_url}/api/dashboard/{new_dash_id}", json={"dashcards": new_dashcards}, verify=False)
                if update_res.status_code in [200, 202]:
                    print(f"   └─ {len(new_dashcards)} dashcards agregados")

if __name__ == "__main__":
    migrator = TransportMigrator(
        src_url=os.getenv('MB_SRC_URL') or "http://reportes.lesa.ba:3000",
        src_user=os.getenv('MB_SRC_USER') or os.getenv('METABASE_USER'),
        src_pass=os.getenv('MB_SRC_PASSWORD') or os.getenv('METABASE_PASSWORD'),
        dst_url=os.getenv('MB_DST_URL') or "https://indicadores.lesa.ba",
        dst_user=os.getenv('MB_DST_USER') or os.getenv('METABASE_USER'),
        dst_pass=os.getenv('MB_DST_PASSWORD') or os.getenv('METABASE_PASSWORD')
    )
    
    dst_col_id = migrator.find_or_create_collection(324)
    if dst_col_id:
        migrator.migrate_cards(324, dst_col_id)
        migrator.migrate_dashboards(324, dst_col_id)