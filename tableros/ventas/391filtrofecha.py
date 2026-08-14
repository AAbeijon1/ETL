# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""
ESTABLECEDOR DE FILTRO DE RANGO DE FECHAS EN DASHBOARD 391
Servidor: indicadores.lesa.ba
Rango: Enero 1, 2025 - Hoy
"""

import os
import requests
import json
from typing import Dict, Optional
from datetime import datetime
import re
import urllib3
from dotenv import load_dotenv

# DESACTIVAR ADVERTENCIAS DE CERTIFICADO SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv('conf/metabase.env')

class MetabaseDefaultDateRangeSetter:
    def __init__(self, base_url, username, password):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        
        # PARCHE: Ignorar la verificacion de certificado SSL
        self.session.verify = False 
        self.session_token = None

        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })

        if not self._authenticate(username, password):
            raise Exception("Error: Autenticacion fallida")

    def _authenticate(self, username, password):
        try:
            auth_url = f"{self.base_url}/api/session"
            auth_data = {"username": username, "password": password}
            response = self.session.post(auth_url, json=auth_data, timeout=10, verify=False)

            if response.status_code == 200:
                session_data = response.json()
                self.session_token = session_data.get('id')
                if self.session_token:
                    self.session.headers['X-Metabase-Session'] = self.session_token
                print(f"OK: Autenticado en {self.base_url}")
                return True

            print(f"Error de autenticacion: {response.status_code}")
            return False
        except Exception as e:
            print(f"Error en autenticacion: {e}")
            return False

    def _get_dashboard_info(self, dashboard_id):
        try:
            url = f"{self.base_url}/api/dashboard/{dashboard_id}"
            response = self.session.get(url, timeout=10, verify=False)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error obteniendo dashboard {dashboard_id}: {response.status_code}")
                return None
        except Exception as e:
            print(f"Error obteniendo dashboard: {e}")
            return None

    def _parse_date_string(self, date_str):
        date_str = date_str.strip().lower()
        if date_str == "hoy":
            return datetime.now().strftime("%Y-%m-%d")

        month_map = {
            "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
            "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12
        }

        match = re.match(r"(\w+)\s+(\d{1,2}),\s+(\d{4})", date_str)
        if match:
            month_name, day, year = match.groups()
            month_num = month_map.get(month_name)
            if month_num:
                try:
                    return datetime(int(year), month_num, int(day)).strftime("%Y-%m-%d")
                except ValueError: pass
        
        return date_str

    def update_dashboard_filter(self, dashboard_id, param_slug, start_date_str, end_date_str):
        try:
            dashboard_info = self._get_dashboard_info(dashboard_id)
            if not dashboard_info:
                return

            parameters = dashboard_info.get('parameters', [])
            start_iso = self._parse_date_string(start_date_str)
            end_iso = self._parse_date_string(end_date_str)
            new_default_value = f"{start_iso}~{end_iso}"

            found = False
            for param in parameters:
                if param.get('slug') == param_slug:
                    param['default'] = new_default_value
                    found = True
                    print(f"Filtro '{param.get('name')}' encontrado. Valor: {new_default_value}")
                    break

            if not found:
                print(f"No se encontro el slug '{param_slug}'.")
                print(f"Slugs disponibles: {[p.get('slug') for p in parameters]}")
                return

            update_url = f"{self.base_url}/api/dashboard/{dashboard_id}"
            response = self.session.put(update_url, json={"parameters": parameters}, timeout=10, verify=False)

            if response.status_code == 200:
                print(f"Exito: Dashboard {dashboard_id} actualizado.")
            else:
                print(f"Error al actualizar: {response.status_code}")

        except Exception as e:
            print(f"Error general: {e}")

def main():
    METABASE_URL = os.getenv('METABASE_URL', 'https://indicadores.lesa.ba')
    USERNAME = os.getenv('METABASE_USER')
    PASSWORD = os.getenv('METABASE_PASSWORD')

    if not USERNAME or not PASSWORD:
        print("[ERROR] Faltan METABASE_USER/METABASE_PASSWORD en conf/metabase.env")
        return
    
    DASHBOARD_ID = 391
    PARAM_SLUG = "fecha" 
    START_DATE = "enero 1, 2025"
    END_DATE = "hoy"

    try:
        setter = MetabaseDefaultDateRangeSetter(METABASE_URL, USERNAME, PASSWORD)
        setter.update_dashboard_filter(DASHBOARD_ID, PARAM_SLUG, START_DATE, END_DATE)
    except Exception as e:
        print(f"{e}")

if __name__ == "__main__":
    main()