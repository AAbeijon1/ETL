import pandas as pd

COLUMNAS_OCULTAS = [
    "ItmsGrpCod", "ITMSGRPCOD",
    "ItmsGrpNam", "ITMSGRPNAM",
    "WhsName", "WHSNAME",
    "Comprometido", "COMPROMETIDO",
    "Pedido", "PEDIDO",
    "Disponible", "DISPONIBLE",
]

def transform(df: pd.DataFrame) -> pd.DataFrame:
    existentes = [c for c in df.columns if c in COLUMNAS_OCULTAS]
    if existentes:
        df = df.drop(columns=existentes)
    return df
