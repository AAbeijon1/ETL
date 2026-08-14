import re
from datetime import datetime, timezone

import requests

from .base import BaseWatcher, OK_UNIFIED, parse_duration

TABLA_PATTERN = re.compile("Tabla\\s+['\u2018\u2019]([^'\"]+?)['\u2019\u2018]")
BRAND_PATTERN = re.compile(r"\b(Benelli|Motomel|Suzuki|Morbidelli)\b", re.IGNORECASE)


class JaviWatcher(BaseWatcher):
    FUENTE = "javi"

    PATTERNS = {
        "QUERY": re.compile(r"\*\s*Procesando query:\s*(.*?)\s*\[FUENTE:\s*CIFS\s*\]"),
        "OK": re.compile(r"^-\s+OK\s+(.*)"),
        "OK_CIFS": re.compile(r"^-\s+OK:\s*([\d,]+)\s+filas?\s+\(([\d.]+)s\)"),
        "CIFS_OK": re.compile(r"\[EXPORT CIFS\] OK:\s*(\S+)\s*-\s*([\d,]+)\s+filas"),
        "TABLA": TABLA_PATTERN,
        "DETALLE": re.compile(r"^-\s+(.*)"),
        "FILTRO_QUERY": re.compile(r">>> Filtro de query:\s*'(\w+)'"),
    }

    def __init__(self, webhook_url: str):
        super().__init__(webhook_url)
        self._current_brand = None

    def send_event(self, tablero: str, estado: str, **extra) -> bool:
        if not tablero and estado not in ("SYNC_START", "SYNC_END"):
            return False
        ts = datetime.now(timezone.utc).isoformat()
        fuente = f"javi_{self._current_brand}" if self._current_brand else self.FUENTE
        payload = {"estado": estado, "timestamp": ts, "fuente": fuente}
        if tablero:
            payload["tablero"] = tablero
        payload.update(extra)
        ok = False
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            if resp.ok:
                extra_str = f" | {extra}" if extra else ""
                print(f"[{fuente.upper()}] {tablero:20s} | {estado:20s} | 200{extra_str}")
            else:
                print(f"[{fuente.upper()}] {tablero:20s} | {estado:20s} | {resp.status_code}")
            ok = resp.ok
        except requests.ConnectionError:
            print(f"[{fuente.upper()}] Could not connect to {self.webhook_url}")
        if self._current_brand:
            agg = dict(payload, fuente=self.FUENTE)
            try:
                requests.post(self.webhook_url, json=agg, timeout=5)
            except requests.ConnectionError:
                pass
        return ok

    PIPELINE = {
        "label": "JAVI CIFS",
        "nodes": [
            {"key": "espera", "label": "ESPERA / INICIO"},
            {"key": "cifs", "label": "CIFS"},
            {"key": "file", "label": "FILE"},
        ],
        "states": {
            "ESPERANDO":          {"node": "espera", "pct": "0%",   "cls": "pill--esperando"},
            "INICIO":             {"node": "espera", "pct": "0%",   "cls": "pill--inicio"},
            "EXTRAYENDO_SAP":     {"node": "cifs",   "pct": "50%",  "cls": "pill--extrayendo_sap"},
            "PROCESANDO_DETALLE": {"node": "file",   "pct": "100%", "cls": "pill--procesando"},
            "CARGANDO_PG":        {"node": "file",   "pct": "100%", "cls": "pill--cargando_pg"},
            "FIN_EXITO":          {"node": None,     "pct": "0%",   "cls": "pill--fin_exito"},
            "ERROR":              {"node": None,     "pct": "50%",  "cls": "pill--error"},
        },
    }

    def _process_line_core(self, line: str, state: dict, emit) -> dict:
        filtro_m = self._patterns["FILTRO_QUERY"].search(line)
        if filtro_m:
            self._current_brand = filtro_m.group(1).lower()
        else:
            brand_m = self._patterns["QUERY"].search(line)
            if brand_m:
                bm = BRAND_PATTERN.search(brand_m.group(1))
                self._current_brand = bm.group(1).lower() if bm else None
            else:
                cifs_m = self._patterns["CIFS_OK"].search(line)
                if cifs_m:
                    bm = BRAND_PATTERN.search(cifs_m.group(1))
                    self._current_brand = bm.group(1).lower() if bm else None

        m = self._patterns["SYNC_INICIO"].search(line)
        if m:
            self._current_brand = None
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
            emit(self._build_event(state["tablero"], "EXTRAYENDO_SAP", query=q, detalle=q))
            return state

        m = self._patterns["CIFS_OK"].search(line)
        if m:
            path = m.group(1).strip()
            total_rows = int(m.group(2).replace(",", ""))
            emit(self._build_event(state["tablero"], "CARGANDO_PG",
                                   total_rows=total_rows, tabla=path.split("/")[-1],
                                   detalle=line.strip()))
            return state

        m = self._patterns["OK_CIFS"].search(line)
        if m:
            total_rows = int(m.group(1).replace(",", ""))
            duration = float(m.group(2))
            emit(self._build_event(state["tablero"], "CARGANDO_PG",
                                   total_rows=total_rows,
                                   duration_seconds=duration,
                                   detalle=line.strip()))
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
            emit(self._build_event(state["tablero"], "CARGANDO_PG", **extra))
            return state

        m = self._patterns["DETALLE"].search(line)
        if m:
            d = m.group(1).strip()
            emit(self._build_event(state["tablero"], "PROCESANDO_DETALLE", detalle=d))
            return state

        return state


if __name__ == "__main__":
    JaviWatcher.main()
