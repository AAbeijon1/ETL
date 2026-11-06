import os
from dotenv import dotenv_values
import ldap3

ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'conf', 'ad.env')


def load_ad_config():
    env = dotenv_values(ENV_FILE)
    servers = [s.strip() for s in (env.get('AD_SERVERS') or '').split(',') if s.strip()]
    return {
        'servers': servers,
        'port': int(env.get('AD_PORT') or 636),
        'use_ssl': (env.get('AD_USE_SSL') or 'true').lower() == 'true',
        'start_tls': (env.get('AD_START_TLS') or 'false').lower() == 'true',
        'base_dn': env.get('AD_BASE_DN') or '',
        'bind_dn': env.get('AD_BIND_DN') or '',
        'bind_password': env.get('AD_BIND_PASSWORD') or '',
        'page_size': int(env.get('AD_PAGE_SIZE') or 1000),
        'timeout': int(env.get('AD_TIMEOUT') or 15),
    }


def get_connection(host, cfg=None):
    cfg = cfg or load_ad_config()
    server = ldap3.Server(
        host,
        port=cfg['port'],
        use_ssl=cfg['use_ssl'],
        get_info=ldap3.ALL,
        connect_timeout=cfg['timeout'],
    )
    conn = ldap3.Connection(
        server,
        user=cfg['bind_dn'],
        password=cfg['bind_password'],
        authentication=ldap3.SIMPLE,
        receive_timeout=cfg['timeout'],
    )
    try:
        if cfg['start_tls'] and not cfg['use_ssl']:
            conn.start_tls()
        if not conn.bind():
            raise RuntimeError(f"Bind LDAP fallido en {host}: {conn.result.get('description')} {conn.result.get('message')}")
        if cfg['base_dn']:
            base_dn = cfg['base_dn']
        else:
            info = server.info
            base_dn = (info.other.get('defaultNamingContext') or [None])[0] if info else None
            if not base_dn:
                raise RuntimeError(f"No se pudo determinar defaultNamingContext en {host}")
    except Exception:
        try:
            conn.unbind()
        except Exception:
            pass
        raise
    return conn, server, base_dn


def paged_search(conn, base_dn, search_filter, attributes, page_size=1000):
    results = []
    cookie = None
    while True:
        conn.search(
            base_dn,
            search_filter,
            attributes=attributes,
            paged_size=page_size,
            paged_cookie=cookie,
        )
        if conn.result.get('description') != 'success':
            raise RuntimeError(f"Error LDAP: {conn.result}")
        results.extend(list(conn.entries))
        cookie = conn.result.get('controls', {}).get('1.2.840.113556.1.4.319', {}).get('value', {}).get('cookie')
        if not cookie:
            break
    return results


def count_objects(conn, base_dn, search_filter, page_size=1000):
    total = 0
    cookie = None
    while True:
        conn.search(base_dn, search_filter, attributes=['distinguishedName'], paged_size=page_size, paged_cookie=cookie)
        if conn.result.get('description') != 'success':
            raise RuntimeError(f"Error LDAP en conteo: {conn.result}")
        total += len(conn.entries)
        cookie = conn.result.get('controls', {}).get('1.2.840.113556.1.4.319', {}).get('value', {}).get('cookie')
        if not cookie:
            break
    return total
