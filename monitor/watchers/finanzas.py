import re
from .base import BaseWatcher

TABLA_PATTERN = re.compile("Tabla\\s+['\u2018\u2019]([^'\"]+?)['\u2019\u2018]")
OK_REGISTROS = re.compile(r"^(\d+)\s+registros?\s+\(([\d.]+)s\)")


class FinanzasWatcher(BaseWatcher):
    FUENTE = "finanzas"

    PATTERNS = {
        "HOJA": re.compile(r"\*\s*Hoja:\s*(.+?)\s*->\s*(.+)"),
        "TABLA": TABLA_PATTERN,
        "OK": re.compile(r"^-\s+OK\s+(.*)"),
    }

    OK_PARSE = OK_REGISTROS

    PIPELINE = {
        "label": "FINANZAS",
        "nodes": [
            {"key": "espera", "label": "ESPERA / INICIO"},
            {"key": "finanzas", "label": "FINANZAS"},
            {"key": "pg", "label": "PG"},
        ],
        "states": {
            "ESPERANDO":          {"node": "espera",  "pct": "0%",   "cls": "pill--esperando"},
            "INICIO":             {"node": "espera",  "pct": "0%",   "cls": "pill--inicio"},
            "EXTRAYENDO_SHEET":   {"node": "finanzas","pct": "50%",  "cls": "pill--extrayendo_finanzas"},
            "PREPARANDO_TABLA":   {"node": "pg",      "pct": "100%", "cls": "pill--preparando"},
            "CARGANDO_PG":        {"node": "pg",      "pct": "100%", "cls": "pill--cargando_pg"},
            "FIN_EXITO":          {"node": None,      "pct": "0%",   "cls": "pill--fin_exito"},
            "ERROR":              {"node": None,      "pct": "50%",  "cls": "pill--error"},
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

        m = self._patterns["HOJA"].search(line)
        if m:
            sheet_name = m.group(1).strip()
            table_name = m.group(2).strip()
            emit(self._build_event(
                state["tablero"], "EXTRAYENDO_SHEET",
                query=sheet_name, tabla=table_name,
                detalle=f"{sheet_name} -> {table_name}",
            ))
            return state

        m = self._patterns["TABLA"].search(line)
        if m:
            table_name = m.group(1).strip()
            emit(self._build_event(
                state["tablero"], "PREPARANDO_TABLA",
                tabla=table_name, detalle=line.strip(),
            ))
            return state

        m = self._patterns["OK"].search(line)
        if m:
            d = m.group(1).strip()
            extra = {"detalle": f"OK {d}"}
            pm = OK_REGISTROS.match(d)
            if pm:
                extra["total_rows"] = int(pm.group(1))
                extra["duration_seconds"] = float(pm.group(2))
            emit(self._build_event(state["tablero"], "CARGANDO_PG", **extra))
            return state

        return state


if __name__ == "__main__":
    FinanzasWatcher.main()
