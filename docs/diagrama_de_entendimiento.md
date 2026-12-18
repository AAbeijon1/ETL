# Diagrama de Entendimiento Completo del Sistema ETL

## 1. PUNTOS DE ENTRADA (Entry Points)

El sistema tiene 3 entry points del ETL + 1 entry point ONE-SHOT MANUAL (backfill AD, fuera de la orquestación; 2026-11-03). Cada uno detecta el "motor" de ejecución según los argumentos recibidos:

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                  PUNTOS DE ENTRADA DEL SISTEMA                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRY POINT 1: CRON (scheduler.py)                                                       │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  $ python scheduler.py                                                              │  │    │
│  │  │  $ python scheduler.py --dry-run    (modo simulación, no ejecuta nada)               │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  │  Archivo: /srv/etl/scheduler.py                                                           │    │
│  │  Disparador: cron * * * * * (cada 60 segundos)                                            │    │
│  │                                                                                           │    │
│  ├───────────────────────────────────────────────────────────────────────────────────────────┤    │
│  │  ENTRY POINT 2: CLI DIRECTO (main.py)                                                     │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  $ python main.py                           → Todos los tableros, todas las fuentes  │  │    │
│  │  │  $ python main.py sap                       → Solo fuente SAP                        │  │    │
│  │  │  $ python main.py sheets                    → Solo fuente Google Sheets              │  │    │
│  │  │  $ python main.py siomaa                    → Solo fuente Siomaa API                 │  │    │
│  │  │  $ python main.py depc                      → Solo fuente DEPC API                   │  │    │
│  │  │  $ python main.py sqlserver                 → Solo fuente SQL Server                 │  │    │
│  │  │  $ python main.py sqlite                    → Solo fuente SQLite                     │  │    │
│  │  │  $ python main.py ventas                    → Tablero específico "ventas"             │  │    │
│  │  │  $ python main.py contables sap             → Tablero, solo fuente SAP               │  │    │
│  │  │  $ python main.py contables sap incremental → Tablero, modo incremental              │  │    │
│  │  │  $ python main.py contables sap incremental "Gastos Fijos" → Incr.+filtro query      │  │    │
│  │  │  $ python main.py ventas "DocDate"          → Tablero, filtro por nombre de query    │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  │  Archivo: /srv/etl/main.py → lib/etl_cli.py::run()                                        │    │
│  │  ⚠ (2026-08-31) "main.py siomaa" es FILTRO DE FUENTE: recorre TODOS los tableros con      │    │
│  │     siomaa_queries (+ siomaa, siomaavs) → actualiza siomaa→tiers→siomaavs en un run.      │    │
│  │                                                                                           │    │
│  ├───────────────────────────────────────────────────────────────────────────────────────────┤    │
│  │  ENTRY POINT 3: VALIDADOR (main_validador.py)                                             │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  $ python main_validador.py                  → Todos los tableros                    │  │    │
│  │  │  $ python main_validador.py ventas           → Tablero específico                    │  │    │
│  │  │  $ python main_validador.py sap              → Filtra por fuente SAP                 │  │    │
│  │  │  $ python main_validador.py sheets           → Filtra por fuente Sheets              │  │    │
│  │  │  $ python main_validador.py siomaa           → Filtra por fuente Siomaa              │  │    │
│  │  │  $ python main_validador.py depc             → Filtra por fuente DEPC                │  │    │
│  │  │  $ python main_validador.py sqlserver       → Filtra por fuente SQL Server           │  │    │
│  │  │  $ python main_validador.py sqlite          → Filtra por fuente SQLite                │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  │  Archivo: /srv/etl/main_validador.py                                                       │    │
│  │  (2026-08-14) Validador ÚNICO reescrito: valida 6 fuentes vs PG (ver Sección 9)        │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ├───────────────────────────────────────────────────────────────────────────────────────────┤    │
│  │  ENTRY POINT 4: ONE-SHOT MANUAL — BACKFILL AD (NO scheduler, NO etl_cli)                  │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  $ python scripts/ad_activity_backfill.py --check                                   │  │    │
│  │  │  $ python scripts/ad_activity_backfill.py --dry-run                                 │  │    │
│  │  │  $ python scripts/ad_activity_backfill.py --from 2026-10-01 --to 2026-10-31         │  │    │
│  │  │  $ python scripts/ad_activity_backfill.py --validate [--include-all] [--sample N]   │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  │  Archivo: /srv/etl/scripts/ad_activity_backfill.py → lib/etl_ad_activity.py              │    │
│  │  Origen: Active Directory (LDAPS 636, DCs dc1/dc2/dc3/dc6, dominio lesa.ba)               │    │
│  │  Destino: PostgreSQL EXTERNO DB "activity-user" (docker-dev.lesa.ba:5432)                  │    │
│  │  ⚠ NO integrado a etl_cli.py, scheduler.py ni tableros/*/config.json (backfill manual).    │    │
│  │  ⚠ Solo estado de cuentas + aproximación de último acceso; NO eventos 4624/4625/4634,      │    │
│  │    sesiones RDP/interactivas ni accesos a shares (eso requiere Security Event Log/WinRM).  │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

> **NOTA (2026-08-03, análisis exhaustivo):** La lista de fuentes del CLI es:
> `sap`, `sheets`, `siomaa`, `depc`, `sqlserver`, `sqlite`, `cifs` (share SMB) y `sap_incremental`
> (verificado en `lib/etl_cli.py`). El flag `use_checkpoint` aparece en los config.json de
> algunos tableros pero **NO está implementado** (no hay lógica que lo lea).
>
> **NOTA (2026-11-24, tableros export-only):** `python main.py <tablero>` **NO ejecuta** los
> tableros export-only (runner). Caso concreto: `python main.py asignaciones_repuestos` termina
> sin hacer nada y exit=0, porque `lib/etl_cli.py` recorre las claves del config (`queries`,
> `google_sheets`, `siomaa_queries`, ...) y estos configs solo tienen
> `query` / `drive_folder_id` / `file_name` (sin `queries`, sin `table_name`). El entrypoint
> correcto de estos tableros es el **runner** (`python scripts/<tablero>_runner.py`) o el
> **scheduler** (job homónimo). Renombrar el JSON de Drive o la query en SAP **NO** cambia el
> entrypoint: si el JSON no trae datos, el problema está en el `query` del config vs. el nombre
> real de la query en el Query Manager.
>
> **NOTA (2026-09-30, actualizado 2026-12-04):** El ENTRY POINT 1 (cron → scheduler.py) ganó pipelines:
> SCHEDULE = **70 entradas** (2026-12-18: + `dario_gomez_pendientes`, `dario_gomez_asignaciones`, `dario_gomez_ventas` y `dario_gomez_facturacion` — 4 jobs de refresco PARCIAL por query: `main.py dario_gomez sap "PENDIENTES DE ENTREGA"` / `"Qy Asignaciones (OV + Ofertas)"` / `"INFORME DE VENTAS"` / `"INFORME DE FACTURACION"`, `interval: 14400` (4 h), prio3, `timeout: 900`, SIN ventana (24/7) → log COMPARTIDO `cron_dario_gomez.log` y lock COMPARTIDO `etl_dario_gomez.lock` (entrypoint `dario_gomez` en LOCK_MAP). El job diario `dario_gomez` (86400s, prio3, ventana 02-06, `main.py dario_gomez`) se mantiene para Siomaa patentamientos + VINES + stock + refresco full diario. Motivo: la API key Metabase "Dario_Gomez" (DB 265 → PG `dario_gomez`) consulta las tablas 1105 `PENDIENTES_DE_ENTREGA`, 1106 `qy_asignaciones_ov_ofertas`, 1114 `informe_de_ventas` y 1115 `informe_de_facturacion`, que solo se refrescaban con el job diario 02-06 (atraso de hasta 1 día). 66→70 (verificado por import de `scheduler.py`); 2026-12-09: + `freshness_check` 3600s/prio3/timeout300 → cron_freshness.log (frescura por tabla, SLO por clase); 65→66; 2026-12-07: + `contables_iva_compras_06` / `_12` / `_15` — 3 ventanas diarias 06-08 / 12-14 / 15-17 sobre la MISMA query "Iva compras LG" → `iva_compras_lg` (full con `atomic_refresh`; 98.038 filas: LESA 76.462 · RUTA6 7.293 · MELL 2.381 · MMSA 11.902), intervalo 86400, prio3, `timeout: 900`, log compartido `cron_contables_iva_compras.log`; 62→65; 2026-12-07: + `contables_conciliaciones_extractos` y `contables_conciliaciones_mayores` — jobs horarios 3600s/prio3, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_conciliaciones_extractos.log` / `cron_contables_conciliaciones_mayores.log`; snapshots de conciliaciones bancarias NO conciliadas en las 4 empresas: extractos `OBNK` con `BankMatch='0'` (29.912 filas) y mayores contables `JDT1` con `ExtrMatch='0'` (127.815 filas); sin fecha → full; 60→62; 2026-12-04: + `contables_pendientes_lg` — job horario 3600s/prio3, 24/7, `main.py contables sap "Pendientes de entrega LG"` → `cron_contables_pendientes_lg.log`; snapshot `pendientes_de_entrega_lg` (4 empresas, 11.053 filas), sin fecha → full; 59→60; 2026-12-04: + `contables_stock_lotes` — job horario 3600s/prio3, 24/7, `main.py contables sap "Stock por LOTES / SERIES"` → `cron_contables_stock_lotes.log`; snapshot `stock_por_lotes_series` (LESA 9.764 + RUTA6 3.041 = 12.805 filas), sin fecha → full; 58→59; 2026-12-04: + `contables_planeamiento` y `contables_control_fletes` — jobs horarios 3600s/prio3, 24/7, `main.py contables sap "<filtro>"` para las 2 queries nuevas del tablero `contables`: "Modelo y Codigo Planeamiento" → `Modelo_y_Codigo_Planeamiento` (SOLO LESA, 2.139 filas) y "Motos_Control Fletes" → `Motos_Control_Fletes` (LESA 3.265 + RUTA6 373 = 3.638 filas; no existe en MELL/MMSA) → `cron_contables_planeamiento.log` y `cron_contables_control_fletes.log`; 56→58; son maestros `OITM` SIN columna de fecha → NO pueden ir en `contables_inc` (incremental): el job de 5 min las saltea con "[SKIP] no tiene configuración incremental" y solo se refrescaban en `sap_full` (cada 8 h); ver §3.1, §5 y §8; 2026-11-27: + `bicicletas_datos` — tablero export-only nuevo, 10 `querygsheet_sap` → pestañas del Sheet `Bicicletas-Control Carga de Pedidos` (misma spreadsheet de `biciscargapedidos`), 3600s/prio3, 24/7 → `cron_bicicletas_datos.log`; 55→56; usa `query_aliases` y NO crea tablas PostgreSQL; ver §3.14; 2026-11-27: el tablero `ameller` suma una 5ª query SAP "Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas" → `universo_cobranzas_apertura_valores_retenciones_ofertas`, **sin job nuevo**; además `programa_produccion` pasa a lock propio `etl_programa_produccion.lock` — ver §4; 2026-11-26: + `programa_produccion` — `main.py ameller sqlserver` (Programa de Producción por Línea, SQL Server IMRP) cada 600s/prio2/timeout 900 → `cron_ameller.log` COMPARTIDO con `ameller` SAP; 54→55; ver §3.12; 2026-11-24: + `dario_gomez` — `main.py dario_gomez` full diario de las 6 queries
> SAP del tablero (solo LESA/RUTA6) + copia full de `siomaa.patentamientos`, 86400s/prio3, ventana
> 02:00-06:00, `timeout: 900` → `cron_dario_gomez.log`; lock propio `etl_dario_gomez.lock`, watcher
> `DarioGomezWatcher` y bloque logrotate; 53→54. Se ubicó después de `siomaa` (00-06) y `sap_full`
> (~00:10-00:40) para no solaparse con la ventana SAP pesada; ver §3.13, §4, §5, §9 y §10;
> 2026-11-17: + `calidad_series` — `main.py calidad sap "Series"` FULL de las
> 2 tablas de Series de calidad → `cron_calidad.log` COMPARTIDO con `calidad_inc`/`calidad_full`
> (lock `etl_calidad.lock`, sin watcher nuevo); insertado tras `calidad_full`; 52→53. Motivo: las tablas
> de Series eran full-load y solo se refrescaban 1 vez/día (~05:05) → hasta 24 h de atraso; el filtro
> "Series" no toca la tabla de transferencias. **2026-11-18: `calidad_series` pasó de 3600s/prio3 a
> 1800s (30 min)/prio2 + `"timeout": 900`** (jobs prio3 46→45): el dashboard Metabase 532 "Series
> retenidas y en proceso planta" lee la DB `calidad` y divergía hasta ~68 min del tablero hermano
> `series_retenidas_y_en_proceso` (DB 246), que corre la MISMA query en otro job; con 30 min la
> divergencia baja (cadencia efectiva ~35-45 min por saturación del scheduler). Verificado en producción:
> 09:18:01 el scheduler ejecutó `calidad_series (cada 1800s)` OK. 2026-11-05: + `contables_aging` — SAP full "Aging" (2 queries "Aging de clientes LG"/"Aging de proveedores LG", 4 empresas) → `cron_contables_aging.log`; 51→52. ⚠ El conteo real previo era 51: la nota histórica decía 50 porque omitía `asignaciones_repuestos`. 2026-11-05: + `ameller` — SAP full "Historia de Cta. Cte." (4 empresas) → `cron_ameller.log`; 49→50; ver Sección 2.1. 2026-11-04: + `control_stock` — SAP full "Stock x almacén motos" (2026-11-05; antes "Almacenes de Tránsito: control de stock") → `cron_control_stock.log`; 48→49. 2026-11-02: + `contables_balance` — SAP full "Balance Provisional" →
> `cron_contables_balance.log`; 47→48; ver Sección 2.1. 2026-10-31: **eliminado `finanzas_sheets`** al dar de baja el tablero `finanzas`
> — 48→47; ver Sección 2.1. + `calidad_full` 2026-10-30 — `main.py calidad sap` FULL, 86400s/prio3,
> log `cron_calidad.log` COMPARTIDO con `calidad_inc` para que el watcher existente lo monitoree; + `maestros` 2026-09-30 — SAP full 13 queries → `cron_maestros.log`,
> insertado entre compras_inc y comex_inc; + `pendientes_entrega_motos_jt` 2026-09-28,
> runner export-only JSON → `cron_pendientes_entrega_motos_jt.log`; + `pendientes_repuestos`
> 2026-10-08, runner export-only JSON "Pendientes Repuestos - OV+OFV+REM" (query renombrada el
> 2026-11-04; antes "Pendientes Repuestos - OV+OFV") →
> `cron_pendientes_repuestos.log`; + `ventas_pendientes`/`ventas_facturacion` 2026-10-27 —
> pedido de Agustín, ver Sección 2.1 (⚠ el job `carros_inc` documentado en esa sesión NO
> existe en el código real: la frescura de Pedidos_Detalle cada 30 min se implementó
> cambiando `carros` y `contables_depc` de 14400s a 1800s — drift corregido); +
> `contables_precios` 2026-10-30 — SAP full "Lista de precios" (2 queries) →
> `cron_contables_precios.log`; + `contables_tiposcambio` 2026-10-30 — SAP full
> "Tipos de cambio" (solo LESA) → `cron_contables_tiposcambio.log`; + `contables_balance`
> 2026-11-02 — SAP full "Balance Provisional" (4 empresas, parámetros [%0]/[%1], salida
> agregada por cuenta sin columna de fecha) → `cron_contables_balance.log`; + `imrp` 2026-10-30 —
> SQL Server fuente IMRP (base Motomel, tabla `takt_time`) → `cron_imrp.log`, ver Sección 2.1).
> **2026-10-31 (baja de tablero):** se eliminó el job `finanzas_sheets` de `scheduler.py`
> (SCHEDULE 48→47, estado 47), `tableros/finanzas/`, `docs/tablero-finanzas.md`, los watchers
> `monitor/watchers/finanzas.py` y `finanzas_sheets.py` (33→32 watchers) y el bloque logrotate de
> `cron_finanzas.log`. La base PostgreSQL `finanzas` NO se borró: queda huérfana (el ETL ya no la usa).
> Los scripts `scripts/diagnose_finanzas*.py` NO se tocaron.
> **2026-10-30 (fixes de scheduler):** `sap_full` ahora tiene `"max_delay": 7200` (deadline duro
> intervalo + 2h); la selección prioriza tareas con `window` vencida, luego `max_delay` vencido,
> luego el overdue guard, y el presupuesto del tick NO corta tareas urgentes. Para tareas con
> ventana, `last_run` se sella al INICIO (así no pierden la ventana del día siguiente si terminan
> después de `window.end`); para el resto se sella al FIN. Orden de ventanas:
> `(priority, window.end, span)` (javi span 1h gana a siomaa span 6h en empate end=06:00).
> Ver Secciones 2.1, 4, 5, 8, 9 y 10.
>
> **NOTA (2026-11-03, entry point ONE-SHOT AD):** `scripts/ad_activity_backfill.py` es un backfill
> MANUAL histórico, NO un pipeline del ETL: no está registrado en `lib/etl_cli.py`, no está en
> `scheduler.py` y no depende de `tableros/*/config.json`. Se ejecuta a mano, usa su propio lock
> `.locks/etl_ad_activity.lock` y escribe a un PostgreSQL EXTERNO dedicado (DB `activity-user` en
> docker-dev.lesa.ba:5432) con tablas `ad_extract_run`, `ad_users_oct2026`, `ad_computers_oct2026`
> y la consolidada `ad_actividad_oct2026`.
> Lo implementa `lib/etl_ad_activity.py` (extracción/consolidación/carga) sobre `lib/ad_conn.py`
> (LDAP con `ldap3`). **Límite:** LDAP entrega estado de cuentas y aproximación de último acceso
> (`lastLogon` por DC + `lastLogonTimestamp` con granularidad ~9-14 días), pero NO eventos
> 4624/4625/4634, sesiones RDP/interactivas ni accesos a archivos/shares; para eso haría falta
> Security Event Log (WinRM 5985 abierto en los DCs) o auditoría de objetos. Ver Sección 3.11.

---

## 2. DIAGRAMA DE DETECCIÓN DEL MOTOR (Árbol de Decisión Completo)

### 2.1 Entry Point: CRON → scheduler.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                         DETECCIÓN DEL MOTOR: SCHEDULER.PY                                         │
│                         (Ejecutado por cron * * * * * cada 60s)                                   │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  INICIO: scheduler.py::main()                                                              │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ ¿--dry-run en sys.argv?                                                                  │
│    │     ├─▶ SÍ → salta check_lock(), no escribe lock, ejecuta en seco                          │
│    │     └─▶ NO → continúa                                                                      │
│    │                                                                                             │
│    ├─▶ check_lock() → LOCK_FILE = .locks/etl_scheduler.lock                                     │
│    │     ├─▶ ¿Lock file existe?                                                                 │
│    │     │     ├─▶ NO → lock libre, continuar                                                    │
│    │     │     └─▶ SÍ → leer contenido "{PID}|{timestamp}"                                      │
│    │     │           ├─▶ ¿PID sigue vivo? (os.kill(pid, 0))                                     │
│    │     │           │     ├─▶ SÍ → bloquear SIEMPRE → "Otro scheduler ejecutándose" → EXIT(0)          │
│    │     │           │     └─▶ NO → "Proceso muerto, eliminando lock..." → unlink, continuar    │
│    │     │           ├─▶ NOTA (fix P3 2026-07-31): la expiración por edad (>60 min)                                                │
│    │     │           │     └─▶ ya NO existe: con PID vivo se bloquea SIEMPRE; la edad solo                                            │
│    │     │           └─▶ ¿Formato inválido? → unlink, continuar                                 │
│    │                                                                                             │
│    ├─▶ acquire_lock() → escribe "{PID}|{timestamp}" en .locks/etl_scheduler.lock               │
│    │                                                                                             │
│    ├─▶ load_state() → lee .locks/scheduler_state.json                                           │
│    │     └─▶ ¿Archivo existe y es JSON válido?                                                  │
│    │           ├─▶ SÍ → carga timestamps de última ejecución por pipeline                        │
│    │           └─▶ NO → inicializa todo a 0.0                                                    │
│    │                                                                                             │
│    │     ├─▶ POR CADA pipeline en SCHEDULE (el código real tiene 65 pipelines — ver NOTA al final del bloque):                                             │
│    │     ├── 1.  contables_inc       (300s,   prio=1, ventana=24/7)                             │
│    │     ├── 2.  sheets              (1800s,  prio=2, ventana=24/7)                             │
│    │     ├── 3.  contables_siomaa    (600s,   prio=2, ventana=24/7)                             │
│    │     ├── 4.  contables_gastosfijos (3600s, prio=3, ventana=24/7) ▲ 2026-10-08: SAP incremental "Gastos Fijos" (run_separate) → cron_contables_gastosfijos.log   │
│    │     ├── 5.  stockmotos          (600s,   prio=2, ventana=24/7)                             │
│    │     ├── 6.  asignaciones_magny  (600s,   prio=2, ventana=24/7)                             │
│    │     ├── 7.  crediticios         (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 8.  ventas_inc          (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 9.  transportes_inc     (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 10. transportes_sqlserver (3600s, prio=3, ventana=24/7)                    │    │
│    │     ├── 11. transportes_sqlite    (3600s, prio=3, ventana=24/7)                    │    │
│    │     ├── 12. imrp                (3600s, prio=3, ventana=24/7)  ▲ 2026-10-30: NUEVO main.py imrp sqlserver (full replace) → cron_imrp.log; fuente SQL Server IMRP (base Motomel, dbo.LINEAMODELOTIEMPO+MODELO+SECTORES) → tabla takt_time (334 filas, 3 sin match por INNER JOIN) │
│    │     ├── 13. calidad_inc         (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 14. vendedores_inc      (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 15. unificacion_inc     (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 16. series_inc          (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 17. repuestos_inc       (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 18. compras_inc         (10800s, prio=3, ventana=24/7)  ▲ 2026-12-10: 3 queries SAP → PG (3ª "Entrada de mercadería + Pedido+ Solped" → Entrada_de_mercaderia_Pedido_Solped, 47.726 filas); antes 3600s      │
│    │     ├── 19. maestros            (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 20. comex_inc          (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 21. sap_full            (28800s, prio=4, ventana=24/7, timeout=7200, max_delay=7200) ▲ 2026-10-30: max_delay=7200 = deadline duro (intervalo + 2h)   │
│    │     ├── 22. siomaa              (86400s, prio=3, ventana=00:00-06:00)   ▲ fix 2026-08-25: pasó de prio=5 a 3 (starvation)   │
│    │     ├── 22b. dario_gomez        (86400s, prio=3, ventana=02:00-06:00, timeout=900)  ▲ 2026-11-24: NUEVO main.py dario_gomez (6 SAP full LESA/RUTA6 + copia full Siomaa) → cron_dario_gomez.log; lock propio etl_dario_gomez.lock; entrada 23 del SCHEDULE real (se rotula 22b para no renumerar) │
│    │     ├── 22c. dario_gomez_pendientes   (14400s, prio=3, timeout=900, sin ventana)  ▲ 2026-12-18: NUEVO main.py dario_gomez sap "PENDIENTES DE ENTREGA" (refresco parcial 4 h) → cron_dario_gomez.log COMPARTIDO + etl_dario_gomez.lock; tabla PENDIENTES_DE_ENTREGA (Metabase tabla 1105, DB 265) │
│    │     ├── 22d. dario_gomez_asignaciones  (14400s, prio=3, timeout=900, sin ventana)  ▲ 2026-12-18: NUEVO main.py dario_gomez sap "Qy Asignaciones (OV + Ofertas)" → cron_dario_gomez.log COMPARTIDO + etl_dario_gomez.lock; tabla qy_asignaciones_ov_ofertas (Metabase tabla 1106) │
│    │     ├── 22e. dario_gomez_ventas        (14400s, prio=3, timeout=900, sin ventana)  ▲ 2026-12-18: NUEVO main.py dario_gomez sap "INFORME DE VENTAS" → cron_dario_gomez.log COMPARTIDO + etl_dario_gomez.lock; tabla informe_de_ventas (Metabase tabla 1114) │
│    │     ├── 22f. dario_gomez_facturacion   (14400s, prio=3, timeout=900, sin ventana)  ▲ 2026-12-18: NUEVO main.py dario_gomez sap "INFORME DE FACTURACION" → cron_dario_gomez.log COMPARTIDO + etl_dario_gomez.lock; tabla informe_de_facturacion (Metabase tabla 1115) │
│    │     ├── 23. auditoria           (3600s,  prio=3, ventana=24/7)  ▲ 2026-10-08: +4 queries "(Tablero INV)"; 2026-12-16: +2 Aging (Socks / Stocks SERIADOS) → 21 queries total   │
│    │     ├── 24. siomaa_full         (604800s, prio=4, ventana=00:00-06:00, timeout=7200)  ▲ 2026-10-01: runner semanal de full reload de la cadena Siomaa → cron_siomaa_full.log   │
│    │     ├── 25. carros              (1800s,  prio=3, ventana=24/7)  ▲ 2026-10-27: pasó de 14400s a 1800s (30 min, full DEPC) — la frescura de Pedidos_Detalle se implementó así; NO existe job "carros_inc" separado (drift corregido 2026-10-30)│
│    │     ├── 26. transporteplanta    (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 27. gestioncompras      (3600s,  prio=3, ventana=24/7)  ▲ 2026-11-12: 3 querygsheet_sap → DATOS_METABASE con 3 pestañas + 2 JSON en la misma carpeta Drive (DATOS_METABASE.json = 2 queries combinadas; Entrada_de_mercaderia_Pedido_Solped.json separado con json_combined=false)   │
│    │     ├── 28. asignaciones        (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 29. biciscargapedidos_inc (3600s, prio=3, ventana=24/7)  ▲ 2026-11-24: hook post-export local → DATA + pestañas mensuales YYYY-MM (export-only, sin PG) │
│    │     ├── 29b. bicicletas_datos   (3600s,  prio=3, ventana=24/7)  ▲ 2026-11-27: NUEVO main.py bicicletas_datos → cron_bicicletas_datos.log; export-only 10 querygsheet_sap a pestañas del MISMO Sheet "Bicicletas-Control Carga de Pedidos" (folder 1RUd97...), sin PG; `query_aliases` MMSA→"Entregas por Series BICICLETAS" (entrada 30 del SCHEDULE real, se rotula 29b para no renumerar) │
│    │     ├── 30. bicicletas_inc      (86400s, prio=3, ventana=01:00-06:00) ▲ 2026-10-01: pasó de 3600s a 86400s (1/día); 2026-12-11: + ventana 01-06 (quedaba al final del SCHEDULE y podía pasar días sin ser elegido) + tick budget 55s→300s   │
│    │     ├── 31. lys_inc             (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 32. tiers_inc           (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 33. vinnes_inc          (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 34. siomaavs_inc        (3600s,  prio=3, ventana=24/7)                             │
│    │     ├── 35. javi_benelli        (86400s, prio=3, ventana=05:00-06:00)                      │
│    │     ├── 36. javi_motomel        (86400s, prio=3, ventana=05:00-06:00)                      │
│    │     ├── 37. javi_suzuki         (86400s, prio=3, ventana=05:00-06:00)                      │
│    │     ├── 38. javi_morbidelli     (86400s, prio=3, ventana=06:00-07:00)                      │
│    │     ├── 39. contables_depc      (1800s,  prio=3, ventana=24/7)  ▲ 2026-10-27: pasó de 14400s a 1800s (30 min) │
│    │     ├── 40. gestion_ventas_repuestos (3600s,  prio=3, ventana=24/7)                        │
│    │     ├── 41. pendientes_repuestos (3600s,   prio=3, ventana=24/7)  ▲ 2026-10-08: NUEVO runner export-only JSON "Pendientes Repuestos - OV+OFV+REM" (query renombrada 2026-11-04: antes "OV+OFV", el negocio agregó remitos) → cron_pendientes_repuestos.log │
│    │     ├── 42. asignaciones_repuestos (3600s, prio=3, ventana=24/7)  ▲ 2026-11-11: NUEVO runner export-only JSON → cron_asignaciones_repuestos.log; EMPRESAS LESA/RUTA6/MMSA (MELL sin la query → no se consulta); Shared Drive "Repuestos". 2026-11-24: query renombrada en SAP a "Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)" (antes "-  REPUESTOS" con DOBLE espacio) y config actualizado → 6.445 filas (LESA 4.008 + RUTA6 974 + MMSA 1.463) │
│    │     ├── 43. pendientes_entrega_motos_jt (3600s, prio=3, ventana=24/7)                      │
│    │     ├── 44. ventas_pendientes  (3600s, prio=3, ventana=24/7)  ▲ 2026-10-27: NUEVO main.py ventas sap "PENDIENTES DE ENTREGA MOTOS" (full) → cron_ventas_pendientes.log; pendientes_de_entrega_motos pasó de 8h a 1h │
│    │     ├── 45. ventas_facturacion (3600s, prio=3, ventana=24/7)  ▲ 2026-10-27: NUEVO main.py ventas sap "INFORME DE FACTURACION" (full) → cron_ventas_facturacion.log; informe_de_facturacion_motos pasó de 8h a 1h │
│    │     ├── 46. contables_precios (3600s, prio=3, ventana=24/7)  ▲ 2026-10-30: NUEVO main.py contables sap "Lista de precios" (full, filtro query) → cron_contables_precios.log; carga lista_de_precios_01 (4 empresas) + lista_de_precios_veh (solo LESA) │
│    │     ├── 47. contables_tiposcambio (3600s, prio=3, ventana=24/7)  ▲ 2026-10-30: NUEVO main.py contables sap "Tipos de cambio" (full, filtro query, sin incremental) → cron_contables_tiposcambio.log; tabla tipos_de_cambio — pivote cotizaciones desde 2023-01-01 (Fecha + USD/EUR/CNY/BRL/DIR/JPY, desde ORTT), SOLO LESA (1.400 filas) │
│    │     ├── 48. contables_balance   (3600s, prio=3, ventana=24/7)  ▲ 2026-11-02: NUEVO main.py contables sap "Balance Provisional" (full, filtro query) → cron_contables_balance.log; 4 empresas (LESA/RUTA6/MELL/MMSA), params [%0]/[%1], salida agregada por cuenta SIN columna de fecha → full load (DROP + recarga); 2.673 filas │
│    │     ├── 49. contables_aging     (3600s, prio=3, ventana=24/7)  ▲ 2026-11-05: NUEVO main.py contables sap "Aging" (full, filtro query) → cron_contables_aging.log; corre 2 queries: "Aging de clientes LG" → aging_clientes (4 empresas, 11.231 filas: LESA 6.900 / RUTA6 997 / MELL 611 / MMSA 2.723) y "Aging de proveedores LG" → aging_proveedores (4 empresas, 6.469 filas: LESA 4.612 / RUTA6 736 / MELL 173 / MMSA 948); sin params [%0]/[%1], Días/Rango de Mora contra CURRENT_DATE → snapshot a hoy → full load DROP + recarga; insertado tras contables_balance │
│    │     ├── 49.1 contables_planeamiento (3600s, prio=3, ventana=24/7)  ▲ 2026-12-04: NUEVO main.py contables sap "Modelo y Codigo Planeamiento" (full, filtro query) → cron_contables_planeamiento.log; maestro OITM → Modelo_y_Codigo_Planeamiento (SOLO LESA; verificado en OUQR: no existe en RUTA6/MELL/MMSA; 2.139 filas, 10 columnas); sin columna de fecha → NO puede ir en contables_inc (incremental) │
│    │     ├── 49.2 contables_control_fletes (3600s, prio=3, ventana=24/7)  ▲ 2026-12-04: NUEVO main.py contables sap "Motos_Control Fletes" (full, filtro query) → cron_contables_control_fletes.log; maestro OITM → Motos_Control_Fletes (LESA 3.265 + RUTA6 373 = 3.638 filas, 10 columnas; no existe en MELL/MMSA); sin columna de fecha → NO puede ir en contables_inc (incremental) │
│    │     ├── 49.3 contables_stock_lotes (3600s, prio=3, ventana=24/7)  ▲ 2026-12-04: NUEVO main.py contables sap "Stock por LOTES / SERIES" (full, filtro query) → cron_contables_stock_lotes.log; snapshot de stock por lote (OITM+OBTQ+OBTN) y por serie (OITM+OSRQ+OSRN) con Quantity>0 → stock_por_lotes_series (12.805 filas: LESA 9.764 / RUTA6 3.041; LOTE 2.113 / SERIE 10.692; no existe en MELL/MMSA); sin fecha → NO puede ir en contables_inc │
│    │     ├── 49.4 contables_pendientes_lg (3600s, prio=3, ventana=24/7)  ▲ 2026-12-04: NUEVO main.py contables sap "Pendientes de entrega LG" (full, filtro query) → cron_contables_pendientes_lg.log; ORDR+RDR1 (OVs abiertas: CANCELED='N', DocStatus='O', LineStatus='O', OpenQty>0) con importes bruto/neto/con IVA → pendientes_de_entrega_lg (11.053 filas: LESA 7.158 / RUTA6 1.752 / MELL 176 / MMSA 1.967); sin fecha → NO puede ir en contables_inc │
│    │     ├── 49.5 contables_conciliaciones_extractos (3600s, prio=3, ventana=24/7)  ▲ 2026-12-07: NUEVO main.py contables sap "movimientos No Conciliados Extractos" (full, filtro query) → cron_contables_conciliaciones_extractos.log; OBNK con BankMatch='0' → conciliaciones_no_conciliados_extractos (29.912 filas: LESA 19.560 / RUTA6 1.398 / MELL 1.280 / MMSA 7.674) │
│    │     ├── 49.6 contables_conciliaciones_mayores (3600s, prio=3, ventana=24/7)  ▲ 2026-12-07: NUEVO main.py contables sap "movimientos No Conciliados Mayores Contables" (full, filtro query) → cron_contables_conciliaciones_mayores.log; JDT1+OACT+OUSR con ExtrMatch='0' → conciliaciones_no_conciliados_mayores_contables (127.815 filas: LESA 83.636 / RUTA6 921 / MELL 2.594 / MMSA 40.664) │
│    │     ├── 49.7 contables_iva_compras_06 (86400s, prio=3, ventana 06-08, timeout=900)  ▲ 2026-12-07: NUEVO main.py contables sap "Iva compras LG" (full, filtro query) → cron_contables_iva_compras.log COMPARTIDO con _12/_15; query OPCH(FC/ND)+ORPC(NC) con params [%0]/[%1] sobre DocDate (full 2021-06-01→hoy) → iva_compras_lg (98.038 filas; LESA 76.462 / RUTA6 7.293 / MELL 2.381 / MMSA 11.902), 14 columnas con CompanyDB, `atomic_refresh: true` (staging + swap: la tabla nunca desaparece) │
│    │     ├── 49.8 contables_iva_compras_12 (86400s, prio=3, ventana 12-14, timeout=900)  ▲ 2026-12-07: misma query/command, franja mediodía → cron_contables_iva_compras.log │
│    │     ├── 49.9 contables_iva_compras_15 (86400s, prio=3, ventana 15-17, timeout=900)  ▲ 2026-12-07: misma query/command, franja tarde → cron_contables_iva_compras.log │
│    │     ├── 50. calidad_full         (86400s, prio=3, ventana=24/7)  ▲ 2026-10-30: NUEVO main.py calidad sap (FULL) → cron_calidad.log COMPARTIDO con calidad_inc (el watcher existente monitorea ambos); complementa el incremental horario (calidad_inc recorre solo queries con incremental) │
│    │     ├── 51. calidad_series       (1800s, prio=2, ventana=24/7, timeout=900)  ▲ 2026-11-17: NUEVO main.py calidad sap "Series" → cron_calidad.log COMPARTIDO con calidad_inc/calidad_full; refresca SOLO las 2 tablas full de Series (Series_retenidas_y_en_proceso_planta + Series_todos_los_almacenes_calidad, ~9 s) con refresh ATÓMICO (staging + swap); NO toca la tabla de transferencias (597k filas). 2026-11-18: 3600s/prio3 → 1800s/prio2/timeout900 porque el dashboard 532 (DB calidad) divergía hasta ~68 min del tablero hermano series_retenidas_y_en_proceso (DB 246, misma query); jobs prio3 46→45 │
│    │     ├── 52. control_stock       (3600s, prio=3, ventana=24/7)  ▲ 2026-11-04: NUEVO main.py control_stock sap (SAP-only full load) → cron_control_stock.log; 2026-11-05: query cambiada a "Stock x almacén motos" (antes "Almacenes de Tránsito: control de stock"), existe SOLO en LESA (1.386) y RUTA6 (428); MELL/MMSA NO la tienen → skip silencioso; sin parámetros [%0]/[%1], sin schema hardcodeado; tabla control_stock; 1.814 filas, 15 columnas; sin incremental, sin transformer local.│
│    │     └── 53. ameller             (3600s, prio=3, ventana=24/7)  ▲ 2026-11-05: NUEVO main.py ameller sap (SAP-only full load) → cron_ameller.log; query "Historia de Cta. Cte." en 4 empresas (LESA/RUTA6/MELL/MMSA), sin parámetros [%0]/[%1], sin schema hardcodeado; tabla historia_de_cta_cte (367.776 filas, 15 columnas incl. CompanyDB); 2026-11-16: + query "Ingreso de cheques" (solo LESA, RUTA6/MELL/MMSA skip silencioso; 81.024 filas, 4 columnas) → tabla ingreso_de_cheques; 2026-11-20: + 2 queries "BANCOS - Universo cobranzas (Agrupado - Créditos)" → bancos_universo_cobranzas_agrupado_creditos (4 empresas; 69.972 filas) y "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL." → ReportedeGestinVentasConsolidadoVBAULERASYPUBL (4 empresas; 446.310 filas); total 4 queries / 4 tablas; sin incremental; insertado tras control_stock. (2026-11-26: ameller pasa a HÍBRIDO, + 1 SQL Server + transformer local — ver §3.12). 2026-11-27: + 5ª query SAP "Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas" → universo_cobranzas_apertura_valores_retenciones_ofertas (4 empresas, 146.167 filas, 17 columnas con CompanyDB; full sin incremental) → el tablero queda con 5 SAP + 1 SQL Server (ver §3.12); SIN job nuevo (el SCHEDULE pasa a 56 ese mismo día por `bicicletas_datos`)│
│    │     ├── 54. programa_produccion (600s,  prio=2, timeout=900, ventana=24/7)  ▲ 2026-11-26: NUEVO `main.py ameller sqlserver` (Programa de Producción por Línea — SQL Server IMRP `programa_produccion_linea`) → `cron_ameller.log` COMPARTIDO con ameller SAP; entrada 55 real del SCHEDULE; 54→55. 2026-11-27: lock PROPIO `.locks/etl_programa_produccion.lock` (ya NO comparte etl_sap.lock con ameller SAP/sap_full); ⚠ el scheduler sigue siendo sincrónico → no corre mientras espera un pipeline largo (ver §4) │
│    │                                                                                             │
│    │     ├─▶ ¿last == 0.0 O (now - last) >= intervalo?                                          │
│    │     │     └─▶ SÍ → pipeline "due" (pendiente de ejecución)                                 │
│    │     │           ├─▶ ¿Está dentro de su ventana horaria? (in_window())                       │
│    │     │           │     ├─▶ SÍ → agregar a lista due[]                                       │
│    │     │           │     └─▶ NO → agregar a lista skipped[] (diferido)                        │
│    │     │     └─▶ NO → pasar al siguiente pipeline                                              │
│    │                                                                                             │
│    ├─▶ ¿due[] está vacío?                                                                       │
│    │     ├─▶ SÍ → log("Nada pendiente [y N fuera de ventana]") → EXIT                           │
│    │     └─▶ NO → ordenar due[] por prioridad ascendente                                        │
│    │                                                                                             │
│    ├─▶ SELECCIÓN DE TAREA (2026-10-30, orden de precedencia):                                   │
│    │     1º ¿Hay tareas con `window` VENCIDA (ya no se puede esperar otro tick)?                 │
│    │        → prioridad ABSOLUTA: se elige entre ellas sin importar prio ni overdue guard.      │
│    │     2º ¿Hay tareas con `max_delay` VENCIDO (now - last >= interval + max_delay)?            │
│    │        → se eligen antes que cualquier tarea normal.                                        │
│    │     3º OVERDUE GUARD (fix 2026-08-25): ratio real = (now - last_run) / intervalo;           │
│    │        ¿alguna >= 2? → task = la de MAYOR ratio (tareas degradadas por atraso real).        │
│    │     4º Sin urgencias → respeta due[0] (prioridad ascendente).                              │
│    │     ⚠ El presupuesto del tick (tick budget) NO corta tareas urgentes (window vencida o      │
│    │       max_delay vencido): se ejecutan aunque el tick ya esté consumido.                    │
│    │     ⚠ Orden de ventanas para el empate: (priority, window.end, span). Con end=06:00        │
│    │       javi (span 1h, ventana 05:00-06:00) gana a siomaa (span 6h, 00:00-06:00).            │
│    │                                                                                             │
│    ├─▶ task = ganadora de la precedencia anterior                                              │
│    │     ⚠ SELLADO DE last_run (2026-10-30):                                                    │
│    │       • tarea CON ventana → se sella al INICIO (evita perder la ventana del día siguiente   │
│    │         si la corrida termina después de window.end).                                        │
│    │       • tarea SIN ventana → se sella al FIN (evita relanzamiento inmediato si duró           │
│    │         >= intervalo).                                                                       │
│    │                                                                                             │
│    ├─▶ run_shell(task["cmd"], task["log"], timeout=task.get("timeout", 3600)) → Popen + wait(timeout) + killpg                     │
│    │     │                                                                                       │
│    │     │  Comandos que ejecuta (cada uno es una llamada a main.py):                            │
│    │     │  ┌───────────────────────────────────────────────────────────────────────────────┐   │
│    │     │  │ contables_inc       → python main.py contables sap incremental  → cron_inc.log│   │
│    │     │  │ sheets              → python main.py sheets                     → cron_sheets.log│   │
│    │     │  │ contables_siomaa    → python main.py contables siomaa           → cron_siomaa.log│   │
│    │     │  │ contables_gastosfijos → python main.py contables sap incremental "Gastos Fijos" → cron_contables_gastosfijos.log│   │
│    │     │  │ contables_precios  → python main.py contables sap "Lista de precios" (full) → cron_contables_precios.log│   │
│    │     │  │ contables_tiposcambio → python main.py contables sap "Tipos de cambio" (full) → cron_contables_tiposcambio.log│   │
│    │     │  │ contables_balance → python main.py contables sap "Balance Provisional" (full) → cron_contables_balance.log│   │
│    │     │  │ contables_aging → python main.py contables sap "Aging" (full, 2 queries: clientes/proveedores) → cron_contables_aging.log│   │
│    │     │  │ contables_planeamiento → python main.py contables sap "Modelo y Codigo Planeamiento" (full) → cron_contables_planeamiento.log│   │
│    │     │  │ contables_control_fletes → python main.py contables sap "Motos_Control Fletes" (full) → cron_contables_control_fletes.log│   │
│    │     │  │ contables_stock_lotes → python main.py contables sap "Stock por LOTES / SERIES" (full) → cron_contables_stock_lotes.log│   │
│    │     │  │ contables_pendientes_lg → python main.py contables sap "Pendientes de entrega LG" (full) → cron_contables_pendientes_lg.log│   │
│    │     │  │ contables_conciliaciones_extractos → python main.py contables sap "movimientos No Conciliados Extractos" (full) → cron_contables_conciliaciones_extractos.log│   │
│    │     │  │ contables_conciliaciones_mayores → python main.py contables sap "movimientos No Conciliados Mayores Contables" (full) → cron_contables_conciliaciones_mayores.log│   │
│    │     │  │ contables_iva_compras_06/12/15 → python main.py contables sap "Iva compras LG" (full, atomic_refresh) → cron_contables_iva_compras.log│   │
│    │     │  │ control_stock      → python main.py control_stock sap (full) → cron_control_stock.log│   │
│    │     │  │ ameller            → python main.py ameller sap (full) → cron_ameller.log│   │
│    │     │  │ programa_produccion → python main.py ameller sqlserver (Programa de Producción, 600s/prio2/timeout900) → cron_ameller.log (COMPARTIDO)│   │
│    │     │  │ stockmotos          → python scripts/stockmotos_runner.py       → cron_stockmotos.log│   │
│    │     │  │ asignaciones_magny  → python scripts/asignaciones_magny_runner.py → cron_asignaciones_magny.log│   │
│    │     │  │ gestion_ventas_repuestos → python scripts/gestion_ventas_repuestos_runner.py → cron_gestion_ventas_repuestos.log│   │
│    │     │  │ pendientes_repuestos → python scripts/pendientes_repuestos_runner.py → cron_pendientes_repuestos.log│   │
│    │     │  │ asignaciones_repuestos → python scripts/asignaciones_repuestos_runner.py → cron_asignaciones_repuestos.log│   │
│    │     │  │ pendientes_entrega_motos_jt → python scripts/pendientes_entrega_motos_jt_runner.py → cron_pendientes_entrega_motos_jt.log│   │
│    │     │  │ crediticios         → python main.py crediticios                → cron_crediticios.log│   │
│    │     │  │ ventas_inc          → python main.py ventas sap incremental     → cron_ventas.log│   │
│    │     │  │ ventas_pendientes   → python main.py ventas sap "PENDIENTES DE ENTREGA MOTOS" (full) → cron_ventas_pendientes.log│   │
│    │     │  │ ventas_facturacion  → python main.py ventas sap "INFORME DE FACTURACION" (full) → cron_ventas_facturacion.log│   │
│    │     │  │ transportes_inc     → python main.py transportes sap incremental→ cron_transportes.log│   │
│    │     │  │ transportes_sqlserver → python main.py transportes sqlserver  → cron_transportes_sqlserver.log│   │
│  │  │  │ transportes_sqlite    → python main.py transportes sqlite     → cron_transportes_sqlite.log│   │
│    │     │  │ imrp                → python main.py imrp sqlserver        → cron_imrp.log│   │
│    │     │  │ calidad_inc         → python main.py calidad sap incremental    → cron_calidad.log│   │
│    │     │  │ calidad_full        → python main.py calidad sap (FULL)        → cron_calidad.log│   │
│    │     │  │ calidad_series      → python main.py calidad sap "Series"     → cron_calidad.log│   │
│    │     │  │                       (mismo log: el watcher de calidad monitorea los 3 jobs)    │   │
│    │     │  │ vendedores_inc      → python main.py vendedores sap             → cron_vendedores.log│   │
│    │     │  │ unificacion_inc     → python main.py unificacion sap            → cron_unificacion.log│   │
│    │     │  │ series_inc          → python main.py series_retenidas_y_en_proceso sap → cron_series.log│   │
│    │     │  │ repuestos_inc       → python main.py repuestos sap              → cron_repuestos.log│   │
│    │     │  │ compras_inc         → python main.py compras sap                → cron_compras.log│   │
│    │     │  │ maestros            → python main.py maestros sap               → cron_maestros.log│  │
│    │     │  │ comex_inc          → python main.py comex sap incremental     → cron_comex.log│   │
│    │     │  │ sap_full            → python main.py sap                        → cron_sap.log│   │
│    │     │  │ siomaa              → python main.py siomaa                     → cron_siomal.log│   │
│    │     │  │ dario_gomez         → python main.py dario_gomez               → cron_dario_gomez.log│   │
│    │     │  │ dario_gomez_pendientes → python main.py dario_gomez sap "PENDIENTES DE ENTREGA"     │   │
│    │     │  │ dario_gomez_asignaciones → python main.py dario_gomez sap "Qy Asignaciones (OV + Ofertas)"│   │
│    │     │  │ dario_gomez_ventas  → python main.py dario_gomez sap "INFORME DE VENTAS"          │   │
│    │     │  │ dario_gomez_facturacion → python main.py dario_gomez sap "INFORME DE FACTURACION" │   │
│    │     │  │   (los 5 jobs → MISMO cron_dario_gomez.log; el watcher DarioGomezWatcher           │   │
│    │     │  │    monitorea ese único archivo; lock compartido etl_dario_gomez.lock)              │   │
│    │     │  │ auditoria           → python main.py auditoria                  → cron_auditoria.log│   │
│    │     │  │ siomaa_full         → python scripts/siomaa_full_reload_runner.py → cron_siomaa_full.log│   │
│    │     │  │ carros              → python main.py carros depc (1800s, 30 min, full) → cron_carros.log│   │
│    │     │  │ contables_depc      → python main.py contables depc (1800s, 30 min) → cron_contables_depc.log│   │
│    │     │  │ transporteplanta    → python main.py transporteplanta           → cron_transporteplanta.log│   │
│    │     │  │ gestioncompras      → python main.py gestioncompras             → cron_gestioncompras.log│   │
│    │     │  │ asignaciones        → python main.py asignaciones               → cron_asignaciones.log│   │
│    │     │  │ biciscargapedidos_inc→ python main.py biciscargapedidos         → cron_biciscargapedidos.log│   │
│    │     │  │ bicicletas_datos    → python main.py bicicletas_datos            → cron_bicicletas_datos.log│   │
│    │     │  │ bicicletas_inc      → python main.py bicicletas sap incremental → cron_bicicletas.log│   │
│    │     │  │ lys_inc             → python main.py lys sap incremental        → cron_lys.log│   │
│    │     │  │ tiers_inc           → python main.py tiers sap incremental      → cron_tiers.log│   │
│    │     │  │ vinnes_inc          → python main.py vinnes sap incremental     → cron_vinnes.log│   │
│    │     │  │ siomaavs_inc        → python main.py siomaavs siomaa incremental → cron_siomaavs.log│   │
│    │     │  │ javi_benelli/motomel/suzuki/morbidelli → python main.py javi cifs <marca> → cron_javi.log│   │
│    │     │  └───────────────────────────────────────────────────────────────────────────────┘   │
│    │                                                                                             │
│    ├─▶ save_state() → actualiza timestamp en .locks/scheduler_state.json (solo si NOT DRY_RUN)                        │
│    │                                                                                             │
│    ├─▶ sleep(REST_SECONDS=30) → respira 30 segundos (solo si NOT DRY_RUN)                                             │
│    │                                                                                             │
│    └─▶ release_lock() → elimina .locks/etl_scheduler.lock                                      │
│                                                                                                   │
│  NOTA: El scheduler ejecuta UN pipeline por tick de cron (cada 60s).                              │
│  Si hay varios pipelines "due", solo ejecuta el de mayor prioridad.                                │
│  El próximo tick (60s después) tomará el siguiente pipeline due.
│  ⚠ ACTUALIZADO 2026-12-18: la lista de arriba refleja las 70 entradas reales (2026-12-18: se sumaron `dario_gomez_pendientes`, `dario_gomez_asignaciones`, `dario_gomez_ventas` y `dario_gomez_facturacion` — 4 jobs `main.py dario_gomez sap "<query>"`, 14400s/prio3/`timeout: 900`, sin ventana (24/7), log COMPARTIDO `cron_dario_gomez.log` y lock COMPARTIDO `etl_dario_gomez.lock` con el job diario; 66→70; 2026-12-07: se sumaron `contables_iva_compras_06`/`_12`/`_15` — 3 ventanas diarias sobre "Iva compras LG" → iva_compras_lg, 62→65; y `contables_conciliaciones_extractos` y `contables_conciliaciones_mayores` — conciliaciones bancarias no conciliadas, full 3600s/prio3, 60→62; 2026-12-04: se sumó `contables_pendientes_lg` — "Pendientes de entrega LG" full 3600s/prio3 → cron_contables_pendientes_lg.log, 59→60; y `contables_stock_lotes` — "Stock por LOTES / SERIES" full 3600s/prio3 → cron_contables_stock_lotes.log, 58→59; y antes ese día `contables_planeamiento` y `contables_control_fletes` — jobs horarios SAP full con filtro de query, 56→58; 2026-11-27: se sumó `bicicletas_datos` — `main.py bicicletas_datos`, export-only 10 SAP→Sheets, 3600s/prio3 → cron_bicicletas_datos.log; 55→56; 2026-11-26: se sumó `programa_produccion` — `main.py ameller sqlserver`, 600s/prio2/timeout900 → cron_ameller.log; 54→55; 2026-11-24: se sumó dario_gomez)          │
│  scheduler.py::SCHEDULE (2026-11-17: NUEVO `calidad_series` — main.py calidad sap "Series" │
│  FULL de las 2 tablas de Series, → cron_calidad.log COMPARTIDO con            │
│  calidad_inc/calidad_full (lock etl_calidad.lock); insertado tras calidad_full; 52→53.    │
│  ⚠ 2026-11-18: `calidad_series` pasó de 3600s/prio3 a 1800s (30 min)/prio2 + timeout 900  │
│  (jobs prio3 46→45) para reducir la divergencia del dashboard 532; cadencia efectiva       │
│  ~35-45 min por saturación del scheduler).                                                │
│  (2026-11-05: NUEVO `contables_aging` — main.py contables sap       │
│  "Aging" FULL, 3600s/prio3 → cron_contables_aging.log; 2 queries "Aging de clientes LG"    │
│  → aging_clientes (4 empresas, 11.231 filas) y "Aging de proveedores LG" →                 │
│  aging_proveedores (4 empresas, 6.469 filas); sin params [%0]/[%1], Días/Rango de Mora     │
│  contra CURRENT_DATE → snapshot a hoy → full DROP + recarga; 51→52. ⚠ El conteo real       │
│  previo era 51: esta lista/nota histórica decía 50 porque omitía `asignaciones_repuestos`. │
│  2026-11-05: NUEVO `ameller` — main.py ameller sap FULL,          │
│  3600s/prio3 → cron_ameller.log; query "Historia de Cta. Cte." en 4 empresas, sin         │
│  parámetros [%0]/[%1]; tabla historia_de_cta_cte, 366.196 filas / 15 columnas; 49→50;     │
│  insertado tras control_stock. 2026-11-02: NUEVO `contables_balance` — main.py contables sap    │
│  "Balance Provisional" FULL, 3600s/prio3 → cron_contables_balance.log; 4 empresas         │
│  LESA/RUTA6/MELL/MMSA, params [%0]/[%1], salida agregada por cuenta SIN columna de fecha  │
│  → full load DROP + recarga, 2.673 filas). 2026-10-31: BAJA `finanzas_sheets` al            │
│  eliminar el tablero finanzas → SCHEDULE 48→47, estado 47; se quitaron también             │
│  tableros/finanzas/, docs/tablero-finanzas.md, watchers finanzas/finanzas_sheets y el      │
│  logrotate de cron_finanzas.log; la DB PostgreSQL finanzas quedó huérfana, NO se borró).   │
│  Historial: + contables_siomaa, stockmotos, asignaciones_magny,                             │
│  bicicletas_inc, lys_inc, tiers_inc, vinnes_inc, siomaavs_inc, 4 javi_cifs,│
│  transportes_sqlserver, transportes_sqlite, contables_depc (2026-08-13), comex_inc          │
│  (2026-09-01, SAP incremental lookback 2 DocDate, 3600s/prio3 → cron_comex.log),           │
│  gestion_ventas_repuestos (2026-09-10, runner export-only JSON 3600s/prio3 →                │
│  cron_gestion_ventas_repuestos.log), pendientes_repuestos (2026-10-08, NUEVO runner        │
│  export-only JSON hermana de gestion_ventas_repuestos: query "Pendientes Repuestos -       │
│  OV+OFV+REM" (renombrada 2026-11-04), 3600s/prio3 → cron_pendientes_repuestos.log; NO      │
│  confundir con repuestos_inc (SAP→PG), pendientes_entrega_motos_jt (2026-09-28,            │
│  runner export-only JSON clon 1:1 de gestion_ventas_repuestos, 3600s/prio3 →               │
│  cron_pendientes_entrega_motos_jt.log), maestros (2026-09-30, SAP full 13 queries,        │
│  3600s/prio3, entre compras_inc y comex_inc → cron_maestros.log), siomaa_full (2026-10-01,│
│  runner semanal de full reload de la cadena Siomaa, 604800s/prio4, ventana 00-06, timeout  │
│  7200 → cron_siomaa_full.log; last_run seteado a now → 1ª corrida ~2026-10-08; bicicletas_inc │
│  pasó de 3600s a 86400s (1/día, prio 3, sin ventana → cron_bicicletas.log)) y              │
│  contables_gastosfijos (2026-10-08, SAP incremental "Gastos Fijos" con run_separate:      │
│  lookback 180d/RefDate, 3600s/prio3 → cron_contables_gastosfijos.log; el barrido          │
│  contables_inc de 5 min ya NO la corre). Y auditoria (2026-10-08, SAP full 18 queries →   │
│  cron_auditoria.log; entró como 86400s/prio4 y el mismo día pasó a 3600s/prio3). Y los 2   │
│  NUEVOS 2026-10-27 (pedido de Agustín — frecuencias Metabase): ventas_pendientes (main.py │
│  ventas sap "PENDIENTES DE ENTREGA MOTOS" FULL, 3600s/prio3 → cron_ventas_pendientes.log; │
│  pendientes_de_entrega_motos pasó de 8h a 1h) y ventas_facturacion (main.py ventas sap    │
│  "INFORME DE FACTURACION" FULL, 3600s/prio3 → cron_ventas_facturacion.log;                │
│  informe_de_facturacion_motos pasó de 8h a 1h full). ⚠ DRIFT CORREGIDO 2026-10-30: la     │
│  sesión 2026-10-27 documentó un job "carros_inc" (main.py carros depc incremental,        │
│  1800s/prio2 → cron_carros_inc.log) que NO existe en scheduler.py::SCHEDULE (grep 0; el      │
│  archivo /srv/etl/cron_carros_inc.log SÍ existe como residuo histórico de la corrida          │
│  2026-10-27, 3307 líneas, sin bloque logrotate). La frescura de Pedidos_Detalle cada 30 min se │
│  implementó cambiando carros y contables_depc de 14400s a 1800s (full DEPC). Y el         │
│  NUEVO 2026-10-30 contables_precios (main.py contables sap "Lista de precios" FULL,       │
│  3600s/prio3 → cron_contables_precios.log; corre las 2 queries de listas de precios,      │
│  sin incremental ni run_separate; insertado tras contables_gastosfijos). Y el NUEVO        │
│  2026-10-30 contables_tiposcambio (main.py contables sap "Tipos de cambio" FULL,          │
│  3600s/prio3 → cron_contables_tiposcambio.log; query pivote de cotizaciones desde         │
│  2023-01-01, SOLO LESA; tabla tipos_de_cambio, 1.400 filas; sin incremental; insertado    │
│  tras contables_precios). Y el NUEVO 2026-10-30 imrp (main.py imrp sqlserver FULL REPLACE, │
│  3600s/prio3 → cron_imrp.log; fuente SQL Server IMRP — conexión `imrp` a                 │
│  imrp-mssql.lesa.ba:1433 base Motomel, credenciales conf/imrp.env; query "Takt time"      │
│  sobre dbo.LINEAMODELOTIEMPO+MODELO+SECTORES → tabla takt_time, 334 filas de 337 origen;  │
│  SIN incremental; insertado tras transportes_sqlite). Y el NUEVO 2026-10-30 calidad_full    │
│  (main.py calidad sap FULL, 86400s/prio3 → cron_calidad.log COMPARTIDO con calidad_inc;    │
│  el watcher de calidad monitorea un solo archivo). En la misma fecha: sap_full pasó a       │
│  max_delay=7200 (deadline duro); la selección por tick ahora prioriza window vencida →      │
│  max_delay vencido → overdue guard → prioridad, sin que el tick budget corte urgencias;      │
│  last_run se sella al INICIO para tareas con ventana y al FIN para el resto.               │
│  El código manda.                                                                           │
│                                                                                                   │
│  ⚠ NOTA SIOMAA→DEPENDIENTES (2026-08-31, verificado en código):                                   │
│  - "main.py siomaa" es FILTRO DE FUENTE: recorre TODOS los tableros con siomaa_queries            │
│    (+ siomaa, siomaavs) → UN run actualiza en cadena: siomaa.patentamientos →                     │
│    tiers.patentamientos_tiers → siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA (+ exports).           │
│  - NO existen triggers automáticos en etl_siomal.py (grep 0; la doc §10 AGENTS.md y               │
│    pipeline-siomaa.md los mencionan pero son OBSOLETOS). Los dependientes solo se                 │
│    actualizan vía el filtro de fuente siomaa.                                                     │
│  - tiers_inc (26) = main.py tiers sap incremental → SOLO fuente SAP: NO toca                      │
│    tiers.patentamientos_tiers; queda al día solo con el siomaa diario (00-06) o manual            │
│    (main.py tiers siomaa incremental).                                                            │
│  - siomaavs_inc (28) = main.py siomaavs siomaa incremental → SÍ fuente siomaa (enrich).           │
│  - contables_siomaa (3, 600s) = main.py contables siomaa → lee de tablas internas de              │
│    contables (source_table "Informe Ofertas de Venta_Reporte "), NO de siomaa.patentamientos.     │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Entry Point: CLI → main.py → lib/etl_cli.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                          DETECCIÓN DEL MOTOR: ETL_CLI.PY::RUN()                                    │
│                          (main.py → lib/etl_cli.py)                                               │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  INICIO: run() → recibe sys.argv[1:] como args                                            │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ PASO 1: DETECTAR FILTRO PRINCIPAL Y MODO INCREMENTAL                                     │
│    │     │                                                                                       │
│    │     ├─▶ ¿len(args) >= 3 AND args[2].lower() == 'incremental'?                              │
│    │     │     ├─▶ SÍ → incremental_mode = True                                                  │
│    │     │     │        ¿filter_arg == 'sap'?                                                    │
│    │     │     │          ├─▶ SÍ → filter_arg = 'sap_incremental' (lock separado)                │
│    │     │     │          └─▶ NO → filter_arg se queda igual                                     │
│    │     │     └─▶ NO → incremental_mode = False                                                 │
│    │     │                                                                                       │
│    │     ├─▶ ¿incremental_mode Y len(args) >= 4? (2026-10-08)                                    │
│    │     │     └─▶ SÍ → query_filter = args[3].strip('"\'') (filtro de query en incremental,     │
│    │     │           ej: main.py contables sap incremental "Gastos Fijos")                       │
│    │     │                                                                                       │
│    │     ├─▶ filter_arg = args[0].lower() si args existe, sino None                              │
│    │     │                                                                                       │
│    │     └─▶ ¿filter_arg está en LOCK_MAP?                                                       │
│    │           ├─▶ SÍ → lock_file = LOCK_MAP[filter_arg]                                        │
│    │           │        check_lock(lock_file):                                                   │
│    │           │          ├─▶ ¿Lock existe y PID vivo? → bloquear SIEMPRE → EXIT(0) [SKIP]      │
│    │           │          ├─▶ ¿PID muerto? → unlink y continuar (la edad ya no decide,          │
│    │           │          │    fix P3 2026-07-31)                                                │
│    │           │          ├─▶ ¿Formato inválido? → unlink y continuar                            │
│    │           │          └─▶ ¿No existe? → continuar                                            │
│    │           │        acquire_lock: escribe "{PID}|{timestamp}"                                │
│    │           └─▶ NO → lock_file = None (sin lock para tablero específico)                      │
│    │                                                                                             │
│    ├─▶ PASO 2: DETERMINAR source_filter                                                         │
│    │     │                                                                                       │
│    │     └── ¿filter_arg in ['sap','sheets','siomaa','depc','sqlserver','sqlite','cifs','sap_incremental']?│
│    │           ├─▶ SÍ → source_filter = filter_arg (o 'sap' si filter_arg=='sap_incremental')   │
│    │           └─▶ NO → source_filter = None                                                     │
│    │                                                                                             │
│    ├─▶ PASO 3: DETERMINAR LISTA DE TABLEROS A PROCESAR                                          │
│    │     │                                                                                       │
│    │     ├─▶ ¿args está vacío? → tableros = TODOS los directorios en tableros/                  │
│    │     │                                                                                       │
│    │     ├─▶ ¿filter_arg es un nombre de fuente conocido?                                        │
│    │     │     ('sap','sheets','siomaa','depc','sqlserver','sqlite','cifs','sap_incremental')    │
│    │     │     └─▶ tableros = filter_tableros_by_source(source_filter)                          │
│    │     │           └─▶ Busca en cada tablero/config.json la clave que coincida:               │
│    │     │                 sap       → si tiene "queries"                                        │
│    │     │                 sheets    → si tiene "google_sheets"                                  │
│    │     │                 siomaa    → si tiene "siomaa_queries" o tablero="siomaa"/"siomaavs"   │
│    │     │                 depc      → si tiene "depc_queries"                                   │
│    │     │                 sqlserver → si tiene "sqlserver_queries"                              │
│    │     │                 sqlite    → si tiene "sqlite_queries"                                 │
│    │     │                 cifs      → si tiene "cifs_queries"                                   │
│    │     │                                                                                       │
│    │     ├─▶ ¿filter_arg es un directorio de tablero?                                            │
│    │     │     └─▶ tableros = [filter_arg] (un solo tablero)                                    │
│    │     │           ├─▶ ¿len(args) >= 2?                                                        │
│    │     │           │     ├─▶ SÍ → second_arg = args[1].lower()                                │
│    │     │           │     │     ├─▶ ¿second_arg es fuente? → source_filter = second_arg         │
│    │     │           │     │     └─▶ ¿NO es fuente? → query_filter = second_arg                 │
│    │     │           │     └─▶ NO → sin filtro adicional                                        │
│    │     │                                                                                       │
│    │     └─▶ ¿No es ninguna de las anteriores?                                                   │
│    │           └─▶ tableros = args (múltiples tableros por nombre)                              │
│    │                                                                                             │
│    ├─▶ PASO 4: PARA CADA TABLERO → _run_tablero()                                               │
│    │     │                                                                                       │
│    │     └─▶ _run_tablero(tablero_name, source_filter, query_filter, incremental_mode):         │
│    │           │                                                                                 │
│    │           ├─▶ 1. load_tablero_config() → lee tableros/<nombre>/config.json                 │
│    │           │     ├─▶ ¿Archivo no existe? → return (salta)                                   │
│    │           │     └─▶ ¿Existe? → carga JSON (intenta utf-8, fallback latin-1)                │
│    │           │                                                                                 │
│    │           ├─▶ 2. get_pg_engine() → crea SQLAlchemy engine para la DB                        │
│    │           │     ├─▶ Lee variables de conf/postgre.env                                       │
│    │           │     └─▶ engine = postgresql+psycopg2://user:pass@host:port/<tablero_name>      │
│    │           │     ¿engine es None? → return (salta tablero)                                   │
│    │           │                                                                                 │
│    │           ├─▶ 3. Extraer configuraciones del JSON:                                          │
│    │           │     ├─▶ google_sheets = config.get("google_sheets", [])                        │
│    │           │     ├─▶ queries = config.get("queries", [])        ← SAP queries               │
│    │           │     ├─▶ siomaa_queries = config.get("siomaa_queries", [])                      │
│    │           │     ├─▶ depc_queries = config.get("depc_queries", [])                          │
│    │           │     ├─▶ sqlserver_queries = config.get("sqlserver_queries", [])                │
│    │           │     ├─▶ sqlite_queries = config.get("sqlite_queries", [])                      │
│    │           │     └─▶ cifs_queries = config.get("cifs_queries", [])                          │
│    │           │                                                                                 │
│    │           ├─▶ 4. DETECTAR QUÉ PIPELINES EJECUTAR (orden fijo):                             │
│    │           │                                                                                 │
│    │           │     ┌──────────────────────────────────────────────────────────────────────┐   │
│    │           │     │  ORDEN DE PROCESAMIENTO:                                               │   │
│    │           │     │                                                                         │   │
│    │           │     │  1º GOOGLE SHEETS (si google_sheets existe Y source_filter es           │   │
│    │           │     │     None o 'sheets')                                                    │   │
│    │           │     │     └─▶ process_sheets_tablero()                                        │   │
│    │           │     │     └─▶ ¿source_filter == 'sheets'? → return (no sigue)                │   │
│    │           │     │                                                                         │   │
│    │           │     │  2º SIOMAA (si siomaa_queries existe Y source_filter es                 │   │
│    │           │     │     None o 'siomaa')                                                    │   │
│    │           │     │     └─▶ process_siomal_tablero()                                        │   │
│    │           │     │     └─▶ ¿source_filter == 'siomaa' Y no hay más queries? → return      │   │
│    │           │     │                                                                         │   │
│    │           │     │  3º DEPC (si depc_queries existe Y source_filter es                     │   │
│    │           │     │     None o 'depc')                                                      │   │
│    │           │     │     └─▶ process_depc_tablero()                                          │   │
│    │           │     │     └─▶ ¿source_filter == 'depc'? → return                              │   │
│    │           │     │                                                                         │   │
│    │           │     │  4º SQL SERVER (si sqlserver_queries existe Y source_filter es          │   │
│    │           │     │     None o 'sqlserver')                                                 │   │
│    │           │     │     └─▶ process_sqlserver_tablero()                                     │   │
│    │           │     │     └─▶ ¿source_filter == 'sqlserver'? → return                         │   │
│    │           │     │                                                                         │   │
│    │           │     │  5º SQLite (si sqlite_queries existe Y source_filter es                 │   │
│    │           │     │     None o 'sqlite')                                                    │   │
│    │           │     │     └─▶ process_sqlite_tablero()                                        │   │
│    │           │     │     └─▶ ¿source_filter == 'sqlite'? → return                            │   │
│    │           │     │                                                                         │   │
│    │           │     │  6º CIF (si cifs_queries existe Y source_filter es None o 'cifs')       │   │
│    │           │     │     └─▶ process_cifs_tablero()  (exporta TXT a share SMB)              │   │
│    │           │     │     └─▶ ¿source_filter == 'cifs'? → return                             │   │
│    │           │     │                                                                         │   │
│    │           │     │  7º SAP (si queries existe Y source_filter es None o 'sap')             │   │
│    │           │     │     └─▶ process_sap_tablero()  ← EL MÁS PESADO, SE EJECUTA ÚLTIMO      │   │
│    │           │     └──────────────────────────────────────────────────────────────────────┘   │
│    │           │                                                                                 │
│    │           └─▶ NOTA: Si todas las listas están vacías → return (salta tablero)              │
│    │                                                                                             │
│    └─▶ Al terminar todos los tableros:                                                          │
│          ├─▶ Mostrar duración total                                                              │
│          ├─▶ ¿lock_file existe? → unlink (libera lock)                                          │
│          └─▶ EXIT(0)                                                                             │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. DIAGRAMA DE CADA PIPELINE (Flujo Interno)

### 3.1 Pipeline SAP → process_sap_tablero() en lib/etl_sap.py

> **NUEVO 2026-11-04 / ACTUALIZADO 2026-11-05:** tablero `control_stock` — SAP-only full load. Query `"Stock x almacén motos"` (reemplaza a "Almacenes de Tránsito: control de stock"): existe SOLO en LESA (1.386 filas) y RUTA6 (428 filas); NO existe en MELL ni MMSA. No hay equivalente de motos: MMSA tiene "Stock x Almacén" pero es Repuestos+Michelin (grupos 268/295) y MELL no tiene query de stock de motos → solo LESA/RUTA6 aplican. Sin parámetros `[%0]/[%1]`, sin schema hardcodeado. Tabla `control_stock` en PostgreSQL (DB `control_stock`), 15 columnas incluyendo `CompanyDB`: U_UN, ItemCode, ItemName, ItmsGrpCod, ItmsGrpNam, Marca, Modelo, Price, WhsCode, WhsName, Stock, Comprometido, Pedido, Disponible, CompanyDB; 1.814 filas totales. Sin incremental ni transformer local. Esquema anterior (8 columnas, 12.572 filas de 4 empresas) reemplazado por DROP + full load. ⚠ `etl_sap.py` saltea en silencio las empresas sin la query (`get_all_columns` vacío): no emite aviso por MELL/MMSA.

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                     PIPELINE SAP: process_sap_tablero()                                           │
│                     (lib/etl_sap.py:23)                                                          │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name, query_filter=None, incremental_mode=False          │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ PASO 1: RECOLECTAR expected_tables                                                       │
│    │     ├─▶ De queries[]: extraer table_name (o clean_name(query))                             │
│    │     ├─▶ De siomaa_queries[]: igual                                                         │
│    │     ├─▶ De sqlite_queries[]: igual                                                         │
│    │     └─▶ De google_sheets[]: descubre hojas via API de Google Drive y agrega nombres        │
│    │                                                                                             │
│    ├─▶ PASO 2: SINCRONIZAR ESQUEMA (sync_database_tables)                                       │
│    │     ├─▶ ¿expected_tables no vacío Y NO hay google_sheets?                                   │
│    │     │     └─▶ sync_database_tables(engine, expected_tables):                                │
│    │     │           ├─▶ Obtiene lista de tablas existentes en PostgreSQL                        │
│    │     │           └─▶ Por cada tabla que NO esté en expected_tables → DROP TABLE CASCADE     │
│    │     │                                                                                       │
│    │     └─▶ ¿Hay google_sheets? → NO elimina tablas de GS (las preserva)                       │
│    │                                                                                             │
    │    ├─▶ PASO 3: load_local_transformer_module(tablero_name) → carga el MÓDULO transformer.py local │
    │    │     (2026-11-24) el pipeline toma getattr(mod,'transform',None) y, si existe,            │
    │    │       getattr(mod,'post_export_sheets',None). load_local_transformer() queda como wrapper │
    │    │       legacy que devuelve module.transform.                                              │
    │    │     ⚠ (2026-08-18) espera función `transform`, NO `transform_local`: crediticios define  │
    │    │       transform_local → NO se aplica; gestioncompras define transform (no-op)            │
    │    │                                                                                             │
    │    ├─▶ PASO 3b: PRE-SCAN "sincro_date" (2026-08-10)                                             │
    │    │     ├─▶ sincro_tables = [] (junto a total_queries/total_rows/errors, ANTES del try)       │
    │    │     └─▶ Por cada q en queries[]: si query.strip().lower()=="sincro_date" →                 │
    │    │           sincro_tables.append(table_name)  ⚠ garantiza escritura aun si falla antes     │
    │    │                                                                                             │
    │    ├─▶ PASO 4: POR CADA QUERY en queries[]                                                      │
│    │   │                                                                                         │
│    │   ├─▶ DETECTAR TIPO DE QUERY:                                                              │
│    │   │     │                                                                                   │
│    │   │     ├─▶ ¿Tiene clave "querygsheet_sap"?                                                 │
│    │   │     │     ├─▶ Extrae query_name, folder_id (gsheet), file_name; opcionales: "tab"       │
│    │   │     │     │     (pestaña destino del sheet), "json_file_name" (nombre JSON distinto) y  │
│    │   │     │     │     "json_combined" (2026-08-31: agrupa varias queries en UN solo JSON)     │
│    │   │     │     ├─▶ ¿query_filter aplica? → skip si no coincide                              │
│    │   │     │     ├─▶ Por cada empresa (LESA,RUTA6,MELL,MMSA):                                  │
│    │   │     │     │     ├─▶ source_query = q.get("query_aliases", {}).get(empresa, query_name)  │
│    │   │     │     │     │     (OPCIONAL 2026-11-27: dict empresa→QName; si cambia loguea        │
│    │   │     │     │     │      "[ALIAS] <empresa>: '<query_name>' -> '<source_query>'")         │
│    │   │     │     │     ├─▶ get_query_from_manager(empresa, source_query) → SQL del Query Mgr  │
│    │   │     │     │     │     ├─▶ Busca en OUQR (queries compartidas)                          │
│    │   │     │     │     │     └─▶ Si no, busca en OWTR (queries personales)                    │
│    │   │     │     │     ├─▶ etiqueta = empresa del loop (CompanyDB = empresa; 2026-09-10)      │
│    │   │     │     │     ├─▶ execute_query_to_df_chunks() → fetch SAP en chunks de 5000        │
│    │   │     │     │     │     (2026-12-09) OVERRIDE DE RANGO del export (querygsheet_sap):    │
│    │   │     │     │     │     export_start_date = q.get('start_date') or                      │
│    │   │     │     │     │     config.get('start_date'); export_end_date = q.get('end_date')   │
│    │   │     │     │     │     or config.get('end_date') → se pasan start_date=/end_date= a    │
│    │   │     │     │     │     execute_query_to_df_chunks → replace_sap_parameters reemplaza   │
│    │   │     │     │     │     [%0]/[%1] (DocDate). Precedencia: entry querygsheet_sap >       │
│    │   │     │     │     │     config raíz. NO afecta carga PG ni branch queryexcel_sap        │
│    │   │     │     │     │     (asimetría conocida).                                           │
│    │   │     │     │     ├─▶ df_chunk['CompanyDB'] = etiqueta; transform_global(df, etiqueta)  │
│    │   │     │     │     │     (CompanyDB sale del ARGUMENTO de transform_global)               │
│    │   │     │     │     ├─▶ local_module.transform() si existe                                  │
│    │   │     │     │     └─▶ fin del loop de empresas (sin break: se corren TODAS; 2026-09-10) │
│    │   │     │     ├─▶ Concatena chunks de todas las empresas en df_full                         │
│    │   │     │     ├─▶ Reindexa columnas para que coincidan todas las empresas                  │
│    │   │     │     ├─▶ Unifica con pd.concat()                                                   │
│    │   │     │     ├─▶ Upload: upload_dataframe_to_gsheet(df, folder_id, file_name,              │
│    │   │     │     │     sheet_name=q.get("tab")) → escribe en PESTAÑA "tab" (2026-08-18);       │
│    │   │     │     │     mismo file_name en varias queries = UN spreadsheet con VARIAS pestañas  │
│    │   │     │     │     (gestioncompras: DATOS_METABASE con 3 tabs — 2026-11-12; NO crea tabla   │
│    │   │     │     │     PostgreSQL). El rango del PUT va URL-encoded con quote(chunk_range,      │
│    │   │     │     │     safe='') (2026-11-12, lib/gsheet_write.py) → soporta "+", espacios,      │
│    │   │     │     │     acentos, #, ?, /, %, apóstrofes en el nombre de solapa (antes "+" se      │
│    │   │     │     │     decodificaba a espacio en el path → Google devolvía 400 "Unable to parse    │
│    │   │     │     │     range")                                                                     │
│    │   │     │     ├─▶ POST-EXPORT opcional (2026-11-24): si el módulo local define             │
│    │   │     │     │     post_export_sheets(final_df, folder_id=..., spreadsheet_name=...,      │
│    │   │     │     │     query_config=q) → se invoca tras el upload exitoso (try/except; si      │
│    │   │     │     │     devuelve False → log "[POST-EXPORT] error", NO aborta la corrida).      │
│    │   │     │     │     Solo biciscargapedidos lo implementa (DATA + pestañas mensuales).       │
│    │   │     │     ├─▶ ¿"save_json": true? (opcional, default OFF)                               │
│    │   │     │     │     ├─▶ ¿"json_combined": true? (2026-08-31)                               │
│    │   │     │     │     │     └─▶ acumula (query_name, final_df.copy()) en                    │
│    │   │     │     │     │           combined_json[(folder_id, json_name)][] → NO sube aún      │
│    │   │     │     │     └─▶ si NO: upload_json_to_drive(final_df, folder_id,                  │
│    │   │     │     │           q.get("json_file_name", file_name))  (2026-08-18)                 │
│    │   │     │     │           → sube "<json_name>.json" a la MISMA carpeta Drive                │
│    │   │     │     │             (reutiliza función runners; log_export_ok; default OFF).         │
│    │   │     │     │             2026-11-12: gestioncompras 3ª query con json_combined=false →    │
│    │   │     │     │             Entrada_de_mercaderia_Pedido_Solped.json SEPARADO del            │
│    │   │     │     │             DATOS_METABASE.json (que sigue con las 2 queries originales)     │
│    │   │     │     └─▶ CONTINUE (siguiente query)                                               │
│    │   │     │                                                                                   │
│    │   │     ├─▶ ¿Tiene clave "queryexcel_sap"?                                                  │
│    │   │     │     ├─▶ Mismo flujo que querygsheet_sap pero:                                     │
│    │   │     │     ├─▶ Upload a Drive como Excel: upload_to_drive()                              │
│    │   │     │     │     └─▶ ⚠ Requiere carpeta en Shared Drive (SA no tiene quota My Drive)   │
│    │   │     │     └─▶ ❌ 403 si folder está en My Drive → fallback local en exports/drive/      │
│    │   │     │           ╔═══════════════════════════════════════════════════════════════════╗    │
│    │   │     │           ║ FIX 2026-07: folder_id movido de My Drive (SA) a Shared Drive    ║    │
│    │   │     │           ║ → upload_to_drive() ahora funciona correctamente                 ║    │
│    │   │     │           ╚═══════════════════════════════════════════════════════════════════╝    │
│    │   │     │                                                                                   │
    │    │   │     ├─▶ ¿query.strip().lower() == "sincro_date"? (2026-08-10)                          │
    │    │   │     │     └─▶ LOG "[SINCRO_DATE]..." + CONTINUE (marcador, NO es query SAP)           │
    │    │   │     │                                                                                   │
    │    │   │     └─▶ ¿Tiene clave "query" o es string? → FLUJO NORMAL SAP → PG                     │
│    │   │           │                                                                             │
│    │   │           ├─▶ ¿query_filter Y no match? → SKIP                                         │
│    │   │           │                                                                             │
│    │   │           ├─▶ ¿MODO INCREMENTAL?                                                        │
│    │   │           │     ├─▶ ¿query NO es dict O dict sin "incremental"?                         │
│    │   │           │     │     └─▶ SKIP (solo queries con config incremental)                    │
│    │   │           │     ├─▶ ¿query es dict CON "incremental"? → continúa                        │
│    │   │           │     └─▶ ¿incremental SIN query_filter Y "run_separate": true?               │
│    │   │           │           └─▶ SKIP "programada por separado (run_separate)"                 │
│    │   │           │               (2026-10-08: Gastos Fijos de contables corre por su job      │
│    │   │           │               horario; con query_filter seteado NO se salta)               │
│    │   │           │                                                                             │
│    │   │           ├─▶ OBTENER ESQUEMA DE COLUMNAS:                                              │
│    │   │           │     ├─▶ get_all_columns() por cada empresa                                  │
│    │   │           │     └─▶ all_cols = unión de todas las columnas + "CompanyDB"               │
│    │   │           │     ¿len(all_cols) <= 1? → SKIP (sin columnas encontradas)                  │
│    │   │           │                                                                             │
│    │   │           ├─▶ PREPARAR TABLA EN POSTGRESQL:                                             │
│    │   │           │     ├─▶ ¿MODO INCREMENTAL?                                                  │
│    │   │           │     │     ├── ¿Tabla existe? → la deja (append)                             │
│    │   │           │     │     └── ¿Tabla NO existe? → CREATE TABLE vacía (fuera de transacción) │
│    │   │           │     │           ┌─────────────────────────────────────────────────────┐     │
│    │   │           │     │           │  ⚠ RIESGO: tabla vacía visible antes de cargar datos│     │
│    │   │           │     │           └─────────────────────────────────────────────────────┘     │
│    │   │           │     └─▶ ¿MODO FULL?                                                         │
│    │   │           │           ├─▶ ¿atomic_refresh? (por-query o config; def. TRUE desde 2026-12-09, opt-out con false)│
│    │   │           │           │     ├── load_table = "<table_name[:58]>__stg" (clamp 58 chars)  │
│    │   │           │           │     ├── to_sql(staging, if_exists='replace') vacía              │
│    │   │           │           │     └── la tabla FINAL sigue visible (NO hay DROP previo)       │
│    │   │           │           └─▶ ¿NO? (full tradicional)                                      │
│    │   │           │                 ├─▶ ¿Tabla existe? → DROP TABLE IF EXISTS CASCADE          │
│    │   │           │                 └─▶ CREATE TABLE vacía (fuera de transacción)               │
│    │   │           │                                                                             │
│    │   │           ├─▶ INICIAR TRANSACCIÓN (with engine.begin() as connection):                 │
│    │   │           │     │                                                                       │
│    │   │           │     ├─▶ ¿MODO INCREMENTAL CON date_column?                                  │
│    │   │           │     │     └─▶ DELETE FROM tabla WHERE date_column BETWEEN :s AND :e        │
│    │   │           │     │           (limpia duplicados del rango incremental)                   │
│    │   │           │     │           ⚠ (2026-08-13) date_column DEBE coincidir con el filtro de │
│    │   │           │     │             fechas de la query SAP ([%0]/[%1]): el DELETE usa          │
│    │   │           │     │             date_column literal. Caso contables "Trazabilidad          │
│    │   │           │     │             Entregas / FC - Motos" → corregido a "Fecha Entrega"      │
│    │   │           │     │             (ver Sección 7)                                            │
│    │   │           │     │                                                                       │
│    │   │           │     └─▶ POR CADA EMPRESA (LESA, RUTA6, MELL, MMSA):                        │
│    │   │           │           ├─▶ get_query_from_manager(empresa, query_name)                  │
│    │   │           │           │     ├─▶ Busca en OUQR (tabla compartida)                       │
│    │   │           │           │     │     ├─▶ Match EXACTO: WHERE "QName" = ?                  │
│    │   │           │           │     │     └─▶ FALLBACK case-insensitive (2026-09-30):          │
│    │   │           │           │     │           WHERE UPPER("QName") = UPPER(?) cubre          │
│    │   │           │           │     │           diferencias de mayúsculas entre empresas       │
│    │   │           │           │     │           (ej. "Despachos de importacion" en RUTA6)      │
│    │   │           │           │     └─▶ Si no, busca en OWTR (tabla personal) + WARNING        │
│    │   │           │           │           (también con fallback case-insensitive)              │
│    │   │           │           ├─▶ ¿query_sql es None? → SKIP (siguiente empresa)               │
│    │   │           │           ├─▶ execute_query_to_df_chunks(empresa, query_sql,               │
│    │   │           │           │     chunk_size=5000, start_date, end_date)                     │
│    │   │           │           │     ├─▶ Reemplaza parámetros [%0]→start_date, [%1]→end_date    │
│    │   │           │           │     ├─▶ [%2]→"1", [%3]→"999999" (rangos cuentas; fix          │
│    │   │           │           │     │     2026-10-06: límite inferior pasó de "100000" a "1"  │
│    │   │           │           │     │     para incluir cuentas punteadas tipo 1.1.01.1.01.001;│
│    │   │           │           │     │     lexicográficamente '1.1...' < '100000' ('.' < '0'   │
│    │   │           │           │     │     en ASCII) → quedaban excluidas de la query SAP      │
│    │   │           │           │     │     "Gastos Fijos" de contables; verificado en 4       │
│    │   │           │           │     │     empresas)                                          │
│    │   │           │           │     ├─▶ Otros [%N]→"DEFAULT"                                   │
│    │   │           │           │     ├─▶ fetchmany(5000) en loop                                │
│    │   │           │           │     └─▶ yield df_chunk (generator)                             │
│    │   │           │           ├─▶ POR CADA CHUNK:                                               │
│    │   │           │           │     ├─▶ ¿chunk vacío? → continuar                              │
│    │   │           │           │     ├─▶ df_chunk['CompanyDB'] = empresa                        │
│    │   │           │           │     ├─▶ transform_global() → normaliza fechas                  │
│    │   │           │           │     ├─▶ local_module.transform() si existe                     │
│    │   │           │           │     ├─▶ dedup columnas: df.loc[:, ~df.columns.duplicated()]    │
│    │   │           │           │     │     (fix 2026-08-10: 'DiscPrcnt' duplicada en RUTA6 →    │
│    │   │           │           │     │      evita ValueError 'cannot reindex on an axis with    │
│    │   │           │           │     │      duplicate labels'; mismo patrón líneas 122/174)     │
│    │   │           │           │     ├─▶ reindex(columns=all_cols) → alinea columnas            │
│    │   │           │           │     └─▶ to_sql(if_exists='append', method=psql_insert_copy)    │
│    │   │           │           │           └─▶ psql_insert_copy = COPY FROM STDIN (CSV via IO)  │
│    │   │           │           │           ⚠ FULL+atomic: el append va a load_table = staging     │
│    │   │           │           ├─▶ sleep(0.5) entre empresas                                    │
│    │   │           │           └─▶ empresa_rows[empresa] = total_filas                          │
│    │   │           │                                                                             │
│    │   │           └─▶ FIN TRANSACCIÓN (commit automático al salir de with)                     │
│    │   │                 ¿Excepción? → ROLLBACK automático + raise                               │
│    │   │                 ⚠ FULL+atomic (2026-11-18): si falla la carga → DROP staging + re-raise │
│    │   │                 ⚠ FULL+atomic → SWAP ATÓMICO (UNA transacción, sin ventana sin tabla):  │
│    │   │                   ¿has_data O la tabla final NO existe?                                  │
│    │   │                     SÍ → DROP TABLE IF EXISTS "<final>" CASCADE; DROP TYPE IF EXISTS    │
│    │   │                          "<final>" CASCADE; ALTER TABLE "<stg>" RENAME TO "<final>"     │
│    │   │                     NO (guard 0 filas) → DROP "<stg>" y CONSERVA el último snapshot     │
│    │   │                          bueno de la tabla final                                        │
│    │   │                                                                                         │
│    │   ├─▶ sleep(1.5) entre queries                                                              │
    │    │   └─▶ gc.collect() → limpia memoria                                                         │
    │    │                                                                                             │
    │    ├─▶ PASO 4b (2026-08-31): ¿combined_json no vacío? → JSON COMBINADO:                        │
    │    │     └─▶ Por cada (folder_id, json_name): a CADA df acumulado agrega                       │
    │    │           df['Query'] = query_name (serie por query, SIN pd.concat → no rellena           │
    │    │           columnas de la otra query) y sube los records combinados con                    │
    │    │           upload_json_to_drive(records, folder_id, json_name) → UN solo                   │
    │    │           "<json_name>.json" con todos los records + campo "Query"                        │
    │    │           ⚠ All-or-nothing: si alguna query del loop falló, este bloque NO corre          │
    │    │             (JSON stale hasta próxima corrida exitosa; scheduler gestioncompras            │
    │    │             3600s prio 3)                                                                  │
    │    │                                                                                             │
    │    ├─▶ FINALLY (2026-08-10): ¿sincro_tables no vacío?                                          │
    │    │     └─▶ Por cada tabla (dict.fromkeys):                                                    │
    │    │           ├─▶ CREATE TABLE IF NOT EXISTS "T" ("sincro_date" TIMESTAMP)                     │
    │    │           ├─▶ DELETE FROM "T"                                                              │
    │    │           └─▶ INSERT INTO "T" ("sincro_date") VALUES (CURRENT_TIMESTAMP)                   │
    │    │           ⚠ try/except interno solo loguea (no enmascara excepción previa; ésta se         │
    │    │             re-propaga); la tabla se escribe IGUAL si la corrida falla                     │
    │    │           ⚠ No-op para tableros sin entry "sincro_date" en config                          │
    │    │                                                                                             │
    │    └─▶ RETORNA: {'queries': N, 'rows': N, 'errors': []}                                        │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ⚠ (2026-09-08, contables) "Informe Ofertas de Venta_Reporte x Línea (Todas                   ║
║  Filtros)" NO matcheaba el QName real en SAP → "No se encontraron columnas"                    ║
║  (etl_sap.py:239) → SKIP (len(all_cols)<=1) → tabla en PG sin datos desde                      ║
║  2026-08-25. FIX: config.json reescrito como UTF-8 (2026-09-01) → resuelve 4/4;                ║
║  full al día (max DocDate 2026-09-08). PENDIENTES DE ENTREGA: query da 20 cols                  ║
║  en LESA pero 16 en RUTA6 (faltan 'Código Planeamiento' y 'Modelo Planeamiento')                ║
║  → el reindex las creaba NULL; hoy el transformer de contables las rellena.                     ║
║  (2026-09-08). Full test: 'PENDIENTES DE ENTREGA' 3.125 filas (LESA 2.325 + RUTA6               ║
║  800) = 3.125 pdtes, 0 vacíos. Detalle y pendientes en Secciones 7/8/9.                         ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ⚠ (2026-09-30) NUEVO TABLERO "maestros" (DATOS MAESTROS SAP → PG): config.json con 13          ║
║  queries SAP full load (SIN incremental, use_checkpoint=true sin lógica — ver Sección 8):       ║
║  Color, Condición de Artículo, Familia, Grupos de artículos, Marca, Modelo, País de Origen,     ║
║  Rodado, Rubro, SubFamilia, SubRubros, Talle, Unidad de Negocios → 13 tablas PG (color,         ║
║  condicion_de_articulo, familia, grupos_de_articulos, marca, modelo, pais_de_origen, rodado,    ║
║  rubro, subfamilia, subrubros, talle, unidad_de_negocios) en DB nueva "maestros" (owner         ║
║  tableros). Corrida manual main.py maestros sap exitosa con las 13 tablas pobladas.             ║
║  Cobertura multi-empresa (verificado contra OUQR): mayoría en LESA/MMSA/RUTA6; "Condición de    ║
║  Artículo" SOLO MMSA+RUTA6; "Marca" SOLO LESA+RUTA6; "Unidad de Negocios" LESA/MMSA/RUTA6       ║
║  (LESA matchea vía el fallback case-insensitive de OUQR); MELL no tiene NINGUNA de estas        ║
║  queries → [SKIP] MELL. Pipeline scheduler "maestros" 3600s/prio3 (main.py maestros sap →       ║
║  cron_maestros.log), insertado entre compras_inc y comex_inc.                                   ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ▲ (2026-11-12) gestioncompras: 3ª querygsheet_sap "Entrada de mercadería + Pedido+ Solped"     ║
║  → 3ª pestaña del sheet DATOS_METABASE (carpeta 1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7) + JSON       ║
║  SEPARADO Entrada_de_mercaderia_Pedido_Solped.json (json_combined=false). El DATOS_METABASE.json ║
║  combinado NO cambia: sigue con SOLO las 2 queries originales (Promedio días Circuito Compras + ║
║  "Promedio días Circuito Compras - SOLPED"). Query ya existente en OUQR de las 4 empresas:      ║
║  LESA 39.197 / RUTA6 2.569 / MMSA 4.418 / MELL 727 = 46.911 filas, 8 columnas + CompanyDB.      ║
║  Corrida real (python main.py gestioncompras): 3 solapas actualizadas, JSON separado con 46.911 ║
║  records y DATOS_METABASE.json con 8.765 records (solo las 2 queries combinadas).              ║
║  El nombre de solapa con "+" fallaba con 400 "Unable to parse range" hasta el fix de           ║
║  URL-encode del rango en lib/gsheet_write.py (2026-11-12; ver Secciones 5 y 9).                 ║
║  NOTA: "Promedio días Circuito Compras - SOLPED" está replicada en las 4 empresas (OUQR) pero   ║
║  MELL devuelve 0 filas (sin OPRQ con CreateDate>=20250101, CANCELED='N', DocStatus<>'C');       ║
║  el pipeline la alcanza y loguea "MELL... sin datos".                                          ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ▲ (2026-11-17) TABLERO calidad: poda del config a 4 entradas (3 SAP + sincro_date) y UNA sola ║
║  incremental. Se dio de baja "Transferencias de motos x serie al almacén 1 (DIARIA)" porque    ║
║  era 100% redundante con "(test)" (verificado en PG: 0 filas de la DIARIA ausentes en la tabla ║
║  test) y porque su query en OUQR tiene DocDate = CURRENT_DATE HARDCODEADO (sin [%0]/[%1]): el  ║
║  incremental con lookback_days 2 borraba 2 días y solo reinsertaba hoy → perdía el día         ║
║  anterior, y el full diario (~05:05) la dejaba vacía. Config final:                            ║
║   • "Transferencias de motos x serie al almacén 1 (test)" →                                    ║
║     Transferencias_de_motos_x_serie_al_almacen_1 — INCREMENTAL                                 ║
║     {lookback_days: 2, date_column: "Fecha_Transferencia"} (la ÚNICA incremental)              ║
║   • "Series retenidas y en proceso planta (test calidad)" →                                    ║
║     Series_retenidas_y_en_proceso_planta (full load)                                           ║
║   • "Series todos los almacenes - calidad" → Series_todos_los_almacenes_calidad (full load)   ║
║   • "sincro_date" → sincro_date                                                                ║
║  Las 2 tablas de Series son full sin incremental y antes solo se refrescaban 1 vez/día         ║
║  (calidad_full, 86400s) → hasta 24 h de atraso (causa del reporte "no está actualizado").      ║
║  Desde 2026-11-17 el job `calidad_series` (main.py calidad sap "Series") las recarga aparte    ║
║  (~9 s) y NO toca la tabla de transferencias (597k filas); desde 2026-11-18 corre cada        ║
║  1800s (30 min), prio2, timeout 900 → cron_calidad.log (antes 3600s/prio3). `sincro_date` se  ║
║  reescribe en cada corrida.                                                                     ║
║  ▲ (2026-11-18) REFRESH ATÓMICO: las 2 queries de Series llevan "atomic_refresh": true        ║
║  (ver Secc. 7): el full crea `<table_name[:58]>__stg`, carga ahí con COPY y al final hace en    ║
║  UNA transacción DROP final CASCADE + DROP TYPE final + ALTER stg RENAME TO final → la tabla   ║
║  nunca queda ausente/vacía para Metabase (el dashboard 532 la lee en vivo). Guard de 0 filas:  ║
║  si la corrida no trae datos y la final existe, dropea la staging y conserva el snapshot       ║
║  anterior; si falla la carga, limpia la staging y re-lanza. Incremental y full sin el flag     ║
║  quedan iguales. Ver Secc. 2.1, 7, 8 y AGENTS §8.1.                                            ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ▲ (2026-11-24) TABLERO biciscargapedidos: export-only SAP → Google Sheets con hook local.     ║
║  El transformer.py del tablero define transform(df) (normaliza "FECHA DE LA OFERTA" a string   ║
║  YYYY-MM-DD: ISO8601 → format=mixed dayfirst=True → serial Excel; NaT/nulos → "") y            ║
║  post_export_sheets(df, folder_id, spreadsheet_name, query_config) OPCIONAL. Tras el upload    ║
║  normal a la pestaña "DATA" (config.json: "tab": "DATA"), etl_sap invoca el hook si existe:    ║
║  particiona por mes YYYY-MM, ordena cronológicamente, crea pestañas faltantes, escribe         ║
║  encabezados+filas en chunks de 5000 con valueInputOption=RAW, limpia SOLO el tail sobrante    ║
║  (sin batchClear previo), expande el grid, reintenta 429/5xx/401 con Retry-After y aplica      ║
║  guard de 10M celdas; idempotente. DATA es la PRIMERA hoja; los meses van después. Serializa   ║
║  numpy/Decimal/Timestamp/NaT. Si el hook devuelve False → log "[POST-EXPORT] error" (no        ║
║  aborta la corrida). NO crea tablas PostgreSQL. Probado contra un spreadsheet temporal en      ║
║  Drive (DATA + 3 pestañas, segunda corrida idempotente, limpieza de fila sobrante; el          ║
║  temporal se envió a papelera). Pendiente la corrida sobre la hoja de producción.               ║
║  ⚠ transform_global corre ANTES del transformer local (dayfirst=True): si SAP devolviera       ║
║  strings ISO mixtos podría dejar NaT antes del parser local (WARN no bloqueante).              ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ▲ (2026-11-27) TABLERO bicicletas_datos: export-only SAP → Google Sheets (10 pestañas) y       ║
║  NUEVO soporte OPCIONAL `query_aliases` en el branch querygsheet_sap de lib/etl_sap.py.        ║
║  `query_aliases` es un dict empresa→QName: para cada empresa, si existe alias se resuelve      ║
║  `source_query = query_aliases[empresa]` antes de `get_query_from_manager` y se loguea         ║
║  `[ALIAS] <empresa>: '<query_name>' -> '<source_query>'`. Permite unificar variantes del QName ║
║  por empresa sin duplicar entradas. NO afecta a tableros sin la clave (default {}). Uso real:   ║
║  "Entrega por series BICICLETAS" con `{"MMSA": "Entregas por Series BICICLETAS"}` (MMSA usa    ║
║  otro nombre de query). Igual que el resto de querygsheet_sap, NO crea tablas PostgreSQL;       ║
║  escribe en pestañas del MISMO spreadsheet (folder 1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo, ID         ║
║  1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc) que usa biciscargapedidos. Ver §3.14.          ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

### 3.2 Pipeline Google Sheets → process_sheets_tablero() en lib/etl_sheets.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                    PIPELINE GOOGLE SHEETS: process_sheets_tablero()                               │
│                    (lib/etl_sheets.py:59)                                                        │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name                                                     │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ google_sheets = config.get("google_sheets", [])                                          │
│    ├─▶ ¿Lista vacía? → return                                                                   │
│    │                                                                                             │
│    └─▶ POR CADA sheet_config en google_sheets[]:                                                 │
│          │                                                                                       │
│          ├─▶ DETECTAR TIPO:                                                                      │
│          │     │                                                                                 │
│          │     ├─▶ ¿Tiene "queryexcel_sheets"? (exportar Excel a Drive)                          │
│          │     │     ├─▶ fetch_sheet_dataframe_direct() → obtiene datos del sheet               │
│          │     │     ├── upload_to_drive() → sube como Excel a Google Drive                      │
│          │     │     │     └─▶ ⚠ Requiere carpeta en Shared Drive (SA no tiene quota My Drive)  │
│          │     │     └─▶ ❌ 403 si folder está en My Drive → fallback local en exports/drive/    │
│          │     │           ╔═══════════════════════════════════════════════════════════════════╗  │
│          │     │           ║ FIX 2026-07: folder_id movido de My Drive (SA) a Shared Drive  ║  │
│          │     │           ║ → upload_to_drive() ahora funciona correctamente               ║  │
│          │     │           ╚═══════════════════════════════════════════════════════════════════╝  │
│          │     │                                                                                 │
│          │     └─▶ ¿Tiene "document_id"? → FLUJO NORMAL SHEETS → PG                            │
│          │           │                                                                           │
│          │           ├─▶ DESCUBRIR HOJAS: discover_all_hojas_from_spreadsheet()                 │
│          │           │     ├─▶ Obtiene access_token (OAuth2 o Service Account)                   │
│          │           │     ├─▶ Detecta mimeType del archivo:                                     │
│          │           │     │     ├─▶ "folder" → busca archivos dentro (recursivo)               │
│          │           │     │     ├─▶ "spreadsheet" → lista hojas via Sheets API v4              │
│          │           │     │     ├─▶ "xlsx/xls" → descarga Excel, parsea con pandas             │
│          │           │     │     └─▶ "csv" → trata como una sola hoja                           │
│          │           │     └─▶ Retorna lista de {document_id, tabla(nombre), hoja(nombre)}      │
│          │           │                                                                           │
│          │           └─▶ POR CADA hoja descubierta:                                              │
│          │                 │                                                                     │
│          │                 ├─▶ clean_name(hoja['tabla']) → nombre de tabla PostgreSQL            │
│          │                 ├─▶ get_columns_direct() → obtiene columnas de la hoja               │
│          │                 │     ├─▶ Detecta mimeType                                           │
│          │                 │     │     ├─▶ Excel: _detect_header_row() + pandas                 │
│          │                 │     │     ├─▶ CSV: detecta separador (; o ,)                        │
│          │                 │     │     └─▶ Sheets API: range_encoded + !1:1                     │
│          │                 │     └─▶ Retorna set de nombres de columna                          │
│          │                 │                                                                     │
│          │                 ├─▶ clean_columns(raw_cols):                                          │
│          │                 │     ├─▶ Convierte fechas a "ene-24", "feb-24", etc.                │
│          │                 │     ├─▶ Limpia strings, maneja NaN → "unnamed"                     │
│          │                 │     └─▶ Deduplica columnas duplicadas (col, col_1, col_2...)        │
│          │                 │                                                                     │
│          │                 ├─▶ unique_cols = dict.fromkeys(clean_cols_list) (preserva orden)    │
│          │                 ├─▶ empty_df = pd.DataFrame(columns=unique_cols)                     │
│          │                 ├─▶ CREATE TABLE via empty_df.to_sql(if_exists='replace')            │
│          │                 │     └─▶ (dentro de transacción engine.begin())                     │
│          │                 │                                                                     │
│          │                 ├─▶ fetch_sheet_dataframe_direct() → obtiene datos completos         │
│          │                 │     └─▶ Misma lógica de detección de mimeType                      │
│          │                 │                                                                     │
│          │                 ├─▶ ¿df no vacío?                                                     │
│          │                 │     ├─▶ df.columns = clean_columns() (normaliza)                   │
│          │                 │     ├─▶ Agrega columnas faltantes con ''                           │
│          │                 │     ├─▶ reindex(columns=unique_cols)                               │
│          │                 │     └─▶ to_sql(if_exists='replace', method=psql_insert_copy)      │
│          │                 │           └─▶ COPY FROM STDIN                                      │
│          │                 │                                                                     │
│          │                 └─▶ ¿df vacío? → log("Sin datos")                                    │
│          │                                                                                       │
│          └── RETORNA: {'hojas': N, 'rows': N, 'elapsed': 'Xs', 'errors': []}                   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.3 Pipeline Siomaa → process_siomal_tablero() en lib/etl_siomal.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                       PIPELINE SIOMAA: process_siomal_tablero()                                   │
│                       (lib/etl_siomal.py:195)                                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name, query_filter=None, incremental_mode=False       │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ siomaa_queries = config.get("siomaa_queries", [])                                       │
│    ├─▶ ¿Lista vacía? → return                                                                   │
│    ├─▶ local_transform = load_local_transformer(tablero_name)                                  │
│    │                                                                                             │
│    └─▶ POR CADA sq en siomaa_queries[]:                                                        │
│          │                                                                                       │
│          ├─▶ Extraer: query_name, table_name                                                    │
│          ├─▶ Detectar modo incremental:                                                         │
│          │     ├─▶ has_incremental_config = sq tiene clave "incremental"                        │
│          │     └─▶ use_incremental = incremental_mode OR has_incremental_config                 │
│          │                                                                                       │
│          ├─▶ DETECTAR TIPO DE ORIGEN:                                                           │
│          │     │                                                                                 │
│          │     ├─▶ ¿Tiene "source_table"? → ES DERIVADO (lee de otra DB PostgreSQL)             │
│          │     │     │                                                                           │
│          │     │     ├─▶ source_db = "siomaa" (default) o "siomaavs"                            │
│          │     │     ├─▶ ¿use_incremental?                                                      │
│          │     │     │     ├─▶ DELETE FROM target WHERE FECHA >= inc_start_date                 │
│          │     │     │     └─▶ _read_from_source_table() con filtro de fecha                    │
│          │     │     └─▶ ¿full? → _read_from_source_table() sin filtro (todo)                  │
│          │     │                                                                                 │
│          │     │     _read_from_source_table():                                                  │
│          │     │     ├─▶ ¿source_db == 'siomaa'? → engine = conexión a DB siomaa               │
│          │     │     ├─▶ ¿source_db == 'siomaavs'? → engine = conexión a DB siomaavs            │
│          │     │     ├─── Verifica que tabla exista en origen                                   │
│          │     │     ├─▶ SELECT * FROM source_table (con o sin WHERE FECHA >=)                  │
│          │     │     └─▶ Aplica transform_func (local_transform) si existe                      │
│          │     │                                                                                 │
│          │     ├─▶ ¿NO tiene "source_table"? → ES API DIRECTA                                   │
│          │     │     │                                                                           │
│          │     │     ├─▶ ¿query_name == "patentamientos"?                                        │
│          │     │     │     └─▶ target_engine = get_sioma_engine() (DB separada "siomaa")        │
│          │     │     └── ¿use_incremental?                                                      │
│          │     │           ├─▶ DELETE FROM target WHERE FECHA >= inc_start_date                  │
│          │     │           └─▶ fetch_and_save_siomaa(start_date=inc_start_date)                  │
│          │     │                                                                                 │
│    │          │     NOTA INCIDENTE (2026-08-25):                                                │
│    │          │     - Starvation en ventana 00-06: siomaa (prio=5, la más baja) no              │
│    │          │       corría desde 2026-08-21 02:43 (4 días); API respondía OK pero no          │
│    │          │       había datos nuevos → fix: prio 5→3 + overdue guard en scheduler.         │
│    │          │     - Backfill: main.py siomaa (lookback 3d), luego reparación de hueco:      │
│    │          │       faltaba 08-21 y 08-20 tenía undercount (2114 vs API 3173). Se re-        │
│    │          │       fetch desde API en siomaa.patentamientos + reprocesó                    │
│    │          │       tiers.patentamientos_tiers y siomaavs.PATENTAMIENTOS_VINNES_ENRIQUE-    │
│    │          │       CIDA (DELETE>=fecha + reinsert, bulk COPY). max FECHA=08-24.            │
│    │          │     - NOTA 08-23: NO tiene datos porque la API devuelve 0 ese día             │
│    │          │       (fin de semana), es esperado, no un hueco.                              │
│    │          │     NOTA INCIDENTE (2026-10-01) CAUSA RAÍZ SUBCONTEO:                          │
│    │          │     - La API ObtenerPatentamientos incorpora registros con FECHA pasada        │
│    │          │       durante ~60 días (data "asienta" con demora). El incremental diario      │
│    │          │       (lib/etl_siomal.py:293-294) decide use_incremental =                     │
│    │          │       incremental_mode OR has_incremental_config → con la config               │
│    │          │       tableros/siomaa/config.json:8 {lookback_days:3} NUNCA corre full         │
│    │          │       (aunque se invoque main.py siomaa). Borra y re-busca SOLO 3 días;        │
│    │          │       registros que entran a la API >3 días después de su FECHA se             │
│    │          │       pierden → subconteo creciente: Jul -1.175, Ago -5.152, Sep -5.928,       │
│    │          │       y residuos en meses viejos (Ene +2, Abr +21, …; 0 tras full).            │
│    │          │     - FIX: full reload manual 2026-10-01 (TRUNCATE + fetch_and_save_siomaa     │
│    │          │       start_date='2021-01-02' → evita is_initial_load replace del 1er batch,   │
│    │          │       conserva schema de 26 cols) → siomaa.patentamientos 3.135.574 filas;     │
│    │          │       luego tiers.patentamientos_tiers (3.135.574 + REFRESH 3 MVs) y           │
│    │          │       siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA (3.135.574 + _enrich +        │
│    │          │       exports) → DIF 0 vs API en TODOS los meses muestreados 2021-2026;        │
│    │          │       Sept DB = 81.521 (antes 75.593). Duración ~28 min.                       │
│    │          │     - AUTOMATIZACIÓN (2026-10-01): scripts/siomaa_full_reload_runner.py        │
│    │          │       (semanal, ver NOTA RUNNER al final) absorbe el drift; el diario          │
│    │          │       (main.py siomaa) SIGUE siendo incremental lookback 3.                    │
│    │          │     └── ¿full? → fetch_and_save_siomaa(start_date='2021-01-02') (piso         │
│    │          │          2021-01-01 por diseño; la API tiene histórico 2019/2020 → consultar   │
│    │          │          con el usuario si ampliar; antes decía 2023-01-01, 2026-10-01)        │
│          │     │                                                                                 │
│          │     │     fetch_and_save_siomaa() (lib/siomaa_conn.py):                              │
│          │     │     ├─▶ NOTA (2026-08-03): fetch_and_save_siomaa es la versión SÍNCRONA        │
│          │     │     │     (etl_siomal.py la importa). Existen helpers async                    │
│          │     │     │     (fetch_batch_async, fetch_all_batches_async) en siomaa_conn.py pero  │
│          │     │     │     NO son usados por los pipelines actuales.                            │
│          │     │     ├─▶ Genera rangos de 30 días (get_date_ranges)                            │
│          │     │     ├─▶ Por cada rango:                                                         │
│          │     │     │     ├─▶ GET https://siomaa.com/V2/aPI/MotosApi/ObtenerPatentamientos?    │
│          │     │     │     │   ?FechaDesde=...&FechaHasta=...&Usuario=...&Password=...          │
│          │     │     │     ├─▶ Retry: hasta 3 intentos con delay de 5s                         │
│          │     │     │     └─▶ ¿Status 200? → guarda batch                                     │
│          │     │     ├─▶ Ordena batches por fecha                                                │
│          │     │     ├─▶ Por cada batch:                                                         │
│          │     │     │     ├─▶ pd.DataFrame() → normaliza columnas a UPPER                      │
│          │     │     │     ├─▶ Extrae FECHA (saca T de timestamp)                               │
│          │     │     │     ├─▶ ¿Primer batch en full load? → mode='replace'                    │
│          │     │     │     ├─▶ ¿Siguientes? → mode='append'                                    │
│          │     │     │     └─▶ to_sql() con COPY FROM STDIN                                     │
│          │     │     └─▶ Retorna total_records                                                   │
│          │     │                                                                                 │
│          │     └─▶ _write_to_target_table() → INSERT en PostgreSQL target                       │
│          │           ├─▶ ¿if_exists='replace' (full) o 'append' (incremental)?                  │
│          │           └─▶ ¿Error "DependentObjectsStillExist"?                                    │
│          │                 ├─▶ Detecta MV (Materialized Views) dependientes                      │
│          │                 ├─▶ TRUNCATE TABLE CASCADE                                            │
│          │                 ├─▶ INSERT datos                                                      │
│          │                 └─▶ REFRESH MATERIALIZED VIEW para cada MV                            │
│          │                                                                                       │
│          └─▶ ¿tablero_name == "siomaavs" Y source_table existe Y row_count > 0?                 │
│                └─▶ _enrich_siomaavs() → enriquecimiento cross-DB con vinnes:                     │
│                      ├─▶ ALTER TABLE ADD COLUMN IF NOT EXISTS coincide INTEGER DEFAULT 0         │
│                      │        + ADD COLUMN IF NOT EXISTS "CompanyDB" TEXT                        │
│                      │        + ADD COLUMN IF NOT EXISTS "itemName" TEXT                         │
│                      │        + ADD COLUMN IF NOT EXISTS "custmrName" TEXT                       │
│                      ├─▶ SELECT DISTINCT ON ("internalSN") "internalSN", "CompanyDB",            │
│                      │        "itemName", "custmrName" de vinnes:                               │
│                      │        (vinnes.detalle_de_vines_entregados, SAP multi-empresa)            │
│                      │        ORDER BY "internalSN", "dlvryDate" DESC NULLS LAST                 │
│                      │        → 24 VINs con 2 filas: DISTINCT ON toma la entrega más reciente   │
│                      ├─▶ Crea temp _temp_vinnes_match (vin TEXT, companydb TEXT,                 │
│                      │        itemname TEXT, custmrname TEXT) chunks 5000                     │
│                      ├─▶ UPDATE t SET coincide=1, "CompanyDB"=v.companydb,                     │
│                      │        "itemName"=v.itemname, "custmrName"=v.custmrname FROM temp v     │
│                      │        WHERE v.vin = t."VIN"                                             │
│                      │          AND (t."CompanyDB" IS NULL OR t."itemName" IS NULL)             │
│                      │        → Filas sin match: CompanyDB/itemName/custmrName = NULL       │
│                      ├─▶ Stats coincide=0/1 → log                                                │
│                      └─▶ DROP TABLE temp                                                         │
│                                                                                                   │
│          └─▶ _handle_siomaa_drive_exports(engine, config)                                       │
│                ├─▶ POR CADA exp en config.get("drive_exports", []):  → _handle_siomaa_export(   │
│                │      engine, exp, kind="excel") → upload_to_drive (Excel .xlsx)                 │
│                └─▶ POR CADA exp en config.get("gsheet_exports", []): → _handle_siomaa_export(   │
│                       engine, exp, kind="gsheet") → upload_dataframe_to_gsheet (lib/gsheet_write.│
│                       py, pestaña "Datos" por defecto o exp["sheet_name"])                       │
│                      _handle_siomaa_export:                                                      │
│                            ├─▶ query PostgreSQL de source_table (siomaa/siomaavs)                │
│                            ├─▶ Aplicar filtros (ej: MARCA == "TVS") y exclude_blank             │
│                            ├─▶ Exportar según kind (Excel o Google Sheet)                        │
│                            └─▶ Carpeta: exp.get("folder_id")                                    │
│                                                                                                   │
│  ╔════════════════════════════════════════════════════════════════════════════════════════════╗ │
│  ║ NOTA DEPENDENCIAS SIOMAA (2026-08-31, verificado en código):                                ║ │
│  ║ - "main.py siomaa" = FILTRO DE FUENTE: recorre TODOS los tableros con siomaa_queries        ║ │
│  ║   (+ siomaa, siomaavs) vía filter_tableros_by_source('siomaa') (lib/etl_config.py:30).      ║ │
│  ║   UN run actualiza en cadena: siomaa.patentamientos → tiers.patentamientos_tiers →          ║ │
│  ║   siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA (+ drive_exports, ej: MARCA TVS).              ║ │
│  ║ - NO existen triggers automáticos '_trigger_siomaavs_update'/'_trigger_tiers_update'        ║ │
│  ║   en el código (grep 0 matches); la doc docs/AGENTS.md §10 y docs/pipeline-siomaa.md        ║ │
│  ║   los mencionan pero son OBSOLETOS. Dependientes se actualizan SOLO vía el filtro de         ║ │
│  ║   fuente siomaa (siomaa diario 00-06, siomaavs_inc c/3600s, o manual tiers siomaa           ║ │
│  ║   incremental). tiers_inc es SOLO SAP. Ver Secciones 1, 2.1, 8 y 9.                         ║ │
│  ╚════════════════════════════════════════════════════════════════════════════════════════════╝ │
│  ║ NOTA (2026-09-16): siomaavs exporta a 2 destinos → Excel "Patentamientos_Enriquecidos_TVS.│ │
│  ║   xlsx" (drive_exports) + Google Sheet "Patentamientos_Enriquecidos_TVS" pestaña "Datos"    │ │
│  ║   con ID 1IipdiJ7OgMwCR863LO2EipfszyqoHbSLaaQvxO02zFk (gsheet_exports), ambos en carpeta    │ │
│  ║   1HYGT5mzRSRSwycx987kXyOOaenF9BUcd, filtro MARCA="TVS" excluyendo custmrName vacío.        │ │
│  ╚════════════════════════════════════════════════════════════════════════════════════════════╝ │
│  ║ NOTA RUNNER SEMANAL (2026-10-01) scripts/siomaa_full_reload_runner.py:                       │ │
│  ║   - Recrea la cadena completa: 1) siomaa.patentamientos (TRUNCATE + fetch_and_save_siomaa    │ │
│  ║     start_date='2021-01-02'); 2) tiers.patentamientos_tiers (TRUNCATE CASCADE + read +      │ │
│  ║     bulk COPY + REFRESH mv_patentamiento_fecha/mv_stock_base/mv_market_share_mensual);       │ │
│  ║     3) siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA (TRUNCATE + bulk COPY + _enrich_siomaavs   │ │
│  ║     + _handle_siomaa_drive_exports). Duración ~28 min.                                       │ │
│  ║   - Lock propio .locks/etl_siomaa_full.lock (expiración 240 min, patrón PID|timestamp).      │ │
│  ║   - ⚠ (2026-10-19, QA no bloqueante) NO toma etl_siomal.lock → riesgo de corrida manual       │ │
│  ║     main.py siomaa durante un reload (el runner difiere los jobs del scheduler, no manuales). │ │
│  ║   - Mientras corre difiere siomaa/siomaavs_inc/tiers_inc en scheduler_state.json (last_run   │ │
│  ║     a +2h; keeper thread reafirma cada 60s porque el scheduler reescribe el estado; se       │ │
│  ║     restauran los valores originales en finally) — el defer manual deja un residuo           │ │
│  ║     cosmético en el estado que el scheduler auto-corrige.                                    │ │
│  ║   - Guards de 0 filas: si el full de patentamientos devuelve 0 o el read sale vacío,        │ │
│  ║     ABORTA antes de propalar el vaciado a tiers/siomaavs (exit 1).                           │ │
│  ║   - Scheduler: siomaa_full (604800s/prio4/timeout 7200/window 00-06 → cron_siomaa_full.log; │ │
│  ║     last_run inicial = now → 1ª corrida ~2026-10-08; logrotate.conf bloque diario/rotate 7).│ │
│  ║   - El validador (main_validador.py siomaa) tarda >10 min con 3.1M filas (timeout 30 min OK).│ │
│  ╚════════════════════════════════════════════════════════════════════════════════════════════╝ │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.4 Pipeline DEPC → process_depc_tablero() en lib/etl_depc.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                        PIPELINE DEPC: process_depc_tablero()                                      │
│                        (lib/etl_depc.py:14)                                                      │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name, incremental_mode=False                             │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ depc_queries = config.get("depc_queries", [])                                           │
│    ├─▶ ¿Lista vacía? → return                                                                   │
│    ├─▶ local_transform = load_local_transformer()                                              │
│    │                                                                                             │
│    └─▶ POR CADA dq en depc_queries[]:                                                          │
│          │                                                                                       │
│          ├─▶ Extraer: query_name, table_name, estado (filtro), lookback_days, companies         │
│          │                                                                                       │
│          ├─▶ DETERMINAR start_date:                                                             │
│          │     ├─▶ ¿incremental_mode? → hoy - lookback_days                                    │
│          │     └─▶ ¿full? → "2026-01-01"                                                        │
│          │                                                                                       │
│          ├─▶ ¿dq tiene clave "companies"? (lista de {companydb, base_url, api_key_env})?        │
│          │     └─▶ MODO MULTI-EMPRESA (agrega columna COMPANYDB):                               │
│          │           └─▶ POR CADA comp en companies (idx 0..n):                                 │
│          │                 ├─▶ comp_url = comp["base_url"]; comp_key = os.getenv(api_key_env)   │
│          │                 ├─▶ fetch_and_save_depc(... companydb=comp["companydb"],             │
│          │                 │     base_url=comp_url, api_key=comp_key,                           │
│          │                 │     reset=(idx == 0),          ◀─ solo la 1ª hace DROP+replace     │
│          │                 │     include_companydb=True)    ◀─ vista _Detalle con COMPANYDB     │
│          │                 └─▶ acumula total_records                                            │
│          │                                                                                       │
│          └─▶ ¿SIN "companies"? → MODO LEGACY (comportamiento previo idéntico,                   │
│               protege `contables`): fetch_and_save_depc(... transform_func)                     │
│                │                                                                                 │
│                ├─▶ fetch_and_save_depc() (lib/depc_conn.py:101):                                │
│                │     │                                                                           │
│                │     │     ├─▶ Genera rangos de 30 días (get_date_ranges)                             │
│                │     │     │                                                                           │
│                │     │     ├─▶ failed_blocks = 0 ◀─ (2026-10-29: nuevo — counter de bloques fallidos) │
│                │     │     └─▶ Por cada rango:                                                         │
│                │     │     ├─▶ page = 1; total = None                                           │
│                │     │     └─▶ WHILE (paginación dentro del rango):                             │
│                │     │           ├─▶ fetch_depc_batch(f_desde, f_hasta, estado, limit,          │
│                │     │           │     base_url, api_key, page):                                │
│                │     │           │     ├─▶ GET {base_url}/api/motomel/reporte/pedidos           │
│                │     │           │     │      ?limit=1000&fecha_desde=...&fecha_hasta=...       │
│                │     │           │     │      &page=N&estado=...  + Header X-API-KEY            │
│                │     │           │     │      (base_url default https://pedidos.motomel.com.ar) │
│                │     │           │     └─▶ ¿200? → retorna data JSON                           │
│                │     │           │                                                              │
│                │     │           ├─▶ ¿Error/status ≠ 200? → FAILED_BLOCKS += 1; log "[DEPC] BATCH ...: ERROR Status <code>"; BREAK (no rompe la corrida)
│                │     │           │                                                              │
│                │     │           ├─▶ ¿pedidos vacío? → BREAK (fin de rango)                     │
│                │     │           ├─▶ total = recordsFiltered o recordsTotal (para paginar)      │
│                │     │           ├─▶ ¿acumulado >= total? → BREAK  ◀─ fin de paginación del      │
│                │     │           │     rango                                                     │
│                │     │           └─▶ page += 1                                                  │
│                │     │                                                                           │
│                │     ├─▶ Por cada batch exitoso:                                                 │
│                │     │     ├─▶ normalize_pedido() → extrae campos del JSON                      │
│                │     │     │     ├─▶ id, cliente, estado, vendedor, fecha, total,               │
│                │     │     │     │   cantidad_unidades, area, detalles (JSON array)              │
│                │     │     │     └─▶ _clean_unicode() → reemplaza caracteres Unicode            │
│                │     │     ├─▶ Columnas a UPPER                                                  │
│                │     │     ├─▶ ¿companydb? → df_batch['COMPANYDB'] = companydb                  │
│                │     │     ├─▶ Aplica transform_func si existe                                  │
│                │     │     ├─▶ mode = 'replace' SOLO si (full Y primer batch Y reset)           │
│                │     │     │     → DROP VIEW + DROP TABLE + create; si no → 'append'            │
│                │     │     └─▶ to_sql(if_exists='append', method=COPY)                          │
│                │     │                                                                           │
│                │     ├─▶ ¿Full load Y reset Y con datos? → CREA VISTA "{table}_Detalle":        │
│                │     │     └─▶ json_array_elements("DETALLES"::json) → desanida el array        │
│                │     │           ├─▶ producto, modelo, codigo_sap, cantidad, subtotal            │
│                │     │           └─▶ ¿include_companydb? → incluye p."COMPANYDB" en el SELECT  │
│                │     │                                                                           │
│                │     ├─▶ ¿total_records > 0? (2026-09-17, TODOS los modos: full e incremental,  │
│                │     │     multi-empresa y legacy) → rebuild_detalle_filtrado(engine,            │
│                │     │     "{table}_Detalle"):                                                   │
│                │     │     ├─▶ GUARD (information_schema.views): ¿existe la vista?              │
│                │     │     │     └─▶ NO → log "[DEPC] Vista ... no encontrada, se omite la      │
│                │     │     │          tabla Detalle_Pedidos_Filtrados" + return                  │
│                │     │     ├─▶ DROP TABLE IF EXISTS "Detalle_Pedidos_Filtrados" CASCADE         │
│                │     │     └─▶ CREATE TABLE "Detalle_Pedidos_Filtrados" AS                       │
│                │     │           SELECT * FROM "{table}_Detalle"                                 │
│                │     │           WHERE modelo NOT IN ('FLETE','FLETES','BAULERA','VARIOS')       │
│                │     │           → SOLO LÍNEAS DE MOTO (excluye fletes, bauleras y varios)       │
│                │     │                                                                           │
│                │     └─▶ RETORNA: (total_records, failed_blocks) ◀─ TUPLA de 2 valores          │
│                │                                                                                 │
│                └─▶ RETORNA: {'tables': N, 'rows': N, 'elapsed': 'Xs', 'errors': []}            │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

> **NOTA VERIFICACIÓN E2E (2026-08-31, cierre):** El endpoint de Magny `https://pedidos.magny.com.ar/api/motomel/reporte/pedidos` YA responde 200 (antes 404 desde este server). `main.py carros depc` (full reload desde 2026-01-01) sincronizó AMBAS empresas automáticamente: LESA 2187 filas (COMPANYDB='LESA', max FECHA 2026-08-30) + MAGNY 696 filas (COMPANYDB='MAGNY', max FECHA 2026-09-01; 695 "Enviado a administración" + 1 "Borrador"; rango del tenant desde 2026-01-08) = 2883 pedidos. La paginación por page respetó `recordsTotal` (ej. MAGNY 2026-07-30→08-28 = 102 filas = recordsTotal 102). La estructura de respuesta MAGNY es IDÉNTICA a la de Motomel: `estado` y `area` vienen como NOMBRE ("Enviado a administración", "TVS"), NO como ID → los mappings del proveedor (idEstado 4=Enviado, idArea 4690=TVS) NO son necesarios para cargar (se usan sin filtro). Vista `Pedidos_Detalle` con COMPANYDB verificada con pedido MAGNY 796 (TVS RAIDER). El scheduler `carros` (cada 4h, full 2026-01-01→hoy) ya corre ambas empresas sin cambios.

> **NOTA TABLA FILTRADA (2026-09-17):** Se creó la tabla `Detalle_Pedidos_Filtrados` ("solo motos") en `lib/depc_conn.py` (único archivo modificado, +31 líneas): constantes `DETALLE_FILTRADO_TABLE = "Detalle_Pedidos_Filtrados"` y `EXCLUDE_MODELOS = ("FLETE","FLETES","BAULERA","VARIOS")`, función `rebuild_detalle_filtrado(engine, view_name)` con guard de existencia de la vista vía `information_schema` (si no existe, loguea y omite). Se llama al final de `fetch_and_save_depc()` cuando `total_records > 0`, en TODOS los modos (full, incremental, multi-empresa y legacy). Motivo: el usuario detectó en `carros` que el detalle de pedidos incluía líneas que NO son motos (fletes "FLETES <ciudad> <marca> PIE/CAJON", bauleras "BAULERAS ..."/"KIT BAULERA ..." y VARIOS = 2.660 líneas no-moto en carros). Como la creación vive en `lib/depc_conn.py` (función compartida por ambos tableros DEPC, sin config por tablero), `contables` recibe la misma tabla automáticamente — misma metodología que la vista `Pedidos_Detalle`. Verificado en producción (2026-09-17: run manual `main.py carros depc` + `main.py contables depc` + run automático del scheduler `carros`): `carros.Detalle_Pedidos_Filtrados` y `contables.Detalle_Pedidos_Filtrados` ambas con 23.628 filas motos (LESA 18.676 + MAGNY 4.952), 0 filas FLETE/FLETES/BAULERA/VARIOS, idénticas al conteo de motos de la vista `Pedidos_Detalle` de cada DB; esquema = el de la vista (14 columnas, incluye COMPANYDB). NOTA de diseño (WARN code-guardian, no bloqueantes): (1) en multi-empresa la rebuild se repite por empresa (DROP+CREATE por llamada; estado final correcto); (2) ventana transitoria de DROP CASCADE; (3) en incremental sin full previo la vista no existe → se omite (riesgo nulo: el scheduler corre full cada 4h).

> **NOTA INCREMENTAL DEPC (2026-10-27):** Primer uso real del modo incremental DEPC (la sesión lo documentó como job del scheduler `carros_inc`, cada 30 min; ⚠ DRIFT CORREGIDO 2026-10-30: ese job NO existe en scheduler.py — la frescura de 30 min quedó en `carros`/`contables_depc` a 1800s, ver Sección 2.1). El DELETE de deduplicación en `lib/etl_depc.py` (~línea 54) usaba `WHERE FECHA BETWEEN` SIN comillas → PostgreSQL foldaba el identificador a minúscula (`fecha`) y fallaba con `UndefinedColumn` (el camino incremental DEPC nunca se había ejecutado antes; `carros` y `contables_depc` siempre corrieron full 2026-01-01→hoy). Fix: `WHERE "FECHA" BETWEEN` (comillas → columna real, case-sensitive). Tras el fix, run manual `main.py carros depc incremental` completó OK: LESA 36 + MAGNY 11 = 47 filas del último día. Ver también Sección 8 (bloque etl_depc.py).

> **NOTA GATE FAILED_BLOCKS (2026-10-29):** Si un bloque de la API DEPC falla (status ≠ 200), el counter `failed_blocks` incrementa y el pipeline retorna `(total_records, failed_blocks)` como tupla de 2 valores (antes solo retornaba `total_records`). En `process_depc_tablero()`: si `failed_blocks > 0`, el atomic_swap_se se Salta — se droppea la staging recién creada y se conserva la tabla vigente; se loguea "Staging descartada por N bloque(s) fallido(s)". Esto evita promover staging incompleta con huecos de datos cuando algún bloque de rango/paginación no respondió OK. Sin cambios de cadencia ni comportamiento funcional normal (si todos los bloques son exitosos, flow idéntico a previo).

### 3.5 Pipeline SQL Server → process_sqlserver_tablero() en lib/etl_sqlserver.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                     PIPELINE SQL SERVER: process_sqlserver_tablero()                               │
│                     (lib/etl_sqlserver.py:13)                                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name, incremental_mode=False                             │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ sqlserver_queries = config.get("sqlserver_queries", [])                                 │
│    ├─▶ ¿Lista vacía? → return                                                                   │
│    ├─▶ local_transform = load_local_transformer()                                              │
│    │                                                                                             │
│    └─▶ POR CADA sq en sqlserver_queries[]:                                                      │
│          │                                                                                       │
│          ├─▶ Extraer: query_name, table_name, connection + SQL                           │
│          │     ├─▶ connection = sq.get("connection", "default")  (2026-10-30)                  │
│          │     └─▶ SQL = resolve_sqlserver_sql(sq)  (2026-12-17):                               │
│          │           - "sql" (texto libre) tiene prioridad                                      │
│          │           - atajo "table"/"view" (ej. "dbo.LineasEnPreparacion_v2")                  │
│          │             → "SELECT * FROM [dbo].[...]"                                            │
│          │           - si no hay ninguno → error explícito (errors[] + etl_freshness)           │
│          │                                                                                       │
│          ├─▶ get_sqlserver_engine(connection) → conexión a SQL Server via mssql+pymssql        │
│          │     └─▶ MULTI-CONEXIÓN: ENV_FILES = {                                               │
│          │           "default": "conf/sqlserver.env",  ← transportes (contables ya NO usa SQL Server, 2026-10-30) │
│          │           "imrp":    "conf/imrp.env",       ← tablero imrp (permisos 600, NO git)    │
│          │           "wms":     "conf/wms.env" }       ← WMS SYNC_PROD 172.26.3.9 (2026-12-17; │
│          │                                               usada por transportes → MovimientosPickingWMS)   │
│          │         Cada archivo se lee con dotenv_values() (independiente por conexión);        │
│          │         variables: SQLSERVER_ADDRESS, USER, PASSWORD, DATABASE.                     │
│          │         Falla EXPLÍCITO si la conexión no existe en ENV_FILES o si falta alguna       │
│          │         variable. user/password se escapan con urllib.parse.quote(..., safe='').      │
│          │         Backward compatible: get_sqlserver_engine() sin args = "default".             │
│          │                                                                                       │
│          ├─▶ inc = sq.get("incremental") SOLO si incremental_mode (2026-12-17)                  │
│          │     ├─▶ date_column (obligatoria) + lookback_minutes (def. 1) + start_date           │
│          │     ├─▶ since = MAX(date_column) en PG - lookback; si no hay tabla → start_date      │
│          │     └─▶ SQL = SELECT * FROM ( <sql base> ) AS wms_inc WHERE [date_column] >= :since  │
│          │                                                                                      │
│          ├─▶ fetch_sqlserver_to_dataframe(engine, query, params={"since": since})               │
│          │     └─▶ pd.read_sql(text(query), conn, params=params)                                │
│          │                                                                                      │
│          ├─▶ ¿df vacío? → SKIP (WARN; en incremental record_load ok sin borrar)                 │
│          │                                                                                      │
│          ├─▶ df.columns = [c.upper() for c in df.columns]                                       │
│          ├─▶ local_transform(df) si existe                                                      │
│          │                                                                                      │
│          ├─▶ MODO INCREMENTAL (2026-12-17):                                                     │
│          │     └─▶ DELETE FROM tabla WHERE date_column >= :since + to_sql(append)               │
│          │           → conserva el histórico anterior ("no perder los viejos")                  │
│          │                                                                                      │
│          └─▶ MODO FULL: to_sql(if_exists='replace') → COPY FROM STDIN                           │
│                └─▶ (dentro de transacción engine.begin())                                       │
│                └─▶ record_load(status="ok", max_date=...) / record_load(status="error")         │
│                                                                                                   │
│          RETORNA: {'tables': N, 'rows': 0, 'elapsed': 'Xs', 'errors': [...]}                    │
│            └─▶ etl_cli.py propaga errors[] a _TABLERO_ERRORS → exit 1 (2026-12-17, regla #9)    │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.6 Pipeline SQLite → process_sqlite_tablero() en lib/etl_sqlite.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                        PIPELINE SQLITE: process_sqlite_tablero()                                  │
│                        (lib/etl_sqlite.py:14)                                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name, incremental_mode=False                             │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ sqlite_queries = config.get("sqlite_queries", [])                                       │
│    ├─▶ ¿Lista vacía? → return                                                                   │
│    ├─▶ local_transform = load_local_transformer()                                              │
│    │                                                                                             │
│    └─▶ POR CADA sq en sqlite_queries[]:                                                         │
│          │                                                                                       │
│          ├─▶ Extraer: db_path (archivo .db), table_name                                         │
│          │                                                                                       │
│          ├─▶ ¿db_path no existe? → ERROR + continue                                             │
│          │                                                                                       │
│          ├─▶ Abre SQLite connection                                                             │
│          ├─▶ Descubre tablas: SELECT name FROM sqlite_master WHERE type='table'                 │
│          │                                                                                       │
│          └─▶ POR CADA tabla en SQLite:                                                           │
│                │                                                                                 │
│                ├─▶ pd.read_sql_query(f"SELECT * FROM [{tbl}]")                                  │
│                ├─▶ Columnas a UPPER                                                             │
│                ├─▶ final_table = table_name (si config) o tbl (si no)                          │
│                ├─▶ local_transform(df) si existe                                                 │
│                └─▶ to_sql(if_exists='replace', method=psql_insert_copy) → COPY FROM STDIN      │
│                      └─▶ (dentro de transacción engine.begin())                                │
│                                                                                                   │
│          RETORNA: {'tables': N, 'rows': N, 'elapsed': 'Xs', 'errors': []}                       │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.7 Pipeline CIFS → process_cifs_tablero() en lib/etl_cifs.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                       PIPELINE CIFS: process_cifs_tablero()                                       │
│                       (lib/etl_cifs.py:52)                                                       │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ENTRADA: engine, config, tablero_name, query_filter=None, incremental_mode=False          │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│    │                                                                                             │
│    ├─▶ cifs_queries = config.get("cifs_queries", [])                                             │
│    ├─▶ ¿Lista vacía? → return                                                                   │
│    ├─▶ local_transform = load_local_transformer(tablero_name)                                  │
│    │                                                                                             │
│    └─▶ POR CADA cq en cifs_queries[]:                                                          │
│          │                                                                                       │
│          ├─▶ Extraer: server/share, columns (filtro), separator, tabla destino                  │
│          ├─▶ .env: conf/cifs.env → CIFS_USER, CIFS_PASSWORD                                    │
│          ├─▶ _register_session(server) → smbclient.register_session(user/pass)                │
│          │                                                                                       │
│          ├─▶ ORIGEN DE DATOS (SAP, exporta TXT a share SMB):                                    │
│          │     ├─▶ fetch query SAP multi-empresa (get_query_from_manager + chunks)             │
│          │     ├─▶ transform_global() (CompanyDB + fechas)                                     │
│          │     ├─▶ local_transform() si existe                                                 │
│          │     └─▶ _export_to_txt(df, columns, separador) → csv/sep sin header              │
│          │           └─▶ bytes UTF-8                                                           │
│          │                                                                                       │
│          ├─▶ _upload_file(bytes, smb_full_path) → smbclient.open_file(path,'wb').write        │
│          │     │                                                                               │
│          │     └─▶ ¿Falla el SMB? → FALLBACK a archivo local (exporta a disco)                │
│          │                                                                                       │
│          └─▶ RETORNA: {'queries': N, 'rows': N, 'elapsed': 'Xs', 'errors': []}                 │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.8 Runners dedicados (scripts/stockmotos_runner.py, scripts/asignaciones_magny_runner.py, scripts/gestion_ventas_repuestos_runner.py, scripts/pendientes_repuestos_runner.py, scripts/asignaciones_repuestos_runner.py, scripts/pendientes_entrega_motos_jt_runner.py)

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                     RUNNERS DEDICADOS (scheduler via scripts/)                                     │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  Son ejecutados por el scheduler como pipelines propios (stockmotos, asignaciones_magny,          │
│  gestion_ventas_repuestos, pendientes_repuestos, asignaciones_repuestos, pendientes_entrega_motos_jt):│
│  ├─▶ cmd: python scripts/stockmotos_runner.py        → cron_stockmotos.log                       │
│  ├─▶ cmd: python scripts/asignaciones_magny_runner.py → cron_asignaciones_magny.log              │
│  ├─▶ cmd: python scripts/gestion_ventas_repuestos_runner.py → cron_gestion_ventas_repuestos.log  │
│  ├─▶ cmd: python scripts/pendientes_repuestos_runner.py → cron_pendientes_repuestos.log          │
│  ├─▶ cmd: python scripts/asignaciones_repuestos_runner.py → cron_asignaciones_repuestos.log      │
│  ├─▶ cmd: python scripts/pendientes_entrega_motos_jt_runner.py → cron_pendientes_entrega_motos_jt.log │
│                                                                                                   │
│  Los 6 runners:                                                                                  │
│  ├─▶ LOCK_EXPIRATION_MINUTES = 15 (los 6 runners siguen en 15; etl_cli.py=90 desde 2026-12-04,  │
│  │     scheduler=60)                                                                             │
│  ├─▶ check_lock() — NO están unificados:                                                       │
│  │     • stockmotos/asignaciones_magny → patrón PID-vivo: PID vivo → bloquear SIEMPRE            │
│  │       (no expiran por edad); lock stale solo si PID muerto.                                  │
│  │     • gestion_ventas_repuestos (2026-09-15), pendientes_repuestos (2026-10-08, clon),         │
│  │       asignaciones_repuestos (2026-11-11, clon) y pendientes_entrega_motos_jt (clon 1:1,       │
│  │       2026-09-28) → replican lib/etl_cli.py: si age > 15 min eliminan el lock AUNQUE el PID    │
│  │       siga vivo; luego verifican el PID. (etl_cli.py usa el mismo criterio con TTL 90 desde     │
│  │       2026-12-04; los runners conservan 15.)                                                   │
│  ├─▶ Orquestan pipelines específicos (stockmotos, asignaciones magny, gestión ventas repuestos,  │
│  │     pendientes/asignaciones repuestos) sin pasar por main.py                                  │
│                                                                                                   │
│  ESPECÍFICO gestion_ventas_repuestos (runner export-only JSON; creado 2026-09-10;                │
│  CIERRE 2026-09-15):                                                                             │
│  ├─▶ Patrón: asignaciones_magny_runner.py (multi-empresa) + fix lock por edad (ver Sección 4).   │
│  ├─▶ config.json SOLO con query / drive_folder_id / file_name (SIN single_run/companydb_tag):    │
│  │     single_run+companydb_tag="CONSOLIDADO" (intento del 2026-09-15) REVERTIDO por rechazo     │
│  │     del usuario: "CompanyDB debe traer la empresa real, como Asignaciones.json y como el      │
│  │     tablero ventas". Código eliminado por completo (grep 0).                                  │
│  ├─▶ Corre la query contra las 4 empresas SAP (LESA/RUTA6/MELL/MMSA por chunk 5000):             │
│  │     CompanyDB = EMPRESA real (loop multi-empresa); concatena y sube como JSON vía             │
│  │     upload_json_to_drive(). NO crea tablas PG, NO usa transformer local.                      │
│  ├─▶ Empresa sin la query → "[SKIP] {empresa}: query no encontrada" (MELL no la tiene;           │
│  │     ver Sección 8). RESULTADO CIERRE 2026-09-15: 142.636 records con CompanyDB REAL:          │
│  │     LESA 77.809 / RUTA6 6.312 / MMSA 58.515. CAUSA RAÍZ del triplicado previo (233.292 =      │
│  │     77.764 × 3): las 3 copias de la query en OUQR (LESA/RUTA6/MMSA) hardcodeaban el           │
│  │     esquema "LESA" → correrla contra RUTA6/MMSA devolvía SIEMPRE datos de LESA. Fix EN SAP:   │
│  │     copia RUTA6 → "RUTA6" (41 prefijos) y MMSA → "MMSA" (equipo SAP manual; cuenta ETL sin    │
│  │     UPDATE en OUQR "insufficient privilege"; backup SQL original en /tmp/opencode/            │
│  │     backup_sap_ouqr/, NO versionar). RUTA6 == MAGNY (jerga del negocio). DocEntry 166840      │
│  │     (Benelli/GOMA PALANCA CAMBIOS) solo existe en LESA (15 líneas, todas LESA).               │
│  ├─▶ DESTINO DRIVE (cambio 2026-10-08): drive_folder_id = 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y      │
│  │     (carpeta "Repuestos", ES un Shared Drive, driveId 0ANUx5DL-qomfUk9PVA; ANTES:             │
│  │     1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk "Asignaciones" en MY DRIVE de                          │
│  │     javier.truck@laemilia.com.ar). Por ser Shared Drive la SA SÍ pudo CREAR el archivo.       │
│  │     Run 2026-10-08 15:28: Reporte_Gestion_Ventas_REPUESTOS_v1.json (id                        │
│  │     1BmyPqCTjgAgiTJXZ9anWgOFU-Bv-gxqq) con 142.802 records; volúmenes DISTINTOS por empresa:  │
│  │     LESA 78.000 / RUTA6 6.333 / MMSA 58.469 (MELL skip) — ya NO 77.764 idénticos como en la   │
│  │     corrida 2026-09-10 (el reporte SAP ya trae data propia de cada empresa).                  │
│  ├─▶ Archivo viejo en "Asignaciones" (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT): la SA NO pudo       │
│  │     trasharlo (403, My Drive de alejandro.abeijon@laemilia.com.ar, canTrash=false) pero con   │
│  │     removeParents (sacar de Asignaciones) dio 204 → al quedar sin parents ya no es accesible  │
│  │     (GET 404). Verificado: Asignaciones ya NO contiene Reporte_Gestion_Ventas_REPUESTOS_v1.  │
│  │     json (solo Asignaciones.json y PENDIENTES_DE_ENTREGA_MOTOS_JT.json). El tablero ya no     │
│  │     sincroniza a Asignaciones (config → Repuestos; el runner busca por nombre en esa carpeta)│
│  └─▶ Lock propio: .locks/etl_gestion_ventas_repuestos.lock (no interfiere con otros pipelines)   │
│                                                                                                   │
│  ESPECÍFICO pendientes_repuestos (runner export-only JSON; hermana de                            │
│  gestion_ventas_repuestos_runner.py; creado 2026-10-08):                                          │
│  ├─▶ config.json SOLO con query / drive_folder_id / file_name (patrón                             │
│  │     gestion_ventas_repuestos / asignaciones_magny, SIN single_run/companydb_tag):              │
│  │     query = "Pendientes Repuestos - OV+OFV+REM" (renombrada 2026-11-04; antes "OV+OFV",       │
│  │     el negocio agregó registros de remitos: NO hay columnas nuevas, solo más filas),           │
│  │     drive_folder_id =                                                                          │
│  │     1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (carpeta "Repuestos", MISMO Shared Drive que             │
│  │     gestion_ventas_repuestos desde 2026-10-08), file_name = Pendientes_Repuestos_OV_OFV.      │
│  ├─▶ Lock propio: .locks/etl_pendientes_repuestos.lock + LOCK_EXPIRATION_MINUTES = 15             │
│  │     (replica lib/etl_cli.py: expira por edad age > 15 min → unlink; ver Sección 4).           │
│  ├─▶ EMPRESAS = LESA/RUTA6/MMSA (3 empresas, NO 4): MELL EXCLUIDA del loop por decisión de        │
│  │     negocio (Javi Truck: MELL no tiene repuestos), aunque la query "Pendientes Repuestos -      │
│  │     OV+OFV+REM" SÍ existe en su Query Manager (fue creada después del 2026-10-08). NO se       │
│  │     consulta MELL en absoluto (antes EMPRESAS = LESA/RUTA6/MELL/MMSA).                          │
│  ├─▶ Lo mismo que gestion_ventas_repuestos: chunk 5000, CompanyDB = empresa real (loop           │
│  │     multi-empresa), transform_global, union dedup de columnas, upload_json_to_drive().         │
│  │     NO crea tablas PG, NO usa transformer local.                                              │
│  ├─▶ VERIFICACIÓN (2026-10-08 16:49): JSON Pendientes_Repuestos_OV_OFV.json CREADO por la SA     │
│  │     en el Shared Drive (id 1TtQ-Tp1VvFGbO783w5lNYbGPSL-3XsFC) con 5.197 records: LESA 3.733   │
│  │     / RUTA6 584 / MMSA 880; en esa fecha MELL no tenía la query → [SKIP]. 34 columnas         │
│  │     (incl. COMPANYDB).                                                                         │
│  ├─▶ CORRIDA 2026-11-02 13:21 (manual): 6.645 filas (LESA 4.444 + RUTA6 768 + MMSA 1.433),       │
│  │     sin MELL, 8.8s; JSON actualizado en el Shared Drive "Repuestos". QA code-guardian: 0 FAILs.│
│  │     (Logs previos 11:38/12:42: 6.758 = 6.645 + 113 de MELL, aún sin excluirla.)               │
│  ├─▶ CORRIDA 2026-11-04 (manual, tras renombrar la query a +REM): 6.756 filas                    │
│  │     (LESA 4.495 + RUTA6 791 + MMSA 1.470), sin MELL; JSON actualizado OK en el Shared Drive    │
│  │     (archivo EXISTENTE id 1TtQ-Tp1VvFGbO783w5lNYbGPSL-3XsFC). file_name NO se cambió a         │
│  │     propósito (sigue "Pendientes_Repuestos_OV_OFV") para no crear un archivo nuevo ni romper    │
│  │     consumidores del JSON.                                                                      │
│  └─▶ NOTA naming (2026-10-08): NO es duplicación del tablero repuestos del scheduler              │
│        (repuestos_inc, SAP→PG) ni de pendientes_entrega_motos_jt (My Drive "Asignaciones");      │
│        es un export-only JSON nuevo en el Shared Drive "Repuestos".                              │
│                                                                                                   │
│  ESPECÍFICO asignaciones_repuestos (runner export-only JSON; creado 2026-11-11;                  │
│  query renombrada en SAP + config actualizado el 2026-11-24):                                     │
│  ├─▶ config.json SOLO con query / drive_folder_id / file_name (mismo patrón export-only, SIN       │
│  │     single_run/companydb_tag y SIN table_name → NO crea tablas PG, NO usa transformer local):  │
│  │     query = "Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)" (2026-11-24; antes el nombre    │
│  │     viejo "Qy Asignaciones (OV + Ofertas) -  REPUESTOS", con DOBLE espacio en LESA/MMSA y uno    │
│  │     solo en RUTA6 → el config quedó desalineado y el runner hacía [SKIP] en MMSA y RUTA6):      │
│  │     drive_folder_id = 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (carpeta "Repuestos", MISMO Shared      │
│  │     Drive que gestion_ventas_repuestos y pendientes_repuestos), file_name =                     │
│  │     Qy_Asignaciones_OV_Ofertas_REPUESTOS → genera Qy_Asignaciones_OV_Ofertas_REPUESTOS.json.    │
│  ├─▶ get_query_variants(): tolera diferencias de ESPACIOS en el QName entre empresas               │
│  │     (normaliza \s+ → un espacio y prueba variantes). Desde el rename 2026-11-24 el nombre es     │
│  │     idéntico en las 3 empresas; la tolerancia queda como red de seguridad.                      │
│  ├─▶ EMPRESAS = LESA/RUTA6/MMSA (3 empresas, NO 4): MELL EXCLUIDA porque su Query Manager NO      │
│  │     tiene la query (verificado; a diferencia de pendientes_repuestos, acá no es decisión de     │
│  │     negocio sino ausencia real de la query en SAP).                                             │
│  ├─▶ Loop multi-empresa (clon de pendientes_repuestos_runner.py): chunk 5000, CompanyDB =         │
│  │     empresa real, transform_global, union dedup de columnas, upload_json_to_drive().            │
│  │     Empresa sin la query → "[SKIP] {empresa}: query no encontrada".                            │
│  ├─▶ Lock propio: .locks/etl_asignaciones_repuestos.lock + LOCK_EXPIRATION_MINUTES = 15            │
│  │     (replica lib/etl_cli.py: age > 15 min → unlink; NO usa etl_sap.lock; ver Sección 4).       │
│  ├─▶ CORRIDA 2026-11-24 (manual, con el nombre nuevo): 6.445 filas = LESA 4.008 + RUTA6 974 +     │
│  │     MMSA 1.463, exit=0, ~8.5s; JSON actualizado en el Shared Drive "Repuestos" (file ID nuevo   │
│  │     1PV5O3a5gC8kVnOjpYWx5frzwzmhEC4bt; el archivo viejo 1t8u4QKPDmkBJgj9BsZmqpj8cc830CVIz      │
│  │     quedó en la papelera). Referencia previa (2026-11-11): 7.892 filas (LESA 5.372 + RUTA6     │
│  │     807 + MMSA 1.713).                                                                          │
│  ├─▶ MATIZ LESA (importante): el nombre nuevo resuelve a la query de la carpeta REPUESTOS          │
│  │     (QCategory 37), que filtra T90."SeriesName" = 'VTA REP' y trae MENOS columnas (sin Series,  │
│  │     U_UN, Cantidad Vendida, Comments, ItmsGrpCod/Nam ni Almacén; agrega Provincia/Ciudad/       │
│  │     Venta Neta) → LESA bajó de ~4.754 a 4.008 filas. La query VIEJA de LESA sigue existiendo     │
│  │     en la carpeta "Sistemas Motomel" (QCategory 30) con el nombre viejo y SQL distinto          │
│  │     (5.663 vs 6.396 caracteres); NO se usa porque el config apunta al nombre nuevo.             │
│  └─▶ ENTRYPOINT: `python main.py asignaciones_repuestos` NO hace nada (export-only sin `queries`); │
│        usar `python scripts/asignaciones_repuestos_runner.py` o el scheduler.                     │
│        No se valida (main_validador.py excluye tableros export-only tipo runner).                  │
│                                                                                                   │
│  ESPECÍFICO pendientes_entrega_motos_jt (runner export-only JSON; clon 1:1 de                     │
│  gestion_ventas_repuestos_runner.py; creado 2026-09-28):                                          │
│  ├─▶ config.json SOLO con query / drive_folder_id / file_name (patrón                             │
│  │     gestion_ventas_repuestos / asignaciones_magny, SIN single_run/companydb_tag):              │
│  │     query = "PENDIENTES DE ENTREGA MOTOS_JT", drive_folder_id =                                │
│  │     1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk (carpeta "Asignaciones", MISMO folder que los otros     │
│  │     dos), file_name = PENDIENTES_DE_ENTREGA_MOTOS_JT.                                          │
│  ├─▶ Lock propio: .locks/etl_pendientes_entrega_motos_jt.lock + LOCK_EXPIRATION_MINUTES = 15      │
│  │     (replica lib/etl_cli.py: expira por edad age > 15 min → unlink, como gestion_ventas_      │
│  │     repuestos; ver Sección 4).                                                                 │
│  ├─▶ Lo mismo que gestion_ventas_repuestos: EMPRESAS LESA/RUTA6/MELL/MMSA chunk 5000,             │
│  │     CompanyDB = empresa real (loop multi-empresa), transform_global, union dedup de columnas,  │
│  │     upload_json_to_drive(). NO crea tablas PG, NO usa transformer local.                       │
│  ├─▶ VERIFICACIÓN (2026-09-28): query "PENDIENTES DE ENTREGA MOTOS_JT" existe SOLO en LESA y      │
│  │     RUTA6 (2/4, igual que "PENDIENTES DE ENTREGA" de contables; ver Sección 8) → MELL/MMSA     │
│  │     [SKIP]. Corrida manual: 848 filas (LESA 591 + RUTA6 257), duración 6.5s.                   │
│  └─▶ JSON en Drive (archivo EXISTENTE, id 1JIUG9n2LQOPR3SkORM1kE7fOgl66dOSu): creado MANUALMente  │
│        por el usuario en la carpeta (la SA NO puede CREAR archivos nuevos, solo actualizar       │
│        existentes — mismo MY DRIVE que gestion_ventas_repuestos).                                 │
│                                                                                                   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.9 Tablero transportes → multi-fuente (Sheets + SAP + SQL Server + SQLite)

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                 TABLERO TRANSPORTES: COMPOSICIÓN MULTI-FUENTE (config.json)                       │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ACTUALIZADO 2026-08-03 (2ª migración): rehace la migración previa del ETL legacy de Transportes  │
│  (host motomel) usando NOMBRES DE TABLA IDÉNTICOS al union.db del legacy — Metabase consume el    │
│  union.db consolidado. Destino: PostgreSQL DB "transportes". Los nombres clean_name previos eran  │
│  INCORRECTOS y se descartaron.                                                                    │
│                                                                                                   │
│  google_sheets[] (1 documento, o S reserved):                                                    │
│  └─▶ document_id 1-96I_iSlI0ZZpBhrGu-5CvhmRgN81HO8T5Y1Wy9Zo1A → hojas Bajada, Nomina, Sectores    │
│        (se procesan vía job global `sheets` = main.py sheets, que filtra por google_sheets)       │
│                                                                                                   │
│  queries[] (SAP, multi-empresa; "Series x Depósito" solo LESA/RUTA6/MELL — MMSA no existe en      │
│  OUQR y el ETL la saltea). NOMBRES = union.db:                                                    │
│  ├─▶ "Informe de Remitos generados" → INFOREMIGENE (INCREMENTAL lookback 2, date_column DocDate)  │
│  ├─▶ "Series x Depósito" → SERIEXDEPO (FULL)                                                      │
│  ├─▶ "Stock x Almacén_Todos los Artículos" → StockAlmacen (FULL)                                  │
│  ├─▶ "Listado de Órdendes de Venta (todas las Unidades de Negocio)" → OrdenesVenta                │
│  │     └─▶ INCREMENTAL lookback 2, date_column DocDate                                            │
│  ├─▶ "Detalle de Remitos por fecha con unidad de negocio (test)" → RemitosDetalle (NUEVA)         │
│  │     └─▶ INCREMENTAL lookback 2, date_column "Fecha Contabilización"                            │
│  ├─▶ "Qy Asignaciones (OV sin Ofertas) - Logística" → AsignacionesLogistica_Asignaciones (FULL)   │
│  ├─▶ "PENDIENTES DE ENTREGA MOTOS" → pendientes_de_entrega_motos (FULL; + export gsheet)           │
│  └─▶ "Antiguedad Lote SKU" → AntiguedadLoteSKU (FULL — SOLO LESA; RUTA6/MELL/MMSA [SKIP])         │
│                                                                                                   │
│  sqlserver_queries[] (SQL Server SYNC_PROD):                                                      │
│  └─▶ "Documentos_ruteados" → SELECT * FROM SYNC_PROD.dbo.Documentos_ruteados                      │
│        → DocumentosRuteados (FULL replace) — 198.356 filas (estado 2026-08-24)                    │
│        └▶ Desde 2026-08-24 ADEMÁS exporta df_batch (cols MAYÚSCULAS + transform local) a Google   │
│             Sheets: spreadsheet "Documentos ruteados" (gsheet_id 1HvBOPYIaRBZrb21GQdCck3P0A5FKT107)│
│             la MISMA spreadsheet/compartida que usan los 4 exports querygsheet_sap de este         │
│             tablero; vía lib/gsheet_write.upload_dataframe_to_gsheet(sheet dst sq.get("tab"));    │
│             write grande 198.356 filas OK (chunking 10k + two-step grid resize + serialización,     │
│             ver gsheet secc9); en process_sqlserver_tablero (lib/etl_sqlserver.py); carga PG a      │
│             DocumentosRuteados INTACTA (psql_insert_copy). Transportes_sqlserver (sin cambio).      │
│  ├─▶ "Movimientos Picking WMS" (2026-12-17) → VKM_PROD.dbo.LOMOV vía conexión wms                 │
│  │     → MovimientosPickingWMS (INCREMENTAL sobre FIN, lookback 1 min, start 2026-01-01)          │
│  │     filtros fijos: MovTip='PI' (picking orden de armado) + MovFecF > '1753-01-01'              │
│  │     (finalizado) + MovDepO IN (9,10) → 9 = Magny, 10 = resto; joins ART (ArtEtaId1,            │
│  │     ArtNom), DEPUBI x2 (Pos. O/D) y SARM (estado/empresa de la orden de armado).               │
│  │     3.809 filas 2026 (913 Magny + 2.896 resto); columnas MOV_ID, INICIO, FIN, OPERARIO,        │
│  │     ARTICULO, DESCRIPCION, FP, PALLET, LOTE, POS_O, POS_D, BULTOS, UNI, TAREA,                 │
│  │     DEPOSITO, EMPRESA (Magny/Resto), DURACION_MIN, ARM_ESTADO, EMPRESA_ID.                     │
│  │     Reporte "Monitor de Movimientos" (WMOV011) → Metabase (DB PG transportes).                 │
│  ⚠ (2026-09-01) export a Sheets de "Informe de Remitos generados" (querygsheet_sap, 439.700 filas)  │
│     × 15 cols: fallaba 3 veces "Range (Sheet1!A10001:O20000) exceeds grid limits" (grid default     │
│     10000×26 → 439700×26 = 11,43M celdas > límite 10M de Google Sheets). Fix en gsheet_write:       │
│     guard 10M + two-step grid resize (1º encoge columnas, 2º expande filas) → grid final            │
│     439733×15 = 6.595.995 celdas, export "actualizado con 439732 filas" OK (run 2026-09-01).         │
│     Resto de exports del tablero (PENDIENTES DE ENTREGA MOTOS, Series x Depósito, Stock x Almacen,  │
│     Documentos ruteados) sin cambios. Google evalúa el resize como worst-case max(filas)×max(cols): │
│     setear ambos en UN solo batchUpdate también daba 400 (probado).                                  │
│  ▲ (2026-12-09) export "Informe de Remitos generados" SOLO desde 2026 (pedido del usuario):          │
│     override de rango en la rama querygsheet_sap de lib/etl_sap.py — export_start_date =             │
│     q.get("start_date") or config.get("start_date"); export_end_date = q.get("end_date") or          │
│     config.get("end_date") → start_date=/end_date= a execute_query_to_df_chunks →                    │
│     replace_sap_parameters reemplaza [%0]/[%1] (DocDate). Precedencia entry querygsheet_sap >        │
│     config raíz. Solo afecta el export gsheet: la carga PG (INFOREMIGENE) y el branch                │
│     queryexcel_sap NO se tocan (asimetría conocida; hoy sin configs que la usen). config.json        │
│     transportes: + "spreadsheet_id": "1taYSAXZZsYFKb0JPZmqLHlQisgselIMtzPewJsTmyNU" (pineado,        │
│     regla 8 AGENTS.md) + "start_date": "20260101" (YYYYMMDD; sin end_date → default hoy).            │
│     Verificado 2026-12-09 ~15:14 (main.py transportes sap incremental "Informe de Remitos            │
│     generados"): 90.215 filas (LESA 48.718 + RUTA6 14.141 + MELL 5.840 + MMSA 21.516) vs             │
│     439.732 antes; grid 90.216×15 (deleteDimension achicó de 439.733); MIN DocDate                   │
│     2026-01-05, MAX 2026-12-09, 0 filas < 2026-01-01. INFOREMIGENE incremental OK (647               │
│     filas lookback 2). Scheduler igual: transportes_inc (1h) y sap_full (8h) corren el               │
│     export con el filtro 2026.                                                                       │
│                                                                                                      │
│  sqlite_queries[] (SQLite local, /srv/iframes-metabase/tablas/sqlite/db/*.db) — NOMBRES = union.db│
│  prefijados sin union (cada entry usa nueva clave `table`, filtro de tabla interna del .db):       │
│  ├─▶ diashabiles.db → DiasHabiles            → diashabiles_DiasHabiles                            │
│  ├─▶ maestroclientes.db → LogisticaClientes  → maestroclientes_LogisticaClientes                  │
│  ├─▶ maestromotos.db → Transportes           → maestromotos_Transportes                           │
│  ├─▶ objetivos.db → Objetivos                → objetivos_Objetivos                                │
│  ├─▶ objetivosTransporte.db → Objetivos      → objetivosTransporte_Objetivos                      │
│  ├─▶ objetivosTransporte.db → Objetivos_old  → objetivosTransporte_Objetivos_old                  │
│  ├─▶ objetivosTransporteMyM.db → Objetivos   → objetivosTransporteMyM_Objetivos                   │
│  ├─▶ tarifario_costos.db → Costos            → tarifario_costos_Costos                            │
│  └─▶ tarifario_mapa_de_ciudades.db → Mapa_de_ciudades → tarifario_mapa_de_ciudades_Mapa_de_ciudades│
│                                                                                                   │
│  Orden de procesamiento (etl_cli.py): Sheets → Siomaa → DEPC → SQL Server → SQLite → CIF → SAP.   │
│  Sheet: 3 pipelines para este tablero si:SAP/sheets (job global sheets)                            │
│  Scheduler (3 pipelines):                                                                          │
│  ├─▶ transportes_inc   → main.py transportes sap incremental → cron_transportes.log               │
│  ├─▶ transportes_sqlserver → main.py transportes sqlserver incremental (2026-12-17)               │
│  │     → cron_transportes_sqlserver.log (cada 1 h)                                                │
│  └─▶ transportes_sqlite → main.py transportes sqlite            → cron_transportes_sqlite.log     │
│  (las hojas de Google Sheets se procesan vía el job global `sheets`, NUEVO job explícito)             │
│                                                                                                   │
│  Estado DB 'transportes' (todas las tablas cargadas, 2026-08-03):                                 │
│  AsignaLogist_Asignac 2.381 | Bajada 2.087 | DocumentosRuteados 198.356 | INFOREMRENE 431.522 |  │
│  Nomina 62 | OrdenesVta 710.161 | RemitosDetalle 432.378 | SERIEXDEPO 8.313 | Sectores 8 |         │
│  StockAlmacen 73.103 | diasH_DiasH 5 | maestroclientes_LogisticaCl 510 | maestromotos_Trans 418 | │
│  objetivosTransMyM 123 | objetivosTrans_2 | objetivosTrans_old 4 | objetivos_Objet 53 |            │
│  tarifario_cost_Cost 217 | tarifario_mapa_Cdá_Mapa 31.                                               │
│  (post-snapshot 2026-08-03: +pendientes_de_entrega_motos; +AntiguedadLoteSKU 71 2026-10-08)          │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════╗   │
│  ║  VALIDADOR: SAP/sheets de transportes validado; INFOREMIGENE y Asignaciones OK exacto.    ║   │
│  ║  Diffs menores PRE-EXISTENTES por placeholders de fecha (SERIEXDEPO -15, StockAlmacen -3,  ║   │
│  ║  OrdenesVenta ~13k, Preparacion -30, EnStockAlmac -1.265). No valida sqlserver (ver 1.N).   ║│   │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════╝   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.10 Tablero auditoría → SAP multi-empresa con export CSV a Google Drive

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                 TABLERO AUDITORÍA: PROCESOS SAP 18 QUERIES + EXPORT CSV                           │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  config.json: 21 queries SAP (15 "(Tablero A) Procesos..." + 4 "(Tablero INV) Procesos..."    │
│  + 2 "(Tablero INV) Automatización Aging ..." desde 2026-12-16) → PostgreSQL DB "auditoria"    │
│  + csv_drive_folder global: "15ZD_7VHg-Ry2um6mtL2ZKU7lID8kZLcT" (2026-10-08)                     │
│  + csv_drive_folder por query en las 6 "(Tablero INV)": "1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK"    │
│    (carpeta renombrada 2026-12-16 a "Queries para Tableros de Control de Inventario";           │
│     per-query csv_drive_folder tiene prioridad sobre el global)                                  │
│                                                                                                   │
│  transformer.py: pass-through (devuelve df sin modificar)                                        │
│                                                                                                   │
│  FLUJO INTERNO (process_sap_tablero en lib/etl_sap.py):                                          │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │                                                                                           │    │
│  │  1. Load config.json → 21 queries SAP multi-empresa (LESA, RUTA6, MELL, MMSA)            │    │
│  │     Todas son full load (SIN incremental; sin [%0]/[%1])                                  │    │
│  │  2. POR CADA QUERY (loop normal SAP → PG):                                                │    │
│  │     ├─▶ Obtener esquema (OUQR/OWTR)                                                      │    │
│  │     ├─▶ Determinar csv_drive_folder: q.get('csv_drive_folder',                            │    │
│  │     │     config.get('csv_drive_folder'))  (per-query override global)                    │    │
│  │     ├─▶ CREATE TABLE (DROP CASCADE si existe)                                             │    │
│  │     ├─▶ Iniciar transacción                                                               │    │
│  │     ├─▶ POR CADA EMPRESA (LESA, RUTA6, MELL, MMSA):                                      │    │
│  │     │     ├─▶ get_query_from_manager() → SQL del Query Manager                            │    │
│  │     │     ├─▶ execute_query_to_df_chunks(chunk_size=5000) → fetch chunk                   │    │
│  │     │     ├─▶ df_chunk['CompanyDB'] = empresa                                             │    │
│  │     │     ├─▶ transform_global() → normaliza fechas                                       │    │
│  │     │     ├─▶ local_transform (pass-through)                                              │    │
│  │     │     ├─▶ dedup columnas + reindex(all_cols)                                          │    │
│  │     │     ├─▶ ¿config.get('csv_drive_folder') GLOBAL definido? → csv_frames.  │    │
│  │     │     │     append(df_chunk.copy()) (gate etl_sap.py:304 usa SOLO el global;  │    │
│  │     │     │     si alguien configura csv_drive_folder SOLO por query sin global,  │    │
│  │     │     │     NO acumula/exporta — hoy correcto porque auditoria tiene ambos;   │    │
│  │     │     │     2026-10-19)                                                  │    │
│  │     │     └─▶ to_sql(append, psql_insert_copy) → COPY FROM STDIN                         │    │
│  │     │                                                                                     │    │
│  │     └─▶ TRAS EL LOOP DE EMPRESAS (fuera de transacción):                                  │    │
│  │           ├─▶ ¿csv_drive = q.get('csv_drive_folder') si dict, si no config    │    │
│  │           │     global (per-query override con fallback global) Y csv_frames? │    │
│  │           │     ├─▶ Concatena csv_frames en csv_df (pd.concat)                           │    │
│  │           │     ├─▶ dedup columnas duplicadas (cf.loc[:, ~dup]); SIN UPPER    │    │
│  │           │     │     ni reindex (2026-10-19: se eliminó uppercase/reindex)   │    │
│  │           │     ├─▶ csv_name = q.get('csv_file_name', query_name) si dict,    │    │
│  │           │     │     si no table_name (default = NOMBRE DE LA QUERY)         │    │
│  │           │     └─▶ upload_csv_to_drive(csv_df, csv_drive, csv_name)                     │    │
│  │           │           └─▶ lib/etl_drive_export.py::upload_csv_to_drive()                 │    │
│  │           │                 (sube <csv_name>.csv a carpeta Drive, text/csv utf-8-sig,     │    │
│  │           │                  update multipart con driveId, fallback local                 │    │
│  │           │                  exports/drive/ — 2026-10-19)                                 │    │
│  │           └─▶ Error de CSV export → loguea y continúa (no rompe la carga PG)             │    │
│  │                                                                                           │    │
│  │  3. sincro_date: tabla con timestamp de última sincronización (finally)                  │    │
│  │                                                                                           │    │
│  │  NOTA (2026-10-08): CSV export es una función NUEVA upload_csv_to_drive() en              │    │
│  │  lib/etl_drive_export.py, mismo patrón que upload_to_drive (Excel) y upload_json_to_drive │    │
│  │  (JSON) pero con content-type text/csv y encoding utf-8-sig. Se dispara cuando la QUERY o │    │
│  │  el config.json del tablero tiene la clave csv_drive_folder (folder_id de Google Drive).  │    │
│  │  La resolución es por query: q.get('csv_drive_folder', config.get('csv_drive_folder'))    │    │
│  │  → prioridad del per-query sobre el global (2026-10-08). csv_name default = nombre de     │    │
│  │  la query (q.get('csv_file_name', query_name)); sin UPPER/reindex previo (2026-10-19).    │    │
│  │                                                                                           │    │
│  │  MONITOREO: PENDIENTE — No tiene watcher aún (2026-10-08). Usar monitor-config para       │    │
│  │  crear monitor/watchers/auditoria.py (hereda _NuevoSapBase, FUENTE "auditoria",            │    │
│  │  label "AUDITORIA") y registrar en __init__.py y start_watchers.bat.                      │    │
│  │                                                                                           │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  SCHEDULER: auditoria → 3600s (cada 1 hora), priority 3, log cron_auditoria.log                   │
│             (2026-10-08: cambió de 86400s diario/prio 4 → 3600s/prio 3)                           │
│  LOCK: etl_auditoria.lock (LOCK_MAP en etl_cli.py)                                                │
│                                                                                                   │
│  NOTA (2026-10-08): Las 14 queries "(Tablero A) Procesos..." existen en LESA, MMSA, RUTA6;        │
│  en MELL faltan "Recepción en Almacén 01" y "Transferencia a Almacén 01" → [SKIP] esas            │
│  2 empresas para esas 2 queries (comportamiento genérico de etl_sap.py).                          │
│                                                                                                   │
│  NOTA (2026-10-08): Las 4 queries NUEVAS "(Tablero INV) Procesos LOGÍSTICOS - VINES ...":         │
│  existen en LESA; 3 de 4 en RUTA6 (falta "VINES VEHÍCULOS ... TRÁNSITOS Int. y Ext.");            │
│  NINGUNA en MELL/MMSA → [SKIP] esas empresas (comportamiento genérico). Cada una exporta          │
│  su CSV a la carpeta Drive 1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK via csv_drive_folder por query.      │
│                                                                                                   │
│  NOTA (2026-10-08): El tablero tiene 19 queries (15 Tablero A + 4 Tablero INV) en el        │
│  config.json original; la doc previa decía 18 (drift).                                         │
│                                                                                                   │
│  NOTA (2026-12-16): +2 queries "(Tablero INV) Automatización Aging de Socks (TODOS)" y          │
│  "(Tablero INV) Automatización Aging de Stocks SERIADOS" → existen en las 4 empresas (SQL        │
│  idéntico, sin params [%0]/[%1]) → tablas tablero_inv_automatizacion_aging_socks (20.743 filas:  │
│  LESA 11.254/RUTA6 4.938/MELL 246/MMSA 4.305) y tablero_inv_automatizacion_aging_stocks_seriados│
│  (16.726: 7.521/2.353/354/6.498). CSV consolidado por query en la carpeta 1l8OF..., renombrada  │
│  a "Queries para Tableros de Control de Inventario". Total config: 21 queries (15 A + 6 INV).    │
│  Pendiente Fase 3: retirar las 4 queries viejas "(Tablero INV) Procesos LOGÍSTICOS - VINES..."  │
│  cuando el usuario confirme (incluye auditar dependencias PG/Metabase antes del DROP CASCADE).   │
│                                                                                                   │
### 3.11 Backfill AD (one-shot manual) → scripts/ad_activity_backfill.py → lib/etl_ad_activity.py

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│              BACKFILL AD 2026-10 (ONE-SHOT MANUAL — NO SCHEDULER / NO ETL_CLI)                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ENTRY: scripts/ad_activity_backfill.py                                                           │
│  CONFIG: conf/ad.env (LDAP) + conf/activity_user.env (PG destino)                                 │
│  NO usa tableros/*/config.json, NI lib/transformer.py, NI main_validador.py.                      │
│                                                                                                   │
│  FLUJO INTERNO:                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  1. argparse + load_ad_config() (conf/ad.env)                                              │    │
│  │     ├─▶ AD_SERVERS (lista por coma), AD_PORT (636), AD_USE_SSL (true), AD_START_TLS        │    │
│  │     ├─▶ AD_BASE_DN (opcional), AD_BIND_DN / AD_BIND_PASSWORD (SIMPLE bind)                 │    │
│  │     └─▶ AD_PAGE_SIZE (1000), AD_TIMEOUT (15)                                               │    │
│  │                                                                                           │    │
│  │  2. ¿--check? → POR CADA DC: bind + count_objects(usuarios) + count_objects(equipos)       │    │
│  │     → exit 0 solo si TODOS los DCs responden (si no, exit 1).                             │    │
│  │                                                                                           │    │
│  │  3. Validar fechas --from/--to (default 2026-10-01 / 2026-10-31, hora Argentina UTC-3).   │    │
│  │     ⚠ GUARD: esta versión escribe tablas *_oct2026 → el rango DEBE caer dentro de          │    │
│  │     octubre 2026; si no, exit 2.                                                          │    │
│  │                                                                                           │    │
│  │  4. Lock propio: .locks/etl_ad_activity.lock (ver Sección 4)                              │    │
│  │     ├─▶ check_lock(): PID vivo → abortar; PID muerto/formato inválido → unlink            │    │
│  │     └─▶ acquire_lock(): os.open(O_CREAT|O_EXCL|O_WRONLY) = exclusión atómica              │    │
│  │                                                                                           │    │
│  │  5. fetch_directory(cfg, servers, start, end, include_all)  [lib/etl_ad_activity.py]      │    │
│  │     POR CADA DC (dc1, dc2, dc3, dc6 — dominio lesa.ba):                                   │    │
│  │     ├─▶ get_connection() [lib/ad_conn.py]: ldap3 SIMPLE sobre LDAPS 636 (start_tls        │    │
│  │     │   opcional); 2 intentos con sleep 1; autodescubre defaultNamingContext si no hay    │    │
│  │     │   AD_BASE_DN.                                                                       │    │
│  │     ├─▶ paged_search(usuarios): (&(objectCategory=person)(objectClass=user)               │    │
│  │     │   (!(objectClass=computer)))                                                        │    │
│  │     ├─▶ paged_search(equipos): (objectClass=computer)                                     │    │
│  │     └─▶ consolida por distinguishedName (multi-DC)                                        │    │
│  │                                                                                           │    │
│  │     CONSOLIDACIÓN:                                                                        │    │
│  │     ├─▶ lastLogon: NO se replica entre DCs → se toma MAX de los 4 y se guarda             │    │
│  │     │   last_logon_dc (DC donde se vio).                                                  │    │
│  │     ├─▶ logonCount: MAX entre DCs + SUMA (logon_count / logon_count_sum).                 │    │
│  │     ├─▶ badPwdCount: MAX.                                                                 │    │
│  │     ├─▶ lastLogonTimestamp / pwdLastSet / badPasswordTime / lockoutTime / whenChanged:     │    │
│  │     │   MAX entre DCs.                                                                    │    │
│  │     └─▶ Fechas: FILETIME (100ns desde 1601) / GeneralizedTime (YYYYMMDDHHMMSS) / ISO      │    │
│  │         → UTC; valores <=1601 o >=9999 → NULL.                                            │    │
│  │                                                                                           │    │
│  │     SEÑALES DE OCTUBRE 2026 (activity_signals text[]):                                    │    │
│  │     ├─▶ last_logon_oct         (lastLogon en [start,end) en CUALQUIER DC)                  │    │
│  │     ├─▶ last_logon_ts_oct      (lastLogonTimestamp en rango)                              │    │
│  │     ├─▶ bad_pwd_oct            (badPasswordTime en rango)                                 │    │
│  │     ├─▶ lockout_oct            (lockoutTime en rango)                                     │    │
│  │     ├─▶ pwd_change_oct         (pwdLastSet en rango)                                      │    │
│  │     └─▶ changed_oct            (whenChanged en rango)                                     │    │
│  │     ⚠ Semántica: se marca el flag si CUALQUIER DC tuvo el valor en el rango (unión).      │    │
│  │                                                                                           │    │
│  │     FILTRADO/DEDUPE:                                                                      │    │
│  │     ├─▶ descartar registros sin objectGUID                                                │    │
│  │     ├─▶ dedupe por objectGUID (UNIQUE en destino)                                         │    │
│  │     └─▶ ¿--include-all? NO → solo filas con activity_signals NO vacía                     │    │
│  │                                                                                           │    │
│  │  6. ¿--dry-run? → imprime resumen/muestra y NO toca PostgreSQL.                           │    │
│  │                                                                                           │    │
│  │  7. load_to_pg() [lib/etl_ad_activity.py] → get_pg_engine() (conf/activity_user.env)       │    │
│  │     with engine.begin():  ← UNA SOLA TRANSACCIÓN                                          │    │
│  │     ├─▶ DROP TABLE IF EXISTS ad_users_oct2026, ad_computers_oct2026, ad_actividad_oct2026                       │    │
│  │     ├─▶ DDL (CREATE TABLE IF NOT EXISTS) + índices sam_account_name / last_logon_max
│  │     ├─▶ CONSOLIDATED_DDL: CREATE TABLE AS SELECT ... UNION ALL usuarios + equipos
│  │     │   (columna tipo 'usuario'/'equipo') + índice en sam_account_name      │    │
│  │     ├─▶ to_sql(append, method=psql_insert_copy, chunksize=1000) = COPY FROM STDIN         │    │
│  │     └─▶ INSERT ad_extract_run (status ok/partial + stats + rango + dc_source)             │    │
│  │     Excepción → ROLLBACK; nueva transacción: recrea DDL + INSERT status='error'            │    │
│  │     (auditoría) y RE-LANZA → la carga es atómica.                                        │    │
│  │                                                                                           │    │
│  │  8. ¿--validate? → COUNT de las 3 tablas, señales por usuario, sin señal,          │    │
│  │     duplicados de sam_account_name, conteo por tipo, nulos en claves y rango de last_logon_max.            │    │
│  │                                                                                           │    │
│  │  finally → release_lock() (solo borra si el PID del lock == os.getpid()).                 │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  DESTINO (PostgreSQL EXTERNO, DB "activity-user" en docker-dev.lesa.ba:5432):                     │
│  ├── ad_extract_run        ← auditoría por corrida (status ok/partial/error)                      │
│  ├── ad_users_oct2026      ← 1 fila por usuario con actividad/señal en oct-2026;                  │
│  │                           object_guid uuid NOT NULL UNIQUE; estado, último logon por DC,       │
│  │                           badPwd, pwdLastSet, lockout, member_of_json, activity_signals[]      │
│  ├── ad_computers_oct2026  ← equipos con última actividad/cambio en oct-2026
│  ├── ad_actividad_oct2026  ← CONSOLIDADO (CREATE TABLE AS SELECT UNION ALL usuarios+equipos):
│  │                           tipo ('usuario'/'equipo'), object_guid, sam_account_name, nombre,
│  │                           mail, operating_system, department, title, enabled, last_logon_timestamp,
│  │                           last_logon_max, last_logon_dc, logon_count, logon_count_sum,
│  │                           bad_pwd_count, bad_password_time, lockout_time, pwd_last_set,
│  │                           when_created, when_changed, activity_signals, extracted_at;
│  │                           índice en sam_account_name. Equipos: nombre=dns_host_name,
│  │                           operating_system, title=os_version (sin mail/department).                      │
│  └── users                 ← tabla AJENA preexistente (vacía) de otra app; el backfill NO la toca │
│                                                                                                   │
│  VERIFICACIÓN 2026-11-03: bind OK en dc1/dc2/dc3/dc6 (LDAPS 636); AD = 576 usuarios / 534        │
│  equipos; carga = 378 usuarios + 356 equipos con señal en oct-2026 (0 duplicados, 0 nulos en      │
│  claves, 0 usuarios sin señal); aabeijon: lastLogonTimestamp 2026-10-27, lastLogon 2026-11-02      │
│  en dc2, 5 señales, 8 grupos.
│  CONSOLIDADO: ad_actividad_oct2026 = 734 filas (378 usuarios + 356 equipos); `--validate`
│  controla las 3 tablas y el conteo por tipo ('usuario'/'equipo').                                                                     │
│                                                                                                   │
│  ⚠ LIMITACIÓN CLAVE: LDAP NO entrega eventos 4624/4625/4634, sesiones RDP/interactivas reales     │
│  ni accesos a archivos/shares. Solo estado de cuentas y una APROXIMACIÓN del último acceso        │
│  (lastLogon por DC + lastLogonTimestamp con granularidad ~9-14 días). Para eventos reales hace    │
│  falta Security Event Log (WinRM 5985 está abierto en los DCs) o auditoría de objetos.            │
│                                                                                                   │
│  SCHEDULER: N/A (one-shot manual; no figura en SCHEDULE ni en LOCK_MAP de etl_cli.py).            │
│  LOGS: imprime a stdout vía lib/etl_logger; NO escribe cron_*.log (logrotate no aplica).          │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### 3.12 Tablero ameller → híbrido SAP (5 queries) + SQL Server (Programa de Producción)

> **NUEVO 2026-11-05 / ACTUALIZADO 2026-11-16 / AMPLIADO 2026-11-20 (estado hasta 2026-11-26; 5ª query y lock propio desde 2026-11-27 — ver bloque "AMPLIADO 2026-11-27" más abajo):** tablero `ameller` — por entonces SAP-only full load, sin transformer local. `config.json` con **4 queries** (2 originales + 2 agregadas 2026-11-20): `"Historia de Cta. Cte."` (existe en las 4 empresas LESA/RUTA6/MELL/MMSA, sin parámetros `[%0]/[%1]` y sin schema hardcodeado) → tabla `historia_de_cta_cte`, e `"Ingreso de cheques"` (agregada 2026-11-16; SOLO existe en LESA, SQL `SELECT CheckDate, CheckNum, CheckSum FROM OCHH WHERE RcptDate BETWEEN [%0] AND [%1]`, en full los parámetros se reemplazan por `20210601` → hoy) → tabla `ingreso_de_cheques`. Las 4 en PostgreSQL (DB `ameller`, owner `tableros`, UTF8). `config.json`: `{"use_checkpoint": true, "queries": [{"query": "Historia de Cta. Cte.", "table_name": "historia_de_cta_cte"}, {"query": "Ingreso de cheques", "table_name": "ingreso_de_cheques"}, {"query": "BANCOS - Universo cobranzas (Agrupado - Créditos)", "table_name": "bancos_universo_cobranzas_agrupado_creditos"}, {"query": "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL.", "table_name": "ReportedeGestinVentasConsolidadoVBAULERASYPUBL"}]}`. Ninguna query tiene `incremental` → siempre full (DROP + recarga); `use_checkpoint` es inerte para SAP.

> **AMPLIADO 2026-11-20 — 2 queries nuevas (total 4):**
> - `"BANCOS - Universo cobranzas (Agrupado - Créditos)"` → tabla `bancos_universo_cobranzas_agrupado_creditos`. Existe en las 4 empresas (LESA/RUTA6/MELL/MMSA). 19 columnas con `CompanyDB` (18 columnas de unión: LESA usa `"UN"` y las otras empresas `"U. Negocio"`). Parámetros `[%0]/[%1]` sobre `DocDate` (en full: `20210601` → hoy). Full load, sin incremental. Carga 2026-11-20: **69.972 filas** (LESA 38.105 · RUTA6 3.138 · MELL 4.283 · MMSA 24.446).
> - `"Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL."` → tabla `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` (mismo nombre que la tabla homónima de la DB `contables`). Existe en las 4 empresas. 59 columnas con `CompanyDB` (55 columnas por empresa; RUTA6 tiene 56 por columnas de planeamiento distintas). Parámetros `[%0]/[%1]` sobre `DocDate` (full: `20210601` → hoy). Full load, sin incremental. Carga 2026-11-20: **446.310 filas** (LESA 292.314 · RUTA6 21.951 · MELL 26.027 · MMSA 106.018).
> - Corrida inicial 2026-11-20 de las 4 tablas: **2m48s, exit 0**; total 966.396 filas (historia_de_cta_cte 368.879 · ingreso_de_cheques 81.235 · bancos_universo_cobranzas_agrupado_creditos 69.972 · ReportedeGestinVentasConsolidadoVBAULERASYPUBL 446.310). Validador `main_validador.py ameller`: **TODO COINCIDE** — 49 columnas validadas, 0 no validadas, row counts exactos.
> - Sin cambios en `scheduler.py` (hasta 2026-11-26; ese día se agrega `programa_produccion`): el job horario `ameller` (3600s/prio3) y `sap_full` (8 h) ya ejecutan `main.py ameller sap` y procesan las 4 queries (hoy 5 desde 2026-11-27). ⚠ Monitoreo pendiente: el watcher `ameller` no está corriendo (no registra en `sync_history.db`).

> **AMPLIADO 2026-11-26 — integración del Programa de Producción (tablero HÍBRIDO SAP + SQL Server):**
> - `tableros/ameller/config.json` suma `sqlserver_queries` con **1 entrada driver**: `{"query": "Programa de Producción por Línea", "connection": "imrp", "sql": "SELECT SectoresID, SectoresNom FROM dbo.SECTORES WHERE SectoresHorIni <> '00:00:00' ORDER BY SectoresNom", "table_name": "programa_produccion_linea", "validate": false}`. El tablero ya **no es SAP-only**: corre **4 queries SAP + 1 SQL Server** (conexión `imrp` → `conf/imrp.env`, base Motomel).
> - `tableros/ameller/transformer.py` (**NUEVO**): `transform(df)` es pass-through salvo que el DataFrame tenga **exactamente** las columnas `{SECTORESID, SECTORESNOM}` (el driver SQL Server). En ese caso usa `get_sqlserver_engine("imrp")` y, **por cada sector**, ejecuta `QUERY_COLA_LOTES` + takts + feriados + paradas programadas + puestos (`Conveyors`) + motos en línea, portando la simulación de Takt / pérdida por diseño / calendario que hacía `ReciboProd`. Devuelve **27 columnas**: `calculado_en`, `sector_id`, `sector_nom`, `posicion`, `orden_lote`, `lote_id`, `modelo_id`, `modelo_nom`, `orden_sub`, `es_logistico`, `fecha_arribo`, `total`, `fabricadas`, `retenidas`, `tuvo_retencion`, `existencia`, `disponible`, `lote_plan`, `lote_fab`, `lote_resto`, `takt_min`, `takt_calculo_min`, `inicio`, `fin`, `subida_fin`, `bajada_inicio`, `dias_diff`.
> - Filtros opcionales `SECTOR_IDS` / `EXCLUDE_SECTOR_IDS` desde `conf/programa_produccion.env` (archivo **NO creado**; por defecto entran todos los sectores con turno, **incluido C1**). Si se crea, cuidar de no dejar la lista vacía: el guard de `etl_sqlserver.py` evita el wipe.
> - `lib/etl_sqlserver.py` — nuevo **guard DESPUÉS del transformer**: si el DataFrame queda `None`/vacío, loguea `[WARN] Sin datos después del transformer; se conserva la tabla` y continúa **SIN dropear/recrear** la tabla (evita wipe por falla del ERP o simulación vacía).
> - `main_validador.py` — soporte `validate: false` en `sqlserver_queries`: `[SKIP - validate=false]` + suma a "no validadas" (no intenta validar la tabla calculada contra el driver).
> - `scheduler.py` — nuevo job `programa_produccion` (`interval: 600`, `priority: 2`, `timeout: 900`, `cmd: main.py ameller sqlserver` → `cron_ameller.log` **compartido** con `ameller` SAP). SCHEDULE **54→55**.
> - La tabla `programa_produccion_linea` quedó **protegida** del `sync_database_tables` del job SAP porque `etl_sap.py` ya suma `sqlserver_queries` a `expected_tables`.
> - Verificación real 2026-11-26: `main.py ameller sqlserver` → **5.146 filas, 27 columnas, 16.6s, exit 0** (`calculado_en` 2026-11-26 10:48; 219 filas con `inicio` no nulo). Por `sector_id`: C1=33 → 4.923; L14=17 → 64; L21=27 → 65; L06=25 → 30; L11=6 → 31; L09=24 → 17; L12=21 → 14; L2=37 → 1; C2=36 → 1; DESARROLLO TÉCNICO=34 y TVS=8 → 0. `main.py ameller sap` → 2m35s, exit 0 y la tabla **SOBREVIVIÓ** con 5.146 filas (protección OK). `main_validador.py ameller` → 49 columnas validadas, 1 no validada (SQL Server skip), **TODO COINCIDE**. Primera corrida automática del scheduler: 10:36:34→10:36:54, exit 0, 5.146 filas, 19s.
> - ⚠ **Caveats:** (1) `main.py ameller sqlserver` usa `LOCK_MAP['programa_produccion']` → `.locks/etl_programa_produccion.lock` desde 2026-11-27 (antes compartía `etl_sap.lock` con `ameller` SAP y `sap_full`; ver §4). El lock propio beneficia corridas manuales, pero el scheduler es mono-instancia y SINCRÓNICO: el job igual no corre mientras el scheduler espera otro pipeline largo. (2) Log compartido `cron_ameller.log`: el `AmellerWatcher` atribuye las corridas del programa a `ameller` (aparecerá cada ~10 min en `sync_history.db`) → evaluar log/watcher propio. (3) `to_sql(if_exists='replace')`: tipos inferidos por pandas (TEXT/DOUBLE PRECISION/TIMESTAMP/BOOLEAN), no DDL exacto; hay una ventana breve sin tabla (no atómica). (4) C1 (sector 33) incluido por decisión del usuario: 4.923 de las 5.146 filas.

> **AMPLIADO 2026-11-27 — 5ª query SAP ("Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas") + lock propio de `programa_produccion`:**
> - `tableros/ameller/config.json` suma una **5ª query SAP**: `{"query": "Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas", "table_name": "universo_cobranzas_apertura_valores_retenciones_ofertas"}`, **full load sin `incremental`**. El tablero queda con **5 queries SAP + 1 SQL Server** (`programa_produccion_linea`).
> - La query existe en las **4 empresas** (LESA/RUTA6/MELL/MMSA). Usa parámetros `[%0]/[%1]` sobre `DocDate` (full: `20210601` → hoy). Cada query de empresa tiene su **schema hardcodeado** (LESA/RUTA6/MELL/MMSA respectivamente), así que **no mezcla empresas**. Columnas: **16 + CompanyDB = 17**.
> - Carga manual filtrada (`python main.py ameller sap "Universo de Cobranzas"` vía `process_sap_tablero`): **146.167 filas en 18,6 s** — LESA 96.853 · MMSA 35.611 · RUTA6 8.582 · MELL 5.121. Tabla creada en la DB `ameller`.
> - Validación filtrada (`python main_validador.py ameller "Universo de Cobranzas"`): ROW COUNT **146.167 = 146.167**; 7 columnas OK (N° de Pago Recibido, CheckNum, Importe Cheques, Transferencias, Efectivo, Total Retenciones, Ofertas Imputadas); DocDate y Fecha Vto. Cheque **SKIP** (date); 0 no validadas → **TODO COINCIDE**.
> - `programa_produccion_linea` **sobrevivió** al `sync_database_tables` de la carga SAP (5.146 filas) por la protección de `expected_tables` (que incluye `sqlserver_queries`).
> - `lib/etl_cli.py`: se agrega `LOCK_MAP['programa_produccion'] = .locks/etl_programa_produccion.lock` y un `lock_key` especial: si `filter_arg == 'ameller'` y `args[1] == 'sqlserver'`, usa `programa_produccion` en vez de `ameller` (que sigue mapeado a `etl_sap.lock`). Total LOCK_MAP **22→23**.
> - Efecto: `main.py ameller sqlserver` ya **NO comparte** `.locks/etl_sap.lock` con `ameller` SAP/`sap_full`. Probado manualmente con `etl_sap.lock` tomado por `sap_full`: el job SQL Server corrió igual (15-30 s), usando `etl_programa_produccion.lock`.
> - ⚠ **CAVEAT (importante):** el scheduler es **mono-instancia y sincrónico** (`run_shell` = Popen + `wait`). Aunque el lock sea propio, el job `programa_produccion` (600 s/prio2) **NO puede ejecutarse mientras el scheduler está bloqueado esperando otro pipeline largo** (ej. `sap_full`, ~51 min). El lock propio beneficia corridas manuales y prepara el terreno para un cron/runner independiente, pero **no elimina el bloqueo del scheduler**. Pendiente decidir: aceptar la demora durante `sap_full` o sacar `programa_produccion` a un cron/runner independiente.
> - QA: `config-guardian` PASS (6 entradas, tablas únicas); `code-guardian` OK (lock correcto, query SAP sin cambios de código, bulk COPY, CompanyDB, pass-through del transformer); `scheduler-auditor` OK del lock pero marcó que la concurrencia no se cumple por el scheduler sincrónico.

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│              TABLERO ameller: HÍBRIDO SAP (5 queries) + SQL Server (Programa de Producción)      │
│              (main.py ameller sap|sqlserver → lib/etl_sap.py / lib/etl_sqlserver.py)             │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ENTRADA: python main.py ameller sap  (scheduler: job `ameller`, 3600s/prio3 → cron_ameller.log)  │
│           python main.py ameller sqlserver (scheduler: job `programa_produccion`, 600s/prio2/     │
│           timeout900 → MISMO cron_ameller.log)                                                    │
│    │                                                                                             │
│    ├─▶ config: tableros/ameller/config.json                                                      │
│    │     ├─▶ queries[] = [ { "Historia de Cta. Cte." → historia_de_cta_cte },                     │
│    │     │                { "Ingreso de cheques"   → ingreso_de_cheques },                         │
│    │     │                { "BANCOS - Universo cobranzas (Agrupado - Créditos)"                     │
│    │     │                  → bancos_universo_cobranzas_agrupado_creditos },                      │
│    │     │                { "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL."       │
│    │     │                  → ReportedeGestinVentasConsolidadoVBAULERASYPUBL },                      │
│    │     │                { "Universo de Cobranzas - Apertura de valores y Retenciones -           │
│    │     │                  Con N° de Ofertas" → universo_cobranzas_apertura_valores_              │
│    │     │                  retenciones_ofertas } ]  (2026-11-27; full, 17 cols)                   │
│    │     └─▶ sqlserver_queries[] = [ { "Programa de Producción por Línea", connection "imrp",      │
│    │           SQL driver "SELECT SectoresID, SectoresNom FROM dbo.SECTORES WHERE                   │
│    │           SectoresHorIni <> '00:00:00'", validate: false } → programa_produccion_linea ]     │
│    │         (use_checkpoint: true; SAP sin incremental; transformer.py local NUEVO 2026-11-26)  │
│    │                                                                                             │
│    ├─▶ LOCK: 'ameller' (SAP) → .locks/etl_sap.lock (COMPARTIDO con sap/sap_full);                    │
│    │         'programa_produccion' (ameller sqlserver) → .locks/etl_programa_produccion.lock        │
│    │         (PROPIO desde 2026-11-27; ver Sección 4)                                                │
│    │                                                                                             │
│    ├─▶ PASO 1: expected_tables = [historia_de_cta_cte, ingreso_de_cheques,                        │
│    │           bancos_universo_cobranzas_agrupado_creditos,                                       │
│    │           ReportedeGestinVentasConsolidadoVBAULERASYPUBL,                                    │
│    │           universo_cobranzas_apertura_valores_retenciones_ofertas,                           │
│    │           programa_produccion_linea]                                                          │
│    │           (incluye sqlserver_queries → el job SAP NO dropea la tabla del programa)            │
│    ├─▶ PASO 2: sync_database_tables → DROP de tablas no declaradas                               │
│    ├─▶ PASO 3: transformer.py local (NUEVO 2026-11-26) → pass-through para SAP; calcula el        │
│    │           Programa de Producción solo cuando el df trae {SECTORESID, SECTORESNOM}           │
│    │                                                                                             │
│    ├─▶ PASO 4: por cada query del config (5), por cada empresa (LESA, RUTA6, MELL, MMSA):        │
│    │     ├─▶ get_query_from_manager(empresa, query) → None si la empresa NO tiene la query       │
│    │     │     └─▶ None → continue (skip silencioso, sin error): "Ingreso de cheques" solo LESA  │
│    │     ├─▶ chunk fetch (5k) vía HANA cursor                                                     │
│    │     ├─▶ dedup de columnas duplicadas + agregar CompanyDB                                     │
│    │     └─▶ append al DataFrame combinado (por query)                                            │
│    │                                                                                             │
│    ├─▶ PASO 4b (2026-11-26): si source_filter = sqlserver → lib/etl_sqlserver.py:                 │
│    │     ├─▶ get_sqlserver_engine("imrp") + SQL driver → df {SECTORESID, SECTORESNOM}            │
│    │     ├─▶ transformer local transform(df): por sector ejecuta QUERY_COLA_LOTES + takts +       │
│    │     │     feriados + paradas + puestos + motos en línea; simula Takt/pérdida por diseño/     │
│    │     │     calendario (portado de ReciboProd) → 27 columnas                                  │
│    │     ├─▶ filtros opcionales SECTOR_IDS / EXCLUDE_SECTOR_IDS (conf/programa_produccion.env,     │
│    │     │     NO creado → todos los sectores con turno, incluido C1)                            │
│    │     └─▶ GUARD post-transformer: df None/vacío → [WARN] y NO dropea/recrea la tabla            │
│    │                                                                                             │
│    ├─▶ PASO 5: carga bulk PostgreSQL (COPY FROM STDIN), una tabla por query:                     │
│    │     ├─▶ historia_de_cta_cte → ameller.public.historia_de_cta_cte                            │
│    │     │     └─▶ 368.879 filas (2026-11-20; 367.776 el 2026-11-16)                             │
│    │     ├─▶ ingreso_de_cheques → ameller.public.ingreso_de_cheques                               │
│    │     │     └─▶ 81.235 filas: SOLO LESA (RUTA6/MELL/MMSA omitidas sin error)                   │
│    │     ├─▶ bancos_universo_cobranzas_agrupado_creditos                                         │
│    │     │     └─▶ 69.972 filas: LESA 38.105 | RUTA6 3.138 | MELL 4.283 | MMSA 24.446             │
│    │     ├─▶ ReportedeGestinVentasConsolidadoVBAULERASYPUBL                                      │
│    │     │     └─▶ 446.310 filas: LESA 292.314 | RUTA6 21.951 | MELL 26.027 | MMSA 106.018        │
│    │     ├─▶ universo_cobranzas_apertura_valores_retenciones_ofertas (2026-11-27)                 │
│    │     │     └─▶ 146.167 filas / 17 cols: LESA 96.853 | MMSA 35.611 | RUTA6 8.582 | MELL 5.121  │
│    │     └─▶ programa_produccion_linea (2026-11-26)                                               │
│    │           └─▶ 5.146 filas / 27 columnas, 16.6s; C1=4.923; 219 con inicio no nulo             │
│    │     (corrida inicial 2026-11-20: 2m48s, exit 0; lock etl_sap.lock compartido)               │
│    │                                                                                             │
│    └─▶ PASO 6: validación `python main_validador.py ameller` (2026-11-20) → TODO COINCIDE        │
│          ├─▶ 49 columnas validadas, 0 no validadas; row counts exactos en las 4 tablas          │
│          ├─▶ historia_de_cta_cte: 368.879 = 368.879                                             │
│          ├─▶ ingreso_de_cheques: 81.235 = 81.235                                                │
│          ├─▶ bancos_universo_cobranzas_agrupado_creditos: 69.972 = 69.972                       │
│          ├─▶ ReportedeGestinVentasConsolidadoVBAULERASYPUBL: 446.310 = 446.310                  │
│          ├─▶ universo_cobranzas_apertura_valores_retenciones_ofertas (2026-11-27):               │
│          │     146.167 = 146.167; 7 columnas OK; DocDate/Fecha Vto. Cheque SKIP (date)            │
│          └─▶ columnas date (Fecha Contabilización, CheckDate) SKIP (quedan TEXT en PG)          │
│                                                                                                   │
│  ESQUEMA historia_de_cta_cte (15 columnas; 14 de la query + CompanyDB):                          │
│    Tipo Documento, Crédito (Haber), Comentarios documento, Nombre SN, Saldo Pendiente ML,         │
│    Débito (Debe), Número de Folio, Referencia1, Referencia2, Referencia3, CompanyDB,              │
│    Fecha Contabilización (TEXT), Código SN, Info. Detallada, CUIT                                  │
│  ESQUEMA ingreso_de_cheques (4 columnas: CheckNum, CheckDate, CheckSum + CompanyDB):              │
│    CheckNum (TEXT), CheckDate (TEXT YYYY-MM-DD), CheckSum (TEXT), CompanyDB (solo LESA)           │
│  ESQUEMA bancos_universo_cobranzas_agrupado_creditos (19 columnas; 18 de unión + CompanyDB):      │
│    18 columnas de unión (LESA expone "UN"; RUTA6/MELL/MMSA "U. Negocio"); params [%0]/[%1]         │
│    sobre DocDate (full: 20210601 → hoy); full load sin incremental                                │
│  ESQUEMA ReportedeGestinVentasConsolidadoVBAULERASYPUBL (59 columnas con CompanyDB):              │
│    55 columnas por empresa (RUTA6 56 por columnas de planeamiento distintas); params [%0]/[%1]    │
│    sobre DocDate (full: 20210601 → hoy); full load sin incremental                                │
│  ESQUEMA universo_cobranzas_apertura_valores_retenciones_ofertas (17 columnas, 2026-11-27):       │
│    16 columnas de la query + CompanyDB; params [%0]/[%1] sobre DocDate (full: 20210601 → hoy);    │
│    schema hardcodeado por empresa (LESA/RUTA6/MELL/MMSA) → no mezcla empresas; full sin incremental│
│  ESQUEMA programa_produccion_linea (27 columnas, 2026-11-26):                                     │
│    calculado_en, sector_id, sector_nom, posicion, orden_lote, lote_id, modelo_id, modelo_nom,    │
│    orden_sub, es_logistico, fecha_arribo, total, fabricadas, retenidas, tuvo_retencion,          │
│    existencia, disponible, lote_plan, lote_fab, lote_resto, takt_min, takt_calculo_min, inicio,  │
│    fin, subida_fin, bajada_inicio, dias_diff (tipos inferidos por pandas: TEXT/DOUBLE PRECISION/  │
│    TIMESTAMP/BOOLEAN; full replace, no atómico)                                                   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### 3.13 Tablero dario_gomez → SAP (6 queries, 2 incrementales) + Siomaa (copia full)

> **NUEVO 2026-11-24 — tablero `dario_gomez` (creado 2026-11-16 en el commit `40aa9c3`; documentado y agendado el 2026-11-24):** tablero híbrido SAP + Siomaa, sin `transformer.py` local. `tableros/dario_gomez/config.json` (reescrito a **UTF-8**; antes estaba en latin-1 y "Stock x Almacén Motos" llevaba la é latin-1 `0xE9`) declara **6 queries SAP** + **1 `siomaa_query`**:
> - SAP: `"PENDIENTES DE ENTREGA"` → `PENDIENTES_DE_ENTREGA` (full); `"INFORME DE VENTAS"` → `informe_de_ventas` (`incremental` lookback 2, `date_column: "DocDate"`; OUQR filtra `T0."DocDate" >= [%0] AND <= [%1]`); `"Qy Asignaciones (OV + Ofertas)"` → `qy_asignaciones_ov_ofertas` (full); `"INFORME DE FACTURACION"` → `informe_de_facturacion` (full); `"Detalle de VINES Entregados"` → `detalle_de_vines_entregados` (`incremental` lookback 2, `date_column: "dlvryDate"`; OUQR filtra `T0."dlvryDate" >= [%0] AND <= [%1]`); `"Stock x Almacén Motos"` → `Stock_x_Almacen_Motos` (full).
> - Siomaa: `{"query": "Patentamientos", "table_name": "patentamientos", "source_table": "patentamientos", "source_db": "siomaa"}` — **SIN `incremental`**: copia full de la tabla ya existente `siomaa.patentamientos` (modo "tabla derivada" de `etl_siomal.py`; no llama a la API).
> - Las 6 queries SAP existen **SOLO en LESA y RUTA6** (verificado en OUQR); NO existen en MELL ni MMSA → `etl_sap.py` las saltea en silencio y `CompanyDB` solo tendrá LESA/RUTA6.
> - Cargas 2026-11-24: `main.py dario_gomez siomaa` (**3.268.420 filas**, 2m51s) y `main.py dario_gomez sap` (1m41s): PENDIENTES 3.344 (LESA 2.081 + RUTA6 1.263), INFORME DE VENTAS 159.554 (147.940 + 11.614), ASIGNACIONES 2.110 (1.640 + 470), FACTURACION 132.757 (119.493 + 13.264), VINES 549.820 (500.312 + 49.508), STOCK 1.805 (1.362 + 443), patentamientos 3.268.420.
> - Validador `python main_validador.py dario_gomez`: **TODO COINCIDE** — 48 columnas validadas, 0 no validadas, row counts exactos en las 6 SAP. `patentamientos` figura como "tabla derivada" y el validador la saltea; se verificó a mano que `dario_gomez.patentamientos = siomaa.patentamientos = 3.268.420`.
> - DB PostgreSQL `dario_gomez` con **7 tablas** (las 6 SAP + `patentamientos`). Metabase: conexión de DB id **265 "Dario_Gomez"** (postgres) apuntando a esa DB, sin cards/dashboards propios todavía.
> - ✅ **AGENDADO 2026-11-24 (corrige la nota previa "NO está registrado en `scheduler.py`"):** job `dario_gomez` en `scheduler.py` con `interval: 86400`, `priority: 3`, `window: {start: 2, end: 6}`, `timeout: 900` y `cmd: main.py dario_gomez` → `cron_dario_gomez.log` (SCHEDULE 53→54). Se eligió la ventana 02:00-06:00 para correr después de `siomaa` (~01:03-01:06) y de `siomaa_full` (~00:10-00:40); el timeout 900 está alineado con la expiración de lock de 15 min de `etl_cli.py`. `lib/etl_cli.py` agrega `LOCK_MAP['dario_gomez'] = .locks/etl_dario_gomez.lock` (como el primer arg del CLI es `dario_gomez` y no un `source_filter`, el lock cubre corridas manuales y del scheduler de **todas** las fuentes del tablero). Existe `monitor/watchers/dario_gomez.py` (`DarioGomezWatcher(_NuevoSapBase)`, registrado en `monitor/watchers/__init__.py` 34→35 y en `monitor/start_watchers.bat`) y bloque logrotate en `logrotate.conf`.
> - ⚠ **Deuda/observación (duplicación):** el job dedicado duplica parte del trabajo que ya se hacía indirectamente: `sap_full` (`main.py sap`, cada 8 h) recorre todos los tableros con `queries` (el log `cron_sap.log` mostraba dario_gomez procesado a las 10:13) y `siomaa` (`main.py siomaa`, diario 00-06) recorre todos los tableros con `siomaa_queries` (la copia de `patentamientos` ya estaba cubierta). Costo medido del run dedicado: ~4,5 min/día. Se dejó igual porque el usuario lo aprobó (log y watcher propios + corrida diaria determinística), pero la duplicación queda como deuda. Además, el job genérico `sap` usa `etl_sap.lock`, **no** `etl_dario_gomez.lock` → el lock por tablero no serializa contra `main.py sap`/`main.py siomaa` manuales concurrentes (riesgo solo en corridas manuales). Si el job encuentra el lock ocupado, `etl_cli` sale 0 y el scheduler sella `last_run` (no reintenta hasta 24 h).
> - ⚠ Riesgo operativo vigente: `main.py dario_gomez siomaa incremental` haría DELETE+append parcial de `patentamientos` (el tablero no está pensado para incremental en Siomaa).
>
> **AMPLIADO 2026-12-18 — 4 jobs de refresco parcial cada 4 h sobre la MISMA DB 265:** la API key de Metabase **"Dario_Gomez"** (conexión DB id **265** "Dario_Gomez" → PG `dario_gomez`) consulta las tablas de Metabase **1105 `PENDIENTES_DE_ENTREGA`**, **1106 `qy_asignaciones_ov_ofertas`**, **1114 `informe_de_ventas`** y **1115 `informe_de_facturacion`** (además de 1107/1116/1117). El negocio reportaba **atraso de un día** en esas 4 tablas porque la DB 265 solo se refrescaba con el job diario `dario_gomez` (ventana 02-06). Diagnóstico: la card 5542 "Asignaciones" del usuario Dario Gomez (dashboard 544) apunta a OTRA conexión — DB Metabase **249** (PG `vendedores`, job `vendedores_inc` horario) —, así que el dashboard mezclaba una fuente fresca (249) con una vieja (265). Se eligió **Opción 1: refrescar la copia de la DB 265** con cadencia cada 4 h (pedido del humano), en vez de repuntar la card.
> - 4 jobs nuevos en `scheduler.py`, insertados **después** del job diario `dario_gomez`: `dario_gomez_pendientes` (`main.py dario_gomez sap "PENDIENTES DE ENTREGA"`), `dario_gomez_asignaciones` (`... "Qy Asignaciones (OV + Ofertas)"`), `dario_gomez_ventas` (`... "INFORME DE VENTAS"`) y `dario_gomez_facturacion` (`... "INFORME DE FACTURACION"`). Todos: `interval: 14400` (4 h), `priority: 3`, `timeout: 900`, SIN `window` (24/7), `log: cron_dario_gomez.log` (COMPARTIDO con el job diario) y lock COMPARTIDO `etl_dario_gomez.lock` (el entrypoint sigue siendo `dario_gomez` en `LOCK_MAP`; no se tocó `lib/`). SCHEDULE **66→70** (verificado por import de `scheduler.py`).
> - El job diario `dario_gomez` (86400s/prio3/ventana 02-06/timeout 900, `main.py dario_gomez`) **se mantiene**: sigue cubriendo el full diario de las 6 SAP (incluido `detalle_de_vines_entregados` y `Stock_x_Almacen_Motos`, que no tienen job parcial) + la copia full de Siomaa `patentamientos`. `config.json` **no cambió** (mismas 6 SAP + 1 siomaa; los 4 jobs parciales usan el filtro de query del CLI, que salta las queries que no coinciden).
> - ⚠ Los 4 jobs usan el modo **full** (las 4 tablas son full en `config.json`, DROP+recarga): el refresco de 4 h es un full parcial por query, no un incremental. `informe_de_ventas` tiene `incremental` en el config, pero los jobs NO pasan el flag `incremental` → corren full.
> - Verificación 2026-12-18 (ejecución manual de los 4 comandos, 9:51-9:52): `PENDIENTES_DE_ENTREGA` 3.398 filas (LESA 2.064 + RUTA6 1.334), `qy_asignaciones_ov_ofertas` 2.509 (1.873 + 636), `informe_de_ventas` 162.282 (150.018 + 12.264), `informe_de_facturacion` 136.110 (122.124 + 13.986); todos con **swap atómico** y `etl_freshness.last_status='ok'`. `main_validador.py dario_gomez sap "<query>"` para las 4 queries: **TODO COINCIDE** (7 + 16 + 5 + 11 columnas, 0 no validadas). No quedaron tablas `__stg`.
> - ⚠ El scheduler es **mono-instancia y sincrónico**: los 4 jobs compiten por el mismo lock, así que dos de ellos no corren en paralelo (el que llega segundo sale 0 por lock ocupado y el scheduler sella `last_run`). Con `timeout: 900` y corridas de ~10-40 s por query, la cadencia efectiva ronda las 4 h pero puede estirarse por saturación del SCHEDULE.

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│              TABLERO dario_gomez: SAP (6 queries) + Siomaa (copia full patentamientos)          │
│              (main.py dario_gomez sap|siomaa → lib/etl_sap.py / lib/etl_siomal.py)              │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                 │
│  ENTRADA: scheduler job `dario_gomez` (86400s, prio=3, ventana 02:00-06:00, timeout 900)         │
│           + 4 jobs parciales `dario_gomez_pendientes` / `_asignaciones` / `_ventas` /         │
│             `_facturacion` (14400s/4 h, prio=3, timeout 900, 24/7; 2026-12-18)               │
│           o manual: python main.py dario_gomez sap | siomaa                                     │
│    │                                                                                            │
│    ├─▶ config: tableros/dario_gomez/config.json  (UTF-8; use_checkpoint: true)                 │
│    │     ├─▶ queries[] = [ "PENDIENTES DE ENTREGA"          → PENDIENTES_DE_ENTREGA  (full),   │
│    │     │                "INFORME DE VENTAS"               → informe_de_ventas                │
│    │     │                    (incremental lb=2 / DocDate),                                    │
│    │     │                "Qy Asignaciones (OV + Ofertas)"  → qy_asignaciones_ov_ofertas       │
│    │     │                    (full),                                                          │
│    │     │                "INFORME DE FACTURACION"          → informe_de_facturacion  (full),  │
│    │     │                "Detalle de VINES Entregados"     → detalle_de_vines_entregados      │
│    │     │                    (incremental lb=2 / dlvryDate),                                  │
│    │     │                "Stock x Almacén Motos"           → Stock_x_Almacen_Motos   (full) ] │
│    │     └─▶ siomaa_queries[] = [ { "Patentamientos" → patentamientos,                        │
│    │                              source_table: patentamientos, source_db: siomaa,            │
│    │                              SIN incremental → copia full } ]                            │
│    │                                                                                            │
│    ├─▶ LOCK: .locks/etl_dario_gomez.lock (LOCK_MAP['dario_gomez']; args[0]='dario_gomez')       │
│    │         cubre todas las fuentes del tablero; los jobs genéricos sap/siomaa NO lo usan      │
│    │                                                                                            │
│    ├─▶ FUENTE SAP (lib/etl_sap.py::process_sap_tablero):                                       │
│    │     ├─▶ expected_tables incluye las 6 SAP + patentamientos (siomaa)                       │
│    │     ├─▶ por query × empresa (LESA, RUTA6, MELL, MMSA):                                    │
│    │     │     └─▶ get_query_from_manager → None en MELL/MMSA (query inexistente) → SKIP       │
│    │     ├─▶ full: DROP + recarga (PENDIENTES, ASIGNACIONES, FACTURACION, STOCK)               │
│    │     └─▶ incremental (solo INFORME DE VENTAS / VINES si se pide `incremental`):            │
│    │           DELETE WHERE date_column BETWEEN (DocDate / dlvryDate) + append                 │
│    │                                                                                            │
│    ├─▶ FUENTE SIOMAA (lib/etl_siomal.py::process_siomal_tablero):                              │
│    │     └─▶ source_db=siomaa + source_table=patentamientos → lee PG y copia full              │
│    │         a dario_gomez.patentamientos (tabla derivada; NO pega a la API)                   │
│    │                                                                                            │
│    ├─▶ CARGA PostgreSQL DB `dario_gomez` (7 tablas, 2026-11-24):                               │
│    │     ├─▶ PENDIENTES_DE_ENTREGA ............ 3.344  (LESA 2.081 | RUTA6 1.263)              │
│    │     ├─▶ informe_de_ventas ................ 159.554 (LESA 147.940 | RUTA6 11.614)          │
│    │     ├─▶ qy_asignaciones_ov_ofertas ....... 2.110  (LESA 1.640 | RUTA6 470)                │
│    │     ├─▶ informe_de_facturacion ........... 132.757 (LESA 119.493 | RUTA6 13.264)          │
│    │     ├─▶ detalle_de_vines_entregados ...... 549.820 (LESA 500.312 | RUTA6 49.508)          │
│    │     ├─▶ Stock_x_Almacen_Motos ............ 1.805  (LESA 1.362 | RUTA6 443)                │
│    │     └─▶ patentamientos ................... 3.268.420 (= siomaa.patentamientos)            │
│    │                                                                                            │
│    └─▶ VALIDACIÓN `python main_validador.py dario_gomez` (2026-11-24) → TODO COINCIDE          │
│          ├─▶ 48 columnas validadas, 0 no validadas; row counts exactos en las 6 SAP            │
│          └─▶ patentamientos salteada (tabla derivada); verificada a mano 3.268.420 = 3.268.420 │
│                                                                                                 │
│  ✅ SCHEDULER: job `dario_gomez` (86400s, prio=3, ventana 02:00-06:00, timeout 900) →           │
│    cron_dario_gomez.log; logrotate (daily/rotate 7/compress); watcher DarioGomezWatcher         │
│    (35 watchers; el proceso del watcher todavía hay que levantarlo). ✔ 2026-12-18: + 4 jobs      │
│    parciales cada 4 h (`dario_gomez_pendientes` / `_asignaciones` / `_ventas` / `_facturacion`,  │
│    14400s/prio3/timeout 900/24-7) que COMPARTEN este log y el lock etl_dario_gomez.lock →       │
│    refrescan las 4 tablas de la DB 265 que consume la API key Metabase "Dario_Gomez" (tablas    │
│    1105/1106/1114/1115) sin esperar el full diario. Duplica parte del full SAP de sap_full y     │
│    la copia diaria de siomaa (deuda). Metabase: DB id 265 "Dario_Gomez".                        │
│                                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### 3.14 Tablero bicicletas_datos → export-only SAP (10 queries) → pestañas del Sheet "Bicicletas-Control Carga de Pedidos"

> **NUEVO 2026-11-27 — tablero `bicicletas_datos`:** tablero **export-only** (SAP → Google Sheets, **sin PostgreSQL**, sin `transformer.py` local, sin validador). `tableros/bicicletas_datos/config.json` declara **10 entradas `querygsheet_sap`**, todas apuntando al MISMO spreadsheet `Bicicletas-Control Carga de Pedidos` (folder Drive `1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo`, spreadsheet ID `1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc`) que ya usa `biciscargapedidos`, cada una a una pestaña (`tab`) distinta. `use_checkpoint: true` (sin lógica real).
> - **Las 10 pestañas** (empresas con datos / filas en la corrida de producción 2026-11-27, total **215.109 filas**, 2m58s, exit 0):
>   1. `Clientes UN Bicicletas_Atributos` — LESA 9 + MELL 5 + MMSA 8.
>   2. `Control OV_Zona y Subzona Bicicletas` — LESA 626 + RUTA6 331 + MMSA 10.065.
>   3. `Entrega por series BICICLETAS` — MELL 1.263 + MMSA 81.546 (**`query_aliases` MMSA→"Entregas por Series BICICLETAS"**, log `[ALIAS]`).
>   4. `Informe de Facturación - UN Bicicletas` — LESA 1.722 + MELL 16.485 + MMSA 35.474.
>   5. `STOCK x Almacén BICIS` — LESA 161 + MELL 161 + MMSA 737 (RUTA6 sin datos).
>   6. `Stock x Almacén REP y ACC` — LESA 186 + MELL 947 + MMSA 3.335 (RUTA6 sin datos).
>   7. `Carga de Pedidos Bicis - data` — MELL 21.086 + MMSA 36.662 (query "Control Carga de Pedidos Bicis"; **duplica intencionalmente** la data que ya está en `DATA`/`DATA+66 meses` de `biciscargapedidos`).
>   8. `STOCK x Almacén UN Bicicletas` — MELL 1.446 + MMSA 2.380.
>   9. `Stock x Almacén Cubiertas Pirelli` — MELL 421 (MMSA sin datos).
>   10. `Stock x Almacén DT SWISS - MELL` — MELL 53 (única empresa con datos → sufijo "- MELL" en la pestaña).
> - **Todas las pestañas incluyen `CompanyDB`.** El spreadsheet quedó con **78 pestañas**: `DATA` (índice 0) + 67 `YYYY-MM` (índices 1-67, de `biciscargapedidos`) + 10 SAP (índices 68-77). Estimado **~2,3M celdas** (DATA 58.103 × 20 + 67 pestañas mensuales ≈ 1,16M cada bloque; muy por debajo del límite de 10M).

> **⚠ 2026-12-09 — ID canónico y riesgo de rename.** El spreadsheet del negocio es **`1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc`** (`DATA` + 67 `YYYY-MM` + 10 pestañas SAP = 78 pestañas). El 2026-12-07 ~12:33 alguien lo renombró en Drive a `Bicicletas - Control Carga de pedidos` (espacios alrededor del guion); como la resolución es por `name` + carpeta, `upload_dataframe_to_gsheet` **creó un duplicado nuevo** (`1WIEszO6eqKjweQtxH9ta0xBZGv0gplFcyi32NMkpIPA`) y desde ahí todas las corridas (de `biciscargapedidos` y de `bicicletas_datos`) fueron a parar al duplicado con `exit=0`, mientras el original quedaba congelado. El log lo dice explícito: `[GSHEET EXPORT] Creando nuevo spreadsheet en folder '...'` → `Spreadsheet creado con ID: ...`.
> **Resolución:** se restauró el nombre del original (`1mlqr7...`, mismo link/ID para el negocio) y el duplicado quedó como `... (DUPLICADO ETL 2026-12-07 - NO USAR)` (pendiente de borrado por un humano: el service account no tiene `canTrash`). Un full de `main.py biciscargapedidos` (58.103 filas, DATA + 67 mensuales) + `main.py bicicletas_datos` (10 pestañas SAP) repoblaron el archivo correcto.
> **Blindaje implementado (2026-12-09):** clave raíz `spreadsheet_id` en el `config.json` del tablero (la leen `etl_sap.py` y el hook `transformer.py`) para fijar el destino sin depender del nombre; `create_if_missing=False` por defecto en el path `querygsheet_sap` → si el archivo no existe, `[ERROR]` + `return False` y **no se crea nada**; los `errors[]` del pipeline SAP ahora terminan en **`exit 1`** (`_TABLERO_ERRORS` en `lib/etl_cli.py`, antes se descartaban); y `[SKIP] {empresa}: la query '...' no existe en el Query Manager` en los 3 sitios donde antes había un `continue` mudo. Ver regla de oro 8 en `docs/AGENTS.md`.

> **Nota:** en la misma carpeta conviven dos archivos que **no** son duplicados de este spreadsheet y no deben confundirse: `Bicicletas-Control Carga de Pedidos DIARIO` (`11rJhW...`: 66 pestañas mensuales + `Sheet1`, sin `DATA` ni pestañas SAP, sin proceso que lo escriba, último cambio 2026-11-24) y el legacy `Bicicletas-Control Carga de Pedidos` de la carpeta `17HiwEy4kLM_hy_qcsscaTgXhW2su9K6s` (`1Xn-J7...`: una sola pestaña `Sheet1` con el volcado completo). **Actualizado 2026-12-11:** `1Xn-J7...` estaba en la papelera (`trashed: true`) y se **eliminó definitivamente**; se dio de baja la entrada `querygsheet_sap` suelta de `tableros/bicicletas/config.json` (la data sigue saliendo por `bicicletas_datos`, pestaña `Carga de Pedidos Bicis - data` del archivo canónico `1mlqr7...`). El duplicado `1WIEsz...` también se eliminó definitivamente ese día.

> **Flujo:** `main.py bicicletas_datos` → `process_sap_tablero` → por cada entry `querygsheet_sap` recorre LESA/RUTA6/MELL/MMSA, resuelve `source_query` con `query_aliases` (default `query_name`), concatena los chunks de todas las empresas, reindexa columnas y hace `upload_dataframe_to_gsheet(df, folder_id, file_name, sheet_name=q["tab"])` → `continue` (no PG). Empresas sin la query se saltean en silencio (`get_query_from_manager` → None); verificado 2026-12-09: `Control Carga de Pedidos Bicis` **solo existe en MELL y MMSA** (no en LESA ni RUTA6). Sin `save_json`.
> - **Prueba previa (2026-11-27):** spreadsheet temporal con 10 tabs OK, idempotencia y `CompanyDB`; el temporal se envió a la papelera. Luego corrida real en producción con los conteos de arriba.
> - **QA:** code-guardian PASS (WARN: duplicación intencional de Control Carga; guard 10M por spreadsheet a monitorear; el watcher usa label PG cosmético); config-guardian PASS; scheduler-auditor PASS (sin locks/zombies; `scheduler_state.json` quedó en 0.0 y el scheduler relanzará en el próximo tick).
> - ⚠ `python main.py bicicletas_datos` SÍ ejecuta el pipeline (a diferencia de los runners export-only JSON): el config tiene `queries` con `querygsheet_sap`, por eso `etl_cli` lo recorre.

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│         TABLERO bicicletas_datos: SAP (10 querygsheet_sap) → pestañas Google Sheets            │
│         (main.py bicicletas_datos → lib/etl_sap.py::process_sap_tablero)                       │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                 │
│  ENTRADA: scheduler job `bicicletas_datos` (3600s, prio=3, 24/7)                                │
│           o manual: python main.py bicicletas_datos                                             │
│    │                                                                                            │
│    ├─▶ LOCK: .locks/etl_bicicletas_datos.lock (LOCK_MAP['bicicletas_datos'])                    │
│    │                                                                                            │
│    ├─▶ config: tableros/bicicletas_datos/config.json  (10 queries, sin table_name)              │
│    │     └─▶ cada entry: querygsheet_sap + gsheet=1RUd97... + file_name + tab                    │
│    │         (la 3ª suma query_aliases {"MMSA": "Entregas por Series BICICLETAS"})              │
│    │                                                                                            │
│    ├─▶ POR CADA entry × empresa (LESA, RUTA6, MELL, MMSA):                                     │
│    │     ├─▶ source_query = query_aliases.get(empresa, query_name) → log "[ALIAS]" si cambia    │
│    │     ├─▶ get_query_from_manager(empresa, source_query) → None ⇒ SKIP silencioso             │
│    │     ├─▶ execute_query_to_df_chunks (5000) → CompanyDB=empresa → transform_global           │
│    │     └─▶ concat + reindex columnas (union de empresas)                                      │
│    │                                                                                            │
│    ├─▶ upload_dataframe_to_gsheet(df, folder_id, "Bicicletas-Control Carga de Pedidos",         │
│    │     sheet_name=tab) → escribe/actualiza la pestaña (mismo spreadsheet que biciscargapedidos)│
│    │     ⚠ NO crea tablas PostgreSQL; NO sube JSON                                             │
│    │                                                                                            │
│    └─▶ RESULTADO 2026-11-27: 10 pestañas, 215.109 filas, 2m58s, exit 0                          │
│          spreadsheet con 77 pestañas: DATA(0) + 66 YYYY-MM(1-66) + 10 nuevas(67-76)            │
│                                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. DIAGRAMA DEL SISTEMA DE LOCKS

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              SISTEMA DE LOCKS (Antisolapamiento)                                   │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  LOCKS DEL SCHEDULER (scheduler.py):                                                             │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  Archivo: .locks/etl_scheduler.lock                                                         │    │
│  │  Formato: "{PID}|{timestamp ISO}"                                                           │    │
│  │  Semántica (fix P3 2026-07-31): PID vivo → bloquear SIEMPRE; sin expiración por edad. Solo se elimina el lock si el PID está muerto (stale). Causa raíz de los schedulers zombies.                                                                     │    │
│  │  Propósito: Evita que dos schedulers se ejecuten simultáneamente                           │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════╗    │
│  ║ LOCK_EXPIRATION_MINUTES (NOTA 2026-08-03, actualizada 2026-12-04): scheduler.py=60;         ║   │
│  ║ etl_cli.py=90 (antes 15: sap_full tarda 51-60 min y el full de contables ~26 min → el lock   ║   │
│  ║ expiraba a mitad de corrida y permitía solapamiento); los 6 runners=15.                     ║   │
│  ║ (runners export-only JSON con lock propio: gestion_ventas_repuestos 2026-09-10               ║   │
│  ║ .locks/etl_gestion_ventas_repuestos.lock, pendientes_repuestos 2026-10-08                   ║   │
│  ║ .locks/etl_pendientes_repuestos.lock, asignaciones_repuestos 2026-11-11                     ║   │
│  ║ .locks/etl_asignaciones_repuestos.lock, pendientes_entrega_motos_jt 2026-09-28              ║   │
│  ║ .locks/etl_pendientes_entrega_motos_jt.lock)                                                 ║   │
│  ║ La constante aplica DISTINTO según el proceso: en scheduler.py y runners                       ║   │
│  ║ stockmotos/asignaciones_magny la edad es solo informativa (bloqueo por PID vivo);            ║   │
│  ║ en etl_cli.py (incl. 'ameller' → etl_sap.lock) la edad SÍ expira el lock a los 90 min         ║   │
│  ║ (2026-12-04; antes 15) y en los runners export-only a los 15 min, aunque el PID siga vivo.    ║   │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════╝    │
│                                                                                                   │
│  LOCKS DE PIPELINES (etl_cli.py):                                                                │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  LOCK_MAP = {                                                                              │    │
│  │    'sap':            .locks/etl_sap.lock,                                                   │    │
│  │    'siomaa':         .locks/etl_siomal.lock,                                                │    │
│  │    'sheets':         .locks/etl_sheets.lock,                                                │    │
│  │    'depc':           .locks/etl_depc.lock,                                                  │    │
│  │    'sqlserver':      .locks/etl_sqlserver.lock,                                             │    │
│  │    'sqlite':         .locks/etl_sqlite.lock,                                                │    │
│  │    'incremental':    .locks/etl_incremental.lock,                                           │    │
│  │    'sap_incremental':.locks/etl_sap_incremental.lock,                                       │    │
│  │    'crediticios':     .locks/etl_crediticios.lock,                                           │    │
│  │    'transporteplanta':.locks/etl_transporteplanta.lock,                                      │    │
│  │    'gestioncompras':  .locks/etl_gestioncompras.lock,                                        │    │
│  │    'asignaciones':    .locks/etl_asignaciones.lock,
│  │    'biciscargapedidos': .locks/etl_biciscargapedidos.lock,  (agregado 2026-07-31)
│  │    'bicicletas_datos': .locks/etl_bicicletas_datos.lock,  (agregado 2026-11-27; lock PROPIO
│  │                         del tablero export-only; NO comparte etl_biciscargapedidos.lock
│  │                         pese a escribir en el mismo spreadsheet)
│  │    'cifs':             .locks/etl_cifs.lock,                                          │    │
│  │    'auditoria':        .locks/etl_auditoria.lock,  (agregado 2026-10-08)            │    │
│  │    'imrp':             .locks/etl_imrp.lock,  (agregado 2026-10-30)                  │    │
│  │    'wms':              .locks/etl_wms.lock,  (agregado 2026-12-17; reservado para el  │    │
│  │                         futuro tablero wms — conexión armada, sin config aún)         │    │
│  │    'carros':           .locks/etl_carros.lock,  (agregado 2026-10-30)                 │    │
│  │    'contables':        .locks/etl_contables.lock,  (agregado 2026-10-30)              │    │
│  │    'transportes':      .locks/etl_transportes.lock,  (agregado 2026-10-30)            │    │
│  │    'calidad':          .locks/etl_calidad.lock,  (agregado 2026-10-30; COMPARTIDO    │    │
│  │                         por calidad_inc, calidad_full y calidad_series)               │    │
│  │    'ameller':          .locks/etl_sap.lock,  (agregado 2026-11-05; COMPARTIDO         │    │
│  │                         SOLO con 'sap' / 'sap_full'; el job SQL Server ya NO lo usa)   │    │
│  │    'programa_produccion': .locks/etl_programa_produccion.lock,  (agregado 2026-11-27; │    │
│  │                         lock PROPIO para `main.py ameller sqlserver`; ver nota abajo)  │    │
│  │    'dario_gomez':      .locks/etl_dario_gomez.lock,  (agregado 2026-11-24; lock       │    │
│  │                         PROPIO del tablero: args[0]='dario_gomez' → cubre sap+siomaa  │    │
│  │                         del tablero, manual y scheduler; NO lo usan los jobs genéricos;│    │
│  │                         COMPARTIDO desde 2026-12-18 por los 4 jobs parciales          │    │
│  │                         dario_gomez_pendientes/_asignaciones/_ventas/_facturacion)    │    │
│  │  }                                                                                           │    │
│  │  Total: 24 entradas (2026-11-27; antes 23 con programa_produccion, 22 con dario_gomez, 21 antes de 2026-11-24).            │    │
│  │  Formato: "{PID}|{timestamp ISO}"                                                           │    │
│  │  Semántica (fix P3 2026-07-31): PID vivo → bloquear SIEMPRE, solo se elimina si el PID está muerto (scheduler.py y runners stockmotos/asignaciones_magny). OJO: etl_cli.py, gestion_ventas_repuestos_runner.py (2026-09-15), pendientes_repuestos_runner.py (2026-10-08, clon), asignaciones_repuestos_runner.py (2026-11-11, clon) y pendientes_entrega_motos_jt_runner.py (2026-09-28, clon 1:1) SÍ expiran por edad: age > LOCK_EXPIRATION (90 min en etl_cli.py desde 2026-12-04 — antes 15; 15 min en los runners export-only) → unlink aunque el PID siga vivo; luego se verifica el PID.                                                                     │    │
│  │  Propósito: Evita que el mismo pipeline se ejecute en paralelo                             │    │
│  │  (ej: dos procesos "sap" al mismo tiempo)                                                   │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ⚠ (2026-09-30) tablero "maestros" (NUEVO, SAP full 13 queries): NO está en LOCK_MAP             │
│     (igual que compras/ventas/comex) → su protección corre por el lock genérico del source       │
│     'sap' / 'sap_incremental' (.locks/etl_sap.lock / etl_sap_incremental.lock).                  │
│                                                                                                   │
│  ⚠ (2026-11-05) tablero "ameller": SÍ está en LOCK_MAP, mapeado a `.locks/etl_sap.lock` (el       │
│     mismo lock de 'sap' / 'sap_full'). Así `main.py ameller sap` se serializa con `main.py sap`  │
│     y no corren dos full loads SAP a la vez. Limitación preexistente y global de etl_cli.py:     │
│     check_lock() expira por EDAD aunque el PID siga vivo, y release_lock() no valida             │
│     ownership. ⚠ CORREGIDO 2026-12-04: LOCK_EXPIRATION_MINUTES 15→90 → una corrida SAP/sap_full   │
│     de 51-60 min (o el full de contables de ~26 min) ya NO expira a mitad de corrida.             │
│                                                                                                   │
│  ⚠ (2026-11-27) job "programa_produccion" (`main.py ameller sqlserver`): AHORA tiene lock PROPIO.     │
│     `lib/etl_cli.py` agrega `LOCK_MAP['programa_produccion'] = .locks/etl_programa_produccion.lock`  │
│     y un `lock_key` especial: si `filter_arg == 'ameller'` y `args[1] == 'sqlserver'`, usa            │
│     `programa_produccion`; `ameller` SAP/sap_full SIGUEN en `.locks/etl_sap.lock`. Así una corrida     │
│     manual de `main.py ameller sqlserver` ya NO se saltea si el SAP está corriendo (probado: con      │
│     etl_sap.lock tomado por sap_full, el job SQL Server corrió 15-30 s).                                │
│     ⚠ CAVEAT: el scheduler es mono-instancia y SINCRÓNICO (`run_shell` = Popen + wait). Aunque el     │
│     lock sea propio, `programa_produccion` (600s/prio2) NO se ejecuta mientras el scheduler está      │
│     bloqueado esperando otro pipeline largo (ej. `sap_full`, ~51 min). El lock propio beneficia       │
│     corridas manuales y prepara un cron/runner independiente, pero NO elimina el bloqueo del          │
│     scheduler. Pendiente decidir: aceptar la demora o sacarlo a un cron/runner propio.                │
│                                                                                                   │
│  ⚠ (2026-11-24) tablero "dario_gomez": SÍ está en LOCK_MAP con lock PROPIO                         │
│     `.locks/etl_dario_gomez.lock` (NO comparte etl_sap.lock). Como el primer arg del CLI es el     │
│     tablero, el lock cubre `main.py dario_gomez`, `... sap` y `... siomaa` (manual y scheduler).   │
│     Los jobs genéricos `sap_full`/`siomaa` NO toman etl_dario_gomez.lock → una corrida manual      │
│     concurrente de `main.py sap`/`main.py siomaa` sí puede solaparse con el job dedicado.          │
│     Igual que el resto de etl_cli.py, el lock expira por EDAD (90 min desde 2026-12-04; antes 15); │
│     el timeout del job se mantiene en 900 s (no depende de la expiración).                         │
│                                                                                                   │
│  ⚠ (2026-12-18) job "dario_gomez" + 4 jobs parciales COMPARTEN `.locks/etl_dario_gomez.lock`:      │
│     `dario_gomez_pendientes` (`main.py dario_gomez sap "PENDIENTES DE ENTREGA"`),                  │
│     `dario_gomez_asignaciones` (`... "Qy Asignaciones (OV + Ofertas)"`),                          │
│     `dario_gomez_ventas` (`... "INFORME DE VENTAS"`) y                                             │
│     `dario_gomez_facturacion` (`... "INFORME DE FACTURACION"`), todos 14400s/prio3/timeout 900,    │
│     sin ventana (24/7). No se tocó `LOCK_MAP` ni `lib/etl_cli.py`: el entrypoint sigue siendo      │
│     `dario_gomez` (args[0]) → mismo lock. Consecuencia: los 5 jobs (diario + 4 parciales) se       │
│     serializan entre sí; si dos coinciden, el segundo sale `exit 0` y el scheduler sella su        │
│     `last_run` (no reintenta hasta el próximo intervalo de 4 h). El lock sigue expirando por       │
│     edad a los 90 min; el `timeout: 900` del job no depende de eso.                                │
│                                                                                                   │
│  ⚠ (2026-11-27) tablero "bicicletas_datos": SÍ está en LOCK_MAP con lock PROPIO                   │
│     `.locks/etl_bicicletas_datos.lock`. Como el primer arg del CLI es el tablero, cubre           │
│     `main.py bicicletas_datos` (manual y scheduler). NO comparte `etl_biciscargapedidos.lock`      │
│     aunque ambos escriben en el MISMO spreadsheet ("Bicicletas-Control Carga de Pedidos"): si      │
│     los dos jobs coinciden, cada uno toma su lock y las escrituras a pestañas distintas no se       │
│     serializan (riesgo bajo: pestañas disjuntas; el único solape posible es el tamaño del sheet).  │
│     Expira por EDAD (90 min desde 2026-12-04; antes 15) como el resto de etl_cli.py.              │
│                                                                                                   │
│  LOCK PROPIO DEL BACKFILL AD (2026-11-03 — one-shot, FUERA de etl_cli.py y del scheduler):        │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  Archivo: .locks/etl_ad_activity.lock                                                     │    │
│  │  Formato: "{PID}|{timestamp ISO}"                                                         │    │
│  │  Creación: os.open(..., O_CREAT|O_EXCL|O_WRONLY, 0644) → exclusión ATÓMICA.               │    │
│  │  check_lock(): ¿existe con '|' e int(PID)? → os.kill(pid,0): vivo → abortar; muerto →     │    │
│  │                unlink. Formato inválido/ValueError → unlink.                              │    │
│  │  Semántica: PID vivo bloquea SIEMPRE (sin expiración por edad).                           │    │
│  │  release_lock(): unlink SOLO si el PID del archivo == os.getpid().                         │    │
│  │  NO está en LOCK_MAP de etl_cli.py ni en scheduler.py (script manual, no pipeline).        │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  FLUJO DE CHECK_LOCK(lock_file):                                                                │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  check_lock(lock_file):                                                                     │    │
│  │    │                                                                                         │    │
│  │    ├─▶ ¿Archivo no existe? → return True (lock libre)                                        │    │
│  │    │                                                                                         │    │
│  │    └─▶ ¿Archivo existe? → leer contenido "{PID}|{timestamp}"                                │    │
│  │          │                                                                                   │    │
│  │          ├─▶ ¿Formato inválido (sin '|')? → unlink + return True                            │    │
│  │          │                                                                                   │    │
│  │          ├─▶ Calcular elapsed = now - lock_time (en minutos)                                │    │
│  │          │                                                                                   │    │
│  │          ├─▶ ¿elapsed > LOCK_EXPIRATION_MINUTES? — en etl_cli.py (TTL 90 desde 2026-12-04, antes 15), gestion_ventas_repuestos (2026-09-15), pendientes_repuestos (2026-10-08), asignaciones_repuestos (2026-11-11) y pendientes_entrega_motos_jt (2026-09-28) la edad SÍ decide → unlink                                              │    │
│  │          │     └─▶ en scheduler.py y runners stockmotos/asignaciones_magny: la edad solo se loguea; bloqueo SOLO por PID                                     │    │
│  │          │                                                                                   │    │
│  │          ├─▶ ¿PID sigue vivo? (os.kill(pid, 0))                                              │    │
│  │          │     ├─▶ SÍ → "Otro proceso ejecutándose" → return False (bloquear SIEMPRE, sin importar la edad)                        │    │
│  │          │     └─▶ NO (OSError) → "Proceso muerto" → unlink + return True                   │    │
│  │          │                                                                                   │    │
│  │          └─▶ ¿Excepción? → unlink + return True                                              │    │
│  │                                                                                               │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

> **Adquisición atómica (2026-12-09).** `check_lock()` y la escritura del lock eran dos pasos:
> dos procesos podían pasar el chequeo a la vez (TOCTOU) y correr en paralelo sobre las mismas
> tablas. Ahora `scheduler.py::acquire_lock()` y el bloque de lock de `lib/etl_cli.py` crean el
> archivo con `os.O_CREAT | os.O_EXCL`: el que pierde el `FileExistsError` sale con `[SKIP]`.
> Además `save_state()` usa tmp + `os.replace` para que un corte no deje `scheduler_state.json`
> truncado (antes, JSON corrupto → `load_state()` reseteaba los 65 jobs a 0.0).

---

## 5. DIAGRAMA DEL FLUJO DE ARCHIVOS Y LOGS

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              MAPA DE ARCHIVOS Y LOGS                                              │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  /srv/etl/                                                                                        │
│  ├── main.py                                     ← Entry point CLI principal                     │
│  ├── main_validador.py                           ← Entry point validador ÚNICO (6 fuentes)       │
│  ├── scheduler.py                                ← Entry point scheduler (cron)                  │
│  ├── requirements.txt                            ← Dependencias Python (2026-11-03: + ldap3 para AD)│
│  ├── README.md                                   ← Documentación rápida                          │
│  ├── SYNC_DIAGRAM.txt                            ← Diagrama de sincronización                    │
│  ├── PLAN_ANALISIS_SYNCHRONIZATION.md             ← Plan de riesgos y mitigaciones               │
│  ├── logrotate.conf                              ← FUENTE DE VERDAD de rotación de logs          │
│  │                                                  (2026-09-21: auditada y arreglada; instalada  │
│  │                                                  con sudo en /etc/logrotate.d/etl — verificada │
│  │                                                  por diff idénticos). Directivas: daily,       │
│  │                                                  rotate 7, compress, create 0664              │
│  │                                                  aplicaciones aplicaciones (create EXPLÍCITO   │
│  │                                                  porque el create global de /etc/logrotate.conf│
│  │                                                  NO regeneraba los activos tras rotar). Total  │
│  │                                                  43 patrones = 40 cron_*.log + 3 globs monitor │
│  │                                                  (monitor/watcher_*.log, monitor/backend/      │
│  │                                                  watcher_*.log, monitor/*_watcher.log).        │
│  │                                                                                                │
│  ├── lib/                                         ← Módulos core del ETL                         │
│  │   ├── etl_cli.py                               ← Orquestador CLI (punto de entrada)           │
│  │   ├── etl_config.py                            ← Carga de config.json de tableros             │
│  │   ├── etl_shared.py                            ← Constantes compartidas (EMPRESAS, clean_name)│
│  │   │                                              + load_local_transformer_module() (módulo     │
│  │   │                                              transformer.py local; 2026-11-24) y wrapper   │
│  │   │                                              legacy load_local_transformer()               │
│  │   ├── etl_logger.py                            ← Funciones de logging formateadas             │
│  │   ├── transformer.py                           ← Transformación global (CompanyDB + fechas)  │
│  │   ├── etl_pg.py                                ← Carga PostgreSQL (COPY FROM STDIN)           │
│  │   ├── pg_conn.py                               ← Conexión PostgreSQL (SQLAlchemy)             │
│  │   ├── sap_conn.py                              ← Conexión SAP HANA + Query Manager            │
│  │   ├── etl_sap.py                               ← Pipeline SAP principal                       │
│  │   │                                              (2026-12-09) querygsheet_sap: override de    │
│  │   │                                              rango start_date/end_date (entry o config)   │
│  │   │                                              → [%0]/[%1] DocDate; ver Secc. 3.1 y 8       │
│  │   ├── sap_a_dataframe.py                       ← Script legacy SAP a SQLite (no usado)        │
│  │   ├── gsheet_conn.py                           ← Conexión Google: OAuth2 + SA + retry automático   │
│  │   ├── gsheet_excel.py                          ← Parseo de Excel desde Drive                   │
│  │   ├── gsheet_write.py                          ← Escritura a Google Sheets (multi-pestaña:     │
│  │   │                                              _ensure_tab/_list_sheets/_escape_sheet_name;  │
│  │   │                                              sheet_name opcional; _apply_currency_format   │
│  │   │                                              usa sheet_id real) — 2026-08-18                │
│  │   │                                              + chunking 10k/two-step grid resize/guard 10M │
│  │   │                                              (2026-08-24/2026-09-01)                       │
│  │   │                                              + URL-encode del rango en el PUT con          │
│  │   │                                              quote(chunk_range, safe='') (2026-11-12):     │
│  │   │                                              soporta "+", espacios, acentos, #, ?, /, %,    │
│  │   │                                              apóstrofes en nombres de solapa (antes "+"      │
│  │   │                                              se decodificaba a espacio → 400 "Unable to     │
│  │   │                                              parse range"); ":" pasa a %3A (Google lo        │
│  │   │                                              decodifica igual). Afecta a todos los call      │
│  │   │                                              sites: querygsheet_sap (etl_sap),               │
│  │   │                                              etl_sqlserver y etl_siomal                      │
│  │   ├── etl_sheets.py                            ← Pipeline Google Sheets                       │
│  │   ├── etl_drive_export.py                      ← Exportación a Google Drive: Excel (upload_to_drive), JSON (upload_json_to_drive) y CSV (upload_csv_to_drive: text/csv utf-8-sig, update multipart con driveId, fallback local exports/drive/) — requiere Shared Drive│
│  │   ├── siomaa_conn.py                           ← Conexión API Siomaa (patentamientos)        │
│  │   ├── etl_siomal.py                            ← Pipeline Siomaa                              │
│  │   ├── depc_conn.py                             ← Conexión API DEPC (pedidos, multi-host:        │
│  │   │                                              Motomel + Magny vía base_url, X-API-KEY)       │
│  │   ├── etl_depc.py                              ← Pipeline DEPC (multi-empresa vía "companies")  │
│  │   ├── sqlserver_conn.py                        ← Conexión SQL Server                          │
│  │   ├── etl_sqlserver.py                         ← Pipeline SQL Server (full + incremental)     │
│  │   ├── etl_sqlite.py                            ← Pipeline SQLite (archivos .db locales)      │
│  │   ├── etl_cifs.py                              ← Pipeline CIFS (exporta TXT a share SMB via smbclient, fallback local)│
│  │   ├── ad_conn.py                               ← Conexión LDAP de Active Directory (ldap3, 2026-11-03): SIMPLE bind│
│  │   │                                              sobre LDAPS 636, autodescubre defaultNamingContext, búsqueda     │
│  │   │                                              paginada y conteo con validación de resultado (one-shot manual)   │
│  │   ├── etl_ad_activity.py                        ← Backfill AD one-shot (2026-11-03): extrae usuarios/equipos de 4   │
│  │   │                                              DCs, consolida multi-DC, normaliza fechas→UTC, señales de octubre │
│  │   │                                              2026, DDL + carga atómica a PostgreSQL externo activity-user      │
│  │   └── consultar_queries_empresas.py            ← Script diagnóstico: verifica queries SAP    │
│  │                                                                                                │
│  ├── tableros/                                     ← Configuración de cada dashboard              │
│  │   ├── ventas/config.json + transformer.py       ← 7 queries SAP, incremental parcial          │
│  │   ├── contables/config.json + transformer.py      ← 24 SAP (5 inc — Gastos Fijos run_separate — + 19 full) + Google Sheets + 1 DEPC (Pedidos) + 3 Siomaa (ofertas/ofertasMagny/ofertasConsolidado) + sincro_date = 29 tablas. ▲ 2026-10-30: se ELIMINÓ `sqlserver_queries` (query rota "Stock Actual" sobre `inventario`/tabla `stock_actual` inexistente en VKM_PROD) → contables ya NO tiene fuente SQL Server ni tabla stock_actual. 4 fuentes: SAP, Sheets, Siomaa, DEPC │
│  │   │                                              NUEVO 2026-10-19: query full "Reporte para Valuación de Inventario_Historia de │
│  │   │                                              Movimientos" → reporte_para_valuacion_de_inventario_historia_de_movimientos │
│  │   │                                              (16 cols TEXT, 191.814 filas, Fecha Cont 2021-06-01→2026-10-16,               │
│  │   │                                              LESA/MMSA/RUTA6/MELL; se sincroniza SOLO en sap_full 8h, se saltea en          │
│  │   │                                              contables_inc — sin incremental)                                               │
│  │   │                                              NUEVO 2026-10-30: 2 queries full de listas de precios →                     │
│  │   │                                              lista_de_precios_01 (4 empresas, 89.491 filas: LESA 48.582 / RUTA6 6.023 /    │
│  │   │                                              MELL 2.173 / MMSA 32.713; filtro ListName='Lista de precios 01' AND          │
│  │   │                                              validFor='Y' AND Price>0) y lista_de_precios_veh (SOLO LESA, 10.617 filas;    │
│  │   │                                              filtro ListName='Listas de precios Vehículos'; tabla SEPARADA por requisito   │
│  │   │                                              del usuario). Job horario propio contables_precios (1h, full, filtro query   │
│  │   │                                              "Lista de precios") → cron_contables_precios.log.                           │
│  │   │                                              NUEVO 2026-10-30: query full "Tipos de cambio" (SOLO LESA) →                  │
│  │   │                                              tipos_de_cambio (pivote cotizaciones desde 2023-01-01: Fecha + USD/EUR/CNY/    │
│  │   │                                              BRL/DIR/JPY, desde ORTT; 1.400 filas, CompanyDB=LESA). Job horario propio     │
│  │   │                                              contables_tiposcambio (1h, full, filtro query "Tipos de cambio") →           │
│  │   │                                              cron_contables_tiposcambio.log.                                              │
│  │   │                                              NUEVO 2026-11-02: query FULL "Balance Provisional" →                       │
│  │   │                                              balance_provisional (4 empresas LESA/RUTA6/MELL/MMSA, SQL idéntico;          │
│  │   │                                              params [%0]=desde / [%1]=hasta → default full 2021-06-01→hoy; salida      │
│  │   │                                              una fila por cuenta: Número de Cuenta, Nombre de Cuenta, Saldo Inicial,   │
│  │   │                                              Débito Período, Crédito Período, Saldo Final + CompanyDB; SIN columna de   │
│  │   │                                              fecha → NO aplica incremental → full load DROP + recarga). Job horario     │
│  │   │                                              propio contables_balance (1h, full, filtro query "Balance Provisional") →  │
│  │   │                                              cron_contables_balance.log. Carga inicial: 2.673 filas (LESA 1047,         │
│  │   │                                              RUTA6 448, MELL 453, MMSA 725), ~4s. ⚠ Al ser full, la tabla se DROPea y   │
│  │   │                                              recrea cada hora (~4-7s de ventana sin tabla) — tenerlo en cuenta para    │
│  │   │                                              consumidores en Metabase.                                                  │
│  │   │                                              NUEVO 2026-11-05: 2 queries FULL "Aging de clientes LG" →                 │
│  │   │                                              aging_clientes (4 empresas, 11.231 filas: LESA 6.900 / RUTA6 997 /      │
│  │   │                                              MELL 611 / MMSA 2.723) y "Aging de proveedores LG" →                    │
│  │   │                                              aging_proveedores (4 empresas, 6.469 filas: LESA 4.612 / RUTA6 736 /   │
│  │   │                                              MELL 173 / MMSA 948); sin parámetros [%0]/[%1], Días de Mora/Rango     │
│  │   │                                              de Mora contra CURRENT_DATE → snapshot a hoy → full load DROP +       │
│  │   │                                              recarga. Job horario propio contables_aging (1h, full, filtro query    │
│  │   │                                              "Aging") → cron_contables_aging.log. Tablero de negocio:              │
│  │   │                                              "Aging Clientes / Proveedores" (Giselle). ⚠ ventana breve sin tabla   │
│  │   │                                              cada hora (mismo régimen que balance/precios/tipos).                  │
│  │   │                                              NUEVO 2026-12-04: 2 queries FULL maestras →                           │
│  │   │                                              Modelo_y_Codigo_Planeamiento (SOLO LESA, 2.139 filas, 10 cols:          │
│  │   │                                              ItemCode/ItemName/Modelo/Marca/grupo + Code/Name de modelo y código    │
│  │   │                                              de planeamiento desde @MM_MODELPLAN/@MM_CODPLAN; WHERE por ItmsGrpCod)  │
│  │   │                                              y Motos_Control_Fletes (LESA 3.265 + RUTA6 373 = 3.638 filas, 10 cols)  │
│  │   │                                              — U_CAJON/U_MM_PIECAJ desde OITM, WHERE U_UN IN (...); NO existen en   │
│  │   │                                              MELL/MMSA (skip silencioso). Ambas SIN columna de fecha → NO entran    │
│  │   │                                              en contables_inc (incremental) y antes solo se refrescaban en          │
│  │   │                                              sap_full (8h). Jobs horarios propios contables_planeamiento y          │
│  │   │                                              contables_control_fletes (1h, full, filtro query) →                    │
│  │   │                                              cron_contables_planeamiento.log / cron_contables_control_fletes.log.   │
│  │   │                                              NUEVO 2026-12-04 (tarde): query FULL "Stock por LOTES / SERIES" →      │
│  │   │                                              stock_por_lotes_series (12.805 filas; LESA 9.764 + RUTA6 3.041; NO     │
│  │   │                                              existe en MELL/MMSA → skip silencioso). UNION ALL de stock por lote     │
│  │   │                                              (OITM+OBTQ+OBTN, ManBtchNum='Y') y por serie (OITM+OSRQ+OSRN,          │
│  │   │                                              ManSerNum='Y'), Quantity>0; columnas TipoGestion, ItemCode, ItemName,   │
│  │   │                                              WhsCode, WhsName, Lote_Serie, FechaFabricacion, FechaAdmision, Stock    │
│  │   │                                              (+CompanyDB). Sin [%0]/[%1] ni columna de fecha → full snapshot →      │
│  │   │                                              sin incremental. Job horario propio contables_stock_lotes (1h, full,   │
│  │   │                                              filtro query, prio3) → cron_contables_stock_lotes.log. Validador       │
│  │   │                                              filtrado: ROW COUNT 12.805 = 12.805, WhsCode y Stock OK, TODO         │
│  │   │                                              COINCIDE.                                                             │
│  │   │                                              NUEVO 2026-12-04 (2ª tanda): query FULL "Pendientes de entrega LG"    │
│  │   │                                              → pendientes_de_entrega_lg (11.053 filas; LESA 7.158 + RUTA6 1.752  │
│  │   │                                              + MELL 176 + MMSA 1.967; las 4 empresas con SQL idéntico).           │
│  │   │                                              ORDR+RDR1: OVs abiertas (CANCELED='N', DocStatus='O',              │
│  │   │                                              LineStatus='O', OpenQty>0) con importes bruto/neto/con IVA.         │
│  │   │                                              SIN [%0]/[%1] y sin filtro de fecha (snapshot de pendientes) →      │
│  │   │                                              full, NO incremental. Job horario propio contables_pendientes_lg    │
│  │   │                                              (1h, full, filtro query, prio3) →                                     │
│  │   │                                              cron_contables_pendientes_lg.log.                                     │
│  │   │                                              Validador filtrado: ROW COUNT 11.053 = 11.053, 9 columnas OK,      │
│  │   │                                              TODO COINCIDE.                                                       │
│  │   │                                              NUEVO 2026-12-07: 2 queries FULL de conciliaciones bancarias:      │
│  │   │                                              "Conciliaciones Bancarias: movimientos No Conciliados Extractos"   │
│  │   │                                              → conciliaciones_no_conciliados_extractos (29.912 filas: LESA       │
│  │   │                                              19.560 / RUTA6 1.398 / MELL 1.280 / MMSA 7.674; OBNK con          │
│  │   │                                              BankMatch='0': AcctCode, AcctName, DueDate, Sequence, Ref, Memo,    │
│  │   │                                              Memo2, DebAmount, CredAmnt, BankMatch, CreateDate) y               │
│  │   │                                              "…movimientos No Conciliados Mayores Contables" →                  │
│  │   │                                              conciliaciones_no_conciliados_mayores_contables (127.815 filas:     │
│  │   │                                              LESA 83.636 / RUTA6 921 / MELL 2.594 / MMSA 40.664; JDT1+OACT +     │
│  │   │                                              subquery de cuentas OBNK + OUSR, ExtrMatch='0': Account, AcctName, │
│  │   │                                              TransId, RefDate, DueDate, Debit, Credit, BaseRef, Ref1/2/3Line,   │
│  │   │                                              LineMemo, ExtrMatch, Usuario; LESA/RUTA6 y MELL/MMSA difieren       │
│  │   │                                              solo en el ORDER BY). Sin [%0]/[%1] → snapshot full, NO             │
│  │   │                                              incremental. Jobs horarios propios contables_conciliaciones_         │
│  │   │                                              extractos y contables_conciliaciones_mayores (1h, full, filtro      │
│  │   │                                              query, prio3) → cron_contables_conciliaciones_extractos.log /        │
│  │   │                                              cron_contables_conciliaciones_mayores.log. Validador filtrado:      │
│  │   │                                              extractos 29.912 = 29.912 y mayores 127.815 = 127.815, TODO        │
│  │   │                                              COINCIDE en ambas.                                                    │
│  │   │                                              NUEVO 2026-12-07 (tarde): query FULL "Iva compras LG" →                │
│  │   │                                              iva_compras_lg (98.038 filas: LESA 76.462 / RUTA6 7.293 / MELL 2.381  │
│  │   │                                              / MMSA 11.902; 14 columnas + CompanyDB). UNION ALL de OPCH           │
│  │   │                                              (FC/ND, DocSubType='DM'→ND) y ORPC (NC), CANCELADOS='N', params     │
│  │   │                                              [%0]/[%1] sobre DocDate (full 2021-06-01→hoy): Tipo Doc, Nro.         │
│  │   │                                              Interno, Fecha Contab., Fecha Comprobante, Cód./Razón proveedor,     │
│  │   │                                              CUIT, Letra, Comprobante (PTICode-FolNumFrom), Importe Bruto,         │
│  │   │                                              Impuestos/Perc., Retenciones, Total. Full (los docs cancelados        │
│  │   │                                              deben desaparecer; 98k filas → costo bajo) con `atomic_refresh`:  │
│  │   │                                              staging + swap, la tabla NUNCA queda ausente para el consumidor.     │
│  │   │                                              Jobs contables_iva_compras_06/_12/_15 (3 ventanas diarias, ver §2.1).│
│  │   │                                              ⚠ Clave para cruces externos (ARCA): (CompanyDB, Tipo Doc, Nro.    │
│  │   │                                              Interno) es única; Comprobante NO (1.200 filas con número          │
│  │   │                                              00000000 en importaciones → 1.079 colisiones de CUIT+comprobante). │
│  │   │                                              Validador filtrado: ROW COUNT 98.038 = 98.038, 6 columnas OK,      │
│  │   │                                              TODO COINCIDE.                                                       │
│  │   ├── transportes/config.json                   ← 8 SAP (2 inc) + 2 SQL Server (WMS inc) + 9 SQLite + 5 exports gsheet (migrado legacy motomel 2026-08-03) │
│  │   ├── crediticios/config.json                   ← 2 exportaciones SAP → Google Sheets           │
│  │   ├── transporteplanta/config.json               ← 1 query SAP + export                          │
│  │   ├── vendedores/config.json                    ← 5 queries SAP                               │
│  │   ├── bicicletas/config.json + transformer.py   ← 9 queries SAP; SOLO "Informe de Facturación  │
│  │   │                                                   - UN Bicicletas" incremental (lookback 2,  │
│  │   │                                                   DocDate); el resto full vía sap_full (8h) │
│  │   ├── tiers/config.json + transformer.py        ← 2 SAP + 1 Siomaa (clasifica en 5 Tiers)    │
│  │   ├── lys/config.json + transformer.py          ← 4 queries SAP, incremental parcial          │
│  │   ├── vinnes/config.json                        ← 1 query SAP, incremental                    │
│  │   ├── carros/config.json                        ← 1 DEPC query, incremental, MULTI-EMPRESA     │
│  │   │                                              (companies: LESA motomel + MAGNY magny, 2026-08-31)│
│  │   ├── repuestos/config.json + transformer.py    ← 5 queries SAP                               │
│  │   ├── siomaa/config.json + transformer.py       ← 1 Siomaa API query                          │
│  │   ├── siomaavs/config.json                      ← 1 Siomaa derivado + enrichment cross-DB;      │
│  │   │                                              drive_exports (Excel) + gsheet_exports (Sheet) │
│  │   ├── asignaciones/config.json + transformer.py ← 1 query SAP                                │
│  │   ├── unificacion/config.json + transformer.py  ← 1 query SAP                                │
│  │   ├── series_retenidas_y_en_proceso/config.json ← 1 query SAP                                │
│  │   ├── calidad/config.json                       ← 4 entradas (3 SAP + sincro_date), 1 incremental, 2 atomic │
│  │   │                                              (2026-11-17: BAJA la DIARIA — era redundante   │
│  │   │                                              con "(test)" y su query OUQR tiene             │
│  │   │                                              DocDate=CURRENT_DATE hardcodeado, sin           │
│  │   │                                              [%0]/[%1] → el lookback 2 borraba 2 días y     │
│  │   │                                              reinsertaba solo hoy; tabla huérfana           │
│  │   │                                              *_Diaria dropeada por sync_database_tables).    │
│  │   │                                              Única incremental: "Transferencias de motos x   │
│  │   │                                              serie al almacén 1 (test)" →                    │
│  │   │                                              Transferencias_de_motos_x_serie_al_almacen_1    │
│  │   │                                              (lookback 2, Fecha_Transferencia). Full:        │
│  │   │                                              "Series retenidas y en proceso planta (test     │
│  │   │                                              calidad)" →                                     │
│  │   │                                              Series_retenidas_y_en_proceso_planta            │
│  │   │                                              y "Series todos los almacenes - calidad" →      │
│  │   │                                              Series_todos_los_almacenes_calidad (10.009      │
│  │   │                                              filas: LESA 7.086 filtra U_RUBRO='017'; RUTA6   │
│  │   │                                              2.923 SIN filtro rubro → asimetría SAP;         │
│  │   │                                              MELL/MMSA sin query → [SKIP]). Las 2 tablas de  │
│  │   │                                              Series llevan "atomic_refresh": true (2026-11-   │
│  │   │                                              18: staging __stg + swap atómico, ver Secc. 7)   │
│  │   │                                              y se refrescan cada 30 min con el job           │
│  │   │                                              calidad_series (1800s/prio2/timeout900 desde     │
│  │   │                                              2026-11-18; antes 1 h; antes 1 vez/día).        │
│  │   ├── compras/config.json + transformer.py      ← 3 SAP queries (2026-12-10: + "Entrada de mercadería + Pedido+ Solped" → Entrada_de_mercaderia_Pedido_Solped; las 3 FULL sin params, job compras_inc 10800s)   │
│  │   ├── comex/config.json + transformer.py        ← 4 SAP queries (NUEVO 2026-09-01,          │
│  │   │                                              ampliado 2026-09-30 + "Despachos de         │
│  │   │                                              Importacion"; las de transferencias y       │
│  │   │                                              solicitudes YA estaban en el config):       │
│  │   │                                              • "Consultas de Oferta de Compras - Comex  │
│  │   │                                                (OC)" → ofertas_compras_comex (inc       │
│  │   │                                                lookback 2 DocDate)                       │
│  │   │                                              • "Despachos de Importacion" →             │
│  │   │                                                despachos_de_importacion (inc lookback 2, │
│  │   │                                                date_column "Fecha Contable")            │
│  │   │                                              • "Detalle de Transferencias de Stock" →   │
│  │   │                                                detalle_de_transferencias_de_stock (inc  │
│  │   │                                                lookback 2 DocDate)                       │
│  │   │                                              • "Detalle de Solicitudes de Traslado" →   │
│  │   │                                                detalle_de_solicitudes_de_traslado (inc  │
│  │   │                                                lookback 2 DocDate)                       │
│  │   │                                              + sincro_date; passthrough (ventas)        │
│  │   ├── lys/transformer.py                        ← Transformador local L&Y (placeholder)       │
│  │   └── maestros/config.json                      ← NUEVO 2026-09-30: 13 queries SAP full load  │
│  │                                                  (SIN incremental; use_checkpoint=true sin     │
│  │                                                  lógica) → 13 tablas PG en DB "maestros":      │
│  │                                                  color, condicion_de_articulo, familia,        │
│  │                                                  grupos_de_articulos, marca, modelo,           │
│  │                                                  pais_de_origen, rodado, rubro, subfamilia,    │
│  │                                                  subrubros, talle, unidad_de_negocios          │
│  │   ├── auditoria/config.json + transformer.py    ← 2026-10-08: queries SAP full load      │
│  │                                                  (2026-12-16: 21 queries = 15 A + 6 INV,│
│  │                                                  +2 Aging Socks/Stocks SERIADOS) →      │
│  │                                                  PG + CSV export a Drive (csv_drive_folder│
│  │                                                  global + per-query); pass-through       │
│  │   ├── imrp/config.json                           ← NUEVO 2026-10-30: 1 SQL Server query   │
│  │                                                  "Takt time" (connection "imrp") sobre    │
│  │                                                  dbo.LINEAMODELOTIEMPO + dbo.MODELO +    │
│  │                                                  dbo.SECTORES → tabla takt_time (334     │
│  │                                                  filas; FULL replace, SIN incremental)    │
│  │   ├── gestion_ventas_repuestos/config.json       ← runner export-only JSON (query / drive_folder_id /
│  │   │                                                file_name; NO crea tablas PG; 2026-09-10)
│  │   ├── pendientes_repuestos/config.json           ← runner export-only JSON (query / drive_folder_id /
│  │   │                                                file_name; NO crea tablas PG; 2026-10-08)
│  │   └── asignaciones_repuestos/config.json         ← NUEVO 2026-11-11: runner export-only JSON
│  │                                                    "Qy Asignaciones (OV + Ofertas) - REPUESTOS
│  │                                                    (json)" (renombrada 2026-11-24; antes "-  REPUESTOS")
│  │                                                    → Shared Drive "Repuestos"; SIN table_name/PG
│  │                                                                                                │
│  ├── conf/                                          ← Credenciales y variables de entorno        │
│  │   ├── sap.env                                   ← SAP HANA (address, port, user, password)    │
│  │   ├── postgre.env                               ← PostgreSQL (address, port, user, password)  │
│  │   ├── gsheets.json                              ← Config Google Sheets (IDs de hojas)         │
│  │   ├── credentials.json                          ← OAuth2 credentials (access + refresh token) │
│  │   ├── service_account.json                      ← Service Account para Google APIs            │
│  │   ├── siomaa.env                                ← API Siomaa (user, password)                 │
│  │   ├── depc.env                                  ← API DEPC (X-API-KEY): DEPC_API_KEY (Motomel) + DEPC_MAGNY_API_KEY (Magny, 2026-08-31) │
│  │   ├── sqlserver.env                             ← SQL Server default (address, user, password) — transportes (contables ya NO usa SQL Server desde 2026-10-30) │
│  │   ├── imrp.env                                  ← SQL Server IMRP (imrp-mssql.lesa.ba:1433, base Motomel; credenciales en conf/imrp.env, permisos 600, NO versionado; 2026-10-30) │
│  │   ├── wms.env                                   ← SQL Server WMS (172.26.3.9:1433, base SYNC_PROD, usuario MotoReadOnly; permisos 600, NO versionado;                                   │
│  │   │                                              2026-12-17; usada por transportes → MovimientosPickingWMS sobre VKM_PROD.dbo.LOMOV)                                                    │
│  │   ├── cifs.env                                  ← CIFS/SMB (CIFS_USER, CIFS_PASSWORD)         │
│  │   ├── metabase.env                              ← Metabase: URLs no secretas + credenciales de migración (MB_SRC_*/MB_DST_*); METABASE_URL/USER/PASSWORD (scripts); ya no hay secretos en el código (2026-08-06) │
│  │   ├── ad.env                                    ← LDAP Active Directory (2026-11-03): AD_SERVERS, AD_PORT, AD_USE_SSL, AD_START_TLS, AD_BASE_DN, AD_BIND_DN, AD_BIND_PASSWORD, AD_PAGE_SIZE, AD_TIMEOUT (permisos 600, NO versionado) │
│  │   └── activity_user.env                         ← PostgreSQL EXTERNO activity-user (2026-11-03): PG_ACT_ADDRESS, PG_ACT_PORT, PG_ACT_DATABASE, PG_ACT_USER, PG_ACT_PASSWORD (permisos 600, NO versionado) │
│  │                                                                                                │
│  ├── .locks/                                        ← Archivos de lock (PID + timestamp)          │
│  │   ├── etl_scheduler.lock                        ← Lock del scheduler (PID vivo → bloquear siempre; sin expiración por edad)         │
│  │   ├── etl_sap.lock                              ← Lock pipeline SAP (PID vivo → bloquear siempre)           │
│  │   ├── etl_siomal.lock                           ← Lock pipeline Siomaa                        │
│  │   ├── etl_sheets.lock                           ← Lock pipeline Sheets                        │
│  │   ├── etl_depc.lock                             ← Lock pipeline DEPC                          │
│  │   ├── etl_sqlserver.lock                        ← Lock pipeline SQL Server                    │
│  │   ├── etl_sqlite.lock                           ← Lock pipeline SQLite                        │
│  │   ├── etl_incremental.lock                      ← Lock modo incremental                       │
│  │   ├── etl_sap_incremental.lock                  ← Lock SAP incremental                        │
│  │   ├── etl_crediticios.lock                      ← Lock crediticios                            │
│  │   ├── etl_transporteplanta.lock                 ← Lock transporteplanta                        │
│  │   ├── etl_gestioncompras.lock                   ← Lock gestioncompras                          │
│  │   ├── etl_asignaciones.lock                     ← Lock asignaciones
│  │   ├── etl_biciscargapedidos.lock                ← Lock biciscargapedidos (agregado 2026-07-31)
│  │   ├── etl_cifs.lock                             ← Lock pipeline cifs (javi)                            │
│  │   ├── etl_auditoria.lock                        ← Lock auditoría (2026-10-08)                           │
│  │   ├── etl_imrp.lock                             ← Lock tablero imrp (2026-10-30)                         │
│  │   ├── etl_carros.lock                           ← Lock tablero carros (2026-10-30)                       │
│  │   ├── etl_contables.lock                        ← Lock tablero contables (2026-10-30)                    │
│  │   ├── etl_transportes.lock                      ← Lock tablero transportes (2026-10-30)                  │
│  │   ├── etl_calidad.lock                          ← Lock tablero calidad (2026-10-30; compartido por      │
│  │   │                                                calidad_inc, calidad_full y calidad_series)        │
│  │   ├── etl_asignaciones_repuestos.lock            ← Lock del runner asignaciones_repuestos (2026-11-11;  │
│  │   │                                                expira por edad > 15 min; NO usa etl_sap.lock)      │
│  │   ├── etl_ad_activity.lock                      ← Lock del backfill AD one-shot (2026-11-03; O_EXCL +  │
│  │   │                                                PID, fuera de LOCK_MAP y del scheduler)             │
│  │   └── scheduler_state.json                      ← Timestamps de última ejecución              │
│  │                                                                                                │
│  ├── cron_scheduler.log                            ← Log del scheduler (sin duplicar: log() escribe 1 vez por f.write; print solo si stdout es TTY)                           │
│  ├── cron_sap.log                                  ← Log de SAP full                             │
│  ├── cron_inc.log                                  ← Log de contables incremental                │
│  ├── cron_sheets.log                               ← Log de Google Sheets                        │
│  ├── cron_crediticios.log                          ← Log de crediticios                            │
│  ├── cron_transporteplanta.log                     ← Log de transporteplanta                       │
│  ├── cron_gestioncompras.log                       ← gestioncompras: sheets DATOS_METABASE        │
│  │                                                  (3 pestañas desde 2026-11-12) + JSON          │
│  │                                                  DATOS_METABASE.json (2 queries combinadas,     │
│  │                                                  campo "Query") + JSON SEPARADO                  │
│  │                                                  Entrada_de_mercaderia_Pedido_Solped.json        │
│  ├── cron_bicicletas_datos.log                     ← Log de bicicletas_datos (export-only 10        │
│  │                                                  querygsheet_sap → pestañas del Sheet             │
│  │                                                  "Bicicletas-Control Carga de Pedidos", 2026-11-27)│
│  ├── cron_asignaciones.log                         ← Log de asignaciones                           │
│  ├── cron_carros.log                               ← Log de carros (DEPC)                        │
│  ├── cron_contables_depc.log                       ← Log de contables_depc (DEPC Pedidos)        │
│  ├── cron_contables_gastosfijos.log                ← Log de contables_gastosfijos (SAP incremental "Gastos Fijos", 2026-10-08)│
│  ├── cron_contables_precios.log                    ← Log de contables_precios (SAP full "Lista de precios" — 2 queries, 2026-10-30)│
│  ├── cron_contables_tiposcambio.log                ← Log de contables_tiposcambio (SAP full "Tipos de cambio" — solo LESA, 2026-10-30)│
│  ├── cron_contables_balance.log                    ← Log de contables_balance (SAP full "Balance Provisional" — 4 empresas, 2026-11-02)│
│  ├── cron_contables_aging.log                      ← Log de contables_aging (SAP full "Aging" — aging_clientes + aging_proveedores, 4 empresas, 2026-11-05)│
│  ├── cron_contables_planeamiento.log               ← Log de contables_planeamiento (SAP full "Modelo y Codigo Planeamiento" — solo LESA, 2.139 filas, 2026-12-04)│
│  ├── cron_contables_control_fletes.log             ← Log de contables_control_fletes (SAP full "Motos_Control Fletes" — LESA+RUTA6, 3.638 filas, 2026-12-04)│
│  ├── cron_contables_stock_lotes.log                ← Log de contables_stock_lotes (SAP full "Stock por LOTES / SERIES" — LESA+RUTA6, 12.805 filas, 2026-12-04)│
│  ├── cron_contables_pendientes_lg.log              ← Log de contables_pendientes_lg (SAP full "Pendientes de entrega LG" — 4 empresas, 11.053 filas, 2026-12-04)│
│  ├── cron_contables_conciliaciones_extractos.log   ← Log de contables_conciliaciones_extractos (SAP full "…No Conciliados Extractos" — 4 empresas, 29.912 filas, 2026-12-07)│
│  ├── cron_contables_conciliaciones_mayores.log     ← Log de contables_conciliaciones_mayores (SAP full "…No Conciliados Mayores Contables" — 4 empresas, 127.815 filas, 2026-12-07)│
│  ├── cron_contables_iva_compras.log                ← Log COMPARTIDO por contables_iva_compras_06/_12/_15 (SAP full "Iva compras LG" — 4 empresas, 98.038 filas, atomic_refresh, 2026-12-07)│
│  ├── cron_control_stock.log                        ← Log de control_stock (SAP full "Stock x almacén motos" — solo LESA/RUTA6, 2026-11-05; antes "Almacenes de Tránsito: control de stock")│
│  ├── cron_ameller.log                              ← Log de ameller (SAP full 5 queries desde 2026-11-27; 4 queries desde 2026-11-05)│
│  │                                                  COMPARTIDO desde 2026-11-26 con `programa_produccion`│
│  │                                                  (main.py ameller sqlserver → SQL Server IMRP, 600s/prio2; lock propio│
│  │                                                  etl_programa_produccion.lock desde 2026-11-27)│
│  ├── cron_dario_gomez.log                          ← Log COMPARTIDO por 5 jobs: dario_gomez (diario 02-06: 6 SAP full LESA/RUTA6 + copia full Siomaa; 2026-11-24) y los 4 parciales dario_gomez_pendientes / _asignaciones / _ventas / _facturacion (cada 4 h, 14400s/prio3/timeout 900, 24/7; 2026-12-18) │
│  ├── cron_siomal.log                               ← Log de Siomaa full (ventana 00-06)          │
│  ├── cron_siomaa.log                               ← Log de contables_siomaa                      │
│  ├── cron_stockmotos.log                           ← Log de stockmotos (runner)                   │
│  ├── cron_asignaciones_magny.log                   ← Log de asignaciones_magny (runner)           │
│  ├── cron_gestion_ventas_repuestos.log             ← Log de gestion_ventas_repuestos (runner multi-empresa, CompanyDB real; CIERRE 2026-09-15) │
│  ├── cron_pendientes_repuestos.log                 ← Log de pendientes_repuestos (runner export-only JSON "Pendientes Repuestos - OV+OFV+REM", query renombrada 2026-11-04; 2026-10-08) │
│  ├── cron_asignaciones_repuestos.log               ← Log de asignaciones_repuestos (runner export-only JSON "Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)" desde 2026-11-24, antes "-  REPUESTOS"; LESA/RUTA6/MMSA; 2026-11-11) │
│  ├── cron_pendientes_entrega_motos_jt.log          ← Log de pendientes_entrega_motos_jt (runner export-only JSON, 2026-09-28) │
│  ├── cron_ventas.log, cron_transportes.log, cron_transportes_sqlserver.log, cron_transportes_sqlite.log, cron_vendedores.log, cron_unificacion.log, │
│  ├── cron_calidad.log                              ← Log COMPARTIDO por calidad_inc (incremental 1h), calidad_full (full diario, 2026-10-30) y calidad_series (full de las 2 tablas de Series cada 30 min desde 2026-11-18, antes 1h, 2026-11-17); el watcher de calidad monitorea este único archivo. NO existe cron_calidad_full.log │
│  ├── cron_series.log, cron_repuestos.log, cron_compras.log, cron_bicicletas.log, cron_lys.log,          │
│  ├── cron_tiers.log, cron_vinnes.log, cron_siomaavs.log, cron_javi.log (4 marcas)   │
│  ├── cron_comex.log                               ← Log de comex_inc (SAP incremental, 2026-09-01)     │
│  ├── cron_maestros.log                            ← Log de maestros (SAP full 13 queries, 2026-09-30)  │
│  ├── cron_auditoria.log                           ← Log de auditoría (SAP 21 queries + CSV export, 2026-12-16) │
│  ├── cron_imrp.log                                ← Log de imrp (SQL Server IMRP "Takt time", full replace, 2026-10-30; rotado en logrotate.conf) │
│  │                                                                                                │
│  │  ⚠ BACKFILL AD (2026-11-03): `scripts/ad_activity_backfill.py` NO escribe `cron_*.log`;        │
│  │    imprime su progreso a stdout (lib/etl_logger). Por eso no aplica logrotate ni watcher.      │
│  │                                                                                                │
│  │  ⚠ ROTACIÓN DE LOGS (2026-09-21):                                                              │
│  │  - Auditoría: /etc/logrotate.d/etl (el que realmente rota) tenía SOLO 3 bloques (cron_sap,     │
│  │    cron_sheets, cron_siomal); el logrotate.conf del repo (28 bloques) NUNCA estaba instalado   │
│  │    → 31 logs crecieron sin límite 2 meses (cron_inc.log 56 MB, cron_scheduler.log 13 MB,       │
│  │    monitor/watcher_inc.log 41 MB).                                                             │
│  │  - 6 logs NO estaban registrados y se AGREGARON: cron_siomaa.log, cron_asignaciones_magny.log, │
│  │    cron_gestion_ventas_repuestos.log, cron_transportes_sqlserver.log, cron_transportes_sqlite. │
│  │    log, cron_contables_depc.log. Cobertura actual: 37 de 46 cron_*.log + 3 globs monitor.     │
│  │    ⚠ (2026-09-30) cron_maestros.log NUEVO (35º cron_*.log): falta agregar su bloque a          │
│  │    logrotate.conf (pendiente; mismo patrón que comex en su momento).                           │
│  │    ⚠ (2026-10-08) cron_contables_gastosfijos.log NUEVO (36º cron_*.log): falta agregar su      │
│  │    bloque a logrotate.conf (pendiente).                                                        │
│  │    ⚠ (2026-10-08) cron_auditoria.log NUEVO (37º cron_*.log): falta agregar su bloque a          │
│  │    ⚠ (2026-10-08) cron_pendientes_repuestos.log NUEVO (38º cron_*.log): falta agregar su       │
│  │    bloque a /etc/logrotate.d/etl (pendiente; el agente no tiene permisos). code-guardian       │
│  │    también flaggeó que cron_pendientes_entrega_motos_jt.log sigue sin rotación (opcional).     │
│  │    ⚠ (2026-10-30) cron_contables_precios.log NUEVO (39º cron_*.log): falta agregar su bloque   │
│  │    a logrotate.conf (pendiente; mismo patrón que los anteriores).                              │
│  │    ⚠ (2026-10-30) cron_contables_tiposcambio.log NUEVO (40º cron_*.log): falta agregar su      │
│  │    bloque a logrotate.conf (pendiente; mismo patrón que los anteriores).                       │
│  │    ⚠ (2026-11-02) cron_contables_balance.log NUEVO (41º cron_*.log): falta agregar su          │
│  │    bloque a logrotate.conf (pendiente; mismo patrón que los anteriores).                       │
│  │    ⚠ (2026-11-05) cron_contables_aging.log NUEVO (42º cron_*.log): falta agregar su bloque     │
│  │    a logrotate.conf (pendiente; mismo patrón que los anteriores).                               │
│  │    ⚠ (2026-10-27) cron_ventas_pendientes.log y cron_ventas_facturacion.log EXISTEN y NO         │
│  │    tienen bloque en logrotate.conf (pendiente).                                                 │
│  │    ✔ (2026-10-31) baja del tablero finanzas: se eliminó cron_finanzas.log y su bloque de       │
│  │    logrotate → quedaban 39 patrones = 36 cron_*.log + 3 globs monitor (hoy 43 = 40+3; ver 2026-11-24).│
│  │    ✔ (2026-10-30) cron_imrp.log NUEVO: su bloque logrotate YA fue agregado (logrotate.conf:283-289) │
│  │    ✔ (2026-11-04) cron_control_stock.log NUEVO: su bloque logrotate YA existe (logrotate.conf:163). │
│  │    ✔ (2026-11-05) cron_ameller.log NUEVO: su bloque logrotate YA existe (logrotate.conf:171;      │
│  │    daily, rotate 7, compress, missingok, notifempty).                                            │
│  │    ✔ (2026-11-11) cron_asignaciones_repuestos.log NUEVO: su bloque logrotate YA existe            │
│  │    (logrotate.conf:267; daily, rotate 7, compress, missingok, notifempty) → el repo pasa a        │
│  │    40 patrones (37 cron_*.log + 3 globs monitor).                                                │
│  │    ✔ (2026-11-24) cron_dario_gomez.log NUEVO: su bloque logrotate YA existe (logrotate.conf:179;   │
│  │    daily, rotate 7, compress, missingok, notifempty) → el repo queda en 43 patrones               │
│  │    (40 cron_*.log + 3 globs monitor). El log todavía no existe: se crea en la 1ª corrida 02-06.    │
│  │    ✔ (2026-12-18) cron_dario_gomez.log ahora lo escriben 5 jobs (el diario + 4 parciales cada      │
│  │    4 h); sin log nuevo ni cambios en logrotate (sigue en logrotate.conf:179).                      │
│  │    ✔ (2026-11-27) cron_bicicletas_datos.log NUEVO: su bloque logrotate YA existe                  │
│  │    (logrotate.conf:147; daily, rotate 7, compress, missingok, notifempty) → el repo queda en 44   │
│  │    patrones (41 cron_*.log + 3 globs monitor). El log ya existe (corrida real 2026-11-27).          │
│  │  - Fix bug: create EXPLÍCITO `create 0664 aplicaciones aplicaciones` (el global sin args no    │
│  │    regeneraba los activos tras rotar → quedaban solo .gz). Se recrearon los 34 activos y se    │
│  │    truncaron a los últimos 7 días (mismo inodo, sin romper watchers/scheduler).                 │
│  │  - ⚠ PENDIENTE monitor: watchers referencian logs inexistentes: --fuente depc → cron_depc.log, │
│  │    --fuente sqlserver → cron_sqlserver.log, --fuente sqlite → cron_sqlite.log (los reales son   │
│  │    cron_carros.log, cron_transportes_sqlserver.log, cron_transportes_sqlite.log). No se tocó.  │
│  │  - watcher_*.log (monitor y monitor/backend) NO tienen timestamp por línea → no se recortaron  │
│  │    a 7 días, pero ya entran en la rotación diaria.                                              │
│  │                                                                                                │
│  ├── cache/excel/                                   ← Cache de archivos Excel descargados        │
│  │                                                                                                │
│  ├── exports/drive/                                 ← Fallback local de exportaciones Drive       │
│  │                                                                                                │
│  ├── docs/                                          ← Documentación del sistema                   │
│  │   ├── AGENTS.md                                 ← Guía técnica para agentes de IA; Regla de Oro │
│  │   │                                                7 (2026-08-14): versionado Git en Gitea con   │
│  │   │                                                aprobación humana (no commit/push sin OK)    │
│  │   ├── entendimiento.md                          ← Guía de entendimiento del sistema           │
│  │   ├── diagramas.md                              ← Diagramas de flujo del sistema              │
│  │   ├── pipeline-orquestador.md                   ← Doc del orquestador                         │
│  │   ├── pipeline-scheduler.md                     ← Doc del scheduler                           │
│  │   ├── pipeline-sap_core.md                      ← Doc del pipeline SAP                        │
│  │   ├── pipeline-siomaa.md                        ← Doc del pipeline Siomaa                     │
│  │   ├── pipeline-sheets.md                        ← Doc del pipeline Sheets                     │
│  │   ├── pipeline-depc.md                          ← Doc del pipeline DEPC                       │
│  │   ├── pipeline-sqlserver.md                     ← Doc del pipeline SQL Server                 │
│  │   ├── pipeline-sqlite.md                        ← Doc del pipeline SQLite                     │
│  │   ├── pipeline-transformer.md                   ← Doc de la transformación                    │
│  │   ├── pipeline-pg_core.md                       ← Doc de la carga PostgreSQL                  │
│  │   ├── pipeline-monitor.md                       ← Doc del sistema de monitoreo                │
│  │   ├── flujo-patentamientos-siomaa.md            ← Doc flujo patentamientos Siomaa             │
│  │   ├── tablero-imrp.md                           ← Doc del tablero imrp (SQL Server IMRP, 2026-10-30) │
│  │   └── tablero-*.md                              ← Docs individuales de cada tablero           │
│  │                                                                                                │
│  ├── monitor/                                       ← Sistema de monitoreo en tiempo real         │
│  │   ├── .env                                      ← Variables de entorno del monitor (MB_DB_CONNECTION_URI para metabase_sync; sin fallback hardcodeado desde 2026-08-06) │
│  │   ├── requirements.txt                          ← Dependencias del monitor                     │
│  │   ├── database.py                               ← Modelo SQLite (sync_run, tablero_run, ...)  │
│  │   ├── log_watcher.py                            ← Watcher de logs (parser)                     │
│  │   ├── run_watcher.py                            ← CLI para ejecutar watchers                  │
│  │   ├── watchers/                                  ← Watchers específicos por fuente             │
│  │   │   ├── __init__.py                           ← Registro de watchers                        │
│  │   │   ├── base.py                               ← Clase BaseWatcher (patrones comunes)        │
│  │   │   ├── sap.py                                ← Watcher SAP                                 │
│  │   │   ├── sheets.py                             ← Watcher Sheets                              │
│  │   │   ├── comex.py                              ← ComexWatcher (hereda _NuevoSapBase, FUENTE   │
│  │   │   │                                            "comex", label "COMEX"; 2026-09-01)          │
│  │   │   └── maestros.py                           ← MaestrosWatcher (hereda _NuevoSapBase,       │
│  │   │                                                FUENTE "maestros", label "MAESTROS";        │
│  │   │                                                2026-09-30 → cron_maestros.log)             │
│  │   │   └── imrp.py                                ← IMRPWatcher (subclase SQLServerWatcher,      │
│  │   │                                                FUENTE "imrp", label "IMRP", nodo SQL Server│
│  │   │                                                renombrado a IMRP; 2026-10-30 → cron_imrp.log)│
│  │   │   └── bicicletas_datos.py                   ← BicicletasDatosWatcher(GsheetExportBaseWatcher,│
│  │   │                                                FUENTE "bicicletas_datos", label "BICICLETAS  │
│  │   │                                                DATOS"; 2026-11-27 → cron_bicicletas_datos.log)│
│  │   │   ⚠ __init__.py → WATCHERS registra 36 watchers; start_watchers.bat arranca 36 (2026-11-27: + bicicletas_datos; 2026-11-24: + dario_gomez; 2026-11-05│
│  │   │     + ameller; 2026-11-04: 32→33 con control_stock; 2026-10-31: 33→32 al dar de baja      │
│  │   │     finanzas/finanzas_sheets; imrp sigue registrado)                                       │
│  │   └── backend/                                   ← Backend FastAPI + WebSocket                 │
│  │       ├── main.py                               ← FastAPI (puerto 8002 desde 2026-09-18; webhooks, WS) │
│  │       └── watchers/                             ← Watchers backend (segunda implementación)   │
│  │           ├── __init__.py                                                                      │
│  │           ├── base.py                           ← BaseWatcher backend                         │
│  │           ├── sap.py, sheets.py, depc.py, ...    ← Watchers específicos                        │
│  │                                                                                                │
│  └── scripts/                                       ← Scripts de diagnóstico y mantenimiento     │
│      ├── analyze_incremental.py                    ← Analiza cobertura incremental               │
│      ├── apply_incremental.py                      ← Aplica config incremental                   │
│      ├── check_all_schemas.py                      ← Verifica schemas SAP                        │
│      ├── diagnose_*.py                             ← Múltiples scripts de diagnóstico             │
│      ├── fix_table_names.py                        ← Corrige nombres de tablas                   │
│      ├── migrate_*.py                              ← Scripts de migración de datos               │
│      ├── test_depc_api.py                          ← Test de API DEPC                            │
│      ├── ad_activity_backfill.py                    ← Backfill AD one-shot (2026-11-03): LDAP→PG    │
│      │                                                 activity-user; locks propios; NO cron_*.log  │
│      └── queries/                                  ← Queries SQL de diagnóstico                  │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. DIAGRAMA DEL FLUJO DE DATOS (Data Flow)

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              FLUJO DE DATOS: ORIGEN → DESTINO                                      │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌─────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐          │
│  │   SAP HANA   │    │  Google Sheets   │    │   Siomaa API     │    │   DEPC API       │          │
│  │  (4 empresas)│    │  (Drive + API)   │    │  (Patentamientos)│  │  (Motomel+Magny) │          │
│  └──────┬───────┘    └────────┬─────────┘    └────────┬─────────┘    └────────┬──────────┘        │
│         │                    │                        │                      │                    │
│         ▼                    ▼                        ▼                      ▼                    │
│  ┌──────────────┐    ┌──────────────┐        ┌──────────────┐        ┌──────────────┐            │
│  │ Query Manager│    │ gspread API  │        │  REST API    │        │  X-API-KEY   │            │
│  │ OUQR / OWTR  │    │ OAuth2 / SA  │        │  aiohttp/rets│        │  requests    │            │
│  └──────┬───────┘    └────────┬──────┘        └────────┬──────┘        └────────┬──────┘          │
│         │                    │                        │                      │                    │
│         ▼                    ▼                        ▼                      ▼                    │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                               CAPA DE TRANSFORMACIÓN                                        │   │
│  │  ┌──────────────────────────────────────────────────────────────────────────────────────┐  │   │
│  │  │  1. Transformación Global (lib/transformer.py):                                       │  │   │
│  │  │     ├─▶ Convierte columnas fecha a YYYY-MM-DD                                         │  │   │
│  │  │     └─▶ Agrega columna "CompanyDB" con nombre de empresa (solo SAP)                   │  │   │
│  │  │                                                                                        │  │   │
│  │  │  2. Transformación Local (tableros/<nombre>/transformer.py):                          │  │   │
│  │  │     ├─▶ tiers: clasifica motos en 5 Tiers según cilindrada y marca                     │  │   │
│  │  │     └─▶ Otros: placeholders (devuelven df sin modificar). ⚠ se carga el MÓDULO con    │  │   │
│  │  │          load_local_transformer_module y se usa `transform`, NO `transform_local` —      │  │   │
│  │  │          crediticios define transform_local → no se aplica; gestioncompras = no-op.      │  │   │
│  │  │          (2026-11-24) biciscargapedidos: transform() normaliza FECHA DE LA OFERTA y el   │  │   │
│  │  │          módulo expone post_export_sheets() (hook opcional post-upload, ver Secc. 3.1). │  │   │
│  │  └──────────────────────────────────────────────────────────────────────────────────────┘  │   │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘   │
│         │                    │                        │                      │                    │
│         └────────────────────┼────────────────────────┼──────────────────────┘                    │
│                              │                        │                                           │
│                              ▼                        ▼                                           │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                         CAPA DE CARGA (PostgreSQL)                                          │   │
│  │                                                                                             │   │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │   │
│  │  │  psql_insert_copy() → COPY table FROM STDIN WITH CSV                                 │   │   │
│  │  │  ├─▶ Crea StringIO buffer                                                             │   │   │
│  │  │  ├─▶ Escribe filas como CSV                                                            │   │   │
│  │  │  └─▶ COPY FROM STDIN (10-50x más rápido que INSERT)                                   │   │   │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘   │   │
│  │                                                                                             │   │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │   │
│  │  │  sync_database_tables() → Limpieza de esquema                                        │   │   │
│  │  │  └─▶ DROP TABLE IF EXISTS CASCADE para tablas que ya no están en config             │   │   │
│  │  │  └─▶ ADEMÁS DROP TYPE IF EXISTS CASCADE (tipos/fantomas) — verificado en etl_pg.py   │   │   │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘   │   │
│  │                                                                                             │   │
│  │  ╔═══════════════════════════════════════════════════════════════════════════════════════╗ │   │
│  │  ║  NOTA FECHAS (2026-08-03): fix_date_columns_in_db() existe en lib/transformer.py pero  ║ │   │
│  │  ║  NO se llama desde ningún pipeline → muchas columnas de fecha quedan en TEXT en         ║ │   │
│  │  ║  PostgreSQL (no se convierten a DATE automáticamente). Deuda técnica pendiente.         ║ │   │
│  │  ╚═══════════════════════════════════════════════════════════════════════════════════════╝ │   │
│  │                                                                                             │   │
│  │  Cada tabla se carga dentro de su propia transacción: with engine.begin() as conn:         │   │
│  │  ├─▶ Si falla → ROLLBACK automático                                                        │   │   │
│  │  └─▶ Si éxito → COMMIT automático                                                          │   │   │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘   │
│                              │                                                                   │
│                              ▼                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                         BASES DE DATOS POSTGRESQL                                          │   │
│  │                                                                                             │   │
│  │  21+ bases de datos, una por tablero (2026-09-01: + comex; 2026-09-30: + maestros con       │   │
│  │  13 tablas de datos maestros SAP; comex con 4 queries SAP —                                │   │
│  │  ofertas/despachos/transferencias/solicitudes):                                             │   │
│  │  (2026-10-31: la DB finanzas quedó HUÉRFANA al darse de baja el tablero; el ETL ya no la usa)│   │
│  │  ┌────────────┬────────────┬────────────┬────────────┬────────────┬────────────┐           │   │
│  │  │  ventas    │  imrp      │ contables  │ transportes│ crediticios│ vendedores │           │   │
│  │  ├────────────┼────────────┼────────────┼────────────┼────────────┼────────────┤           │   │
│  │  │  bicicletas│  tiers     │  lys       │  vinnes    │  carros    │  repuestos │           │   │
│  │  ├────────────┼────────────┼────────────┼────────────┼────────────┼────────────┤           │   │
│  │  │  siomaa    │  siomaavs  │asignaciones│ unificacion│ series_ret │  calidad   │           │   │
│  │  └────────────┴────────────┴────────────┴────────────┴────────────┴────────────┤           │   │
│  │                                                                  │  compras   │           │   │
│  │                                                                  │  comex     │           │   │
│  │                                                                  │  maestros  │           │   │
│  │                                                                  └────────────┘           │   │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘   │
│                              │                                                                   │
│                              ▼                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                           METABASE (Dashboards de Negocio)                                  │   │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

> **NOTA (2026-11-03) — RAMA AD (one-shot, FUERA del flujo principal):** Active Directory (LDAPS 636,
> DCs dc1/dc2/dc3/dc6) → `lib/ad_conn.py` → `lib/etl_ad_activity.py` → PostgreSQL **EXTERNO** DB
> `activity-user` (docker-dev.lesa.ba:5432), tablas `ad_extract_run`, `ad_users_oct2026`,
> `ad_computers_oct2026` y la consolidada `ad_actividad_oct2026`. Esta rama NO pasa por
> `lib/transformer.py` (no agrega `CompanyDB` ni
> normaliza al formato YYYY-MM-DD), NO usa `sync_database_tables()` de `lib/etl_pg.py` (hace su
> propio DROP+DDL) y NO la cubre `main_validador.py`; sí reutiliza `psql_insert_copy()` para el
> COPY FROM STDIN. El detalle del pipeline y sus límites está en la Sección 3.11.

> **NOTA (2026-11-24, actualizada 2026-12-18) — DB `dario_gomez`:** tablero híbrido SAP + Siomaa (6 queries SAP que
> existen solo en LESA/RUTA6 + copia full de `siomaa.patentamientos` en modo tabla derivada) → escribe
> **7 tablas** en la DB `dario_gomez`. **Sí está agendado**: job `dario_gomez` en `scheduler.py`, diario,
> ventana 02:00-06:00, timeout 900 → `cron_dario_gomez.log`, lock `etl_dario_gomez.lock`. **Desde 2026-12-18**
> hay además **4 jobs parciales cada 4 h** (`dario_gomez_pendientes` / `_asignaciones` / `_ventas` /
> `_facturacion`, 14400s/prio3/timeout 900/24-7, mismo log y lock) que refrescan por query las 4 tablas de
> esta DB consumidas por la API key Metabase "Dario_Gomez" (tablas 1105/1106/1114/1115): el ciclo de esas
> 4 tablas ya no es "1 full/día" sino **full parcial cada ~4 h** (cadencia efectiva según saturación del
> scheduler y lock compartido). No figura en el recuadro de bases de arriba solo por espacio/orden
> histórico del diagrama. Detalle en Secciones 3.13, 4, 7, 8 y 9.

---

## 7. DIAGRAMA DEL CICLO INCREMENTAL vs FULL

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                     COMPARATIVA: MODO FULL vs MODO INCREMENTAL                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  MODO FULL (default)                                                                        │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  1. DROP TABLE IF EXISTS "tabla" CASCADE                                              │  │    │
│  │  │  2. CREATE TABLE vacía (con columnas de todas las empresas)                           │  │    │
│  │  │  3. BEGIN TRANSACTION                                                                  │  │    │
│  │  │  4.   Por cada empresa: fetch datos SAP en chunks de 5000                              │  │    │
│  │  │  5.   INSERT append (COPY FROM STDIN)                                                  │  │    │
│  │  │  6. COMMIT                                                                             │  │    │
│  │  │  7. ANALYZE + CREATE INDEX IF NOT EXISTS (CompanyDB, fecha) [2026-12-09]              │  │    │
│  │  │                                                                                         │  │    │
│  │  │  Resultado: Tabla completa con todos los datos históricos                               │  │    │
│  │  │  Duración: ~14 min para todas las queries SAP                                           │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  MODO FULL + atomic_refresh (por-query o config; DEFAULT TRUE desde 2026-12-09,           │    │
│  │  opt-out explícito "atomic_refresh": false)                                               │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  ⚠ NO aplica al incremental (se ignora) ni al full sin el flag (sigue DROP+CREATE)   │  │    │
│  │  │  1. staging = "<table_name[:58]>__stg"  (clamp: límite 63 chars de Postgres)         │  │    │
│  │  │  2. CREATE staging vacía con to_sql(replace) → la tabla FINAL sigue visible          │  │    │
│  │  │  3. BEGIN TRANSACTION                                                                │  │    │
│  │  │  4.   Por cada empresa: fetch SAP en chunks y COPY append a la STAGING               │  │    │
│  │  │  5. COMMIT                                                                           │  │    │
│  │  │  6. SWAP ATÓMICO en UNA transacción:                                                 │  │    │
│  │  │       DROP TABLE IF EXISTS "<final>" CASCADE                                         │  │    │
│  │  │       DROP TYPE IF EXISTS "<final>" CASCADE                                          │  │    │
│  │  │       ALTER TABLE "<stg>" RENAME TO "<final>"                                        │  │    │
│  │  │                                                                                       │  │    │
│  │  │  Resultado: tabla completa nueva sin ventana de tabla ausente/vacía (Metabase lee     │  │    │
│  │  │  el snapshot viejo hasta el rename). Guard de 0 filas: si no hubo datos Y la final    │  │    │
│  │  │  ya existe → DROP de la staging y se CONSERVA el último snapshot bueno. Si falla la   │  │    │
│  │  │  carga → DROP de la staging y re-raise (la final queda intacta).                      │  │    │
│  │  │  Detalle: lib/etl_sap.py::process_sap_tablero; ver Secc. 3.1 y 8.                     │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  MODO INCREMENTAL (python main.py <tablero> sap incremental)                               │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │    │
│  │  │  1. ¿Tabla existe? → SÍ: la preserva (append)                                        │  │    │
│  │  │                     NO: CREATE TABLE vacía (riesgo: tabla visible sin datos)          │  │    │
│  │  │  2. BEGIN TRANSACTION                                                                  │  │    │
│  │  │  3.   DELETE FROM tabla WHERE date_column BETWEEN start AND end  [DEDUP]               │  │    │
│  │  │  4.   Por cada empresa: fetch SAP con filtro de fechas [%0]=start, [%1]=end           │  │    │
│  │  │  5.   INSERT append (COPY FROM STDIN)                                                  │  │    │
│  │  │  6. COMMIT                                                                             │  │    │
│  │  │  7. ANALYZE + índice (CompanyDB, date_column) si no existe [2026-12-09]               │  │    │
│  │  │                                                                                         │  │    │
│  │  │  ⚠ Si SAP falla en cualquier empresa (conexión/timeout/SQL), execute_query_to_df_chunks │  │    │
│  │  │  levanta SapQueryError → rollback del DELETE (los datos viejos quedan) → error[] → exit1│  │    │
│  │  │  (2026-12-09; antes el error se imprimía y el generador terminaba como "sin datos",     │  │    │
│  │  │  commiteando un rango borrado sin recarga).                                             │  │    │
│  │  │                                                                                         │  │    │
│  │  │  Condiciones para que una query se ejecute en incremental:                              │  │    │
│  │  │  ├─▶ Debe estar en modo incremental (flag)                                              │  │    │
│  │  │  ├─▶ Debe ser un dict (no string simple)                                                │  │    │
│  │  │  └─▶ Debe tener clave "incremental" en config.json                                     │  │    │
│  │  │                                                                                         │  │    │
│  │  │  Configuración necesaria en config.json:                                                │  │    │
│  │  │    {                                                                                    │  │    │
│  │  │      "query": "INFORME DE VENTAS",                                                      │  │    │
│  │  │      "table_name": "informe_de_ventas",                                                 │  │    │
│  │  │      "incremental": {                                                                    │  │    │
│  │  │        "lookback_days": 2,                                                               │  │    │
│  │  │        "date_column": "DocDate"                                                          │  │    │
│  │  │      }                                                                                   │  │    │
│  │  │    }                                                                                     │  │    │
│  │  │                                                                                         │  │    │
│  │  │  Resultado: Solo se actualizan los últimos N días                                        │  │    │
│  │  │  Duración: ~27s para contables_inc (vs varios minutos en full)                         │  │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘  │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════════╗ │
│  ║  REGLA CRÍTICA (2026-08-13): date_column del incremental DEBE coincidir con la columna de     ║ │
│  ║  fechas que filtra la query SAP ([%0]/[%1]). El dedup (DELETE WHERE date_column BETWEEN) usa  ║ │
│  ║  date_column literalmente; si difiere del filtro de la query:                                  ║ │
│  ║  ├─▶ date_column con ventana MÁS ESTRECHA → filas nuevas fuera del rango del DELETE →          ║ │
│  ║  │     DUPLICADOS en PG (copias extra).                                                        ║ │
│  ║  └─▶ date_column con ventana MÁS AMPLIA → el DELETE borra filas que la query NO re-trae →      ║ │
│  ║        FILAS PERDIDAS.                                                                         ║ │
│  ║  CASO REAL corregido: contables "Trazabilidad Entregas / FC - Motos"                          ║ │
│  ║  (TrazabilidadEntregasFCMotos, incremental lookback 1). La query filtra por T4."TaxDate" =     ║ │
│  ║  columna "Fecha Entrega"; date_column era "Fecha Factura" → ambos síntomas. Corregido a       ║ │
│  ║  "Fecha Entrega" (2026-08-13). Full reload: 161,189 filas (LESA 150,390 + RUTA6 10,799).      ║ │
│  ║  Incremental manual de prueba OK (dedup por Fecha Entrega, sin duplicar). Validación PG vs     ║ │
│  ║  SAP por marca: IDENTICAS (total 507,257; dif 0.0000%; solo drift de entregas nuevas del día). ║ │
│  ║  La query solo existe en LESA y RUTA6 (MELL/MMSA no la tienen).                               ║ │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════════╝ │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════════╗ │
│  ║  ⚠ DEPC incremental (2026-08-31, riesgo pre-existente señalado por code-guardian):             ║ │
│  ║  fetch_and_save_depc en modo incremental hace append SIN `DELETE WHERE date_column BETWEEN`    ║ │
│  ║  (carros usa lookback_days=1 pero no hay dedup por fecha ni COMPANYDB) → duplicados si se      ║ │
│  ║  corre incremental repetido sobre el mismo rango. Pendiente opcional: aplicar DELETE en el     ║ │
│  ║  incremental DEPC. (A diferencia de SAP incremental, que sí hace el DELETE dedup.)             ║ │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════════╝ │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════════╗ │
│  ║  ✔ calidad DIARIA (2026-10-31) → BAJA (2026-11-17): la query "Transferencias de motos x serie  ║ │
│  ║  al almacén 1 (DIARIA)" tenía la trampa inversa: su SQL en OUQR filtra DocDate = CURRENT_DATE  ║ │
│  ║  HARDCODEADO (sin [%0]/[%1]), así que el bloque incremental {lookback_days: 2, date_column:    ║ │
│  ║  "Fecha_Transferencia"} borraba 2 días en el DELETE y solo reinsertaba el día de hoy → se      ║ │
│  ║  perdía el día anterior; el full diario (~05:05) la dejaba prácticamente vacía. Además era     ║ │
│  ║  100% redundante con la query "(test)" (verificado en PG: 0 filas de la DIARIA ausentes en la  ║ │
│  ║  tabla test). Se eliminó del config y `sync_database_tables` dropeó la tabla huérfana          ║ │
│  ║  `Transferencias_de_motos_x_serie_al_almacen_1_Diaria` en la corrida `main.py calidad sap      ║ │
│  ║  incremental` (log "[LIMPIEZA] Eliminando tabla obsoleta"). Hoy calidad tiene UNA sola         ║ │
│  ║  incremental: "(test)" → Transferencias_de_motos_x_serie_al_almacen_1 (lookback 2,             ║ │
│  ║  Fecha_Transferencia). Lección: si la query SAP no acepta [%0]/[%1], NO puede ser incremental   ║ │
│  ║  (el DELETE dedup borra más de lo que la query re-trae).                                       ║ │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════════╝ │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════════╗ │
│  ║  DIFERENCIAS CLAVE:                                                                          ║ │
│  ║  ┌──────────────────────────┬─────────────────────────────┬─────────────────────────────────╢ │
│  ║  │  Aspecto                 │  FULL                        │  INCREMENTAL                    ║ │
│  ║  ├──────────────────────────┼─────────────────────────────┼─────────────────────────────────╢ │
│  ║  │  Creación de tabla       │  DROP + CREATE (replace)    │  Preserva (append)              ║ │
│  ║  │  DELETE previo           │  No                          │  DELETE WHERE date BETWEEN     ║ │
│  ║  │  Rango de fechas         │  Todo el histórico          │  Últimos N días (lookback)      ║ │
│  ║  │  Filtro en config.json   │  No requerido               │  Requiere "incremental" bloque  ║ │
│  ║  │  Queries sin incremental │  Se ejecutan siempre        │  Se saltan (SKIP)               ║ │
│  ║  │  Riesgo                  │  DROP CASCADE puede borrar  │  Tabla vacía fuera de transac.  ║ │
│  ║  └──────────────────────────┴─────────────────────────────┴─────────────────────────────────╢ │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════════╝ │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ⚠ (2026-09-08) HUECOS POR QUERY CAÍDA: contables 'Informe Ofertas de Venta_Reporte'           ║
║  sin actualizar desde 2026-08-25 (nombre corrupto en config.json → 'No se                      ║
║  encontraron columnas'). PG quedó con HUECOS en agosto: faltan 08-01..08-09,                    ║
║  08-16 y 08-25..08-29: el incremental no pudo cargar ni dedupear en esa ventana.                ║
║  Nombre ya corregido (UTF-8, 2026-09-01) → hoy al día (max DocDate 2026-09-08).                 ║
║  BACKFILL EJECUTADO (2026-09-08): full de la query → 410.746 filas, 1m 4s;                     ║
║  gap de agosto cubierto: 08-25..08-29 (antes faltantes) ya tienen datos (el resto               ║
║  del hueco 08-01..08-09 / 08-16 quedó recargado por el full histórico).                        ║
║  ⚠ Expectativa 90.000 (Metabase) NO corresponde a esta tabla/consulta                          ║
║  (AcctName='Venta de Motos' ∧ CardName<>'ACCIONES DE MARKETING'): sin filtro fecha             ║
║  → LESA 484.548 / RUTA6 44.467; agosto 2026 → LESA 9.911 (2.327 filas) / RUTA6                 ║
║  3.305 (682 filas) = ~13.216 uds. SAP fuente tampoco da 90.000 en agosto → la                  ║
║  medida consultada era otra (probablemente otra query/filtro en Metabase).                     ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ✔ (2026-12-18) CADENCIA DE REFRESCO — tablero `dario_gomez` (DB 265): las 4 tablas full que   ║
║  consume la API key Metabase "Dario_Gomez" (PENDIENTES_DE_ENTREGA → tabla 1105;                ║
║  qy_asignaciones_ov_ofertas → 1106; informe_de_ventas → 1114; informe_de_facturacion → 1115)   ║
║  pasaron de refrescarse 1×/día (job diario 02-06) a un FULL PARCIAL por query cada ~4 h        ║
║  (4 jobs 14400s/prio3/timeout 900, 24/7: dario_gomez_pendientes / _asignaciones / _ventas /    ║
║  _facturacion; `main.py dario_gomez sap "<query>"` → filtro de query; las 4 son full, DROP +   ║
║  recarga atómica `atomic_refresh`, sin flag `incremental`). El job diario `dario_gomez` sigue  ║
║  cubriendo Siomaa patentamientos + detalle_de_vines_entregados + Stock_x_Almacen_Motos.          ║
║  ⚠ No es incremental: cada job parcial hace full de SU query (no toca las otras 3 tablas).      ║
║  Cadencia efectiva ~4 h (puede estirarse por saturación del scheduler y lock compartido        ║
║  etl_dario_gomez.lock). Ver §3.13, §4 y §8.                                                     ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

---

## 8. MAPA DE CONDICIONES Y DECISIONES (Por Archivo)

> **NUEVO 2026-11-05 / ACTUALIZADO 2026-11-16 / AMPLIADO 2026-11-20 — `tableros/ameller/config.json` (estado hasta 2026-11-26; 5ª query desde 2026-11-27):** SAP-only full load con **4 queries** (5 desde 2026-11-27): `[{"query": "Historia de Cta. Cte.", "table_name": "historia_de_cta_cte"}, {"query": "Ingreso de cheques", "table_name": "ingreso_de_cheques"}, {"query": "BANCOS - Universo cobranzas (Agrupado - Créditos)", "table_name": "bancos_universo_cobranzas_agrupado_creditos"}, {"query": "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL.", "table_name": "ReportedeGestinVentasConsolidadoVBAULERASYPUBL"}]` (`use_checkpoint: true`, inerte para SAP). Sin `incremental` en ninguna (siempre full), sin `transformer.py` local hasta 2026-11-26. "Historia de Cta. Cte." existe en las 4 empresas (LESA/RUTA6/MELL/MMSA) y NO acepta parámetros `[%0]/[%1]`; "Ingreso de cheques" (2026-11-16) SOLO existe en LESA (verificado en OUQR), RUTA6/MELL/MMSA se omiten sin error (`get_query_from_manager` → `None` → `continue`) y usa `SELECT CheckDate, CheckNum, CheckSum FROM OCHH WHERE RcptDate BETWEEN [%0] AND [%1]` (en full: `20210601` → hoy). Las 2 queries nuevas (2026-11-20) existen en las 4 empresas y usan parámetros `[%0]/[%1]` sobre `DocDate` (full: `20210601` → hoy): "BANCOS - Universo cobranzas (Agrupado - Créditos)" → `bancos_universo_cobranzas_agrupado_creditos` (19 columnas con `CompanyDB`; 18 de unión — LESA expone `"UN"` y las otras `"U. Negocio"`; 69.972 filas) y "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL." → `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` (mismo nombre que la tabla homónima de la DB `contables`; 59 columnas con `CompanyDB` — 55 por empresa, RUTA6 56 por columnas de planeamiento distintas; 446.310 filas). El pipeline corre con `python main.py ameller sap` y procesa las 4 queries (5 desde 2026-11-27) en la misma corrida; cada tabla se recrea con DROP + recarga. PostgreSQL DB `ameller` (owner `tableros`, UTF8) creada con `sudo -u postgres psql` porque el usuario ETL no tiene CREATEDB. Resultado (2026-11-20, 2m48s, exit 0): `historia_de_cta_cte` 368.879 filas / 15 columnas (incl. `CompanyDB`; `Fecha Contabilización` TEXT → el validador la salta por date), `ingreso_de_cheques` 81.235 filas / 4 columnas (`CheckNum`/`CheckDate`/`CheckSum` TEXT + `CompanyDB`; `CheckDate` SKIP por date), `bancos_universo_cobranzas_agrupado_creditos` 69.972 filas (LESA 38.105 · RUTA6 3.138 · MELL 4.283 · MMSA 24.446) y `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` 446.310 filas (LESA 292.314 · RUTA6 21.951 · MELL 26.027 · MMSA 106.018). Validador: TODO COINCIDE, 49 columnas validadas, 0 no validadas, row counts exactos. Sin cambios en `scheduler.py` (los jobs `ameller` 3600s y `sap_full` 8 h ya cubren las 4 queries).

> **AMPLIADO 2026-11-26 — `tableros/ameller/config.json` ahora HÍBRIDO (SAP + SQL Server) + `transformer.py` + job `programa_produccion`:** se agregó `sqlserver_queries` con 1 entrada driver: `[{"query": "Programa de Producción por Línea", "connection": "imrp", "sql": "SELECT SectoresID, SectoresNom FROM dbo.SECTORES WHERE SectoresHorIni <> '00:00:00' ORDER BY SectoresNom", "table_name": "programa_produccion_linea", "validate": false}]`. El tablero sigue con las 4 queries SAP (5 desde 2026-11-27) y suma 1 SQL Server; `etl_sap.py` ya incluye `sqlserver_queries` en `expected_tables`, por lo que el job SAP NO dropea `programa_produccion_linea`. `tableros/ameller/transformer.py` (NUEVO) es pass-through salvo df con exactamente `{SECTORESID, SECTORESNOM}`: usa `get_sqlserver_engine("imrp")`, corre por sector `QUERY_COLA_LOTES` + takts + feriados + paradas + puestos + motos en línea, porta la simulación Takt/pérdida de `ReciboProd` y devuelve 27 columnas. `lib/etl_sqlserver.py` tiene un guard DESPUÉS del transformer (df None/vacío → `[WARN]` y conserva la tabla, no wipe). `main_validador.py` soporta `validate:false` → skip + no validada. `scheduler.py` agrega el job `programa_produccion` (interval 600s, prio 2, timeout 900, `main.py ameller sqlserver` → `cron_ameller.log` COMPARTIDO con ameller SAP; SCHEDULE 54→55). Verificación: 5.146 filas / 27 columnas / 16.6s; SAP posterior 2m35s y la tabla sobrevivió; validador 49 validadas + 1 no validada, TODO COINCIDE. ⚠ Lock compartido `etl_sap.lock` (corridas manuales pueden saltearse), log compartido (el watcher lo atribuye a `ameller`), `to_sql(replace)` no atómico (tipos pandas) y C1 incluido (4.923/5.146 filas). Filtros `SECTOR_IDS`/`EXCLUDE_SECTOR_IDS` vía `conf/programa_produccion.env` (no creado).

> **AMPLIADO 2026-11-27 — `tableros/ameller/config.json` suma la 5ª query SAP (total 5 SAP + 1 SQL Server) + lock propio de `programa_produccion`:** se agregó `{"query": "Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas", "table_name": "universo_cobranzas_apertura_valores_retenciones_ofertas"}` (full, sin `incremental`). La query existe en las 4 empresas (LESA/RUTA6/MELL/MMSA), usa `[%0]/[%1]` sobre `DocDate` (full `20210601` → hoy) y cada query de empresa tiene schema hardcodeado (no mezcla empresas); 16 columnas + CompanyDB = 17. Carga filtrada `python main.py ameller sap "Universo de Cobranzas"`: 146.167 filas en 18,6s (LESA 96.853 · MMSA 35.611 · RUTA6 8.582 · MELL 5.121); validador filtrado: 146.167 = 146.167, 7 columnas OK, DocDate/Fecha Vto. Cheque SKIP (date), 0 no validadas. La tabla `programa_produccion_linea` sobrevivió al `sync_database_tables` (5.146 filas) por `expected_tables`. En `lib/etl_cli.py`, `LOCK_MAP['programa_produccion'] = .locks/etl_programa_produccion.lock` + regla `ameller`+`sqlserver` → `programa_produccion` (LOCK_MAP 22→23); `ameller` SAP sigue en `etl_sap.lock`. ⚠ El scheduler sincrónico sigue impidiendo que `programa_produccion` corra mientras se espera `sap_full` (~51 min): el lock propio ayuda a corridas manuales, no a la concurrencia del scheduler (ver §4).

> **NUEVO 2026-11-04 / ACTUALIZADO 2026-11-05 — `tableros/control_stock/config.json`:** SAP-only full load. `queries`: `[{"query": "Stock x almacén motos", "table_name": "control_stock"}]` (JSON en latin-1; 2026-11-05 reemplaza a "Almacenes de Tránsito: control de stock"). Sin `incremental` (siempre full), sin `transformer.py` local. El pipeline corre con `python main.py control_stock sap`; la tabla se recrea con DROP + recarga en cada corrida. PostgreSQL DB `control_stock` creada con owner `tableros`. La query nueva solo existe en LESA/RUTA6: `etl_sap.py` saltea MELL/MMSA sin aviso porque `get_all_columns` devuelve vacío (riesgo: un cambio de disponibilidad de la query se detecta solo por el conteo/validador, no por un WARN).

> **BAJA + NUEVO JOB 2026-11-17 — `tableros/calidad/config.json`:** el config quedó con **4 entradas** (3 SAP + `sincro_date`) y **una sola incremental**. Se eliminó la query "Transferencias de motos x serie al almacén 1 (DIARIA)" (tabla `Transferencias_de_motos_x_serie_al_almacen_1_Diaria`): era 100% redundante con "(test)" (verificado en PG: 0 filas de la DIARIA ausentes en la tabla test) y su query OUQR tiene `DocDate = CURRENT_DATE` hardcodeado (sin `[%0]`/`[%1]`), así que el incremental con `lookback_days: 2` borraba 2 días y solo reinsertaba hoy → perdía el día anterior (y el full diario la dejaba casi vacía). Entradas finales: `[{"query": "Transferencias de motos x serie al almacén 1 (test)", "table_name": "Transferencias_de_motos_x_serie_al_almacen_1", "incremental": {"lookback_days": 2, "date_column": "Fecha_Transferencia"}}, {"query": "Series retenidas y en proceso planta (test calidad)", "table_name": "Series_retenidas_y_en_proceso_planta"}, {"query": "Series todos los almacenes - calidad", "table_name": "Series_todos_los_almacenes_calidad"}, {"query": "sincro_date", "table_name": "sincro_date"}]`. La tabla huérfana la eliminó `sync_database_tables` al correr `main.py calidad sap incremental` (log "[LIMPIEZA] Eliminando tabla obsoleta"); la DB `calidad` quedó con 4 tablas y 0 vistas. Job nuevo `calidad_series` (`main.py calidad sap "Series"` → `cron_calidad.log`, lock `etl_calidad.lock`, sin watcher nuevo): refresca SOLO las 2 tablas full de Series para que no esperen 24 h; desde 2026-11-18 corre cada 1800s (30 min), prio 2, **timeout 900** (antes 3600s/prio3) para bajar la divergencia del dashboard 532 (cadencia efectiva ~35-45 min por saturación del scheduler). Validador 2026-11-17: TODO COINCIDE (transferencias SAP 597.076 vs PG 597.068, <0.01%; Series retenidas 2.514 = 2.514; Series todos almacenes 8.954 = 8.954).

> **ACTUALIZADO 2026-11-18 — `tableros/calidad/config.json` + refresh atómico:** las 2 queries de Series llevan ahora `"atomic_refresh": true` (las 4 entradas siguen siendo 3 SAP + `sincro_date`; 1 sola incremental —Transferencias— y 2 con refresh atómico): `{"query": "Series retenidas y en proceso planta (test calidad)", "table_name": "Series_retenidas_y_en_proceso_planta", "atomic_refresh": true}` y `{"query": "Series todos los almacenes - calidad", "table_name": "Series_todos_los_almacenes_calidad", "atomic_refresh": true}`. El flag lo implementa `lib/etl_sap.py::process_sap_tablero` (por-query o `config.atomic_refresh`, default false) SOLO en modo FULL: crea `<table_name[:58]>__stg` con `to_sql(replace)`, carga los chunks con `psql_insert_copy`, y al final hace en UNA transacción `DROP TABLE IF EXISTS final CASCADE; DROP TYPE IF EXISTS final CASCADE; ALTER TABLE stg RENAME TO final`. Guard de 0 filas: si no hubo datos y la final existe, dropea la staging y conserva el último snapshot bueno; si falla la carga, limpia la staging y re-lanza. Incremental y full sin el flag no cambian. Verificación 2026-11-18: `main.py calidad sap "Series"` (manual 09:13 y automático 09:18) logueó `[ATOMIC] Cargando en staging...` → `[ATOMIC] Swap completado...`; DB `calidad` con 4 tablas, 0 `__stg` y 0 tipos huérfanos; `main_validador.py calidad "Series"`: **TODO COINCIDE** (Series retenidas 2.532 = 2.532; Series todos 9.065 = 9.065; 4 columnas validadas, 0 no validadas).

> **NUEVO 2026-11-24 — `tableros/dario_gomez/config.json`:** tablero híbrido SAP + Siomaa, `use_checkpoint: true`, **6 queries SAP + 1 `siomaa_query`**, sin `transformer.py` local, JSON en UTF-8 (antes latin-1: "Stock x Almacén Motos" traía la é en `0xE9`). SAP: `[{"query": "PENDIENTES DE ENTREGA", "table_name": "PENDIENTES_DE_ENTREGA"}, {"query": "INFORME DE VENTAS", "table_name": "informe_de_ventas", "incremental": {"lookback_days": 2, "date_column": "DocDate"}}, {"query": "Qy Asignaciones (OV + Ofertas)", "table_name": "qy_asignaciones_ov_ofertas"}, {"query": "INFORME DE FACTURACION", "table_name": "informe_de_facturacion"}, {"query": "Detalle de VINES Entregados", "table_name": "detalle_de_vines_entregados", "incremental": {"lookback_days": 2, "date_column": "dlvryDate"}}, {"query": "Stock x Almacén Motos", "table_name": "Stock_x_Almacen_Motos"}]`. Las 2 incrementales coinciden con el filtro real de OUQR (`T0."DocDate"` y `T0."dlvryDate"` con `[%0]/[%1]`); las otras 4 son full (DROP + recarga). Las 6 queries existen SOLO en LESA/RUTA6 (MELL/MMSA → `get_query_from_manager` devuelve `None` → skip silencioso). `siomaa_queries`: `[{"query": "Patentamientos", "table_name": "patentamientos", "source_table": "patentamientos", "source_db": "siomaa"}]` **sin incremental** → copia full de `siomaa.patentamientos` (tabla derivada; NO llama a la API). Corridas 2026-11-24: siomaa 3.268.420 filas / 2m51s; sap 1m41s con 3.344 + 159.554 + 2.110 + 132.757 + 549.820 + 1.805 filas; validador TODO COINCIDE (48 columnas, 0 no validadas). ✅ **Agendado 2026-11-24** (corrige la nota previa de que no estaba en el scheduler): job `dario_gomez` (86400s/prio3, ventana 02:00-06:00, `timeout: 900`, `main.py dario_gomez` → `cron_dario_gomez.log`; SCHEDULE 53→54), `etl_cli.LOCK_MAP['dario_gomez'] = .locks/etl_dario_gomez.lock` (lock propio que cubre sap+siomaa del tablero), bloque logrotate y watcher `DarioGomezWatcher` (registrado; el proceso hay que levantarlo). ⚠ **Deuda:** duplica el full SAP que ya hacía `sap_full` cada 8 h y la copia diaria de `patentamientos` que ya hacía `main.py siomaa`; lock propio no cubre corridas manuales concurrentes de `main.py sap`/`main.py siomaa`. Riesgo vigente: `main.py dario_gomez siomaa incremental` haría DELETE+append parcial de `patentamientos`.

> **AMPLIADO 2026-12-18 — `scheduler.py` (config.json de `dario_gomez` SIN cambios):** se agregaron 4 jobs al SCHEDULE tras el diario `dario_gomez`: `dario_gomez_pendientes` (`main.py dario_gomez sap "PENDIENTES DE ENTREGA"`), `dario_gomez_asignaciones` (`... "Qy Asignaciones (OV + Ofertas)"`), `dario_gomez_ventas` (`... "INFORME DE VENTAS"`) y `dario_gomez_facturacion` (`... "INFORME DE FACTURACION"`), todos `interval: 14400` (4 h), `priority: 3`, `timeout: 900`, SIN `window` (24/7), `log: cron_dario_gomez.log` COMPARTIDO y lock COMPARTIDO `etl_dario_gomez.lock` (entrypoint `dario_gomez` en LOCK_MAP; no se tocó `lib/`). SCHEDULE 66→70 (verificado por import de `scheduler.py`). Usan el filtro de query del CLI (`main.py dario_gomez sap "<query>"`): se ejecuta solo esa query y las demás se saltan; al ser full en el config, cada job hace DROP + recarga (`atomic_refresh`) de su tabla. Verificación manual 2026-12-18 (9:51-9:52): PENDIENTES_DE_ENTREGA 3.398 (LESA 2.064 + RUTA6 1.334), qy_asignaciones_ov_ofertas 2.509 (1.873 + 636), informe_de_ventas 162.282 (150.018 + 12.264), informe_de_facturacion 136.110 (122.124 + 13.986); `etl_freshness.last_status='ok'` en las 4; `main_validador.py dario_gomez sap "<query>"` TODO COINCIDE (7+16+5+11 columnas, 0 no validadas); sin tablas `__stg`.

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                         MAPA DE CONDICIONES POR ARCHIVO                                            │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  scheduler.py:                                                                                   │
│  ├─▶ check_lock():  ¿Lock existe? → ¿Formato válido? → ¿PID vivo? → SÍ: bloquear SIEMPRE;       │
│  │                   NO: unlink (la edad ya no decide — fix P3 2026-07-31)                       │
│  ├─▶ in_window():   ¿Ventana definida? → ¿Hora actual dentro?                                    │
│  ├─▶ main():         ¿Pipeline due? → ¿En ventana? → SELECCIÓN 2026-10-30:                     │
│  │                   1º window VENCIDA (prioridad absoluta) → 2º max_delay VENCIDO →           │
│  │                   3º OVERDUE GUARD (ratio >= 2x) → 4º prioridad ascendente.                 │
│  │                   El tick budget NO corta tareas urgentes (window/max_delay vencidos).      │
│  │                   Tick budget: 55s (2026-10-30) → 300s (2026-12-11): con 55s cada tick      │
│  │                   hacía ~1 tarea y esperaba al cron (~1 min de hueco por tarea), dejando     │
│  │                   tareas del final del SCHEDULE 1-2h atrás (bicicletas_inc llegó a 34h).     │
│  │                   last_run: tareas CON ventana se sellan al INICIO; SIN ventana al FIN.     │
│  │                   Orden de ventanas: (priority, window.end, span) → en end=06:00 javi        │
│  │                   (span 1h) gana a siomaa (span 6h).                                        │
│  ├─▶ sap_full (2026-10-30): interval 28800s + "max_delay": 7200 (deadline duro); timeout 7200.  │
│  ├─▶ siomaa_full (2026-10-01): 604800s/prio4/timeout 7200/window 00-06 → scripts/               │
│  │                   siomaa_full_reload_runner.py (full reload semanal de la cadena Siomaa).    │
│  │                   Mientras corre, el runner pisa last_run de siomaa/siomaavs_inc/tiers_inc    │
│  │                   (diferidos 2h, reafirmados cada 60s) y los restaura al final.              │
│  │                   ⚠ 2026-10-30: refresh_existing_mvs() consulta pg_matviews y refresca SOLO  │
│  │                   las MVs existentes; omite mv_stock_base con WARN (no existe en tiers y no  │
│  │                   hay cards de Metabase que la usen) → el job semanal ya NO falla por la MV.│
│  ├─▶ (2026-12-18) + 4 jobs parciales de dario_gomez: `dario_gomez_pendientes` /               │
│  │                   `dario_gomez_asignaciones` / `dario_gomez_ventas` / `dario_gomez_facturacion`│
│  │                   (`main.py dario_gomez sap "<query>"`, 14400s (4 h)/prio3/`timeout: 900`,   │
│  │                   SIN ventana → 24/7, log COMPARTIDO cron_dario_gomez.log, lock COMPARTIDO   │
│  │                   etl_dario_gomez.lock; insertados tras el job diario `dario_gomez`;          │
│  │                   SCHEDULE 66→70). Refrescan cada ~4 h las 4 tablas de DB 265 consumidas     │
│  │                   por la API key Metabase "Dario_Gomez" (tablas 1105/1106/1114/1115); el job │
│  │                   diario sigue para Siomaa patentamientos + VINES + stock + refresco full    │
│  │                   diario. ⚠ lock compartido → los 5 jobs se serializan; el 2º sale 0 y el    │
│  │                   scheduler sella su last_run (no reintenta hasta 4 h). Ver §3.13.             │
│  ├─▶ SCHEDULE real = 70 pipelines (actualizado 2026-12-18; 2026-12-18 + dario_gomez_pendientes/ │
│  │                   _asignaciones/_ventas/_facturacion → 66→70; 2026-12-09 + freshness_check    │
│  │                   → 65→66; 2026-12-07 + contables_iva_compras_06/_12/_15 y + contables_       │
│  │                   conciliaciones_extractos/_mayores → 60→65; 2026-12-04 + contables_planea-   │
│  │                   miento/_control_fletes/_stock_lotes/_pendientes_lg → 56→60;                 │
│  │                   2026-11-27 + bicicletas_datos → 55→56; 2026-11-26 + programa_produccion —   │
│  │                   main.py ameller sqlserver, 600s/prio2/timeout900 → cron_ameller.log           │
│  │                   COMPARTIDO; 54→55; 2026-11-24 + dario_gomez, 86400s/prio3/ventana 02-06/timeout900 → cron_dario_gomez.log, lock propio → 53→54): 2026-11-17 + calidad_series            │
│  │                   (main.py calidad sap "Series" FULL de las 2 tablas de Series, 1800s/prio2   │
│  │                   + timeout 900 desde 2026-11-18; antes 3600s/prio3; jobs prio3 46→45)       │
│  │                   → cron_calidad.log COMPARTIDO con calidad_inc/calidad_full; insertado tras  │
│  │                   calidad_full; 52→53). La lista/nota histórica decía 50                        │
│  │                   porque omitía asignaciones_repuestos (3600s/prio3, runner export-only JSON   │
│  │                   → cron_asignaciones_repuestos.log) y luego se sumó contables_aging (2026-11-05):│
│  │                   + ameller (main.py ameller sap FULL, 3600s/prio3 → cron_ameller.log;     │
│  │                   query "Historia de Cta. Cte." en 4 empresas, sin params [%0]/[%1],        │
│  │                   tabla historia_de_cta_cte (367.776 filas) + "Ingreso de cheques" solo LESA  │
│  │                   → ingreso_de_cheques (81.024 filas); sin incremental; insertado tras    │
│  │                   control_stock). 2026-11-26: ameller pasa a HÍBRIDO y se agrega el job    │
│  │                   programa_produccion (main.py ameller sqlserver, 600s/prio2/timeout900    │
│  │                   → cron_ameller.log compartido; SCHEDULE 54→55).                          │
│  ├─▶ (2026-11-05bis) + contables_aging (main.py contables sap "Aging" FULL, 3600s/prio3 →    │
│  │                   cron_contables_aging.log; "Aging de clientes LG" → aging_clientes y     │
│  │                   "Aging de proveedores LG" → aging_proveedores, 4 empresas, 11.231 /    │
│  │                   6.469 filas; snapshot a hoy, sin params → full; insertado tras          │
│  │                   contables_balance). SCHEDULE 51→52. ⚠ El conteo previo real era 51      │
│  │                   (la doc decía 50 porque la lista omitía asignaciones_repuestos).       │
│  ├─▶ (2026-11-04) SCHEDULE era 49 (se agregó control_stock):                             │
│  │                   + contables_balance (main.py contables sap "Balance Provisional" FULL,   │
│  │                   3600s/prio3 → cron_contables_balance.log; 4 empresas, params [%0]/[%1],  │
│  │                   salida agregada por cuenta SIN columna de fecha → full DROP + recarga;   │
│  │                   2.673 filas). (2026-10-31) SCHEDULE era 47 (se eliminó finanzas_sheets   │
│  │                   al dar de baja el tablero finanzas): + calidad_full (main.py calidad sap FULL,          │
│  │                   86400s/prio3 → cron_calidad.log COMPARTIDO con calidad_inc; el watcher    │
│  │                   de calidad monitorea ambos jobs) y + imrp (main.py imrp sqlserver FULL REPLACE,       │
│  │                   3600s/prio3 → cron_imrp.log; fuente SQL Server IMRP — conexión "imrp" a  │
│  │                   imrp-mssql.lesa.ba:1433 base Motomel vía conf/imrp.env; tabla takt_time,   │
│  │                   SIN incremental; insertado tras transportes_sqlite) y + contables_precios (main.py contables sap "Lista de  │
│  │                   precios" FULL, 3600s/prio3 → cron_contables_precios.log; corre las 2 queries │
│  │                   de listas de precios sin incremental ni run_separate; insertado tras        │
│  │                   contables_gastosfijos) y + contables_tiposcambio (main.py contables sap     │
│  │                   "Tipos de cambio" FULL, 3600s/prio3 → cron_contables_tiposcambio.log; query │
│  │                   pivote de cotizaciones desde 2023-01-01 (Fecha + USD/EUR/CNY/BRL/DIR/JPY),   │
│  │                   SOLO LESA, sin incremental; insertado tras contables_precios). Historial    │
│  │                   2026-10-27: + ventas_pendientes (main.py ventas sap "PENDIENTES DE ENTREGA  │
│  │                   MOTOS" FULL, 3600s/prio3 → cron_ventas_pendientes.log;                      │
│  │                   pendientes_de_entrega_motos pasó de 8h a 1h), + ventas_facturacion          │
│  │                   (main.py ventas sap "INFORME DE FACTURACION" FULL, 3600s/prio3 →            │
│  │                   cron_ventas_facturacion.log; informe_de_facturacion_motos pasó de 8h a 1h). │
│  │                   ⚠ DRIFT CORREGIDO 2026-10-30: la sesión 2026-10-27 documentó un job         │
│  │                   carros_inc (main.py carros depc incremental, 1800s/prio2 → cron_carros_inc. │
│  │                   log) que NO existe en scheduler.py (grep 0; el archivo cron_carros_inc.log SÍ │
│  │                   existe como residuo histórico de la corrida 2026-10-27, 3307 líneas, sin    │
│  │                   bloque logrotate). La frescura                                                │
│  │                   de Pedidos_Detalle cada 30 min se implementó cambiando carros y             │
│  │                   contables_depc de 14400s a 1800s (full DEPC).                               │
│  │                   Pedido de Agustín:                                                          │
│  │                   frecuencias de tablas Metabase (Pedidos_Detalle 30 min; informe_de_ventas_ │
│  │                   motos ya estaba 1h; los 2 informes 8h→1h). Posición en el código:         │
│  │                   ventas_pendientes y ventas_facturacion tras ventas_inc.                   │
│  └─▶ run_shell():   ¿--dry-run? → timeout por pipeline (3600s default / 7200s sap_full) →        │
│                     killpg(SIGTERM → SIGKILL) si excede                                          │
│  ⚠ (2026-10-27) HALLazgo: run_shell loguea "✓ nombre | duracion" SIN mirar el exit code del     │
│     proceso: un job que falla con exit=1 se marca igualmente ✓ (caso carros_inc 10:58, su 1er   │
│     run con el DELETE roto). Posible mejora: chequear returncode en run_shell y loguear        │
│     ✗/FAIL cuando no sea 0 para que el log refleje el estado real.                               │
│                                                                                                   │
│  etl_cli.py:                                                                                     │
│  ├─▶ run():          ¿args >= 3 y "incremental"? → ¿filter_arg en LOCK_MAP?                      │
│  │                   ¿filter_arg es fuente conocida (incl. sqlite y cifs)? → ¿O es directorio?  │
│  │                   ¿incremental Y len(args) >= 4? → query_filter = args[3] (2026-10-08,        │
│  │                   ej: main.py contables sap incremental "Gastos Fijos")                       │
│  ├─▶ check_lock():   ¿Lock existe? → ¿Formato válido? → ¿PID vivo? → SÍ: bloquear SIEMPRE;       │
│  │                   NO: unlink (mismo patrón que scheduler y runners)                           │
│  └─▶ _run_tablero(): ¿Config existe? → ¿Engine ok? → ¿Sheets existe? → ¿Source filter?           │
│                       ¿Siomaa existe? → ¿DEPC existe? → ¿SQL Server? → ¿SQLite? → ¿CIF? → ¿SAP? │
│                                                                                                   │
│  etl_sap.py:                                                                                     │
│  ├─▶ process_sap():  ¿incremental_mode? → ¿query_filter match? → ¿querygsheet_sap?               │
│  │                   ¿queryexcel_sap? → ¿query normal? → ¿Cols found? → ¿incremental config?    │
│  │                   ¿incremental SIN query_filter Y incremental.run_separate? → SKIP            │
│  │                   "programada por separado (run_separate)" (2026-10-08: Gastos Fijos de       │
│  │                   contables; con query_filter seteado NO se salta)                           │
│  ├─▶ atomic_refresh (2026-11-18): ¿q.get("atomic_refresh") O config.get("atomic_refresh")?    │
│  │                   SÍ + FULL → load_table = "<table_name[:58]>__stg"; to_sql(replace) vacía;  │
│  │                   los chunks van a la staging con COPY; al final swap atómico en UNA         │
│  │                   transacción (DROP final CASCADE + DROP TYPE final CASCADE + ALTER stg      │
│  │                   RENAME TO final) → sin ventana de tabla ausente; guard 0 filas (si no     │
│  │                   hubo datos y la final existe → DROP stg y conserva el snapshot);          │
│  │                   excepción → DROP stg + re-raise. Incremental y FULL sin flag: sin cambios.│
│  │                   ¿dedup_col? → ¿Chunk con datos? → ¿Error?                                  │
    │  │                   ¿Columnas duplicadas en chunk? → dedup antes de reindex (fix 2026-08-10:   │
    │  │                   'DiscPrcnt' duplicada en RUTA6 abortaba el reindex; etl_sap.py:285, mismo │
    │  │                   patrón que lines 122/174 en querygsheet_sap/queryexcel_sap)                 │
    │  │                   ¿query == "sincro_date"? → LOG + CONTINUE (marcador, 2026-08-10)           │
│  │                   (2026-10-08) ¿CSV export? → csv_drive = q.get('csv_drive_folder',          │
│  │                   config.get('csv_drive_folder')) — PER-QUERY OVERRIDE: si la query tiene    │
│  │                   csv_drive_folder propio, tiene prioridad sobre el global del config;       │
│  │                   ACUMULACIÓN (gate etl_sap.py:304): solo si config.get('csv_drive_folder') │
│  │                   GLOBAL está definido (csv_frames.append durante el loop de empresas; 2026- │
│  │                   10-19: si csv_drive_folder SOLO por query sin global, no acumula/exporta)  │
│  │                   exporta el CSV concatenado tras la carga a PG; csv_name =                  │
│  │                   q.get('csv_file_name', query_name) si dict, si no table_name (default =    │
│  │                   NOMBRE DE LA QUERY); SIN UPPER/reindex previo (solo dedup duplicadas)       │
│  │                   (uso: tablero auditoria, 4 queries "(Tablero INV)" → carpeta Drive         │
│  │                   1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK; las 14 "(Tablero A)" usan el global     │
│  │                   15ZD_7VHg-Ry2um6mtL2ZKU7lID8kZLcT)                                         │
    │  │                   ¿sincro_tables no vacío? → finally: CREATE/DELETE/INSERT CURRENT_TIMESTAMP │
    │  │                   (1 fila; no-op sin entry; se escribe aun si la corrida falla)               │
    │  │                   (2026-08-18) querygsheet_sap: upload con sheet_name=q.get("tab"); JSON     │
    │  │                   con q.get("json_file_name", file_name) → gestioncompras unifica 2 queries │
    │  │                   en UN spreadsheet DATOS_METABASE con 2 pestañas (7678 + 76 filas);         │
    │  │                   (2026-08-31) save_json + json_combined: acumula (query_name, df) y al     │
    │  │                   final sube UN SOLO JSON por (folder_id, json_name) con columna "Query"    │
    │  │                   → gestioncompras: UN DATOS_METABASE.json combinado (7886 records;         │
    │  │                   7.965 en 2026-09-08)                                                      │
    │  │                   (2026-09-10 REVERTIDO) single_run/companydb_tag eliminados: la 3ª query   │
    │  │                   "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" se quitó del   │
    │  │                   config.json de gestioncompras y el soporte de corrida única se revirtió   │
    │  │                   en etl_sap.py → vuelve etiqueta = empresa del loop y se corren TODAS las  │
    │  │                   empresas, sin break. Sheet y JSON propios de REPUESTOS en la papelera de  │
    │  │                   Drive (trashed=true, 2026-09-10); verificado main.py gestioncompras solo │
    │  │                   procesa las 2 queries DATOS_METABASE (7.894 + 66 filas).                 │
    │  │                   (2026-11-12) gestioncompras 3ª query "Entrada de mercadería + Pedido+   │
    │  │                   Solped": json_combined=false → pestaña nueva en DATOS_METABASE + JSON     │
    │  │                   SEPARADO Entrada_de_mercaderia_Pedido_Solped.json; DATOS_METABASE.json   │
    │  │                   sigue con SOLO las 2 queries originales (8.765 records). El rango del     │
    │  │                   PUT va URL-encoded con quote() → solapas con "+" ya no dan 400.            │
│  │                   (2026-11-24) POST-EXPORT hook: en querygsheet_sap, tras el upload         │
│  │                   exitoso, si el módulo local define post_export_sheets → se invoca con     │
│  │                   final_df, folder_id, spreadsheet_name y query_config (try/except; False    │
│  │                   → log "[POST-EXPORT] error"). Solo biciscargapedidos lo implementa.         │
│  │                   (2026-12-09) OVERRIDE DE RANGO del export gsheet (querygsheet_sap):         │
│  │                   export_start_date = q.get('start_date') or config.get('start_date');        │
│  │                   export_end_date = q.get('end_date') or config.get('end_date') → se pasan    │
│  │                   start_date=/end_date= a execute_query_to_df_chunks → replace_sap_parameters │
│  │                   reemplaza [%0]/[%1] (DocDate). Precedencia entry querygsheet_sap > config   │
│  │                   raíz. NO toca la carga PG (INFOREMIGENE intacta) ni el branch queryexcel_sap│
│  │                   (asimetría conocida).                                                       │
│  └─▶ get_query_from_manager(): ¿En OUQR? (match exacto → fallback UPPER("QName")=UPPER(?)  │
│          2026-09-30) → ¿En OWTR? (ídem con fallback case-insensitive)                        │
│  replace_sap_parameters() (sap_conn.py): ¿[%0]? → start_date; ¿[%1]? → end_date;             │
│           ¿[%2]? → account_start = "1" (FIX 2026-10-06, antes "100000"); ¿[%3]? →            │
│           "999999"; otros [%N] → "DEFAULT". ÚNICA query del repo que usa [%2]/[%3]:          │
│           "Query para Base de Datos / Gastos Fijos" (contables) con WHERE Account >= [%2]    │
│           AND Account <= [%3]. Con '100000' las cuentas '1.*' quedaban fuera ('.' < '0');    │
│           POST-FIX tabla QueryparaBasedeDatosGastosFijos 1.69M → 4.23M filas (2.543.277 con  │
│           cuenta iniciada en "1"; LESA 8.381 solo oct 2026).                                 │
│           (2026-10-08) config de Gastos Fijos: incremental {lookback_days: 180,               │
│           date_column: "RefDate", run_separate: true} → DEDUP alineado con el filtro real     │
│           de la query (T0."RefDate" >= [%0]) y no con TaxDate; el barrido contables_inc de   │
│           5 min la saltea (run_separate) y corre por el job horario contables_gastosfijos    │
│           (1h, ventana móvil 6 meses: DELETE + reinsert del rango RefDate; verificado        │
│           2026-10-08 11:41: 511.414 filas, exit 0, 1m13s; la tabla conserva cuentas 1.* y el │
│           histórico desde 2021-06). El sap_full de 8h sigue haciendo full load normal.       │
│  ⚠ (2026-09-01, tablero comex) Las empresas SIN la query en SAP se saltan SILENCIOSAMENTE     │
│     (comportamiento genérico de etl_sap.py): "Consultas de Oferta de Compras - Comex (OC)"    │
│     existe en LESA/MMSA/RUTA6 pero NO en MELL → ofertas_compras_comex sin filas MELL.         │
│  ⚠ (2026-09-30, comex ampliado a 4 queries SAP) "Despachos de Importacion" figura como        │
│     "Despachos de importacion" (minúscula) en RUTA6 → el fallback case-insensitive de         │
│     sap_conn.py resolvió RUTA6 → despachos_de_importacion con las 4 empresas (14.094 filas:   │
│     LESA 10.396, MMSA 1.441, RUTA6 1.435, MELL 822; rango Fecha Contable 2021-06-02 a         │
│     2026-09-29).                                                                               │
│  ⚠ (2026-09-30, NUEVO tablero "maestros" — datos maestros SAP→PG): 13 queries full load      │
│     (SIN incremental; use_checkpoint=true sin lógica — ver DEUDAS TÉCNICAS) → 13 tablas en    │
│     DB "maestros". Cobertura por empresa (verificado contra OUQR): la mayoría en              │
│     LESA/MMSA/RUTA6; "Condición de Artículo" SOLO MMSA+RUTA6; "Marca" SOLO LESA+RUTA6;         │
│     "Unidad de Negocios" LESA/MMSA/RUTA6 (LESA matchea vía el fallback case-insensitive       │
│     de OUQR); MELL no tiene NINGUNA de estas queries → [SKIP] MELL total.                     │
│  └─▶ expected_tables (FIX 2026-08-03): incluye queries + siomaa + sqlite + sqlserver + depc +   │
│        cifs + google_sheets → sync_database_tables (DROP CASCADE) ya NO borra tablas de otras    │
│        fuentes en tableros con queries SAP (contables había perdido stock_actual por esta causa).│
│                                                                                                   │
│  etl_sheets.py:                                                                                  │
│  ├─▶ process():      ¿queryexcel_sheets? → ¿document_id? → ¿Hoja con columnas?                   │
│  │                   ¿Datos no vacíos? → ¿Error al crear tabla? → ¿Error al insertar?            │
│  └─▶ discover():     ¿Folder? → ¿Spreadsheet? → ¿Excel? → ¿CSV?                                 │
│                                                                                                   │
│  etl_siomal.py:                                                                                  │
│  ├─▶ process():      ¿source_table? → ¿use_incremental? → ¿Tabla origen existe?                   │
│  │                   ¿tablero == "siomaavs"? → ¿Vinnes existe? → ¿Enrichment ok?                │
│  ├─▶ use_incremental (etl_siomal.py:293-294): ¿has_incremental_config ("incremental" en la      │
│  │                   config)? → use_incremental = incremental_mode OR has_incremental_config     │
│  │                   → con lookback configurado NUNCA corre full (ni main.py siomaa); el full    │
│  │                   reload solo lo hace el runner semanal (2026-10-01, ver Sección 3.3).        │
│  └─▶ _write():       ¿Error DependentObjectsStillExist? → Detecta MVs                            │
│  ⚠ (2026-08-31) NO hay triggers automáticos (_trigger_siomaavs_update / _trigger_tiers_update)  │
│     en el código (grep 0). Los dependientes (tiers, siomaavs) se actualizan SOLO cuando corren   │
│     vía el filtro de fuente siomaa (main.py siomaa); tiers_inc es solo SAP. Ver Sección 3.3.     │
│                                                                                                   │
│  etl_depc.py:                                                                                    │
│  ├─▶ process():      ¿estado filter? → ¿incremental_mode? → ¿API responde?                       │
│  ├─▶ ¿dq tiene "companies"? → MODO MULTI-EMPRESA: itera {companydb, base_url, api_key_env};      │
│  │                   primera con reset=True (DROP+replace), siguientes append; include_companydb │
│  │                   (vista _Detalle con COMPANYDB); sin companies → legacy idéntico (contables) │
│  └─▶ fetch_and_save(): ¿full Y reset? → DROP VIEW + DROP TABLE; ¿acumulado >= total? → página    │
│  │                   (2026-09-17) ¿total_records > 0? → rebuild_detalle_filtrado(): DROP TABLE   │
│  │                   "Detalle_Pedidos_Filtrados" + CREATE TABLE AS SELECT vista WHERE modelo     │
│  │                   NOT IN ('FLETE','FLETES','BAULERA','VARIOS') → SOLO MOTOS; guard           │
│  │                   information_schema (vista ausente → omite); compartida carros/contables     │
│  │                   (2026-10-27 FIX) incremental DEPC (~línea 54): DELETE dedup                │
│  │                   'WHERE FECHA BETWEEN' → 'WHERE "FECHA" BETWEEN' (sin comillas PG foldaba    │
│  │                   a minúscula y fallaba UndefinedColumn; el camino incremental DEPC nunca     │
│  │                   se había ejecutado antes del 1er run de carros_inc; run manual OK: LESA    │
│  │                   36 + MAGNY 11 = 47 filas del último día)                                   │
│  ⚠ VERIFICADO (2026-08-31 cierre, main.py carros depc full): endpoint Magny responde 200; LESA    │
│    2187 + MAGNY 696 = 2883 pedidos con COMPANYDB (LESA/MAGNY); vista Pedidos_Detalle con          │
│    COMPANYDB; paginación por page respetó recordsTotal; estructura MAGNY idéntica a Motomel:      │
│    estado/area como NOMBRE (no ID) → mappings del proveedor NO necesarios (se carga sin filtro).  │
│                                                                                                   │
│  etl_pg.py:                                                                                      │
│  └─▶ sync_tables():  Por cada tabla: ¿Está en expected_tables? → DROP TABLE CASCADE; también      │
│                     DROP TYPE IF EXISTS (tipos phantom) si no corresponde al schema                │
│                                                                                                   │
│  tableros/contables/transformer.py (fix 2026-08-14):                                              │
│  ├─▶ fill_numeric_empty_values(): ¿columna TEXTO ≈ numeric_patterns (regex)? → la convierte a      │
│  │                   '0.0'; 'nc' era SUBSTRING → convertía a '0.0' columnas TEXTO (Cuenta de       │
│  │                   Existencias, Currency, Referencia 2/3, U_Financieros); fix: r'\bnc\b'        │
│  │                   (word-boundary) + 'descuento' en numeric_patterns + any(re.search(...)) →    │
│  │                   texto ya NO se toca                                                          │
│  └─▶ transform():    ¿_is_depc_pedidos()? → passthrough (guard DEPC, 2026-08-13)                   │
│                                                                                                   │
│  │   (2026-09-08) PENDIENTES DE ENTREGA (contables): rellena 'Modelo Planeamiento'/'Código'      
│  │   vacíos/null con 'SIN MODELO PLANEAMIENTO'/'SIN CÓDIGO PLANEAMIENTO'; si el df no trae las    
│  │   columnas (RUTA6: 16 vs 20 en LESA) las CREA con el default. Full corrido: 3.125 filas        
│  │   (LESA 2.325 + RUTA6 800); PG 0 vacíos en ambas columnas (803 'SIN MODELO PLANEAMIENTO',      
│  │   luego BLITZ ONE 418, BLITZ FULL ONE 347...). Config: 2 nombres U+FFFD corregidos (2026-09-08) → 4/4 en SAP (ver       
│  │   Sección 9).                                                                                  
│  │   (2026-10-19) contables/config.json: + query FULL "Reporte para Valuación de Inventario_     │
│  │   Historia de Movimientos" → reporte_para_valuacion_de_inventario_historia_de_movimientos     │
│  │   (16 cols TEXT, 191.814 filas, Fecha Cont 2021-06-01→2026-10-16, LESA/MMSA/RUTA6/MELL).      │
│  │   SIN incremental → se saltea en contables_inc; se sincroniza SOLO en sap_full (8h).          │
│  │   (2026-10-30) contables/config.json: + 2 queries FULL de listas de precios (sin incremental)│
│  │   → lista_de_precios_01 (4 empresas: LESA 48.582 / RUTA6 6.023 / MELL 2.173 / MMSA 32.713 =  │
│  │   89.491; filtro ListName='Lista de precios 01' AND validFor='Y' AND Price>0) y              │
│  │   lista_de_precios_veh (SOLO LESA, 10.617; filtro ListName='Listas de precios Vehículos';    │
│  │   tabla SEPARADA por requisito del usuario). Se sincronizan SOLO por el job horario          │
│  │   contables_precios (1h, full, filtro query "Lista de precios") → cron_contables_precios.log;│
│  │   se saltean en contables_inc (sin incremental). etl_sap.py saltea empresas sin la query     │
│  │   (VEH → solo LESA).                                                                         │
│  │   (2026-10-30) contables/config.json: + query FULL "Tipos de cambio" (sin incremental) →      │
│  │   tipos_de_cambio — pivote de cotizaciones desde 2023-01-01 (Fecha + USD/EUR/CNY/BRL/DIR/JPY) │
│  │   desde ORTT, sin parámetros [%0]/[%1] → full; SOLO LESA (1.400 filas, CompanyDB=LESA).       │
│  │   Se sincroniza por el job horario contables_tiposcambio (1h, full, filtro query "Tipos de   │
│  │   cambio") → cron_contables_tiposcambio.log; se saltea en contables_inc (sin incremental).   │
│  │   ⚠ DATA QUALITY DEL ORIGEN (verificado directo en SAP, NO es del pipeline): la tabla ORTT   │
│  │   de SAP contiene fechas anómalas reales (RateDate max = 2202-11-03 y una fila 2026-11-23,    │
│  │   futura).                                                                                   │                                                                                  
│  │   (2026-11-05) contables/config.json: + 2 queries FULL "Aging de clientes LG"/"Aging de     │
│  │   proveedores LG" → aging_clientes (4 empresas; 11.231 filas: LESA 6.900 / RUTA6 997 /      │
│  │   MELL 611 / MMSA 2.723) y aging_proveedores (4 empresas; 6.469 filas: LESA 4.612 /         │
│  │   RUTA6 736 / MELL 173 / MMSA 948). Sin params [%0]/[%1]; Días/Rango de Mora contra         │
│  │   CURRENT_DATE → snapshot a hoy → full load DROP + recarga. Se sincronizan SOLO por el job   │
│  │   horario contables_aging (1h, full, filtro query "Aging") → cron_contables_aging.log; se    │
│  │   saltean en contables_inc (sin incremental). Tablero de negocio "Aging Clientes /           │
│  │   Proveedores" (pedido de Giselle).                                                          │
│  transportes/config.json (2026-08-03; 2026-08 +pendientes_de_entrega_motos; 2026-10-08             │
│  +Antiguedad Lote SKU — SOLO LESA, RUTA6/MELL/MMSA [SKIP] silencioso; 2026-12-09 +start_date       │
│  "20260101" y spreadsheet_id en el export "Informe de Remitos generados" — SOLO ese sheet):        │
│  └─▶ SAP: 5 full (Qy Asignaciones, Series x Depósito, Stock x Almacén, PENDIENTES DE ENTREGA       │
│      MOTOS, Antiguedad Lote SKU) + 2 incremental lookback 2 (Informe de Remitos, Listado de        │
│      Órdenes de Venta) → SQL Server FULL replace (documentos ruteados) → SQLite FULL replace       │
│      (9 tablas) → exports gsheet (4 querygsheet_sap + Documentos ruteados).                         │
│                                                                                                   │
│  etl_sqlserver.py (2026-10-30; guard 2026-11-26):                                                 │
│  ├─▶ process_sqlserver_tablero(): ¿sqlserver_queries vacío? → return; POR CADA sq →               │
│  │                   connection = sq.get("connection", "default") (si falta, default) →            │
│  │                   get_sqlserver_engine(connection) (multi-conexión: ENV_FILES default/imrp) →  │
│  │                   fetch → df.columns = UPPER → transformer local si existe →                    │
│  │                   ¿df None/vacío DESPUÉS del transformer? → [WARN] y CONTINÚA sin to_sql       │
│  │                   (conserva la tabla; evita wipe por falla del ERP/simulación vacía; 2026-11-26)│
│  │                   → to_sql(if_exists='replace') = FULL REPLACE (sin incremental).              │
│  │                   Tablero imrp: "Takt time" → takt_time. ameller: "Programa de Producción por   │
│  │                   Línea" (driver) → transformer calcula programa_produccion_linea (27 cols).     │
│                                                                                                   │
│  main_validador.py:                                                                              │
│  ├─▶ main():          ¿arg es fuente (sap|sheets|siomaa|depc|sqlserver|sqlite)? → ¿tablero?      │
│  ├─▶ process_tablero(): ¿6 fuentes del config? → queries → google_sheets → depc_queries →        │
│  │                    sqlserver_queries → sqlite_queries → siomaa_queries (solo directas)        │
│  ├─▶ fetch fuente:    SAP vía lib/sap_conn con start_date = "20210601" (2026-10-30: antes     │
│  │                    20200101) → alineado con el default real del pipeline                    │
│  │                    (replace_sap_parameters). Elimina falsos diffs en queries sin DocDate    │
│  │                    (Intercompany, Valuación). Sheets clean_name(preserve_case=True);         │
│  │                    DEPC en bloques 30d; SQL Server/SQLite por query.                        │
│  ├─▶ Coerción numérica: ¿columna numérica? → _parse_local_number/to_numeric_series (texto '$1.2')│
│  ├─▶ Validación:      SUM por columna + row count fuente vs PG → ¿diff < 0.01%? (totales, NO por  │
│  │                    empresa); duplicados: PG con filas de más → difieren row count y SUMs      │
│  ├─▶ validate_sqlserver(): fetch+validate en try/except → query rota = "no_validada" y NO tumba  │
│  │                    la corrida (fix 2026-08-14; 'Stock Actual' ref. tabla inventario            │
│  │                    inexistente en VKM_PROD; antes crash pymssql). (2026-10-30)                 │
│  │                    (2026-11-26) ¿sq.get("validate") is False? → "[SKIP - validate=false]" +    │
│  │                    suma a no validadas (ameller: la tabla programa_produccion_linea es         │
│  │                    calculada por el transformer, no se compara contra el driver SQL)           │
│  │                    fetch_sqlserver_df(sql, connection="default") y validate_sqlserver usan      │
│  │                    sq.get("connection","default") → `main_validador.py imrp` valida contra la   │
│  │                    conexión IMRP (conf/imrp.env), no contra el SQL Server default.             │
│  │                    ⚠ 2026-10-30: contables YA NO tiene sqlserver_queries → desaparece el      │
│  │                    falso "no_validada" de 'Stock Actual' (query y tabla stock_actual             │
│  │                    eliminadas del config; la tabla no existía en VKM_PROD).                     │
│  └─▶ fetch_siomaa_df(): requests.get(url, params={...}) (NO &Password= en URL); excepción:       │
│                        redacta el password: str(e).replace(pwd,'***') → sin leak de secrets      │
│                        (fix 2026-08-14; hallazgo code-guardian, Regla 5)                          │
│  ⚠ (2026-10-27) FALSO POSITIVO carros DEPC: validate_depc() cuenta SOLO LESA (usa               │
│     DEFAULT_BASE_URL) mientras PG tiene LESA+MAGNY → el validador reporta DIF que NO es real.    │
│     Posible mejora: iterar dq["companies"] en validate_depc (sumar ambas empresas) para         │
│     alinear origen con destino.                                                                  │
│                                                                                                   │
│  etl_cifs.py:                                                                                    │
│  └─▶ process():       ¿cifs_queries? → _register_session(server) → ¿Falla SMB (smbclient)?        │
│                       → fallback a archivo local                                                  │
│                                                                                                   │
│  scripts/gestion_ventas_repuestos_runner.py (2026-09-10; CIERRE 2026-09-15):                      │
│  ├─▶ get_query_from_manager(empresa, query): ¿None? → log "[SKIP] {empresa}: query no             │
│  │                   encontrada" → continue → NO agrega filas de esa empresa. Verificado:          │
│  │                   MELL no tiene la query → se salta.                                           │
│  ├─▶ Loop multi-empresa (patrón asignaciones_magny_runner.py, IDÉNTICO): CompanyDB = empresa      │
│  │                   real. Sin single_run/companydb_tag (revertido por rechazo del usuario:       │
│  │                   "CompanyDB debe traer la empresa real, como Asignaciones.json y como el      │
│  │                   tablero ventas"; eliminado como código muerto, grep 0).                      │
│  ├─▶ CAUSA RAÍZ del triplicado (233.292 = 77.764 × 3): las 3 copias de la query "Reporte de       │
│  │                   Gestión - Ventas (-Consolidado-) REPUESTOS v1" en OUQR (LESA/RUTA6/MMSA)     │
│  │                   hardcodeaban el esquema "LESA" → correrla contra RUTA6 o MMSA devolvía       │
│  │                   SIEMPRE datos de LESA → cada factura triplicada con CompanyDB=LESA/RUTA6/    │
│  │                   MMSA (ej. DocEntry 166840, Benelli, GOMA PALANCA CAMBIOS → aparecía como     │
│  │                   RUTA6=MAGNY). RUTA6 == MAGNY (jerga del negocio, aclarado por el usuario).   │
│  ├─▶ SOLUCIÓN FINAL (elegida por el usuario): corregir la query EN SAP. El equipo de SAP         │
│  │                   aplicó manualmente en Query Manager/OUQR: copia RUTA6 → esquema "RUTA6"      │
│  │                   (41 prefijos) y copia MMSA → "MMSA"; LESA quedó tal cual. La cuenta ETL no   │
│  │                   tiene UPDATE en OUQR ("insufficient privilege", coherente con la nota       │
│  │                   previa 2026-08-14 bicicletas). Backup del SQL original en                    │
│  │                   /tmp/opencode/backup_sap_ouqr/ (NO versionar).                              │
│  ├─▶ VERIFICACIÓN FINAL por empresa: LESA 77.809 / RUTA6 6.312 / MMSA 58.515 (total 142.636).    │
│  │                   DocEntry 166840 solo existe en LESA (15 líneas, todas LESA). JSON en Drive  │
│  │                   verificado: 142.636 records, CompanyDB dist: LESA 77809 / RUTA6 6312 /      │
│  │                   MMSA 58515.                                                                 │
│  ├─▶ DESTINO DRIVE (cambio 2026-10-08): upload_json_to_drive() ahora apunta a                      │
│  │                    drive_folder_id 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y = carpeta "Repuestos"    │
│  │                    (ES un Shared Drive, driveId 0ANUx5DL-qomfUk9PVA) → la SA SÍ pudo CREAR    │
│  │                    el archivo (run 2026-10-08 15:28: Reporte_Gestion_Ventas_REPUESTOS_v1.json │
│  │                    id 1BmyPqCTjgAgiTJXZ9anWgOFU-Bv-gxqq, 142.802 records; volúmenes por       │
│  │                    empresa DISTINTOS: LESA 78.000 / RUTA6 6.333 / MMSA 58.469, MELL [SKIP] —  │
│  │                    ya NO 77.764 idénticos como en la corrida 2026-09-10; el reporte SAP       │
│  │                    devuelve data propia por empresa).                                         │
│  └─▶ HISTÓRICO DESTINO (hasta 2026-10-08): folder 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk = MY DRIVE  │
│                      personal de javier.truck@laemilia.com.ar (NO Shared Drive): la Service       │
│                      Account NO podía CREAR archivos nuevos ahí (403 storageQuotaExceeded         │
│                      "Service Accounts do not have storage quota") pero SÍ actualizar archivos    │
│                      existentes (como Asignaciones.json). Por eso Reporte_Gestion_Ventas_         │
│                      REPUESTOS_v1.json (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT) fue creado MANUAL    │
│                      por el usuario en esa carpeta y el runner lo actualizaba OK. Ese archivo     │
│                      viejo NO pudo trashes (403, owner alejandro.abeijon@laemilia.com.ar,         │
│                      canTrash=false) pero removeParents lo sacó de Asignaciones (204) → sin       │
│                      parents ya no es accesible (GET 404) y Asignaciones ya NO lo contiene.       │
│  scripts/pendientes_entrega_motos_jt_runner.py (2026-09-28; clon 1:1 de                           │
│  gestion_ventas_repuestos_runner.py):                                                             │
│  ├─▶ get_query_from_manager(empresa, query): ¿None? → log "[SKIP] {empresa}: query no             │
│  │                   encontrada" → continue. Verificado (2026-09-28): la query                    │
│  │                   "PENDIENTES DE ENTREGA MOTOS_JT" existe SOLO en LESA y RUTA6 (2/4,            │
│  │                   igual que "PENDIENTES DE ENTREGA" de contables) → MELL/MMSA se saltan.       │
│  ├─▶ Loop multi-empresa (patrón gestion_ventas_repuestos, IDÉNTICO): EMPRESAS LESA/RUTA6/         │
│  │                   MELL/MMSA chunk 5000; CompanyDB = empresa real; transform_global;            │
│  │                   union dedup de columnas; upload_json_to_drive(). NO crea tablas PG,          │
│  │                   NO usa transformer local. LOCK_EXPIRATION_MINUTES = 15 con expiración        │
│  │                   por edad (replica lib/etl_cli.py; ver Sección 4).                            │
│  ├─▶ CORRIDA MANUAL 2026-09-28: 848 filas (LESA 591 + RUTA6 257), [SKIP] MELL/MMSA,               │
│  │                   duración 6.5s. JSON actualizado en Drive (archivo EXISTENTE, id              │
│  │                   1JIUG9n2LQOPR3SkORM1kE7fOgl66dOSu, creado manualmente por el usuario en el   │
│  │                   MY DRIVE — la SA no puede crear archivos nuevos, solo actualizarlos).        │
│  └─▶ No se valida (main_validador.py excluye tableros export-only tipo runner).                   │
│                                                                                                   │
│  scripts/pendientes_repuestos_runner.py (2026-10-08; hermana de la familia de runners            │
│  export-only JSON):                                                                             │
│  ├─▶ get_query_from_manager(empresa, query): ¿None? → log "[SKIP] {empresa}: query no             │
│  │                   encontrada" → continue (salvaguarda genérica).                              │
│  ├─▶ MELL EXCLUIDA del loop por decisión de negocio (Javi Truck: MELL no tiene repuestos):        │
│  │                   EMPRESAS = LESA/RUTA6/MMSA (3 empresas). La query "Pendientes Repuestos -     │
│  │                   OV+OFV+REM" SÍ existe en las 4 empresas (fue creada en MELL después del      │
│  │                   2026-10-08), pero el ETL NO la consulta en MELL (no se borra de SAP: la SA    │
│  │                   no tiene UPDATE/DELETE en OUQR y sería destructivo).                          │
│  ├─▶ Loop multi-empresa (patrón gestion_ventas_repuestos, IDÉNTICO): EMPRESAS LESA/RUTA6/         │
│  │                   MMSA chunk 5000; CompanyDB = empresa real; transform_global;                  │
│  │                   union dedup de columnas; upload_json_to_drive(). NO crea tablas PG,          │
│  │                   NO usa transformer local. LOCK_EXPIRATION_MINUTES = 15 con expiración        │
│  │                   por edad (replica lib/etl_cli.py; ver Sección 4).                            │
│  ├─▶ CORRIDA 2026-10-08 16:49 (scheduler): JSON Pendientes_Repuestos_OV_OFV.json CREADO por       │
│  │                   la SA en el Shared Drive "Repuestos" (id 1TtQ-Tp1VvFGbO783w5lNYbGPSL-       │
│  │                   3XsFC), 5.197 records: LESA 3.733 / RUTA6 584 / MMSA 880 (MELL [SKIP]        │
│  │                   porque en esa fecha la query no existía).                                    │
│  ├─▶ CORRIDA 2026-11-02 13:21 (manual): 6.645 filas (LESA 4.444 + RUTA6 768 + MMSA 1.433),        │
│  │                   sin MELL, 8.8s; JSON actualizado en el Shared Drive "Repuestos".             │
│  ├─▶ CORRIDA 2026-11-04 (manual, tras renombrar la query a "Pendientes Repuestos - OV+OFV+REM"):  │
│  │                   6.756 filas (LESA 4.495 + RUTA6 791 + MMSA 1.470), sin MELL; JSON           │
│  │                   actualizado OK en el Shared Drive (archivo EXISTENTE id 1TtQ-                  │
│  │                   Tp1VvFGbO783w5lNYbGPSL-3XsFC); file_name SIN cambios a propósito.            │
│  └─▶ No se valida (main_validador.py excluye tableros export-only tipo runner).                   │
│                                                                                                   │
│  scripts/asignaciones_repuestos_runner.py (2026-11-11; clon de pendientes_repuestos_runner.py):  │
│  ├─▶ config sin table_name (export-only): query = "Qy Asignaciones (OV + Ofertas) - REPUESTOS      │
│  │                   (json)" (DESDE 2026-11-24; antes "-  REPUESTOS", con DOBLE espacio en         │
│  │                   LESA/MMSA y uno solo en RUTA6 → config desalineado: [SKIP] en MMSA/RUTA6),     │
│  │                   drive_folder_id = 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (Shared Drive            │
│  │                   "Repuestos", el mismo de gestion_ventas_repuestos/pendientes_repuestos),      │
│  │                   file_name = Qy_Asignaciones_OV_Ofertas_REPUESTOS.                             │
│  ├─▶ get_query_variants(): ¿el QName con espacios normalizados no coincide? → prueba variantes      │
│  │                   (re.sub(r"\s+", " ", ...)) para tolerar diferencias de espacios en el QName    │
│  │                   entre empresas → get_query_from_manager(empresa, variante). Queda como red de  │
│  │                   seguridad: desde el rename 2026-11-24 el nombre es idéntico en las 3.          │
│  ├─▶ EMPRESAS = LESA/RUTA6/MMSA (3; MELL se salta porque NO tiene la query en su Query Manager).  │
│  ├─▶ Loop multi-empresa: chunk 5000, CompanyDB = empresa real, transform_global, union dedup de    │
│  │                   columnas, upload_json_to_drive(). NO crea tablas PG, NO usa transformer local. │
│  │                   LOCK_EXPIRATION_MINUTES = 15 con expiración por edad (ver Sección 4).         │
│  ├─▶ MATIZ LESA: el nombre nuevo resuelve a la query de la carpeta REPUESTOS (QCategory 37;       │
│  │                   filtra T90."SeriesName" = 'VTA REP', menos columnas) → LESA 4.008 (antes      │
│  │                   ~4.754 con la query vieja de "Sistemas Motomel", QCategory 30, que sigue      │
│  │                   existiendo con el nombre viejo y SQL distinto pero ya no se usa).              │
│  └─▶ CORRIDA 2026-11-24: 6.445 filas (LESA 4.008 + RUTA6 974 + MMSA 1.463), exit=0, ~8.5s; JSON    │
│                     actualizado en Drive (file ID 1PV5O3a5gC8kVnOjpYWx5frzwzmhEC4bt; el viejo      │
│                     1t8u4QKPDmkBJgj9BsZmqpj8cc830CVIz a papelera). No se valida                  │
│                     (main_validador.py excluye runners export-only).                              │
│                                                                                                   │
│  lib/ad_conn.py (2026-11-03, NUEVO — backfill AD manual; NO scheduler):                          │
│  ├─▶ load_ad_config(): lee conf/ad.env → AD_SERVERS (lista por coma), AD_PORT (default 636),      │
│  │                   AD_USE_SSL (true), AD_START_TLS (false), AD_BASE_DN (opcional), bind,        │
│  │                   AD_PAGE_SIZE (1000), AD_TIMEOUT (15).                                        │
│  ├─▶ get_connection(host): ldap3.Server(use_ssl) → Connection(SIMPLE) → ¿start_tls Y no SSL? →    │
│  │                   start_tls() → ¿bind()? NO → RuntimeError (el caller reintenta 2x, sleep 1)   │
│  │                   → ¿AD_BASE_DN definido? SÍ: usarlo; NO: server.info.other                    │
│  │                   ['defaultNamingContext'] (si falta → RuntimeError).                          │
│  └─▶ paged_search()/count_objects(): loop con paged_size + paged_cookie; ¿result['description']    │
│                      != 'success'? → RuntimeError (el conteo valida el resultado).                │
│                                                                                                   │
│  lib/etl_ad_activity.py (2026-11-03, NUEVO):                                                      │
│  ├─▶ fetch_directory(cfg, servers, start, end, include_all): POR CADA DC: bind (2 intentos) →     │
│  │                   paged_search(usuarios person/user, NO computer) + paged_search(equipos         │
│  │                   objectClass=computer) → consolida por distinguishedName.                       │
│  │                   lastLogon: MAX entre DCs + last_logon_dc (NO se replica → hay que consultar   │
│  │                   los 4 DCs); logonCount: MAX + SUMA; badPwdCount: MAX; lastLogonTimestamp /    │
│  │                   pwdLastSet / badPasswordTime / lockoutTime / whenChanged: MAX.                │
│  │                   Fechas FILETIME (100ns desde 1601) / GeneralizedTime (YYYYMMDDHHMMSS) / ISO    │
│  │                   → UTC; <=1601 o >=9999 → NULL.                                                │
│  │                   Señales (flag si CUALQUIER DC tuvo el valor en [start,end)):                   │
│  │                   last_logon_oct, last_logon_ts_oct, bad_pwd_oct, lockout_oct,                  │
│  │                   pwd_change_oct, changed_oct. Descartar sin objectGUID; dedupe por objectGUID.  │
│  │                   ¿include_all? NO → solo filas con activity_signals NO vacía.                   │
│  ├─▶ load_to_pg(): get_pg_engine() (conf/activity_user.env) → with engine.begin(): DROP TABLE      │
│  │                   ad_users_oct2026, ad_computers_oct2026, ad_actividad_oct2026 → DDL + CONSOLIDATED_DDL
│  │                   (CREATE TABLE AS SELECT UNION ALL + índice sam_account_name) → to_sql(append,       │
│  │                   psql_insert_copy, chunksize 1000) → INSERT ad_extract_run (ok/partial).        │
│  │                   Excepción → ROLLBACK; nueva transacción recrea DDL e INSERT status='error'     │
│  │                   (auditoría) y RE-LANZA → carga atómica.                                       │
│  └─▶ LÍMITE: LDAP NO entrega 4624/4625/4634, sesiones RDP ni accesos a shares; solo estado de     │
│      cuentas + aproximación de último acceso (lastLogonTimestamp granularidad ~9-14 días).        │
│                                                                                                   │
│  scripts/ad_activity_backfill.py (2026-11-03, NUEVO — one-shot manual; NO etl_cli/scheduler):    │
│  ├─▶ args: --check (bind+conteo por DC; exit 0 solo si TODOS OK) → --dry-run (extrae y resume,     │
│  │                   NO carga) → --from/--to (default 2026-10-01/2026-10-31, hora ART UTC-3) →     │
│  │                   --servers → --include-all → --sample N → --validate.                         │
│  ├─▶ guard de rango: esta versión escribe tablas *_oct2026 → start/end DEBEN caer dentro de        │
│  │                   octubre 2026; si no → exit 2.                                               │
│  └─▶ lock propio .locks/etl_ad_activity.lock (check PID vivo + O_EXCL; release solo si el PID     │
│                      es el propio) → finally libera. Logs por stdout (etl_logger), NO cron_*.log.  │
│                                                                                                   │
│  ╔═══════════════════════════════════════════════════════════════════════════════════════════╗   │
│  ║  DEUDAS TÉCNICAS (2026-08-03): use_checkpoint NO implementado (flag en config, sin lógica);  ║   │
│  ║  fix_date_columns_in_db nunca se llama (fechas quedan en TEXT en PostgreSQL); configs         ║   │
│  ║  config de compras quedó UTF-8 el 2026-12-10 (antes latin-1); gestioncompras ya UTF-8 (2026-08-14)  ║   │
│  ║  (2026-08-06) manejo de credenciales RESUELTO: secretos hardcodeados removidos de 11 archivos;   ║   │
│  ║  ahora SOLO en conf/*.env y monitor/.env (load_dotenv('conf/*.env') + os.getenv).                 ║   │
│  ║  (2026-08-13) FIX validador APLICADO: crash por columnas duplicadas RESUELTO. lib/validador_     ║   │
│  ║  sap.py: nuevo helper _series(df,col) toma la 1ra ocurrencia (iloc[:,0]) cuando df[col] devuelve ║   │
│  ║  DataFrame (coherente con etl_sap.py columns.duplicated() keep='first'); classify_columns dedupe ║   │
│  ║  con dict.fromkeys(df.columns); aggregate_sap_data/sum_columns_from_df/ get_numeric_columns_     ║   │
│  ║  from_df usan _series. main_validador.py: dedupe df_sap .loc[:,~dup] antes de classify_columns/  ║   │
│  ║  pd.concat (InvalidIndexError) y _process_sheets_validation idem (endurecimiento preventivo).   ║   │
│  ║  main_validador.py contables COMPLETA (72 cols validadas, 11 diffs pre-existentes ajenos);      ║   │
│  ║  contables trazabilidad TODO COINCIDE (10 cols); py_compile OK; code-guardian sin FAILs.        ║   │
│  ║  Pendientes NO bloqueantes: DIF "Informe de Auditoria de Stocks" (PG 170 filas < SAP) y         ║   │
│  ║  "Ofertas de Venta"; queries[2].table_name con espacio final ("Informe Ofertas de Venta_        ║   │
│  ║  Reporte ") — consistente en el repo pero frágil.                                               ║   │
│  ║  (2026-08-13) TABLERO contables + DEPC: depc_queries Pedidos en contables/config.json (tabla    ║   │
│  ║  "Pedidos" 1.980 filas + vista Pedidos_Detalle en DB contables); scheduler + contables_depc     ║   │
│  ║  (14400s/prio3, log cron_contables_depc.log); watcher ContablesDepcWatcher (FUENTE              ║   │
│  ║  contables_depc); guard passthrough _is_depc_pedidos() en tableros/contables/transformer.py     ║   │
│  ║  (evita build_ofertasvsobjetivos/fill_numeric sobre data DEPC); carros se conserva intacto      ║   │
│  ║  (2026-08-13) NUEVA TABLA SIOMAA ofertasvsobjetivosConsolidados (~525 filas, 14 marcas):       ║   │
│  ║  transform_fn build_ofertasvsobjetivosConsolidado() en transformer.py consolida                ║   │
│  ║  ofertasvsobjetivos (LESA) + ofertasvsobjetivosMagny (RUTA6) agrupando por marca+mes; entry    ║   │
│  ║  en siomaa_queries (source_table=ofertasvsobjetivos). Se regenera cada corrida contables_siomaa║   │
│  ║  (full replace). Verificado: 525 filas = 431+94, 0 diffs vs unión de fuentes.                  ║   │
│  ║  (comparten esquema, DBs distintas); validado: main_validador.py contables Pedidos →            ║   │
│  ║  TODO COINCIDE (API=PG=1975 a 2026-08-12; ID/TOTAL/CANTIDAD_UNIDADES OK).                       ║   │
│  ║  (2026-08-14) VALIDADOR ÚNICO: main_validador.py reescrito completo (~810 líneas, 1 solo        ║   │
│  ║  archivo) fusiona y ELIMINA lib/validador_sap.py + lib/validador_pg.py; cubre las 6 fuentes     ║   │
│  ║  (SAP/Sheets/DEPC/SQL Server/SQLite/Siomaa); SUM por columna + row count vs PG (totales,        ║   │
│  ║  NO por empresa); coerción numérica (numéricos como texto '$1.234,56'); corrige asimetría       ║   │
│  ║  DocDate SAP (>=2021-06-01 igual que PG), row-count DEPC (full = DIF real, fallback 30d =       ║   │
│  ║  informativo) y Sheets preserve_case. tableros/transportes/app.py ELIMINADO (legacy huérfano,   ║   │
│  ║  sin referencias; transportes usa config.json vía main.py). Regla de oro Git: NUNCA commit/     ║   │
│  ║  push sin aprobación humana (repo Gitea aabeijon/ETL, rama master).                             ║   │
│  ║  (2026-08-14) FIX CONTABLES TRANSFORMER: fill_numeric_empty_values() usaba 'nc' como SUBSTRING →  ║   │
│  ║  convertía a '0.0' columnas TEXTO: "Cuenta de Existencias" (1.1.06.3.02.004), "Currency",       ║   │
│  ║  "Referencia 2/3 (Cabecera/Fila)", "U_Financieros"; solo matcheaba "Descuento Financiero"      ║   │
│  ║  Fix: r'\bnc\b' (regex word-boundary) + 'descuento' en numeric_patterns + any(re.search(...))   ║   │
│  ║  Verificado: Cuenta de Existencias/Currency texto; Descuento Financiero/Importe numéricos.     ║   │
│  ║  Detectado por log-diagnostician al ver SUM=0 en Cuenta de Existencias (Auditoria de Stocks).  ║   │
│  ║  (2026-08-14) HARDENING VALIDADOR: validate_sqlserver() envuelve fetch+validate en try/except →║   │
│  ║  query rota ('Stock Actual' → tabla inventario inexistente en VKM_PROD) marca "no_validada" y NO║   │
│  ║  tumba la corrida (antes crash pymssql). Verificado: main_validador.py contables sqlserver     ║   │
│  ║  OK con "No validadas: 1". fetch_siomaa_df() ahora usa requests.get(url, params={...}) (antes  ║   │
│  ║  concatenaba &Password= en la URL) y redacta el password en error: str(e).replace(pwd,'***')   ║   │
│  ║  → sin leak de secrets a logs (hallazgo code-guardian, Regla 5 sin secrets).                  ║   │
│  ║  (2026-08-14) TICKET bicicletas incremental CAÍDO (NO arreglado): config incremental.date_column║   │
│  ║  "TaxDate" pero el SELECT de 'Informe de Facturación - UN Bicicletas' emite DocDate → PG sin   ║   │
│  ║  columna TaxDate → DELETE del dedup falla con UndefinedColumn desde 2026-07-28 (cada corrida   ║   │
│  ║  horaria FIN exit=1). Se intentó "exponer TaxDate" editando OUQR de SAP (LESA/MELL/MMSA): el   ║   │
│  ║  usuario SAP del ETL no tiene UPDATE (error 258). Decisión humana: dejar como ticket.          ║   │
│  ║  Alternativas futuras: (a) SAP Query Manager admin (diff ya listo: T0."TaxDate"/T90."TaxDate" a║   │
│  ║  SELECT externo + 2 subqueries + GROUP BY, 8 ocurrencias) o (b) date_column → "DocDate".      ║   │
│  ║  (2026-08-14) VALIDACIÓN GLOBAL: TODO COINCIDE finanzas/repuestos/unificacion/vinnes/carros;  ║   │
│  ║  DIF transitorios (stock en vivo vs última carga PG) en asignaciones/bicicletas/calidad/lys/  ║   │
│  ║  transportes/vendedores/ventas/tiers/series_retenidas_y_en_proceso/siomaa (0.12% row); DIF    ║   │
│  ║  reales investigados: contables Ofertas (~30% menos PG; query nueva en MELL/MMSA → próximo full║   │
│  ║  la resuelve), compras (PG 0 = race transitorio del rebuild DROP/CREATE/COPY horario), Gastos ║   │
│  ║  Fijos (asimetría de ventanas RefDate vs DocDate), PENDIENTES DE ENTREGA (query de estado,   ║   │
│  ║  time-sensitive). sync_history.db congelada en 2026-07-01 (backend de monitoreo no corre).   ║   │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════╝   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║  ⚠ (2026-09-08) CONTABLES — resumen del día (cierre): config.json reescrito a UTF-8             ║
║  (mtime 2026-09-01 13:46) → 'Informe Ofertas de Venta_Reporte x Línea (Todas las UN -           ║
║  Sin Filtros)' resolvió 'No se encontraron columnas' (etl_sap.py:239) → tabla PG al día         ║
║  (max DocDate 2026-09-08). BACKFILL EJECUTADO (2026-09-08): full de 'Informe Ofertas de         ║
║  Venta_Reporte ' → 410.746 filas (1m 4s); gap de agosto cubierto (08-25..08-29 con datos).      ║
║  Expectativa 90.000 ≠ esta consulta: con datos completos agosto 2026 = ~13.216 uds               ║
║  (LESA 9.911 / RUTA6 3.305) → la medida consultada era otra (aclarar en Metabase).              ║
║  'PENDIENTES DE ENTREGA' y 'Trazabilidad Entregas / FC - Motos' dan 2/4 porque NO               ║
║  existen en MELL/MMSA (preexistente, NO bug de encoding). PENDIENTES DE ENTREGA:                ║
║  transformer rellena 'Modelo Planeamiento'/'Código Planeamiento' vacíos con                     ║
║  'SIN MODELO PLANEAMIENTO'/'SIN CÓDIGO PLANEAMIENTO' (las CREA si RUTA6 no las trae:             ║
║  20 cols LESA vs 16 RUTA6). Full: 3.125 filas (LESA 2.325 + RUTA6 800), 0 vacíos.               ║
║  Los 2 nombres U+FFFD quedaron CORREGIDOS (ver Sección 9). Cambios commiteados a Gitea          ║
║  con OK humano (4576e17/68ada31/01d7b69 → origin/master, 2026-09-08).                          ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝

---

## 9. MAPA DE CADA ARCHIVO Y SU RESPONSABILIDAD

> **AMPLIADO 2026-11-26 — `ameller` híbrido (SAP + SQL Server / Programa de Producción):**
> - `tableros/ameller/config.json` — suma `sqlserver_queries` (1 driver SQL Server `"Programa de Producción por Línea"`, `connection: "imrp"`, `table_name: "programa_produccion_linea"`, `validate: false`). Sigue con las 4 `queries` SAP (5 desde 2026-11-27). Total entonces: 4 SAP + 1 SQL Server (hoy 5 + 1).
> - `tableros/ameller/transformer.py` (**NUEVO**) — `transform(df)` pass-through salvo df con exactamente `{SECTORESID, SECTORESNOM}`; en ese caso simula el Programa de Producción por sector (`QUERY_COLA_LOTES` + takts + feriados + paradas + puestos + motos en línea) y devuelve 27 columnas. Filtros opcionales `SECTOR_IDS`/`EXCLUDE_SECTOR_IDS` desde `conf/programa_produccion.env` (NO creado).
> - `lib/etl_sqlserver.py` — nuevo guard post-transformer: df `None`/vacío → `[WARN]` y NO dropea/recrea (`to_sql`), conserva la tabla.
> - `main_validador.py` — soporte `validate: false` en `sqlserver_queries` → `[SKIP - validate=false]` + no validada.
> - `scheduler.py` — job `programa_produccion` (600s/prio2/`timeout: 900`, `main.py ameller sqlserver` → `cron_ameller.log` compartido con `ameller` SAP). SCHEDULE 54→55; `scheduler_state.json` con la clave nueva.
> - `lib/etl_cli.py` / `lib/etl_sap.py` — sin cambios: `ameller sqlserver` usa `LOCK_MAP['ameller']` (`.locks/etl_sap.lock`) y `etl_sap.py` ya suma `sqlserver_queries` a `expected_tables` (protege `programa_produccion_linea` del `sync_database_tables` del job SAP).
> - `monitor/watchers/ameller.py` — sin cambios; al compartir `cron_ameller.log`, el `AmellerWatcher` atribuye las corridas de `programa_produccion` a `ameller` (WARN de monitoreo).
> - Verificación 2026-11-26: 5.146 filas / 27 columnas / 16.6s; SAP 2m35s y la tabla sobrevivió; validador 49 validadas + 1 no validada, TODO COINCIDE; 1ª corrida scheduler 10:36:34→10:36:54 exit 0.

> **AMPLIADO 2026-11-27 — `ameller`: 5ª query SAP + lock propio de `programa_produccion`:**
> - `tableros/ameller/config.json` — suma la 5ª `query` SAP `"Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas"` → `universo_cobranzas_apertura_valores_retenciones_ofertas` (full, sin incremental; 17 columnas con CompanyDB; 146.167 filas). Total del tablero: **5 SAP + 1 SQL Server**.
> - DB `ameller` — tabla nueva `universo_cobranzas_apertura_valores_retenciones_ofertas` (146.167 filas: LESA 96.853 · MMSA 35.611 · RUTA6 8.582 · MELL 5.121). `programa_produccion_linea` conservó sus 5.146 filas tras la carga SAP (protección `expected_tables`).
> - `lib/etl_cli.py` — `LOCK_MAP['programa_produccion'] = .locks/etl_programa_produccion.lock` (+ la regla `filter_arg == 'ameller' and args[1] == 'sqlserver' → lock_key='programa_produccion'`). LOCK_MAP **22→23**; `LOCK_MAP['ameller']` sigue en `.locks/etl_sap.lock` para SAP.
> - `main_validador.py` — sin cambios de código; la validación filtrada (`ameller "Universo de Cobranzas"`) dio TODO COINCIDE (7 columnas OK, 2 date SKIP, 0 no validadas).
> - `scheduler.py` — sin cambios: SCHEDULE sigue en **55** (la query nueva corre dentro del job `ameller`).
> - ⚠ El lock propio no resuelve la concurrencia dentro del scheduler (sincrónico): `programa_produccion` sigue esperando si el scheduler está ocupado con `sap_full`; ver §4.

> **NUEVO 2026-12-10 — tablero `compras`: 3 queries SAP en PostgreSQL y cadencia de 3 h:**
> - `tableros/compras/config.json` — **+1 query** (ahora 3) alineada con lo que `gestioncompras` ya exporta a Drive: `{"query": "Entrada de mercadería + Pedido+ Solped", "table_name": "Entrada_de_mercaderia_Pedido_Solped"}`. DB `compras` queda con `Promedio_dias_Circuito_Compras` (8.881 filas), `Promedio_dias_Circuito_Compras-SOLPED` (143) y la nueva (47.726 filas: LESA 39.850 · RUTA6 2.686 · MMSA 4.458 · MELL 732; 10 columnas con `CompanyDB`). Las 3 queries **no** tienen `[%0]/[%1]` → siempre FULL (`use_checkpoint: true` es inerte para SAP). `freshness_class: operativo` (SLO 6 h). El JSON quedó guardado en **UTF-8** (antes latin-1; deuda técnica de §8/§9 corregida).
> - `scheduler.py` — `compras_inc` pasa de `interval: 3600` a **`10800`** (3 h) para que las 3 tablas se refresquen juntas; sigue `priority: 3`, 24/7, `main.py compras sap` → `cron_compras.log`. **SCHEDULE sigue en 66** (no se agregó job). ⚠ El sufijo `_inc` es engañoso: el comando no lleva flag `incremental`, es un full con `atomic_refresh` (default `true` en `lib/etl_sap.py`, opt-out por query/config).
> - **No** se creó tabla espejo del JSON de Drive: `lib/etl_pg.py::sync_database_tables()` dropea toda tabla no declarada en el config y las vistas caerían con `DROP CASCADE`; los JSON siguen siendo responsabilidad de `gestioncompras` (export-only, 3600s).
> - Red de seguridad: `sap_full` (28800s) recorre `compras` completo igual que antes.
> - **Verificación 2026-12-10:** corrida manual `python main.py compras sap` (~50 s) con `[ATOMIC] ... Swap completado` en las 3 tablas y 0 `__stg` remanentes; `main_validador.py compras` → ROW COUNT 8.881 = 8.881 / 143 = 143 / 47.726 = 47.726, 14 columnas OK, 0 no validadas, **TODO COINCIDE**; `etl_freshness` con `last_status='ok'` y `rows_last` correcto en las 3.
> - ⚠ `compras` **no** está en `LOCK_MAP` (`lib/etl_cli.py`): corre protegido por el lock genérico del source (`main.py compras sap` → `etl_sap.lock`), así que una corrida manual concurrente con `sap_full` se salta con `[SKIP]`, pero no hay lock propio por tablero (igual que ventas/comex).

> **NUEVO 2026-12-07 — tablero `contables`: query "Iva compras LG" con 3 bajadas diarias (06/12/15):**
> - `tableros/contables/config.json` — `{"query": "Iva compras LG", "table_name": "iva_compras_lg", "atomic_refresh": true}`. Full (la query trae `[%0]/[%1]` sobre `DocDate`, 2021-06-01→hoy); `UNION ALL` de `OPCH` (FC/ND) y `ORPC` (NC), `CANCELED='N'`. **No** incremental: es una réplica de comprobantes contabilizados y los docs cancelados deben desaparecer; 98.038 filas y ~13 s de carga lo hacen barato. `atomic_refresh` (ya usado en `calidad`) evita la ventana sin tabla durante el refresh.
> - `scheduler.py` — jobs `contables_iva_compras_06`, `_12`, `_15` (`interval: 86400`, `priority: 3`, `window` 06-08 / 12-14 / 15-17, `timeout: 900`, `main.py contables sap "Iva compras LG"` → `cron_contables_iva_compras.log` COMPARTIDO); **SCHEDULE 62→65**. Se usaron ventanas de 2 h (no de 1 h) para tolerar demoras del scheduler sincrónico sin alertas falsas de "2x intervalo" ni corridas duplicadas.
> - `logrotate.conf` — bloque `/srv/etl/cron_contables_iva_compras.log`.
> - **Verificación 2026-12-07:** carga filtrada 98.038 filas en 12,9 s con swap atómico (staging eliminado); `main_validador.py contables "Iva compras LG"` → ROW COUNT 98.038 = 98.038, 6 columnas OK, **TODO COINCIDE**.
> - **Consumidor (fuera de nuestro alcance):** la app web de Carlos y el sync manual a Metabase. Clave técnica única = `(CompanyDB, "Tipo Doc", "Nro. Interno")`; `Comprobante` no es único (1.200 filas con nro `00000000` en importaciones).
> - **QA:** `py_compile` OK; 65 entradas sin duplicados; logrotate OK; corrida real + validador OK.

> **NUEVO 2026-12-07 — tablero `contables`: 2 queries de conciliaciones bancarias con job horario propio:**
> - `tableros/contables/config.json` — +2 `queries` full (sin `incremental`): `{"query": "Conciliaciones Bancarias: movimientos No Conciliados Extractos", "table_name": "conciliaciones_no_conciliados_extractos"}` (`OBNK` con `BankMatch='0'`; 29.912 filas: LESA 19.560 / RUTA6 1.398 / MELL 1.280 / MMSA 7.674) y `{"query": "Conciliaciones Bancarias: movimientos No Conciliados Mayores Contables", "table_name": "conciliaciones_no_conciliados_mayores_contables"}` (`JDT1+OACT` + subquery de cuentas `OBNK` + `OUSR`, `ExtrMatch='0'`; 127.815 filas: LESA 83.636 / RUTA6 921 / MELL 2.594 / MMSA 40.664). Sin `[%0]/[%1]` → snapshot full; **no** incremental (los ítems desaparecen al conciliarse, un append por fecha dejaría filas obsoletas).
> - `scheduler.py` — jobs `contables_conciliaciones_extractos` y `contables_conciliaciones_mayores` (`interval: 3600`, `priority: 3`, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_conciliaciones_extractos.log` / `cron_contables_conciliaciones_mayores.log`), insertados tras `contables_pendientes_lg`; **SCHEDULE 60→62**.
> - `logrotate.conf` — bloques para los 2 logs nuevos (daily, rotate 7, compress, missingok, notifempty).
> - **Verificación 2026-12-07:** cargas filtradas 29.912 filas (7,0 s) y 127.815 filas (17,9 s); `main_validador.py contables "<filtro>"` → ROW COUNT exacto y 5/7 columnas OK, **TODO COINCIDE** en ambas. En LESA/RUTA6 `OUQR` tiene el QName de Mayores duplicado (se toma la primera fila).
> - **QA:** sin cambios de código de carga; locks vía `etl_contables.lock`; nombres de job únicos y prioridades coherentes con el resto de contables.

> **NUEVO 2026-12-04 — tablero `contables`: 4 queries SAP nuevas (2 maestras + stock por lote/serie + pendientes de entrega LG) con job horario propio:**
> - `tableros/contables/config.json` — +3 `queries` full (sin `incremental`): `{"query": "Modelo y Codigo Planeamiento", "table_name": "Modelo_y_Codigo_Planeamiento"}` (solo LESA), `{"query": "Motos_Control Fletes", "table_name": "Motos_Control_Fletes"}` (LESA+RUTA6) y `{"query": "Stock por LOTES / SERIES", "table_name": "stock_por_lotes_series"}` (LESA 9.764 + RUTA6 3.041 = 12.805 filas; UNION ALL stock por lote OITM+OBTQ+OBTN / por serie OITM+OSRQ+OSRN con Quantity>0; 10 columnas) y `{"query": "Pendientes de entrega LG", "table_name": "pendientes_de_entrega_lg"}` (4 empresas, 11.053 filas: LESA 7.158 / RUTA6 1.752 / MELL 176 / MMSA 1.967; ORDR+RDR1 con OVs abiertas). Ninguna tiene columna de fecha → no admiten incremental y `contables_inc` (cada 5 min) las saltea (`[SKIP] no tiene configuración incremental`); antes solo se refrescaban en `sap_full` (8 h). El archivo se re-guardó en **UTF-8** (estaba en latin-1/ANSI).
> - `scheduler.py` — jobs `contables_planeamiento`, `contables_control_fletes`, `contables_stock_lotes` y `contables_pendientes_lg` (`interval: 3600`, `priority: 3`, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_planeamiento.log` / `cron_contables_control_fletes.log` / `cron_contables_stock_lotes.log` / `cron_contables_pendientes_lg.log`), insertados tras `contables_aging`; **SCHEDULE 56→60** (58 con los 2 primeros, 59 con stock_lotes, 60 con pendientes_lg).
> - `logrotate.conf` — bloques para los 4 logs nuevos (daily, rotate 7, compress, missingok, notifempty).
> - **Verificación 2026-12-04:** corrida full `python main.py contables` 09:57→10:23 (25m46s, exit 0): `Modelo_y_Codigo_Planeamiento` 2.139 filas y `Motos_Control_Fletes` 3.638 filas. `stock_por_lotes_series` cargada filtrada (12.805 filas, 4,8 s) y validada, y `pendientes_de_entrega_lg` cargada filtrada (11.053 filas, 5,5 s) y validada (`main_validador.py contables "Stock por LOTES / SERIES"` y `... "Pendientes de entrega LG"` → TODO COINCIDE en ambas). Verificado en `OUQR`: ninguna existe en MELL/MMSA.
> - **QA:** scheduler-auditor OK (nombres únicos, prioridades coherentes, 1 sola instancia del scheduler); code-guardian OK (sin cambios de carga; locks vía `etl_contables.lock`, sin secrets). ⚠ El scheduler es sincrónico: los jobs no corren mientras espera un pipeline largo. ⚠ TTL del lock subido 15→90 min (`lib/etl_cli.py`) porque la corrida full de contables (~26 min) y `sap_full` (51-60 min) lo superaban.

> **NUEVO 2026-11-27 — tablero `bicicletas_datos` (export-only SAP → Google Sheets, 10 pestañas):**
> - `tableros/bicicletas_datos/config.json` (**NUEVO**) — `use_checkpoint: true`; **10 entradas `querygsheet_sap`** (sin `table_name`, sin PG): todas con `gsheet: "1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo"` (folder Drive) y `file_name: "Bicicletas-Control Carga de Pedidos"` (spreadsheet ID `1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc`, el MISMO de `biciscargapedidos`), cada una a una pestaña `tab`: `Clientes UN Bicicletas_Atributos`, `Control OV_Zona y Subzona Bicicletas`, `Entrega por series BICICLETAS` (con `query_aliases: {"MMSA": "Entregas por Series BICICLETAS"}`), `Informe de Facturación - UN Bicicletas`, `STOCK x Almacén BICIS`, `Stock x Almacén REP y ACC`, `Carga de Pedidos Bicis - data` (query "Control Carga de Pedidos Bicis"), `STOCK x Almacén UN Bicicletas`, `Stock x Almacén Cubiertas Pirelli`, `Stock x Almacén DT SWISS` (tab "Stock x Almacén DT SWISS - MELL"). Sin `save_json`.
> - `lib/etl_sap.py` — **NUEVO soporte opcional `query_aliases`** en el branch `querygsheet_sap`: dict empresa→QName; `source_query = query_aliases.get(empresa, query_name)` antes de `get_query_from_manager` + log `[ALIAS]` cuando cambia. Default `{}` → no afecta a tableros sin la clave.
> - `scheduler.py` — job `bicicletas_datos` (`interval: 3600`, `priority: 3`, 24/7, `cmd: main.py bicicletas_datos` → `cron_bicicletas_datos.log`), insertado tras `biciscargapedidos_inc`; **SCHEDULE 55→56**; `scheduler_state.json` con la clave (quedó en 0.0).
> - `lib/etl_cli.py` — `LOCK_MAP['bicicletas_datos'] = .locks/etl_bicicletas_datos.lock` (**LOCK_MAP 23→24**). Lock propio; NO comparte el de `biciscargapedidos` pese a escribir en el mismo spreadsheet.
> - `logrotate.conf` — bloque `/srv/etl/cron_bicicletas_datos.log` (daily, rotate 7, compress, missingok, notifempty; `logrotate.conf:147`).
> - `monitor/watchers/bicicletas_datos.py` (**NUEVO**) — `BicicletasDatosWatcher(GsheetExportBaseWatcher)`, `FUENTE="bicicletas_datos"`, label `BICICLETAS DATOS`; reutiliza los `PATTERNS` de `crediticios.py` (`[EXPORT GSHEET] Procesando:` / `[GSHEET EXPORT] OK ... actualizado con N filas` / `[EXPORT GSHEET] OK ... - N filas` / `[ERROR]`). Registrado en `monitor/watchers/__init__.py` (`WATCHERS["bicicletas_datos"]`) y en `monitor/start_watchers.bat` (`cron_bicicletas_datos.log`); **WATCHERS 35→36**. ⚠ El proceso del watcher NO está corriendo: requiere relanzar `start_watchers`.
> - `docs/AGENTS.md` — §4 (lista de logs incluye `cron_bicicletas_datos.log`) y §8.1 (SCHEDULE 56, fila y nota del job).
> - **Resultado producción 2026-11-27:** 10 pestañas, **215.109 filas**, 2m58s, exit 0 (conteos por pestaña/empresa en §3.14). El spreadsheet quedó con **77 pestañas** (DATA 0 + 66 YYYY-MM 1-66 + 10 nuevas 67-76), ~6,1M celdas (<10M). Prueba previa en spreadsheet temporal: 10 tabs OK, idempotencia y CompanyDB; temporal a la papelera.
> - **QA:** code-guardian PASS (WARN: duplicación intencional de Control Carga; guard 10M por spreadsheet a monitorear; label PG cosmético del watcher), config-guardian PASS, scheduler-auditor PASS (sin locks/zombies).

> **NUEVO 2026-11-11 — tablero `asignaciones_repuestos` (runner export-only SAP → JSON en Drive); query renombrada 2026-11-24:**
> - `tableros/asignaciones_repuestos/config.json` — SOLO `query` / `drive_folder_id` / `file_name` (sin `table_name`, sin PostgreSQL, sin `transformer.py`): query `"Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)"` (renombrada en SAP y en el config el 2026-11-24; antes `"-  REPUESTOS"` con doble espacio en LESA/MMSA), carpeta `1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y` ("Repuestos", Shared Drive), archivo `Qy_Asignaciones_OV_Ofertas_REPUESTOS.json`.
> - `scripts/asignaciones_repuestos_runner.py` — clon de `scripts/pendientes_repuestos_runner.py`; `EMPRESAS = LESA/RUTA6/MMSA` (MELL no tiene la query), `CompanyDB` por chunk, `transform_global`, `upload_json_to_drive()`; lock propio `.locks/etl_asignaciones_repuestos.lock` (pid|timestamp, 15 min), NO usa `etl_sap.lock`; `get_query_variants()` tolera diferencias de espacios en el QName. ⚠ Discrepancia menor: el docstring del runner todavía menciona el nombre viejo y el tema del doble espacio (el código funciona igual, porque el nombre ahora es exacto).
> - `scheduler.py` — job `asignaciones_repuestos` (3600s/prio3, `python scripts/asignaciones_repuestos_runner.py` → `cron_asignaciones_repuestos.log`), insertado tras `pendientes_repuestos` (SCHEDULE real 52; ver §1 y §2.1).
> - `logrotate.conf` — bloque `/srv/etl/cron_asignaciones_repuestos.log` (daily, rotate 7, compress, missingok, notifempty).
> - `cron_asignaciones_repuestos.log` — log del runner (sin watcher de monitoreo).
> - Corrida 2026-11-24 (manual, nombre nuevo): 6.445 filas (LESA 4.008 + RUTA6 974 + MMSA 1.463), exit=0, ~8.5s; JSON actualizado en el Shared Drive "Repuestos" (file ID 1PV5O3a5gC8kVnOjpYWx5frzwzmhEC4bt; el viejo 1t8u4QKPDmkBJgj9BsZmqpj8cc830CVIz quedó en papelera). Referencia previa (2026-11-11): 7.892 filas (LESA 5.372 + RUTA6 807 + MMSA 1.713). `scheduler_state.json` ya tiene la clave `asignaciones_repuestos`.
> - ⚠ `python main.py asignaciones_repuestos` NO ejecuta el pipeline (export-only sin `queries`): el entrypoint es el runner o el scheduler.

> **NUEVO 2026-11-05 / AMPLIADO 2026-11-20 / HÍBRIDO 2026-11-26 — tablero `ameller`:**
> - `tableros/ameller/config.json` — configuración SAP-only full load con **4 queries** (2026-11-20; 5 desde 2026-11-27): "Historia de Cta. Cte." → `historia_de_cta_cte` (4 empresas) e "Ingreso de cheques" → `ingreso_de_cheques` (2026-11-16; solo LESA, RUTA6/MELL/MMSA se omiten sin error) + "BANCOS - Universo cobranzas (Agrupado - Créditos)" → `bancos_universo_cobranzas_agrupado_creditos` (4 empresas; 19 columnas con CompanyDB; params `[%0]/[%1]` sobre `DocDate`; 69.972 filas) y "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL." → `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` (4 empresas; 59 columnas con CompanyDB; params sobre `DocDate`; 446.310 filas). `use_checkpoint: true`; sin incremental (sin transformer local hasta 2026-11-26). Tablas en DB `ameller` (carga 2026-11-20): `historia_de_cta_cte` (368.879 filas), `ingreso_de_cheques` (81.235 filas, 4 columnas: CheckNum/CheckDate/CheckSum/CompanyDB), `bancos_universo_cobranzas_agrupado_creditos` (69.972 filas) y `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` (446.310 filas). **2026-11-26:** el tablero pasa a HÍBRIDO; el config suma `sqlserver_queries` (1 driver SQL Server `"Programa de Producción por Línea"`, `connection: "imrp"`, `sql` sobre `dbo.SECTORES`, `table_name: "programa_produccion_linea"`, `validate: false`) → 4 SAP + 1 SQL Server (hoy 5 SAP + 1 SQL Server).
> - `tableros/ameller/transformer.py` (NUEVO 2026-11-26) — pass-through para SAP; si el df trae exactamente `{SECTORESID, SECTORESNOM}` calcula el Programa de Producción por sector (cola de lotes + takts + feriados + paradas + puestos + motos en línea; simulación portada de `ReciboProd`) → 27 columnas. Filtros opcionales `SECTOR_IDS`/`EXCLUDE_SECTOR_IDS` desde `conf/programa_produccion.env` (NO creado).
> - `monitor/watchers/ameller.py` — `AmellerWatcher(_NuevoSapBase)`, `FUENTE="ameller"`, label `AMELLER`.
> - `monitor/watchers/__init__.py` — import + registro `"ameller": AmellerWatcher` (34 watchers).
> - `lib/etl_cli.py` — `LOCK_MAP['ameller'] = .locks/etl_sap.lock` (comparte el lock genérico SAP). **2026-11-27:** LOCK_MAP suma `programa_produccion` (lock propio) → **23 entradas**; `ameller` SAP sigue en `etl_sap.lock`.
> - `scheduler.py` — job `ameller` (3600s/prio3, `main.py ameller sap` → `cron_ameller.log`), insertado tras `control_stock` (SCHEDULE 49→50). **2026-11-26:** + job `programa_produccion` (600s/prio2/`timeout: 900`, `main.py ameller sqlserver` → mismo `cron_ameller.log`), contiguo a `ameller`; SCHEDULE 54→55.
> - `logrotate.conf` — bloque `/srv/etl/cron_ameller.log` (daily, rotate 7, compress, missingok, notifempty).
> - `monitor/start_watchers.bat` — `start_watcher ameller "/srv/etl/cron_ameller.log"` (33→34 watchers).
> - `cron_ameller.log` — log del pipeline (logrotate: daily, rotate 7, compress, missingok, notifempty; `logrotate.conf:171`).

> **NUEVO 2026-11-04 / ACTUALIZADO 2026-11-05 — tablero `control_stock`:**
> - `tableros/control_stock/config.json` — configuración SAP-only full load (query "Stock x almacén motos" —antes "Almacenes de Tránsito: control de stock"— → tabla `control_stock`; JSON en latin-1). Solo LESA/RUTA6 tienen la query; MELL/MMSA se saltean en silencio.
> - `monitor/watchers/control_stock.py` — `ControlStockWatcher(_NuevoSapBase)`, `FUENTE="control_stock"`, label `CONTROL STOCK`.
> - `cron_control_stock.log` — log del pipeline (logrotate: daily, rotate 7, compress, missingok, notifempty).

> **NUEVO 2026-11-24 (actualizado post-agenda) — tablero `dario_gomez` (híbrido SAP + Siomaa, agendado):**
> - `tableros/dario_gomez/config.json` — `use_checkpoint: true`; **6 queries SAP** + **1 `siomaa_query`**; UTF-8. SAP (todas existen SOLO en LESA/RUTA6; MELL/MMSA skip silencioso): "PENDIENTES DE ENTREGA" → `PENDIENTES_DE_ENTREGA` (full), "INFORME DE VENTAS" → `informe_de_ventas` (incremental lookback 2 / `DocDate`), "Qy Asignaciones (OV + Ofertas)" → `qy_asignaciones_ov_ofertas` (full), "INFORME DE FACTURACION" → `informe_de_facturacion` (full), "Detalle de VINES Entregados" → `detalle_de_vines_entregados` (incremental lookback 2 / `dlvryDate`), "Stock x Almacén Motos" → `Stock_x_Almacen_Motos` (full). Siomaa: `Patentamientos` → `patentamientos` (`source_table: patentamientos`, `source_db: siomaa`, sin incremental → copia full).
> - DB `dario_gomez` — **7 tablas** (carga 2026-11-24): `PENDIENTES_DE_ENTREGA` (3.344), `informe_de_ventas` (159.554), `qy_asignaciones_ov_ofertas` (2.110), `informe_de_facturacion` (132.757), `detalle_de_vines_entregados` (549.820), `Stock_x_Almacen_Motos` (1.805) y `patentamientos` (3.268.420; = `siomaa.patentamientos`).
> - `scheduler.py` — job `dario_gomez` (86400s/prio3, ventana 02:00-06:00, `timeout: 900`, `main.py dario_gomez` → `cron_dario_gomez.log`), insertado tras `siomaa`; SCHEDULE 53→54. Se eligió 02-06 para correr después de `siomaa` (~01:03-01:06) y `siomaa_full` (~00:10-00:40); el timeout 900 está alineado con la expiración de lock de 15 min de `etl_cli.py`. `scheduler_state.json` tiene `dario_gomez` en 0.0 (primera corrida en la próxima ventana 02-06).
> - `lib/etl_cli.py` — `LOCK_MAP['dario_gomez'] = .locks/etl_dario_gomez.lock` (22 entradas al agregarse; 23 desde 2026-11-27 con `programa_produccion`). Como el primer arg del CLI es el tablero (no un `source_filter`), el lock cubre `main.py dario_gomez`, `... sap` y `... siomaa`, manual y scheduler. Los jobs genéricos `sap_full`/`siomaa` usan `etl_sap.lock`/`etl_siomal.lock`, no este.
> - `logrotate.conf` — bloque `/srv/etl/cron_dario_gomez.log` (daily, rotate 7, compress, missingok, notifempty; `logrotate.conf:179`). El log todavía no existe: se crea en la 1ª corrida.
> - `monitor/watchers/dario_gomez.py` — `DarioGomezWatcher(_NuevoSapBase)`, `FUENTE="dario_gomez"`, label `DARIO GOMEZ`; registrado en `monitor/watchers/__init__.py` (34→35 watchers) y en `monitor/start_watchers.bat` (`start_watcher dario_gomez "/srv/etl/cron_dario_gomez.log"`). Emite SYNC_START/INICIO/EXTRAYENDO_SAP/CARGANDO_PG/FIN_EXITO; la copia Siomaa aparece como EXTRAYENDO_SAP con `[FUENTE: Siomaa]`. ⚠ El proceso del watcher NO está corriendo todavía: hay que relanzar `start_watchers` o iniciarlo a mano.
> - `docs/AGENTS.md` — §8.1 SCHEDULE 53→54, fila `dario_gomez` y nota de historial 2026-11-24.
> - Metabase DB id 265 "Dario_Gomez" sin cards/dashboards propios.
> - **`scheduler.py` (2026-12-18)** — 4 jobs parciales nuevos insertados tras `dario_gomez`: `dario_gomez_pendientes` (`main.py dario_gomez sap "PENDIENTES DE ENTREGA"`), `dario_gomez_asignaciones` (`... "Qy Asignaciones (OV + Ofertas)"`), `dario_gomez_ventas` (`... "INFORME DE VENTAS"`) y `dario_gomez_facturacion` (`... "INFORME DE FACTURACION"`): `interval: 14400` (4 h), `priority: 3`, `timeout: 900`, sin `window` (24/7), `log: cron_dario_gomez.log` COMPARTIDO y lock COMPARTIDO `etl_dario_gomez.lock`. SCHEDULE 66→70 (verificado por import de `scheduler.py`). `tableros/dario_gomez/config.json` NO cambió. Motivo: la API key Metabase "Dario_Gomez" (DB 265 → `dario_gomez`) consume las tablas 1105 `PENDIENTES_DE_ENTREGA`, 1106 `qy_asignaciones_ov_ofertas`, 1114 `informe_de_ventas` y 1115 `informe_de_facturacion` y reportaba atraso de 1 día; la card 5542 "Asignaciones" del dashboard 544 apunta a la DB 249 (`vendedores`, job horario `vendedores_inc`), no a 265. Los 4 jobs corren full por query (filtro de query del CLI) con `atomic_refresh`. Verificado manual 2026-12-18: PENDIENTES 3.398 / asignaciones 2.509 / ventas 162.282 / facturación 136.110, `etl_freshness.last_status='ok'` y validador TODO COINCIDE (7+16+5+11 columnas).
> - **`monitor/watchers/dario_gomez.py` (2026-12-18)** — sin cambios: ya monitorea `cron_dario_gomez.log`, que ahora recibe los 5 jobs; los 4 parciales aparecen como eventos de `dario_gomez` en el mismo stream.
> - ⚠ **Deuda:** el job dedicado duplica el full SAP que ya hacía `sap_full` (cada 8 h; `cron_sap.log` mostraba dario_gomez procesado a las 10:13) y la copia diaria de `patentamientos` que ya hacía el job genérico `siomaa`; costo medido del run dedicado ~4,5 min/día. Se mantiene por aprobación del usuario (log/watcher propios y corrida diaria determinística). Si el lock está ocupado, `etl_cli` sale 0 y el scheduler sella `last_run` (no reintenta hasta 24 h).
> - Validación `python main_validador.py dario_gomez` (2026-11-24): TODO COINCIDE, 48 columnas, 0 no validadas; `patentamientos` salteada por ser tabla derivada (verificada a mano 3.268.420 = 3.268.420).

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                         QUÉ HACE CADA ARCHIVO (Resumen 1 línea)                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  main.py                   ← Punto de entrada CLI, delega en lib/etl_cli.py::run()               │
│  main_validador.py         ← Validador ÚNICO reescrito completo (2026-08-14, ~810 líneas, 1 solo   │
│                              archivo): fusiona la lógica de lib/validador_sap.py + validador_pg.py │
│                              (ELIMINADOS). Valida las 6 fuentes de cualquier tablero: SAP (queries │
│                              vía lib/sap_conn), Google Sheets (google_sheets vía lib/gsheet_conn), │
│                              DEPC (depc_queries vía lib/depc_conn), SQL Server (sqlserver_queries │
│                              vía lib/sqlserver_conn, con `connection` por query default/imrp)   │
│                              SQLite (sqlite_queries directo), Siomaa                             │
│                              (siomaa_queries directo a la API). Compara SUM por columna numérica + │
│                              row count fuente vs PostgreSQL (tolerancia <0.01%); NO desglosa por   │
│                              empresa (compara totales); coerción numérica robusta                 │
│                              (_parse_local_number/to_numeric_series/is_numeric_column: detecta     │
│                              numéricos como texto '$1.234,56'/'1,234.56'); mantiene skip de        │
│                              sincro_date, queries solo-exportación (querygsheet_sap/queryexcel_sap)│
│                              tableros solo Drive (asignaciones_magny, stockmotos,              │
│                              gestion_ventas_repuestos, pendientes_repuestos,                   │
│                              pendientes_entrega_motos_jt) y                                    │
│                              siomaa_queries derivadas (source_table/source_db). Correcciones: SAP    │
│                              start_date = "20210601" (2026-10-30; antes 20200101) en fetch_sap_df  │
│                              y validate_sap, alineado con replace_sap_parameters → elimina falsos  │
│                              diffs en queries sin DocDate (Intercompany, Valuación); antes        │
│                              DocDate >= 2021-06-01; DEPC row-count: full = │
│                              DIF real, fallback 30d = informativo (antes invertido); Sheets        │
│                              clean_name(preserve_case=True) igual que el pipeline (2026-08-14).    │
│                              CLI sin cambios: <tablero|fuente> [query_filter]                      │
│                              HARDENING (2026-08-14): validate_sqlserver() try/except →             │
│                              query rota = "no_validada" sin tumbar la corrida ('Stock Actual'      │
│                              ref. tabla inventario inexistente en VKM_PROD; antes pymssql);       │
│                              fetch_siomaa_df() usa requests.get(url, params=...) y redacta        │
│                              password en errores (str(e).replace(pwd,'***')) → sin leak de        │
│                              secrets a logs (hallazgo code-guardian, Regla 5).                     │
│                              (2026-11-26) validate_sqlserver respeta `validate: false`: loguea    │
│                              "[SKIP - validate=false]" y suma a no validadas (ameller/            │
│                              programa_produccion_linea, tabla calculada por el transformer).       │
│                              (2026-10-27) FALSO POSITIVO carros: validate_depc() usa DEFAULT_      │
│                              BASE_URL (solo LESA) mientras PG tiene LESA+MAGNY → DIF reportado no  │
│                              es real; pendiente iterar dq["companies"] (ver Sección 8).            │
│  scheduler.py              ← Orquestador vía cron; run_shell con timeout por pipeline (3600s default, 7200s sap_full) + killpg del grupo; log() sin duplicar; check_lock PID-vivo; acquire_lock con O_EXCL y save_state atómico (tmp+os.replace) para no resetear el estado ante un corte (2026-12-09); dry-run no contamina estado (y desde 2026-12-11 escribe en cron_scheduler_dryrun.log, no en cron_scheduler.log); tick budget 55s→300s (2026-12-11: encadena más tareas por tick y elimina el hueco de ~1 min por tarea que dejaba atrás al final del SCHEDULE); SCHEDULE = 70 pipelines (2026-12-18: + dario_gomez_pendientes / dario_gomez_asignaciones / dario_gomez_ventas / dario_gomez_facturacion — 4 jobs parciales `main.py dario_gomez sap "<query>"` 14400s/prio3/timeout900/24-7 → cron_dario_gomez.log COMPARTIDO y etl_dario_gomez.lock COMPARTIDO con el job diario; 66→70; 2026-12-09: + freshness_check 3600s/prio3/timeout300 → cron_freshness.log — frescura por tabla vía etl_freshness + scripts/freshness_check.py; 2026-11-27: + bicicletas_datos — export-only 10 querygsheet_sap → pestañas del Sheet "Bicicletas-Control Carga de Pedidos", 3600s/prio3 → cron_bicicletas_datos.log; 55→56; 2026-11-26: + programa_produccion main.py ameller sqlserver 600s/prio2/timeout900 → cron_ameller.log compartido con ameller SAP; 54→55; 2026-11-24: + dario_gomez main.py dario_gomez FULL diario 86400s/prio3/ventana 02:00-06:00/timeout900 → cron_dario_gomez.log — 6 SAP LESA/RUTA6 + copia full Siomaa; insertado tras siomaa; 53→54; 2026-11-17: + calidad_series main.py calidad sap "Series" FULL 1800s/prio2/timeout900 (desde 2026-11-18; antes 3600s/prio3) → cron_calidad.log COMPARTIDO con calidad_inc/calidad_full — refresca cada 30 min solo las 2 tablas de Series, no toca transferencias; insertado tras calidad_full; 2026-11-05: + contables_aging main.py contables sap "Aging" FULL 3600s/prio3 → cron_contables_aging.log — 2 queries "Aging de clientes LG"/"Aging de proveedores LG" en 4 empresas (11.231 / 6.469 filas), snapshot a hoy, sin params → full DROP + recarga, insertado tras contables_balance; ⚠ conteo previo real 51 (doc decía 50: faltaba asignaciones_repuestos); + ameller main.py ameller sap FULL 3600s/prio3 → cron_ameller.log — SAP-only, query "Historia de Cta. Cte." en 4 empresas, sin params [%0]/[%1], 366.196 filas / 15 columnas; insertado tras control_stock; 2026-11-04: + control_stock main.py control_stock sap FULL 3600s/prio3 → cron_control_stock.log — SAP-only, query "Stock x almacén motos" (2026-11-05, ex "Almacenes de Tránsito: control de stock"), SOLO LESA/RUTA6 (MELL/MMSA sin la query → skip silencioso), sin params [%0]/[%1], 1.814 filas / 15 columnas; 2026-11-02: + contables_balance main.py contables sap "Balance Provisional" FULL 3600s/prio3 → cron_contables_balance.log — 4 empresas, params [%0]/[%1], salida agregada por cuenta SIN columna de fecha → full DROP + recarga, 2.673 filas; 2026-10-31: - finanzas_sheets por baja del tablero finanzas — 48→47, estado 47, DB finanzas huérfana sin borrar; 2026-10-30: + calidad_full main.py calidad sap FULL 86400s/prio3 → cron_calidad.log COMPARTIDO con calidad_inc — un solo watcher; + imrp main.py imrp sqlserver FULL REPLACE 3600s/prio3 → cron_imrp.log — fuente SQL Server IMRP, tabla takt_time, sin incremental, insertado tras transportes_sqlite; + contables_precios main.py contables sap "Lista de precios" FULL 3600s/prio3 → cron_contables_precios.log — 2 queries de listas de precios sin incremental; + contables_tiposcambio main.py contables sap "Tipos de cambio" FULL 3600s/prio3 → cron_contables_tiposcambio.log — query pivote cotizaciones desde 2023-01-01 (Fecha + USD/EUR/CNY/BRL/DIR/JPY), SOLO LESA, sin incremental; 2026-10-27: + ventas_pendientes main.py ventas sap "PENDIENTES DE ENTREGA MOTOS" full 3600s/prio3 → cron_ventas_pendientes.log; + ventas_facturacion main.py ventas sap "INFORME DE FACTURACION" full 3600s/prio3 → cron_ventas_facturacion.log — pedido de Agustín: tablas Metabase 8h→1h y Pedidos_Detalle cada 30 min (⚠ el "carros_inc" documentado NO existe en el código: carros/contables_depc pasaron de 14400s a 1800s — drift corregido 2026-10-30); 2026-10-08: + pendientes_repuestos NUEVO runner export-only JSON "Pendientes Repuestos - OV+OFV+REM" (query renombrada 2026-11-04; antes "OV+OFV") 3600s/prio3 → cron_pendientes_repuestos.log; NO confundir con repuestos_inc SAP→PG; + auditoria 86400s→3600s / prio4→3, 18 queries SAP full → cron_auditoria.log; + contables_gastosfijos SAP incremental "Gastos Fijos" run_separate 3600s/prio3 → cron_contables_gastosfijos.log; 2026-10-01: + siomaa_full runner semanal 604800s/prio4/00-06 → cron_siomaa_full.log; bicicletas_inc 3600s→86400s 1/día prio 3 → cron_bicicletas.log; 2026-09-30: + maestros; 2026-09-28: + pendientes_entrega_motos_jt; 2026-09-10: + gestion_ventas_repuestos; 2026-10-30: sap_full max_delay=7200 (deadline duro); selección window vencida → max_delay vencido → overdue guard → prioridad; tick budget no corta urgencias; last_run al INICIO para tareas con ventana y al FIN para el resto; orden (priority, window.end, span))          │
│                                                                                                   │
│  lib/etl_cli.py            ← Orquestador: parsea args, locks (LOCK_MAP 24 entradas incl. biciscargapedidos, bicicletas_datos, cifs, auditoria, imrp, carros, contables, transportes, calidad, ameller, programa_produccion y dario_gomez), check_lock PID-vivo, adquisición atómica con O_CREAT|O_EXCL (2026-12-09), try/except por tablero (un tablero que falla ya no aborta el resto del barrido; suma a _TABLERO_ERRORS → exit 1), config inválido → [ERROR] + exit 1, filtro de fuentes incluye sqlite; soporte de filtro de query en modo incremental (args[3], 2026-10-08); (2026-10-30) LOCK_MAP['imrp'] = .locks/etl_imrp.lock; LOCK_MAP['calidad'] = .locks/etl_calidad.lock (compartido por calidad_inc, calidad_full y calidad_series); (2026-11-05) LOCK_MAP['ameller'] = .locks/etl_sap.lock (compartido con sap/sap_full); (2026-11-24) LOCK_MAP['dario_gomez'] = .locks/etl_dario_gomez.lock (lock propio del tablero, cubre sap+siomaa); (2026-11-27) LOCK_MAP['programa_produccion'] = .locks/etl_programa_produccion.lock (ameller sqlserver); (2026-11-27) LOCK_MAP['bicicletas_datos'] = .locks/etl_bicicletas_datos.lock (lock propio; no comparte el de biciscargapedidos)            │
│  lib/etl_config.py         ← Carga config.json de tableros (utf-8 con fallback latin-1), filtra por fuente; JSON inválido → [ERROR] + None (2026-12-09; antes el except mudo hacía correr el tablero sin hacer nada y exit 0) │
│  lib/etl_shared.py         ← Constantes compartidas (EMPRESAS, clean_name). (2026-11-24)        │
│                              load_local_transformer_module(tablero_name) carga el MÓDULO         │
│                              transformer.py local; load_local_transformer() queda como wrapper   │
│                              legacy que devuelve module.transform                              │
│  lib/etl_logger.py         ← Funciones de logging con formato estandarizado                     │
│                                                                                                   │
│  lib/transformer.py        ← Transformación global: CompanyDB + normalizar fechas;              │
│                              fix_date_columns_in_db() definida pero NUNCA llamada (fechas TEXT) │
│  lib/etl_pg.py             ← Carga PostgreSQL: COPY FROM STDIN + sync_database_tables() (DROP TABLE y DROP TYPE de obsoletos); post_load_maintenance() = ANALYZE + CREATE INDEX IF NOT EXISTS (CompanyDB, date_column) tras cada carga SAP; record_load() registra frescura por tabla para todas las fuentes (2026-12-09) │
│  lib/pg_conn.py            ← Conexión PostgreSQL: create_engine() desde variables de entorno     │
│                                                                                                   │
│  lib/sap_conn.py           ← Conexión SAP HANA + Query Manager (OUQR/OWTR) + fetch por chunks;  │
│                              get_query_from_manager con FALLBACK case-insensitive               │
│                              UPPER("QName") = UPPER(?) en OUQR y OWTR cuando no hay match        │
│                              exacto (2026-09-30: "Despachos de importacion" en RUTA6);          │
│                              replace_sap_parameters reemplaza [%0]/[%1] fechas, [%2]→"1" y      │
│                              [%3]→"999999" (rangos de cuentas; FIX 2026-10-06: [%2] era        │
│                              "100000" y excluía cuentas punteadas tipo 1.1.01.x → Gastos       │
│                              Fijos de contables no traía cuentas iniciadas en "1");            │
│                              raise_on_error (2026-12-09): get_query_from_manager(),             │
│                              get_all_columns() y execute_query_to_df_chunks() levantan          │
│                              SapQueryError si falla conexión/consulta, en vez de devolver        │
│                              None/set()/generador vacío (que se confundía con "sin datos")       │
│  lib/etl_sap.py            ← Pipeline SAP principal: orquesta extracción, transformación, carga; expected_tables incluye sqlserver/depc/cifs (fix 2026-08-03); en modo incremental SIN query_filter una query con incremental.run_separate se salta con log "programada por separado (run_separate)" (2026-10-08); querygsheet_sap: exporta a Sheets con sheet_name=q.get("tab") y JSON a Drive si "save_json": true con q.get("json_file_name", file_name) (2026-08-05/2026-08-18); JSON COMBINADO (2026-08-31): si "json_combined": true acumula (query_name, df) por (folder_id, json_name) y tras el loop sube UN solo "<json_name>.json" con df['Query']=query_name por query (sin pd.concat) vía upload_json_to_drive (acepta lista de records); CSV EXPORT a Drive (2026-10-08): csv_drive_folder puede ser GLOBAL (config.json del tablero) o PER-QUERY — resolución q.get('csv_drive_folder', config.get('csv_drive_folder')); si resulta no-None acumula chunks (csv_frames) y tras la carga PG sube CSV concatenado vía upload_csv_to_drive (tablero auditoria: 14 queries "(Tablero A)" → global 15ZD_7VHg-Ry2um6mtL2ZKU7lID8kZLcT; 4 queries "(Tablero INV)" → 1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK); tabla especial "sincro_date" (2026-08-10): intercept + pre-scan + finally con CREATE/DELETE/INSERT CURRENT_TIMESTAMP (1 fila por corrida, aun si falla); ATOMIC REFRESH (2026-11-18): flag "atomic_refresh" por-query o config (default false), SOLO en FULL → staging "<table_name[:58]>__stg" con to_sql(replace), chunks con psql_insert_copy y swap atómico en UNA transacción (DROP final CASCADE + DROP TYPE final + ALTER stg RENAME TO final); guard 0 filas (conserva el snapshot si no hubo datos) y limpieza de staging si falla; incremental y full sin flag sin cambios; QUERY ALIASES (2026-11-27): soporte opcional query_aliases (dict empresa→QName) en querygsheet_sap → source_query = query_aliases.get(empresa, query_name) antes de get_query_from_manager + log "[ALIAS]" (default {}; no afecta tableros sin la clave; uso: bicicletas_datos); POST-EXPORT HOOK (2026-11-24): carga local_module con load_local_transformer_module y, tras el upload exitoso de querygsheet_sap, invoca si existe post_export_sheets(final_df, folder_id=..., spreadsheet_name=..., query_config=q) con try/except (False → "[POST-EXPORT] error"); no afecta tableros sin hook; ERRORES SAP (2026-12-09): los 3 caminos pasan raise_on_error=True; una falla en cualquier empresa → rollback del bloque (el DELETE del incremental NO se commitea) + errors[] → exit 1; los export GSHEET/EXCEL abortan sin subir datos parciales; log [SKIP] por empresa sin query y [WARN] si la query no existe en ninguna; RANGO DE EXPORT (2026-12-09): en querygsheet_sap, export_start_date = q.get("start_date") or config.get("start_date"); export_end_date = q.get("end_date") or config.get("end_date") → start_date=/end_date= a execute_query_to_df_chunks → replace_sap_parameters reemplaza [%0]/[%1] (DocDate); precedencia entry > config; solo afecta el export gsheet (NO la carga PG ni el branch queryexcel_sap — asimetría conocida); uso: transportes "Informe de Remitos generados" con start_date=20260101 + spreadsheet_id pineado (90.215 filas vs 439.732 antes)  │
│  (2026-09-10 REVERTIDO) single_run/companydb_tag eliminados: etiqueta = empresa del loop      │
│  (código original, sin break; verificado grep 0 referencias en lib/ y tableros/)              │
│  lib/sap_a_dataframe.py    ← Script legacy (no usado) para extraer SAP a SQLite                 │
│                                                                                                   │
│  lib/gsheet_conn.py        ← Conexión Google: OAuth2 + SA + retry automático en get_access_token()   │
│  lib/gsheet_excel.py       ← Parseo de archivos Excel descargados de Drive                      │
│  lib/gsheet_write.py       ← Escritura Google Sheets multi-pestaña (2026-08-18): _ensure_tab      │
│                               reusa pestaña si existe, renombra "Sheet1" solo si es la única      │
│                               pestaña default, crea con addSheet si no existe pending; sheet_name │
│                               opcional (None → primera pestaña); _apply_currency_format con sheet_id real
│                               Soporte datasize grande (2026-08-24): convert_value serializa        │
│                               Decimal→float, numpy (int/float→.item, bool_→bool, ndarray→tolist),│
│                               pandas (NaT→None/str, Timestamp/Timedelta→str) y datetime/date→str;│
│                               escritura por CHUNKS de 10k filas (values.update por bloque          │
│                               A<start>:<col><end>). Expansión de grilla TWO-STEP (2026-09-01):     │
│                               1º si total_cols < grid_cols → _expand(grid_rows, total_cols)        │
│                               (encoge columnas manteniendo filas actuales); 2º _expand(total_rows, │
│                               total_cols) al tamaño final (ambos por batchUpdate ANTES del loop).  │
│                               GUARD 10M: total_rows*total_cols > 10_000_000 → log de error claro + │
│                               abort (return False); error de expansión loguea resp.text.          │
│                               Verificado: Documentos ruteados 198.356 filas OK y 'Informe de      │
│                               Remitos generados' 439.733×15 = 6.595.995 celdas OK (antes 400:      │
│                               grid default 10000×26 → 439700×26 = 11,43M celdas > 10M).           │
│                               URL-ENCODE del rango (2026-11-12): el PUT usa                    │
│                               f"{base_url}/values/{quote(chunk_range, safe='')}" (antes            │
│                               chunk_range sin codificar). Google decodificaba "+" como espacio en  │
│                               el path → 400 "Unable to parse range" en solapas con "+". Ahora       │
│                               soporta +, espacios, acentos, #, ?, /, %, apóstrofes; ":" pasa a     │
│                               %3A pero Google lo decodifica igual. Afecta a TODOS los call sites    │
│                               de upload_dataframe_to_gsheet (etl_sap querygsheet_sap, etl_sqlserver,│
│                               etl_siomal); el resto no usa tab o usa "Datos" → sin cambio visible.  │
│  lib/etl_sheets.py         ← Pipeline Google Sheets: descubre hojas, clean columns, carga a PG  │
│  lib/etl_drive_export.py   ← Exporta DataFrames a Google Drive: Excel (upload_to_drive), JSON (upload_json_to_drive, usada por runners y querygsheet_sap save_json; 2026-08-31 acepta lista de records además de DataFrame: json.dumps(list, ensure_ascii=False, indent=2, default=str)); y CSV (upload_csv_to_drive, 2026-10-08: sube <file_name>.csv a carpeta Drive con content-type text/csv y encoding utf-8-sig; 2026-10-19: update multipart con driveId + fallback local exports/drive/); requiere Shared Drive    │
│                                                                                                   │
│  lib/siomaa_conn.py        ← Conexión API Siomaa: batching 30d, retry, fetch_and_save           │
│  lib/etl_siomal.py         ← Siomaa: API + tablas derivadas + enrich + Drive exports (2026-08-21) │
│                             ⚠ (2026-09-16) refactor de exports: _handle_siomaa_drive_exports()   │
│                             itera drive_exports (kind="excel") y gsheet_exports (kind="gsheet"); │
│                             lógica común en _handle_siomaa_export(engine, export, kind)          │
│                             (gsheet usa lib/gsheet_write.upload_dataframe_to_gsheet);            │
│                             (2026-10-19) limpieza de imports muertos: gc, re, log_table_dropped, │
│                             log_source_progress, log_query_skip, log_source_total                │
│                             ⚠ (2026-08-31) dependientes (tiers/siomaavs) SOLO vía el filtro de  │
│                             fuente siomaa (main.py siomaa); NO hay triggers automáticos (los    │
│                             de la doc §10 AGENTS.md y pipeline-siomaa.md son OBSOLETOS).        │
│                             tiers_inc (main.py tiers sap incremental) es SOLO SAP → no toca      │
│                             tiers.patentamientos_tiers (queda al día con el siomaa diario 00-06  │
│                             o manual main.py tiers siomaa incremental).                          │
│                             ⚠ (2026-10-01) use_incremental (líneas 293-294) = incremental_mode  │
│                             OR has_incremental_config → con tableros/siomaa/config.json:8       │
│                             {lookback_days:3} NUNCA corre full (ni main.py siomaa); la API       │
│                             "asienta" registros con FECHA pasada ~60 días → subconteo de meses   │
│                             recientes (Sep 75.593 vs 81.521 real) y residuos en meses viejos.    │
│                             Fix: full reload manual 2026-10-01 (TRUNCATE + start_date           │
│                             '2021-01-02', 3.135.574 filas, DIF 0 vs API) y runner semanal        │
│                             scripts/siomaa_full_reload_runner.py para absorber el drift.         │
│                                                                                                   │
│  lib/depc_conn.py          ← Conexión API DEPC: batching 30d, paginación por page               │
│                              (recordsFiltered/recordsTotal dentro de cada rango), normaliza JSON,│
│                              agrega columna COMPANYDB si companydb, crea vista {table}_Detalle   │
│                              (opcionalmente con p."COMPANYDB" via include_companydb); host/capa   │
│                              configurable (base_url) + api_key por empresa; DEFAULT_BASE_URL =   │
│                              https://pedidos.motomel.com.ar (path legacy contables) (2026-08-31)  │
│                              (2026-09-17) + tabla "Detalle_Pedidos_Filtrados" (SOLO MOTOS):      │
│                              constants DETALLE_FILTRADO_TABLE / EXCLUDE_MODELOS=                  │
│                              ('FLETE','FLETES','BAULERA','VARIOS'); rebuild_detalle_filtrado()    │
│                              (DROP TABLE IF EXISTS CASCADE + CREATE TABLE AS SELECT * FROM vista │
│                              WHERE modelo NOT IN exclusions; guard information_schema → si la    │
│                              vista no existe loguea y omite); se llama al final de                │
│                              fetch_and_save_depc() cuando total_records > 0 en TODOS los modos   │
│                              → compartida con carros Y contables (misma metodología {table}_Detalle)│
│                              (2026-10-29) + counter failed_blocks (init=0, inc if status≠200),  │
│                              fetch_and_save_depc() retorna tuple (total_records, failed_blocks)   │
│                              — evita promover staging incompleta si algún bloque falló           │
│  lib/etl_depc.py           ← Pipeline DEPC: orquesta extracción y carga. MODO MULTI-EMPRESA si el │
│                              query dq tiene "companies": itera {companydb, base_url, api_key_env} │
│                              → 1ª con reset=True (DROP+replace), siguientes append; include_     │
│                              companydb=True. Sin companies → legacy idéntico (protege contables)  │
│                              (2026-10-27 fix incremental ~línea 54): DELETE dedup usa             │
│                              'WHERE "FECHA" BETWEEN' con comillas (sin ellas PG foldaba a          │
│                              minúscula → UndefinedColumn en el 1er run de carros_inc; ver Sección  │
│                              3.4)                                                                  │
│                              (2026-10-29) gate failed_blocks: call sites unpackan tuple            │
│                              `recs, fails = fetch_and_save_depc(...)` + counter local               │
│                              `failed_blocks = 0`; atomic_swap solo si total_records > 0             │
│                              AND failed_blocks == 0 — caso contrario droppea staging, loguea       │
│                              "Staging descartada", conserva tabla vigente. Cubre rutas multi-e      │
│                              mpresa y single company                                                                                                                    │
│                                                                                                   │
│  lib/sqlserver_conn.py     ← Conexión SQL Server vía pymssql. (2026-10-30) MULTI-CONEXIÓN:      │
│                              ENV_FILES = {"default": "conf/sqlserver.env", "imrp":              │
│                              "conf/imrp.env"}; get_sqlserver_engine(connection="default") lee   │
│                              cada archivo con dotenv_values() (independiente), falla EXPLÍCITO  │
│                              si la conexión/variables no existen y escapa user/password con      │
│                              urllib.parse.quote(..., safe=''). Backward compatible con           │
│                              transportes (contables ya no tiene SQL Server desde 2026-10-30).    │
│  lib/etl_sqlserver.py      ← Pipeline SQL Server: POR QUERY lee sq.get("connection","default")  │
│                             y lo pasa a get_sqlserver_engine(connection); ejecuta query → carga  │
│                             a PG con FULL replace (psql_insert_copy); si el entry es dict con    │
│                             clave "gsheet" exporta df_batch a Google Sheets vía lib/gsheet_write.│
│                             upload_dataframe_to_gsheet (folder/file_name/tab); log import/ok     │
│                             (2026-08-24). (2026-11-26) aplica local_transform si existe y,       │
│                             DESPUÉS del transformer, si df None/vacío → [WARN] "se conserva la   │
│                             tabla" y NO ejecuta to_sql (no wipe; usado por ameller).              │
│                             (2026-08-24)                                                          │
│                                                                                                   │
│  lib/etl_sqlite.py         ← Pipeline SQLite: lee archivos .db locales y carga a PG             │
│  lib/etl_cifs.py           ← Pipeline CIF: lee queries SAP y exporta TXT a share SMB (smbclient);│
│                              fallback a archivo local si falla el share                          │
│                                                                                                   │
│  lib/consultar_queries_empresas.py ← Script diagnóstico: verifica qué queries existen en SAP   │
│                                                                                                   │
│  lib/ad_conn.py            ← Conexión LDAP de AD (2026-11-03, one-shot manual): ldap3 SIMPLE     │
│                              sobre LDAPS 636 (start_tls opcional), autodescubre                  │
│                              defaultNamingContext, búsqueda paginada y conteo con validación     │
│                              de resultado; el retry de bind lo hace el caller (2 intentos).      │
│  lib/etl_ad_activity.py    ← Backfill AD (2026-11-03, one-shot): extrae usuarios y equipos de    │
│                              4 DCs (dc1/dc2/dc3/dc6), consolida multi-DC lastLogon/logonCount/    │
│                              badPwdCount/fechas, normaliza FILETIME/GeneralizedTime→UTC, marca    │
│                              señales de octubre 2026 por flags, DDL + CONSOLIDATED_DDL + carga atómica (DROP+CREATE+ │
│                              COPY psql_insert_copy + INSERT de auditoría) en el PostgreSQL        │
│                              EXTERNO DB activity-user; dedupe por objectGUID. LÍMITE: LDAP NO     │
│                              da eventos 4624/4625/4634, RDP ni accesos a shares (eso requiere     │
│                              Security Event Log vía WinRM o auditoría de objetos).
│                              Tablas: ad_users_oct2026, ad_computers_oct2026 y la consolidada
│                              ad_actividad_oct2026 (tipo 'usuario'/'equipo', UNION ALL, índice
│                              en sam_account_name); `--validate` controla las 3 y el conteo por tipo.                │
│                                                                                                   │
│  tableros/<nombre>/config.json     ← Define queries, fuentes, modo incremental por tablero      │
│  ⚠ tableros/imrp/config.json (2026-10-30, NUEVO tablero SQL Server→PG): 1 entrada en           │
│    sqlserver_queries: query "Takt time", connection "imrp", table_name "takt_time". SQL sobre   │
│    dbo.LINEAMODELOTIEMPO + dbo.MODELO + dbo.SECTORES (INNER JOIN; 337 origen → 334 filas, 3 sin │
│    match). FULL replace, SIN incremental. Columnas en MAYÚSCULAS (LINMODID, FECHA, SECTORID,    │
│    SECTOR, MODELOID, MODELO, TAKT). Rango FECHA 2023-02-14→2026-10-29; 9 sectores / 164 modelos.│
│    DB PostgreSQL "imrp" creada (owner tableros). Job horario imrp (3600s/prio3) → cron_imrp.log.│
│  ⚠ tableros/gestion_ventas_repuestos/config.json (2026-09-10; CIERRE 2026-09-15; DESTINO DRIVE   │
│    cambiado 2026-10-08): tablero runner export-only JSON con claves SOLO query / drive_folder_id │
│    / file_name (patrón asignaciones_magny; SIN single_run/companydb_tag — el intento del         │
│    2026-09-15 quedó REVERTIDO y eliminado como código muerto): query = "Reporte de Gestión -     │
│    Ventas (-Consolidado-) REPUESTOS v1", drive_folder_id = 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y    │
│    (carpeta "Repuestos", ES un Shared Drive, driveId 0ANUx5DL-qomfUk9PVA; ANTES (2026-09-10→     │
│    2026-10-08): 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk carpeta "Asignaciones" en el MY DRIVE de      │
│    javier.truck@laemilia.com.ar, NO Shared Drive, donde la SA NO podía crear archivos (403       │
│    storageQuotaExceeded) y el JSON 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT se había creado MANUAL).    │
│    file_name = Reporte_Gestion_Ventas_REPUESTOS_v1. NO crea tablas PG, NO usa transformer local. │
│    Por ser Shared Drive la SA SÍ pudo CREAR el archivo (run 2026-10-08 15:28: id                 │
│    1BmyPqCTjgAgiTJXZ9anWgOFU-Bv-gxqq, 142.802 records; volúmenes por empresa DISTINTOS: LESA     │
│    78.000 / RUTA6 6.333 / MMSA 58.469, MELL skip — a diferencia de la corrida 2026-09-10 con     │
│    77.764 idénticos por empresa; el reporte SAP ya trae data propia de cada empresa). Archivo    │
│    viejo en Asignaciones (1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT): la SA no pudo trasharlo (403,      │
│    owner alejandro.abeijon@laemilia.com.ar, canTrash=false) pero removeParents lo sacó de la     │
│    carpeta (204) → sin parents ya no es accesible (GET 404); Asignaciones ya NO lo contiene.     │
│    No se valida (main_validador.py excluye tableros export-only tipo runner, líneas 716-717).    │
│  ⚠ tableros/pendientes_entrega_motos_jt/config.json (2026-09-28): tablero runner export-only    │
│    JSON, clon 1:1 del patrón gestion_ventas_repuestos/asignaciones_magny: claves SOLO query =    │
│    "PENDIENTES DE ENTREGA MOTOS_JT", drive_folder_id = 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk        │
│    (carpeta "Asignaciones", MISMO folder que gestion_ventas_repuestos y asignaciones_magny),    │
│    file_name = PENDIENTES_DE_ENTREGA_MOTOS_JT. SIN single_run/companydb_tag (patrón runner       │
│    multi-empresa con CompanyDB real). NO crea tablas PG, NO usa transformer local. La carpeta    │
│    destino es el MY DRIVE de javier.truck@laemilia.com.ar (la SA no puede CREAR, solo actualizar)│
│    → el JSON (id 1JIUG9n2LQOPR3SkORM1kE7fOgl66dOSu) fue creado MANUALMENTE por el usuario y el   │
│    runner lo actualiza (verificado 2026-09-28: 848 filas = LESA 591 + RUTA6 257; [SKIP]          │
│    MELL/MMSA porque la query existe 2/4, ver Sección 8). No se valida (excluido por              │
│    main_validador.py, igual que los otros runners export-only).                                  │
│  ⚠ tableros/pendientes_repuestos/config.json (2026-10-08): tablero runner export-only JSON,     │
│    hermana de gestion_ventas_repuestos: claves SOLO query = "Pendientes Repuestos - OV+OFV+REM" │
│    (renombrada 2026-11-04; antes "OV+OFV", el negocio agregó remitos),                          │
│    drive_folder_id = 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (carpeta "Repuestos", MISMO Shared Drive  │
│    que gestion_ventas_repuestos desde 2026-10-08), file_name = Pendientes_Repuestos_OV_OFV.      │
│    SIN single_run/companydb_tag (patrón runner multi-empresa con CompanyDB real). NO crea        │
│    tablas PG, NO usa transformer local. Por ser Shared Drive la SA SÍ pudo CREAR el JSON         │
│    (verificado 2026-10-08 16:49: id 1TtQ-Tp1VvFGbO783w5lNYbGPSL-3XsFC, 5.197 records = LESA      │
│    3.733 + RUTA6 584 + MMSA 880; MELL no tiene la query → [SKIP] 3/4, ver Sección 8). Corrida   │
│    2026-11-04 tras renombrar la query: 6.756 filas (LESA 4.495 + RUTA6 791 + MMSA 1.470), JSON  │
│    existente actualizado; file_name Pendientes_Repuestos_OV_OFV SIN cambios a propósito para no  │
│    crear un archivo nuevo ni romper consumidores. No se valida (main_validador.py excluye         │
│    runners export-only). NOTA naming (2026-10-08): NO es                                        │
│    duplicación de repuestos_inc (SAP→PG) ni de pendientes_entrega_motos_jt (My Drive             │
│    "Asignaciones"); es un export-only JSON nuevo en el Shared Drive "Repuestos".                 │
│  ⚠ tableros/asignaciones_repuestos/config.json (2026-11-11; query renombrada 2026-11-24):          │
│    tablero runner export-only JSON, clon del patrón pendientes_repuestos y                        │
│    gestion_ventas_repuestos. Claves SOLO query = "Qy Asignaciones (OV + Ofertas) - REPUESTOS      │
│    (json)" (DESDE 2026-11-24; antes "-  REPUESTOS" con DOBLE espacio en LESA/MMSA y uno solo en   │
│    RUTA6, lo que dejaba el config desalineado → [SKIP] en MMSA y RUTA6; el runner mantiene        │
│    get_query_variants() con normalización de espacios como red de seguridad), drive_folder_id =   │
│    1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (carpeta "Repuestos", MISMO Shared Drive que                 │
│    gestion_ventas_repuestos/pendientes_repuestos), file_name =                                    │
│    Qy_Asignaciones_OV_Ofertas_REPUESTOS (genera el JSON homónimo).                                │
│    SIN table_name, SIN PostgreSQL, SIN transformer local. EMPRESAS = LESA/RUTA6/MMSA               │
│    (MELL no tiene la query en su Query Manager → no se consulta). Corrida 2026-11-24 (nombre       │
│    nuevo): 6.445 filas (LESA 4.008 + RUTA6 974 + MMSA 1.463), exit=0, ~8.5s; JSON actualizado en   │
│    Drive (file ID 1PV5O3a5gC8kVnOjpYWx5frzwzmhEC4bt; el viejo 1t8u4QKP... a papelera). MATIZ LESA: │
│    el nombre nuevo resuelve a la query de la carpeta REPUESTOS (QCategory 37, filtra              │
│    T90."SeriesName"='VTA REP', menos columnas) → LESA 4.008 (antes ~4.754 con la query vieja de     │
│    "Sistemas Motomel"/QCategory 30, que sigue existiendo con el nombre viejo y SQL distinto).      │
│    No se valida (main_validador.py excluye runners export-only). `python main.py                  │
│    asignaciones_repuestos` NO ejecuta nada: usar el runner o el scheduler.                        │
│  ⚠ contables: "Trazabilidad Entregas / FC - Motos" (TrazabilidadEntregasFCMotos) incremental     │
│    lookback 1, date_column "Fecha Entrega" (corregido 2026-08-13; la query filtra por            │
│    T4."TaxDate" = "Fecha Entrega"; ver Sección 7) — query solo en LESA y RUTA6                   │
│  ⚠ contables/config.json (2026-09-01): reescrito a UTF-8 (mtime 2026-09-01 13:46) porque el    
│    nombre "Informe Ofertas de Venta_Reporte x Línea (Todas las UN - Sin Filtros)" quedó          
│    desincronizado (encoding) → NO matcheaba el QName real en SAP → "No se encontraron            
│    columnas" (etl_sap.py:239) → tabla en PG sin actualizar desde 2026-08-25. Tras la             
│    reescritura el nombre resuelve 4/4 empresas; los incrementales ya la recargaron y el full     
│    quedó al día (max DocDate 2026-09-08).                                                        
│  ⚠ contables/config.json (2026-09-08, CORREGIDO): los 2 nombres U+FFFD quedaron                  
│    reparados → 'Stock Valorizado por Almacén' y 'Producción: análisis de EP y RP vinculdas        
│    a Orden de Fab. v1' resuelven 4/4 en SAP (verificado). Backup del estado previo (latin-1,     
│    2026-08-31) en tableros/contables/config.json.bkp. Nota: 'PENDIENTES DE ENTREGA' y            
│    'Trazabilidad Entregas / FC - Motos' dan 2/4 porque NO existen en MELL/MMSA (preexistente,    
│    NO bug de encoding). Cambio commiteado (4576e17 → origin/master, 2026-09-08).                  
│  ⚠ contables/config.json (2026-10-08): query "Query para Base de Datos / Gastos Fijos" pasó    
│    de incremental {lookback_days: 3, date_column: "TaxDate"} a {lookback_days: 180,              
│    date_column: "RefDate", run_separate: true} (180 = 6 meses; RefDate alinea el DEDUP con el    
│    filtro real de la query T0."RefDate" >= [%0], corrigiendo el drift documentado en Sección 8;  
│    run_separate es clave NUEVA, primer uso en el repo). La query se actualiza cada 1h por el job 
│    contables_gastosfijos (ventana móvil 6 meses: DELETE + reinsert del rango RefDate) en vez de  
│    cada 5 min con 3 días; verificado 2026-10-08 11:41 (511.414 filas, exit 0, 1m13s; la tabla    
│    conserva cuentas 1.* y el histórico desde 2021-06).                                  
│  ⚠ contables/config.json (2026-10-19): + query FULL "Reporte para Valuación de Inventario_       │
│    Historia de Movimientos" → reporte_para_valuacion_de_inventario_historia_de_movimientos       │
│    (16 cols TEXT, 191.814 filas, Fecha Cont 2021-06-01→2026-10-16, LESA/MMSA/RUTA6/MELL). SIN    │
│    incremental → se saltea en contables_inc; se sincroniza SOLO en sap_full (cada 8h).          │
│  ⚠ contables/config.json (2026-10-30): + 2 queries FULL de listas de precios (sin incremental)  │
│    → lista_de_precios_01 (4 empresas: LESA 48.582 / RUTA6 6.023 / MELL 2.173 / MMSA 32.713 =    │
│    89.491 filas; filtro ListName='Lista de precios 01' AND validFor='Y' AND Price>0; columnas   │
│    Codigo/Descripcion/Precio/Moneda + CompanyDB) y lista_de_precios_veh (SOLO LESA, 10.617      │
│    filas; filtro ListName='Listas de precios Vehículos'; tabla SEPARADA por requisito del       │
│    usuario). Se sincronizan SOLO por el job horario contables_precios (1h, full, filtro query   │
│    "Lista de precios") → cron_contables_precios.log; se saltean en contables_inc (sin           │
│    incremental); etl_sap.py saltea empresas sin la query (VEH → solo LESA).                     │
│  ⚠ contables/config.json (2026-10-30): + query FULL "Tipos de cambio" (sin incremental) →       │
│    tipos_de_cambio — pivote de cotizaciones desde 2023-01-01 (Fecha + USD/EUR/CNY/BRL/DIR/JPY)   │
│    desde ORTT, sin [%0]/[%1]; SOLO LESA (1.400 filas, CompanyDB=LESA). Se sincroniza por el job │
│    horario contables_tiposcambio (1h, full, filtro query "Tipos de cambio") →                   │
│    cron_contables_tiposcambio.log; se saltea en contables_inc (sin incremental). ⚠ DATA QUALITY │
│    DEL ORIGEN (verificado en SAP, NO es del pipeline): ORTT tiene RateDate max = 2202-11-03 y    │
│    una fila 2026-11-23 (futura).                                                                │                                  
│  ⚠ contables/config.json (2026-11-02): + query FULL "Balance Provisional" (sin incremental) →  │
│    balance_provisional — SQL idéntico en las 4 empresas (LESA/RUTA6/MELL/MMSA), parámetros     │
│    [%0]=desde y [%1]=hasta → con el default del ETL en full: 2021-06-01→hoy. Salida: una fila   │
│    por cuenta con Número de Cuenta, Nombre de Cuenta, Saldo Inicial, Débito Período, Crédito    │
│    Período, Saldo Final + CompanyDB; NO tiene columna de fecha → no aplica incremental →        │
│    full load (DROP + recarga). Carga inicial 2.673 filas (LESA 1047 / RUTA6 448 / MELL 453 /    │
│    MMSA 725), ~4s, exit 0. Se sincroniza por el job horario contables_balance (1h, full, filtro │
│    query "Balance Provisional") → cron_contables_balance.log; se saltea en contables_inc (sin  │
│    incremental). ⚠ OPERATIVO: al ser full, la tabla se DROPea y recrea cada hora (~4-7s de      │
│    ventana sin tabla); considerarlo para consumidores en Metabase.                              │
│  ⚠ contables/config.json (2026-11-05): + 2 queries FULL "Aging de clientes LG" →             │
│    aging_clientes (4 empresas; 11.231 filas: LESA 6.900 / RUTA6 997 / MELL 611 / MMSA 2.723)│
│    y "Aging de proveedores LG" → aging_proveedores (4 empresas; 6.469 filas: LESA 4.612 /  │
│    RUTA6 736 / MELL 173 / MMSA 948). Columnas: Código Cliente/Proveedor, Nombre, Cuenta     │
│    Asociada, Descripción Cuenta, Clase Documento, Nro Documento, Fecha Contabilización,     │
│    Importe Vencido, Días de Mora, Rango de Mora, Año (+CompanyDB; proveedores suma Importe  │
│    ME). Sin parámetros [%0]/[%1]; Días/Rango de Mora contra CURRENT_DATE → snapshot a hoy →  │
│    full load DROP + recarga. Job horario propio contables_aging (1h, full, filtro query     │
│    "Aging") → cron_contables_aging.log; se saltean en contables_inc. Tablero de negocio     │
│    "Aging Clientes / Proveedores" (pedido de Giselle). ⚠ ventana breve sin tabla cada hora. │
│  ⚠ contables/config.json (2026-10-30, LIMPIEZA): se ELIMINÓ el bloque `sqlserver_queries` con la │
│    query rota "Stock Actual" (`SELECT * FROM inventario...` → tabla `stock_actual` inexistente en│
│    VKM_PROD). Contables queda con 4 fuentes (SAP, Sheets, Siomaa, DEPC) y 22 tablas declaradas  │
│    (17 SAP + 1 DEPC + 3 Siomaa + sincro_date); ya NO hay fuente SQL Server ni tabla stock_actual.│
│  ⚠ gestioncompras (2026-08-18/2026-08-31/2026-09-10): querygsheet_sap ×2 → DATOS_METABASE.      │
│     DATOS_METABASE con 2 pestañas: "Promedio días Circuito Compras" (7678 filas; 7.894 en        │
│     2026-09-10) y "... - SOLPED" (76 filas; 66 en 2026-09-10) — sheet intacto; JSON              │
│     COMBINADO (save_json + json_combined en AMBAS queries, json_file_name "DATOS_METABASE"):     │
│     UN solo DATOS_METABASE.json con 7886 records (7800 + 86) y campo "Query" = nombre exacto     │
│     de la query (2026-09-08: 7.965 records); deja de subirse Promedio_dias_Circuito_Compras-     │
│     SOLPED.json (queda huérfano en Drive, decisión del usuario de conservarlo como el sheet      │
│     viejo); key de agrupación = (folder_id, json_name). 3ª query (2026-09-08 → REVERTIDA         │
│     2026-09-10) "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1": eliminada del         │
│     config (quedan SOLO las 2 queries DATOS_METABASE); el sheet PROPIO "Reporte de Gestión -     │
│     Ventas (-Consolidado-) REPUESTOS v1" (ID 1LQejsILqHwTv8oNI04qZ5ixyb15ACYJ1jZwqRlxR5ig) y el │
│     JSON Reporte_Gestion_Ventas_REPUESTOS_v1.json (ID 1nzBqu7H_IczRCozjM53_yr4N20ny7Yqz) se     │
│     movieron a la PAPELERA de Drive (trashed=true; son Shared Drive driveId 0AMSuStXyFnguUk9PVA  │
│     donde el DELETE definitivo da 404 — el SA NO es Manager; el trash es la remoción estándar;   │
│     verificado que no aparecen con trashed=false en la carpeta). single_run/companydb_tag        │
│     REVERTIDOS en etl_sap.py (vuelve etiqueta = empresa del loop, sin break; grep 0 referencias  │
│     en lib/ y tableros/). Verificado 2026-09-10 21:00 (main.py gestioncompras): ya NO procesa    │
│     REPUESTOS, solo las 2 de DATOS_METABASE (7.894 + 66 filas); sin restos locales en             │
│     exports/drive; como la query ya no está en el config, no vuelve a sincronizarse. Carpeta     │
│     Drive 1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7; NO crea tablas PG; config UTF-8; transformer.py      │
│     placeholder transform() (no-op); sheet viejo -SOLPED queda en Drive sin borrar (decisión     │
│     del usuario). Tablero compras (config latin-1, queries a PG) sigue separado y NO cambió.     │
│     Antes (2026-08-14): 2 spreadsheets separados; (2026-08-18): 2 JSON separados.                 │
│  ▲ gestioncompras (2026-11-12): config.json con 3 querygsheet_sap (antes 2). La 3ª = "Entrada de  │
│    mercadería + Pedido+ Solped" → MISMO sheet DATOS_METABASE, pestaña homónima, save_json=true,   │
│    json_combined=false → sube JSON SEPARADO Entrada_de_mercaderia_Pedido_Solped.json en la misma   │
│    carpeta Drive. DATOS_METABASE.json combinado SIGUE con solo las 2 queries originales (8.765    │
│    records). Verificado en run real: 3 solapas OK; JSON separado 46.911 records (LESA 39.197 +    │
│    RUTA6 2.569 + MMSA 4.418 + MELL 727), 8 columnas + CompanyDB. Sigue sin crear tablas PG.       │
│    El tablero (job scheduler 3600s/prio3) ahora corre 3 querygsheet_sap.                            │
│  ▲ biciscargapedidos (2026-11-24): tablero export-only SAP→Google Sheets (SIN tablas PG, SIN     │
│    validador). config.json: única entry querygsheet_sap "Control Carga de Pedidos Bicis" con    │
│    `"tab": "DATA"` (pestaña base). El transformer local agrega post_export_sheets(), que tras  │
│    el upload crea una pestaña por mes YYYY-MM (66 meses, 2021-06→2026-11), escribe con chunks   │
│    de 5000 / valueInputOption=RAW, limpia solo el tail sobrante, expande el grid y reintenta     │
│    429/5xx/401 con Retry-After; idempotente y con guard de 10M celdas. Hoja real: 57.395 filas  │
│    × 20 columnas, fechas ISO en "FECHA DE LA OFERTA", 0 nulos. Job scheduler                    │
│    biciscargapedidos_inc (3600s/prio3) → cron_biciscargapedidos.log.                           │
│  ▲ bicicletas_datos (2026-11-27): tablero export-only SAP→Google Sheets (SIN tablas PG, SIN     │
│    validador) que escribe 10 pestañas en el MISMO spreadsheet de biciscargapedidos ("Bicicletas-│
│    Control Carga de Pedidos", folder 1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo / ID 1mlqr7mogne9Qt5dhch│
│    s8x9qUH9pLOsHID9YPlAhEFKc). config.json: 10 entries `querygsheet_sap`, cada una con `tab`    │
│    distinto, sin `save_json`. CONDICIÓN ESPECIAL: la 3ª ("Entrega por series BICICLETAS") trae   │
│    `query_aliases: {"MMSA": "Entregas por Series BICICLETAS"}` → en MMSA se busca ese QName en   │
│    OUQR/OWTR y se loguea `[ALIAS]`; el resto de empresas usa el QName de la entry. Las empresas  │
│    sin la query se saltean en silencio. Corrida real 2026-11-27: 215.109 filas, 2m58s, exit 0;   │
│    el sheet quedó con 77 pestañas (DATA 0 + 66 YYYY-MM 1-66 intactas + 10 nuevas 67-76), ~6,1M   │
│    celdas (<10M). ⚠ Duplicación intencional: la pestaña "Carga de Pedidos Bicis - data" repite    │
│    la data de DATA/meses de biciscargapedidos. Job scheduler bicicletas_datos (3600s/prio3) →     │
│    cron_bicicletas_datos.log; lock propio etl_bicicletas_datos.lock (NO comparte el de           │
│    biciscargapedidos).                                                                           │
│  ⚠ bicicletas (2026-08-14): incremental CAÍDO → TICKET (no arreglado). date_column "TaxDate"      │
│     pero el SELECT de 'Informe de Facturación - UN Bicicletas' emite DocDate → PG sin TaxDate →    │
│     DELETE dedup UndefinedColumn desde 2026-07-28; fix en OUQR imposible (usuario SAP sin UPDATE   │
│     error 258). Ver Sección 8 DEUDAS.                                                              │
│  ▲ bicicletas (2026-12-11): se ELIMINÓ la entrada `querygsheet_sap` suelta que exportaba a         │
│    `Bicicletas-Control Carga de Pedidos` (carpeta 17HiwEy..., ID 1Xn-J7...) porque ese archivo     │
│    está en la papelera de Drive (`trashed: true`): con `create_if_missing=False` el export         │
│    fallaba con `[ERROR]` y hacía terminar `sap_full` / `bicicletas_inc` con exit 1. La data del    │
│    `Control Carga de Pedidos Bicis` ya se publica en el archivo canónico (`1mlqr7...`) vía         │
│    `bicicletas_datos` (pestaña `Carga de Pedidos Bicis - data`). `bicicletas_inc` suma ventana      │
│    01:00-06:00. Corrida manual 2026-12-11 14:53: 7s, exit 0, sin export.                          │
│  ⚠ carros (2026-08-31 cierre): query "Pedidos" depc con `companies` = LESA (pedidos.motomel.com.ar, │
│    DEPC_API_KEY) + MAGNY (pedidos.magny.com.ar, DEPC_MAGNY_API_KEY). Endpoint Magny YA responde   │
│    200 (antes 404 desde este server); main.py carros depc (full desde 2026-01-01) sincronizado:   │
│    LESA 2187 filas (max FECHA 2026-08-30) + MAGNY 696 (max FECHA 2026-09-01; Enviado a            │
│    administración 695 + Borrador 1) = 2883 pedidos; tabla Pedidos con columna COMPANYDB; vista    │
│    Pedidos_Detalle con COMPANYDB (verif. pedido MAGNY 796 TVS RAIDER); paginación OK respetando   │
│    recordsTotal; estructura MAGNY idéntica a Motomel (estado/area como NOMBRE, no ID → mappings   │
│    del proveedor NO necesarios; se cargan sin filtro).                                            │
│  ⚠ carros + contables (2026-09-17): tabla "Detalle_Pedidos_Filtrados" DEPC — SOLO LÍNEAS MOTO del │
│    detalle de pedidos (excluye modelo IN FLETE/FLETES/BAULERA/VARIOS: fletes "FLETES <ciudad>     │
│    <marca> PIE/CAJON", bauleras "BAULERAS ..."/"KIT BAULERA ..." y 4 líneas VARIOS mal            │
│    etiquetadas; 2.660 líneas no-moto en carros). COMPARTIDA con contables: vive en lib/depc_conn.py│
│    (sin config por tablero — misma metodología que la vista Pedidos_Detalle). Verificado en       │
│    producción (2026-09-17, run manual main.py carros/contables depc + scheduler carros): carros y │
│    contables c/u 23.628 filas motos (LESA 18.676 + MAGNY 4.952), 0 no-motos, idénticas al conteo  │
│    de motos de la vista Pedidos_Detalle de cada DB; esquema 14 columnas (incluye COMPANYDB).      │
│  ⚠ comex (2026-09-01, NUEVO tablero SAP→PG): config.json query "Consultas de Oferta de Compras -  │
│    Comex (OC)" → tabla ofertas_compras_comex (incremental lookback_days 2, date_column           │
│    "DocDate") + tabla especial sincro_date; transformer.py passthrough (patrón ventas); DB       │
│    PostgreSQL "comex" creada (owner tableros, UTF8). Full inicial desde 2021-06-01: 27.196 filas │
│    (LESA 24.941, MMSA 2.255; RUTA6 0 y MELL SIN query → el ETL salta silenciosamente la empresa,│
│    como toda query ausente); rango DocDate 2023-08-03 a 2026-08-27. Test incremental OK: DEDUP   │
│    por DocDate entre lookback + append sin duplicados (total sigue 27.196). Validador: 27.196 =  │
│    27.196, 7 columnas validadas, 0 diffs. La query REAL en SAP es "... Comex (OC)" (con acento  │
│    en "Oferta"), existe solo en LESA/MMSA/RUTA6 (NO en MELL). main.py sap (sap_full cada 8h) ya  │
│    incluye comex en su full, como todos los tableros SAP. LOCK_MAP de etl_cli.py NO lo incluye   │
│    (igual que compras/ventas) → corre protegido por el lock 'sap'/'sap_incremental' del source.  │
│  ⚠ comex (2026-09-30, AMPLIADO a 4 queries SAP, verificado): + "Despachos de Importacion" →      │
│    despachos_de_importacion (inc lookback 2, date_column "Fecha Contable"); "Detalle de          │
│    Transferencias de Stock" → detalle_de_transferencias_de_stock y "Detalle de Solicitudes de    │
│    Traslado" → detalle_de_solicitudes_de_traslado (ambas inc lookback 2 DocDate) YA estaban en   │
│    el config (no agregadas en esta tarea; el diagrama refleja el estado real). Counts            │
│    2026-09-30: ofertas_compras_comex 28.004; despachos_de_importacion 14.094 (LESA 10.396 +      │
│    MMSA 1.441 + RUTA6 1.435 + MELL 822 — las 4 empresas; el fallback case-insensitive de         │
│    sap_conn.py resolvió RUTA6, cuyo QName figura "Despachos de importacion" en minúscula);       │
│    detalle_de_transferencias_de_stock 628.527; detalle_de_solicitudes_de_traslado 172.615.      │
│    Rango Fecha Contable despachos 2021-06-02 a 2026-09-29. Test incremental OK: DEDUP 12 filas + │
│    reinsert 12 sin duplicados (total intacto). Validador: 19 columnas, 0 diffs, 4 tablas OK.     │
│  ⚠ maestros (2026-09-30, NUEVO tablero SAP→PG — DATOS MAESTROS): config.json con 13 queries     │
│    full load (SIN incremental; use_checkpoint=true — flag sin lógica) → 13 tablas en DB         │
│    "maestros" (owner tableros): color, condicion_de_articulo, familia, grupos_de_articulos,     │
│    marca, modelo, pais_de_origen, rodado, rubro, subfamilia, subrubros, talle,                   │
│    unidad_de_negocios. Corrida manual main.py maestros sap exitosa (13 tablas pobladas).        │
│    Cobertura por empresa (verificado contra OUQR): la mayoría LESA/MMSA/RUTA6; "Condición de    │
│    Artículo" SOLO MMSA+RUTA6; "Marca" SOLO LESA+RUTA6; "Unidad de Negocios" LESA/MMSA/RUTA6      │
│    (LESA matchea vía OUQR case-insensitive); MELL sin ninguna → [SKIP]. Scheduler: "maestros"   │
│    (3600s/prio3, main.py maestros sap → cron_maestros.log) entre compras_inc y comex_inc.       │
│  ⚠ siomaa/config.json (2026-10-01): siomaa_queries Patentamientos → tableros/siomaa/           │
│    config.json:8 con incremental {lookback_days: 3, date_column: "FECHA"}. ⚠ CAUSA RAÍZ del     │
│    subconteo: etl_siomal.py:293-294 use_incremental = incremental_mode OR has_incremental_config│
│    → el pipeline NUNCA corre full (ni main.py siomaa); la API "asienta" registros con FECHA     │
│    pasada ~60 días → se pierden los que entran >3 días después de su FECHA (Jul -1.175,         │
│    Ago -5.152, Sep -5.928; residuos Ene +2/Abr +21 en meses viejos). El lookback se mantiene    │
│    para el diario; el drift lo absorbe el runner semanal siomaa_full (Secciones 2.1 y 3.3).     │
│  ⚠ siomaavs (2026-09-16): exportación filtrada MARCA "TVS" vía drive_exports (Excel) +           │
│    gsheet_exports (Google Sheet "Patentamientos_Enriquecidos_TVS" pestaña "Datos", ID            │
│    1IipdiJ7OgMwCR863LO2EipfszyqoHbSLaaQvxO02zFk) en carpeta 1HYGT5mzRSRSwycx987kXyOOaenF9BUcd.   │
│  ⚠ contables/transformer.py (2026-09-08): transform() rellena 'Modelo Planeamiento' y            
│    'Código Planeamiento' vacíos/null con 'SIN MODELO PLANEAMIENTO'/'SIN CÓDIGO PLANEAMIENTO'; si   
│    el df de PENDIENTES DE ENTREGA no trae esas columnas (rama RUTA6: la query SAP devuelve solo   
│    16 columnas vs 20 en LESA) las crea directamente con el default. Full reload corrido:          
│    python main.py contables sap "PENDIENTES DE ENTREGA" → 3.125 filas (LESA 2.325 + RUTA6 800);   
│    PG verificado: 0 vacíos en ambas columnas ('SIN MODELO PLANEAMIENTO' 803, luego BLITZ ONE 418,  
│    BLITZ FULL ONE 347, etc.).                                                                    
│  tableros/<nombre>/transformer.py  ← Lógica de transformación específica del tablero            │
│                              ⚠ (2026-08-18) load_local_transformer_module espera `transform`, NO│
│                              `transform_local`: crediticios define transform_local → no se       │
│                              aplica; gestioncompras tiene transformer.py con transform() (no-op) │
│                              ▲ biciscargapedidos (2026-11-24): transform() normaliza            │
│                              "FECHA DE LA OFERTA" a YYYY-MM-DD (ISO8601 → mixed/dayfirst →      │
│                              serial Excel; NaT/nulos → "") y post_export_sheets() particiona por │
│                              mes YYYY-MM en pestañas del spreadsheet (DATA primera; chunks de    │
│                              5000 RAW; idempotente; guard 10M celdas)                           │
│                              ⚠ contables (2026-08-14): fill_numeric_empty_values() usa regex      │
│                              r'\bnc\b' (word-boundary) + 'descuento' en numeric_patterns y        │
│                              any(re.search(...)) → NO convierte TEXTO a '0.0' ("Cuenta de         │
│                              Existencias", "Currency", "Referencia 2/3", "U_Financieros").        │
│                                                                                                   │
│  conf/*.env                        ← Variables de entorno con credenciales de cada servicio (única fuente de secretos desde 2026-08-06; 2026-10-30 suma conf/imrp.env para SQL Server IMRP — permisos 600, NO versionado; 2026-11-03 suma conf/ad.env (LDAP) y conf/activity_user.env (PostgreSQL externo activity-user), ambos 600 y NO versionados)   │
│  conf/*.json                       ← Credenciales OAuth2 y Service Account para Google APIs     │
│  .env.template                     ← Plantilla (valores vacíos) de variables de conf/*.env y monitor/.env (2026-08-14)    │
│  .gitignore                        ← Bloques secretos/logs/runtime del repo: conf/, monitor/.env, *.env reales, *.log, *.log.* (rotados .gz, 2026-10-19), *.bkp* (backups, 2026-10-19), .locks/, cache/, exports/, *.db, .venv/, __pycache__, monitor/pylibs, .opencode/, .agents/, .vscode/, .idea/ (2026-08-14)   │
│  .git/ (repo Gitea)                ← Repo git rama master → https://gitea.lesa.ba/aabeijon/ETL.git · primer commit 2026-08-14 (208 archivos, solo código, SIN secretos) · http.sslVerify false repo-local · identidad aabeijon (2026-08-14) · (2026-09-08) push HABILITADO: token en conf/gitea.env (permisos 600, NO versionado) + credential helper conf/gitea_cred_helper.sh (700, lee el token en runtime sin exponerlo) registrado globalmente en git config · commits pusheados 4576e17 (contables encoding+Modelo Planeamiento), 68ada31 (feat working tree: comex, DEPC multi-empresa, watchers), 01d7b69 (docs §13 Git) · REGLA DE ORO: commits SOLO con aprobación humana    │
│                                                                                                   │
│  .locks/*.lock                     ← Archivos de lock (PID|timestamp) para evitar concurrencia  │
│  .locks/scheduler_state.json       ← Persistencia de timestamps de última ejecución             │
│                                                                                                   │
│  cron_*.log                        ← Logs de cada pipeline (scheduler, sap, sheets, etc.; 2026-10-01: + cron_siomaa_full.log)       │
│  cache/excel/                      ← Cache de archivos Excel descargados de Drive               │
│  exports/drive/                    ← Fallback local de exportaciones a Drive                     │
│                                                                                                   │
│  monitor/backend/main.py           ← FastAPI backend (webhooks + WebSocket + API REST). ⚠ (2026-08-03, histórico) :8001 ocupado por /srv/iframes-metabase → 2026-09-18 corre en :8002 (uvicorn); INICIO reusa tablero_run abierto (get_open_tablero_run), EXTRAYENDO_SAP con dedup (create_query_run), ETLStatusPayload acepta 'marca', lifespan cierra sync_run huérfano + close_stale_tablero_runs() (reaper de 'processing'→'interrupted')│
│  monitor/backend/database.py       ← SQLite sync_history.db (mismo esquema sync_run/tablero_run/query_run). 2026-09-18: + get_open_tablero_run(), close_stale_tablero_runs() (reaper 'processing'→'interrupted' + query_run 'extracting' asociados), create_query_run() con dedup (reusa 'extracting' del mismo tablero+query)       │
│  monitor/database.py               ← SQLite con historial de sync_runs, tableros, queries       │
│  monitor/run_watcher.py            ← CLI para ejecutar watchers por fuente                      │
│  monitor/log_watcher.py            ← Parser de logs en tiempo real                              │
│  monitor/watchers/*.py             ← Watchers específicos (SAP, Sheets, Comex, etc.); apuntan al webhook http://localhost:8002/webhook/etl-status (default start_watchers.bat; antes :8001)         │
│  monitor/watchers/imrp.py          ← IMRPWatcher (2026-10-30): subclase de SQLServerWatcher,      │
│                                       FUENTE "imrp", label "IMRP", nodo SQL Server renombrado a  │
│                                       IMRP; parsea cron_imrp.log. También en                   │
│                                       monitor/backend/watchers/imrp.py (segunda implementación). │
│  monitor/watchers/javi.py          ← JaviWatcher (FUENTE javi, 2026-09-18): trackea _current_brand por marca; UN solo POST por evento con fuente "javi_<marca>" + campo 'marca'; resetea _current_brand en SYNC_INICIO/SYNC_FIN (fix: antes hacía DOBLE POST → tablero_run gemelo 'processing' huérfano)          │
│  monitor/backend/watchers/*.py     ← Segunda implementación de watchers (backend)               │
│  monitor/watchers/maestros.py      ← MaestrosWatcher (FUENTE "maestros", hereda _NuevoSapBase,   │
│                                       label "MAESTROS", 2026-09-30); parsea cron_maestros.log   │
│  monitor/watchers/ameller.py       ← AmellerWatcher (2026-11-05): hereda _NuevoSapBase,          │
│                                       FUENTE "ameller", label "AMELLER"; parsea cron_ameller.log│
│  monitor/start_watchers.bat        ← Arranque de watchers en Windows (Server:192.168.83.15); WEBHOOK_URL default :8002; 35 watchers (2026-11-24: + dario_gomez; 2026-11-05: + ameller; 2026-11-04: + control_stock; 2026-10-31: 33→32 al dar de baja finanzas/finanzas_sheets)     │
│                                                                                                   │
│  scripts/*.py                      ← Diagnóstico, migración, tests, mantenimiento y runners; stockmotos_runner.py y asignaciones_magny_runner.py: check_lock PID-vivo (PID vivo → bloquear SIEMPRE); gestion_ventas_repuestos_runner.py (CIERRE 2026-09-15): multi-empresa IDÉNTICO a asignaciones_magny (CompanyDB=empresa real) PERO conserva el fix de expiración por antigüedad age > 15 min (replica lib/etl_cli.py; nota: el comentario en asignaciones_magny_runner.py:40-44 que dice "sin expiración por edad" quedó DESACTUALIZADO — ver Sección 4); pendientes_entrega_motos_jt_runner.py (2026-09-28): clon 1:1 de gestion_ventas_repuestos_runner.py (CompanyDB real, LOCK_EXPIRATION_MINUTES=15, expiración por edad, lock propio .locks/etl_pendientes_entrega_motos_jt.lock); pendientes_repuestos_runner.py (2026-10-08; 2026-11-02): clon del patrón gestion_ventas_repuestos (CompanyDB real, LOCK_EXPIRATION_MINUTES=15, expiración por edad, lock propio .locks/etl_pendientes_repuestos.lock; EMPRESAS LESA/RUTA6/MMSA — MELL EXCLUIDA por decisión de negocio (no tiene repuestos) aunque la query "Pendientes Repuestos - OV+OFV+REM" SÍ existe en las 4 empresas; destino Shared Drive "Repuestos"; corrida 2026-11-02: 6.645 filas sin MELL; 2026-11-04: query renombrada de "Pendientes Repuestos - OV+OFV" a "Pendientes Repuestos - OV+OFV+REM" (+remitos, sin columnas nuevas) y corrida manual 6.756 filas = LESA 4.495 + RUTA6 791 + MMSA 1.470, file_name SIN cambios); siomaa_full_reload_runner.py (2026-10-01; fix 2026-10-30): runner semanal de full reload de la cadena Siomaa (3 pasos: patentamientos → patentamientos_tiers+3 MVs → PATENTAMIENTOS_VINNES_ENRIQUECIDA+enrich+exports; lock propio .locks/etl_siomaa_full.lock 240 min; difiere siomaa/siomaavs_inc/tiers_inc en scheduler_state.json (keeper thread 60s + restore finally); guards de 0 filas aborts; NUEVA refresh_existing_mvs() consulta pg_matviews y refresca SOLO MVs existentes, omite mv_stock_base con WARN (no existe en tiers, sin cards Metabase) → el job ya no falla por la MV faltante; ver Secciones 2.1, 3.3 y 8)       │
│  scripts/asignaciones_repuestos_runner.py ← 2026-11-11: runner export-only JSON (clon de          │
│                                       pendientes_repuestos_runner.py). EMPRESAS LESA/RUTA6/MMSA   │
│                                       (MELL sin la query), get_query_variants() para tolerar       │
│                                       espacios del QName, CompanyDB por chunk + transform_global,  │
│                                       upload_json_to_drive() al Shared Drive "Repuestos"; lock     │
│                                       propio .locks/etl_asignaciones_repuestos.lock (15 min).     │
│                                       2026-11-24: query renombrada "- REPUESTOS (json)" (6.445     │
│                                       filas: LESA 4.008 / RUTA6 974 / MMSA 1.463; LESA usa ahora   │
│                                       la query de la carpeta REPUESTOS/QCategory 37, filtro       │
│                                       SeriesName='VTA REP'). El docstring aún dice el nombre viejo.│
│  scripts/ad_activity_backfill.py    ← Backfill AD one-shot (2026-11-03): CLI --check/--dry-run/    │
│                                       --from/--to/--servers/--include-all/--sample/--validate;     │
│                                       lock propio .locks/etl_ad_activity.lock (O_EXCL + PID);       │
│                                       NO registrado en etl_cli.py ni scheduler.py; escribe a       │
│                                       PostgreSQL EXTERNO DB activity-user; NO cron_*.log.           │
│  docs/*.md                         ← Documentación del sistema
│  ════════════════════════════════════════════════════════════════════════════════════════════╗ │
│  ║ NOTA (2026-08-03): el diagrama decía ~18 pipelines; verificado: el código tiene 70 (2026-12-18: + dario_gomez_pendientes / _asignaciones / _ventas / _facturacion — 4 jobs parciales `main.py dario_gomez sap "<query>"` 14400s/prio3/timeout900/24-7 → cron_dario_gomez.log + etl_dario_gomez.lock COMPARTIDOS con el diario; 66→70; 2026-12-09: + freshness_check — `scripts/freshness_check.py` 3600s/prio3/timeout300 → cron_freshness.log; lee `etl_freshness` de cada DB y sale exit 1 si una tabla supera 26h de proceso o 3d de dato; 65→66; 2026-12-07: + contables_iva_compras_06/_12/_15 — "Iva compras LG" full 86400s/prio3 con ventanas 06-08/12-14/15-17 → cron_contables_iva_compras.log compartido, tabla iva_compras_lg con atomic_refresh (98.038 filas); 62→65; 2026-12-07: + contables_conciliaciones_extractos — "movimientos No Conciliados Extractos" full 3600s/prio3 → cron_contables_conciliaciones_extractos.log (4 empresas, 29.912 filas) y + contables_conciliaciones_mayores — "movimientos No Conciliados Mayores Contables" full 3600s/prio3 → cron_contables_conciliaciones_mayores.log (4 empresas, 127.815 filas); sin fecha → no entran en contables_inc; 60→62; 2026-12-04: + contables_pendientes_lg — "Pendientes de entrega LG" full 3600s/prio3 → cron_contables_pendientes_lg.log (4 empresas, 11.053 filas; 59→60); + contables_stock_lotes — "Stock por LOTES / SERIES" full 3600s/prio3 → cron_contables_stock_lotes.log (LESA+RUTA6, 12.805 filas; 58→59); + contables_planeamiento — "Modelo y Codigo Planeamiento" full 3600s/prio3 → cron_contables_planeamiento.log (solo LESA) y + contables_control_fletes — "Motos_Control Fletes" full 3600s/prio3 → cron_contables_control_fletes.log (LESA+RUTA6); maestros/stock sin fecha → no entran en contables_inc; 56→58; 2026-11-26: + programa_produccion — main.py ameller sqlserver, 600s/prio2/timeout900 → cron_ameller.log compartido, 54→55; 2026-11-24: + dario_gomez — 86400s/prio3/ventana 02-06/timeout900 → cron_dario_gomez.log, lock propio etl_dario_gomez.lock; 2026-11-17: + calidad_series — "Series" full 1800s/prio2/timeout900 desde 2026-11-18 (antes 3600s/prio3) → cron_calidad.log, refresca las 2 tablas de Series cada 30 min (antes cada hora); 2026-11-05: + contables_aging — "Aging" (clientes/proveedores) full 3600s/prio3 → cron_contables_aging.log; ⚠ conteo previo real 51, la doc decía 50: faltaba asignaciones_repuestos; + ameller — "Historia de Cta. Cte." full 3600s/prio3 → cron_ameller.log; 2026-11-04: + control_stock — "Stock x almacén motos" full 3600s/prio3 → cron_control_stock.log; 2026-11-02: + contables_balance — "Balance Provisional" full 3600s/prio3 → cron_contables_balance.log; 2026-10-31: - finanzas_sheets por baja del tablero finanzas, DB finanzas huérfana; 2026-10-30: + calidad_full; + imrp; + contables_precios; + contables_tiposcambio; 2026-10-27: + ventas_pendientes; + ventas_facturacion (⚠ carros_inc NO existe — drift corregido, carros/contables_depc a 1800s); 2026-10-08: + pendientes_repuestos; + auditoria (+18 queries); + contables_gastosfijos; 2026-10-01: + siomaa_full; 2026-09-30: + maestros; 2026-09-28: + pendientes_entrega_motos_jt; 2026-09-10: + gestion_ventas_repuestos)          ║ │
│  ║ entradas en scheduler.py::SCHEDULE (ya reflejadas en la Sección 2.1). El código manda.       ║ │
│  ╚═══════════════════════════════════════════════════════════════════════════════════════════╝                                   │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 10. DIAGRAMA DEL SISTEMA DE MONITOREO

> **ACTUALIZADO 2026-12-09 (frescura por tabla):** además de los watchers de logs, cada carga (SAP, Sheets, Siomaa, DEPC, SQL Server, SQLite) escribe `etl_freshness` en la DB del tablero (`lib/etl_pg.py::record_load`): `last_attempt_at`, `last_success_at` (no se pisa con errores), `last_status`, `rows_last`, `max_date` y `error`. El job `freshness_check` (3600s/prio3 → `cron_freshness.log`) corre `scripts/freshness_check.py`, compara contra el SLO por clase (`freshness_class` en config.json: operativo 6h, gerencial 26h, maestro 72h; override `freshness` o CLI) y sale con `exit 1` si hay alertas; con `conf/notify.env` configurado (`lib/notify.py`) manda la alerta por webhook o SMTP con throttle de 6h y aviso único de recuperación. La tabla `etl_freshness` está protegida de `sync_database_tables()` y **no** es una tabla de negocio. Esto separa "el proceso corrió" de "el dato está fresco" (caso `repuestos`: corría en 0s sin cargar nada).
> **ACTUALIZADO 2026-12-11 (SLO de las tablas de sap_full):** `contables`, `transportes` y `ventas` llevan `"freshness": {"max_age_hours": 10}`. Sus 15 tablas que solo se refrescan en `sap_full` (cada 8 h: stocks, intercompany, pendientes de entrega, auditoría de stocks, etc.) alertaban ~2 h por ciclo contra el SLO operativo de 6 h sin que hubiera falla. Con 10 h se cubre el intervalo de `sap_full` + demora del scheduler; el resto de las tablas de esos tableros sigue con refresco horario.

> **ACTUALIZADO 2026-11-24:** se agregó el watcher `dario_gomez` (35 fuentes). `monitor/watchers/__init__.py` registra 35 watchers y `monitor/start_watchers.bat` arranca 35. Es `DarioGomezWatcher(_NuevoSapBase)` con `FUENTE="dario_gomez"` y label `DARIO GOMEZ`; lee `cron_dario_gomez.log` y emite SYNC_START/INICIO/EXTRAYENDO_SAP/CARGANDO_PG/FIN_EXITO (la copia Siomaa se ve como EXTRAYENDO_SAP con `[FUENTE: Siomaa]`). ⚠ **El proceso NO está corriendo todavía:** hay que relanzar `start_watchers.bat` o iniciar el watcher a mano para que el backend :8002 reciba sus eventos.
> **ACTUALIZADO 2026-11-05:** se agregó el watcher `ameller` (34 fuentes). `monitor/watchers/__init__.py` registraba 34 watchers; `monitor/start_watchers.bat` arrancaba 34. El watcher es `AmellerWatcher(_NuevoSapBase)` con `FUENTE="ameller"` y label `AMELLER`. (2026-11-04: watcher `control_stock`, 33 fuentes; `ControlStockWatcher(_NuevoSapBase)`, `FUENTE="control_stock"`, label `CONTROL STOCK`.)
>
> **NOTA 2026-11-26 (programa_produccion):** el nuevo job `programa_produccion` (`main.py ameller sqlserver`) escribe en `cron_ameller.log`, **compartido** con `ameller` SAP. El `AmellerWatcher` (FUENTE `ameller`) por lo tanto **atribuye las corridas del Programa de Producción a `ameller`** y aparecerán cada ~10 min en `sync_history.db` como si fueran del tablero ameller. No se creó watcher nuevo. ⚠ WARN: evaluar log propio (`cron_programa_produccion.log`) + `ProgramaProduccionWatcher` para separar las métricas; mientras tanto el monitoreo existente no distingue ambas corridas.

> **ACTUALIZADO 2026-11-27 (ameller / programa_produccion):** el `AmellerWatcher` sigue leyendo el `cron_ameller.log` COMPARTIDO y ahora cubre también las corridas del job `ameller` SAP con la **5ª query** ("Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas") sin cambios en `monitor/`: el entrypoint del tablero no cambió (mismo `main.py ameller sap`). El lock propio `etl_programa_produccion.lock` **no cambia el monitoreo**: `programa_produccion` sigue escribiendo en el mismo log y el watcher lo sigue atribuyendo a `ameller` (WARN vigente; falta log/watcher propio). Ese cambio no agregó watchers (seguían 35); luego, el mismo 2026-11-27, `bicicletas_datos` los llevó a 36.

> **NOTA 2026-11-11 (revalidada 2026-11-24):** el runner `asignaciones_repuestos` **NO tiene watcher** (igual que `gestion_ventas_repuestos`, `pendientes_repuestos` y `pendientes_entrega_motos_jt`). Escribe `cron_asignaciones_repuestos.log`, que sí tiene bloque logrotate, pero no está registrado en `monitor/watchers/__init__.py` ni en `start_watchers.bat` (los watchers pasaron a 35 el 2026-11-24 con `dario_gomez`). Si se quiere monitorear en el backend :8002, generarlo con el subagente `monitor-config`. **El incidente del 2026-11-24 (query renombrada en SAP vs config desalineado → [SKIP] de MMSA/RUTA6 y JSON sin datos) NO cambió el monitoreo:** al no haber watcher, el fallo solo se detectaba mirando el JSON/`cron_asignaciones_repuestos.log`; sigue pendiente agregarlo.

> **NOTA 2026-11-24 (biciscargapedidos):** el nuevo hook `post_export_sheets` NO cambia el monitoreo: el watcher `biciscargapedidos` sigue leyendo `cron_biciscargapedidos.log` y el pipeline mantiene el mismo entrypoint (`main.py biciscargapedidos`, job `biciscargapedidos_inc`). No requiere cambios en `monitor/`.

> **ACTUALIZADO 2026-11-27 (bicicletas_datos):** nuevo watcher `monitor/watchers/bicicletas_datos.py` → `BicicletasDatosWatcher(GsheetExportBaseWatcher)` con `FUENTE="bicicletas_datos"` y label `BICICLETAS DATOS`, registrado en `monitor/watchers/__init__.py` (`WATCHERS["bicicletas_datos"]`) y en `monitor/start_watchers.bat` (`cron_bicicletas_datos.log`): **35 → 36 watchers**. Reutiliza los `PATTERNS` de `crediticios.py` (`[EXPORT GSHEET] Procesando:` / `[GSHEET EXPORT] OK ... actualizado con N filas` / `[EXPORT GSHEET] OK ... - N filas` / `[ERROR]`) porque el log export-only SAP → Google Sheets tiene el mismo formato que `biciscargapedidos`. Sin cambios en el backend FastAPI. **El pipeline ya corrió en producción (2026-11-27: 215.109 filas, 2m58s, exit 0) y `cron_bicicletas_datos.log` YA existe**, por lo que el watcher podrá parsearlo en cuanto se levante. ⚠ El proceso del watcher NO queda corriendo: hay que relanzar `start_watchers.bat` (o iniciar el watcher a mano) para que el backend :8002 reciba sus eventos.

> **ACTUALIZADO 2026-12-18 (`dario_gomez` — 4 jobs parciales):** no se agregaron watchers ni se tocó `monitor/` (siguen 36). Los 4 jobs nuevos (`dario_gomez_pendientes` / `dario_gomez_asignaciones` / `dario_gomez_ventas` / `dario_gomez_facturacion`, 14400s/prio3/timeout 900, 24/7) escriben en el **mismo** `cron_dario_gomez.log`, así que `DarioGomezWatcher` (FUENTE `dario_gomez`, label `DARIO GOMEZ`) los captura en el mismo stream que el job diario; en `sync_history.db` las corridas parciales aparecerán atribuidas a `dario_gomez` (no distinguen qué query se refrescó). El lock compartido `etl_dario_gomez.lock` tampoco cambia el monitoreo. ⚠ Como el proceso del watcher puede no estar corriendo (ver nota 2026-11-24), los eventos de estos jobs solo llegarán al backend :8002 si `DarioGomezWatcher` está levantado; mientras tanto, la señal de frescura está en `etl_freshness.last_status='ok'` (DB `dario_gomez`) y en `cron_dario_gomez.log`.

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                        SISTEMA DE MONITOREO (monitor/)                                            │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  ARQUITECTURA:                                                                             │    │
│  │  //═══  ⚠ ESTADO REAL 2026-09-18 ═══════════════════════════════════════════════════════║    │
│  │  ║  EL BACKEND DE MONITOREO CORRE EN EL PUERTO 8002 (uvicorn, monitor/backend/main.py).  ║    │
│  │  ║  · (2026-08-03, histórico) el puerto 8001 estaba OCUPADO por /srv/iframes-metabase →  ║    │
│  │  ║    se movió el backend a :8002 y quedó operativo; verificado en vivo 2026-09-18.       ║    │
│  │  ║  · Los watchers apuntan al webhook http://localhost:8002/webhook/etl-status (default   ║    │
│  │  ║    WEBHOOK_URL en monitor/start_watchers.bat; Server:192.168.83.15).                   ║    │
│  │  ╚══════════════════════════════════════════════════════════════════════════════════════║    │
│  │                                                                                             │    │
│  │  cron_*.log ──▶ [log_watcher.py] ──webhook──▶ [FastAPI Backend :8002] ──WebSocket──▶ [Frontend]│
│  │                                                    │                                         │    │
│  │                                                    ▼                                         │    │
│  │                                              [SQLite: sync_history.db]                       │    │
│  │                                              ├── sync_run (fuente, start, end, status)       │    │
│  │                                              ├── tablero_run (sync_run_id, name, status)     │    │
│  │                                              └── query_run (tablero_run_id, query, rows)     │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  EJECUCIÓN: python monitor/run_watcher.py --fuente sap --log-file cron_sap.log            │    │
│  │                                                                                             │    │
│  │  Watcher lee el log en tiempo real (tail -f) y detecta eventos via regex:                   │    │
│  │  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │    │
│  │  │  Eventos detectados:                                                                  │   │    │
│  │  │  ├─▶ SYNC_INICIO  ">>> INICIO: 2026-07-02 10:00"                                     │   │    │
│  │  │  ├─▶ INICIO      ">>> Iniciando proceso para tablero: ventas"                        │   │    │
│  │  │  ├─▶ TABLA_MAP   "Tabla: INFORME DE VENTAS → informe_de_ventas_motos"               │   │    │
│  │  │  ├─▶ OK/FIN      "INFORME DE VENTAS: 1,234 filas (27.3s)"                            │   │    │
│  │  │  └─▶ SYNC_FIN    ">>> FIN: 2026-07-02 10:14 | Duracion: 14m 23s"                    │   │    │
│  │  └─────────────────────────────────────────────────────────────────────────────────────┘   │    │
│  │                                                                                             │    │
│  │  POST /webhook/etl-status → payload JSON:                                                   │    │
│  │  {                                                                                          │    │
│  │    "tablero": "ventas",                                                                      │    │
│  │    "estado": "INICIO" | "EXTRAYENDO_SAP" | "EXTRAYENDO_SQLSERVER" | "CARGANDO_PG" | "FIN_EXITO" | "ERROR", │
│  │    "timestamp": "2026-07-02T10:00:00",                                                       │    │
│  │    "fuente": "sap",                                                                          │    │
│  │    "query": "...", "tabla": "...", "total_rows": 1234, "duration_seconds": 27.3             │    │
│  │  }                                                                                          │    │
│  │  ⚠ javi (2026-09-18): fuente = "javi_<marca>" si hay marca (si no "javi"); campo extra      │    │
│  │  "marca" ("benelli"|"motomel"|"suzuki"|"morbidelli") cuando _current_brand está set.        │    │
│  │  ⚠ imrp (2026-10-30): monitor/backend/main.py trata EXTRAYENDO_SQLSERVER IGUAL que           │    │
│  │  EXTRAYENDO_SAP → registra/actualiza query_run (dedup) para las extracciones SQL Server.      │    │
│  │  send_event() hace UN SOLO POST por evento (antes doble POST en javi.py:49-54: uno con      │    │
│  │  fuente=javi_<marca> + uno agregado con fuente=javi → tablero_run gemelo con mismo          │    │
│  │  start_time; FIN_EXITO cerraba solo el último y el primero quedaba 'processing' huérfano).  │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  WATCHERS (2026-11-27): monitor/watchers/__init__.py registra 36 watchers en WATCHERS        │
│  │  (2026-11-27: + bicicletas_datos — BicicletasDatosWatcher(GsheetExportBaseWatcher),          │
│  │  FUENTE "bicicletas_datos", label "BICICLETAS DATOS" → cron_bicicletas_datos.log;            │
│  │  2026-11-24: + dario_gomez — DarioGomezWatcher(_NuevoSapBase), FUENTE "dario_gomez",        │
│  │  label "DARIO GOMEZ" → cron_dario_gomez.log; 2026-11-05: + ameller; 2026-11-04: +            │
│  │  control_stock; 2026-10-31: se quitaron finanzas.py y finanzas_sheets.py al dar de baja el    │
│  │  tablero finanzas; antes eran 33 porque imrp había sumado 1 el 2026-10-30).                    │
│  │  comex.py → WATCHERS["comex"] (ComexWatcher, hereda de _NuevoSapBase, FUENTE "comex",        │    │
│  │  label "COMEX"); maestros.py → WATCHERS["maestros"] (MaestrosWatcher, hereda de               │    │
│  │  _NuevoSapBase, FUENTE "maestros", label "MAESTROS", 2026-09-30 → cron_maestros.log);        │    │
│  │  imrp.py → WATCHERS["imrp"] (IMRPWatcher, subclase SQLServerWatcher, FUENTE "imrp",          │    │
│  │  label "IMRP", nodo SQL Server renombrado a IMRP, 2026-10-30 → cron_imrp.log); registrado    │    │
│  │  también en monitor/backend/watchers/imrp.py.                                                 │
│  │  ⚠ calidad_full (2026-10-30) y calidad_series (2026-11-17): NO tienen watcher nuevo; escriben   │
│  │  en cron_calidad.log (COMPARTIDO con calidad_inc) → el watcher de calidad existente monitorea   │
│  │  los 3 jobs con un solo archivo.                                                              │    │
│  │  monitor/start_watchers.bat arranca 36 watchers (2026-11-27: + bicicletas_datos → 36; 2026-11-24: + dario_gomez; 2026-11-05: + ameller; 2026-11-04: 32→33 con control_stock; 2026-10-31: 33→32 al quitar finanzas y    │    │
│  │  finanzas_sheets; imrp sigue registrado desde 2026-10-30).                                    │    │
│  │  ⚠ (2026-10-08) auditoria: PENDIENTE — falta crear monitor/watchers/auditoria.py              │    │
│  │     (hereda _NuevoSapBase, FUENTE "auditoria", label "AUDITORIA", cron_auditoria.log),        │    │
│  │     registrar en __init__.py (WATCHERS["auditoria"]) y agregar a start_watchers.bat.          │    │
│  │     Usar subagente monitor-config para generarlo automáticamente.                             │    │
│  │  javi.py (2026-09-18): JaviWatcher (FUENTE javi) trackea _current_brand por marca; eventos   │    │
│  │  emiten fuente "javi_<marca>" + campo "marca"; en SYNC_INICIO/SYNC_FIN resetea               │    │
│  │  _current_brand = None; UN solo POST por evento (fix doble POST).                            │    │
│  │  WATCHERS log: monitor/start_watchers.bat WEBHOOK_URL default = :8002.                      │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  API ENDPOINTS (FastAPI en puerto 8002):                                                    │    │
│  │  ├─▶ POST /webhook/etl-status         ← Recibe eventos de los watchers                     │    │
│  │  ├─▶ GET  /api/health                  ← Health check + WS connections count               │    │
│  │  ├─▶ GET  /api/history?limit=20&fuente=sap ← Historial de sincronizaciones                │    │
│  │  ├─▶ GET  /api/history/{run_id}        ← Detalle de una sincronización                    │    │
│  │  └─▶ WS   /ws                           ← WebSocket para frontend en tiempo real           │
│  │                                                                                             │
│  │  HARDENING BACKEND javi (2026-09-18) — evita tablero_run/query_run huérfanos:              │
│  │  ├─▶ INICIO reusa tablero_run abierto del mismo sync+name: get_open_tablero_run()          │
│  │  │    (main.py: verifica status='processing' del mismo sync_run_id+name; si existe NO      │
│  │  │    crea gemelo: current_tablero_run_id = el existente).                                  │
│  │  ├─▶ EXTRAYENDO_SAP con dedup: create_query_run() reusa el query_run 'extracting' del      │
│  │  │    mismo tablero_run+query_name (no duplica query_runs por re-emisiones del watcher).   │
│  │  ├─▶ REAPER al arranque (lifespan): close_stale_tablero_runs(now_iso()) marca              │
│  │  │    tablero_run 'processing' con start_time < now → 'interrupted' (+ end_time=now) y      │
│  │  │    sus query_run 'extracting' → 'interrupted'; también cierra el sync_run huérfano       │
│  │  │    abierto (get_last_open_sync_run → close_sync_run 'interrupted').                      │
│  │  └─▶ ETLStatusPayload acepta campo 'marca' (str | None) para javi.                          │
│  │    Verificado en vivo: corrida javi → 1 tablero_run completed + 1 query_run completed;     │
│  │    las 33 huérfanas históricas quedaron 'interrupted'.                                      │    │
│                                                                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐    │
│  │  TIMEOUT POR PIPELINE EN SCHEDULER (fix P3 2026-07-31):                                   │    │
│  │  ├─▶ run_shell() → Popen con start_new_session=True (grupo propio de procesos)            │    │
│  │  ├─▶ proc.wait(timeout=task.get("timeout", DEFAULT_TASK_TIMEOUT=3600s))                    │    │
│  │  ├─▶ sap_full tiene "timeout": 7200 (único que tarda ~20 min reales; el resto 5-80s)      │
│  │  ├─▶ sap_full además tiene "max_delay": 7200 (2026-10-30): deadline duro de intervalo + 2h  │    │
│  │  ├─▶ Ante timeout → killpg(SIGTERM al grupo) → espera 10s → killpg(SIGKILL)                │    │
│  │  └─▶ Devuelve proc.returncode (int); ya no bloquea al scheduler indefinidamente           │    │
│  │                                                                                             │    │
│  │  LOG DEL SCHEDULER (cron_scheduler.log):                                                   │    │
│  │  └─▶ log() escribe UNA sola vez (f.write); print() solo si stdout es TTY (manual).         │    │
│  │       Antes duplicaba cada línea (print redirigido por cron + f.write).                    │    │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 11. LEYENDA DE SÍMBOLOS

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ┌───┐  Inicio/Fin del flujo                                                                      │
│  ──▶  Dirección del flujo                                                                         │
│  ├─▶  Decisión/Condición (rama)                                                                  │
│  │    Continuación vertical del flujo                                                             │
│  └─▶  Acción/Proceso                                                                             │
│  ┌─┐  Bloque de código/función                                                                   │
│  │ │  Datos/Archivo                                                                              │
│  ╔═╗  Nota importante o advertencia                                                               │
│  ...  (omisión de pasos intermedios)                                                              │
│                                                                                                   │
│  Convención de nombres:                                                                           │
│  ├─▶ ¿Pregunta? → Condición booleana                                                             │
│  │     ├─▶ SÍ → rama verdadera                                                                   │
│  │     └─▶ NO → rama falsa                                                                       │
│  └─▶ Acción → Ejecución de función/método                                                        │
│                                                                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```
