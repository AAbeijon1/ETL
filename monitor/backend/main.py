import json
import re
import os
import asyncio
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import database as db
import metabase_sync


class ETLStatusPayload(BaseModel):
    tablero: str | None = None
    estado: str = Field(min_length=1)
    timestamp: str = Field(min_length=1)
    fuente: str = Field(default="sap", min_length=1)
    query: str | None = None
    tabla: str | None = None
    detalle: str | None = None
    total_rows: int | None = None
    duration_seconds: float | None = None
    marca: str | None = None


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []
        self._recent: list[str] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        for msg in self._recent:
            try:
                await ws.send_text(msg)
            except Exception:
                break
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.remove(ws)

    async def broadcast(self, data: str) -> None:
        self._recent.append(data)
        if len(self._recent) > 200:
            self._recent = self._recent[-200:]
        stale: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(data)
            except Exception as e:
                print(f"[WS] Stale connection removed: {e}")
                stale.append(ws)
        for ws in stale:
            self._connections.remove(ws)
        if self._connections:
            print(f"[WS] Broadcast to {len(self._connections)} client(s)")


manager = ConnectionManager()

current_sync_run_id: int | None = None
current_tablero_run_id: int | None = None
current_query_run_id: int | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    db.init_metabase_tables()
    orphan = db.get_last_open_sync_run()
    if orphan:
        db.close_sync_run(orphan["id"], db.now_iso(), 0, "interrupted")
        print(f"[DB] sync_run huérfano #{orphan['id']} cerrado")
    db.close_stale_tablero_runs(db.now_iso())
    print("[DB] tablero_run/query_run huérfanos (processing/extracting) cerrados")

    heartbeat_running = True
    metabase_running = True

    async def heartbeat():
        while heartbeat_running:
            await asyncio.sleep(10)
            msg = json.dumps({"tipo": "heartbeat", "timestamp": db.now_iso()})
            await manager.broadcast(msg)

    async def metabase_poll():
        sync_interval = int(os.getenv("METABASE_SYNC_INTERVAL", "300"))
        print(f"[METABASE] Polling cada {sync_interval}s")
        await asyncio.sleep(5)
        try:
            print("[METABASE] Sincronizando datos...")
            result = await asyncio.to_thread(metabase_sync.do_sync)
            msg = json.dumps({"tipo": "metabase_sync", **result})
            await manager.broadcast(msg)
            print(f"[METABASE] Sync OK: {result.get('dashboards', 0)} dashboards, {result.get('users', 0)} usuarios")
        except Exception as e:
            print(f"[METABASE] Error en sync inicial: {e}")
        while metabase_running:
            await asyncio.sleep(sync_interval)
            try:
                result = await asyncio.to_thread(metabase_sync.do_sync)
                msg = json.dumps({"tipo": "metabase_sync", **result})
                await manager.broadcast(msg)
            except Exception as e:
                print(f"[METABASE] Error en sync: {e}")

    task_heartbeat = asyncio.create_task(heartbeat())
    task_metabase = asyncio.create_task(metabase_poll())
    print("ETL Monitor backend started on http://0.0.0.0:8002")
    yield
    heartbeat_running = False
    metabase_running = False
    task_heartbeat.cancel()
    task_metabase.cancel()
    print("Shutting down ETL Monitor backend")


app = FastAPI(lifespan=lifespan)


@app.post("/webhook/etl-status")
async def receive_etl_status(payload: ETLStatusPayload):
    global current_sync_run_id, current_tablero_run_id, current_query_run_id

    msg = payload.model_dump_json(exclude_none=True)
    print(f"[POST] [{payload.fuente}] {payload.estado} | {payload.tablero}")

    if payload.estado == "SYNC_START":
        current_sync_run_id = db.create_sync_run(payload.timestamp, payload.fuente)
        current_tablero_run_id = None
        current_query_run_id = None
        print(f"[DB] sync_run #{current_sync_run_id} — {payload.fuente}")

    elif payload.estado == "INICIO":
        if current_sync_run_id is None:
            current_sync_run_id = db.create_sync_run(payload.timestamp, payload.fuente)
        existing = db.get_open_tablero_run(current_sync_run_id, payload.tablero)
        if existing is not None:
            current_tablero_run_id = existing["id"]
        else:
            current_tablero_run_id = db.create_tablero_run(
                current_sync_run_id, payload.tablero, payload.timestamp
            )
        current_query_run_id = None

    elif payload.estado in ("EXTRAYENDO_SAP", "EXTRAYENDO_SQLSERVER"):
        if current_tablero_run_id is not None and payload.query:
            current_query_run_id = db.create_query_run(
                current_tablero_run_id, payload.query, payload.tabla
            )

    elif payload.estado == "CARGANDO_PG":
        if current_query_run_id is not None:
            db.update_query_run(
                current_query_run_id,
                total_rows=payload.total_rows,
                duration_seconds=payload.duration_seconds,
                tabla_name=payload.tabla,
            )

    elif payload.estado == "FIN_EXITO":
        if current_tablero_run_id is not None:
            db.close_tablero_run(current_tablero_run_id, payload.timestamp)
            current_tablero_run_id = None
            current_query_run_id = None

    elif payload.estado == "SYNC_END":
        if current_sync_run_id is not None:
            dur = payload.duration_seconds
            if dur is None and payload.detalle:
                m = re.search(r"Duracion:\s*(\d+)m\s*(\d+)s", payload.detalle)
                if m:
                    dur = int(m.group(1)) * 60 + int(m.group(2))
            db.close_sync_run(current_sync_run_id, payload.timestamp, dur or 0)
            current_sync_run_id = None
            current_tablero_run_id = None
            current_query_run_id = None

    elif payload.estado == "ERROR":
        if current_tablero_run_id is not None:
            db.close_tablero_run(current_tablero_run_id, payload.timestamp, "error")
            current_tablero_run_id = None
            current_query_run_id = None

    await manager.broadcast(msg)
    return {"ok": True, "received": payload.model_dump(exclude_none=True)}


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "ws_connections": len(manager._connections),
        "timestamp": db.now_iso(),
    }


@app.get("/api/history")
async def get_history(limit: int = 20, fuente: str | None = None):
    runs = db.get_sync_runs(limit, fuente)
    return runs


@app.get("/api/history/{run_id}")
async def get_history_detail(run_id: int):
    detail = db.get_sync_run_detail(run_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Sync run not found")
    return detail


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    print(f"[WS] Client connected ({len(manager._connections)} total)")
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
        print(f"[WS] Client disconnected ({len(manager._connections)} remaining)")


@app.get("/api/metabase/stats")
async def metabase_stats():
    stats = db.get_metabase_stats()
    if stats["dashboards"] == 0 and stats["users"] == 0:
        try:
            result = await asyncio.to_thread(metabase_sync.do_sync)
            stats = db.get_metabase_stats()
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Metabase sync failed: {e}")
    return stats


@app.get("/api/metabase/dashboards")
async def metabase_dashboards():
    return db.get_metabase_dashboards()


@app.get("/api/metabase/cards")
async def metabase_cards():
    return db.get_metabase_cards()


@app.get("/api/metabase/users")
async def metabase_users():
    return db.get_metabase_users()


@app.get("/api/metabase/collections")
async def metabase_collections():
    return db.get_metabase_collections()


@app.get("/api/metabase/sync-log")
async def metabase_sync_log(limit: int = Query(default=50, le=200)):
    return db.get_metabase_sync_log(limit)


@app.post("/api/metabase/sync")
async def metabase_sync_manual():
    try:
        result = await asyncio.to_thread(metabase_sync.do_sync)
        msg = json.dumps({"tipo": "metabase_sync", **result})
        await manager.broadcast(msg)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
    print(f"[STATIC] Serving frontend from {FRONTEND_DIR}")
