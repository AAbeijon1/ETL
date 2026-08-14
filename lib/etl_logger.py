from datetime import datetime


def _ts():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _fmt(n):
    if n is None:
        return "0"
    if isinstance(n, int):
        return f"{n:,}"
    if isinstance(n, float):
        return f"{n:,.0f}" if n == int(n) else f"{n:,.2f}"
    return str(n)


def log_tablero_start(tablero_name):
    print(f"[{_ts()}] >>> Iniciando proceso para tablero: {tablero_name}")


def log_query_start(query_name, fuente="SAP"):
    print(f"  * Procesando query: {query_name} [FUENTE: {fuente}]")


def log_table_mapping(query_name, table_name):
    print(f"    - Tabla: {query_name} \u2192 {table_name}")


def log_table_prepared(table_name, num_columns=None):
    msg = f"    - Tabla '{table_name}' preparada"
    if num_columns is not None:
        msg += f" con {num_columns} columnas"
    print(f"{msg}.")


def log_table_dropped(table_name):
    print(f"    - Tabla '{table_name}' eliminada (se recrear\u00e1 con tipos correctos).")


def log_source_progress(source, row_count, extra=""):
    if row_count and row_count > 0:
        suffix = f" {extra}" if extra else ""
        print(f"    - {source}... {_fmt(row_count)} filas{suffix}")
    else:
        print(f"    - {source}... sin datos")


def log_query_ok(query_name, row_count, duration_str):
    if row_count and row_count > 0:
        print(f"    - OK {query_name}: {_fmt(row_count)} filas ({duration_str})")
    else:
        print(f"    - OK {query_name}: sin datos ({duration_str})")


def log_query_skip(query_name, reason):
    print(f"    - [SKIP] {query_name}: {reason}")


def log_query_error(query_name, error):
    print(f"    - [ERROR] {query_name}: {error}")


def log_info(msg):
    print(f"    - {msg}")


def log_batch(fuente, f_desde, f_hasta, count):
    print(f"    - [{fuente}] BATCH {f_desde} al {f_hasta}: {_fmt(count)} registros")


def log_batch_warn(fuente, f_desde, f_hasta):
    print(f"    - [{fuente}] BATCH {f_desde} al {f_hasta}: sin datos")


def log_batch_err(fuente, f_desde, code_or_error):
    print(f"    - [{fuente}] BATCH {f_desde}: ERROR {code_or_error}")


def log_source_total(fuente, total_records):
    print(f"    - [{fuente}] Total: {_fmt(total_records)} registros")


def log_export_start(tipo, name):
    print(f"  * [EXPORT {tipo}] Procesando: {name}")


def log_export_ok(tipo, name, row_count):
    print(f"    - [EXPORT {tipo}] OK: {name} - {_fmt(row_count)} filas")


def log_incremental(query_name, start_date, end_date):
    print(f"    - [INCREMENTAL] {query_name}: {start_date} a {end_date}")
