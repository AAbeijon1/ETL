import pandas as pd

def transform(df):
    """
    Transformacion para el tablero siomaa.
    Devuelve el dataframe sin modificar para carga completa.
    """
    if df is None or df.empty:
        return df
    return df