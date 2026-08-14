# Guía de Entendimiento del Sistema ETL

## 1. Diagrama de Flujo Global

```text
════════════════════════════════════════════════════════════════════════════════════════════════════
                              ARQUITECTURA ETL - FLUJO GLOBAL
════════════════════════════════════════════════════════════════════════════════════════════════════

                           ┌───────────────────────────────────────────┐
                           │           DISPARADORES DE EJECUCIÓN      │
                           └────────────────────┬──────────────────────┘
                                                │
                    ┌───────────────────────────┼───────────────────────────┐
                    │                           │                           │
               ┌─────▼─────┐               ┌─────▼─────┐               ┌─────▼─────┐
               │  Cron     │               │  CLI (etl_cli.py)         │  Manual   │
               │ * * * * * │               │  python main.py <tablero> │  Ejecución│
               └─────┬─────┘               └─────┬─────┘               └─────┬─────┘
                    │                           │                           │
                     │                           │                           │
                     └───────────────────────────┼───────────────────────────┘
                                                 │
                                     ┌───────────▼───────────┐
                                     │    SCHEDULER (scheduler.py)  │
                                     │    docs/pipeline-scheduler.md │
                                     └───────────┬───────────┘
                                                 │
                                     ┌───────────▼───────────┐
                                     │  ORQUESTRADOR (etl_cli.py)   │
                                     │  docs/pipeline-orquestador.md │
                                     └───────────┬───────────┘
                                                │
                                    ┌───────────▼───────────┐
                                    │   CHECK LOCKS         │
                                    │   /srv/etl/.locks/    │
                                    └───────────┬───────────┘
                                                │
                                    ┌───────────▼───────────┐
                                    │   DESCUBRIMIENTO        │
                                    │   etl_config.py         │
                                    │   docs/pipeline-orquestador.md │
                                    └───────────┬───────────┘
                                                │
                                    ┌───────────▼───────────┐
                                    │   LOOP DE TABLEROS      │
                                    │   config.json           │
                                    └───────────┬───────────┘
                                                │
                    ┌───────────────────────────┼───────────────────────────┐
                    │                           │                           │
           ┌────────▼────────┐        ┌────────▼────────┐        ┌─────────▼────────┐
           │ GOOGLE SHEETS   │        │     SIOMAA        │        │       SAP        │
           │ docs/pipeline-sheets.md │    docs/pipeline-siomaa.md │  docs/pipeline-sap_core.md │
           └────────┬────────┘        └────────┬────────┘        └────────┬────────┘
                    │                          │                          │
           ┌────────▼────────┐        ┌────────▼────────┐        ┌────────▼────────┐
           │ gspread API     │        │ REST API        │        │ HANA ODBC       │
           │ etl_sheets.py   │        │ etl_siomal.py   │        │ etl_sap.py      │
           │ gsheet_conn.py  │        │ siomaa_conn.py  │        │ sap_conn.py     │
           └────────┬────────┘        └────────┬────────┘        └────────┬────────┘
                    │                          │                          │
                    │                          │                          │
                    └──────────────────────────┼──────────────────────────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │ TRANSFORMACIÓN      │
                                    │ lib/transformer.py  │
                                    │ docs/pipeline-transformer.md │
                                    └──────────┬──────────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │ TRANSFORM LOCAL     │
                                    │ <tablero>/transformer.py │
                                    └──────────┬──────────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │ LIMPIEZA ESQUEMA    │
                                    │ etl_pg.py           │
                                    │ docs/pipeline-pg_core.md │
                                    └──────────┬──────────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │ CARGA MASIVA        │
                                    │ etl_pg.py           │
                                    │ psql_insert_copy()  │
                                    └──────────┬──────────┘
                                               │
                          ┌───────────────────┼───────────────────┐
                          │                   │                   │
                 ┌────────▼────────┐  ┌───────▼────────┐  ┌───────▼────────┐
                 │ engine.begin()  │  │ COPY FROM      │  │ SYNC TABLES    │
                 │ TRANSACCIÓN     │  │ STDIN          │  │ (DROP obsoletas)│
                 │ docs/pipeline-pg_core.md │         │  │ docs/pipeline-pg_core.md │
                 └────────┬────────┘  └────────┬───────┘  └────────┬───────┘
                          │                    │                   │
                          └────────────────────┼───────────────────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │ POSTGRESQL          │
                                    │ Base: ventas/finanzas │
                                    │         contables   │
                                    └─────────────────────┘
```

## 2. Flujo Conceptual Paso a Paso

### Inicio: Disparo de Ejecución
1. **Scheduler** → `cron * * * * *` ejecuta `scheduler.py` cada 60s, o `python main.py <tablero>` directo
2. **Lock Check** → Verifica `/srv/etl/.locks/etl_<fuente>.lock`
   - Si existe y PID activo → `[SKIP] Ejecución en curso`
   - Si expiró o no existe → Continúa
3. **Descubrimiento** → `etl_config.py` lee `tableros/<nombre>/config.json`

### Orquestación por Fuentes (Orden Fijo)
1. **Google Sheets** (si `google_sheets` en config)
2. **Siomaa** (si `siomaa_queries` en config) — con triggers a siomaavs y tiers
3. **DEPC** (si `depc_queries` en config)
4. **SQL Server** (si `sqlserver_queries` en config)
5. **SQLite** (si `sqlite_queries` en config)
6. **SAP** (si `queries` en config)

### Para Cada Fuente:
1. **Extracción** → Pipeline específico obtiene datos
2. **Transformación Global** → `transformer.py` agrega `CompanyDB`, normaliza fechas
3. **Transformación Local** → `<tablero>/transformer.py` procesa lógica de negocio
4. **Limpieza de Esquema** → `sync_database_tables()` DROP tablas obsoletas
5. **Carga Transaccional** → `engine.begin()` + `COPY FROM STDIN`
6. **Release Lock** → Limpieza de archivo lock

## 3. Caja de Herramientas

| Librería | Propósito | Documentación |
|----------|-----------|---------------|
| SQLAlchemy | Motor de conexión y transacciones | `lib/etl_pg.py` |
| psycopg2 | Driver PostgreSQL subyacente | `lib/pg_conn.py` |
| Pandas | DataFrames intermedios | Todos los `etl_*.py` |
| hdbcli | Conexión SAP HANA | `lib/sap_conn.py` |
| gspread | Google Sheets API | `lib/etl_sheets.py` |
| requests | Llamadas REST | `lib/etl_siomal.py`, `lib/etl_depc.py` |

## 4. Riesgos Reales Identificados (Análisis Técnico)

### 4.1. Race Conditions - MITIGADO
**Estado:** Controlado. Los locks con PID + expiración de 15 min en `/srv/etl/.locks/` previenen ejecuciones paralelas. Si el proceso se cuelga, el lock se libera automáticamente.

### 4.2. Pérdida de Atomicidad - MITIGADO
**Estado:** Controlado. Todo flujo de carga está envuelto en `with engine.begin() as conn:` (ver `etl_sap.py:172`). Si falla cualquier empresa o chunk, se ejecuta ROLLBACK total.

### 4.3. Fugas de Memoria - PARCIAL
**Estado:** Riesgo identificado. Aunque hay `gc.collect()` y `del df_chunk`, el acumulador `df_full` en exportaciones a Google Sheets/Drive (`etl_sap.py:87-175`) concatena todos los chunks en memoria antes de exportar. **Riesgo**: OOM con datasets grandes.

### 4.4. Bloqueo PostgreSQL - MITIGADO
**Estado:** Controlado. `psql_insert_copy()` con `chunksize=5000` y `method=psql_insert_copy` usa COPY FROM STDIN de forma incremental, evitando locks prolongados.

### 4.5. Timeout API - PARCIAL
**Estado:** Riesgo sin mitigar. Los timeouts están configurables en `etl_siomal.py` y `etl_depc.py` pero el código no implementa retry ni circuit breaker. Un fallo de red = fallo total del tablero.

### 4.6. Tablas Obsoletas - RIESGO OPERATIVO
**Estado:** Peligro oculto. `sync_database_tables()` (`etl_pg.py:23`) DROP tablas con CASCADE sin confirmación. Si el config.json se edita mal, **se pierden datos permanentemente**.

### 4.7. Incremental Inseguro - PARCIAL
**Estado:** En modo incremental (`etl_sap.py:205-212`), se usa `to_sql()` para crear tabla vacía **fuera** de transacción. Luego el INSERT con append está **dentro** de transacción (`etl_sap.py:244`). Esto crea una ventana de inconsistencia: la tabla existe pero está vacía hasta que termina el proceso.

## 5. Estrategias de Optimización

- **Incremental**: `lookback_days` limita rango de fechas (config en `config.json`)
- **COPY FROM STDIN**: 10-50x más rápido que INSERT tradicional
- **Chunking SAP**: 5000 filas por lote reduce memory pressure
- **Cache Excel**: Verifica `modifiedTime` antes de descargar
- **Transacción por Tabla**: Una falla no afecta a otras tablas

## 6. Riesgos Operativos Identificados

| Riesgo | Ubicación | Impacto |
|--------|-----------|---------|
| **Fugas de Memoria** | `etl_sap.py` (exports) | `df_full` acumula todo en memoria durante exportación a Google Sheets/Drive |
| **Timeout API sin retry** | `etl_siomal.py`, `etl_depc.py` | Fallo de red = fallo total del tablero |
| **DROP CASCADE sin confirmación** | `etl_pg.py:23-36` | Edición errónea del config = pérdida definitiva de datos |
| **Incremental inseguro** | `etl_sap.py:205-212` | Creación de tabla vacía fuera de transacción genera ventana de inconsistencia |
| **Lock zombie** | `etl_cli.py:32-61` | Si el proceso se mató sin limpiar, el lock persiste hasta 15 min |

## 7. Archivos de Configuración Clave

| Archivo | Ubicación | Propósito |
|---------|-----------|-----------|
| `config.json` | `tableros/<nombre>/` | Definición de fuentes y queries |
| `etl_pg.py` | `lib/` | Motor de carga PostgreSQL |
| `etl_cli.py` | `lib/` | Orquestador principal |
| `etl_config.py` | `lib/` | Descubrimiento de tableros |

## 8. Comandos de Ejecución

| Comando | Flujo |
|---------|-------|
| `python main.py` | Todos los tableros |
| `python main.py ventas sap` | Tablero ventas, solo SAP |
| `python main.py contables sap incremental` | SAP incremental con lookback |
| `python main_validador.py <tablero>` | Validación de integridad |

## 9. Variables de Entorno Requeridas

```bash
# PostgreSQL
POSTGRE_ADDRESS=host
POSTGRE_PORT=5432
POSTGRE_USER=user
POSTGRE_PASSWORD=pass

# SAP HANA
SAP_ADDRESS=host
SAP_PORT=30015
SAP_USER=user
SAP_PASSWORD=pass

# Google Sheets (OAuth2)
credentials.json + service_account.json

# DEPC API (depc.env)
DEPC_API_KEY=api_key

# Siomaa (siomaa.env)
SIOMAA_USER=user
SIOMAA_PASSWORD=pass
```