import pandas as pd

def transform(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    return df
