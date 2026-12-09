import io
import csv
from sqlalchemy import inspect, text


def psql_insert_copy(table, conn, keys, data_iter):
    """Inserta via COPY FROM STDIN (bulk, bypass INSERT)."""
    dbapi_conn = conn.connection
    with dbapi_conn.cursor() as cur:
        s_buf = io.StringIO()
        writer = csv.writer(s_buf)
        data_list = list(data_iter)
        if not data_list:
            return
        writer.writerows(data_list)
        s_buf.seek(0)
        columns = ', '.join('"{}"'.format(k) for k in keys)
        table_name = '{}."{}"'.format(table.schema, table.name) if table.schema else '"{}"'.format(table.name)
        sql = 'COPY {} ({}) FROM STDIN WITH CSV'.format(table_name, columns)
        cur.copy_expert(sql=sql, file=s_buf)


def _quote_ident(name):
    return '"' + str(name).replace('"', '""') + '"'


def post_load_maintenance(engine, table_name, date_column=None, extra_indexes=None):
    """ANALYZE + índices mínimos después de cargar una tabla.

    - ANALYZE: los full recrean la tabla, así que sin esto el planner queda sin
      estadísticas hasta el próximo autovacuum.
    - Índice (CompanyDB, date_column): acelera el DELETE BETWEEN del incremental
      y los filtros de Metabase. Se recrea tras cada full porque la tabla se
      reemplaza; en incremental el IF NOT EXISTS lo vuelve no-op.

    Los errores son no fatales: la carga ya se commiteó y no debe fallar por una
    estadística o un índice.
    """
    try:
        if not inspect(engine).has_table(table_name):
            return
    except Exception:
        return

    indexes = []
    if date_column:
        indexes.append(["CompanyDB", date_column])
    for cols in (extra_indexes or []):
        if isinstance(cols, str):
            cols = [cols]
        if cols:
            indexes.append(list(cols))

    try:
        with engine.begin() as conn:
            conn.execute(text(f"ANALYZE {_quote_ident(table_name)}"))
    except Exception as e:
        print(f"    - [WARN] ANALYZE de '{table_name}' falló: {e}")

    for cols in indexes:
        safe = "".join(c if c.isalnum() else "_" for c in f"{table_name}_" + "_".join(cols))
        idx_name = f"ix_{safe}"[:63]
        cols_sql = ", ".join(_quote_ident(c) for c in cols)
        try:
            with engine.begin() as conn:
                conn.execute(text(
                    f"CREATE INDEX IF NOT EXISTS {_quote_ident(idx_name)} "
                    f"ON {_quote_ident(table_name)} ({cols_sql})"
                ))
        except Exception as e:
            print(f"    - [WARN] índice '{idx_name}' en '{table_name}' falló: {e}")


def sync_database_tables(engine, expected_tables):
    """Elimina tablas que no estan en expected_tables. También limpia tipos phantom."""
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    with engine.connect() as conn:
        for table in existing_tables:
            if table not in expected_tables:
                print(f"    - [LIMPIEZA] Eliminando tabla obsoleta: {table}")
                try:
                    conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
                    conn.execute(text(f'DROP TYPE IF EXISTS "{table}" CASCADE'))
                    conn.commit()
                except Exception as e:
                    print(f"      > [ERR] No se pudo eliminar {table}: {e}")
