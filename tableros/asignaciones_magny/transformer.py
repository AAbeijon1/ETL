import pandas as pd

COLUMNAS_OCULTAS = [
    "DOCENTRY", "DOCENTRY",
    "LINENUM", "LINENUM",
    "TIPOCOMP", "TIPOCOMP"
]

def transform(df: pd.DataFrame) -> pd.DataFrame:
    existentes = [c for c in df.columns if c in COLUMNAS_OCULTAS]
    if existentes:
        df = df.drop(columns=existentes)
    return df
