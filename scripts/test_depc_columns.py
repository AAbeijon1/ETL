import os
import json
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv('/srv/etl/conf/depc.env')

def fetch_depc_columns():
    api_key = os.getenv('DEPC_API_KEY', '')
    url = "https://pedidos.motomel.com.ar/api/motomel/reporte/pedidos"
    
    hoy = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    hace_30 = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    
    headers = {"X-API-KEY": api_key}
    params = {
        "limit": 100,
        "fecha_desde": hace_30,
        "fecha_hasta": hoy,
    }
    
    r = requests.get(url, headers=headers, params=params, timeout=60)
    data = r.json()
    
    if "data" in data and isinstance(data["data"], list) and len(data["data"]) > 0:
        columns = list(data["data"][0].keys())
        return {"columns": columns, "count": len(data["data"]), "sample": data["data"][0]}
    return {"columns": [], "count": 0, "raw": data}

if __name__ == "__main__":
    result = fetch_depc_columns()
    print(json.dumps(result, indent=2, ensure_ascii=False))