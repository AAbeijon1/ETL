import re
from .base import BaseWatcher, OK_UNIFIED, parse_duration

TABLA_PATTERN = re.compile("Tabla\\s+['\u2018\u2019]([^'\"]+?)['\u2019\u2018]")


class _NuevoSapBase(BaseWatcher):
    PATTERNS = {
        "SAP_QUERY": re.compile(r"\*\s*Procesando query:\s*(.*?)\s*\[FUENTE:\s*(\w+)\s*\]"),
        "OK": re.compile(r"^-\s+OK\s+(.*)"),
        "TABLA": TABLA_PATTERN,
        "DETALLE": re.compile(r"^-\s+(.*)"),
    }

    PIPELINE = {
        "label": "",
        "nodes": [
            {"key": "espera", "label": "ESPERA / INICIO"},
            {"key": "sap", "label": "SAP"},
            {"key": "pg", "label": "PG"},
        ],
        "states": {
            "ESPERANDO":          {"node": "espera", "pct": "0%",   "cls": "pill--esperando"},
            "INICIO":             {"node": "espera", "pct": "0%",   "cls": "pill--inicio"},
            "EXTRAYENDO_SAP":     {"node": "sap",    "pct": "50%",  "cls": "pill--extrayendo_sap"},
            "PROCESANDO_DETALLE": {"node": "pg",     "pct": "100%", "cls": "pill--procesando"},
            "CARGANDO_PG":        {"node": "pg",     "pct": "100%", "cls": "pill--cargando_pg"},
            "FIN_EXITO":          {"node": None,     "pct": "0%",   "cls": "pill--fin_exito"},
            "ERROR":              {"node": None,     "pct": "50%",  "cls": "pill--error"},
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

        m = self._patterns["SAP_QUERY"].search(line)
        if m:
            q = m.group(1).strip()
            emit(self._build_event(state["tablero"], "EXTRAYENDO_SAP", query=q, detalle=q))
            return state

        m = self._patterns["TABLA_MAP"].search(line)
        if m:
            query_name = m.group(1).strip()
            table_name = m.group(2).strip()
            emit(self._build_event(state["tablero"], "EXTRAYENDO_SAP",
                                   query=query_name, tabla=table_name,
                                   detalle=f"{query_name} → {table_name}"))
            return state

        m = self._patterns["OK"].search(line)
        if m:
            d = m.group(1).strip()
            extra = {"detalle": f"OK {d}"}
            pm = OK_UNIFIED.match(d)
            if pm:
                extra["total_rows"] = int(pm.group(2).replace(",", ""))
                extra["duration_seconds"] = parse_duration(pm.group(3))
                extra["tabla"] = pm.group(1).strip()
            else:
                tm = TABLA_PATTERN.search(d)
                if tm:
                    extra["tabla"] = tm.group(1).strip()
            emit(self._build_event(state["tablero"], "CARGANDO_PG", **extra))
            return state

        m = self._patterns["DETALLE"].search(line)
        if m:
            d = m.group(1).strip()
            if "preparada" in d or "eliminada" in d:
                extra = {"detalle": d}
                tm = TABLA_PATTERN.search(d)
                if tm:
                    extra["tabla"] = tm.group(1).strip()
                emit(self._build_event(state["tablero"], "CARGANDO_PG", **extra))
            else:
                emit(self._build_event(state["tablero"], "PROCESANDO_DETALLE", detalle=d))
            return state

        return state


class VentasWatcher(_NuevoSapBase):
    FUENTE = "ventas"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "VENTAS"}


class TransportesWatcher(_NuevoSapBase):
    FUENTE = "transportes"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "TRANSPORTES"}


class CalidadWatcher(_NuevoSapBase):
    FUENTE = "calidad"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "CALIDAD"}


class VendedoresWatcher(_NuevoSapBase):
    FUENTE = "vendedores"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "VENDEDORES"}


class UnificacionWatcher(_NuevoSapBase):
    FUENTE = "unificacion"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "UNIFICACION"}


class SeriesWatcher(_NuevoSapBase):
    FUENTE = "series"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "SERIES"}


class RepuestosWatcher(_NuevoSapBase):
    FUENTE = "repuestos"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "REPUESTOS"}


class ComprasWatcher(_NuevoSapBase):
    FUENTE = "compras"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "COMPRAS"}


if __name__ == "__main__":
    import sys
    print("Usar run_watcher.py --fuente <nombre> --log-file <path>")
    sys.exit(1)
