import os
import sys
sys.path.append('/srv/etl')
from lib.gsheet_conn import discover_all_hojas_from_spreadsheet
from lib.etl_shared import clean_name

doc_id = "16XJFVdC9dofoAC_ot1oJ_C5UwhCGH4sx"
hojas = discover_all_hojas_from_spreadsheet(doc_id)

print(f"Document: {doc_id}")
found = False
for h in hojas:
    if h['tabla'].upper() == 'TEST':
        found = True
        c_name = clean_name(h['tabla'])
        print(f"FOUND: '{h['tabla']}' -> Cleaned: '{c_name}'")
    else:
        print(f"Other sheet: '{h['tabla']}'")

if not found:
    print("SHEET 'TEST' NOT FOUND IN DISCOVERY")
