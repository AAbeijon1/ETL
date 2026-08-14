import os
import sys
sys.path.append('/srv/etl')
import pandas as pd
from lib.gsheet_conn import download_excel_from_drive

doc_id = "18iaP7tTMDcTjJdV-DqHdgUUin_e2RjGT"
hoja_nombre = "%"
local_path = f"cache/excel/{doc_id}.xlsx"

if not os.path.exists(local_path):
    download_excel_from_drive(doc_id, local_path)

try:
    # Leer sin header para ver qué hay en las primeras filas
    df = pd.read_excel(local_path, sheet_name=hoja_nombre, header=None, nrows=5)
    print(f"Content of sheet '{hoja_nombre}':")
    print(df)
    print("\nColumns (with header=0):")
    df0 = pd.read_excel(local_path, sheet_name=hoja_nombre, header=0, nrows=0)
    print(df0.columns)
except Exception as e:
    print(f"Error: {e}")
