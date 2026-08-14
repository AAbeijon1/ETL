import re
from .base import BaseWatcher


class StockmotosWatcher(BaseWatcher):
    FUENTE = "stockmotos"

    PATTERNS = {
        "SYNC_INICIO_STOCK": re.compile(r">>> INICIO stockmotos"),
        "SYNC_FIN_STOCK": re.compile(r">>> FIN stockmotos\s*\(([\d.]+)s\)"),
        "QUERY": re.compile(r"Query SAP:\s*(.*)"),
        "FOLDER": re.compile(r"Folder Drive:\s*(.*)"),
        "TOTAL": re.compile(r"Total combinado:\s*([\d,]+)\s+filas"),
        "DRIVE_OK": re.compile(r"\[DRIVE JSON EXPORT\] OK:\s*(.*?)\s*-\s*([\d,]+)\s+filas"),
        "LESA": re.compile(r"(\w+)\.{3}\s*\(([\d,]+)\s+filas\)"),
        "SKIP": re.compile(r"\[SKIP\]\s*(.*)"),
    }

    PIPELINE = {
        "label": "STOCK MOTOS",
        "nodes": [
            {"key": "espera", "label": "ESPERA / INICIO"},
            {"key": "sap", "label": "SAP"},
            {"key": "drive", "label": "DRIVE"},
        ],
        "states": {
            "ESPERANDO":          {"node": "espera", "pct": "0%",   "cls": "pill--esperando"},
            "INICIO":             {"node": "espera", "pct": "0%",   "cls": "pill--inicio"},
            "EXTRAYENDO_SAP":     {"node": "sap",    "pct": "50%",  "cls": "pill--extrayendo_sap"},
            "PREPARANDO_TABLA":   {"node": "drive",  "pct": "100%", "cls": "pill--preparando"},
            "CARGANDO_PG":        {"node": "drive",  "pct": "100%", "cls": "pill--cargando_pg"},
            "FIN_EXITO":          {"node": None,     "pct": "0%",   "cls": "pill--fin_exito"},
            "ERROR":              {"node": None,     "pct": "50%",  "cls": "pill--error"},
        },
    }

    def _process_line_core(self, line: str, state: dict, emit) -> dict:
        m = self._patterns["SYNC_INICIO_STOCK"].search(line)
        if m:
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            state["tablero"] = None
            emit(self._build_event("", "SYNC_START", detalle="Ciclo iniciado: stockmotos"))
            return state

        m = self._patterns["SYNC_FIN_STOCK"].search(line)
        if m:
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            total_sec = float(m.group(1))
            emit(self._build_event("", "SYNC_END", detalle=line.strip(), duration_seconds=total_sec))
            return {"tablero": None}

        m = self._patterns["FIN"].search(line)
        if m:
            if state.get("tablero"):
                emit(self._build_event(state["tablero"], "FIN_EXITO"))
            return {"tablero": None}

        if not state.get("tablero"):
            m = self._patterns["INICIO"].search(line)
            if m:
                new_tablero = m.group(1)
                state["tablero"] = new_tablero
                emit(self._build_event(new_tablero, "INICIO", detalle=f">>> Iniciando tablero: {new_tablero}"))
                return state

            m = self._patterns["QUERY"].search(line)
            if m:
                q = m.group(1).strip()
                state["tablero"] = "stockmotos"
                emit(self._build_event(state["tablero"], "INICIO", detalle=f"Iniciando: {q}"))
                emit(self._build_event(state["tablero"], "EXTRAYENDO_SAP", query=q, detalle=q))
                return state
            return state

        m = self._patterns["QUERY"].search(line)
        if m:
            q = m.group(1).strip()
            emit(self._build_event(state["tablero"], "EXTRAYENDO_SAP", query=q, detalle=q))
            return state

        m = self._patterns["DRIVE_OK"].search(line)
        if m:
            filename = m.group(1).strip()
            total_rows = int(m.group(2).replace(",", ""))
            emit(self._build_event(state["tablero"], "CARGANDO_PG",
                                   total_rows=total_rows, tabla=filename,
                                   detalle=line.strip()))
            return state

        m = self._patterns["TOTAL"].search(line)
        if m:
            total_rows = int(m.group(1).replace(",", ""))
            emit(self._build_event(state["tablero"], "PREPARANDO_TABLA",
                                   detalle=f"Total: {total_rows} filas"))
            return state

        m = self._patterns["LESA"].search(line)
        if m:
            emit(self._build_event(state["tablero"], "PROCESANDO_DETALLE",
                                   detalle=f"{m.group(1)}: {m.group(2)} filas"))
            return state

        m = self._patterns["SKIP"].search(line)
        if m:
            emit(self._build_event(state["tablero"], "PROCESANDO_DETALLE",
                                   detalle=f"SKIP: {m.group(1).strip()}"))
            return state

        stripped = line.strip()
        if stripped.startswith(">>> FIN") or stripped.startswith(">>> INICIO"):
            return state

        return state


if __name__ == "__main__":
    StockmotosWatcher.main()
