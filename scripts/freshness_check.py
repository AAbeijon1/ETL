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

# SLO por clase de tablero. Se puede fijar en config.json con
# "freshness_class": "operativo|gerencial|maestro" y afinar con
# "freshness": {"max_age_hours": N, "max_data_days": M}.
SLO_CLASSES = {
    "operativo": {"max_age_hours": 6, "max_data_days": 3},
    "gerencial": {"max_age_hours": 26, "max_data_days": 3},
    "maestro":   {"max_age_hours": 72, "max_data_days": 7},
}
DEFAULT_SLO = SLO_CLASSES["gerencial"]


def resolve_slo(config, args):
    """CLI > config['freshness'] > config['freshness_class'] > default."""
    slo = dict(DEFAULT_SLO)
    cls = config.get("freshness_class") if config.get("freshness_class") in SLO_CLASSES else "default"
    if cls != "default":
        slo.update(SLO_CLASSES[cls])
    cfg_slo = config.get("freshness")
    if isinstance(cfg_slo, dict):
        for key in ("max_age_hours", "max_data_days"):
            if cfg_slo.get(key) is not None:
                slo[key] = cfg_slo[key]
    if args.max_age_hours is not None:
        slo["max_age_hours"] = args.max_age_hours
    if args.max_data_days is not None:
        slo["max_data_days"] = args.max_data_days
    return slo, cls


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


def check_db(name, args):
    config = load_tablero_config(name)
    if not config:
        return [], 0, DEFAULT_SLO, "default"

    expected = expected_tables(config)
    if not expected:
        return [], 0, DEFAULT_SLO, "default"

    slo, cls = resolve_slo(config, args)
    max_age_hours = slo["max_age_hours"]
    max_data_days = slo["max_data_days"]

    engine = get_pg_engine(name)
    if engine is None:
        return [f"(general): no se pudo crear el engine de la DB '{name}'"], len(expected), slo, cls

    alerts = []
    try:
        if FRESHNESS_TABLE not in inspect(engine).get_table_names():
            for table in expected:
                alerts.append(f"{table}: sin registro de carga (¿nunca se cargó?)")
            return alerts, len(expected), slo, cls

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

    return alerts, len(expected), slo, cls


def main():
    parser = argparse.ArgumentParser(description="Reporte de frescura por tabla")
    parser.add_argument("--db", help="chequear un solo tablero/DB")
    parser.add_argument("--max-age-hours", type=float, default=None,
                        help="override: horas máximas desde la última carga OK")
    parser.add_argument("--max-data-days", type=int, default=None,
                        help="override: días máximos de antigüedad del dato (MAX fecha)")
    parser.add_argument("--no-notify", action="store_true",
                        help="no enviar alertas (dry-run local)")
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
    db_slo = {}
    for name in tableros:
        alerts, n_tables, slo, cls = check_db(name, args)
        if n_tables == 0:
            continue
        checked_dbs += 1
        total_tables += n_tables
        db_slo[name] = (cls, slo)
        if alerts:
            all_alerts[name] = alerts

    print(f"=== FRESCURA: {checked_dbs} DBs / {total_tables} tablas "
          f"(SLO por clase: operativo 6h, gerencial 26h, maestro 72h) ===")

    for name in sorted(all_alerts):
        alerts = all_alerts[name]
        cls, slo = db_slo.get(name, ("default", DEFAULT_SLO))
        print(f"[ALERTA] {name} [{cls}: {slo['max_age_hours']:g}h/"
              f"{slo['max_data_days']}d]: {len(alerts)} problema(s)")
        for a in alerts:
            print(f"    - {a}")

    if all_alerts:
        body_lines = []
        for name in sorted(all_alerts):
            cls, slo = db_slo.get(name, ("default", DEFAULT_SLO))
            body_lines.append(
                f"[{name}] {cls} ({slo['max_age_hours']:g}h/{slo['max_data_days']}d)"
            )
            for a in all_alerts[name]:
                body_lines.append(f"  - {a}")

        print(f"\n[RESUMEN] {len(all_alerts)} DB(s) con alertas")

        if not args.no_notify:
            try:
                from lib.notify import send_alert
                status = send_alert(
                    f"ETL frescura: {len(all_alerts)} DB(s) con alertas",
                    "\n".join(body_lines),
                    key="freshness",
                )
                if status in ("sent", "error"):
                    print(f"[NOTIFY] {status}")
            except Exception as e:
                print(f"[WARN] no se pudo notificar: {e}")
        return 1

    print("[OK] todas las tablas dentro del SLO")
    if not args.no_notify:
        try:
            from lib.notify import send_alert
            send_alert("ETL frescura: OK", "Todas las tablas dentro del SLO",
                       key="freshness", change_only=True)
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
