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


FRESHNESS_TABLE = "etl_freshness"

# sync_database_tables() dropea toda tabla que no esté en expected_tables; el
# registro de frescura no es una tabla de negocio y no debe borrarse.
PROTECTED_TABLES = {FRESHNESS_TABLE}


def _quote_ident(name):
    return '"' + str(name).replace('"', '""') + '"'


def record_load(engine, table_name, status="ok", rows=None, max_date=None,
                source="sap", error=None):
    """Registra en `etl_freshness` el resultado de cargar una tabla.

    last_attempt_at  → cuándo se intentó (ok o error)
    last_success_at  → cuándo se cargó bien por última vez (no se pisa con errores)
    max_date         → fecha máxima del dato (frescura real, no la del proceso)
    """
    try:
        ok = status == "ok"
        with engine.begin() as conn:
            conn.execute(text(f"""
                CREATE TABLE IF NOT EXISTS {_quote_ident(FRESHNESS_TABLE)} (
                    table_name TEXT PRIMARY KEY,
                    source TEXT,
                    last_attempt_at TIMESTAMPTZ,
                    last_success_at TIMESTAMPTZ,
                    last_status TEXT,
                    rows_last BIGINT,
                    max_date TEXT,
                    error TEXT
                )
            """))
            conn.execute(text(f"""
                INSERT INTO {_quote_ident(FRESHNESS_TABLE)}
                    (table_name, source, last_attempt_at, last_success_at,
                     last_status, rows_last, max_date, error)
                VALUES
                    (:t, :s, NOW(), CASE WHEN :ok THEN NOW() ELSE NULL END,
                     :st, :r, :md, :e)
                ON CONFLICT (table_name) DO UPDATE SET
                    source = EXCLUDED.source,
                    last_attempt_at = EXCLUDED.last_attempt_at,
                    last_success_at = COALESCE(EXCLUDED.last_success_at, {_quote_ident(FRESHNESS_TABLE)}.last_success_at),
                    last_status = EXCLUDED.last_status,
                    rows_last = COALESCE(EXCLUDED.rows_last, {_quote_ident(FRESHNESS_TABLE)}.rows_last),
                    max_date = COALESCE(EXCLUDED.max_date, {_quote_ident(FRESHNESS_TABLE)}.max_date),
                    error = EXCLUDED.error
            """), {"t": table_name, "s": source, "ok": ok, "st": status,
                   "r": rows, "md": max_date, "e": error})
    except Exception as e:
        print(f"    - [WARN] no se pudo registrar frescura de '{table_name}': {e}")


def post_load_maintenance(engine, table_name, date_column=None, extra_indexes=None,
                          rows=None, source="sap"):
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

    try:
        with engine.begin() as conn:
            conn.execute(text(f"ANALYZE {_quote_ident(table_name)}"))
    except Exception as e:
        print(f"    - [WARN] ANALYZE de '{table_name}' falló: {e}")

    # Frescura real del dato: MAX(date_column). Con el índice recién creado es
    # barato incluso en tablas grandes.
    max_date = None
    if date_column:
        try:
            with engine.connect() as conn:
                value = conn.execute(text(
                    f"SELECT MAX({_quote_ident(date_column)}) FROM {_quote_ident(table_name)}"
                )).scalar()
            if value is not None:
                max_date = str(value)[:10]
        except Exception as e:
            print(f"    - [WARN] no se pudo calcular max({date_column}) en '{table_name}': {e}")

    record_load(engine, table_name, status="ok", rows=rows, max_date=max_date, source=source)


def sync_database_tables(engine, expected_tables):
    """Elimina tablas que no estan en expected_tables. También limpia tipos phantom."""
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    with engine.connect() as conn:
        for table in existing_tables:
            if table not in expected_tables and table not in PROTECTED_TABLES:
                print(f"    - [LIMPIEZA] Eliminando tabla obsoleta: {table}")
                try:
                    conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
                    conn.execute(text(f'DROP TYPE IF EXISTS "{table}" CASCADE'))
                    conn.commit()
                except Exception as e:
                    print(f"      > [ERR] No se pudo eliminar {table}: {e}")
