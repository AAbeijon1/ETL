import os
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)

_MB_DB_CONNECTION_URI = os.getenv("MB_DB_CONNECTION_URI")
if not _MB_DB_CONNECTION_URI:
    print("[METABASE DB] Falta MB_DB_CONNECTION_URI en monitor/.env")
    _MB_DB_CONNECTION_URI = None


def _get_engine():
    try:
        engine = create_engine(_MB_DB_CONNECTION_URI, connect_args={"connect_timeout": 5})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine
    except Exception as e:
        print(f"[METABASE DB] Error conectando a PostgreSQL: {e}")
        return None


def _query_all(engine, sql):
    if not engine:
        return []
    try:
        with engine.connect() as conn:
            rows = conn.execute(text(sql))
            return [dict(row._mapping) for row in rows]
    except Exception as e:
        print(f"[METABASE DB] Error en query: {e}")
        return None


def fetch_dashboards():
    engine = _get_engine()
    if not engine:
        return None
    return _query_all(engine, """
        SELECT id, name, collection_id,
               created_at::text AS created_at,
               updated_at::text AS updated_at
        FROM report_dashboard
        WHERE archived = false
        ORDER BY name
    """)


def fetch_cards():
    engine = _get_engine()
    if not engine:
        return None
    return _query_all(engine, """
        SELECT id, name, collection_id, database_id,
               CASE WHEN dashboard_id IS NOT NULL THEN 1 ELSE 0 END AS dashboard_count,
               created_at::text AS created_at,
               updated_at::text AS updated_at
        FROM report_card
        WHERE archived = false
        ORDER BY name
    """)


def fetch_users():
    engine = _get_engine()
    if not engine:
        return None
    return _query_all(engine, """
        SELECT id, email,
               COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') AS common_name,
               CASE WHEN is_active THEN 1 ELSE 0 END AS is_active,
               CASE WHEN is_superuser THEN 1 ELSE 0 END AS is_superuser,
               last_login::text AS last_login,
               date_joined::text AS created_at
        FROM core_user
        WHERE is_active = true
        ORDER BY first_name
    """)


def fetch_collections():
    engine = _get_engine()
    if not engine:
        return None
    return _query_all(engine, """
        SELECT id, name, personal_owner_id
        FROM collection
        WHERE archived = false
        ORDER BY name
    """)


def do_sync():
    import database as db

    result = {
        "dashboards": 0, "cards": 0, "users": 0, "collections": 0,
        "error": None
    }

    dashboards = fetch_dashboards()
    if dashboards is None:
        result["error"] = "No se pudo conectar a PostgreSQL de Metabase"
        return result
    result["dashboards"] = len(dashboards)

    cards = fetch_cards()
    if cards is not None:
        result["cards"] = len(cards)

    users = fetch_users()
    if users is not None:
        result["users"] = len(users)

    collections = fetch_collections()
    if collections is not None:
        result["collections"] = len(collections)

    db.replace_metabase_dashboards(dashboards)
    db.replace_metabase_cards(cards)
    db.replace_metabase_users(users)
    db.replace_metabase_collections(collections)
    db.log_metabase_sync(result)

    return result
