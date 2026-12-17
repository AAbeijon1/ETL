# Guía para Agentes de IA - Ecosistema ETL BI

Este archivo proporciona una visión profunda y técnica del ecosistema ETL para que cualquier agente de IA pueda comprender el flujo de trabajo, las convenciones y la arquitectura de datos rápidamente.

## 1. Arquitectura de Alto Nivel (ASCII)

```text
════════════════════════════════════════════════════════════════════════════════════════════════════
                               ARQUITECTURA DEL SISTEMA ETL (BUSINESS INTELLIGENCE)
════════════════════════════════════════════════════════════════════════════════════════════════════

   [ DISPARADORES ]          [ ORQUESTACIÓN Y CONTROL ]              [ CAPA DE CONFIGURACIÓN ]
  ──────────────────        ────────────────────────────            ───────────────────────────
   (A) Cron (* * * * *) ──▶ [ scheduler.py ]                      /srv/etl/tableros/
   (B) Manual CLI     ──▶   [ main.py → etl_cli.py ]             └── <nombre_tablero>/
                                │                                       ├── config.json
                                ▼                                       ├── transformer.py
                          [ .locks/ + etl_cli.py ]                      └── ...
                                │
                                └─▶ Loop de Tableros ──┐
                                                       ▼
════════════════════════════════════════════════════════════════════════════════════════════════════
                                  PIPELINES DE EXTRACCIÓN (ETL_*.PY)
════════════════════════════════════════════════════════════════════════════════════════════════════

  ┌────────────────────────┐    ┌────────────────────────┐    ┌────────────────────────┐    ┌────────────────────────┐
  │      SAP PIPELINE      │    │    SHEETS PIPELINE     │    │    SIOMAA PIPELINE     │    │     DEPC PIPELINE      │
  │     (etl_sap.py)       │    │    (etl_sheets.py)     │    │    (etl_siomal.py)     │    │     (etl_depc.py)      │
  └──────────┬─────────────┘    └───────────┬────────────┘    └───────────┬────────────┘    └───────────┬────────────┘
             │                             │                             │                             │
    (1) OUQR x4                    (1) Discover Hojas            (1) API Batching 30d          (1) API Batching 30d
    (LESA,R6,MELL,MMSA)                (Google Drive)                                            (X-API-KEY)
             │                             │                             │                             │
    (2) Column Union                 (2) Header Cleaning          (2) Triggers Auto:            (2) Normalize JSON
    (build schema)                                                      siomaavs + tiers          (detalles array)
             │                             │                             │                             │
    (3) Chunk Fetch (5k)            (3) Cache (mtime)             (3) Cross-DB Enrichment      (3) View _Detalle
        (HANA Cursor)                                                    (vinnes)
             ▼                             ▼                             ▼                             ▼
════════════════════════════════════════════════════════════════════════════════════════════════════
                                   TRANSFORMACIÓN Y CARGA (LIB/)
════════════════════════════════════════════════════════════════════════════════════════════════════
             │                             │                             │                             │
             └─────────────────────────────┴─────────────────────────────┴─────────────────────────────┘
                                               │
                                               ▼
                                     [ lib/transformer.py ]
                                     (Normalización Global)
                                     ├─▶ Add 'CompanyDB'
                                     └─▶ normalize dates → YYYY-MM-DD
                                               │
                                               ▼
                                     [ lib/etl_pg.py ]
                                     (Bulk Loading Engine)
                                     ├─▶ StringIO Buffer (CSV)
                                     └─▶ COPY FROM STDIN (High Speed)
                                               │
                                               ▼
════════════════════════════════════════════════════════════════════════════════════════════════════
                                  PERSISTENCIA Y VALIDACIÓN
════════════════════════════════════════════════════════════════════════════════════════════════════
                                               │
      ┌────────────────────────────────────────┴────────────────────────────────────────┐
      │                                                                                 │
      ▼                                                                                 ▼
 [ PostgreSQL ]                                                                [ main_validador.py ]
 ──────────────                                                                ─────────────────────
 DBs (una por tablero con persistencia)                                       (Forense de Datos)
 DB: ventas                                                                    ├─▶ SUM(Origen)
 DB: calidad                                                                   │       vs
 DB: contables                                     ◀───────────────────────────└─▶ SUM(Destino)
 DB: tiers, lys, ...                                                              (Error < 0.01%)
      │
      ▼
 [ METABASE ] ──▶ (Dashboards de Negocio)
 ════════════════════════════════════════════════════════════════════════════════════════════════════
 ```

## 2. Conceptos Clave y Reglas de Oro

1.  **Independencia de Tableros**: Cada tablero en `tableros/` es una unidad atómica. Tiene su propio `config.json` y opcionalmente un `transformer.py`.
2.  **Sincronización de Esquema**: `etl_pg.py` elimina tablas en Postgres que ya no están en la configuración (`DROP CASCADE`).
3.  **Extracción Multi-Empresa**: SAP queries se corren contra LESA, RUTA6, MELL, MMSA. La columna `CompanyDB` es OBLIGATORIA para distinguir el origen.
4.  **Bulk Loading**: NUNCA usar `df.to_sql(..., method=None)`. Siempre usar `method=psql_insert_copy` para aprovechar `COPY FROM STDIN`.
5.  **Locks Anti-solapamiento**: El sistema usa `/srv/etl/.locks/` con PIDs y timestamps. Expira por edad a los **90 min** desde 2026-12-04 (antes 15; `sap_full` tarda 51-60 min y el full de contables ~26 min). Un PID muerto libera el lock al instante. Los runners export-only mantienen 15 min.
6.  **Transformación**:
    *   **Global**: `lib/transformer.py` (Normalización de fechas y CompanyDB).
    *   **Local**: `tableros/<nombre>/transformer.py` (Lógica de negocio específica).
7.  **Versionado Git con aprobación humana**: NUNCA ejecutar `git commit`/`git push` sin aprobación explícita del humano. Tras cada cambio del proyecto se debe preguntar si se quiere subir a Gitea (`origin/master`). Aplica al agente principal y a todos los subagentes. Los secretos (`conf/`, `monitor/.env`, `*.env` reales), logs, `cache/`, `exports/`, `*.db`, `.venv/`, `__pycache__` nunca se versionan (ver `.gitignore`).
9.  **Nada falla en silencio (2026-12-09).** Un `config.json` inválido, una query SAP inexistente o una caída de HANA **no** deben terminar con `exit 0` simulando "sin datos". `lib/etl_config.py` loguea `[ERROR]` y devuelve `None`; los pipelines acumulan `errors[]` y `lib/etl_cli.py` termina con `exit 1`. En SAP, `raise_on_error=True` (`SapQueryError`) hace rollback del bloque para que el `DELETE` del incremental nunca se commitee sin su recarga. Un tablero que explota no aborta el resto del barrido.
8.  **Exports a Google Sheets: el destino se resuelve por NOMBRE, no por ID.** Las entradas `querygsheet_sap` / `queryexcel_sap` buscan el archivo por `name` + carpeta (`gsheet`) y, si no lo encuentran, `upload_dataframe_to_gsheet` **crea un spreadsheet nuevo** (`lib/gsheet_write.py`) y el pipeline termina con `exit=0`. Por eso **NUNCA se debe renombrar** un archivo gestionado por el ETL: agregar/quitar espacios o cambiar mayúsculas alcanza (Drive ignora mayúsculas, pero NO los espacios). Incidente 2026-12-09: un rename del Sheet de `biciscargapedidos` generó un duplicado silencioso y el negocio dejó de ver datos frescos durante 2 días (ver MEMORIA). Si hace falta renombrar, avisar y actualizar `file_name` en el mismo cambio. **Desde 2026-12-09** el destino se puede fijar con la clave raíz `spreadsheet_id` en el `config.json` del tablero (recomendado en todo export crítico) y `create_if_missing` es `False` en el path `querygsheet_sap`: si el archivo no existe, el export falla con `[ERROR]` y el proceso termina con `exit 1` en vez de crear un duplicado.

## 3. Mapeo de Archivos Críticos

| Funcionalidad | Archivo Principal | Descripción |
| :--- | :--- | :--- |
| **Orquestación** | `lib/etl_cli.py` | Lógica de CLI, Locks y disparador de pipelines. |
| **Configuración** | `lib/etl_config.py` | Descubrimiento de tableros y carga de JSON. |
| **Pipeline SAP** | `lib/etl_sap.py` | El motor multi-empresa y extracción de `OUQR`. |
| **Pipeline Sheets** | `lib/etl_sheets.py` | Manejo de Google Drive, Excels y limpieza de headers. |
| **Pipeline Siomaa** | `lib/etl_siomal.py` | Extracción de API REST y enriquecimiento `siomaavs`. |
| **Pipeline DEPC** | `lib/etl_depc.py` | Extracción de API de pedidos (Motomel). |
| **Pipeline SQL Server** | `lib/etl_sqlserver.py` + `lib/sqlserver_conn.py` | Extracción de bases SQL Server. Conexiones en `ENV_FILES`: `default` (`conf/sqlserver.env`), `imrp` (`conf/imrp.env`) y `wms` (`conf/wms.env`, base `SYNC_PROD` en `172.26.3.9`). En `sqlserver_queries`, `connection` elige la conexión; `sql` es SQL libre y `table`/`view` es atajo para `SELECT * FROM [esquema].[objeto]`. Incremental opcional por query: `"incremental": {"date_column", "lookback_minutes", "start_date"}` (solo al correr con `incremental` en el CLI): watermark `MAX(date_column)` en PG − lookback, `DELETE` del rango + `INSERT` (preserva el histórico). Errores → `errors[]` + `etl_freshness` + `exit 1`. |
| **Pipeline SQLite** | `lib/etl_sqlite.py` | Extracción de bases SQLite locales. |
| **Backfill AD (one-shot)** | `lib/etl_ad_activity.py` + `lib/ad_conn.py` | Extracción LDAP de usuarios/equipos de AD → PostgreSQL externo `activity-user`. Manual (`scripts/ad_activity_backfill.py`), NO está en `etl_cli.py` ni en el scheduler. |
| **PostgreSQL** | `lib/etl_pg.py` | Implementación de `COPY FROM STDIN` y limpieza de tablas. |
| **Validación** | `main_validador.py` | Auditoría de integridad SAP/Sheets vs Postgres. |
| **Conexión SAP** | `lib/sap_conn.py` | Low-level `hdbcli` y reemplazo de parámetros `[%0]`. |

## 4. Troubleshooting y Diagnóstico

*   **Logs**: Los pipelines escriben en `cron_sap.log`, `cron_sheets.log`, `cron_siomal.log`, `cron_inc.log`, `cron_crediticios.log`, `cron_carros.log`, `cron_bicicletas_datos.log`. El scheduler escribe en `cron_scheduler.log`.
*   **Diferencia de datos**: Usar `python main_validador.py <tablero>` para ver en qué columna y empresa está la discrepancia.
*   **Locks trabados**: Si un proceso falla críticamente, el lock en `/srv/etl/.locks/` podría persistir. El sistema lo limpia al instante si el PID está muerto, o por edad a los 90 min (runners export-only: 15 min); también puede hacerse manual.
*   **Queries SAP no encontradas**: Verificar `lib/consultar_queries_empresas.py` para ver si la query existe en el Query Manager de las 4 empresas.
*   **Backfill AD (manual)**: `scripts/ad_activity_backfill.py` imprime a stdout (no escribe `cron_*.log`), usa el lock `.locks/etl_ad_activity.lock` y carga en el PostgreSQL externo `activity-user` (config en `conf/ad.env` y `conf/activity_user.env`). No se valida con `main_validador.py`.

## 5. Cómo agregar una nueva fuente
1.  Crear `lib/etl_<nueva_fuente>.py`.
2.  Registrar el nuevo pipeline en `lib/etl_cli.py` (función `_run_tablero`).
3.  Añadir la sección correspondiente en el `config.json` de los tableros interesados.

## 6. Tableros Especiales

### Tableros Solo Google Sheets
Un tablero puede declarar solo `google_sheets` en su config.json (hoy no hay ninguno activo: `finanzas` se dio de baja el 2026-10-31). En ese caso:
- No requieren conexión SAP ni Siomaa
- No pasan por transformación global de CompanyDB
- Se validan con `main_validador.py <tablero>` comparando Sheets vs PostgreSQL
- Ejemplo de config mínima:
```json
{
  "use_checkpoint": true,
  "google_sheets": [{"document_id": "ID_DEL_SPREADSHEET"}]
}
```

### Tableros Híbridos
Tableros que combinan múltiples fuentes (ej: `contables` tiene `queries` + `google_sheets` + `siomaa_queries` + `depc_queries`; **ya no** `sqlserver_queries` desde 2026-10-30; `ameller` es híbrido desde 2026-11-26 con **5 `queries` SAP** (5ª agregada 2026-11-27: "Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas") + 1 `sqlserver_queries`):
- Se procesan en orden: Google Sheets → Siomaa → DEPC → SQL Server → SQLite → SAP
- Cada fuente actualiza su tabla correspondiente
- Los dependientes Siomaa (`siomaavs`, `tiers`) se actualizan SOLO vía el filtro de fuente `main.py siomaa`; NO hay triggers automáticos (ver §10)

### Tableros Exportadores (SAP → Google Sheets)
Tableros como `crediticios` no tienen `google_sheets` directo sino queries SAP que exportan a Google Sheets via `querygsheet_sap`:
- Ejecutan queries SAP multi-empresa
- Combinan resultados en un DataFrame único
- Suben el resultado como nuevo Google Sheet en Drive
- **Destino:** se resuelve por `file_name` + carpeta (`gsheet`) o, mejor, por la clave raíz `spreadsheet_id` del `config.json` (fija el ID y no depende del nombre). Si el archivo no existe y `create_if_missing` es `False` (default desde 2026-12-09), el export falla con `[ERROR]`, la corrida termina con `exit 1` y **no se crea** un spreadsheet nuevo
- **NO crean tablas PostgreSQL**

### Cache Inteligente de Excel
- Los archivos Excel se cachean en `cache/excel/`
- Se verifica `modifiedTime` contra la versión en Google Drive
- Si el remoto es más nuevo, se fuerza la descarga automáticamente
- Las hojas vacías o sin columnas se saltan silenciosamente

## 7. Validación de Integridad

### Validación SAP
```bash
python main_validador.py ventas  # Compara SAP vs PostgreSQL por empresa
```

### Validación Google Sheets  
```bash
python main_validador.py contables  # Incluye comparación Sheets vs PostgreSQL
```

El validador:
- Obtiene datos frescos desde la fuente
- Calcula sumas y conteos de columnas numéricas
- Compara contra PostgreSQL (tolerancia < 0.01%)
- Reporta discrepancias con detalle de columna y empresa/fuente

## 8. Sistema de Orquestación: Scheduler

El scheduler (`scheduler.py`) es un orquestador interno que reemplaza el crontab tradicional. Se ejecuta vía cron `* * * * *` (cada 60s) y decide qué pipeline ejecutar basado en prioridad y ventanas horarias.

### 8.1 Schedule de Pipelines

> Tabla **parcial** de referencia. El `SCHEDULE` real de `scheduler.py` tiene **66 entradas** (2026-12-09: + freshness_check).
> Historial: 2026-12-07 `contables_iva_compras_06` / `_12` / `_15` (misma query "Iva compras LG" → `iva_compras_lg`, 3 ventanas diarias 06-08 / 12-14 / 15-17, intervalo 86400, prio3, `timeout: 900`, log compartido `cron_contables_iva_compras.log`; full con `atomic_refresh`, 98.038 filas; 62→65); 2026-12-07 `contables_conciliaciones_extractos` y `contables_conciliaciones_mayores` (jobs horarios 3600s/prio3, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_conciliaciones_extractos.log` / `cron_contables_conciliaciones_mayores.log`; snapshots de conciliaciones bancarias no conciliadas en las 4 empresas: extractos 29.912 filas (OBNK BankMatch='0') y mayores contables 127.815 filas (JDT1 ExtrMatch='0'); sin fecha → full; 60→62); 2026-12-04 `contables_pendientes_lg` (job horario 3600s/prio3, 24/7, `main.py contables sap "Pendientes de entrega LG"` → `cron_contables_pendientes_lg.log`; snapshot de OVs abiertas en las 4 empresas, 11.053 filas, sin columna de fecha → full; 59→60); 2026-12-04 `contables_stock_lotes` (job horario 3600s/prio3, 24/7, `main.py contables sap "Stock por LOTES / SERIES"` → `cron_contables_stock_lotes.log`; snapshot de stock por lote/serie, LESA 9.764 + RUTA6 3.041 = 12.805 filas, sin columna de fecha → full; 58→59); 2026-12-04 `contables_planeamiento` y `contables_control_fletes` (jobs horarios 3600s/prio3, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_planeamiento.log` / `cron_contables_control_fletes.log`; queries maestras `OITM` sin columna de fecha → no pueden ir en `contables_inc` y solo se refrescaban en `sap_full`; "Modelo y Codigo Planeamiento" → `Modelo_y_Codigo_Planeamiento`, solo LESA, 2.139 filas; "Motos_Control Fletes" → `Motos_Control_Fletes`, LESA 3.265 + RUTA6 373 = 3.638 filas; 56→58); 2026-11-27 `bicicletas_datos` (tablero export-only nuevo: 10 queries SAP → pestañas del Sheet `Bicicletas-Control Carga de Pedidos`, 3600s/prio3 → `cron_bicicletas_datos.log`) 55→56; 2026-11-27 `ameller` suma una 5ª query SAP ("Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas" → `universo_cobranzas_apertura_valores_retenciones_ofertas`, full; 146.167 filas) **sin job nuevo (SCHEDULE sigue 55)** y `programa_produccion` pasa a lock propio `etl_programa_produccion.lock` (LOCK_MAP 22→23; `ameller` SAP sigue en `etl_sap.lock`; el scheduler sincrónico aún lo bloquea durante `sap_full`); 2026-11-26 `programa_produccion` (`main.py ameller sqlserver`, 600s/prio2/timeout 900 → `cron_ameller.log` COMPARTIDO con `ameller` SAP; Programa de Producción por Línea desde SQL Server IMRP, tabla `programa_produccion_linea`) 54→55; 2026-11-24 `dario_gomez` (full SAP 6 queries + copia full Siomaa, 86400s/prio3, ventana 02-06, timeout 900 → `cron_dario_gomez.log`) 53→54; 2026-11-18 `calidad_series` 3600s/prio3 → **1800s (30 min)/prio2 + `timeout: 900`** (jobs prio3 46→45) para bajar la divergencia del dashboard Metabase 532 (lee la DB `calidad`) con el tablero hermano `series_retenidas_y_en_proceso` (DB 246, misma query); 2026-11-17 `calidad_series` (SAP full "Series" 3600s/prio3 → `cron_calidad.log`) 52→53; 2026-11-11 se documentó `asignaciones_repuestos` (runner export-only JSON 3600s/prio3 → `cron_asignaciones_repuestos.log`); la lista/nota decía 50 pero el código real ya tenía 51 entradas (faltaba `asignaciones_repuestos`) y `contables_aging` llevó el total a 52. 2026-11-05: `contables_aging` (SAP full "Aging" 3600s/prio3 → `cron_contables_aging.log`) 51→52 y `ameller` 49→50; 2026-11-04: `control_stock` 48→49; 2026-11-02: `contables_balance` 47→48; 2026-10-31: baja de `finanzas_sheets` 48→47. Ante duda, el código manda.

| Pipeline | Intervalo | Prioridad | Ventana | Log |
|----------|-----------|-----------|---------|-----|
| contables_inc | 300s (5 min) | 1 | 24/7 | `cron_inc.log` |
| contables_gastosfijos | 3600s (1 hora) | 3 | 24/7 | `cron_contables_gastosfijos.log` |
| contables_precios | 3600s (1 hora) | 3 | 24/7 | `cron_contables_precios.log` |
| contables_tiposcambio | 3600s (1 hora) | 3 | 24/7 | `cron_contables_tiposcambio.log` |
| contables_balance | 3600s (1 hora) | 3 | 24/7 | `cron_contables_balance.log` |
| contables_aging | 3600s (1 hora) | 3 | 24/7 | `cron_contables_aging.log` |
| contables_planeamiento | 3600s (1 hora) | 3 | 24/7 | `cron_contables_planeamiento.log` (SAP full "Modelo y Codigo Planeamiento", solo LESA) |
| contables_control_fletes | 3600s (1 hora) | 3 | 24/7 | `cron_contables_control_fletes.log` (SAP full "Motos_Control Fletes", LESA+RUTA6) |
| contables_stock_lotes | 3600s (1 hora) | 3 | 24/7 | `cron_contables_stock_lotes.log` (SAP full "Stock por LOTES / SERIES", LESA+RUTA6) |
| contables_pendientes_lg | 3600s (1 hora) | 3 | 24/7 | `cron_contables_pendientes_lg.log` (SAP full "Pendientes de entrega LG", 4 empresas) |
| contables_conciliaciones_extractos | 3600s (1 hora) | 3 | 24/7 | `cron_contables_conciliaciones_extractos.log` (SAP full "…No Conciliados Extractos", 4 empresas) |
| contables_conciliaciones_mayores | 3600s (1 hora) | 3 | 24/7 | `cron_contables_conciliaciones_mayores.log` (SAP full "…No Conciliados Mayores Contables", 4 empresas) |
| contables_iva_compras_06 | 86400s (diario) | 3 | 06:00-08:00 | `cron_contables_iva_compras.log` (SAP full "Iva compras LG", 4 empresas; `atomic_refresh`) |
| contables_iva_compras_12 | 86400s (diario) | 3 | 12:00-14:00 | `cron_contables_iva_compras.log` (compartido) |
| contables_iva_compras_15 | 86400s (diario) | 3 | 15:00-17:00 | `cron_contables_iva_compras.log` (compartido) |
| asignaciones_repuestos | 3600s (1 hora) | 3 | 24/7 | `cron_asignaciones_repuestos.log` (runner export-only JSON, LESA/RUTA6/MMSA) |
| calidad_inc | 3600s (1 hora) | 3 | 24/7 | `cron_calidad.log` |
| calidad_full | 86400s (24 horas) | 3 | 24/7 | `cron_calidad.log` (compartido con calidad_inc) |
| calidad_series | 1800s (30 min) | 2 | 24/7 | `cron_calidad.log` (compartido con calidad_inc/calidad_full; full atómico de las 2 tablas de Series, timeout 900) |
| sheets | 1800s (30 min) | 2 | 24/7 | `cron_sheets.log` |
| crediticios | 3600s (1 hora) | 3 | 24/7 | `cron_crediticios.log` |
| transporteplanta | 3600s (1 hora) | 3 | 24/7 | `cron_transporteplanta.log` |
| gestioncompras | 3600s (1 hora) | 3 | 24/7 | `cron_gestioncompras.log` |
| sap_full | 28800s (8 horas) | 4 | 24/7 | `cron_sap.log` (timeout 7200, max_delay 7200) |
| siomaa | 86400s (24 horas) | 3 | 00:00-06:00 | `cron_siomal.log` |
| dario_gomez | 86400s (24 horas) | 3 | 02:00-06:00 | `cron_dario_gomez.log` (full SAP 6 queries LESA/RUTA6 + copia full Siomaa, timeout 900) |
| bicicletas_datos | 3600s (1 hora) | 3 | 24/7 | `cron_bicicletas_datos.log` (export-only 10 queries SAP → pestañas del Sheet `Bicicletas-Control Carga de Pedidos`; `query_aliases` para `Entrega por series`) |
| carros | 1800s (30 min) | 3 | 24/7 | `cron_carros.log` |
| contables_depc | 1800s (30 min) | 3 | 24/7 | `cron_contables_depc.log` |
| control_stock | 3600s (1 hora) | 3 | 24/7 | `cron_control_stock.log` |
| ameller | 3600s (1 hora) | 3 | 24/7 | `cron_ameller.log` |
| programa_produccion | 600s (10 min) | 2 | 24/7 | `cron_ameller.log` (compartido con `ameller`; `main.py ameller sqlserver`, timeout 900, lock propio `etl_programa_produccion.lock` desde 2026-11-27) |
| freshness_check | 3600s (1 hora) | 3 | 24/7 | `cron_freshness.log` (`scripts/freshness_check.py`: lee `etl_freshness` de cada DB; exit 1 si una tabla supera 26h de proceso o 3d de dato) |
| bicicletas_inc | 86400s (24 horas) | 3 | 01:00-06:00 | `cron_bicicletas.log` (SAP incremental; ventana 01-06 desde 2026-12-11: sin ventana quedaba al final del SCHEDULE y podía pasar días sin correr) |

### 8.2 Mecanismo
- **Lock único**: `etl_scheduler.lock` evita ejecuciones concurrentes
- **Estado persistente**: `scheduler_state.json` guarda timestamps de última ejecución
- **Pipeline por tick**: Solo ejecuta el pipeline más prioritario que esté "dueño" y en ventana
- **Prioridad absoluta (2026-10-30)**: primero tareas con `window` vencida, luego con `max_delay`
  vencido, luego el overdue guard (ratio >= 2x) y recién después la prioridad numérica; el tick
  budget no corta tareas urgentes.
- **Sellado de `last_run`**: tareas con ventana se sellan al INICIO; sin ventana al FIN.
- **Respiro**: 30s entre pipelines para evitar sobrecarga

## 9. Sistema de Monitoreo

El directorio `monitor/` contiene un sistema de watchers en tiempo real:
- `log_watcher.py`: Lee logs en vivo, detecta eventos (INICIO, EXTRAYENDO_SAP, CARGANDO_PG, FIN_EXITO)
- `run_watcher.py`: Orquestador de watchers por pipeline
- `backend/`: Backend FastAPI para recibir eventos vía webhook
- `database.py`: SQLite con historial de sincronizaciones (`sync_run`, `tablero_run`, `query_run`)

### 9.1 Frescura por tabla (`etl_freshness`)
Cada carga (SAP, Sheets, Siomaa, DEPC, SQL Server, SQLite) registra en la DB del tablero la tabla `etl_freshness` (`lib/etl_pg.py::record_load`):
`last_attempt_at`, `last_success_at` (no se pisa con errores), `last_status`, `rows_last`, `max_date`
(fecha máxima del dato, cuando la query tiene `incremental.date_column`) y `error`.
`etl_freshness` está protegida de `sync_database_tables()` (no se dropea como tabla obsoleta).
El job `freshness_check` corre cada hora y compara contra el SLO, saliendo con `exit 1` para que el
monitor lo detecte. El SLO se define por clase en el `config.json` del tablero:
`"freshness_class": "operativo"` (6h proceso / 3d dato), `"gerencial"` (26h / 3d, default) o
`"maestro"` (72h / 7d); se puede afinar por tablero con `"freshness": {"max_age_hours": N,
"max_data_days": M}`. Precedencia: CLI > `freshness` > `freshness_class` > default. Es la métrica que distingue "el proceso
corrió" de "el dato está fresco" (caso `repuestos`, que corría en 0s sin cargar nada).
**Override 2026-12-11:** `contables`, `transportes` y `ventas` llevan `"freshness": {"max_age_hours": 10}` porque
varias de sus tablas se refrescan SOLO en `sap_full` (cada 8 h) y con el SLO `operativo` de 6 h alertaban ~2 h
por ciclo sin que hubiera falla (15 tablas: stocks, intercompany, pendientes de entrega, etc.). Con 10 h se cubre
el intervalo de 8 h + demora del scheduler; el resto de las tablas de esos tableros se sigue refrescando cada hora.

**Notificaciones (opcional, sin secretos en el repo):** `lib/notify.py` envía las alertas por
webhook (`NOTIFY_WEBHOOK`) o SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`,
`SMTP_STARTTLS`, `SMTP_SSL`, `ALERT_FROM`, `ALERT_TO`) leídas de `conf/notify.env` (gitignored).
Hay throttle: la misma alerta no se repite antes de 6h; cuando vuelve a `[OK]` se envía un único
mensaje de recuperación. Sin canal configurado, el job solo deja el reporte en `cron_freshness.log`
(`--no-notify` fuerza ese modo).

## 10. Actualización de Dependientes (Siomaa → Tiers → Siomaavs)

Cuando se cargan datos de `Patentamientos` desde la API Siomaa, los tableros dependientes se actualizan **vía filtro de fuente** (`main.py siomaa`), no mediante triggers automáticos:

1. `main.py siomaa` (filtro de fuente) actualiza en un solo run:
   - `siomaa.patentamientos` (API incremental)
   - `tiers.patentamientos_tiers` (2209 filas)
   - `siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA` (enriquecimiento VINNES + export Drive)

Los triggers `_trigger_siomaavs_update()` / `_trigger_tiers_update()` **YA NO EXISTEN** en el código (grep 0 matches). Los dependientes solo se actualizan vía el filtro de fuente `siomaa` o manualmente con `main.py tiers siomaa incremental`.

**Nota**: `tiers_inc` (scheduler, `main.py tiers sap incremental`) solo toca fuente SAP — **NO** actualiza `tiers.patentamientos_tiers`. Para eso debe correr `main.py siomaa` diario en ventana 00:00-06:00.

## 11. Comandos de Ejecución Comunes

| Comando | Descripción |
|---------|-------------|
| `python main.py` | Ejecuta todos los tableros |
| `python main.py sap` | Solo pipeline SAP |
| `python main.py sheets` | Solo pipeline Google Sheets |
| `python main.py siomaa` | Solo pipeline Siomaa API |
| `python main.py <tablero>` | Tablero específico (todas sus fuentes) |
| `python main.py <tablero> sap` | Tablero filtrado por fuente |
| `python main.py <tablero> sap incremental` | Tablero en modo incremental |
| `python main_validador.py <tablero>` | Valida integridad del tablero |
| `python scheduler.py` | Arranca el scheduler manualmente |

## 12. Sincronización Incremental

### Modo Incremental
- Activado con: `python main.py contables sap incremental` (o vía scheduler como `contables_inc`)
- Solo ejecuta queries que tengan `"incremental": {"lookback_days": N}` en config.json
- Usa `lookback_days` para determinar rango de fechas retroactivo
- **Deduplicación**: Antes de insertar, elimina registros del rango de fechas via `DELETE WHERE date_column BETWEEN`
- INSERT con `append` en lugar de `replace` para preservar datos existentes
- Queries sin config `incremental` se saltan silenciosamente

### Configuración en config.json:
```json
{
  "queries": [
    {
      "query": "Reporte de Gestión Ventas",
      "table_name": "reporte_gestion_ventas",
      "incremental": {"lookback_days": 2}
    }
  ]
}
```

### Casos Especiales:
- Queries sin `incremental` se saltan en modo incremental
- `PENDIENTES DE ENTREGA` no tiene parámetros SAP [%0]/[%1] → solo full load
- Queries con `incremental.run_separate: true` (2026-10-08, primer uso en el repo: Gastos Fijos de contables) se saltan en el barrido incremental SIN filtro de query (log "programada por separado (run_separate)") y corren por su propio job horario (`contables_gastosfijos`, cada 1h)
- En modo incremental se puede filtrar por query: `python main.py <tablero> <fuente> incremental "<filtro query>"` (args[3], 2026-10-08) — con filtro seteado NO se aplica el skip por run_separate
- Lock: el del tablero (ej. `.locks/etl_contables.lock` para `main.py contables sap incremental`) con expiración por edad de 90 min desde 2026-12-04 (antes 15; PID muerto → liberación inmediata)

## 13. Git / Gitea — Configuración y Push (para que «no falle» cada commit)

El repo vive en `https://gitea.lesa.ba/aabeijon/ETL.git` (rama `master`). El push por HTTPS exige credenciales HTTP.

### Credenciales (NO versionadas)
- El token se guarda en `/srv/etl/conf/gitea.env` (directorio `conf/` está en `.gitignore` → **nunca** se versiona). Permisos `600`.
  Variables esperadas:
  ```
  GITEA_USER=aabeijon
  GITEA_TOKEN=<token de acceso personal de Gitea>
  ```
- El credential helper es `/srv/etl/conf/gitea_cred_helper.sh` (permisos `700`). Lee el token de `conf/gitea.env` **en tiempo de ejecución** para no exponerlo en `git config`, en el historial de comandos ni en los procesos del push.
- Registrado globalmente:
  ```
  git config --global credential.https://gitea.lesa.ba.helper '!/srv/etl/conf/gitea_cred_helper.sh'
  ```
  (Si en otra máquina no está registrado, re-ejecutar ese comando. La lectura remota `git ls-remote` funciona anónimo; el **push** necesita el helper.)

### Flujo de commit/push (regla de oro con aprobación humana)
1. Nunca commitear/pushear sin OK explícito del humano.
2. Antes de commitear: `git status --short`, `git diff`, `git log --oneline -10`; stagear solo los archivos intencionales (nunca secretos `conf/`, `monitor/.env`, logs, `*.db`, `cache/`, `exports/`).
3. Backup opcional de cambios sin trackear si hay dudas de pérdida:
   ```
   git diff > /tmp/opencode/backup_git/diff_$(date +%Y%m%d_%H%M).patch
   tar -czf /tmp/opencode/backup_git/untracked_$(date +%Y%m%d_%H%M).tgz <archivos_untracked>
   ```
4. Commit con mensaje claro (estilo del repo: `fix(scope):`, `feat(scope):`, `chore:`).
5. Push: `git push origin master`. Si falla con `could not read Username`, el helper no está registrado → re-ejecutar paso de registro o verificar `conf/gitea.env`.

### Nota histórica (2026-09-08)
- El push `87adaf9..68ada31` quedó bloqueado por falta de credenciales. Se resolvió con `conf/gitea.env` + helper `conf/gitea_cred_helper.sh`. Antes de esa fecha no había token persistente en el repo.