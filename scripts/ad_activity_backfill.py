#!/usr/bin/env python3
"""Backfill puntual de actividad de usuarios de AD (LDAP) hacia PostgreSQL activity-user."""
import argparse
import os
import pathlib
import sys
from datetime import datetime, timedelta, timezone

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from lib import ad_conn
from lib.etl_ad_activity import fetch_directory, load_to_pg
from lib.etl_logger import log_info, log_tablero_start

ART = timezone(timedelta(hours=-3))
LOCK_DIR = BASE_DIR / '.locks'
LOCK_FILE = LOCK_DIR / 'etl_ad_activity.lock'


def check_lock():
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    if LOCK_FILE.exists():
        content = LOCK_FILE.read_text().strip()
        if '|' in content:
            pid_str = content.split('|')[0]
            try:
                pid = int(pid_str)
                try:
                    os.kill(pid, 0)
                    print(f"[LOCK] Otra instancia en curso (PID {pid}). Saliendo.")
                    return False
                except OSError:
                    print(f"[LOCK] Proceso {pid} muerto, eliminando...")
                    LOCK_FILE.unlink(missing_ok=True)
                    return True
            except (ValueError, TypeError):
                LOCK_FILE.unlink(missing_ok=True)
                return True
    return True


def acquire_lock():
    try:
        fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    try:
        os.write(fd, f"{os.getpid()}|{datetime.now().isoformat()}".encode())
    finally:
        os.close(fd)
    return True


def release_lock():
    try:
        content = LOCK_FILE.read_text().strip()
    except FileNotFoundError:
        return
    if content.split('|')[0] == str(os.getpid()):
        LOCK_FILE.unlink(missing_ok=True)


def parse_day(value):
    return datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=ART)


def check_servers(cfg, servers):
    ok = 0
    for host in servers:
        conn = None
        try:
            conn, _server, base_dn = ad_conn.get_connection(host, cfg)
            users = ad_conn.count_objects(conn, base_dn, '(&(objectCategory=person)(objectClass=user)(!(objectClass=computer)))', cfg['page_size'])
            computers = ad_conn.count_objects(conn, base_dn, '(objectClass=computer)', cfg['page_size'])
            log_info(f"[CHECK] {host}: OK base={base_dn} usuarios={users} equipos={computers}")
            ok += 1
        except Exception as exc:
            log_info(f"[CHECK] {host}: ERROR {exc}")
        finally:
            if conn is not None:
                try:
                    conn.unbind()
                except Exception:
                    pass
    return ok


def validate(engine, start, end):
    from sqlalchemy import text
    with engine.connect() as conn:
        for table in ('ad_users_oct2026', 'ad_computers_oct2026', 'ad_actividad_oct2026'):
            total = conn.execute(text(f'SELECT COUNT(*) FROM {table}')).scalar()
            log_info(f"[VALIDATE] {table}: {total} filas")
        row = conn.execute(text("SELECT tipo, COUNT(*) FROM ad_actividad_oct2026 GROUP BY tipo ORDER BY tipo")).fetchall()
        log_info('[VALIDATE] ad_actividad_oct2026 por tipo: ' + ', '.join(f"{r[0]}={r[1]}" for r in row))

        signal_names = ['last_logon_oct', 'last_logon_ts_oct', 'bad_pwd_oct',
                        'lockout_oct', 'pwd_change_oct', 'changed_oct']
        counts = []
        for name in signal_names:
            n = conn.execute(text("""
                SELECT COUNT(*) FROM ad_users_oct2026
                WHERE :name = ANY(activity_signals)
            """), {'name': name}).scalar()
            counts.append(f"{name}={n}")
        log_info('[VALIDATE] usuarios con cada señal en octubre: ' + ', '.join(counts))

        bad_rows = conn.execute(text("""
            SELECT COUNT(*) FROM ad_users_oct2026
            WHERE activity_signals IS NULL OR cardinality(activity_signals) = 0
        """)).scalar()
        log_info(f"[VALIDATE] usuarios sin ninguna señal en octubre: {bad_rows}")

        dup = conn.execute(text("""
            SELECT COUNT(*) FROM (
                SELECT sam_account_name FROM ad_users_oct2026
                GROUP BY sam_account_name HAVING COUNT(*) > 1
            ) t
        """)).scalar()
        nulls = conn.execute(text("SELECT COUNT(*) FROM ad_users_oct2026 WHERE object_guid IS NULL OR sam_account_name IS NULL")).scalar()
        log_info(f"[VALIDATE] sam_account_name duplicados: {dup} | filas con guid/sam nulos: {nulls}")

        row = conn.execute(text("""
            SELECT COUNT(*) FILTER (WHERE last_logon_max IS NOT NULL),
                   MIN(last_logon_max), MAX(last_logon_max)
            FROM ad_users_oct2026
        """)).fetchone()
        log_info(f"[VALIDATE] last_logon_max (valor actual del directorio) con dato={row[0]} rango={row[1]} .. {row[2]}")


def main():
    parser = argparse.ArgumentParser(description='Extrae actividad de AD por LDAP y la carga en PostgreSQL activity-user.')
    parser.add_argument('--check', action='store_true', help='Solo valida conexion/bind y conteos por DC.')
    parser.add_argument('--dry-run', action='store_true', help='Extrae y resume sin cargar en PostgreSQL.')
    parser.add_argument('--from', dest='date_from', default='2026-10-01', help='Fecha desde (YYYY-MM-DD, hora Argentina).')
    parser.add_argument('--to', dest='date_to', default='2026-10-31', help='Fecha hasta inclusive (YYYY-MM-DD, hora Argentina).')
    parser.add_argument('--servers', default=None, help='Lista de DCs separada por coma (override de AD_SERVERS).')
    parser.add_argument('--include-all', action='store_true', help='Cargar todas las cuentas, no solo las con actividad en el rango.')
    parser.add_argument('--sample', type=int, default=5, help='Cantidad de filas de muestra a imprimir (0 = ninguna).')
    parser.add_argument('--validate', action='store_true', help='Valida las tablas cargadas en PostgreSQL.')
    args = parser.parse_args()

    cfg = ad_conn.load_ad_config()
    servers = [s.strip() for s in args.servers.split(',')] if args.servers else cfg['servers']
    if not servers:
        print('ERROR: no hay DCs configurados (AD_SERVERS)')
        return 2
    if not cfg['bind_dn'] or not cfg['bind_password']:
        print('ERROR: faltan AD_BIND_DN / AD_BIND_PASSWORD en conf/ad.env')
        return 2

    if args.check:
        ok = check_servers(cfg, servers)
        return 0 if ok == len(servers) else 1

    try:
        start = parse_day(args.date_from)
        end = parse_day(args.date_to) + timedelta(days=1)
    except ValueError:
        parser.error('fechas invalidas; use formato YYYY-MM-DD')
    oct_start = datetime(2026, 10, 1, tzinfo=ART)
    oct_end = datetime(2026, 11, 1, tzinfo=ART)
    if start < oct_start or end > oct_end:
        print('ERROR: esta version escribe en tablas *_oct2026; el rango debe estar dentro de octubre 2026.')
        return 2
    started_at = datetime.now(timezone.utc)

    if not check_lock():
        return 0
    if not acquire_lock():
        print('[LOCK] No se pudo adquirir el lock. Saliendo.')
        return 0
    try:
        log_tablero_start('ad_activity_backfill')
        log_info(f"[AD] Rango {start.isoformat()} .. {end.isoformat()} (fin exclusivo) DCs={servers}")
        df_users, df_computers, stats = fetch_directory(cfg, servers, start, end, include_all=args.include_all)
        log_info(f"[AD] Usuarios encontrados={stats['users_found']} en rango={stats['users_oct']}")
        log_info(f"[AD] Equipos encontrados={stats['computers_found']} en rango={stats['computers_oct']}")
        if stats['errors']:
            log_info(f"[AD] Errores en DCs: {stats['errors']}")

        if args.sample and not df_users.empty:
            cols = ['sam_account_name', 'display_name', 'enabled', 'last_logon_max', 'last_logon_dc', 'activity_signals']
            print(df_users[cols].head(args.sample).to_string(index=False))

        if args.dry_run:
            log_info('[DRY-RUN] Sin cambios en PostgreSQL.')
            return 0

        engine = load_to_pg(df_users, df_computers, stats, start, end, started_at)
        log_info('[PG] Carga completada en activity-user')
        if args.validate:
            validate(engine, start, end)
        return 0
    finally:
        release_lock()


if __name__ == '__main__':
    sys.exit(main())
