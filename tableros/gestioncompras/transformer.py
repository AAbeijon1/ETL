import pandas as pd


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transformación local para el tablero gestioncompras.
    Se aplica a cada querygsheet_sap (por empresa) antes del upload a Google Sheets/JSON.
    """
    return df
