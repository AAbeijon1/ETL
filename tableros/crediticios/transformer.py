import pandas as pd

def transform_local(df: pd.DataFrame) -> pd.DataFrame:
    """
    Formatea columnas monetarias específicas para tablero crediticios.
    - UNIVERSO DE COBRANZAS: Importe Cheques, Transferencias, Efectivo, Total Retenciones
    - INFORME CREDITICIO: Límite de Crédito, Saldo de Cuenta, Valores en CA, Crédito Utilizado,
                         Excedente Sin Pendiente, Pendiente, Excedente Con Pendiente
    
    NOTA: Los valores se mantienen como números para que Google Sheets 
    pueda aplicar formateo de moneda automáticamente.
    """
    return df