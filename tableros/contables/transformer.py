import re
import pandas as pd
from datetime import datetime

_MESES_MAP = {
    'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6,
    'jul': 7, 'ago': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12
}

def _parse_mes_anio(val):
    if not isinstance(val, str) or '-' not in val:
        return pd.NaT
    parts = val.split('-')
    if len(parts) != 2:
        return pd.NaT
    mes_str, anio_str = parts
    mes = _MESES_MAP.get(mes_str.lower()[:3])
    if mes is None:
        return pd.NaT
    anio = 2000 + int(anio_str) if len(anio_str) == 2 else int(anio_str)
    return datetime(anio, mes, 1)

def fill_numeric_empty_values(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    
    exclude_patterns = ['fecha', 'date', 'fech', 'periodo']
    numeric_patterns = [
        'importe', 'cantidad', 'precio', 'venta', 'comisión', 'monto',
        'total', 'tasa', 'porcentaje', 'valor', 'costo', 'factura',
        'descuento', 'documento', r'\bnc\b', 'folio', 'iibb', 'mktg', 'dias'
    ]
    
    for col in df.columns:
        col_lower = col.lower()
        if any(p in col_lower for p in exclude_patterns):
            continue
        if any(re.search(p, col_lower) for p in numeric_patterns):
            df[col] = df[col].replace('', None)
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(str)
    
    return df

def _is_depc_pedidos(df: pd.DataFrame) -> bool:
    """True si el DataFrame proviene de DEPC (tabla Pedidos).

    fetch_and_save_depc aplica el transformer local sobre columnas en
    mayúsculas (CANTIDAD_UNIDADES, DETALLES, AREA). Estos datos no deben
    pasar por el transform de contables (fill_numeric_empty_values / ofertas).
    """
    if df is None or df.empty:
        return False
    cols = set(df.columns)
    return 'DETALLES' in cols or 'CANTIDAD_UNIDADES' in cols or 'AREA' in cols


def transform(df: pd.DataFrame) -> pd.DataFrame:
    if _is_depc_pedidos(df):
        return df

    if len(df) > 20000:
        return build_ofertasvsobjetivos(df)

    df = fill_numeric_empty_values(df)

    if 'U_MM_KITIMPORT' in df.columns:
        if 'Kit Motos' in df.columns:
            df['Kit Motos'] = df['Kit Motos'].fillna(df['U_MM_KITIMPORT'])
        else:
            df['Kit Motos'] = df['U_MM_KITIMPORT']
    if 'Kit Motos' in df.columns:
        df['Kit Motos'] = df['Kit Motos'].replace('', 'N').fillna('N')

    if 'Modelo Planeamiento' in df.columns:
        df['Modelo Planeamiento'] = df['Modelo Planeamiento'].replace('', 'SIN MODELO PLANEAMIENTO').fillna('SIN MODELO PLANEAMIENTO')
    if 'Código Planeamiento' in df.columns:
        df['Código Planeamiento'] = df['Código Planeamiento'].replace('', 'SIN CÓDIGO PLANEAMIENTO').fillna('SIN CÓDIGO PLANEAMIENTO')

    if 'Cantidad Pendiente de Entrega' in df.columns:
        if 'Modelo Planeamiento' not in df.columns:
            df['Modelo Planeamiento'] = 'SIN MODELO PLANEAMIENTO'
        if 'Código Planeamiento' not in df.columns:
            df['Código Planeamiento'] = 'SIN CÓDIGO PLANEAMIENTO'

    return df

def build_ofertasvsobjetivos(df_vendido: pd.DataFrame) -> pd.DataFrame:
    from sqlalchemy import text
    from lib.pg_conn import get_pg_engine

    df_v = df_vendido[(df_vendido['CompanyDB'] == 'LESA') & (df_vendido['AcctName'] == 'Venta de Motos')].copy()
    df_v['Cantidad Vendida'] = pd.to_numeric(df_v['Cantidad Vendida'], errors='coerce')
    df_v['DocDate'] = pd.to_datetime(df_v['DocDate'], errors='coerce')
    df_v['mes'] = df_v['DocDate'].dt.to_period('M').dt.to_timestamp()

    df_v['marca'] = df_v['Marca'].fillna('SIN MARCA').str.strip().str.upper()

    vendido = df_v.groupby(['marca', 'mes'])['Cantidad Vendida'].sum().reset_index()
    vendido.columns = ['marca', 'mes', 'vendido']

    engine = get_pg_engine('contables')
    with engine.connect() as conn:
        result = conn.execute(text('SELECT * FROM public."ObjetivoLESA"'))
        df_obj = pd.DataFrame(result.fetchall(), columns=result.keys())

    meses_cols = [c for c in df_obj.columns if c not in ('MARCA', 'MODELO')]
    df_obj_melted = df_obj.melt(
        id_vars=['MARCA', 'MODELO'],
        value_vars=meses_cols,
        var_name='mes_str',
        value_name='objetivo'
    )
    df_obj_melted['objetivo'] = pd.to_numeric(df_obj_melted['objetivo'], errors='coerce')
    df_obj_melted['mes'] = df_obj_melted['mes_str'].apply(_parse_mes_anio)
    df_obj_melted = df_obj_melted.dropna(subset=['mes'])
    df_obj_melted['marca'] = df_obj_melted['MARCA'].fillna('SIN MARCA').str.strip().str.upper()

    objetivo = df_obj_melted.groupby(['marca', 'mes'])['objetivo'].sum().reset_index()

    result = pd.merge(vendido, objetivo, on=['marca', 'mes'], how='outer').fillna(0)
    result['vendido'] = result['vendido'].astype(int)
    result['objetivo'] = result['objetivo'].astype(int)
    result['pendiente'] = (result['objetivo'] - result['vendido']).clip(lower=0).astype(int)
    result['cumplimiento_pct'] = result['vendido'].div(result['objetivo'].replace(0, float('nan'))).mul(100).clip(upper=100).round(0).fillna(0).astype(int)
    result = result.sort_values(['marca', 'mes']).reset_index(drop=True)

    return result


def build_ofertasvsobjetivosMagny(df_vendido: pd.DataFrame) -> pd.DataFrame:
    from sqlalchemy import text
    from lib.pg_conn import get_pg_engine

    df_v = df_vendido[(df_vendido['CompanyDB'] == 'RUTA6') & (df_vendido['AcctName'] == 'Venta de Motos')].copy()
    df_v['Cantidad Vendida'] = pd.to_numeric(df_v['Cantidad Vendida'], errors='coerce')
    df_v['DocDate'] = pd.to_datetime(df_v['DocDate'], errors='coerce')
    df_v['mes'] = df_v['DocDate'].dt.to_period('M').dt.to_timestamp()

    df_v['marca'] = df_v['Marca'].fillna('SIN MARCA').str.strip().str.upper()

    vendido = df_v.groupby(['marca', 'mes'])['Cantidad Vendida'].sum().reset_index()
    vendido.columns = ['marca', 'mes', 'vendido']

    engine = get_pg_engine('contables')
    with engine.connect() as conn:
        result = conn.execute(text('SELECT * FROM public."ObjetivoMAGNY"'))
        df_obj = pd.DataFrame(result.fetchall(), columns=result.keys())

    meses_cols = [c for c in df_obj.columns if c not in ('MARCA', 'MODELO')]
    df_obj_melted = df_obj.melt(
        id_vars=['MARCA', 'MODELO'],
        value_vars=meses_cols,
        var_name='mes_str',
        value_name='objetivo'
    )
    df_obj_melted['objetivo'] = pd.to_numeric(df_obj_melted['objetivo'], errors='coerce')
    df_obj_melted['mes'] = df_obj_melted['mes_str'].apply(_parse_mes_anio)
    df_obj_melted = df_obj_melted.dropna(subset=['mes'])
    df_obj_melted['marca'] = df_obj_melted['MARCA'].fillna('SIN MARCA').str.strip().str.upper()

    objetivo = df_obj_melted.groupby(['marca', 'mes'])['objetivo'].sum().reset_index()

    result = pd.merge(vendido, objetivo, on=['marca', 'mes'], how='outer').fillna(0)
    result['vendido'] = result['vendido'].astype(int)
    result['objetivo'] = result['objetivo'].astype(int)
    result['pendiente'] = (result['objetivo'] - result['vendido']).clip(lower=0).astype(int)
    result['cumplimiento_pct'] = result['vendido'].div(result['objetivo'].replace(0, float('nan'))).mul(100).clip(upper=100).round(0).fillna(0).astype(int)
    result = result.sort_values(['marca', 'mes']).reset_index(drop=True)

    return result


def build_ofertasvsobjetivosConsolidado(df: pd.DataFrame) -> pd.DataFrame:
    """Consolida ofertasvsobjetivos (LESA) + ofertasvsobjetivosMagny (RUTA6)
    en una sola tabla agrupada por marca+mes. Ignora df de entrada: lee ambas
    tablas de resultado desde PG contables para reflejar lo ya cargado.
    """
    from sqlalchemy import text
    from lib.pg_conn import get_pg_engine

    engine = get_pg_engine('contables')
    partes = []
    with engine.connect() as conn:
        for t in ('ofertasvsobjetivos', 'ofertasvsobjetivosMagny'):
            res = conn.execute(text(f'SELECT "marca", "mes", "vendido", "objetivo" FROM public."{t}"'))
            partes.append(pd.DataFrame(res.fetchall(), columns=['marca', 'mes', 'vendido', 'objetivo']))

    df_c = pd.concat(partes, ignore_index=True)
    df_c['marca'] = df_c['marca'].fillna('SIN MARCA').str.strip().str.upper()
    df_c['vendido'] = pd.to_numeric(df_c['vendido'], errors='coerce').fillna(0)
    df_c['objetivo'] = pd.to_numeric(df_c['objetivo'], errors='coerce').fillna(0)

    result = df_c.groupby(['marca', 'mes'], as_index=False)[['vendido', 'objetivo']].sum()
    result['mes'] = pd.to_datetime(result['mes'])
    result['vendido'] = result['vendido'].astype(int)
    result['objetivo'] = result['objetivo'].astype(int)
    result['pendiente'] = (result['objetivo'] - result['vendido']).clip(lower=0).astype(int)
    result['cumplimiento_pct'] = result['vendido'].div(result['objetivo'].replace(0, float('nan'))).mul(100).clip(upper=100).round(0).fillna(0).astype(int)
    result = result.sort_values(['marca', 'mes']).reset_index(drop=True)

    return result
