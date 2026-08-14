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
