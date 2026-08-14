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
