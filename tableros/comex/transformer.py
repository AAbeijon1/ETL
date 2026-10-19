import pandas as pd

def transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transformación específica para el tablero de comex.
    Inicialmente devuelve el mismo dataframe.
    """
    return df