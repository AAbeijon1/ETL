import argparse
import os
import re
import time
import requests
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

POLL_INTERVAL = 0.1

COMMON_PATTERNS = {
    "SYNC_INICIO": re.compile(r">>> INICIO:\s*(.*)"),
    "SYNC_FIN": re.compile(r">>> FIN:.*Duracion:\s*(\d+)m\s*(\d+)s"),
    "INICIO": re.compile(r"\] >>> Iniciando proceso para tablero:\s*(\w+)"),
    "FIN": re.compile(r">>> FIN:"),
    "TABLA_MAP": re.compile(r"Tabla:\s+(.+?)\s*→\s*(.+)"),
}

OK_UNIFIED = re.compile(r"^(.+?):\s*([\d,]+)\s+filas?\s+\((\d+m\s+\d+s|[\d.]+s)\)$")
DURATION_RE = re.compile(r"(\d+)m\s+(\d+)s")


def parse_duration(dur_str: str) -> float:
    m = DURATION_RE.match(dur_str)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    return float(dur_str.rstrip("s"))


class BaseWatcher:
    FUENTE = ""
    PATTERNS = {}
    OK_PARSE = None
    PIPELINE = {"nodes": [], "states": {}}

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
        all_patterns = dict(COMMON_PATTERNS)
        all_patterns.update(self.PATTERNS)
        self._patterns = all_patterns

    def send_event(self, tablero: str, estado: str, **extra) -> bool:
        if not tablero and estado not in ("SYNC_START", "SYNC_END"):
            return False
        ts = datetime.now(timezone.utc).isoformat()
        payload = {"estado": estado, "timestamp": ts, "fuente": self.FUENTE}
        if tablero:
            payload["tablero"] = tablero
        payload.update(extra)
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            if resp.ok:
                extra_str = f" | {extra}" if extra else ""
                print(f"[{self.FUENTE.upper()}] {tablero:20s} | {estado:20s} | 200{extra_str}")
            else:
                print(f"[{self.FUENTE.upper()}] {tablero:20s} | {estado:20s} | {resp.status_code}")
            return resp.ok
        except requests.ConnectionError:
            print(f"[{self.FUENTE.upper()}] Could not connect to {self.webhook_url}")
            return False

    def _build_event(self, tablero: str, estado: str, **extra) -> dict:
        ts = datetime.now(timezone.utc).isoformat()
        ev = {"estado": estado, "timestamp": ts, "fuente": self.FUENTE}
        if tablero:
            ev["tablero"] = tablero
        ev.update(extra)
        return ev

    def process_line(self, line: str, state: dict) -> dict:
        return self._process_line_core(line, state, lambda ev: self.send_event(
            ev.get("tablero", ""), ev["estado"],
            **{k: v for k, v in ev.items() if k not in ("tablero", "estado", "timestamp", "fuente")}
        ))

    def process_line_to_dict(self, line: str, state: dict) -> tuple[dict, list]:
        events = []
        new_state = self._process_line_core(line, state, lambda ev: events.append(ev))
        return new_state, events

    def _process_line_core(self, line: str, state: dict, emit) -> dict:
        raise NotImplementedError("Subclasses must implement _process_line_core")

    def _seek_to_tail_runs(self, f, runs: int):
        pattern = self._patterns.get("SYNC_INICIO")
        if not pattern or runs <= 0:
            f.seek(0, 2)
            return
        try:
            f.seek(0, 2)
            size = f.tell()
            chunk_size = 8192
            buffer = ""
            pos = size
            found = 0
            while pos > 0 and found < runs:
                read_size = min(chunk_size, pos)
                pos -= read_size
                f.seek(pos)
                chunk = f.read(read_size)
                buffer = chunk + buffer
                found = len(pattern.findall(buffer))
            if found < runs:
                f.seek(0)
                return
            last_start = 0
            for m in pattern.finditer(buffer):
                found_count = len(list(pattern.finditer(buffer[:m.start()]))) + 1
                if found_count > len(list(pattern.findall(buffer))) - runs:
                    last_start = m.start()
                    break
            f.seek(pos + last_start)
            remaining = f.read()
            lines = remaining.splitlines(keepends=True)
            for line in lines[:-1]:
                line_s = line.strip()
                if line_s:
                    self.state = self.process_line(line_s, self.state)
        except Exception:
            f.seek(0, 2)

    def follow(self, filepath: Path, tail_runs: int = 0):
        print(f"[{self.FUENTE.upper()}] Watching: {filepath}")
        print(f"[{self.FUENTE.upper()}] Webhook:  {self.webhook_url}")
        print(f"[{self.FUENTE.upper()}] Tail runs: {tail_runs if tail_runs else 'all'}")
        print(f"[{self.FUENTE.upper()}] Patterns:")
        for name, regex in self._patterns.items():
            print(f"           {name:20s}  {regex.pattern}")

        if not filepath.exists():
            print(f"[{self.FUENTE.upper()}] File not found, waiting...")

        self.state = {"tablero": None}

        while True:
            if not filepath.exists():
                time.sleep(1)
                continue

            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                self._seek_to_tail_runs(f, tail_runs)
                while True:
                    line = f.readline()
                    if not line:
                        time.sleep(POLL_INTERVAL)
                        continue
                    line = line.strip()
                    if not line:
                        continue
                    self.state = self.process_line(line, self.state)

    @classmethod
    def add_cli_args(cls, parser: argparse.ArgumentParser):
        parser.add_argument(
            "--log-file",
            type=str,
            required=True,
            help="Path to the log file to watch",
        )
        parser.add_argument(
            "--webhook-url",
            type=str,
            default="http://localhost:8001/webhook/etl-status",
            help="Backend webhook URL",
        )

    @classmethod
    def main(cls):
        dotenv_path = Path(__file__).resolve().parent.parent.parent / ".env"
        loaded = load_dotenv(dotenv_path)
        if loaded:
            print(f"[{cls.FUENTE.upper()}] Loaded {dotenv_path}")

        parser = argparse.ArgumentParser(description=f"ETL Monitor — {cls.FUENTE.upper()} Log Watcher")
        cls.add_cli_args(parser)
        args = parser.parse_args()

        watcher = cls(args.webhook_url)
        watcher.follow(Path(args.log_file))
