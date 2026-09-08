import os
import json
import sys
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv('/srv/etl/conf/depc.env')

def fetch_depc_hoy():
    api_key = os.getenv('DEPC_API_KEY', '')
    url = "https://pedidos.motomel.com.ar/api/motomel/reporte/pedidos"
    
    hoy = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    
    headers = {"X-API-KEY": api_key}
    params = {
        "limit": 100,
        "fecha_desde": "2026-03-02",
        "fecha_hasta": "2026-03-31",
    }
    
    r = requests.get(url, headers=headers, params=params, timeout=60)
    return r.json()

if __name__ == "__main__":
    data = fetch_depc_hoy()
    print(json.dumps(data, indent=2, ensure_ascii=False))
