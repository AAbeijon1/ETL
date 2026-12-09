"""Notificaciones de alertas (webhook o SMTP), opcionales y sin secretos en el repo.

Configuración en `conf/notify.env` (gitignored). Variables:
    NOTIFY_WEBHOOK=https://...            # POST JSON {"text","subject","body"}
    SMTP_HOST=smtp.example.com
    SMTP_PORT=587
    SMTP_USER=...
    SMTP_PASSWORD=...
    SMTP_STARTTLS=1                       # default 1
    SMTP_SSL=0                            # default 0
    ALERT_FROM=etl@lesa.ba
    ALERT_TO=a@lesa.ba,b@lesa.ba

Si no hay canal configurado, `send_alert` devuelve "no_channel" sin fallar.
"""
import hashlib
import json
import os
import pathlib
import smtplib
import time
from email.mime.text import MIMEText
from email.utils import formatdate

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / "conf" / "notify.env"
STATE_FILE = BASE_DIR / ".locks" / "notify_state.json"

try:
    from dotenv import load_dotenv
    load_dotenv(ENV_FILE, override=False)
except Exception:
    pass


def _truthy(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "si", "sí", "on")


def _load_state():
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {}


def _save_state(state):
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state, indent=2))
        os.replace(tmp, STATE_FILE)
    except Exception as e:
        print(f"[WARN] notify state: {e}")


def _send_webhook(subject, body):
    url = os.getenv("NOTIFY_WEBHOOK")
    if not url:
        return False
    try:
        import requests
        text = f"{subject}\n\n{body}"
        if len(text) > 3500:
            text = text[:3500] + "\n... (truncado)"
        resp = requests.post(
            url,
            json={"text": text, "subject": subject, "body": body},
            timeout=10,
        )
        if 200 <= resp.status_code < 300:
            return True
        print(f"[WARN] notify webhook HTTP {resp.status_code}")
        return False
    except Exception as e:
        print(f"[WARN] notify webhook: {e}")
        return False


def _send_smtp(subject, body):
    host = os.getenv("SMTP_HOST")
    if not host:
        return False
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
        user = os.getenv("SMTP_USER")
        password = os.getenv("SMTP_PASSWORD")
        recipients = [x.strip() for x in os.getenv("ALERT_TO", "").split(",") if x.strip()]
        if not recipients:
            print("[WARN] notify smtp: ALERT_TO vacío")
            return False

        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = os.getenv("ALERT_FROM", user or "etl@localhost")
        msg["To"] = ", ".join(recipients)
        msg["Date"] = formatdate()

        if _truthy(os.getenv("SMTP_SSL")):
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            if _truthy(os.getenv("SMTP_STARTTLS"), default=True):
                server.starttls()
        if user:
            server.login(user, password or "")
        server.sendmail(msg["From"], recipients, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"[WARN] notify smtp: {e}")
        return False


def send_alert(subject, body, key="default", min_interval_hours=6, change_only=False):
    """Envía una alerta con deduplicación/throttle.

    - Si el contenido no cambió y `change_only=True`, no envía.
    - Si el contenido no cambió y todavía no pasó `min_interval_hours`, no envía
      (evita repetir la misma alerta cada hora).
    Devuelve: "sent" | "throttled" | "no_channel" | "error".
    """
    digest = hashlib.sha1(f"{subject}\n{body}".encode("utf-8")).hexdigest()
    now = time.time()
    state = _load_state()
    entry = state.get(key) or {}

    if entry.get("digest") == digest:
        age_h = (now - entry.get("ts", 0)) / 3600
        if change_only or age_h < min_interval_hours:
            return "throttled"

    has_webhook = bool(os.getenv("NOTIFY_WEBHOOK"))
    has_smtp = bool(os.getenv("SMTP_HOST"))
    if not has_webhook and not has_smtp:
        return "no_channel"

    ok = _send_webhook(subject, body) if has_webhook else False
    if not ok and has_smtp:
        ok = _send_smtp(subject, body)
    if not ok:
        return "error"

    state[key] = {
        "digest": digest,
        "ts": now,
        "subject": subject,
        "sent_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _save_state(state)
    return "sent"
