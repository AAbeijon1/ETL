import pandas as pd
local_path = "cache/excel/1JbvobCXiQsunaBZDRESqOQLPVekpENd_.xlsx"
hoja_nombre = "Flujo"
try:
    df = pd.read_excel(local_path, sheet_name=hoja_nombre, header=None, nrows=10)
    print(f"Content of '{hoja_nombre}':")
    print(df)
except Exception as e:
    print(f"Error: {e}")
