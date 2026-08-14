import pandas as pd
local_path = "cache/excel/1JbvobCXiQsunaBZDRESqOQLPVekpENd_.xlsx"
hoja_nombre = "Cartera"
header_row = 0

print("Reading with dtype=str:")
df = pd.read_excel(local_path, sheet_name=hoja_nombre, header=None, skiprows=header_row, nrows=1, dtype=str)
print(df.iloc[0].tolist())

print("\nReading without dtype (default):")
df2 = pd.read_excel(local_path, sheet_name=hoja_nombre, header=None, skiprows=header_row, nrows=1)
print(df2.iloc[0].tolist())
