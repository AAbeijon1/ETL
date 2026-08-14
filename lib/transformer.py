import pandas as pd
from datetime import datetime
from lib.pg_conn import get_pg_engine

def convert_date_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte columnas de fecha a formato DATE de PostgreSQL (YYYY-MM-DD)."""
    if df is None or df.empty:
        return df
    
    date_patterns = ['date', 'fecha']
    for col in df.columns:
        col_lower = col.lower()
        if any(p in col_lower for p in date_patterns):
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce', dayfirst=True)
                df[col] = df[col].apply(lambda x: x.strftime('%Y-%m-%d') if pd.notna(x) else None)
            except:
                pass
    return df

def fix_date_columns_in_db(engine, table_name: str):
    """Convierte columnas de fecha a tipo DATE en PostgreSQL solo si son TEXT."""
    from sqlalchemy import text, inspect
    inspector = inspect(engine)
    if table_name not in inspector.get_table_names():
        return
    
    cols = inspector.get_columns(table_name)
    date_cols = [c['name'] for c in cols if any(x in c['name'].lower() for x in ['date', 'fecha']) and c['type'] == 'text']
    
    if not date_cols:
        return
    
    with engine.begin() as conn:
        for col in date_cols:
            try:
                result = conn.execute(text(f'SELECT "{col}" FROM "{table_name}" LIMIT 1'))
                sample = result.fetchone()
                if not sample or sample[0] is None:
                    continue
                
                sample_str = str(sample[0])
                if len(sample_str) == 10 and sample_str[4] == '-' and sample_str[7] == '-':
                    conn.execute(text(f'ALTER TABLE "{table_name}" ALTER COLUMN "{col}" TYPE DATE USING "{col}"::DATE'))
                    print(f"      > [{table_name}] Columna '{col}' convertida a DATE")
            except Exception as e:
                pass

def transform_global(df: pd.DataFrame, company_name: str) -> pd.DataFrame:
    """
    Transformación global aplicada a todos los dataframes de SAP.
    Agrega la columna companydb con el nombre de la empresa.
    """
    if df is not None and not df.empty:
        df['CompanyDB'] = company_name
        df = convert_date_columns(df)
    return df
