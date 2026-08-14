import os
import sys
sys.path.append('/srv/etl')
from lib.gsheet_conn import get_access_token, _do_request_with_retry, discover_all_hojas_from_spreadsheet
from lib.etl_shared import clean_name
import requests

doc_ids = [
    "1bqRFjB8TSus_Efm_jy_WRkRchaQapp0j",
    "1jDA3CgeMt7uelGv8AFfPFjk2ARHQ1-Cz",
    "18iaP7tTMDcTjJdV-DqHdgUUin_e2RjGT",
    "16XJFVdC9dofoAC_ot1oJ_C5UwhCGH4sx",
    "1463p6ryEBISCbMBqA4SA-D8V7A1tmi_o"
]

access_token = get_access_token()
headers = {'Authorization': f'Bearer {access_token}'}

all_cleaned_names = {}

for doc_id in doc_ids:
    resp = _do_request_with_retry(
        f'https://www.googleapis.com/drive/v3/files/{doc_id}',
        headers, params={'supportsAllDrives': 'true', 'fields': 'name,mimeType'}
    )
    if resp.status_code == 200:
        meta = resp.json()
        print(f"\nDocument: {doc_id} | Name: {meta.get('name')} | MIME: {meta.get('mimeType')}")
    else:
        print(f"\nDocument: {doc_id} | ERROR: {resp.status_code}")
        continue

    hojas = discover_all_hojas_from_spreadsheet(doc_id)
    for h in hojas:
        c_name = clean_name(h['tabla'])
        if c_name in all_cleaned_names:
            all_cleaned_names[c_name].append((doc_id, h['tabla']))
        else:
            all_cleaned_names[c_name] = [(doc_id, h['tabla'])]
        
        # Check if it would be skipped by "Sin columnas"
        # We can't easily check content here without more API calls, but let's just list them for now.
        if c_name is None:
             print(f"  [SKIPPED] Original: '{h['tabla']}' (Cleaned is None)")

print("\nCollisions (Cleaned Name shared by multiple sheets):")
for c_name, origins in all_cleaned_names.items():
    if len(origins) > 1 and c_name is not None:
        print(f"  - {c_name}:")
        for doc_id, original in origins:
            print(f"    - Doc: {doc_id} | Sheet: '{original}'")

