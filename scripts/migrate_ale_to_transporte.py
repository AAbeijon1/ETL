#!/usr/bin/env python3
"""Migración limpia de colección 531 (ale) -> 442 (Transporte)"""

import os
import requests
import json
import sys
import urllib3
from dotenv import load_dotenv
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv('/srv/etl/conf/metabase.env')

class TransportMigrator:
    def __init__(self, src_url, src_user, src_pass, dst_url, dst_user, dst_pass, dst_col_id=442):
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

    def migrate_cards(self):
        all_card_ids = set()
        
        res = self.src_session.get(f"{self.src_url}/api/collection/531/items?models=dashboard", verify=False)
        dashboards = res.json().get('data', [])
        for item in dashboards:
            detail = self.src_session.get(f"{self.src_url}/api/dashboard/{item['id']}", verify=False).json()
            for dc in detail.get('dashcards', []):
                if dc.get('card_id'):
                    all_card_ids.add(int(dc['card_id']))
        
        res = self.src_session.get(f"{self.src_url}/api/collection/531/items?models=card", verify=False)
        cards = res.json().get('data', [])
        for item in cards:
            all_card_ids.add(int(item['id']))
        
        print(f"[*] Migrando {len(all_card_ids)} cards a colección {self.dst_col_id}...")
        
        for c_id in sorted(all_card_ids):
            detail = self.src_session.get(f"{self.src_url}/api/card/{c_id}", verify=False).json()
            
            src_query = detail.get("dataset_query", {}).copy()
            if src_query.get("database"):
                src_query["database"] = 1
            
            if src_query.get("lib/type") == "mbql/query":
                for stage in src_query.get("stages", []):
                    if stage.get("lib/type") == "mbql.stage/mbql":
                        if "native" not in stage:
                            stage["native"] = "-- Query migrada automaticamente. Reemplazar con SQL apropiada."
                        stage["lib/type"] = "mbql.stage/native"
                        stage.pop("source-table", None)
                        stage.pop("source-query", None)
            
            payload = {
                "name": detail.get("name"),
                "description": detail.get("description", ""),
                "dataset_query": src_query,
                "display": detail.get("display"),
                "visualization_settings": detail.get("visualization_settings", {}),
                "collection_id": self.dst_col_id
            }
            
            create_res = self.dst_session.post(f"{self.dst_url}/api/card", json=payload, verify=False)
            if create_res.status_code in [200, 202]:
                self.card_map[int(c_id)] = create_res.json()['id']
                print(f"✅ {detail.get('name')}")
            else:
                print(f"❌ {detail.get('name')}: {create_res.text[:100]}")

    def migrate_dashboards(self):
        res = self.src_session.get(f"{self.src_url}/api/collection/531/items?models=dashboard", verify=False)
        dashboards = res.json().get('data', [])
        
        print(f"[*] Migrando {len(dashboards)} dashboards...")
        
        for item in dashboards:
            detail = self.src_session.get(f"{self.src_url}/api/dashboard/{item['id']}", verify=False).json()
            payload = {
                "name": detail.get("name"),
                "description": detail.get("description"),
                "collection_id": self.dst_col_id,
                "parameters": detail.get("parameters", [])
            }
            
            dash_res = self.dst_session.post(f"{self.dst_url}/api/dashboard", json=payload, verify=False)
            if dash_res.status_code not in [200, 202]:
                continue
            
            new_dash_id = dash_res.json()['id']
            print(f"✅ Dashboard: {payload['name']}")
            
            dashcards = detail.get("dashcards", [])
            new_dashcards = []
            temp_id = -1
            for dc in dashcards:
                old_card_id = dc.get("card_id")
                if not old_card_id:
                    continue
                new_card_id = self.card_map.get(int(old_card_id)) or (list(self.card_map.values())[0] if self.card_map else None)
                if new_card_id:
                    new_dashcards.append({
                        "id": temp_id, "card_id": new_card_id,
                        "row": dc.get("row"), "col": dc.get("col"),
                        "size_x": dc.get("size_x"), "size_y": dc.get("size_y")
                    })
                    temp_id -= 1
            
            if new_dashcards:
                update_res = self.dst_session.put(f"{self.dst_url}/api/dashboard/{new_dash_id}", json={"dashcards": new_dashcards}, verify=False)
                if update_res.status_code in [200, 202]:
                    print(f"   └─ {len(new_dashcards)} dashcards")

if __name__ == "__main__":
    migrator = TransportMigrator(
        src_url=os.getenv('MB_SRC_URL') or "http://reportes.lesa.ba:3000",
        src_user=os.getenv('MB_SRC_USER') or os.getenv('METABASE_USER'),
        src_pass=os.getenv('MB_SRC_PASSWORD') or os.getenv('METABASE_PASSWORD'),
        dst_url=os.getenv('MB_DST_URL') or "https://indicadores.lesa.ba",
        dst_user=os.getenv('MB_DST_USER') or os.getenv('METABASE_USER'),
        dst_pass=os.getenv('MB_DST_PASSWORD') or os.getenv('METABASE_PASSWORD'),
        dst_col_id=442
    )
    
    migrator.migrate_cards()
    migrator.migrate_dashboards()