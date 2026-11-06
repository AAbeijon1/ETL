import json
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import pandas as pd
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from lib import ad_conn
from lib.etl_pg import psql_insert_copy
from lib.etl_logger import log_info

ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'conf', 'activity_user.env')

USER_FILTER = '(&(objectCategory=person)(objectClass=user)(!(objectClass=computer)))'
COMPUTER_FILTER = '(objectClass=computer)'

USER_ATTRS = [
    'sAMAccountName', 'userPrincipalName', 'displayName', 'mail', 'distinguishedName',
    'objectGUID', 'objectSid', 'userAccountControl', 'accountExpires', 'pwdLastSet',
    'lastLogonTimestamp', 'lastLogon', 'logonCount', 'badPwdCount', 'badPasswordTime',
    'lockoutTime', 'whenCreated', 'whenChanged', 'memberOf', 'department', 'title',
    'company', 'manager', 'description', 'userWorkstations', 'logonHours',
    'servicePrincipalName',
]

COMPUTER_ATTRS = [
    'sAMAccountName', 'dNSHostName', 'distinguishedName', 'objectGUID', 'objectSid',
    'operatingSystem', 'operatingSystemVersion', 'userAccountControl',
    'lastLogonTimestamp', 'lastLogon', 'logonCount', 'whenCreated', 'whenChanged',
    'description',
]

USER_COLUMNS = [
    'object_guid', 'object_sid', 'sam_account_name', 'user_principal_name',
    'display_name', 'mail', 'distinguished_name', 'department', 'title', 'company',
    'manager_dn', 'description', 'enabled', 'user_account_control', 'account_expires',
    'pwd_last_set', 'last_logon_timestamp', 'last_logon_max', 'last_logon_dc',
    'logon_count', 'logon_count_sum', 'bad_pwd_count', 'bad_password_time',
    'lockout_time', 'when_created', 'when_changed', 'member_of_json',
    'user_workstations', 'logon_hours', 'is_service_account', 'activity_signals',
    'extracted_at',
]

COMPUTER_COLUMNS = [
    'object_guid', 'object_sid', 'sam_account_name', 'dns_host_name',
    'operating_system', 'os_version', 'enabled', 'user_account_control',
    'last_logon_timestamp', 'last_logon_max', 'last_logon_dc', 'logon_count',
    'logon_count_sum', 'when_created', 'when_changed', 'description',
    'activity_signals', 'extracted_at',
]

AD_DDL = """
CREATE TABLE IF NOT EXISTS ad_extract_run (
    run_id          serial PRIMARY KEY,
    started_at      timestamptz NOT NULL,
    finished_at     timestamptz,
    dc_source       text,
    base_dn         text,
    range_from      timestamptz NOT NULL,
    range_to        timestamptz NOT NULL,
    users_found     integer,
    users_oct       integer,
    computers_found integer,
    computers_oct   integer,
    status          text,
    error           text
);

ALTER TABLE ad_extract_run ADD COLUMN IF NOT EXISTS status text;
ALTER TABLE ad_extract_run ADD COLUMN IF NOT EXISTS error text;

CREATE TABLE IF NOT EXISTS ad_users_oct2026 (
    object_guid uuid NOT NULL UNIQUE,
    object_sid text,
    sam_account_name text,
    user_principal_name text,
    display_name text,
    mail text,
    distinguished_name text,
    department text,
    title text,
    company text,
    manager_dn text,
    description text,
    enabled boolean,
    user_account_control integer,
    account_expires timestamptz,
    pwd_last_set timestamptz,
    last_logon_timestamp timestamptz,
    last_logon_max timestamptz,
    last_logon_dc text,
    logon_count integer,
    logon_count_sum integer,
    bad_pwd_count integer,
    bad_password_time timestamptz,
    lockout_time timestamptz,
    when_created timestamptz,
    when_changed timestamptz,
    member_of_json text,
    user_workstations text,
    logon_hours text,
    is_service_account boolean,
    activity_signals text[],
    extracted_at timestamptz
);

CREATE TABLE IF NOT EXISTS ad_computers_oct2026 (
    object_guid uuid NOT NULL UNIQUE,
    object_sid text,
    sam_account_name text,
    dns_host_name text,
    operating_system text,
    os_version text,
    enabled boolean,
    user_account_control integer,
    last_logon_timestamp timestamptz,
    last_logon_max timestamptz,
    last_logon_dc text,
    logon_count integer,
    logon_count_sum integer,
    when_created timestamptz,
    when_changed timestamptz,
    description text,
    activity_signals text[],
    extracted_at timestamptz
);

CREATE INDEX IF NOT EXISTS idx_ad_users_oct2026_sam ON ad_users_oct2026 (sam_account_name);
CREATE INDEX IF NOT EXISTS idx_ad_users_oct2026_last ON ad_users_oct2026 (last_logon_max);
CREATE INDEX IF NOT EXISTS idx_ad_computers_oct2026_sam ON ad_computers_oct2026 (sam_account_name);
"""


CONSOLIDATED_DDL = """
DROP TABLE IF EXISTS ad_actividad_oct2026;
CREATE TABLE ad_actividad_oct2026 AS
SELECT 'usuario'::text AS tipo, object_guid, sam_account_name,
       display_name AS nombre, mail, NULL::text AS operating_system,
       department, title, enabled,
       last_logon_timestamp, last_logon_max, last_logon_dc,
       logon_count, logon_count_sum,
       bad_pwd_count, bad_password_time, lockout_time, pwd_last_set,
       when_created, when_changed, activity_signals, extracted_at
FROM ad_users_oct2026
UNION ALL
SELECT 'equipo'::text, object_guid, sam_account_name,
       dns_host_name, NULL::text, operating_system,
       NULL::text, os_version, enabled,
       last_logon_timestamp, last_logon_max, last_logon_dc,
       logon_count, logon_count_sum,
       NULL::integer, NULL::timestamptz, NULL::timestamptz, NULL::timestamptz,
       when_created, when_changed, activity_signals, extracted_at
FROM ad_computers_oct2026;

CREATE INDEX IF NOT EXISTS idx_ad_actividad_oct2026_sam ON ad_actividad_oct2026 (sam_account_name);
"""


def load_pg_config():
    env = dotenv_values(ENV_FILE)
    return {
        'address': env.get('PG_ACT_ADDRESS'),
        'port': env.get('PG_ACT_PORT') or '5432',
        'database': env.get('PG_ACT_DATABASE'),
        'user': env.get('PG_ACT_USER'),
        'password': env.get('PG_ACT_PASSWORD'),
    }


def get_pg_engine():
    cfg = load_pg_config()
    missing = [k for k in ('address', 'database', 'user', 'password') if not cfg.get(k)]
    if missing:
        raise RuntimeError(f"Faltan variables en conf/activity_user.env: {missing}")
    try:
        port = int(cfg['port'])
    except (TypeError, ValueError):
        raise RuntimeError(f"PG_ACT_PORT invalido: {cfg['port']!r}")
    return create_engine(URL.create(
        'postgresql+psycopg2',
        username=cfg['user'],
        password=cfg['password'],
        host=cfg['address'],
        port=port,
        database=cfg['database'],
    ))


def _val(attrs, key):
    value = attrs.get(key)
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _vals(attrs, key):
    value = attrs.get(key)
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


def _dt(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if value <= 0:
            return None
        value = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=value / 10)
    elif isinstance(value, str):
        raw = value.strip()
        try:
            if raw.isdigit():
                value = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=int(raw) / 10)
            elif len(raw) >= 14 and raw[:14].isdigit():
                value = datetime.strptime(raw[:14], '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
            else:
                value = datetime.fromisoformat(raw.replace('Z', '+00:00'))
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    if value.year <= 1601 or value.year >= 9999:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _guid(value):
    if value is None:
        return None
    if isinstance(value, (bytes, bytearray)):
        try:
            return str(uuid.UUID(bytes_le=bytes(value)))
        except Exception:
            return None
    return str(value).strip('{}')


def _text(value):
    if value is None:
        return None
    if isinstance(value, bytes):
        return value.hex()
    return str(value)


def _enabled(uac):
    if uac is None:
        return None
    return not bool(int(uac) & 0x2)


def fetch_directory(cfg, servers, start, end, include_all=False):
    users = {}
    computers = {}
    used_servers = []
    used_base_dn = None
    errors = []

    for host in servers:
        conn = None
        last_error = None
        base_dn = None
        for _attempt in range(2):
            try:
                conn, _server, base_dn = ad_conn.get_connection(host, cfg)
                break
            except Exception as exc:
                last_error = exc
                time.sleep(1)
        if conn is None:
            errors.append(f"{host}: {last_error}")
            log_info(f"[AD] {host} sin conexion: {last_error}")
            continue
        try:
            log_info(f"[AD] Consultando usuarios en {host}")
            for entry in ad_conn.paged_search(conn, base_dn, USER_FILTER, USER_ATTRS, cfg['page_size']):
                attrs = entry.entry_attributes_as_dict
                dn = _text(_val(attrs, 'distinguishedName'))
                if not dn:
                    continue
                rec = users.get(dn)
                if rec is None:
                    uac = _val(attrs, 'userAccountControl')
                    uac = int(uac) if uac is not None else None
                    rec = {
                        'object_guid': _guid(_val(attrs, 'objectGUID')),
                        'object_sid': _text(_val(attrs, 'objectSid')),
                        'sam_account_name': _text(_val(attrs, 'sAMAccountName')),
                        'user_principal_name': _text(_val(attrs, 'userPrincipalName')),
                        'display_name': _text(_val(attrs, 'displayName')),
                        'mail': _text(_val(attrs, 'mail')),
                        'distinguished_name': dn,
                        'department': _text(_val(attrs, 'department')),
                        'title': _text(_val(attrs, 'title')),
                        'company': _text(_val(attrs, 'company')),
                        'manager_dn': _text(_val(attrs, 'manager')),
                        'description': _text(_val(attrs, 'description')),
                        'enabled': _enabled(uac),
                        'user_account_control': uac,
                        'account_expires': _dt(_val(attrs, 'accountExpires')),
                        'pwd_last_set': _dt(_val(attrs, 'pwdLastSet')),
                        'last_logon_timestamp': _dt(_val(attrs, 'lastLogonTimestamp')),
                        'last_logon_max': None,
                        'last_logon_dc': None,
                        'logon_count': 0,
                        'logon_count_sum': 0,
                        'bad_pwd_count': int(_val(attrs, 'badPwdCount') or 0),
                        'bad_password_time': _dt(_val(attrs, 'badPasswordTime')),
                        'lockout_time': _dt(_val(attrs, 'lockoutTime')),
                        'when_created': _dt(_val(attrs, 'whenCreated')),
                        'when_changed': _dt(_val(attrs, 'whenChanged')),
                        'member_of_json': json.dumps(_vals(attrs, 'memberOf')),
                        'user_workstations': _text(_val(attrs, 'userWorkstations')),
                        'logon_hours': _text(_val(attrs, 'logonHours')),
                        'is_service_account': bool(_val(attrs, 'servicePrincipalName')),
                        'activity_signals': [],
                        'extracted_at': None,
                    }
                    rec['_flags'] = {}
                    users[dn] = rec
                last_logon = _dt(_val(attrs, 'lastLogon'))
                if last_logon and (rec['last_logon_max'] is None or last_logon > rec['last_logon_max']):
                    rec['last_logon_max'] = last_logon
                    rec['last_logon_dc'] = host
                logon_count = int(_val(attrs, 'logonCount') or 0)
                rec['logon_count'] = max(rec['logon_count'], logon_count)
                rec['logon_count_sum'] += logon_count
                bad_count = int(_val(attrs, 'badPwdCount') or 0)
                rec['bad_pwd_count'] = max(rec['bad_pwd_count'] or 0, bad_count)
                for key, attr, flag in (
                    ('bad_password_time', 'badPasswordTime', 'bad_pwd_oct'),
                    ('lockout_time', 'lockoutTime', 'lockout_oct'),
                    ('pwd_last_set', 'pwdLastSet', 'pwd_change_oct'),
                    ('when_changed', 'whenChanged', 'changed_oct'),
                    ('last_logon_timestamp', 'lastLogonTimestamp', 'last_logon_ts_oct'),
                ):
                    value = _dt(_val(attrs, attr))
                    if value and (rec[key] is None or value > rec[key]):
                        rec[key] = value
                    if value and start <= value < end:
                        rec['_flags'][flag] = True
                if last_logon and start <= last_logon < end:
                    rec['_flags']['last_logon_oct'] = True

            log_info(f"[AD] Consultando equipos en {host}")
            for entry in ad_conn.paged_search(conn, base_dn, COMPUTER_FILTER, COMPUTER_ATTRS, cfg['page_size']):
                attrs = entry.entry_attributes_as_dict
                dn = _text(_val(attrs, 'distinguishedName'))
                if not dn:
                    continue
                rec = computers.get(dn)
                if rec is None:
                    uac = _val(attrs, 'userAccountControl')
                    uac = int(uac) if uac is not None else None
                    rec = {
                        'object_guid': _guid(_val(attrs, 'objectGUID')),
                        'object_sid': _text(_val(attrs, 'objectSid')),
                        'sam_account_name': _text(_val(attrs, 'sAMAccountName')),
                        'dns_host_name': _text(_val(attrs, 'dNSHostName')),
                        'operating_system': _text(_val(attrs, 'operatingSystem')),
                        'os_version': _text(_val(attrs, 'operatingSystemVersion')),
                        'enabled': _enabled(uac),
                        'user_account_control': uac,
                        'last_logon_timestamp': _dt(_val(attrs, 'lastLogonTimestamp')),
                        'last_logon_max': None,
                        'last_logon_dc': None,
                        'logon_count': 0,
                        'logon_count_sum': 0,
                        'when_created': _dt(_val(attrs, 'whenCreated')),
                        'when_changed': _dt(_val(attrs, 'whenChanged')),
                        'description': _text(_val(attrs, 'description')),
                        'activity_signals': [],
                        'extracted_at': None,
                    }
                    rec['_flags'] = {}
                    computers[dn] = rec
                last_logon = _dt(_val(attrs, 'lastLogon'))
                if last_logon and (rec['last_logon_max'] is None or last_logon > rec['last_logon_max']):
                    rec['last_logon_max'] = last_logon
                    rec['last_logon_dc'] = host
                logon_count = int(_val(attrs, 'logonCount') or 0)
                rec['logon_count'] = max(rec['logon_count'], logon_count)
                rec['logon_count_sum'] += logon_count
                value = _dt(_val(attrs, 'lastLogonTimestamp'))
                if value and (rec['last_logon_timestamp'] is None or value > rec['last_logon_timestamp']):
                    rec['last_logon_timestamp'] = value
                if value and start <= value < end:
                    rec['_flags']['last_logon_ts_oct'] = True
                value = _dt(_val(attrs, 'whenChanged'))
                if value and (rec['when_changed'] is None or value > rec['when_changed']):
                    rec['when_changed'] = value
                if value and start <= value < end:
                    rec['_flags']['changed_oct'] = True
                if last_logon and start <= last_logon < end:
                    rec['_flags']['last_logon_oct'] = True

            used_servers.append(host)
            used_base_dn = base_dn
        except Exception as exc:
            errors.append(f"{host}: {exc}")
            log_info(f"[AD] Error consultando {host}: {exc}")
        finally:
            try:
                conn.unbind()
            except Exception:
                pass

    if not used_servers:
        raise RuntimeError('No se pudo consultar ningun DC: ' + '; '.join(errors))

    extracted_at = datetime.now(timezone.utc)
    user_rows = []
    seen_users = set()
    for rec in users.values():
        rec['activity_signals'] = [k for k, v in rec['_flags'].items() if v]
        if not rec.get('object_guid') or rec['object_guid'] in seen_users:
            continue
        if include_all or rec['activity_signals']:
            rec['extracted_at'] = extracted_at
            seen_users.add(rec['object_guid'])
            user_rows.append(rec)

    computer_rows = []
    seen_computers = set()
    for rec in computers.values():
        rec['activity_signals'] = [k for k, v in rec['_flags'].items() if v]
        if not rec.get('object_guid') or rec['object_guid'] in seen_computers:
            continue
        if include_all or rec['activity_signals']:
            rec['extracted_at'] = extracted_at
            seen_computers.add(rec['object_guid'])
            computer_rows.append(rec)

    df_users = pd.DataFrame(user_rows, columns=USER_COLUMNS)
    df_computers = pd.DataFrame(computer_rows, columns=COMPUTER_COLUMNS)
    if not df_users.empty:
        df_users['activity_signals'] = df_users['activity_signals'].apply(
            lambda s: '{' + ','.join(s) + '}' if s else '{}'
        )
    if not df_computers.empty:
        df_computers['activity_signals'] = df_computers['activity_signals'].apply(
            lambda s: '{' + ','.join(s) + '}' if s else '{}'
        )

    stats = {
        'users_found': len(users),
        'users_oct': len(df_users),
        'computers_found': len(computers),
        'computers_oct': len(df_computers),
        'servers': used_servers,
        'errors': errors,
        'base_dn': used_base_dn,
    }
    return df_users, df_computers, stats


def _run_insert(conn, started_at, stats, start, end, status, error):
    conn.execute(text("""
        INSERT INTO ad_extract_run (started_at, finished_at, dc_source, base_dn,
            range_from, range_to, users_found, users_oct, computers_found,
            computers_oct, status, error)
        VALUES (:started_at, :finished_at, :dc_source, :base_dn, :range_from,
            :range_to, :users_found, :users_oct, :computers_found,
            :computers_oct, :status, :error)
    """), {
        'started_at': started_at,
        'finished_at': datetime.now(timezone.utc),
        'dc_source': ','.join(stats.get('servers') or []),
        'base_dn': stats.get('base_dn'),
        'range_from': start,
        'range_to': end,
        'users_found': stats.get('users_found'),
        'users_oct': stats.get('users_oct'),
        'computers_found': stats.get('computers_found'),
        'computers_oct': stats.get('computers_oct'),
        'status': status,
        'error': error,
    })


def load_to_pg(df_users, df_computers, stats, start, end, started_at):
    engine = get_pg_engine()
    status = 'partial' if stats.get('errors') else 'ok'
    try:
        with engine.begin() as conn:
            conn.execute(text('DROP TABLE IF EXISTS ad_users_oct2026, ad_computers_oct2026'))
            for statement in [s.strip() for s in AD_DDL.split(';') if s.strip()]:
                conn.execute(text(statement))
            if not df_users.empty:
                df_users.to_sql('ad_users_oct2026', con=conn, if_exists='append',
                                index=False, method=psql_insert_copy, chunksize=1000)
            if not df_computers.empty:
                df_computers.to_sql('ad_computers_oct2026', con=conn, if_exists='append',
                                    index=False, method=psql_insert_copy, chunksize=1000)
            for statement in [s.strip() for s in CONSOLIDATED_DDL.split(';') if s.strip()]:
                conn.execute(text(statement))
            _run_insert(conn, started_at, stats, start, end, status, '; '.join(stats.get('errors') or []) or None)
    except Exception as exc:
        try:
            with engine.begin() as conn:
                for statement in [s.strip() for s in AD_DDL.split(';') if s.strip()]:
                    try:
                        conn.execute(text(statement))
                    except Exception:
                        pass
                try:
                    _run_insert(conn, started_at, stats, start, end, 'error', str(exc)[:2000])
                except Exception:
                    pass
        except Exception:
            pass
        raise
    return engine
