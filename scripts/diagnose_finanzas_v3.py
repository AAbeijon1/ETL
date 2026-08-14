import os
import sys
sys.path.append('/srv/etl')
from lib.gsheet_conn import discover_all_hojas_from_spreadsheet
from lib.etl_shared import clean_name

doc_ids = [
    "1bqRFjB8TSus_Efm_jy_WRkRchaQapp0j",
    "1jDA3CgeMt7uelGv8AFfPFjk2ARHQ1-Cz",
    "18iaP7tTMDcTjJdV-DqHdgUUin_e2RjGT",
    "16XJFVdC9dofoAC_ot1oJ_C5UwhCGH4sx",
    "1463p6ryEBISCbMBqA4SA-D8V7A1tmi_o"
]

all_hojas = []
for doc_id in doc_ids:
    hojas = discover_all_hojas_from_spreadsheet(doc_id)
    for h in hojas:
        h['doc_id'] = doc_id
        h['cleaned'] = clean_name(h['tabla'])
        all_hojas.append(h)

# Sort by cleaned name to see duplicates
all_hojas.sort(key=lambda x: str(x['cleaned']))

current_cleaned = None
for h in all_hojas:
    if h['cleaned'] == current_cleaned:
        print(f"COLLISION: '{h['cleaned']}'")
    print(f"Doc: {h['doc_id'][:8]} | Original: '{h['tabla']}' -> Cleaned: '{h['cleaned']}'")
    current_cleaned = h['cleaned']
