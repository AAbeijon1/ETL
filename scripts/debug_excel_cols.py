import pandas as pd
import sys
import os

local_path = "cache/excel/1JbvobCXiQsunaBZDRESqOQLPVekpENd_.xlsx"
hoja_nombre = "Cartera"

# Detect header row logic from lib/gsheet_excel.py
TARGET_HEADERS = ['tipo', 'ticker', 'nombre', 'valor', 'nominal', 'flujo', 'px', 'totales']
def _detect_header_row(local_path, hoja_nombre):
    try:
        df = pd.read_excel(local_path, sheet_name=hoja_nombre, header=None, nrows=10)
        for idx in range(min(10, len(df))):
            row = df.iloc[idx]
            row_str = [str(v).lower() for v in row if pd.notna(v)]
            matches = sum(1 for t in TARGET_HEADERS if any(t in s for s in row_str))
            if matches >= 3:
                return idx
        return 0
    except:
        return 0

h_idx = _detect_header_row(local_path, hoja_nombre)
print(f"Detected header row: {h_idx}")

df = pd.read_excel(local_path, sheet_name=hoja_nombre, header=h_idx, nrows=1)
print("Raw Columns from Pandas:")
print(list(df.columns))
