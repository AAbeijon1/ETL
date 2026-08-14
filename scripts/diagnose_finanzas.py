import os
import sys
# Add /srv/etl to path
sys.path.append('/srv/etl')
from lib.gsheet_conn import discover_all_hojas_from_spreadsheet
from lib.etl_shared import clean_name
import json

doc_ids = [
    "1bqRFjB8TSus_Efm_jy_WRkRchaQapp0j",
    "1jDA3CgeMt7uelGv8AFfPFjk2ARHQ1-Cz",
    "18iaP7tTMDcTjJdV-DqHdgUUin_e2RjGT",
    "16XJFVdC9dofoAC_ot1oJ_C5UwhCGH4sx",
    "1463p6ryEBISCbMBqA4SA-D8V7A1tmi_o"
]

for doc_id in doc_ids:
    print(f"\nDocument: {doc_id}")
    hojas = discover_all_hojas_from_spreadsheet(doc_id)
    print(f"Total hojas discovered: {len(hojas)}")
    for h in hojas:
        c_name = clean_name(h['tabla'])
        print(f"  - Original: '{h['tabla']}' -> Cleaned: '{c_name}'")

