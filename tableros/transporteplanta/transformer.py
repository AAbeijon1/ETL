import pandas as pd

COLUMN_ORDER = [
    'CLIENTE', 'NOMBRECLIENTE', 'PROVINCIA', 'CITYS', 'VENDEDOR',
    'NROORDENVTA', 'FECHAORDENVTA', 'ITEMCODE', 'DESCRIPCION',
    'PREPARACION', 'FECHA ACTUALIZACIÓN', 'EMPRESA', 'MARCA',
    'CANTIDAD', 'ALMACÉN', 'INACTIVO', 'DOCENTRY', 'LINENUM',
    'TIPOCOMP', 'DOCSTATUS', 'N° TOMADOR DE PEDIDOS', 'MODELO',
    'U_UN', 'CANTIDAD VENDIDA', 'PRECIOUNITARIO', 'COMENTARIO',
    'ASIGNADO', 'PLANIFICADO', 'EFECTUADO', 'ENSTOCKALMACEN1',
    'ENSTOCKALMACEN79', 'ENSTOCKALMACEN80', 'ANIO', 'DIAS DE DIFERENCIA'
]


def transform(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={'CompanyDB': 'EMPRESA'})
    if 'Fecha Actualización' in df.columns:
        f_act = pd.to_datetime(df['Fecha Actualización'], errors='coerce')
        df['Dias de Diferencia'] = (pd.Timestamp.now() - f_act).dt.days.fillna(0).astype(int)
    df.columns = df.columns.str.upper()
    if 'FECHAORDENVTA' in df.columns:
        df['ANIO'] = pd.to_datetime(df['FECHAORDENVTA'], errors='coerce').dt.year.fillna(0).astype(int)
    cols = [c for c in COLUMN_ORDER if c in df.columns]
    return df.reindex(columns=cols)
