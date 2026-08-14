import os
import sys
sys.path.append('/srv/etl')
import requests
from lib.gsheet_conn import get_access_token

access_token = get_access_token()
headers = {'Authorization': f'Bearer {access_token}'}
doc_id = "1JbvobCXiQsunaBZDRESqOQLPVekpENd_"
url = f'https://www.googleapis.com/drive/v3/files/{doc_id}'
resp = requests.get(url, headers=headers, params={'supportsAllDrives': 'true'})
print(f"Status: {resp.status_code}")
print(f"Response: {resp.text}")
