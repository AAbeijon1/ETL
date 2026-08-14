import os
import sys
sys.path.append('/srv/etl')
from lib.gsheet_conn import get_access_token, _do_request_with_retry

doc_id = "16XJFVdC9dofoAC_ot1oJ_C5UwhCGH4sx"
access_token = get_access_token()
headers = {'Authorization': f'Bearer {access_token}'}

resp = _do_request_with_retry(
    f'https://www.googleapis.com/drive/v3/files/{doc_id}',
    headers, params={'supportsAllDrives': 'true', 'fields': 'name,mimeType,modifiedTime'}
)

if resp.status_code == 200:
    data = resp.json()
    print(f"File Name: {data.get('name')}")
    print(f"MIME Type: {data.get('mimeType')}")
    print(f"Modified Time (Remote): {data.get('modifiedTime')}")
    
    local_path = f"cache/excel/{doc_id}.xlsx"
    if os.path.exists(local_path):
        import datetime
        mtime = os.path.getmtime(local_path)
        local_mod = datetime.datetime.fromtimestamp(mtime, tz=datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
        print(f"Modified Time (Local Cache): {local_mod}")
        if data.get('modifiedTime') > local_mod:
            print("CACHE IS OUTDATED")
        else:
            print("CACHE IS UP TO DATE (according to comparison)")
    else:
        print("LOCAL CACHE DOES NOT EXIST")
else:
    print(f"Error: {resp.status_code}")
