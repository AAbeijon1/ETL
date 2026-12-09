#!/usr/bin/env python3
"""Reporte de frescura por tabla usando el registro `etl_freshness`.

Para cada tablero con queries SAP compara:
  - last_success_at (frescura del proceso)
  - max_date        (frescura real del dato, solo tablas con date_column)

Sale con exit 1 si hay alguna alerta, para que el scheduler/monitor lo vea.
Uso:
    python scripts/freshness_check.py
    python scripts/freshness_check.py --db contables --max-age-hours 6
"""
import argparse
import pathlib
import sys
from datetime import date, datetime, timezone

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from sqlalchemy import inspect, text

from lib.etl_config import load_tablero_config
from lib.etl_shared import clean_name
from lib.pg_conn import get_pg_engine

FRESHNESS_TABLE = "etl_freshness"


def expected_tables(config):
    """Tablas que el ETL debería cargar desde cualquier fuente configurada.

    `google_sheets` no se puede predecir sin consultar Drive (las hojas son
    dinámicas): esas tablas se controlan igual porque aparecen en el registro
    `etl_freshness` una vez cargadas.
    """
    out = []
    for section in ("queries", "siomaa_queries", "depc_queries",
                    "sqlserver_queries", "sqlite_queries"):
        for q in config.get(section) or []:
            if not isinstance(q, dict):
                continue
            if section == "queries":
                if not q.get("query"):
                    continue
                if q["query"].strip().lower() == "sincro_date":
                    continue
            if section == "sqlite_queries" and not q.get("table_name"):
                continue  # nombre dinámico (una tabla por tabla de la DB sqlite)
            name = q.get("table_name") or clean_name(q.get("query") or "")
            if name and name not in out:
                out.append(name)
    return out


def check_db(name, max_age_hours, max_data_days):
    config = load_tablero_config(name)
    if not config:
        return [], 0

    expected = expected_tables(config)
    if not expected:
        return [], 0

    engine = get_pg_engine(name)
    if engine is None:
        return [f"(general): no se pudo crear el engine de la DB '{name}'"], len(expected)

    alerts = []
    try:
        if FRESHNESS_TABLE not in inspect(engine).get_table_names():
            for table in expected:
                alerts.append(f"{table}: sin registro de carga (¿nunca se cargó?)")
            return alerts, len(expected)

        registry = {}
        with engine.connect() as conn:
            result = conn.execute(text(
                f"SELECT table_name, last_success_at, last_status, rows_last, max_date, error "
                f"FROM {FRESHNESS_TABLE}"
            ))
            for row in result:
                registry[row[0]] = row

        now = datetime.now(timezone.utc)
        for table in sorted(set(expected) | set(registry)):
            row = registry.get(table)
            if row is None:
                alerts.append(f"{table}: sin registro de carga (¿nunca se cargó?)")
                continue

            _, success_at, status, rows_last, max_date, error = row

            if status and status != "ok":
                detail = f" ({error})" if error else ""
                alerts.append(f"{table}: último intento {status.upper()}{detail}")
                continue

            if success_at is None:
                alerts.append(f"{table}: nunca cargó OK")
                continue

            age_h = (now - success_at).total_seconds() / 3600
            if age_h > max_age_hours:
                alerts.append(f"{table}: último OK hace {age_h:.1f}h (SLO {max_age_hours}h)")

            if max_date:
                try:
                    data_day = date.fromisoformat(str(max_date)[:10])
                    age_d = (now.date() - data_day).days
                    if age_d > max_data_days:
                        alerts.append(
                            f"{table}: dato más nuevo {data_day} ({age_d}d, SLO {max_data_days}d)"
                        )
                except ValueError:
                    alerts.append(f"{table}: max_date ilegible ({max_date})")

    except Exception as e:
        alerts.append(f"(general): error leyendo '{name}': {e}")
    finally:
        try:
            engine.dispose()
        except Exception:
            pass

    return alerts, len(expected)


def main():
    parser = argparse.ArgumentParser(description="Reporte de frescura por tabla")
    parser.add_argument("--db", help="chequear un solo tablero/DB")
    parser.add_argument("--max-age-hours", type=float, default=26.0,
                        help="horas máximas desde la última carga OK (default 26)")
    parser.add_argument("--max-data-days", type=int, default=3,
                        help="días máximos de antigüedad del dato (MAX fecha, default 3)")
    args = parser.parse_args()

    if args.db:
        tableros = [args.db]
    else:
        tableros = sorted(
            d.name for d in (BASE_DIR / "tableros").iterdir() if d.is_dir()
        )

    checked_dbs = 0
    total_tables = 0
    all_alerts = {}
    for name in tableros:
        alerts, n_tables = check_db(name, args.max_age_hours, args.max_data_days)
        if n_tables == 0:
            continue
        checked_dbs += 1
        total_tables += n_tables
        if alerts:
            all_alerts[name] = alerts

    print(f"=== FRESCURA: {checked_dbs} DBs / {total_tables} tablas "
          f"(SLO proceso {args.max_age_hours:g}h, dato {args.max_data_days}d) ===")

    for name in sorted(all_alerts):
        alerts = all_alerts[name]
        print(f"[ALERTA] {name}: {len(alerts)} problema(s)")
        for a in alerts:
            print(f"    - {a}")

    if all_alerts:
        print(f"\n[RESUMEN] {len(all_alerts)} DB(s) con alertas")
        return 1

    print("[OK] todas las tablas dentro del SLO")
    return 0


if __name__ == "__main__":
    sys.exit(main())
