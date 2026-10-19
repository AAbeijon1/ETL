import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
DB_PATH = DB_DIR / "sync_history.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = _get_conn()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sync_run (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                fuente          TEXT    NOT NULL DEFAULT 'sap',
                start_time      TEXT    NOT NULL,
                end_time        TEXT,
                duration_seconds REAL,
                status          TEXT    NOT NULL DEFAULT 'running'
            );

            CREATE TABLE IF NOT EXISTS tablero_run (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                sync_run_id     INTEGER NOT NULL REFERENCES sync_run(id),
                name            TEXT    NOT NULL,
                start_time      TEXT    NOT NULL,
                end_time        TEXT,
                status          TEXT    NOT NULL DEFAULT 'processing'
            );

            CREATE TABLE IF NOT EXISTS query_run (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                tablero_run_id  INTEGER NOT NULL REFERENCES tablero_run(id),
                query_name      TEXT    NOT NULL,
                tabla_name      TEXT,
                total_rows      INTEGER,
                duration_seconds REAL,
                status          TEXT    NOT NULL DEFAULT 'extracting'
            );
        """)
        conn.commit()
    finally:
        conn.close()


def init_metabase_tables():
    conn = _get_conn()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS metabase_dashboard (
                id              INTEGER PRIMARY KEY,
                name            TEXT    NOT NULL,
                collection_id   INTEGER,
                created_at      TEXT,
                updated_at      TEXT
            );

            CREATE TABLE IF NOT EXISTS metabase_card (
                id              INTEGER PRIMARY KEY,
                name            TEXT    NOT NULL,
                collection_id   INTEGER,
                database_id     INTEGER,
                dashboard_count INTEGER DEFAULT 0,
                created_at      TEXT,
                updated_at      TEXT
            );

            CREATE TABLE IF NOT EXISTS metabase_user (
                id              INTEGER PRIMARY KEY,
                email           TEXT    NOT NULL,
                common_name     TEXT,
                is_active       INTEGER DEFAULT 1,
                is_superuser    INTEGER DEFAULT 0,
                last_login      TEXT,
                created_at      TEXT
            );

            CREATE TABLE IF NOT EXISTS metabase_collection (
                id                INTEGER PRIMARY KEY,
                name              TEXT    NOT NULL,
                personal_owner_id INTEGER
            );

            CREATE TABLE IF NOT EXISTS metabase_sync_log (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                sync_at           TEXT    NOT NULL,
                dashboards_count  INTEGER,
                cards_count       INTEGER,
                users_count       INTEGER,
                collections_count INTEGER,
                status            TEXT    NOT NULL DEFAULT 'ok',
                error             TEXT
            );
        """)
        conn.commit()
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_sync_run(start_time: str | None = None, fuente: str = "sap") -> int:
    conn = _get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO sync_run (start_time, fuente, status) VALUES (?, ?, 'running')",
            (start_time or now_iso(), fuente),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def close_sync_run(run_id: int, end_time: str, duration_seconds: float, status: str = "completed"):
    conn = _get_conn()
    try:
        conn.execute(
            "UPDATE sync_run SET end_time=?, duration_seconds=?, status=? WHERE id=?",
            (end_time, duration_seconds, status, run_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_last_open_sync_run() -> dict | None:
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM sync_run WHERE status='running' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def create_tablero_run(sync_run_id: int, name: str, start_time: str | None = None) -> int:
    conn = _get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO tablero_run (sync_run_id, name, start_time, status) VALUES (?, ?, ?, 'processing')",
            (sync_run_id, name, start_time or now_iso()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_open_tablero_run(sync_run_id: int, name: str) -> dict | None:
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM tablero_run WHERE sync_run_id=? AND name=? AND status='processing' ORDER BY id DESC LIMIT 1",
            (sync_run_id, name),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def close_stale_tablero_runs(threshold_iso: str):
    conn = _get_conn()
    try:
        conn.execute(
            "UPDATE tablero_run SET status='interrupted', end_time=? "
            "WHERE status='processing' AND start_time < ?",
            (now_iso(), threshold_iso),
        )
        conn.execute(
            "UPDATE query_run SET status='interrupted' "
            "WHERE status='extracting' AND tablero_run_id IN "
            "(SELECT id FROM tablero_run WHERE status='interrupted')"
        )
        conn.commit()
    finally:
        conn.close()


def close_tablero_run(tablero_id: int, end_time: str, status: str = "completed"):
    conn = _get_conn()
    try:
        conn.execute(
            "UPDATE tablero_run SET end_time=?, status=? WHERE id=?",
            (end_time, status, tablero_id),
        )
        conn.commit()
    finally:
        conn.close()


def create_query_run(tablero_run_id: int, query_name: str, tabla_name: str | None = None) -> int:
    conn = _get_conn()
    try:
        existing = conn.execute(
            "SELECT * FROM query_run WHERE tablero_run_id=? AND query_name=? AND status='extracting' ORDER BY id DESC LIMIT 1",
            (tablero_run_id, query_name),
        ).fetchone()
        if existing:
            return existing["id"]
        cur = conn.execute(
            "INSERT INTO query_run (tablero_run_id, query_name, tabla_name, status) VALUES (?, ?, ?, 'extracting')",
            (tablero_run_id, query_name, tabla_name),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_query_run(query_id: int, total_rows: int | None = None, duration_seconds: float | None = None, tabla_name: str | None = None, status: str = "completed"):
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT tabla_name FROM query_run WHERE id=?", (query_id,)
        )
        existing = cur.fetchone()
        current_tabla = existing["tabla_name"] if existing else None
        final_tabla = tabla_name or current_tabla
        conn.execute(
            "UPDATE query_run SET total_rows=?, duration_seconds=?, tabla_name=?, status=? WHERE id=?",
            (total_rows, duration_seconds, final_tabla, status, query_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_sync_runs(limit: int = 20, fuente: str | None = None) -> list[dict]:
    conn = _get_conn()
    try:
        if fuente:
            rows = conn.execute("""
                SELECT
                    sr.*,
                    (SELECT COUNT(*) FROM tablero_run tr WHERE tr.sync_run_id = sr.id) AS tablero_count,
                    (SELECT COALESCE(SUM(qr.total_rows), 0) FROM tablero_run tr JOIN query_run qr ON qr.tablero_run_id = tr.id WHERE tr.sync_run_id = sr.id) AS total_rows
                FROM sync_run sr
                WHERE sr.fuente = ?
                ORDER BY sr.id DESC
                LIMIT ?
            """, (fuente, limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT
                    sr.*,
                    (SELECT COUNT(*) FROM tablero_run tr WHERE tr.sync_run_id = sr.id) AS tablero_count,
                    (SELECT COALESCE(SUM(qr.total_rows), 0) FROM tablero_run tr JOIN query_run qr ON qr.tablero_run_id = tr.id WHERE tr.sync_run_id = sr.id) AS total_rows
                FROM sync_run sr
                ORDER BY sr.id DESC
                LIMIT ?
            """, (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_sync_run_detail(run_id: int) -> dict | None:
    conn = _get_conn()
    try:
        run = conn.execute("SELECT * FROM sync_run WHERE id=?", (run_id,)).fetchone()
        if not run:
            return None
        result = dict(run)
        tableros = conn.execute(
            "SELECT * FROM tablero_run WHERE sync_run_id=? ORDER BY id", (run_id,)
        ).fetchall()
        result["tableros"] = []
        for t in tableros:
            td = dict(t)
            queries = conn.execute(
                "SELECT * FROM query_run WHERE tablero_run_id=? ORDER BY id",
                (td["id"],),
            ).fetchall()
            td["queries"] = [dict(q) for q in queries]
            result["tableros"].append(td)
        return result
    finally:
        conn.close()


def replace_metabase_dashboards(dashboards: list):
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM metabase_dashboard")
        for d in dashboards:
            conn.execute(
                "INSERT OR REPLACE INTO metabase_dashboard (id, name, collection_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (d.get("id"), d.get("name"), d.get("collection_id"), d.get("created_at"), d.get("updated_at")),
            )
        conn.commit()
    finally:
        conn.close()


def replace_metabase_cards(cards: list):
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM metabase_card")
        for c in cards:
            ds_count = 0
            if "dashboard_count" in c:
                ds_count = c.get("dashboard_count", 0)
            elif "dashboard_id" in c:
                ds_count = 1 if c.get("dashboard_id") else 0
            conn.execute(
                "INSERT OR REPLACE INTO metabase_card (id, name, collection_id, database_id, dashboard_count, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (c.get("id"), c.get("name"), c.get("collection_id"), c.get("database_id"), ds_count, c.get("created_at"), c.get("updated_at")),
            )
        conn.commit()
    finally:
        conn.close()


def replace_metabase_users(users: list):
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM metabase_user")
        for u in users:
            conn.execute(
                "INSERT OR REPLACE INTO metabase_user (id, email, common_name, is_active, is_superuser, last_login, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (u.get("id"), u.get("email", ""), u.get("common_name"), 1 if u.get("is_active") else 0, 1 if u.get("is_superuser") else 0, u.get("last_login"), u.get("created_at")),
            )
        conn.commit()
    finally:
        conn.close()


def replace_metabase_collections(collections: list):
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM metabase_collection")
        for c in collections:
            cid = c.get("id")
            if not isinstance(cid, int):
                continue
            conn.execute(
                "INSERT OR REPLACE INTO metabase_collection (id, name, personal_owner_id) VALUES (?, ?, ?)",
                (cid, c.get("name"), c.get("personal_owner_id")),
            )
        conn.commit()
    finally:
        conn.close()


def log_metabase_sync(result: dict):
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO metabase_sync_log (sync_at, dashboards_count, cards_count, users_count, collections_count, status, error) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (now_iso(), result.get("dashboards", 0), result.get("cards", 0), result.get("users", 0), result.get("collections", 0), "ok" if not result.get("error") else "error", result.get("error")),
        )
        conn.commit()
    finally:
        conn.close()


def get_metabase_dashboards():
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM metabase_dashboard ORDER BY name").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_metabase_cards():
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM metabase_card ORDER BY name").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_metabase_users():
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM metabase_user ORDER BY common_name").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_metabase_collections():
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM metabase_collection ORDER BY name").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_metabase_sync_log(limit: int = 50):
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM metabase_sync_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_metabase_stats():
    conn = _get_conn()
    try:
        dash_count = conn.execute("SELECT COUNT(*) FROM metabase_dashboard").fetchone()[0]
        card_count = conn.execute("SELECT COUNT(*) FROM metabase_card").fetchone()[0]
        user_count = conn.execute("SELECT COUNT(*) FROM metabase_user").fetchone()[0]
        user_active = conn.execute("SELECT COUNT(*) FROM metabase_user WHERE is_active=1").fetchone()[0]
        coll_count = conn.execute("SELECT COUNT(*) FROM metabase_collection").fetchone()[0]
        last_sync = conn.execute("SELECT sync_at FROM metabase_sync_log ORDER BY id DESC LIMIT 1").fetchone()
        return {
            "dashboards": dash_count,
            "cards": card_count,
            "users": user_count,
            "users_active": user_active,
            "collections": coll_count,
            "last_sync": last_sync[0] if last_sync else None,
        }
    finally:
        conn.close()



