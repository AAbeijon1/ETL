import pandas as pd

DEDUP_COLS = [
    "CompanyDB", "DocNum", "ItemCode", "Enlace",
    "Cantidad", "Total a/IVA y Perc."
]


def transform(df: pd.DataFrame) -> pd.DataFrame:
    cols_available = [c for c in DEDUP_COLS if c in df.columns]
    if len(cols_available) == len(DEDUP_COLS):
        n_before = len(df)
        df = df.drop_duplicates(subset=cols_available, keep="first")
        n_after = len(df)
        if n_after < n_before:
            print(f"    - [DEDUP] {n_before - n_after} filas duplicadas "
                  f"eliminadas ({n_before} -> {n_after})")
    return df
