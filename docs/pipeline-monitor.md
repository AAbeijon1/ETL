# Pipeline: Monitor (Dashboard Web + Estado en Tiempo Real)

## 1. Propósito
Dashboard web para monitorear el estado de las ejecuciones ETL. Proporciona una API REST y una interfaz web para visualizar pipelines, logs y estado del scheduler. Ubicación: `monitor/`.

## 2. Componentes

### 2.1 API REST (`monitor/api.py`)
| Endpoint | Método | Propósito |
|----------|--------|-----------|
| `/status` | GET | Estado resumido de todos los pipelines |
| `/logs` | GET | Logs recientes del scheduler |
| `/scheduler-status` | GET | Estado del scheduler (última ejecución) |

### 2.2 Interfaz Web (`monitor/app.py`)
- Dashboard HTML con CSS inline
- Muestra estado de cada pipeline (última ejecución, éxito/fallo)
- Auto-refresh cada 10s

### 2.3 Gestor de Estado (`monitor/state.py`)
| Función | Propósito |
|---------|-----------|
| `get_pipeline_status()` | Lee estado desde scheduler_state.json |
| `get_recent_logs()` | Cola circular de últimos eventos |
| `get_scheduler_status()` | Info del scheduler (PID, uptime) |

## 3. Archivos

| Archivo | Propósito |
|---------|-----------|
| `monitor/__init__.py` | Inicialización del módulo |
| `monitor/state.py` | Lógica de estado y logs |
| `monitor/api.py` | Flask REST API |
| `monitor/app.py` | Flask web dashboard |
| `supervisord.conf` | Supervisor config para monitor |

## 4. Dependencias
- **Web:** Flask
- **Logs:** Logging estándar de Python
- **Lock:** `monitor/state.py` usa flock para acceso seguro a scheduler_state.json

## 5. Supervisión
El monitor se ejecuta bajo **Supervisor** (`supervisord.conf`):
- Auto-reinicio en caso de fallo
- Logs almacenados en `/var/log/supervisor/monitor.*`
- Puerto por defecto: 5000
