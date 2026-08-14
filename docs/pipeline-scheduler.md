# Pipeline: Scheduler (Orquestación Automática)

## 1. Propósito
Orquestador interno que reemplaza el crontab tradicional. Se ejecuta vía cron `* * * * *` (cada 60s) y decide qué pipeline ejecutar basado en prioridad y ventanas horarias. Ubicación: `scheduler.py`.

## 2. Variables de Entorno
No requiere variables de entorno directas. Usa `VENV_PYTHON = .venv/bin/python` y `BASE_DIR = /srv/etl`.

## 3. Lógica de Orquestación

### 3.1 Schedule de Pipelines
```python
SCHEDULE = [
    {"name": "contables_inc", "interval": 300,  "priority": 1},
    {"name": "sheets",        "interval": 1800, "priority": 2},
    {"name": "crediticios",   "interval": 3600, "priority": 3},
    {"name": "transporteplanta", "interval": 3600, "priority": 3},
    {"name": "gestioncompras",  "interval": 3600, "priority": 3},
    {"name": "sap_full",      "interval": 28800,"priority": 4},
    {"name": "siomaa",        "interval": 86400,"priority": 5, "window": {"start": 0, "end": 6}},
    {"name": "carros",        "interval": 14400,"priority": 3},
    {"name": "contables_depc","interval": 14400,"priority": 3},
]
```

### 3.2 Mecanismo de Decisión
1. **Carga estado** de `scheduler_state.json` (últimos timestamps por pipeline)
2. **Filtra pipelines "dueños"**: `now - last_run >= interval`
3. **Filtra por ventana**: pipelines sin ventana o dentro de horario
4. **Selecciona prioridad más alta** entre los dueños
5. **Ejecuta** via `subprocess.run()` redirigiendo stdout al log correspondiente
6. **Espera 30s** (REST_SECONDS) antes de liberar lock

### 3.3 Sistema de Ventanas Horarias
- `window: {"start": 0, "end": 6}` = solo entre 00:00 y 06:00
- Sin `window` = 24/7
- Pipelines fuera de ventana se registran como `diferidos`

### 3.4 Lock Anti-solapamiento
- **Archivo:** `.locks/etl_scheduler.lock` con `{PID}|{timestamp}`
- **Expiración:** 60 minutos
- **Mecanismo:**
  1. Verifica si otro scheduler está ejecutándose
  2. Si el lock expiró, lo elimina y procede
  3. Si el proceso anterior aún vive, sale con `[LOCK]`

## 4. Flujo de Archivos

| Archivo | Propósito |
|---------|-----------|
| `.locks/etl_scheduler.lock` | Lock PID del scheduler activo |
| `.locks/scheduler_state.json` | Últimos timestamps por pipeline |
| `cron_scheduler.log` | Log del scheduler |
| `cron_inc.log` | Log de contables_inc |
| `cron_sheets.log` | Log de sheets |
| `cron_crediticios.log` | Log de crediticios |
| `cron_transporteplanta.log` | Log de transporteplanta |
| `cron_gestioncompras.log` | Log de gestioncompras |
| `cron_sap.log` | Log de sap_full |
| `cron_siomal.log` | Log de siomaa |
| `cron_carros.log` | Log de carros |

## 5. Modo Dry-Run
Si se ejecuta con `--dry-run`, el scheduler registra los comandos que ejecutaría sin ejecutarlos realmente:
```bash
python scheduler.py --dry-run
```

## 6. Manejo de Errores
- **Pipeline fallido**: Se registra el exit code en el log. El scheduler continúa.
- **Lock expirado**: Se elimina automáticamente y se adquiere uno nuevo.
- **Log inaccesible**: El scheduler captura la excepción y continúa.
- **Señales**: Captura SIGTERM y SIGINT para liberar lock gracefulmente.

## 7. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `main()` | `scheduler.py:160-211` | Loop principal de decisión |
| `check_lock()` | `scheduler.py:85-106` | Verificación de lock |
| `run_shell()` | `scheduler.py:144-157` | Ejecuta subproceso con redirección de log |
| `in_window()` | `scheduler.py:121-130` | Valida ventana horaria |
| `load_state()` / `save_state()` | `scheduler.py:70-82` | Persistencia de timestamps |
