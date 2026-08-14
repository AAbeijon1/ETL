# Pipeline: Orquestador ETL (CLI y Configuración)

## 1. Propósito y Origen de Datos
Pipeline de orquestación que coordina la ejecución de todos los sub-pipelines (SAP, Siomaa, Sheets, DEPC). Gestiona locks, filtros por fuente y ejecución por tablero. Es el punto de entrada único: `python main.py`.

## 2. Variables de Entorno Requeridas
No requiere variables sensibles directas. Utiliza configuraciones de PostgreSQL y SAP indirectamente a través de sus respectivos módulos.

## 3. Lógica de Negocio y Orquestación

### 3.1 Sistema de Locks Antirrace
- **Directorio:** `/srv/etl/.locks/`
- **Archivos:** `etl_sap.lock`, `etl_siomal.lock`, `etl_sheets.lock`, etc.
- **Formato:** `{PID}|{timestamp_ISO}`
- **Expiración:** 15 minutos (`LOCK_EXPIRATION_MINUTES = 15`)
- **Mecanismo:**
  1. Verifica si lock existe y el PID está activo
  2. Si expiró o proceso muerto, elimina lock y procede
  3. Si proceso activo, salta ejecución con `[SKIP]`

### 3.2 Filtros de Ejecución
Permite ejecutar selectivamente:
- **Por fuente:** `python main.py sap` → solo tableros con queries SAP
- **Por tablero:** `python main.py contables` → tablero específico
- **Por query:** `python main.py contables "Reporte Ventas"` → filtro nombre query
- **Modo incremental:** `python main.py contables sap incremental` → solo queries con `incremental: true`

### 3.3 Orden de Procesamiento por Tablero
1. Google Sheets (si existe `google_sheets` en config) - **PRIMERO**
2. Siomaa (si existe `siomaa_queries`)
3. DEPC (si existe `depc_queries`)
4. SQL Server (si existe `sqlserver_queries`)
5. SQLite (si existe `sqlite_queries`)
6. SAP (si existe `queries`) - **ÚLTIMO**

## 4. Configuración de Tableros
- **Ubicación:** `tableros/<nombre>/config.json`
- **Estructura:**
```json
{
  "use_checkpoint": true,
  "google_sheets": [...],
  "queries": [...],
  "siomaa_queries": [...],
  "depc_queries": [...],
  "sqlserver_queries": [...],
  "sqlite_queries": [...]
}
```
- **Descubrimiento:** `filter_tableros_by_source()` en `lib/etl_config.py`

## 5. Manejo de Errores
- **Transaccionalidad:** Cada tabla tiene su propia transacción (ver `pipeline-pg_core.md`)
- **Logs:** Todos los errores se loggean con `logging.error()` y se re-lanzan
- **Salida limpia:** Locks se eliminan al finalizar (éxito o fracaso)

## 6. Comandos de Ejecución
| Comando | Descripción |
|---------|-------------|
| `python main.py` | Ejecuta todos los tableros |
| `python main.py sap` | Solo pipelines SAP |
| `python main.py sheets` | Solo pipelines Google Sheets |
| `python main.py siomaa` | Solo pipelines Siomaa |
| `python main.py contables sap` | Tablero específico, solo fuente SAP |
| `python main.py contables sap incremental` | Tablero específico en modo incremental (solo queries SAP con `incremental`) |

## 7. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `run()` | `lib/etl_cli.py:63-130` | Entry point principal |
| `check_lock()` | `lib/etl_cli.py:32-61` | Verificación/expiración de locks |
| `filter_tableros_by_source()` | `lib/etl_config.py:20-34` | Filtro de tableros por fuente |
| `_run_tablero()` | `lib/etl_cli.py:133-196` | Orquesta los 6 flujos posibles |