import re
from .base import BaseWatcher


class GsheetExportBaseWatcher(BaseWatcher):
    PATTERNS = {
        "QUERY": re.compile(r"\*\s*\[EXPORT GSHEET\]\s*Procesando:\s*(.*)"),
        "OK_GSHEET": re.compile(r"\[GSHEET EXPORT\] OK:.*?actualizado con ([\d,]+) filas"),
        "OK_EXPORT": re.compile(r"\[EXPORT GSHEET\] OK:.*?-\s*([\d,]+)\s*filas"),
        "ERROR_LINE": re.compile(r"-\s*\[ERROR\]\s*(.*)"),
        "ROWS": re.compile(r"-\s*(\w+)\.{3}\s*([\d,]+)\s*filas"),
    }

    PIPELINE = {
        "label": "",
        "nodes": [
            {"key": "espera", "label": "ESPERA / INICIO"},
            {"key": "gsheet", "label": "GSHEET"},
            {"key": "pg", "label": "PG"},
        ],
        "states": {
            "ESPERANDO":         {"node": "espera", "pct": "0%",   "cls": "pill--esperando"},
            "INICIO":            {"node": "espera", "pct": "0%",   "cls": "pill--inicio"},
            "EXTRAYENDO_SHEET":  {"node": "gsheet", "pct": "50%",  "cls": "pill--extrayendo_sheet"},
            "PREPARANDO_TABLA":  {"node": "pg",     "pct": "100%", "cls": "pill--preparando"},
            "CARGANDO_PG":       {"node": "pg",     "pct": "100%", "cls": "pill--cargando_pg"},
            "FIN_EXITO":         {"node": None,     "pct": "0%",   "cls": "pill--fin_exito"},
            "ERROR":             {"node": None,     "pct": "50%",  "cls": "pill--error"},
        },
    }

    def _process_line_core(self, line: str, state: dict, emit) -> dict:
        m = self._patterns["SYNC_INICIO"].search(line)
        if m:
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            state["tablero"] = None
            emit(self._build_event("", "SYNC_START", detalle=f"Ciclo iniciado: {m.group(1).strip()}"))
            return state

        m = self._patterns["SYNC_FIN"].search(line)
        if m:
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            duration_min = int(m.group(1))
            duration_sec = int(m.group(2))
            total_sec = duration_min * 60 + duration_sec
            emit(self._build_event("", "SYNC_END", detalle=line.strip(), duration_seconds=total_sec))
            return {"tablero": None}

        m = self._patterns["FIN"].search(line)
        if m:
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            return {"tablero": None}

        m = self._patterns["INICIO"].search(line)
        if m:
            new_tablero = m.group(1)
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            state["tablero"] = new_tablero
            emit(self._build_event(new_tablero, "INICIO", detalle=f">>> Iniciando tablero: {new_tablero}"))
            return state

        if not state.get("tablero"):
            return state

        m = self._patterns["QUERY"].search(line)
        if m:
            q = m.group(1).strip()
            emit(self._build_event(state["tablero"], "EXTRAYENDO_SHEET", query=q, detalle=q))
            return state

        m = self._patterns["ERROR_LINE"].search(line)
        if m:
            emit(self._build_event(state["tablero"], "ERROR", detalle=m.group(1).strip()))
            return state

        m = self._patterns["OK_GSHEET"].search(line)
        if m:
            total_rows = int(m.group(1).replace(",", ""))
            emit(self._build_event(state["tablero"], "CARGANDO_PG", total_rows=total_rows, detalle=line.strip()))
            return state

        m = self._patterns["OK_EXPORT"].search(line)
        if m:
            total_rows = int(m.group(1).replace(",", ""))
            emit(self._build_event(state["tablero"], "CARGANDO_PG", total_rows=total_rows, detalle=line.strip()))
            return state

        m = self._patterns["ROWS"].search(line)
        if m:
            emit(self._build_event(state["tablero"], "PROCESANDO_DETALLE",
                                   detalle=f"{m.group(1)}: {m.group(2)} filas"))
            return state

        return state


class CrediticiosWatcher(GsheetExportBaseWatcher):
    FUENTE = "crediticios"
    PIPELINE = {**GsheetExportBaseWatcher.PIPELINE, "label": "CREDITICIOS"}


class GestionComprasWatcher(GsheetExportBaseWatcher):
    FUENTE = "gestioncompras"
    PIPELINE = {**GsheetExportBaseWatcher.PIPELINE, "label": "GESTION COMPRAS"}


class TransportePlantaWatcher(GsheetExportBaseWatcher):
    FUENTE = "transporteplanta"
    PIPELINE = {**GsheetExportBaseWatcher.PIPELINE, "label": "TRANSPORTE PLANTA"}

