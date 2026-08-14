import os
import sys
sys.path.append('/srv/etl')
from lib.gsheet_conn import get_access_token, _do_request_with_retry

doc_id = "1bqRFjB8TSus_Efm_jy_WRkRchaQapp0j"
access_token = get_access_token()
headers = {'Authorization': f'Bearer {access_token}'}

resp = _do_request_with_retry(
    f'https://www.googleapis.com/drive/v3/files/{doc_id}',
    headers, params={'supportsAllDrives': 'true', 'fields': 'parents'}
)

if resp.status_code == 200:
    parents = resp.json().get('parents', [])
    if parents:
        parent_id = parents[0]
        print(f"Parent Folder ID: {parent_id}")
        files_resp = _do_request_with_retry(
            'https://www.googleapis.com/drive/v3/files',
            headers, params={
                'q': f"'{parent_id}' in parents and trashed = false",
                'supportsAllDrives': 'true',
                'includeItemsFromAllDrives': 'true',
                'fields': 'files(id, name, mimeType)'
            }
        )
        if files_resp.status_code == 200:
            for f in files_resp.json().get('files', []):
                print(f"  - {f['name']} ({f['mimeType']}) ID: {f['id']}")
else:
    print(f"Error finding parents: {resp.status_code}")
