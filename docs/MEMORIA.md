# MEMORIA DEL PROYECTO ETL (Engram)

Resúmenes de conversaciones para que un agente nuevo tome contexto. Las entradas nuevas van al final.

---

## [2026-07-31] Creación del sistema de memoria automática (memory-keeper)

### Objetivo
Implementar un subagente `memory-keeper` que mantenga actualizado el diagrama de entendimiento y el engram de conversaciones, con disparo automático desde el agente principal.

### Descubrimientos
- El diagrama (1303 líneas, 11 secciones) está en `/srv/etl/docs/diagrama_de_entendimiento.md`; puede estar desactualizado respecto al código real (regla: confiar en el código y notar discrepancias).
- Los números de línea de las secciones verificados: Sección 1 (3-55), 2 (56-293), 3 (294-719, 3.2 Sheets en 420), 4 (720-784), 5 (785-945), 6 (946-1026), 7 (1027-1098), 8 (1099-1151), 9 (1152-1225), 10 (1226-1281), 11 (1282-1303).
- La config de opencode se carga al iniciar: el subagente nuevo NO estará disponible en la sesión en curso, solo tras reiniciar.

### Logrado
- Creado `.opencode/agents/memory-keeper.md` (subagent, hidden, bash deny). Actualiza diagrama por ENCABEZADO de sección (no por línea) y agrega entradas al final de MEMORIA.md.
- Creado `/srv/etl/AGENTS.md` (raíz, auto-cargado por opencode) con: recuperación de contexto obligatoria (docs/AGENTS.md, secciones del diagrama, última entrada de MEMORIA.md) y reglas de disparo automático de memory-keeper.
- Creado `/srv/etl/docs/MEMORIA.md` (engram inicial).
- Ajustes aplicados al plan original: anclas por encabezado en vez de números de línea; disparo acotado (fin de tarea, no micro-cambios; no re-invocar por ediciones del propio memory-keeper en docs/).

### Próximos pasos
- Reiniciar opencode desde /srv/etl para cargar el subagente y el AGENTS.md de raíz.
- Probar el flujo con una tarea real (ej: validación de duplicados en process_sheets_tablero, Sección 3.2) y verificar: invocación a memory-keeper como tarea hijo, Sección 3.2 actualizada y entrada nueva en MEMORIA.md.

### Archivos relevantes
- /srv/etl/.opencode/agents/memory-keeper.md — subagente que mantiene diagrama + MEMORIA.md.
- /srv/etl/AGENTS.md — instrucciones de contexto y disparo automático para el agente principal.
- /srv/etl/docs/MEMORIA.md — engram de conversaciones (nuevo).
- /srv/etl/docs/diagrama_de_entendimiento.md — fuente única de verdad del ETL (no modificado en esta tarea).

---

## [2026-07-31] Creación de subagentes de control de calidad (code-guardian, config-guardian, log-diagnostician, scheduler-auditor, validador-runner)

### Objetivo
Ampliar el sistema de subagentes de opencode con 5 subagentes de control de calidad que complementan a memory-keeper: vigilan el código, la config de tableros, el scheduler y la integridad de datos.

### Descubrimientos
- El validador (`main_validador.py`) compara Origen (SAP/Sheets/DEPC) vs PostgreSQL con tolerancia < 0.01%; usa `classify_columns`/`aggregate_sap_data` de `lib/validador_sap.py` y `lib/validador_pg.py`.
- `sync_history.db` (`monitor/backend/`) tiene tablas `sync_run`, `tablero_run`, `query_run` (+ metabase_*). Confirmado el esquema: sync_run(id, fuente, start_time, end_time, duration_seconds, status), tablero_run(id, sync_run_id, name, start_time, end_time, status), query_run(id, tablero_run_id, query_name, tabla_name, total_rows, duration_seconds, status).
- El scheduler guarda estado en `.locks/scheduler_state.json` (timestamps epoch por pipeline); lock único `etl_scheduler.lock`; locks de pipeline en `lib/etl_cli.py` (`LOCK_MAP`, expiración 15 min, formato `pid|timestamp`).
- Decisiones del usuario: config-guardian NO verifica existencia de queries/schemas en SAP/Drive (las replican bajo demanda); ambos subagentes operativos (log-diagnostician, validador-runner) reciben bash restringido.

### Logrado
- Creado `.opencode/agents/code-guardian.md` — revisa código contra reglas de oro (bulk loading COPY, CompanyDB, locks, incremental, sin secrets, clean_name). `edit: deny`, `bash: deny`.
- Creado `.opencode/agents/config-guardian.md` — valida estructura de `tableros/*/config.json` (JSON, claves, query+table_name, tablas únicas, lookback_days, use_checkpoint). `edit: deny`, `bash: deny`.
- Creado `.opencode/agents/log-diagnostician.md` — cruza `cron_*.log` con `sync_history.db` para diagnosticar fallos. `edit: deny`, `bash` solo `python3 *`.
- Creado `.opencode/agents/scheduler-auditor.md` — audita ventanas, prioridades, estado y locks del scheduler. `edit: deny`, `bash: deny`.
- Creado `.opencode/agents/validador-runner.md` — ejecuta `python main_validador.py <tablero|fuente>` y resume OK/diffs/no validadas. `edit: deny`, `bash` solo `python main_validador.py *`.
- Actualizado `/srv/etl/AGENTS.md` con la Sección 3 (disparo automático y bajo demanda) + orden típico al cerrar tarea de código.

### Próximos pasos
- Reiniciar opencode desde /srv/etl para cargar los 6 subagentes (memory-keeper + 5 nuevos).
- Probar disparo automático de code-guardian con un cambio real en lib/ o transformer, y validador-runner sobre un tablero.

### Archivos relevantes
- /srv/etl/.opencode/agents/code-guardian.md — revisa código contra reglas de oro.
- /srv/etl/.opencode/agents/config-guardian.md — valida estructura de config.json de tableros.
- /srv/etl/.opencode/agents/log-diagnostician.md — diagnóstico de fallos (logs + sync_history.db).
- /srv/etl/.opencode/agents/scheduler-auditor.md — auditoría del scheduler.
- /srv/etl/.opencode/agents/validador-runner.md — ejecutor del validador de datos.
- /srv/etl/AGENTS.md — Sección 3 con reglas de disparo.

---

## [2026-07-31] Segunda tanda de subagentes (diagram-guard, pipeline-builder, refactor-dedup, sql-reviewer, schema-integrity, monitor-config + extensión scheduler-auditor)

### Objetivo
Ampliar el sistema de subagentes con los propuestos por el usuario (scheduler-doctor, diagram-guard, pipeline-builder, refactor-dedup, sql-reviewer, schema-integrity, monitor-config), evitando redundancia con los existentes.

### Descubrimientos
- `incident-triage` era 100% duplicado de `log-diagnostician` → descartado.
- `scheduler-doctor` solapaba con `scheduler-auditor` y `log-diagnostician` → se fusionó en `scheduler-auditor` (detección de duplicados/zombies con `ps aux`).
- `diagram-guard` solapa conceptualmente con `memory-keeper` → decisión del usuario: agente SEPARADO que solo propone diffs; memory-keeper los aplica.
- `source-connector` solapa con `pipeline-builder` → fusionado: pipeline-builder incluye scaffolding de fuentes nuevas.

### Logrado
- Extendido `.opencode/agents/scheduler-auditor.md` — nueva regla 6 (instancias duplicadas/zombies): `ps aux` permitido, cruza log + estado + procesos, reporta pipelines corridos a medias y sugiere `kill <PID>` sin ejecutarlo.
- Creado `.opencode/agents/diagram-guard.md` — detecta drift código vs diagrama (firmas, pipelines, fuentes, locks, monitoreo, incremental), propone diff para memory-keeper. `edit: deny`, `bash: deny`.
- Creado `.opencode/agents/pipeline-builder.md` — genera tablero nuevo + fuente nueva (patrón etl_<fuente>.py con retry/cache, config.json, transformer.py, registro etl_cli.py, fila scheduler.py). `edit: allow`, `bash` solo `python3 -c *`. Al final invocar config-guardian + code-guardian.
- Creado `.opencode/agents/refactor-dedup.md` — unifica duplicación (etl_sap vs drive_export vs gsheet_excel vs runners), elimina código muerto SIN cambiar comportamiento. `edit: allow`, `bash` solo `python3 -c *`. Coordinar con memory-keeper.
- Creado `.opencode/agents/sql-reviewer.md` — analiza incremental vs full, fechas en TEXT, índices, sync_database_tables y tiempos de sync_history.db. `edit: deny`, `bash` solo `python3 -c *`.
- Creado `.opencode/agents/schema-integrity.md` — audita DB destino antes de tocar producción: tablas/vistas, `_Detalle` DEPC, riesgo DROP CASCADE de etl_pg.py, dry-run. `edit: deny`, `bash` solo `python3 -c *`.
- Creado `.opencode/agents/monitor-config.md` — genera watcher en monitor/watchers/ para pipeline nuevo (patrón base.py). `edit: allow`, `bash: deny`.
- Actualizado `/srv/etl/AGENTS.md` Sección 3 con los nuevos disparos bajo demanda y paso 5 en el orden de cierre.

### Próximos pasos
- Reiniciar opencode desde /srv/etl para cargar los 11 subagentes (memory-keeper + 10 de QA).
- Probar: disparo automático de code-guardian tras un cambio real; diagram-guard sobre una sección sospechosa; validador-runner sobre un tablero.

### Archivos relevantes
- /srv/etl/.opencode/agents/diagram-guard.md — drift detector (propone diffs, no edita).
- /srv/etl/.opencode/agents/pipeline-builder.md — generador de tableros/fuentes.
- /srv/etl/.opencode/agents/refactor-dedup.md — desduplicación de lógica.
- /srv/etl/.opencode/agents/sql-reviewer.md — análisis de performance de queries.
- /srv/etl/.opencode/agents/schema-integrity.md — auditoría de esquema pre-producción.
- /srv/etl/.opencode/agents/monitor-config.md — generador de watchers de monitoreo.
- /srv/etl/.opencode/agents/scheduler-auditor.md — extendido con detección de duplicados/zombies.

---

## [2026-08-03] Arreglo de expected_tables en etl_sap.py para tableros híbridos (sqlserver/depc/cifs)

### Objetivo
Corregir bug en `lib/etl_sap.py` donde el pipeline SAP borraba tablas de otras fuentes (SQL Server, DEPC, CIFS) al procesar un tablero híbrido, debido a que no estaban en la lista de `expected_tables`.

### Descubrimientos
- `etl_pg.py::sync_database_tables()` borra tablas de la DB que no estén en la lista `expected_tables` pasada por el pipeline.
- El pipeline SAP solo incluía sus propias queries; si el tablero tenía `sqlserver_queries` o `depc_queries`, esas tablas desaparecían en cada corrida de SAP.

### Logrado
- Modificado `lib/etl_sap.py`: `expected_tables` ahora incluye las tablas de `sqlserver_queries`, `depc_queries` y `cif_queries` además de las queries SAP y `sincro_date`.
- Verificado con tablero `transporteplanta` (SAP + SQL Server).

### Próximos pasos
- Monitorear si otros tableros híbridos (ej: contables) presentan este problema.
- Subir a Gitea con aprobación del humano.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — logic de `expected_tables` extendida.

---

## [2026-08-05] Soporte para guardar JSON en querygsheet_sap

### Objetivo
Permitir que las queries SAP de tipo `querygsheet_sap` guarden también un backup en formato JSON en Google Drive, para consumo de otras aplicaciones (ej: Metabase frontend).

### Descubrimientos
- La clave `save_json: true` y `json_file_name` en `config.json` disparan esta funcionalidad.
- Se usa `lib/etl_drive_export.py::upload_json_to_drive`.

### Logrado
- Modificado `lib/etl_sap.py` para detectar la clave `save_json` y ejecutar la subida.
- Probado con tablero `gestioncompras`.

### Próximos pasos
- Verificar cuota de Google Drive si se usa para muchos tableros.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — integración con `upload_json_to_drive`.
- /srv/etl/lib/etl_drive_export.py — función de exportación JSON.

---

## [2026-08-10] Tabla especial sincro_date en SAP

### Objetivo
Implementar una tabla `sincro_date` en cada base de datos de tablero procesada por SAP, que contenga la fecha y hora de la última sincronización exitosa.

### Descubrimientos
- Se necesita para mostrar frescura de datos en Metabase.
- No puede ser una query normal porque depende del tiempo de ejecución del ETL.

### Logrado
- Modificado `lib/etl_sap.py` para crear/actualizar la tabla `sincro_date` (1 sola fila con `CURRENT_TIMESTAMP`) al final de la ejecución, incluso si falla alguna query (bloque `finally`).
- Integrado en `sync_database_tables`.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — manejo de `sincro_date`.

---

## [2026-08-13] Sincronización Incremental Contables y corrección TaxDate Bicicletas

### Objetivo
Habilitar modo incremental para queries contables y arreglar el fallo de de-duplicación por columna inexistente en bicicletas.

### Descubrimientos
- En `contables`, la query "Trazabilidad Entregas / FC - Motos" usa `TaxDate` de SAP pero se renombra a "Fecha Entrega" en el SELECT.
- En `bicicletas`, la query emite `DocDate` pero la config pedía `TaxDate` → error en el DELETE del incremental.

### Logrado
- Actualizado `tableros/contables/config.json`: `date_column` seteada a "Fecha Entrega" para modo incremental.
- Identificado que `bicicletas` requiere cambio en SAP (OUQR) pero el usuario no tiene permisos de UPDATE en SAP. Pendiente.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — ajuste de columna de fecha.

---

## [2026-08-14] Migración a Gitea y Reescritura del Validador Único

### Objetivo
Inicializar el repositorio Git en el servidor, configurar exclusiones y unificar los validadores fragmentados en una herramienta única y robusta.

### Descubrimientos
- Existían `lib/validador_sap.py` y `lib/validador_pg.py` con lógica duplicada y asimetrías en filtros de fecha.
- El validador fallaba con números formateados como texto (p.ej. con '$' o comas).

### Logrado
- Inicializado repo Gitea (`origin/master` → `aabeijon/ETL`). Primer commit con 208 archivos (solo código).
- Creado `.gitignore` estricto (bloquea `conf/`, `.locks/`, logs, secretos).
- Creado `main_validador.py` (810 líneas): unifica validación de SAP, Sheets, DEPC, SQL Server, SQLite, Siomaa.
- Implementada coerción numérica robusta y simetría de filtros `DocDate >= 2021-06-01`.

### Archivos relevantes
- /srv/etl/main_validador.py — Validador universal.
- /srv/etl/.gitignore — Configuración de exclusiones.

---

## [2026-08-18] Refactor de Gestión Compras y Escalabilidad de Drive Write

### Objetivo
Optimizar el tablero `gestioncompras` para usar un único spreadsheet con múltiples pestañas y mejorar `lib/gsheet_write.py`.

### Descubrimientos
- Crear múltiples archivos en Drive es lento y desordenado.
- `gsheet_write.py` no manejaba bien la creación de pestañas nuevas si ya existía el archivo.

### Logrado
- `lib/gsheet_write.py`: mejorada función `_ensure_tab` (reusa pestañas, maneja Sheet1 default).
- `tableros/gestioncompras/config.json`: configurado para exportar 2 queries a pestañas distintas del mismo archivo "DATOS_METABASE".

### Archivos relevantes
- /srv/etl/lib/gsheet_write.py — soporte multi-pestaña robusto.
- /srv/etl/tableros/gestioncompras/config.json — unificación de archivos.

---

## [2026-08-19] Enriquecimiento CompanyDB, itemName y custmrName en siomaavs

### Objetivo
Enriquecer el tablero `siomaavs` con datos de SAP (vinnes) para identificar a qué empresa pertenece cada patentamiento y qué ítem/cliente fue.

### Descubrimientos
- El enriquecimiento se hace cross-DB entre la base `siomaavs` (patentamientos API) y la base `vinnes` (entregas SAP).
- Se debe tomar la entrega más reciente por VIN (`DISTINCT ON`).

### Logrado
- Modificado `lib/etl_siomal.py` (`_enrich_siomaavs`): suma columnas `CompanyDB`, `itemName`, `custmrName` mediante un UPDATE con JOIN a una tabla temporal de matches.
- Sincronizado en `tableros/siomaavs/transformer.py` para ejecuciones manuales.

### Archivos relevantes
- /srv/etl/lib/etl_siomal.py — motor de enriquecimiento cross-DB.

---

## [2026-08-21] Soporte genérico para exportaciones a Drive en Siomaa

### Objetivo
Implementar una funcionalidad genérica en el motor de Siomaa para exportar datos enriquecidos a Google Drive con filtros opcionales, respondiendo al pedido de exportar patentamientos de la marca TVS.

### Descubrimientos
- El pipeline de Siomaa (`etl_siomal.py`) procesa tableros que pueden ser fuente directa de la API o derivados (enriquecidos).
- Se requiere una implementación que no dependa de lógica cableada por tablero, usando la configuración en `config.json`.

### Logrado
- Modificado `lib/etl_siomal.py`: implementada función `_handle_siomaa_drive_exports` que lee de PostgreSQL, aplica filtros por columna/valor y sube como Excel usando `lib/etl_drive_export.py`.
- Actualizado `tableros/siomaavs/config.json`: añadida exportación filtrada por MARCA: "TVS" a la carpeta `1HYGT5mzRSRSwycx987kXyOOaenF9BUcd`.
- Verificado: generado y subido exitosamente `Patentamientos_Enriquecidos_TVS.xlsx` (12,221 filas).

### Próximos pasos
- Evaluar si otros tableros derivados de Siomaa (ej: tiers) requieren exportaciones similares.
- Recordatorio: solicitar aprobación para commit a Gitea.

### Archivos relevantes
- /srv/etl/lib/etl_siomal.py — soporte genérico `drive_exports`.
- /srv/etl/tableros/siomaavs/config.json — configuración de la exportación TVS.
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 3.3 actualizada con el flujo de exportación.

---

## [2026-08-24] Export SQL Server → Google Sheets en transportes ("Documentos ruteados")

### Objetivo
Agregar una exportación a Google Sheets del DataFrame de SQL Server del tablero transportes (query "Documentos_ruteados" → spreadsheet "Documentos ruteados"), manteniendo intacta la carga a PostgreSQL.

### Descubrimientos
- "Documentos_ruteados" proviene de SQL Server (`SELECT * FROM SYNC_PROD.dbo.Documentos_ruteados`), NO es una query SAP. Se carga a PG como tabla `DocumentosRuteados` (FULL replace).
- Los 4 sheets actuales del tablero transportes se generan vía `querygsheet_sap` y TODOS apuntan a la misma spreadsheet compartida `1OvBOPYIaRBZrb21GQdCck3P0A5FKt107` (con `file_name` distintos). El nuevo export de SQL Server reutiliza ESE MISMO id de spreadsheet (diferente pestaña `tab`), es decir no usa una carpeta Drive separada.

### Logrado
- `lib/etl_sqlserver.py` (`process_sqlserver_tablero`): import nuevo `from lib.gsheet_write import upload_dataframe_to_gsheet`. Tras la carga PG de cada query (después de cerrar `with engine.begin()`, manteniendo `psql_insert_copy`), si el entry de `sqlserver_queries` es dict y tiene clave `gsheet`, exporta `df_batch` (columnas en mayúsculas + transform local) con `upload_dataframe_to_gsheet(df_batch, folder_id, file_name, sheet_name=sq.get("tab"))`. Se loguea con `log_export_start`/`log_export_ok`. La carga PG queda INTACTA.
- `tableros/transportes/config.json` (entry de "Documentos_ruteados"): agregadas claves `"gsheet": "1OvBOPYIaRBZrb21GQdCck3P0A5FKt107"` y `"file_name": "Documentos ruteados"`. Ahora además de cargar a PG exporta al spreadsheet compartido del tablero.
- QA: `code-guardian` y `config-guardian` OK.
- El export corre por el pipeline existente `transportes_sqlserver` (`main.py transportes sqlserver`), sin cambios en el scheduler.

### Próximos pasos
- Solicitar aprobación humana para commit a Gitea.
- Verificar el spreadsheet "Documentos ruteados" generado en la próxima corrida del pipeline `transportes_sqlserver`.

### Archivos relevantes
- /srv/etl/lib/etl_sqlserver.py — soporte gsheet export en `process_sqlserver_tablero`.
- /srv/etl/tableros/transportes/config.json — claves `gsheet` + `file_name` en el entry "Documentos_ruteados".
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 3.9 y Sección 9 actualizadas.

---

## [2026-08-24] Google Sheets robusto ante datasize grande: "Documentos ruteados" (198.356 filas) OK

### Objetivo
Que la exportación a Google Sheets de "Documentos ruteados" (SQL Server, tablero transportes) — 198k filas — funcione en la misma spreadsheet compartida que usan los exports SAP del tablero, resolviendo los errores de escritura aparecidos al probarla.

### Descubrimientos
- Al probar la escritura aparecieron 3 errores en `lib/gsheet_write.py`:
  1. "Object of type Timestamp is not JSON serializable": `convert_value` no sabía serializar tipos pandas/numpy/datetime.
  2. HTTP 500 de Google al escribir 198k filas en un único request: `values.update` por toda la hoja a la vez superaba el límite.
  3. "Range exceeds grid limits. Max rows: 10000": la hoja no tenía espacio en grilla para tantas filas.
- "Documentos_ruteados" en ese momento traía 198.356 filas de SQL Server (no SAP), todas exportables.

### Logrado
- `lib/gsheet_write.py` (`_write_dataframe_to_sheet`):
  - Mejorada `convert_value`: serializa Decimal→float, numpy (integer/floating→.item(), bool_→bool, ndarray→tolist), pandas (NaT→'', Timestamp/Timedelta→str) y datetime/date→str.
  - Escritura por CHUNKS de 10000 filas: `values.update` por bloque con rangos `A<start>:<col><end>`.
  - Expansión de `gridProperties.rowCount` de la hoja a `total_rows` vía batchUpdate (`updateSheetProperties`) ANTES del loop de chunks, solo si `total_rows > grid_rows`.
- Verificado con un run real: `python main.py transportes sqlserver` escribió "Documentos ruteados" con 198.356 filas OK sin errores.
- QA: `code-guardian` aprobado.

### Próximos pasos
- No olvidar que falta subir los cambios a Gitea con aprobación humana.
- `lib/etl_sqlserver.py`: el export a gsheet ya está condicionado a la clave `gsheet` (documentado); mantener.

### Archivos relevantes
- /srv/etl/lib/gsheet_write.py — serialización robusta, chunking 10k y expansión de grid para >10k filas (2026-08-24).
- /srv/etl/lib/etl_sqlserver.py — export a gsheet condicionado a clave `gsheet` (ya documentado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 3.9 y Sección 9 actualizadas (línea de `gsheet_write`).

---

## [2026-08-25] Siomaa patentamientos sin datos desde el 20: causa raíz starvation + fix preventivo en scheduler

### Objetivo
Investigar por qué la tabla `siomaa.patentamientos` "no traía nada desde el 20" y aplicar un fix preventivo para que el pipeline diario no vuelva a quedar hambreado. Como memory-keeper: actualizar el diagrama y registrar el engram.

### Descubrimientos
- La API de Sioma respondía OK (HTTP 200 con datos); el problema NO era la fuente. El pipeline `siomaa` no se ejecutaba desde 2026-08-21 02:43 (4 días).
- **Causa raíz = STARVATION en la ventana 00:00-06:00**: `siomaa` tenía prioridad 5 (la más baja). La ventana estaba saturada por `contables_inc` (prio 1, cada 300s) y ~20 tareas de prio 2-3, y `scheduler.py` solo corre UNA tarea por tick → `siomaa` nunca ganaba un tick.
- Un tick solo ejecuta el pipeline elegido (`due.sort(key=priority)` + `task = due[0]`), sin mecanismo que corrija tareas degradadas por atraso real.
- El backfill inicial (`main.py siomaa`, lookback 3d) dejó un hueco: faltaba 08-21 (el lookback arrancaba en 08-22) y 08-20 estaba con undercount (DB 2114 vs API 3173).
- 08-23 NO tiene datos por diseño: la API devuelve 0 ese día (fin de semana) — esperado, no es un hueco.

### Logrado
- Backfill + reparación de datos:
  - `main.py siomaa` → descargó incremental desde API.
  - Re-fetch desde API en `siomaa.patentamientos` y reproceso de `tiers.patentamientos_tiers` y `siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA` (DELETE >= fecha + reinsert, bulk COPY).
  - Estado final verificado: max FECHA = 2026-08-24; 08-20=3173, 08-21=3270, 08-22=882, 08-24=4016; total ~3.030.518 filas.
- Fix preventivo en `/srv/etl/scheduler.py`:
  1. Prioridad del pipeline `siomaa` en `SCHEDULE` de 5 → 3.
  2. **Overdue guard** en `main()`: tras `due.sort(key=lambda x: x["priority"])`, itera `due` y elige la tarea con mayor ratio `(now - last_run[name]) / interval` cuando ese ratio >= 2, priorizando tareas diarias hambreadas por grado real de atraso; en estado normal (todas < 2x) respeta `due[0]`.
- Próxima corrida: el overdue guard + prio 3 sumando la ventana 00-06 asegura que `siomaa` se ejecute en la próxima ventana.

### Próximos pasos
- Notar que 08-23 no tiene datos por API=0 (fin de semana) — no es un error.
- Verificar en la próxima ventana 00-06 que el overdue guard corra `siomaa` con normalidad.
- QA sugerido: `scheduler-auditor` (ventanas/prioridades/locks) y `validador-runner` siomaa para confirmar integridad tras el reproceso.
- Solicitar aprobación humana para commit a Gitea (cambio en scheduler.py).

### Archivos relevantes
- /srv/etl/scheduler.py — prioridad `siomaa` 5→3 + overdue guard en main() (2026-08-25).
- DBs `siomaa`, `tiers`, `siomaavs` — backfill/reparación de `siomaa.patentamientos`, `tiers.patentamientos_tiers`, `siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA`.
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 2.1 (SCHEDULE: siomaa prio=3 + overdue guard) y Sección 3.3 (nota incidente/backfill).
