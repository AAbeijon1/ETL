import argparse
import os
import re
import time
import requests
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

POLL_INTERVAL = 0.1

PATTERNS = {
    "INICIO": re.compile(r"\] >>> Iniciando proceso para tablero:\s*(\w+)"),
    "SAP": re.compile(r"\*\s*Procesando query:"),
    "PG": re.compile(r"Tabla '.*' preparada con \d+ columnas"),
    "FIN_GLOBAL": re.compile(r">>> FIN:"),
}


def send_event(tablero: str, estado: str, webhook_url: str) -> bool:
    if not tablero:
        return False
    ts = datetime.now(timezone.utc).isoformat()
    payload = {"tablero": tablero, "estado": estado, "timestamp": ts}
    try:
        resp = requests.post(webhook_url, json=payload, timeout=5)
        if resp.ok:
            print(f"[WATCHER] → {tablero:20s} | {estado:20s} | 200")
        else:
            print(f"[WATCHER] ⚠ {tablero:20s} | {estado:20s} | {resp.status_code}")
        return resp.ok
    except requests.ConnectionError:
        print(f"[WATCHER] ⚠ Could not connect to {webhook_url}")
        return False


def process_line(line: str, state: dict, webhook_url: str) -> dict:
    m = PATTERNS["FIN_GLOBAL"].search(line)
    if m:
        if state["tablero"]:
            send_event(state["tablero"], "FIN_EXITO", webhook_url)
        return {"tablero": None, "en_sap": False, "en_pg": False}

    m = PATTERNS["INICIO"].search(line)
    if m:
        new_tablero = m.group(1)
        if state["tablero"]:
            send_event(state["tablero"], "FIN_EXITO", webhook_url)
        state["tablero"] = new_tablero
        state["en_sap"] = False
        state["en_pg"] = False
        send_event(new_tablero, "INICIO", webhook_url)
        return state

    if not state["tablero"]:
        return state

    if PATTERNS["SAP"].search(line) and not state["en_sap"]:
        state["en_sap"] = True
        send_event(state["tablero"], "EXTRAYENDO_SAP", webhook_url)

    if PATTERNS["PG"].search(line) and not state["en_pg"]:
        state["en_pg"] = True
        send_event(state["tablero"], "CARGANDO_PG", webhook_url)

    return state


def follow(filepath: Path, webhook_url: str):
    print(f"[WATCHER] 📁 Archivo:    {filepath}")
    print(f"[WATCHER] 🌐 Webhook:    {webhook_url}")
    print(f"[WATCHER] 🔍 Patrones:")
    for name, regex in PATTERNS.items():
        print(f"               {name:20s} → {regex.pattern}")

    if not filepath.exists():
        print(f"[WATCHER] ⚠ Archivo no encontrado — esperando a que aparezca...")

    state = {"tablero": None, "en_sap": False, "en_pg": False}

    while True:
        if not filepath.exists():
            time.sleep(1)
            continue

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            f.seek(0, 0)
            while True:
                line = f.readline()
                if not line:
                    time.sleep(POLL_INTERVAL)
                    continue
                line = line.strip()
                if not line:
                    continue
                state = process_line(line, state, webhook_url)


def env_or_fallback(key: str, fallback: str) -> str:
    val = os.environ.get(key)
    return val if val else fallback


def main():
    dotenv_path = Path(__file__).resolve().parent.parent / ".env"
    loaded = load_dotenv(dotenv_path)
    if loaded:
        print(f"[WATCHER] 📄 Cargado {dotenv_path}")

    default_log = env_or_fallback(
        "LOG_FILE_PATH",
        str(Path(__file__).resolve().parent.parent / "cron_sap_test.log"),
    )
    default_webhook = env_or_fallback(
        "WEBHOOK_URL",
        "http://localhost:8001/webhook/etl-status",
    )

    parser = argparse.ArgumentParser(
        description="ETL Monitor — Log Watcher en Tiempo Real"
    )
    parser.add_argument(
        "--log-file",
        type=str,
        default=default_log,
        help="Ruta al archivo de log a monitorear",
    )
    parser.add_argument(
        "--webhook-url",
        type=str,
        default=default_webhook,
        help="URL del backend para enviar eventos",
    )
    args = parser.parse_args()

    log_path = Path(args.log_file)
    follow(log_path, args.webhook_url)


if __name__ == "__main__":
    main()
