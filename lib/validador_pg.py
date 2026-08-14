"""
lib/validador_pg.py
Funciones de conexión y query a PostgreSQL para validación.
"""
from sqlalchemy import text, inspect as sqla_inspect


def get_pg_columns_info(engine, table_name):
    """Obtiene información de columnas de PostgreSQL."""
    if not engine:
        return {}
    try:
        inspector = sqla_inspect(engine)
        if table_name not in inspector.get_table_names():
            return {}
        
        columns = inspector.get_columns(table_name)
        result = {}
        for col in columns:
            result[col['name']] = {
                'type': str(col.get('type', '')).lower(),
                'nullable': col.get('nullable', True)
            }
        return result
    except:
        return {}


def is_pg_date_column(col_info):
    """Detecta si una columna es fecha en PG."""
    type_str = col_info.get('type', '')
    date_keywords = ['date', 'time', 'timestamp']
    return any(k in type_str for k in date_keywords)


def is_pg_id_column(col_name):
    """Detecta columnas ID por nombre. Excluye códigos de texto como ItemCode/CardCode."""
    col_lower = col_name.lower()
    
    id_keywords_exact = ['docentry', 'linenum']
    
    for k in id_keywords_exact:
        if k == col_lower:
            return True
    
    if 'code' in col_lower or 'id' in col_lower or 'key' in col_lower or col_lower == 'num':
        return False
    
    if any(x in col_lower for x in ['tomador', 'nro', 'número', 'numero']):
        return True
    
    return False


def is_truly_numeric_value(val):
    """Check if a value can be converted to numeric."""
    if val is None:
        return False
    try:
        float(str(val).replace(',', '').replace('$', '').strip())
        return True
    except:
        return False


def get_aggregates_from_pg(engine, table_name, empresa, classification, pg_cols_info, date_filter=None):
    """
    Obtiene agregados de PG según clasificación de columnas de SAP.
    - Para numeric: SUM (intentando castear a NUMERIC)
    - Para IDs: COUNT (no tiene sentido sumar IDs)
    - Para texto: COUNT
    Si empresa es None, no filtra por CompanyDB.
    date_filter: string adicional para WHERE (ej: "DocDate >= '2021-06-01'")
    """
    if not engine:
        return {}

    aggregates = {}

    has_company = False
    with engine.connect() as conn:
        if empresa is not None:
            try:
                result = conn.execute(text(f'SELECT "CompanyDB" FROM "{table_name}" LIMIT 1'))
                has_company = True
            except:
                pass

    where_parts = []
    if has_company and empresa is not None:
        where_parts.append(f'"CompanyDB" = :empresa')
    if date_filter:
        where_parts.append(date_filter)
    
    where_clause = 'WHERE ' + ' AND '.join(where_parts) if where_parts else ''
    params = {"empresa": empresa} if has_company and empresa is not None else {}

    for col in classification.get('numeric', []):
        if col not in pg_cols_info:
            continue
        try:
            with engine.connect() as conn:
                query = text(f'SELECT SUM(CAST("{col}" AS NUMERIC)) FROM "{table_name}" {where_clause}')
                result = conn.execute(query, params)
                val = result.fetchone()[0]
                aggregates[col] = float(val) if val is not None else 0
        except:
            aggregates[col] = None

    for col in classification.get('ids', []):
        if col not in pg_cols_info:
            continue
        try:
            with engine.connect() as conn:
                query = text(f'SELECT COUNT(*) FROM "{table_name}" {where_clause} AND "{col}" IS NOT NULL')
                result = conn.execute(query, params)
                val = result.fetchone()[0]
                aggregates[col] = int(val) if val is not None else 0
        except:
            aggregates[col] = None

    for col in classification.get('text', []):
        if col not in pg_cols_info:
            continue
        try:
            with engine.connect() as conn:
                query = text(f'SELECT COUNT(*) FROM "{table_name}" {where_clause} AND "{col}" IS NOT NULL')
                result = conn.execute(query, params)
                val = result.fetchone()[0]
                aggregates[col] = int(val) if val is not None else 0
        except:
            aggregates[col] = None

    return aggregates


def get_row_count_from_pg(engine, table_name, empresa):
    """Obtiene conteo de filas de PG. Si empresa es None, cuenta todas las filas."""
    if not engine:
        return None
    try:
        with engine.connect() as conn:
            has_company = False
            try:
                result = conn.execute(text(f'SELECT "CompanyDB" FROM "{table_name}" LIMIT 1'))
                has_company = True
            except:
                pass

            if has_company and empresa is not None:
                query = text(f'SELECT COUNT(*) FROM "{table_name}" WHERE "CompanyDB" = :empresa')
                params = {"empresa": empresa}
            else:
                query = text(f'SELECT COUNT(*) FROM "{table_name}"')
                params = {}
            result = conn.execute(query, params)
            return int(result.fetchone()[0])
    except:
        return None


def get_sums_from_pg(engine, table_name, empresa, numeric_cols):
    """Obtiene sums de columnas numéricas desde PostgreSQL (legacy)."""
    if not engine:
        return {}
    try:
        inspector = sqla_inspect(engine)
        if table_name not in inspector.get_table_names():
            return {}

        cols = [c['name'] for c in inspector.get_columns(table_name)]
        valid_cols = [c for c in numeric_cols if c in cols]

        if not valid_cols:
            return {}

        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT "CompanyDB" FROM "{table_name}" LIMIT 1'))
            if not result.fetchone():
                return {}

            sums = {}
            for col in valid_cols:
                try:
                    result = conn.execute(
                        text(f'SELECT SUM(CAST("{col}" AS NUMERIC)) FROM "{table_name}" WHERE "CompanyDB" = :empresa'),
                        {"empresa": empresa}
                    )
                    val = result.fetchone()[0]
                    sums[col] = float(val) if val is not None else None
                except:
                    sums[col] = None

            return sums
    except:
        return {}