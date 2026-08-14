import os
import pandas as pd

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


def _deduplicate_columns(cols):
    import datetime
    
    MESES = {
        1: 'ene', 2: 'feb', 3: 'mar', 4: 'abr', 5: 'may', 6: 'jun',
        7: 'jul', 8: 'ago', 9: 'sep', 10: 'oct', 11: 'nov', 12: 'dic'
    }
    
    seen, new_cols = {}, []
    for c in cols:
        if isinstance(c, (datetime.datetime, datetime.date)):
            try:
                mes = MESES.get(c.month, c.strftime('%m'))
                anio = c.strftime('%y')
                c_str = f"{mes}-{anio}"
            except:
                c_str = c.strftime('%Y-%m-%d')
        else:
            c_str = str(c).strip()
            
        if c_str in seen:
            seen[c_str] += 1
            new_cols.append(f"{c_str}_{seen[c_str]}")
        else:
            seen[c_str] = 0
            new_cols.append(c_str)
    return new_cols


def discover_hojas_from_excel(local_path):
    try:
        xls = pd.ExcelFile(local_path)
        return xls.sheet_names
    except Exception as e:
        print(f"[ERROR] Discover: {e}")
        return []


def get_columns_from_excel(local_path, hoja_nombre):
    try:
        header_row = _detect_header_row(local_path, hoja_nombre)
        # Leemos solo la fila de encabezado como datos (no como header de pandas) para evitar auto-parsing de fechas
        df_header = pd.read_excel(local_path, sheet_name=hoja_nombre, header=None, skiprows=header_row, nrows=1)
        if df_header.empty:
            return set()
        
        raw_cols = df_header.iloc[0].tolist()
        new_cols = _deduplicate_columns(raw_cols)
        return set(new_cols)
    except Exception as e:
        print(f"[ERROR] Get columns: {e}")
        return set()


def fetch_dataframe_from_excel(local_path, hoja_nombre):
    try:
        header_row = _detect_header_row(local_path, hoja_nombre)
        df = pd.read_excel(local_path, sheet_name=hoja_nombre, header=header_row)
        df.columns = _deduplicate_columns(list(df.columns))
        return df
    except Exception as e:
        print(f"[ERROR] Fetch: {e}")
        return None
