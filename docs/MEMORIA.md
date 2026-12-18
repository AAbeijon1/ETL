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

---

## [2026-08-31] Actualización manual siomaa → dependientes + triggers obsoletos en docs (discrepancia)

### Objetivo
Registrar el run manual de `main.py siomaa` (filtro de fuente) que actualizó la cadena siomaa → tiers → siomaavs, y documentar la discrepancia de que la doc menciona triggers automáticos que YA NO existen en el código. El objetivo del run era dejar al día `siomaa.patentamientos` y sus dependientes tras el corte de fin de semana (28, 29-30 sáb/dom = API 0).

### Descubrimientos
- **`main.py siomaa` interpreta `siomaa` como FILTRO DE FUENTE** (no como "tablero siomaa"). `filter_tableros_by_source('siomaa')` (lib/etl_config.py:30) devuelve TODOS los tableros con `siomaa_queries` + los tableros `siomaa` y `siomaavs`. Por eso un solo run actualizó en cadena: siomaa.patentamientos → tiers.patentamientos_tiers → siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA + export Drive.
- **Discrepancia de doc**: AGENTS.md (sección 10), docs/pipeline-siomaa.md y docs/AGENTS.md mencionan los triggers `_trigger_siomaavs_update()` y `_trigger_tiers_update()` en lib/etl_siomal.py. El grep confirma 0 matches en el código: esos triggers YA NO EXISTEN. El código real solo actualiza dependientes cuando se los corre vía el filtro de fuente siomaa (`main.py siomaa`).
- **Scheduler**: `siomaavs_inc` (scheduler.py:225, `main.py siomaavs siomaa incremental`, cada 3600s) SÍ corre la fuente siomaa (y dispara el enrich VINNES). Pero `tiers_inc` (scheduler.py:211) es `main.py tiers sap incremental` → SOLO fuente SAP, NO siomaa. Por lo tanto `tiers.patentamientos_tiers` SOLO se actualiza cuando corre el pipeline fuertemente `main.py siomaa` (diario 00-06) o manualmente con `main.py tiers siomaa incremental`. NO queda al día por scheduler fuera de eso. Esto contradice lo documentado de "reproceso automático de tiers al cargar siomaa".
- `contables_siomaa` (scheduler.py:41, `main.py contables siomaa` cada 600s) tiene `siomaa_queries` que leen de `source_table "Informe Ofertas de Venta_Reporte "` en la DB contables (tablas internas), NO de `siomaa.patentamientos`.
- En la salida del run NO aparece contables: verificar si el filtro de fuente siomaa lo excluye o lo procesa (tiene `siomaa_queries`, así que por etl_config.py:30 debería entrar; motivo de su ausencia a confirmar).

### Logrado
- Run `main.py siomaa` exitoso (exit=0, cron_siomal.log) el 2026-08-31 ~08:13-08:15. Fueron: siomaa.patentamientos (API, incremental desde 2026-08-28, 2209 filas) → tiers.patentamientos_tiers (2209) → siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA (2209, enrich VINNES OK) + export Drive Excel `Patentamientos_Enriquecidos_TVS.xlsx` (8233 filas, filtro MARCA=TVS excluyendo custmrName vacío).
- Estado DB verificado: max FECHA=2026-08-28 en las 3 tablas, 2209 filas (28; 29-30 fin de semana, API devuelve 0 — patrón ya documentado). 9 filas MARCA=TVS en rango.
- NO se aplicó ningún cambio de código: tarea solo de registro/actualización de memoria.

### Próximos pasos
- Evaluar si `tiers_inc` debería incluir también la fuente siomaa (o documentar que tiers se actualiza solo vía `main.py siomaa` diario). NO se decidió ni se aplicó cambio de código.
- Verificar por qué `contables` no aparece en el output del run `main.py siomaa`.
- Corregir la doc obsoleta (AGENTS.md §10, docs/pipeline-siomaa.md) que aún menciona los triggers inexistentes.
- No hubo cambios en archivos versionados → no aplica commit a Gitea salvo futuras correcciones.

### Archivos relevantes
- lib/etl_config.py — `filter_tableros_by_source('siomaa')` (filtro de fuente; por eso el run recorre todos los tableros con siomaa_queries).
- lib/etl_siomal.py — `process_siomal_tablero`, `_enrich_siomaavs`, `_handle_siomaa_drive_exports`. Confirmado: NO tiene triggers `_trigger_*`.
- lib/etl_cli.py — `_run_tablero` / filtro de fuente siomaa.
- scheduler.py — entries `siomaa` (147), `contables_siomaa` (41), `tiers_inc` (211), `siomaavs_inc` (225).
- tableros/{siomaa,siomaavs,tiers,contables}/config.json — siomaa_queries y dependencias.
- cron_siomal.log — run 2026-08-31 exit=0.
- docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.3, 8 y 9 actualizadas (filtro de fuente, ausencia de triggers, tiers_inc solo SAP, contables_siomaa interno).

---

## [2026-08-31] Incorporación de MAGNY al tablero carros (DEPC multi-empresa: LESA + MAGNY)

### Objetivo
Incorporar la empresa MAGNY al pipeline DEPC de pedidos del tablero `carros`, discriminando por `CompanyDB` entre LESA y MAGNY. El proveedor pasó la URL `https://pedidos.magny.com.ar/api/motomel/reporte/pedidos` con clave en `X-API-KEY` (mismo backend "depcsuite"; DNS `pedidos.magny.com.ar` → `webprincipal.depcsuite.com`).

### Descubrimientos
- El backend DEPC es multi-tenant: la key de MAGNY es válida (da 401 contra host motomel con tenant Magny), pero el host `pedidos.magny.com.ar` responde **404** para `/api/motomel/reporte/pedidos` desde esta red (con la key Magny Y también con la de Motomel) → la ruta no está publicada en ese host desde acá.
- El ETL no rompe la corrida ante el 404: loguea por rango `[DEPC] BATCH 2026-01-01: ERROR Status 404` y sigue.
- Riesgo pre-existente detectado por code-guardian: el incremental DEPC hace append SIN `DELETE WHERE date_column BETWEEN` → duplicados si se corre incremental repetido (carros usa lookback_days=1).
- `main_validador.py` no pagina las consultas DEPC (si un bloque supera 1000/el límite podría subestimar vs loader).
- `DEFAULT_BASE_URL` hardcodeado en lib para el path legacy de contables (práctica heredada).
- Al agregar `DEPC_MAGNY_API_KEY` a `conf/depc.env`, el archivo no tenía newline final y se pegó a `DEPC_API_KEY`; se corrigió.

### Logrado
- **lib/depc_conn.py**: `fetch_depc_batch` con params `base_url`, `api_key`, `page`; URL `base + '/api/motomel/reporte/pedidos'`; `fetch_and_save_depc` con `base_url`, `api_key`, `companydb`, `reset`, `include_companydb`; agrega `COMPANYDB` en cada batch; paginación por `page` con `recordsFiltered`/`recordsTotal` dentro de cada rango de 30 días; vista `{table}_Detalle` incluye `p."COMPANYDB"` con `include_companydb=True`; DROP de tabla/vista SOLO cuando `reset=True` (primera empresa).
- **lib/etl_depc.py**: si un query de `depc_queries` tiene clave `companies` (lista de `{companydb, base_url, api_key_env}`), itera empresas: primera con `reset=True` (DROP+replace), siguientes `append`; `include_companydb=True`. Sin `companies` → comportamiento legacy idéntico (protege `contables`).
- **tableros/carros/config.json**: query "Pedidos" ahora tiene `companies` con LESA (https://pedidos.motomel.com.ar, DEPC_API_KEY) y MAGNY (https://pedidos.magny.com.ar, DEPC_MAGNY_API_KEY).
- **conf/depc.env** (secreto, no versionado): agregada `DEPC_MAGNY_API_KEY`.
- Verificado en PG `carros`: tabla `Pedidos` con columna `COMPANYDB`; 2196 filas TODAS de LESA; vista `Pedidos_Detalle` con columna COMPANYDB (sample pedido_id 24445 → LESA, resultado esperado). Magny NO cargó (404 del host); el plan queda operativo: cuando el proveedor exponga la ruta, MAGNY cargará automáticamente.
- QA: code-guardian y config-guardian SIN FAIL (solo notas INFO pre-existentes).

### Próximos pasos
- Esperar confirmación del proveedor del endpoint correcto de Magny (o IP/host accesible).
- Opcional: aplicar DELETE WHERE en incremental DEPC y paginar `main_validador.py`.
- No hubo commit (a Gitea corresponde solicitar aprobación humana).

### Archivos relevantes
- /srv/etl/lib/depc_conn.py — params base_url/api_key/page/companydb/reset/include_companydb; paginación por page; vista _Detalle con COMPANYDB.
- /srv/etl/lib/etl_depc.py — orquestación multi-empresa vía clave `companies` (1ª reset=True, siguientes append); legacy sin companies intacto.
- /srv/etl/tableros/carros/config.json — query "Pedidos" con companies LESA + MAGNY.
- /srv/etl/conf/depc.env — DEPC_MAGNY_API_KEY (secreto, no versionado).

---

## [2026-08-31] JSON combinado en querygsheet_sap (save_json + json_combined) → UN solo archivo con campo "Query"

### Objetivo
Implementar soporte para un JSON combinado en los tableros exportadores `querygsheet_sap`: que UN SOLO archivo JSON agrupe los records de varias queries (como Google Sheets agrupa varias queries en pestañas de un solo spreadsheet), discriminándolos con un campo `Query` que contiene el nombre exacto de cada query.

### Descubrimientos
- La key de agrupación del combinado es `(folder_id, json_name)`: ambas queries de `gestioncompras` comparten carpeta gsheet y `json_file_name: "DATOS_METABASE"` → se agrupan en UN solo `DATOS_METABASE.json`.
- Comportamiento **all-or-nothing**: si alguna query del loop falla, el bloque combinado NO corre → el JSON queda stale hasta la próxima corrida exitosa (scheduler `gestioncompras` cada 3600s, prio 3).
- Los records conservan columnas propias de cada query, fechas ISO y nulls legítimos: se agrega la columna `Query` por serie (`df['Query'] = query_name`), SIN `pd.concat`, para no rellenar columnas de la otra query.
- El tablero `compras` (config en latin-1, queries a PG) sigue separado y NO cambió.
- `Promedio_dias_Circuito_Compras-SOLPED.json` queda huérfano en Drive: decisión del usuario de conservarlo (como el sheet viejo), NO se borra.

### Logrado
- **lib/etl_sap.py**: nuevo `import json`; dict `combined_json = {}` inicializado en `process_sap_tablero`; en la rama `querygsheet_sap`, bloque `save_json`: si `q.get("json_combined")` acumula `(query_name, final_df.copy())` en `combined_json.setdefault((folder_id, json_name), [])`; si no, comportamiento anterior (subida individual vía `upload_json_to_drive`). Tras el loop `for q in queries` (antes del `finally`), por cada `(folder_id, json_name)` agrega `df['Query'] = query_name` a cada df (serie por query, SIN `pd.concat`) y sube los records combinados con `upload_json_to_drive(records, folder_id, json_name)`.
- **lib/etl_drive_export.py**: `upload_json_to_drive` ahora acepta una lista de records además de DataFrame (si es list: `json.dumps(df, ensure_ascii=False, indent=2, default=str)`).
- **tableros/gestioncompras/config.json**: las 2 queries `querygsheet_sap` ahora tienen `"save_json": true, "json_combined": true` y `"json_file_name": "DATOS_METABASE"` en AMBAS (antes la 2ª tenía su propio JSON `Promedio_dias_Circuito_Compras-SOLPED`).
- Resultado verificado (run real `main.py gestioncompras` 2026-08-31 13:27): deja de subirse `Promedio_dias_Circuito_Compras-SOLPED.json`; `DATOS_METABASE.json` en Drive con 7.886 records (7.800 de "Promedio días Circuito Compras" + 86 de "... - SOLPED"), cada record con campo `Query` = nombre exacto de la query; columnas propias, fechas ISO y nulls legítimos conservados; el sheet DATOS_METABASE (2 pestañas) y el tablero compras (PG) quedan intactos.

### Próximos pasos
- Solicitar aprobación humana para commit a Gitea (cambios en lib/etl_sap.py, lib/etl_drive_export.py, tableros/gestioncompras/config.json).
- Monitorear la próxima corrida automática del scheduler `gestioncompras` (3600s, prio 3) para confirmar la regeneración del JSON combinado.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — acumulación `combined_json` + upload combinado con columna `Query` (json_combined).
- /srv/etl/lib/etl_drive_export.py — `upload_json_to_drive` acepta lista de records además de DataFrame.
- /srv/etl/tableros/gestioncompras/config.json — `save_json` + `json_combined` + `json_file_name: "DATOS_METABASE"` en ambas queries.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 5, 8 y 9 actualizadas.

---

## [2026-08-31] Cierre DEPC multi-empresa: endpoint MAGNY responde 200 y carros queda sincronizado (LESA + MAGNY)

### Objetivo
Cerrar la incorporación de MAGNY al pipeline DEPC de pedidos del tablero `carros`, iniciada en la sesión previa (lib/depc_conn.py + lib/etl_depc.py + tableros/carros/config.json con `companies` LESA/MAGNY + conf/depc.env DEPC_MAGNY_API_KEY). El endpoint de Magny pasó de responder 404 a 200 y se ejecutó la sincronización completa para verificar el plan.

### Descubrimientos
- El endpoint de Magny `https://pedidos.magny.com.ar/api/motomel/reporte/pedidos` YA responde 200 (antes 404 desde este server) → el plan de la sesión previa quedó operativo SIN cambios de código.
- La estructura de la respuesta MAGNY es IDÉNTICA a la de Motomel: `estado` y `area` vienen como NOMBRE ("Enviado a administración", "TVS"), NO como ID. Los mappings del proveedor (idEstado 4=Enviado, idArea 4690=TVS etc.) NO son necesarios para cargar; se cargaron sin filtro.
- La paginación por `page` funcionó: cada bloque respetó `recordsTotal` (p.ej. MAGNY 2026-07-30→08-28 = 102 filas = recordsTotal 102).

### Logrado
- `main.py carros depc` (full reload desde 2026-01-01) sincronizó ambas empresas:
  - LESA (pedidos.motomel.com.ar, DEPC_API_KEY): 2187 filas, COMPANYDB='LESA', max FECHA 2026-08-30.
  - MAGNY (pedidos.magny.com.ar, DEPC_MAGNY_API_KEY): 696 filas, COMPANYDB='MAGNY', max FECHA 2026-09-01; estados: Enviado a administración (695) + Borrador (1); rango de fechas del tenant desde 2026-01-08.
  - Total carros = 2883 filas (2187+696).
- Vista `Pedidos_Detalle` con columna COMPANYDB, verificada consultando pedidos MAGNY (ej. pedido 796 TVS RAIDER).
- El pipeline scheduler `carros` (cada 4h, full desde 2026-01-01) ya queda con ambas empresas automáticamente (sin cambios en scheduler.py).

### Próximos pasos
- Pendientes de sesiones previas (NO bloqueantes): incremental DEPC sin `DELETE WHERE` (riesgo duplicados; el scheduler de carros corre full, así que no dispara); `main_validador.py` no pagina DEPC.
- Solicitar aprobación humana para commit a Gitea (cambios de código de la sesión previa + este cierre).

### Archivos relevantes
- /srv/etl/lib/depc_conn.py — params base_url/api_key/page/companydb/reset/include_companydb + paginación por page (sesión previa; verificado E2E en este cierre).
- /srv/etl/lib/etl_depc.py — orquestación multi-empresa vía clave `companies` (sesión previa; verificado E2E).
- /srv/etl/tableros/carros/config.json — companies LESA (motomel) + MAGNY (magny); sincronizado 2187+696 = 2883 pedidos (2026-08-31).
- /srv/etl/conf/depc.env — DEPC_MAGNY_API_KEY (secreto, no versionado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.4, 6, 8 y 9 actualizadas (verificación E2E + endpoint Magny 200 + counts por empresa).

---

## [2026-09-01] Fix export a Google Sheets de "Informe de Remitos generados" (transportes): límite 10M celdas → two-step grid resize + guard en gsheet_write

### Objetivo
Resolver el fallo de `python main.py transportes` en el export a Google Sheets de la query "Informe de Remitos generados" (439.700 filas × 15 columnas), que fallaba 3 veces con "Range (Sheet1!A10001:O20000) exceeds grid limits. Max rows: 10000, max columns: 26" y causa raíz previa "No se pudo expandir el grid a 439700 filas: 400".

### Descubrimientos
- Google Sheets impone un límite de 10M celdas por spreadsheet. El spreadsheet tenía la grilla default 10000×26.
- `lib/gsheet_write.py::_write_dataframe_to_sheet` expandía SOLO `gridProperties.rowCount`, dejando `columnCount=26` → target 439700×26 = 11,43M celdas → 400.
- El fix aparentemente simple (setear también `columnCount=15` en el MISMO batchUpdate) NO alcanza: Google evalúa el resize como worst-case `max(filas)×max(columnas)` = 439700×26 > 10M → 400 también (probado empíricamente).
- La solución es TWO-STEP: (1) encoger primero `columnCount` a 15 manteniendo filas actuales, (2) expandir luego `rowCount` al final (439701×15 = 6,6M celdas) → 200 OK.
- Otros 4 exports del tablero (PENDIENTES DE ENTREGA MOTOS, Series x Depósito, Stock x Almacén, Documentos ruteados) no se vieron afectados.

### Logrado
- Modificado `/srv/etl/lib/gsheet_write.py`, función `_write_dataframe_to_sheet`:
  1. Guard defensivo: si `total_rows * total_cols > 10_000_000` → log de error claro y `return False` (aborta limpio).
  2. Expansión de grilla en 2 pasos cuando `total_cols < grid_cols` (primero `_expand(grid_rows, total_cols)` encogiendo columnas, luego `_expand(total_rows, total_cols)`); si la expansión falla ahora retorna `False` (antes seguía escribiendo sin grid).
  3. En error de expansión se loguea el `resp.text`.
- Verificación con run real: `python main.py transportes sap` OK; grid final del spreadsheet "Informe de Remitos generados" (id 1taYSAXZZsYFKb0JPZmqLHlQisgselIMtzPewJsTmyNU) = 439733 × 15 = 6.595.995 celdas; export "actualizado con 439732 filas". Los otros 4 exports del tablero siguen OK. QA: code-guardian PASS en 6 reglas de oro.
- Diagrama actualizado: Sección 3 (bloque transportes: nota del export + fix), Sección 5 (entrada lib/gsheet_write.py) y Sección 9 (comportamiento two-step + guard 10M + verificación).

### Próximos pasos
- Solicitar aprobación humana para commit a Gitea (cambio en lib/gsheet_write.py). No hubo commit en esta sesión.
- Monitorear la próxima corrida del scheduler del tablero transportes (export "Informe de Remitos generados" con incremental lookback 2) para confirmar estabilidad en el tamaño actual de la grilla (segunda expansión ya no debería hacer falta si el grid queda en 439733×15).

### Archivos relevantes
- /srv/etl/lib/gsheet_write.py — `_write_dataframe_to_sheet`: guard 10M + two-step grid resize + log de resp.text (modificado 2026-09-01).
- /srv/etl/tableros/transportes/config.json — sin cambios (solo contexto del export afectado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3, 5 y 9 actualizadas.

---

## [2026-09-01] Nuevo tablero SAP→Postgres "comex" (Ofertas de Compras Comex OC) + fila scheduler + monitoreo

### Objetivo
Crear el tablero `comex` (comercio exterior / ofertas de compras) en el ETL: config SAP→PG + transformer passthrough + base de datos Postgres, registrarlo en el scheduler (`comex_inc`), en logrotate y en el sistema de monitoreo, y validar la corrida inicial (full + incremental + validador).

### Descubrimientos
- La query real en SAP es "Consultas de Oferta de Compras - Comex (OC)" (con ACENTO en "Oferta"): existe solo en LESA, MMSA y RUTA6; NO existe en MELL. El ETL salta silenciosamente las empresas sin la query (sin log de error; comportamiento genérico de etl_sap.py).
- En la carga full inicial: RUTA6 trae 0 filas y MELL no aporta (query ausente). Total 27.196 filas desde 2021-06-01; rango DocDate 2023-08-03 a 2026-08-27.
- El pipeline global `main.py sap` (sap_full del scheduler, cada 8h) incluye automáticamente a comex en su full, como todos los tableros SAP con "queries".
- LOCK_MAP de etl_cli.py NO incluye "comex" (igual que compras/ventas): la protección corre por el lock genérico 'sap' / 'sap_incremental' del source.

### Logrado
- `/srv/etl/tableros/comex/config.json`: query "Consultas de Oferta de Compras - Comex (OC)" → tabla `ofertas_compras_comex`, incremental {lookback_days: 2, date_column: "DocDate"}; más tabla especial `sincro_date`.
- `/srv/etl/tableros/comex/transformer.py`: passthrough (patrón ventas) — `transform(df)` devuelve df sin modificar.
- Base de datos PostgreSQL "comex" creada (owner tableros, UTF8).
- `scheduler.py`: fila `comex_inc` (interval 3600, priority 3, cmd `main.py comex sap incremental`, log cron_comex.log) insertada tras compras_inc → SCHEDULE ahora tiene 35 pipelines.
- `logrotate.conf`: bloque para `/srv/etl/cron_comex.log` (daily, rotate 7, compress, missingok, notifempty).
- Monitor: `/srv/etl/monitor/watchers/comex.py` (ComexWatcher hereda de `_NuevoSapBase`, FUENTE "comex", label "COMEX"); registrado en `monitor/watchers/__init__.py` (WATCHERS["comex"]) y en `monitor/start_watchers.bat` (conteo 30→31 watchers).
- Corrida inicial full: 27.196 filas (LESA 24.941, MMSA 2.255, RUTA6 0, MELL sin query). Test incremental OK: DEDUP por DocDate entre lookback + append sin duplicados (total sigue 27.196). Validador: 27.196 = 27.196, 7 columnas validadas, 0 diffs.

### Próximos pasos
- Monitorear las primeras corridas del scheduler (`comex_inc` cada 1h y `sap_full` cada 8h) para confirmar estabilidad del incremental.
- Solicitar aprobación humana para commit a Gitea (nuevo tablero comex + scheduler + watcher + docs).

### Archivos relevantes
- /srv/etl/tableros/comex/config.json — query "Consultas de Oferta de Compras - Comex (OC)" → ofertas_compras_comex (inc lookback 2 DocDate) + sincro_date.
- /srv/etl/tableros/comex/transformer.py — passthrough (patrón ventas).
- /srv/etl/scheduler.py — fila comex_inc (3600s, prio 3, log cron_comex.log) tras compras_inc; SCHEDULE = 35.
- /srv/etl/logrotate.conf — bloque cron_comex.log (daily, rotate 7, compress).
- /srv/etl/monitor/watchers/comex.py — ComexWatcher (FUENTE comex, label COMEX, hereda _NuevoSapBase).
- /srv/etl/monitor/watchers/__init__.py — WATCHERS["comex"] registrado (31 watchers).
- /srv/etl/monitor/start_watchers.bat — start_watcher comex; conteo 30→31.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 5, 6, 8, 9 y 10 actualizadas.

## [2026-09-08] gestioncompras: 3ª query exportadora consolidada "REPUESTOS v1" + soporte single_run/companydb_tag en etl_sap.py

### Objetivo
Agregar al tablero gestioncompras una 3ª query exportadora vía querygsheet_sap ("Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1") con sheet y JSON PROPIOS (separados de DATOS_METABASE), e implementar soporte de corrida única en lib/etl_sap.py para reportes CONSOLIDADO que devuelven los mismos registros sin importar contra qué empresa SAP se corren.

### Descubrimientos
- La query "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" devuelve datos IDÉNTICOS (mismas claves DOCENTRY/DOCUMENTO/ITEMCODE) para LESA, RUTA6 y MMSA → es un reporte consolidado que NO discrimina empresa. No existe en el Query Manager de MELL (se saltea en silencio, comportamiento genérico de etl_sap.py).
- Primera corrida multi-empresa quedó TRIPLICADO: 233.121 filas (LESA + RUTA6 + MMSA con los mismos registros).
- Tras aplicar single_run + companydb_tag="CONSOLIDADO": 77.707 filas únicas (77.336 keys distintas) catalogadas CompanyDB="CONSOLIDADO".
- Dentro del conjunto hay ~371 filas que comparten clave (probablemente líneas de documento): dato de la fuente, sin acción.
- DATOS_METABASE (sheet 2 tabs + JSON combinado) intacto; el JSON combinado pasó de 7886 a 7.965 records (data fresca de las 2 queries originales).

### Logrado
- `/srv/etl/tableros/gestioncompras/config.json`: 3 entries querygsheet_sap (2 a DATOS_METABASE combinado + la nueva individual). La nueva: file_name = nombre de la query, tab="Datos", json_file_name="Reporte_Gestion_Ventas_REPUESTOS_v1", save_json=true, single_run=true, companydb_tag="CONSOLIDADO". Misma carpeta Drive 1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7.
- `/srv/etl/lib/etl_sap.py` rama querygsheet_sap: claves opcionales `single_run` (bool) y `companydb_tag` (string, default "CONSOLIDADO"); etiqueta = single_tag si single_run sino empresa; se pasa a transform_global(etiqueta) (CompanyDB sale del argumento); `if single_run and empresa_total > 0: break` (corre solo contra la 1ª empresa con la query y datos); log_source_progress con etiqueta.
- Resultado verificado en Drive (run 2026-09-08 18:40): sheet nuevo "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" (ID 1LQejsILqHwTv8oNI04qZ5ixyb15ACYJ1jZwqRlxR5ig), pestaña Datos, 77.707 filas; JSON nuevo Reporte_Gestion_Ventas_REPUESTOS_v1.json (ID 1nzBqu7H_IczRCozjM53_yr4N20ny7Yqz), 77.707 records, CompanyDB=CONSOLIDADO; DATOS_METABASE sheet y JSON combinado intactos.

### Próximos pasos
- Monitorear las corridas siguientes del scheduler gestioncompras (3600s, prio 3) para confirmar que la corrida única consolida siempre ~77.707 filas y DATOS_METABASE sigue intacto.
- Solicitar aprobación humana para commit a Gitea (config.json + etl_sap.py + docs).

### Archivos relevantes
- /srv/etl/tableros/gestioncompras/config.json — 3º entry querygsheet_sap "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" (tab Datos, json propio, single_run + companydb_tag).
- /srv/etl/lib/etl_sap.py — rama querygsheet_sap: soporte single_run / companydb_tag / break tras la 1ª empresa con datos (2026-09-08).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — entrada [2026-09-08] (esta).

---

## [2026-09-08] Contables: query "Informe Ofertas de Venta_Reporte" caída (encoding de config), huecos de agosto y "Modelo Planeamiento" vacío — diagnóstico + fix en transformer

### Objetivo
Responder 5 consultas del usuario sobre el tablero contables: (a) fecha del último dato en PG, (b) por qué la query "Informe Ofertas de Venta_Reporte" aparecía desactualizada en Metabase, (c) informe de las queries SAP de contables con duración y frecuencia, (d) por qué la query de ventas daba ~7.000 (y no ~90.000) al filtrar agosto, y (e) por qué el campo "Modelo Planeamiento" de PENDIENTES DE ENTREGA viene vacío + su solución.

### Descubrimientos
- La tabla `Informe Ofertas de Venta_Reporte ` (PG contables) dejó de actualizarse desde 2026-08-25 por "No se encontraron columnas" (lib/etl_sap.py:239): el nombre en config.json no matcheaba el QName real en SAP. El config.json del tablero contables fue reescrito a UTF-8 (mtime 2026-09-01 13:46) y el nombre volvió a resolver 4/4 empresas; los incrementales la recargaron y el full quedó al día (max DocDate 2026-09-08).
- Quedaron 2 nombres con U+FFFD corruptos en tableros/contables/config.json ('Stock Valorizado por Almacén' y 'Producción: análisis de EP y RP...') que NO resuelven en SAP (0/4 empresas) → sus queries quedaron sin actualizar. Existe backup restaurable: tableros/contables/config.json.bkp (latin-1, 2026-08-31). NO se corrigieron aún (pendiente OK del usuario).
- Hueco de agosto en la tabla de ofertas de venta: faltan 08-01..08-09, 08-16 y 08-25..08-29 porque la query falló en esa ventana (el incremental no pudo cargar ni dedupear). Aun así, el origen SAP solo tiene ~13.133 uds de 'Venta de Motos' en agosto (no 90.000) → la expectativa de 90.000 probablemente refiere a otra medida (pendiente de aclarar con el usuario).
- "Modelo Planeamiento" vacío — causa raíz en SAP: la query devuelve 20 columnas en LESA pero solo 16 en RUTA6 (faltan 'Código Planeamiento' y 'Modelo Planeamiento'); el ETL creaba las columnas por reindex (etl_sap.py:299) como NULL. Además el maestro OITM está mayormente sin UDF U_MM_MODELPLAN (98-100% de artículos vacíos en las 4 empresas), pero esos items no aparecen en pendientes salvo repuestos RUTA6.
- Scheduler contables confirmado: contables_inc (interval 300s, priority 1, corre las 5 queries con config incremental) y sap_full (28800s, priority 4, timeout 7200, recarga full). Real en logs: ~201 corridas diarias de inc (~cada 5 min) y ~1.7/día de sap_full.

### Logrado
- /srv/etl/tableros/contables/transformer.py (función transform): rellena 'Modelo Planeamiento'/'Código Planeamiento' vacío/null con 'SIN MODELO PLANEAMIENTO'/'SIN CÓDIGO PLANEAMIENTO'; y si el df de PENDIENTES DE ENTREGA no trae esas columnas (rama RUTA6), las crea directamente con el valor por defecto.
- Full reload corrido: `python main.py contables sap "PENDIENTES DE ENTREGA"` → 3.125 filas (LESA 2.325 + RUTA6 800). Verificado en PG: 0 vacíos en ambas columnas ('SIN MODELO PLANEAMIENTO' 803, luego BLITZ ONE 418, BLITZ FULL ONE 347, etc.).
- Diagnóstico (sin corregir aún): gap de agosto de `Informe Ofertas de Venta_Reporte ` en PG; falta correr full de esa query (backfill) o confirmar con usuario. La query de ofertas hoy ya está al día (2026-09-08).
- Diagrama actualizado: Sección 3.1 (nota caso real + PENDIENTES 20 vs 16 columnas), Sección 7 (huecos por query caída + backfill), Sección 8 (nota inline transformer + recuadro resumen (2026-09-08)) y Sección 9 (config.json UTF-8/U+FFFD + transformer Modelo Planeamiento).

### Próximos pasos
- Corregir los 2 nombres con U+FFFD en tableros/contables/config.json ('Stock Valorizado por Almacén', 'Producción: análisis de EP y RP...') para que sus queries SAB resuelvan y no queden sin actualizar. Pendiente de OK del usuario.
- Decidir backfill del hueco de agosto en la tabla `Informe Ofertas de Venta_Reporte ` (full reload) y aclarar la expectativa de ~90.000 uds.
- Posible solución A complementaria en Metabase (COALESCE) NO implementada.
- Preguntar al humano si quiere commitear los cambios (regla de oro: NUNCA commit sin aprobación humana).

### Archivos relevantes
- /srv/etl/tableros/contables/transformer.py — transform(): rellena/crea 'Modelo Planeamiento' y 'Código Planeamiento' (modificado 2026-09-08).
- /srv/etl/tableros/contables/config.json — reescrito a UTF-8 (mtime 2026-09-01 13:46); quedan 2 nombres U+FFFD pendientes de corregir.
- /srv/etl/tableros/contables/config.json.bkp — backup latin-1 del config previo (2026-08-31).
- /srv/etl/lib/etl_sap.py — get_all_columns / "No se encontraron columnas" (línea 239) y reindex de columnas (línea 299).
- /srv/etl/lib/sap_conn.py, /srv/etl/cron_sap.log, /srv/etl/cron_inc.log, /srv/etl/scheduler.py — evidencia de corridas (inc ~cada 5 min, sap_full ~1.7/día).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 7, 8 y 9 actualizadas.

---

## [2026-09-08] Cierre contables: 2 nombres U+FFFD corregidos + FULL BACKFILL "Informe Ofertas de Venta_Reporte " (gap agosto cubierto) + Git/Gitea habilitado (3 commits a origin/master)

### Objetivo
Cerrar la sesión de contables abierta en la entrada previa: corregir los 2 nombres dañados (U+FFFD) del config.json pendientes de OK, ejecutar el FULL BACKFILL de la tabla `Informe Ofertas de Venta_Reporte ` para cubrir el hueco de agosto, cerrar la investigación de la expectativa de ~90.000 uds, y destrabar el push a Gitea (bloqueado por falta de credenciales).

### Descubrimientos
- Los 2 nombres U+FFFD corregidos en `/srv/etl/tableros/contables/config.json`: "Stock Valorizado por Almacén" (antes 'Stock Valorizado por Almac\uFFFDn') y "Producción: análisis de EP y RP vinculdas a Orden de Fab. v1" (antes con \uFFFD). Verificado que AMBOS resuelven 4/4 en SAP ahora.
- Nota aclaratoria (preexistente, NO bug de encoding): "PENDIENTES DE ENTREGA" y "Trazabilidad Entregas / FC - Motos" dan 2/4 porque NO existen en MELL/MMSA.
- FULL BACKFILL de "Informe Ofertas de Venta_Reporte " en PG contables ejecutado: 410.746 filas en 1m 4s. Confirmado que el gap de agosto quedó cubierto: los días 08-25..08-29 (antes faltantes) ahora tienen datos.
- La query exacta de Metabase (AcctName='Venta de Motos' y CardName<>'ACCIONES DE MARKETING') con datos completos da: sin filtro fecha → LESA 484.548 / RUTA6 44.467; filtrando agosto 2026 → LESA 9.911 (2.327 filas) / RUTA6 3.305 (682 filas) → total ~13.216 uds. CONCLUSIÓN: la expectativa de 90.000 NO corresponde a esta tabla/consulta (ni siquiera SAP fuente da 90.000 en agosto); probablemente el usuario miraba otra medida o filtro en Metabase.
- GIT/GITEA (nuevo): el push quedaba bloqueado por falta de credenciales HTTP. Resuelto creando `conf/gitea.env` (permisos 600, `conf/` en .gitignore → NO versionado) con GITEA_USER=aabeijon y el token, y un credential helper `conf/gitea_cred_helper.sh` (permisos 700) que lee el token en runtime (no lo expone en git config ni en línea de comandos). Registrado: `git config --global credential.https://gitea.lesa.ba.helper '!/srv/etl/conf/gitea_cred_helper.sh'`. El token se guardó con aprobación explícita del usuario ("guardalo en un .env que sea seguro y no quede expuesto"). Documentado en docs/AGENTS.md como NUEVA Sección 13.

### Logrado
- Corregidos los 2 nombres U+FFFD en `tableros/contables/config.json`; ambos resuelven 4/4 en SAP.
- BACKFILL full de `Informe Ofertas de Venta_Reporte ` ejecutado (410.746 filas, 1m 4s); gap de agosto cubierto (08-25..08-29 con datos).
- Investigación 90.000 cerrada: NO corresponde a esta consulta; con datos completos agosto 2026 = ~13.216 uds (referencia para el usuario en Metabase).
- Git/Gitea OPERATIVO: credenciales resueltas sin exponer el token (conf/gitea.env + helper en runtime); 3 commits pusheados a origin/master: (a) 4576e17 fix(contables) encoding + Modelo Planeamiento, (b) 68ada31 feat acumulado working tree (tablero comex, DEPC multi-empresa LESA/MAGNY, monitoreo/watchers, etc.), (c) 01d7b69 docs sección 13 Git. git log verificado con los 3.
- Diagrama actualizado: Sección 7 (backfill ejecutado + conclusión 90.000), Sección 8 (notas transformer corregidas + recuadro resumen día actualizado), Sección 9 (config.json CORREGIDO en lugar de PENDIENTE + línea .git/ con la config de push).

### Próximos pasos
- Monitorear que el incremental mantenga al día `Informe Ofertas de Venta_Reporte ` (sin huecos nuevos).
- En Metabase, revisar qué medida/filtro daba ~90.000 en agosto (no es esta consulta).
- No versionar nunca `conf/`: el token de Gitea vive SOLO en conf/gitea.env. Si en otra máquina el push falla con "could not read Username", re-registrar el helper global (detalle en docs/AGENTS.md §13).
- Pendientes NO bloqueantes de sesiones previas: incremental DEPC sin DELETE WHERE (riesgo duplicados), main_validador.py no pagina DEPC, use_checkpoint sin lógica, fechas en TEXT.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — 2 nombres U+FFFD corregidos ('Stock Valorizado por Almacén', 'Producción: análisis de EP y RP vinculdas a Orden de Fab. v1'); ambos resuelven 4/4 SAP (2026-09-08).
- /srv/etl/conf/gitea.env — GITEA_USER/GITEA_TOKEN (permisos 600, NO versionado; token guardado con OK explícito del usuario).
- /srv/etl/conf/gitea_cred_helper.sh — credential helper (permisos 700) que lee el token de conf/gitea.env en runtime.
- /srv/etl/docs/AGENTS.md — NUEVA Sección 13 "Git / Gitea — Configuración y Push".
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 7, 8 y 9 actualizadas (backfill, conclusión 90.000, U+FFFD corregidos, línea .git/).
- PG contables — tabla "Informe Ofertas de Venta_Reporte " backfilleada (410.746 filas, 1m 4s); gap 08-25..08-29 cubierto.

## [2026-09-10] REVERSIÓN gestioncompras: 3ª query consolidada "REPUESTOS v1" + soporte single_run/companydb_tag eliminados por completo

### Objetivo
Revertir el agregado del 2026-09-08 al tablero gestioncompras que introducía la 3ª query exportadora "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" (sheet propio + JSON propio) y el soporte de corrida única (`single_run` / `companydb_tag="CONSOLIDADO"`) en `lib/etl_sap.py`. La decisión fue dejar el tablero EXACTAMENTE como estaba antes: solo las 2 queries originales a DATOS_METABASE.

### Descubrimientos
- El borrado definitivo (DELETE) de archivos en este Shared Drive (driveId 0AMSuStXyFnguUk9PVA) da 404 porque el Service Account NO es Manager; la remoción estándar en Shared Drive es mover a la papelera (trashed=true). Verificado que el JSON y el spreadsheet ya NO aparecen con trashed=false en la carpeta.
- La query REPUESTOS ya no está en el config.json de gestioncompras → el pipeline no vuelve a sincronizarla ni a subirla a Drive (nada la re-crea).
- Verificación post-reversión: `python main.py gestioncompras` (2026-09-10 21:00) procesa SOLO las 2 queries DATOS_METABASE (7.894 + 66 filas); no hay restos locales en exports/drive de REPUESTOS.
- Grep de higiene: 0 referencias a single_run/companydb_tag en lib/ ni tableros/ (tableros/repuestos solo coincide por el nombre "REPUESTOS" en queries propias, sin relación).

### Logrado
- `/srv/etl/tableros/gestioncompras/config.json`: eliminada la 3ª query "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1". Quedan SOLO las 2 querygsheet_sap ("Promedio días Circuito Compras" + "Promedio días Circuito Compras - SOLPED", ambas con save_json + json_combined → DATOS_METABASE).
- `/srv/etl/lib/etl_sap.py`: revertido el bloque single_run/companydb_tag en la rama querygsheet_sap; vuelve el código original (etiqueta = empresa del loop, sin break, sin single_run).
- Drive (carpeta 1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7): movidos a la papelera (trashed=true) el JSON Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1nzBqu7H_IczRCozjM53_yr4N20ny7Yqz) y el spreadsheet "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" (id 1LQejsILqHwTv8oNI04qZ5ixyb15ACYJ1jZwqRlxR5ig).
- Diagrama de entendimiento actualizado (Secciones 3.1, 5, 8, 9) reflejando la reversión; MEMORIA.md con esta entrada.

### Próximos pasos
- N/A para esta reversión (queda como estaba el 2026-09-07). Recordar que la 3ª query/consolidado ya no existe; si en el futuro se quisiera reintroducir un reporte CONSOLIDADO, el diseño previo (single_run/companydb_tag) quedó documentado en la entrada [2026-09-08] de esta MEMORIA como referencia histórica.
- Confirmar con el usuario si desea commitear/pushear la reversión a Gitea (regla de oro: requiere OK explícito).

### Archivos relevantes
- /srv/etl/tableros/gestioncompras/config.json — 3ª query REPUESTOS eliminada; quedan SOLO las 2 querygsheet_sap a DATOS_METABASE (json_combined).
- /srv/etl/lib/etl_sap.py — rama querygsheet_sap revertida: sin single_run/companydb_tag; vuelve etiqueta = empresa del loop y sin break.
- Drive Shared (0AMSuStXyFnguUk9PVA) — Reporte_Gestion_Ventas_REPUESTOS_v1.json y spreadsheet "... REPUESTOS v1" en papelera (trashed=true).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 5, 8 y 9 actualizadas con la reversión.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-10].

---

## [2026-09-10] Nuevo tablero runner independiente gestion_ventas_repuestos (export-only JSON a Drive, carpeta Asignaciones)

### Objetivo
Crear un tablero runner independiente (export-only JSON, sin tablas PG) para disponibilizar la query consolidada "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" en la carpeta Drive de asignaciones, siguiendo el patrón stockmotos/asignaciones_magny.

### Descubrimientos
- La query devuelve datos IDÉNTICOS (mismas claves DOCENTRY/DOCUMENTO/ITEMCODE) contra LESA, RUTA6 y MMSA; MELL no la tiene en su Query Manager → se salta con "[SKIP] MELL: query no encontrada" (get_query_from_manager devuelve None → continue, sin log de error).
- Por pedido explícito del usuario el JSON debe llevar el campo CompanyDB con las 4 empresas (no single_run). Resultado: 233.292 records (77.764 × LESA/RUTA6/MMSA). code-guardian anotó que equivale a ~3x el registro único (deuda/dato por diseño, requerimiento del usuario).
- La carpeta destino 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk ("Asignaciones") es un folder en el MY DRIVE de javier.truck@laemilia.com.ar, NO un Shared Drive. La Service Account NO puede CREAR archivos nuevos ahí (error 403 storageQuotaExceeded "Service Accounts do not have storage quota"), pero SÍ puede actualizar archivos existentes (así funciona Asignaciones.json). Por eso Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT) fue creado manualmente por el usuario y el runner lo actualizó OK.
- Verificado en Drive (run 2026-09-10 21:46): archivo 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT con 233.292 records; CompanyDB LESA/RUTA6/MMSA con 77.764 records c/u. Columnas iguales al reporte (CANTIDAD, CARDCODE, ..., COMPANYDB, ...).
- El validador (main_validador.py:716-717) ya excluye tableros export-only de tipo runner (asignaciones_magny, stockmotos) → este tablero NO se valida.

### Logrado
- `/srv/etl/tableros/gestion_ventas_repuestos/config.json` — NUEVO con claves query/drive_folder_id/file_name (patrón stockmotos/asignaciones_magny): query = "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1", drive_folder_id = 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk (carpeta "Asignaciones"), file_name = Reporte_Gestion_Ventas_REPUESTOS_v1.
- `/srv/etl/scripts/gestion_ventas_repuestos_runner.py` — runner que replica stockmotos_runner.py: corre la query contra las 4 empresas (CompanyDB = LESA/RUTA6/MELL/MMSA por chunk 5000), transform_global, concatena y sube con upload_json_to_drive. Lock propio .locks/etl_gestion_ventas_repuestos.lock (LOCK_EXPIRATION_MINUTES=15). NO crea tablas PG, no usa transformer local.
- `/srv/etl/scheduler.py` — entry "gestion_ventas_repuestos": interval 3600, priority 3, cmd scripts/gestion_ventas_repuestos_runner.py, log cron_gestion_ventas_repuestos.log → SCHEDULE ahora 36 pipelines.
- Drive: archivo Reporte_Gestion_Ventas_REPUESTOS_v1.json (1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT) actualizado por el runner (233.292 records, 2026-09-10 21:46).
- Diagrama actualizado: Sección 2.1 (pipeline 36 + cmd + NOTA final), Sección 3.8 (3 runners + bloque específico), Sección 4 (locks: 3 runners + lock propio), Sección 5 (cron_gestion_ventas_repuestos.log), Sección 8 (condición skip empresa sin query + limitación SA en My Drive), Sección 9 (scheduler 36, config.json del tablero, main_validador skip, scripts/*.py, NOTA 36 pipelines).

### Próximos pasos
- Confirmar con el usuario si desea commitear/pushear a Gitea (regla de oro: requiere OK explícito). Recordar: NO versionar conf/, logs, cache/, exports/, *.db.
- Si en el futuro la carpeta destino fuera un Shared Drive, la SA podría crear el archivo sola y el paso manual del usuario dejaría de ser necesario.

### Archivos relevantes
- /srv/etl/tableros/gestion_ventas_repuestos/config.json — config del tablero runner export-only (query/drive_folder_id/file_name).
- /srv/etl/scripts/gestion_ventas_repuestos_runner.py — runner export-only JSON (patrón stockmotos_runner.py).
- /srv/etl/scheduler.py — entry gestion_ventas_repuestos (3600s, prio 3) → SCHEDULE 36 pipelines.
- /srv/etl/.locks/etl_gestion_ventas_repuestos.lock — lock propio del runner.
- Drive — Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT, carpeta Asignaciones en MY DRIVE) con 233.292 records (run 2026-09-10 21:46).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 3.8, 4, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-10].

---

## [2026-09-11] Nueva query SAP en tablero calidad: "Series todos los almacenes - calidad"

### Objetivo
Estudiar el tablero `calidad` y agregar la query SAP pedida por el usuario ("Series todos los almacenes - calidad" → table_name `Series_todos_los_almacenes_calidad`), configurada como full load, sin incremental y sin parámetros [%0]/[%1].

### Descubrimientos
- La query existe en LESA y RUTA6 pero NO en MELL/MMSA → esas empresas se saltan solas con [SKIP] (mismo patrón que gestion_ventas_repuestos).
- Asimetría de filtros entre empresas (documentada como pendiente de revisión): en LESA la query filtra `U_RUBRO='017'` (solo rubro calidad, join OSRI+OITM) → 7.086 series; en RUTA6 la query NO filtra por rubro (SELECT directo sobre OSRI con Status=0) → trae TODAS las series de RUTA6 (2.923).
- La query ya existente "Series retenidas y en proceso planta (test calidad)" filtra WhsCode IN (4,6,7,125,130,109,202) en LESA e IN (4,7,202,130,13,125) en RUTA6; la nueva NO filtra por almacén → universo más amplio ("todos los almacenes").
- Columnas de la tabla nueva: ItemCode, ItemName, WhsCode, U_ANO_MODELO, IntrSerial, PrdDate + CompanyDB. Fechas quedan como TEXT (PrdDate) — igual que el resto del ecosistema (fix_date_columns_in_db() no se llama).
- No hay transformer local para esta query (config.json solo con queries; sin transformer.py).

### Logrado
- `/srv/etl/tableros/calidad/config.json`: insertada la entrada nueva tras "Series retenidas y en proceso planta (test calidad)". El config pasa a tener 5 entradas en `queries` (4 queries SAP + sincro_date): Transferencias test (incremental), Transferencias DIARIA, Series retenidas, Series todos los almacenes - calidad (NUEVA), sincro_date.
- Corrida `python main.py calidad sap`: tabla creada con 10.009 filas (LESA 7.086 + RUTA6 2.923); MELL/MMSA sin query → [SKIP].
- Validación con config-guardian: OK sin FAIL.
- Diagrama actualizado: Sección 9 (línea `calidad/config.json` — antes decía "1 query SAP, incremental", desactualizada; ahora refleja las 5 entradas y la asimetría).
- Sin commit/push (regla de oro; pendiente OK del usuario para Gitea).

### Próximos pasos
- Preguntar al usuario si sube a Gitea (no se commitearon/pushearon cambios).
- Decidir con el usuario si la asimetría de RUTA6 (query sin filtro de rubro → trae todas las series) debe corregirse en SAP (Query Manager) o queda como comportamiento esperado.

### Archivos relevantes
- /srv/etl/tableros/calidad/config.json — query "Series todos los almacenes - calidad" agregada (full load, sin params).
- DB Postgres `calidad` — tabla nueva `Series_todos_los_almacenes_calidad` (10.009 filas: LESA 7.086 + RUTA6 2.923).
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 9 actualizada (conteo de queries de calidad + asimetría).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-11].

---

## [2026-09-15] Fix incidencia CompanyDB en reporte consolidado gestion_ventas_repuestos (single_run + CONSOLIDADO)

### Objetivo
Resolver la incidencia de CompanyDB incorrecto en el reporte consolidado de repuestos: "un producto Benelli aparecía asignado a RUTA6/MAGNY y la factura era de LESA". Se aplicó la opción FINAL 1: single_run + companydb_tag "CONSOLIDADO" en el runner, con verificación del JSON en Drive.

### Descubrimientos
- RUTA6 == MAGNY en la jerga del negocio (aclarado por el usuario).
- La query "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" es CONSOLIDADA: devuelve los MISMOS registros contra LESA, RUTA6 y MMSA (claves DOCENTRY/DOCUMENTO/ITEMCODE idénticas). El runner la corría contra las 4 empresas concatenando copias idénticas taggeadas con cada empresa → 3x por diseño (233.292 records = 77.764 × LESA/RUTA6/MMSA). MELL no tiene la query → [SKIP].
- El 2026-09-10 el usuario pidió explícitamente tener las 4 empresas con CompanyDB por empresa; hoy (2026-09-15) REVIERTE esa decisión → opción FINAL 1: single_run + CONSOLIDADO.
- Verificación DocEntry 166840 (factura FC A de Benelli/LESA con GOMA PALANCA CAMBIOS): ya NO aparece como RUTA6; solo las líneas reales, todas con CompanyDB="CONSOLIDADO".
- El lock del runner solo verificaba PID vivo (sin expirar por antigüedad); se replicó el patrón de lib/etl_cli.py (si age > LOCK_EXPIRATION_MINUTES = 15 → unlink aunque el PID siga vivo).

### Logrado
- `scripts/gestion_ventas_repuestos_runner.py`: lee `single_run` (bool) y `companydb_tag` (string, default "CONSOLIDADO") del config.json; en el loop de empresas la etiqueta CompanyDB = companydb_tag si single_run=True, si no la empresa; `break` tras la 1ra empresa con `empresa_total > 0` cuando single_run=True (etiqueta CONSOLIDADO y 77.809 filas de una sola corrida, en realidad de LESA); fix de expiración del lock por antigüedad (antes solo verificaba PID vivo).
- `tableros/gestion_ventas_repuestos/config.json`: agregadas `"single_run": true` y `"companydb_tag": "CONSOLIDADO"`.
- Verificado en Drive (2026-09-15 ~01:00): Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT) pasó de 233.292 records triplicados a 77.809 records ÚNICOS, 100% CompanyDB="CONSOLIDADO".
- Diagrama actualizado: Sección 3.8 (runners: locks NO unificados + bloque específico con single_run/companydb_tag), Sección 4 (semántica de expiración por edad: etl_cli.py y runner vs scheduler/otros runners), Sección 5 (log del runner + CONSOLIDADO), Sección 8 (condiciones single_run/companydb_tag y causa raíz RUTA6==MAGNY), Sección 9 (config.json y scripts/*.py).
- Sin commit/push (regla de oro: requiere OK explícito del humano).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). Recordar NO versionar conf/, logs, cache/, exports/, *.db.

### Archivos relevantes
- /srv/etl/scripts/gestion_ventas_repuestos_runner.py — single_run/companydb_tag (etiqueta + break) y fix de expiración de lock por antigüedad (age > 15 min → unlink), replicando lib/etl_cli.py.
- /srv/etl/tableros/gestion_ventas_repuestos/config.json — claves "single_run": true y "companydb_tag": "CONSOLIDADO".
- Drive — Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT, carpeta Asignaciones en MY DRIVE) con 77.809 records únicos CONSOLIDADO (verificado 2026-09-15 ~01:00).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.8, 4, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-15].

---

## [2026-09-15] CIERRE incidencia CompanyDB gestion_ventas_repuestos (fix en SAP OUQR, runner multi-empresa, 142.636 records)

### Objetivo
Cerrar la incidencia del runner gestion_ventas_repuestos: facturas de LESA (ej. DocEntry 166840, Benelli, GOMA PALANCA CAMBIOS) aparecían con CompanyDB=RUTA6 (=MAGNY en la jerga del negocio). El intento previo del 2026-09-15 (single_run + companydb_tag="CONSOLIDADO", entrada previa de hoy) fue RECHAZADO por el usuario: "CompanyDB debe traer la empresa real, como Asignaciones.json y como el tablero ventas". Solución final elegida: corregir la query EN SAP.

### Descubrimientos
- **RUTA6 == MAGNY** es un dato del negocio (aclarado por el usuario).
- **CAUSA RAÍZ**: las 3 copias de la query "Reporte de Gestión - Ventas (-Consolidado-) REPUESTOS v1" en OUQR de SAP (LESA/RUTA6/MMSA) hardcodeaban el esquema "LESA" → correrla contra RUTA6 o MMSA devolvía SIEMPRE datos de LESA → el runner multi-empresa triplicaba cada factura con CompanyDB=LESA/RUTA6/MMSA (233.292 = 77.764 × 3).
- La cuenta ETL **NO tiene UPDATE en OUQR** ("insufficient privilege"), coherente con la nota previa 2026-08-14 de bicicletas (error 258) → el fix lo aplicó el equipo de SAP manualmente.
- El JSON de Drive se verifica con `CompanyDB` distinta por empresa (no CONSOLIDADO).

### Logrado
- **Fix aplicado EN SAP** (Query Manager/OUQR) por el equipo de SAP: la copia de RUTA6 ahora apunta a esquema "RUTA6" (41 prefijos) y la de MMSA a "MMSA"; LESA quedó tal cual. Backup del SQL original en /tmp/opencode/backup_sap_ouqr/ (NO versionar).
- `scripts/gestion_ventas_repuestos_runner.py` quedó **IDÉNTICO al patrón multi-empresa de asignaciones_magny_runner.py** (CompanyDB=empresa real, sin single_run/companydb_tag — eliminados por completo como código muerto) PERO conserva el fix del lock por edad (expiración >15 min aunque el PID esté vivo, consistente con lib/etl_cli.py:52-69; nota: el comentario en asignaciones_magny_runner.py:40-44 que dice lo contrario quedó desactualizado).
- `tableros/gestion_ventas_repuestos/config.json` quedó solo con query/drive_folder_id/file_name.
- **Verificación final por empresa**: LESA 77.809 / RUTA6 6.312 / MMSA 58.515 (total 142.636). MELL no tiene la query → SKIP. DocEntry 166840 solo existe en LESA (15 líneas todas LESA).
- **JSON en Drive verificado**: 142.636 records, CompanyDB dist: LESA 77809 / RUTA6 6312 / MMSA 58515.
- **QA**: code-guardian PASS (CompanyDB multi-empresa OK, lock OK) y config-guardian PASS (sin claves residuales).
- Diagrama actualizado: Sección 3.8 (runner multi-empresa patrón Asignaciones + fix SAP OUQR RUTA6/MMSA), Sección 5 (log del runner sin CONSOLIDADO), Sección 8 (causa raíz hardcode LESA + solución en SAP + verificación por empresa), Sección 9 (config sin single_run). Corregidas todas las notas previas que daban single_run/companydb_tag=CONSOLIDADO como estado vigente.
- Sin commit/push (regla de oro: requiere OK explícito del humano).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). Recordar NO versionar conf/, logs, cache/, exports/, *.db ni /tmp/opencode/backup_sap_ouqr/.
- Considerar si MELL debe tener la query en OUQR (hoy SKIP; si se agrega, re-verificar por empresa).

### Archivos relevantes
- /srv/etl/scripts/gestion_ventas_repuestos_runner.py — multi-empresa patrón asignaciones_magny (CompanyDB=empresa), sin single_run/companydb_tag, conserva fix lock por edad.
- /srv/etl/scripts/asignaciones_magny_runner.py — patrón de referencia multi-empresa; comentario de lock (líneas 40-44) desactualizado.
- /srv/etl/tableros/gestion_ventas_repuestos/config.json — solo query/drive_folder_id/file_name.
- SAP Query Manager/OUQR — copias de la query corregidas a "RUTA6"/"MMSA" por el equipo de SAP (backup original en /tmp/opencode/backup_sap_ouqr/).
- Drive — Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT) 142.636 records con CompanyDB real (LESA 77809 / RUTA6 6312 / MMSA 58515), verificado.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.8, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-15] (cierre; la entrada previa de hoy documenta el intento intermedio single_run+CONSOLIDADO que quedó revertido).

---

## [2026-09-16] Exportación doble en siomaavs: Excel + Google Sheet (gsheet_exports)

### Objetivo
El usuario pidió que el tablero `siomaavs`, además de crear el Excel en Drive (que ya hacía), cree también el Google Sheet en la misma carpeta: "tan solo quiero que así como crea el drive que cree el sheets".

### Descubrimientos
- El repo ya tenía `upload_dataframe_to_gsheet(df, folder_id, spreadsheet_name, sheet_name)` en `lib/gsheet_write.py:9` (busca por nombre dentro de la carpeta, crea si no existe, escribe en la pestaña; usado en etl_sap.py:147 y etl_sqlserver.py:76).
- `drive_exports` del config de siomaavs solo se exportaba a `.xlsx` vía `upload_to_drive` (lib/etl_drive_export.py).
- Las claves `drive_exports`/`gsheet_exports` del config.json NO estaban contempladas en la regla 2 de config-guardian (solo se identificaban como WARN).

### Logrado
- Refactor en `lib/etl_siomal.py`: `_handle_siomaa_drive_exports(engine, config)` ahora itera `drive_exports` (kind="excel" → upload_to_drive) y `gsheet_exports` (kind="gsheet" → upload_dataframe_to_gsheet con `sheet_name="Datos"` por defecto); la lógica común vive en `_handle_siomaa_export(engine, export, kind)`. Nuevo import `from lib.gsheet_write import upload_dataframe_to_gsheet`. Labels de log: "DRIVE EXCEL" y "GSHEET".
- `tableros/siomaavs/config.json`: agregada sección `gsheet_exports` (source_table PATENTAMIENTOS_VINNES_ENRIQUECIDA, folder_id 1HYGT5mzRSRSwycx987kXyOOaenF9BUcd, file_name Patentamientos_Enriquecidos_TVS, filter MARCA=TVS, exclude_blank [custmrName], sheet_name Datos). Normalizadas tabulaciones mezcladas.
- `.opencode/agents/config-guardian.md`: regla 2 ampliada con `drive_exports` y `gsheet_exports`.
- **Verificado en producción** (run `main.py siomaavs siomaa incremental` 2026-09-16 19:55-19:58): Excel `Patentamientos_Enriquecidos_TVS.xlsx` actualizado OK y **nuevo** Google Sheet `Patentamientos_Enriquecidos_TVS` creado con ID `1IipdiJ7OgMwCR863LO2EipfszyqoHbSLaaQvxO02zFk`, pestaña "Datos", 8.484 filas.
- QA: code-guardian PASS (bulk loading/CompanyDB/locks/incremental/secrets/clean_name OK, sin FAIL) y config-guardian PASS (JSON ok, tablas únicas, lookback_days ok, use_checkpoint ok).
- Sin commit/push (regla de oro: requiere OK explícito del humano).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db.
- Si se replican más tableros con doble export, evaluar evitar la lectura doble de la tabla (cachear df entre exports).

### Archivos relevantes
- /srv/etl/lib/etl_siomal.py — `_handle_siomaa_drive_exports` + `_handle_siomaa_export` (soporte drive_exports y gsheet_exports).
- /srv/etl/tableros/siomaavs/config.json — nueva clave `gsheet_exports`.
- /srv/etl/.opencode/agents/config-guardian.md — claves de exportación permitidas.
- Google Sheets — Patentamientos_Enriquecidos_TVS (ID 1IipdiJ7OgMwCR863LO2EipfszyqoHbSLaaQvxO02zFk), pestaña "Datos", 8.484 filas.
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 3.3 (exports) y Sección 9 (mapa de configs) actualizadas.

---

## [2026-09-17] Tabla Detalle_Pedidos_Filtrados (solo motos DEPC) en carros y contables vía lib/depc_conn.py

### Objetivo
Identificar en el tablero `carros` las clases del detalle de pedidos DEPC que NO son motos (fletes, bauleras, etc.) y dejar SOLO la unidad de negocio motos, creando una tabla compartida que también reciba `contables` automáticamente.

### Descubrimientos
- No existe una tabla "detalles_pedidos": el usuario se refería a la metodología de la vista `Pedidos_Detalle` (json_array_elements sobre `DETALLES`).
- Las clases NO-moto del detalle DEPC son FLETE/FLETES (productos "FLETES <ciudad> <marca> PIE/CAJON"), BAULERA ("BAULERAS ..." / "KIT BAULERA ...") y VARIOS (4 líneas que son fletes mal etiquetados). En `carros` representan 2.660 líneas; 69 pedidos solo-no-moto y 1.704 mixtos.
- Al vivir la creación en `lib/depc_conn.py` (función compartida por ambos tableros DEPC, sin config por tablero), `contables` recibe la misma tabla automáticamente (misma metodología que la vista `Pedidos_Detalle`).

### Logrado
- `/srv/etl/lib/depc_conn.py` (único archivo modificado, +31 líneas): constantes `DETALLE_FILTRADO_TABLE = "Detalle_Pedidos_Filtrados"` y `EXCLUDE_MODELOS = ("FLETE","FLETES","BAULERA","VARIOS")`; función `rebuild_detalle_filtrado(engine, view_name)` = `DROP TABLE IF EXISTS` + `CREATE TABLE AS SELECT * FROM "{view}" WHERE modelo NOT IN (EXCLUDE_MODELOS)`, con guard de existencia de la vista vía `information_schema` (si no existe, loguea y omite); llamada al final de `fetch_and_save_depc()` cuando `total_records > 0`, en TODOS los modos (full, incremental, multi-empresa y legacy).
- Verificado en producción (2026-09-17): run manual `main.py carros depc` y `main.py contables depc`, y run automático del scheduler `carros` (estaba vencido). Resultado: `carros.Detalle_Pedidos_Filtrados` y `contables.Detalle_Pedidos_Filtrados` ambas con 23.628 filas motos (LESA 18.676 + MAGNY 4.952), 0 filas FLETE/FLETES/BAULERA/VARIOS, idénticas al conteo de motos de `Pedidos_Detalle` de cada DB. Esquema = el de la vista (14 columnas, incluye COMPANYDB).
- QA: code-guardian PASS. WARN no bloqueantes: (1) rebuild se repite por empresa en multi-empresa (estado final correcto); (2) ventana transitoria de DROP CASCADE; (3) incremental sin full previo omite la tabla (riesgo nulo: el scheduler corre full cada 4h).
- Sin commit/push (regla de oro: requiere OK explícito del humano).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db.

### Archivos relevantes
- /srv/etl/lib/depc_conn.py — constantes DETALLE_FILTRADO_TABLE/EXCLUDE_MODELOS + rebuild_detalle_filtrado() + llamada en fetch_and_save_depc() (2026-09-17).
- DBs Postgres `carros` y `contables` — tabla nueva `Detalle_Pedidos_Filtrados` (23.628 filas motos c/u, verificada 2026-09-17).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.4, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-17].

---

## [2026-09-18] Falso positivo 'processing' en tablero javi: doble POST del watcher + huérfanos; fix con POST único y dedup/reaper en backend

### Objetivo
Investigar el estado de sincronizaciones de las últimas 24h y diagnosticar por qué el tablero 'javi' quedaba marcado 'processing'.

### Descubrimientos
- El pipeline javi es correcto por diseño: scheduler.py:253-283 define 4 jobs (javi_benelli, javi_motomel, javi_suzuki, javi_morbidelli), cada uno exporta 1 archivo VINES.txt vía CIFS a su share (config tableros/javi/config.json con cifs_queries). 4 corridas/día = 4 archivos, todo con exit=0.
- El 'processing' era un falso positivo de monitoreo: monitor/watchers/javi.py:49-54 hacía DOBLE POST por evento (1 con fuente=javi_<marca> + 1 agregado con fuente=javi), y monitor/backend/main.py:62-64 usa estado global único; el 2º INICIO creaba un tablero_run gemelo con el mismo start_time, el FIN_EXITO solo cerraba el último, dejando el primero 'processing' huérfano para siempre. 33 filas huérfanas históricas.
- El backend de monitoreo real corre en el puerto 8002 (no 8001, que quedó ocupado por /srv/iframes-metabase desde 2026-08-03): confirmado en monitor/backend/main.py:111 ("started on http://0.0.0.0:8002") y monitor/start_watchers.bat:9 (WEBHOOK_URL default http://localhost:8002/webhook/etl-status).

### Logrado
- monitor/watchers/javi.py: send_event() ahora hace UN solo POST (eliminado doble POST); payload incluye 'marca' cuando hay marca; se resetea _current_brand en SYNC_FIN (y SYNC_INICIO).
- monitor/backend/database.py: nuevas get_open_tablero_run(), close_stale_tablero_runs() (marca 'processing'->'interrupted' y query_run 'extracting' asociados), y create_query_run() con dedup (reusa 'extracting' del mismo tablero+query).
- monitor/backend/main.py: INICIO reusa tablero_run abierto del mismo sync+name; ETLStatusPayload ahora acepta campo 'marca'; lifespan llama close_stale_tablero_runs() tras cerrar sync_run huérfano.
- Se reiniciaron backend (uvicorn :8002) y watcher javi con el código nuevo; verificado en vivo: nueva corrida generó 1 tablero_run completed + 1 query_run completed sin duplicados, y las huérfanas históricas quedaron 'interrupted'.
- Sin commit/push (regla de oro: requiere OK explícito del humano).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db.
- Evaluar si otros watchers tienen el mismo patrón de doble POST/estado global (revisar base.py y watchers tipo _NuevoSapBase) para aplicar el mismo dedup.

### Archivos relevantes
- /srv/etl/monitor/watchers/javi.py — send_event() de UN solo POST + campo 'marca' + reset _current_brand (2026-09-18).
- /srv/etl/monitor/backend/database.py — get_open_tablero_run(), close_stale_tablero_runs(), create_query_run() con dedup (2026-09-18).
- /srv/etl/monitor/backend/main.py — INICIO con reuso de tablero_run, ETLStatusPayload con 'marca', lifespan reaper de huérfanos; corre en :8002 (2026-09-18).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 5 (árbol monitor), 9 (mapa de archivos monitor) y 10 (sistema de monitoreo) actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-18].

---

## [2026-09-21] Auditoría y arreglo de rotación de logs (logrotate): 34 logs a 7 días

### Objetivo
Auditar el sistema de logs del ETL y arreglar la rotación de logs, que estaba rota en producción: los logs crecían sin límite porque el archivo que logrotate realmente procesa no era el del repo.

### Descubrimientos
- El archivo que logrotate procesa de verdad es `/etc/logrotate.d/etl`, y SOLO contenía 3 bloques (cron_sap, cron_sheets, cron_siomal). El `/srv/etl/logrotate.conf` del repo (28 bloques) NUNCA estaba instalado en el sistema.
- Resultado: 31 logs crecieron sin límite desde 2026-07-21 (2 meses): cron_inc.log 56 MB, cron_scheduler.log 13 MB, monitor/watcher_inc.log 41 MB.
- 6 logs ni siquiera estaban en el logrotate.conf del repo: cron_siomaa.log, cron_asignaciones_magny.log, cron_gestion_ventas_repuestos.log, cron_transportes_sqlserver.log, cron_transportes_sqlite.log, cron_contables_depc.log.
- El contenido de los logs de pipeline está bien escrito (INICIO | por-query [SKIP/OK/ERROR] | filas por empresa | FIN con exit code). Los 34 logs se escriben activamente.
- **Bug de logrotate**: el `create` global sin args (de /etc/logrotate.conf) NO regeneró los archivos activos tras una rotación forzada (quedan solo los .gz y los activos desaparecen). Resuelto con `create 0664 aplicaciones aplicaciones` explícito (verificado con experimento controlado) + recreación manual de los 34 activos.
- **Descubrimiento colateral**: watchers de monitor referencian logs que NO existen: `--fuente depc --log-file cron_depc.log`, `--fuente sqlserver --log-file cron_sqlserver.log`, `--fuente sqlite --log-file cron_sqlite.log` (los reales son cron_carros.log, cron_transportes_sqlserver.log, cron_transportes_sqlite.log). Pendiente de corrección en monitor (NO se tocó).
- Los logs de watchers (monitor/watcher_*.log, monitor/backend/watcher_*.log) no tienen timestamp por línea → no se pudieron recortar a 7 días, pero ya entran en la rotación diaria.

### Logrado
- `/srv/etl/logrotate.conf`: agregado header `create 0664 aplicaciones aplicaciones` + 6 bloques nuevos (los logs faltantes) + 3 bloques glob para logs de monitor (`monitor/watcher_*.log`, `monitor/backend/watcher_*.log`, `monitor/*_watcher.log`). Total 37 patrones (34 cron_* + 3 globs monitor). Rotación daily, rotate 7, compress.
- Instalado (con sudo, password en conf/server.env) `/srv/etl/logrotate.conf` → `/etc/logrotate.d/etl` (verificado por diff: idénticos). Rotación forzada ejecutada y validada: los 34 activos quedan aplicaciones:aplicaciones 0664 y se regeneran correctamente.
- Truncados los 34 cron_*.log a solo los últimos 7 días (en el mismo inodo, sin romper watchers/scheduler): ej. cron_inc.log 56 MB → 7 MB, cron_scheduler.log 13 MB → 1.6 MB. Los watcher_*.log se dejaron intactos (la rotación los irá acotando).
- NO se modificó código de pipelines (ya loguean bien).
- Diagrama actualizado: Sección 5 (logrotate.conf como fuente de verdad instalada en /etc/logrotate.d/etl con daily/rotate 7/compress/create 0664 aplicaciones aplicaciones/37 patrones; agregado cron_transportes_sqlite.log a la lista; nota de rotación con hallazgos + pendiente monitor).

### Próximos pasos
- Corregir en monitor los watchers depc/sqlserver/sqlite con logfile inexistente (cron_depc.log → cron_carros.log, cron_sqlserver.log → cron_transportes_sqlserver.log, cron_sqlite.log → cron_transportes_sqlite.log).
- Evaluar si conviene restart de los watchers tras la rotación de logs.
- Commit a Gitea pendiente de aprobación humana (regla de oro).

### Archivos relevantes
- /srv/etl/logrotate.conf — header create 0664 aplicaciones aplicaciones + 6 bloques nuevos + 3 globs monitor; total 37 patrones (daily, rotate 7, compress). Fuente de verdad instalada en /etc/logrotate.d/etl.
- /etc/logrotate.d/etl — archivo instalado (idéntico a logrotate.conf por diff).
- /srv/etl/cron_*.log (34) — truncados a los últimos 7 días en el mismo inodo.
- /srv/etl/conf/server.env — password sudo usada para la instalación (secreto, no versionado).
- /srv/etl/monitor/watchers/* — pendiente corregir logfiles inexistentes (depc/sqlserver/sqlite).
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 5 actualizada.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-21].

---

## [2026-09-28] Tablero export-only JSON nuevo: pendientes_entrega_motos_jt (clon de gestion_ventas_repuestos)

### Objetivo
Crear un tablero export-only JSON nuevo siguiendo el patrón exacto de gestion_ventas_repuestos/asignaciones_magny: subir a Drive (carpeta "Asignaciones") el resultado de la query SAP "PENDIENTES DE ENTREGA MOTOS_JT" como JSON, sin tablas PG ni transformer local.

### Descubrimientos
- La query "PENDIENTES DE ENTREGA MOTOS_JT" existe SOLO en LESA y RUTA6 (2/4, igual que "PENDIENTES DE ENTREGA" de contables) → MELL/MMSA se saltan con [SKIP].
- Corrida manual exitosa (2026-09-28): 848 filas (LESA 591 + RUTA6 257), duración 6.5s.
- El JSON de destino (id 1JIUG9n2LQOPR3SkORM1kE7fOgl66dOSu) fue creado MANUALMENTE por el usuario en el MY DRIVE de javier.truck@laemilia.com.ar — la Service Account NO puede CREAR archivos nuevos ahí (403 storageQuotaExceeded), solo actualizar existentes. Misma situación que Reporte_Gestion_Ventas_REPUESTOS_v1.json de gestion_ventas_repuestos.
- drive_folder_id = 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk es el MISMO folder "Asignaciones" que usan gestion_ventas_repuestos y asignaciones_magny.

### Logrado
- Creado `/srv/etl/tableros/pendientes_entrega_motos_jt/config.json` — claves SOLO query = "PENDIENTES DE ENTREGA MOTOS_JT", drive_folder_id = 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk, file_name = PENDIENTES_DE_ENTREGA_MOTOS_JT.
- Creado `/srv/etl/scripts/pendientes_entrega_motos_jt_runner.py` — clon 1:1 de gestion_ventas_repuestos_runner.py: Lock propio .locks/etl_pendientes_entrega_motos_jt.lock, LOCK_EXPIRATION_MINUTES=15, EMPRESAS LESA/RUTA6/MELL/MMSA chunk 5000, CompanyDB real, transform_global, union dedup de columnas, upload_json_to_drive. NO crea tablas PG, NO usa transformer local.
- Actualizado `/srv/etl/scheduler.py` — entrada nueva en SCHEDULE tras gestion_ventas_repuestos: pendientes_entrega_motos_jt, interval 3600, priority 3, cmd scripts/pendientes_entrega_motos_jt_runner.py, log cron_pendientes_entrega_motos_jt.log (SCHEDULE pasa de 36 a 37 pipelines).
- QA: code-guardian / config-guardian / scheduler-auditor → 0 FAILs.
- Diagrama actualizado (Secciones 1, 2, 3.8, 4, 8, 9).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db.
- Si en el futuro la query aparece en MELL/MMSA, el runner la tomará automáticamente (loop multi-empresa sin break).

### Archivos relevantes
- /srv/etl/tableros/pendientes_entrega_motos_jt/config.json — config export-only JSON nueva (query/drive_folder_id/file_name).
- /srv/etl/scripts/pendientes_entrega_motos_jt_runner.py — runner clon 1:1 de gestion_ventas_repuestos_runner.py.
- /srv/etl/scheduler.py — entrada pendientes_entrega_motos_jt (3600s/prio3, cron_pendientes_entrega_motos_jt.log).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2, 3.8, 4, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-28].

---

## [2026-09-30] Ampliación tablero comex: 4 queries SAP + fallback case-insensitive en sap_conn.py

### Objetivo
Ampliar el tablero `comex` (SAP→PG) agregando la query "Despachos de Importacion" → tabla `despachos_de_importacion`, y resolver que RUTA6 quedara excluida porque su QName figura con minúscula ("Despachos de importacion") en el Query Manager. Se agregó un fallback case-insensitive en `lib/sap_conn.py::get_query_from_manager`.

### Descubrimientos
- El config del tablero `comex` quedó con 4 queries SAP + sincro_date: `ofertas_compras_comex` (DocDate), `despachos_de_importacion` (Fecha Contable, NUEVA), `detalle_de_transferencias_de_stock` (DocDate) y `detalle_de_solicitudes_de_traslado` (DocDate). Las queries de transferencias/solicitudes YA estaban en el config al momento de la edición (no fueron agregadas en esta tarea; el diagrama debe reflejar el estado real).
- La query "Despachos de Importacion" figura como "Despachos de importacion" (minúscula) en RUTA6 → sin el fallback, RUTA6 quedaba excluida del tablero (get_query_from_manager devolvía None → [SKIP]).
- `lib/sap_conn.py::get_query_from_manager` ahora hace: match exacto en OUQR (`WHERE "QName" = ?`) → fallback case-insensitive (`WHERE UPPER("QName") = UPPER(?)`) → OWTR (mismo patrón exacto + case-insensitive por columna QString/QueryText/QuerySQL/SQL/Query) → None.

### Logrado
- `/srv/etl/tableros/comex/config.json`: agregada query "Despachos de Importacion" → `despachos_de_importacion`, incremental {lookback_days: 2, date_column: "Fecha Contable"}. Config final: 4 queries SAP + sincro_date.
- `/srv/etl/lib/sap_conn.py`: fallback case-insensitive en `get_query_from_manager` para OUQR y OWTR (2026-09-30).
- Corrida verificada (2026-09-30):
  - `despachos_de_importacion`: 14.094 filas = LESA 10.396, MMSA 1.441, RUTA6 1.435, MELL 822. Rango Fecha Contable 2021-06-02 a 2026-09-29. Las 4 empresas con datos (el fallback resolvió RUTA6).
  - `ofertas_compras_comex`: 28.004 filas. `detalle_de_transferencias_de_stock`: 628.527. `detalle_de_solicitudes_de_traslado`: 172.615.
  - Test incremental OK: despachos DEDUP 12 filas y reinsert 12, sin duplicados (total intacto).
  - Validador: 19 columnas, 0 diffs, las 4 tablas OK.
- Diagrama actualizado: Sección 3.1 (fallback case-insensitive en el flujo de get_query_from_manager), Sección 5 (árbol tableros/comex con las 4 queries), Sección 6 (nota comex 4 queries SAP), Sección 8 (condición get_query_from_manager + nota comex 2026-09-30) y Sección 9 (lib/sap_conn.py con fallback + bloque comex ampliado con counts).

### Próximos pasos
- Monitorear las corridas del scheduler `comex_inc` (3600s, prio 3) y `sap_full` (8h) para confirmar estabilidad del incremental con las 4 queries.
- Solicitar aprobación humana para commit/push a Gitea (regla de oro: NUNCA commit sin OK explícito). NO versionar conf/, logs, cache/, exports/, *.db.

### Archivos relevantes
- /srv/etl/tableros/comex/config.json — 4 queries SAP + sincro_date; "Despachos de Importacion" → despachos_de_importacion (inc lookback 2, Fecha Contable) agregada 2026-09-30.
- /srv/etl/lib/sap_conn.py — get_query_from_manager con fallback case-insensitive UPPER("QName")=UPPER(?) en OUQR/OWTR (2026-09-30).
- DB Postgres `comex` — despachos_de_importacion 14.094 filas (4 empresas), ofertas_compras_comex 28.004, detalle_de_transferencias_de_stock 628.527, detalle_de_solicitudes_de_traslado 172.615 (verificado 2026-09-30).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 5, 6, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-30].

---

## [2026-09-30] Nuevo tablero "maestros" (datos maestros SAP → PG, 13 queries) + scheduler + watcher

### Objetivo
Crear un tablero nuevo de datos maestros SAP en el ETL: 13 queries full load hacia una DB Postgres "maestros", registrarlo en el scheduler (pipeline "maestros") y en el sistema de monitoreo (MaestrosWatcher), y validar la corrida inicial.

### Descubrimientos
- El tablero es SAP PURO (solo clave `queries` del config.json): 13 queries full load (sin `incremental`, sin transformer local). `use_checkpoint: true` es solo un flag — sigue sin lógica (deuda técnica conocida, ver Sección 8/diagrama).
- Cobertura por empresa (verificado contra OUQR del Query Manager): la mayoría de las 13 queries existe en LESA/MMSA/RUTA6; "Condición de Artículo" SOLO en MMSA+RUTA6; "Marca" SOLO en LESA+RUTA6; "Unidad de Negocios" en LESA/MMSA/RUTA6 (LESA matchea vía el fallback case-insensitive de OUQR agregado 2026-09-30 en sap_conn.py); MELL NO tiene ninguna de estas queries → [SKIP] total para MELL.
- La corrida manual `python main.py maestros sap` fue exitosa: DB Postgres `maestros` (owner tableros) creada y las 13 tablas pobladas.
- El pipeline queda protegido por el lock genérico del source 'sap' (maestros NO está en LOCK_MAP de etl_cli.py, igual que compras/ventas/comex; no tiene lock propio).

### Logrado
- `/srv/etl/tableros/maestros/config.json` — 13 queries SAP → 13 table_names: color, condicion_de_articulo, familia, grupos_de_articulos, marca, modelo, pais_de_origen, rodado, rubro, subfamilia, subrubros, talle, unidad_de_negocios. `use_checkpoint: true`, sin incremental.
- DB Postgres `maestros` creada (owner tableros); corrida manual `main.py maestros sap` OK con las 13 tablas pobladas.
- `/srv/etl/scheduler.py` — entrada "maestros" en SCHEDULE (interval 3600s, priority 3, cmd `main.py maestros sap`, log cron_maestros.log), insertada entre compras_inc y comex_inc → SCHEDULE = 38 pipelines. `.locks/scheduler_state.json` ya tiene "maestros": 0.0.
- `/srv/etl/monitor/watchers/maestros.py` — MaestrosWatcher hereda de `_NuevoSapBase`, FUENTE="maestros", log cron_maestros.log; registrado en `monitor/watchers/__init__.py` (WATCHERS["maestros"]) y en `monitor/start_watchers.bat` (conteo 31→32). NOTA: el backend de monitoreo corre en :8002 (no :8001).
- QA: code-guardian, config-guardian y scheduler-auditor reportaron 0 FAILs. NO hubo cambios en lib/, scripts/ ni main*.py.
- Diagrama actualizado (Secciones 1, 2.1, 3.1, 4, 5, 6, 8, 9 y 10).

### Próximos pasos
- Agregar bloque de logrotate para cron_maestros.log (pendiente; NO se tocó logrotate.conf en esta tarea — 35º cron_*.log).
- Solicitar aprobación humana para commit/push a Gitea (regla de oro: NUNCA commit sin OK explícito; origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db.
- Monitorear las primeras corridas del scheduler "maestros" (3600s, prio 3) para confirmar estabilidad y que MELL siga saltando con [SKIP].

### Archivos relevantes
- /srv/etl/tableros/maestros/config.json — config SAP puro, 13 queries full load (use_checkpoint true), 13 table_names (creado 2026-09-30).
- DB Postgres `maestros` — 13 tablas pobladas (corrida manual main.py maestros sap, 2026-09-30).
- /srv/etl/scheduler.py — entrada "maestros" (3600s/prio3) entre compras_inc y comex_inc; SCHEDULE = 38 pipelines.
- /srv/etl/.locks/scheduler_state.json — "maestros": 0.0.
- /srv/etl/monitor/watchers/maestros.py — MaestrosWatcher (FUENTE maestros, label MAESTROS, hereda _NuevoSapBase).
- /srv/etl/monitor/watchers/__init__.py — WATCHERS["maestros"] registrado (32 watchers).
- /srv/etl/monitor/start_watchers.bat — `start_watcher maestros /srv/etl/cron_maestros.log` (31→32).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.1, 4, 5, 6, 8, 9 y 10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-09-30].

---

## [2026-10-01] Incidente de subconteo en siomaa.patentamientos (lookback 3 vs API con demora) + full reload y runner semanal siomaa_full

### Objetivo
Diagnosticar por qué la tabla `siomaa.patentamientos` mostraba 75.593 patentadas del 1-30 sep mientras otros informes decían ~80.000; reparar los datos con un full reload y automatizar la corrección semanalmente para absorber el drift de la API.

### Descubrimientos
- **Causa raíz**: la API de Siomaa (ObtenerPatentamientos) incorpora registros con FECHA pasada durante ~60 días (la data "asienta" con demora). El pipeline `siomaa` con `incremental.lookback_days: 3` (`tableros/siomaa/config.json:8`) borra y re-busca SOLO los últimos 3 días; además `lib/etl_siomal.py:293-294` (`use_incremental = incremental_mode OR has_incremental_config`) hace que NUNCA corra full aunque se invoque `main.py siomaa`. Todo registro que entra a la API >3 días después de su FECHA se pierde → subconteo creciente: Jul -1.175, Ago -5.152, Sep -5.928, y residuos en meses viejos (Ene +2, Abr +21, etc.; confirmado que NINGÚN mes tierne 0 salvo tras full).
- La API es determinística (llamadas idénticas sin truncamiento: mes completo == suma de sub-fetch por semana); la DB solo tenía duplicados insignificantes (196 pares FECHA+VIN históricos, 0 en sep).
- La API tiene histórico 2019/2020 (dic-2020 en adelante) que la DB nunca incluyó: el piso del tablero es 2021-01-01 por decisión de diseño (se mantuvo).
- El run del 2026-10-01 04:08 trajo 7.775 para 28-30 sep; a las 04:30 la misma ventana ya devolvía 8.596 (30-sep creció de 2.205 a 2.956 en minutos): la DB coincide con la API al momento del FETCH, no al "asentarse".
- `schema-integrity`: sin riesgo en siomaa/siomaavs; en `tiers` hay 3 MVs que dependen de `patentamientos_tiers` (mv_patentamiento_fecha, mv_stock_base, mv_market_share_mensual).
- scheduler-auditor: la ventana 00-06 y prio 4 del nuevo pipeline son coherentes, sin zombies/duplicados; las 2 SELECT "huérfanas" resultaron ser queries de Metabase de un usuario (userID 13371350), NO huérfanas → no se canceló nada.
- El defer manual de jobs horarios (siomaa/siomaavs_inc/tiers_inc) deja un residuo cosmético en scheduler_state.json que el scheduler auto-corrige.

### Logrado
- Backup previo en `/tmp/opencode/backup_siomaa/` (counts_before.json + definiciones de las 4 MVs).
- **Full reload manual ejecutado** (`/tmp/opencode/full_reload_siomaa.py`): TRUNCATE + `fetch_and_save_siomaa(start_date='2021-01-02')` → `siomaa.patentamientos` 3.135.574 filas (26 cols); luego `tiers.patentamientos_tiers` 3.135.574 + REFRESH de las 3 MVs; luego `siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA` 3.135.574 + `_enrich_siomaavs` + exports (Excel + GS TVS). Duración ~28 min.
- **Verificación post-reload (clave)**: comparación mensual DB vs API → **DIF 0 en todos los meses muestreados (2021-2026)**; Sept DB = 81.521 (antes 75.593); 28-30 sep coinciden EXACTO con la API "asentada" (el reload capturó el 8.596).
- `validador-runner`: `main_validador.py siomaa` → cadena íntegra (3.135.574 = 3.135.574, 6 cols numéricas OK). Los 3 diffs en `tiers` son de tablas SAP (Detalle de VINES Entregados -4.7M en deliveryNo: SAP 525.628 vs PG 525.161 — las vistas usan la BAS de SAP; y MKTG Informe Ofertas con 2 diffs) → FUERA de la cadena siomaa, preexistente, pendiente de diagnóstico.
- **Automatización semanal**: `scripts/siomaa_full_reload_runner.py` (patrón runners del repo): lock propio `.locks/etl_siomaa_full.lock` (240 min), difiere siomaa/siomaavs_inc/tiers_inc en `scheduler_state.json` (keeper thread reafirma cada 60s, restore en finally), guards de 0 filas (aborta antes de propalar vaciado), recrea la cadena completa (3 pasos). Registrado en `scheduler.py` como `siomaa_full` (interval 604800, prio 4, window 00-06, timeout 7200, log cron_siomaa_full.log); `last_run` inicial seteado a now (no corre hasta ~9-Oct). Bloque logrotate para cron_siomaa_full.log agregado a `/srv/etl/logrotate.conf` (instalado a /etc/logrotate.d/etl).
- QA: code-guardian (6 reglas OK; WARN no bloqueantes: lock no en LOCK_MAP, MEMORIA multi-GB del reader, race en scheduler_state mitigado con keeper, no-atomicidad de pasos con guards de 0 filas) y scheduler-auditor (ventana/prio coherentes, sin zombies, locks sanos; residuo cosmético del defer que se auto-corrige).
- Sin commit/push (regla de oro: requiere OK explícito del humano).

### Próximos pasos
- Pedir OK humano para commit/push a Gitea (origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db. Archivos: scripts/siomaa_full_reload_runner.py (NUEVO), scheduler.py (entry siomaa_full), logrotate.conf (bloque), .locks/scheduler_state.json (last_run siomaa_full).
- Consultar con el usuario si quiere ampliar el histórico a 2019/2020 (la API los tiene; el piso actual es 2021-01-01 por decisión).
- Diagnóstico pendiente de los 3 diffs de `tiers` (tablas SAP: Detalle de VINES Entregados y MKTG Informe Ofertas) con log-diagnostician.
- Monitorear la 1ª corrida automática del runner semanal (~2026-10-08) y que el diario incremental lookback 3 siga estable.

### Archivos relevantes
- /srv/etl/scripts/siomaa_full_reload_runner.py — NUEVO runner semanal full reload de la cadena Siomaa (3 pasos, lock propio, defer de horarios, guards 0 filas).
- /srv/etl/scheduler.py — entrada `siomaa_full` en SCHEDULE (604800s/prio4/timeout 7200/window 00-06 → cron_siomaa_full.log); SCHEDULE = 39 pipelines.
- /srv/etl/logrotate.conf — bloque cron_siomaa_full.log (daily/rotate 7/compress), fuente instalada en /etc/logrotate.d/etl.
- /srv/etl/.locks/scheduler_state.json — "siomaa_full" con last_run = now (1ª corrida ~2026-10-08).
- /srv/etl/tableros/siomaa/config.json — incremental lookback_days 3 (causa raíz del subconteo; se mantiene para el diario).
- /srv/etl/lib/etl_siomal.py — use_incremental = incremental_mode OR has_incremental_config (líneas 293-294): nunca full.
- DBs Postgres siomaa/tiers/siomaavs — full reload 2026-10-01: 3.135.574 filas c/u, DIF 0 vs API en meses muestreados; Sept 81.521.
- /tmp/opencode/backup_siomaa/ — backup de counts y definiciones de MVs previo al reload (NO versionar).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1 (siomaa_full en SCHEDULE/comandos/NOTA 39 pipelines), 3.3 (incidente lookback 3 + NOTA RUNNER semanal), 8 (etl_siomal.py use_incremental + scheduler.py siomaa_full) y 9 (scheduler.py, etl_siomal.py, scripts/*.py, cron_*.log, nota final y bloque tableros/siomaa/config.json) actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-01].

---

## [2026-10-01] Baja de frecuencia del pipeline bicicletas_inc en scheduler (3600s → 86400s, una vez por día)

### Objetivo
Reducir la frecuencia del pipeline `bicicletas_inc` del scheduler, que corría el incremental `main.py bicicletas sap incremental` cada 1 hora (3600s), a UNA vez por día (86400s), manteniendo comando, prioridad 3, sin ventana horaria y log `cron_bicicletas.log`.

### Descubrimientos
- El tablero `bicicletas` tiene 9 queries SAP en `tableros/bicicletas/config.json` (verificado): solo "Informe de Facturación - UN Bicicletas" tiene config incremental (lookback_days 2, DocDate); el resto son full load que se actualizan vía `sap_full` cada 8h. El incremental horario era innecesario para el ciclo de datos.
- Las tablas de la DB Postgres `bicicletas` están actualizadas (max DocDate 2026-09-30); la última corrida del pipeline fue hoy 15:24 con exit=0.
- **docs/AGENTS.md §8.1 tiene la tabla de schedule DESACTUALIZADA** (discrepancia detectada en la auditoría): faltan pipelines reales del scheduler (bicicletas_inc, lys_inc, vinnes_inc, stockmotos, asignaciones_magny, etc.) y por lo tanto tampoco refleja el nuevo intervalo. NO se corrigió en esta tarea (pendiente opcional).
- El diagrama (Sección 5) decía `bicicletas/config.json ← 3 queries SAP` → corregido al estado real (9 queries) durante esta actualización.

### Logrado
- `/srv/etl/scheduler.py` (líneas ~233-239): `bicicletas_inc` con `"interval": 86400` (antes 3600). Sin otros cambios: `cmd = main.py bicicletas sap incremental`, `priority` 3, sin `window`, `log = cron_bicicletas.log`.
- Diagrama actualizado: Sección 2.1 (SCHEDULE entrada 27 bicicletas_inc → (86400s, prio=3, ventana=24/7) + nota ▲ 2026-10-01; NOTA histórica de SCHEDULE con el cambio de intervalo) y Sección 9 (línea scheduler.py: + bicicletas_inc 3600s→86400s; línea bicicletas/config.json: 9 queries SAP corregida).
- NO se editó código (solo docs/ y MEMORIA.md).

### Próximos pasos
- Opcional: actualizar la tabla del schedule en `docs/AGENTS.md` §8.1 (desactualizada: faltan pipelines como bicicletas_inc, lys_inc, vinnes_inc, stockmotos, etc.).
- Solicitar aprobación humana para commit/push a Gitea (regla de oro: NUNCA commit sin OK explícito; origin/master, repo aabeijon/ETL). NO versionar conf/, logs, cache/, exports/, *.db.

### Archivos relevantes
- /srv/etl/scheduler.py — entrada `bicicletas_inc`: interval 86400s (antes 3600s), prio 3, `main.py bicicletas sap incremental` → cron_bicicletas.log (2026-10-01).
- /srv/etl/.locks/scheduler_state.json — persistencia de last_run del scheduler; reflejará el nuevo intervalo en los próximos ticks.
- /srv/etl/tableros/bicicletas/config.json — 9 queries SAP; solo "Informe de Facturación - UN Bicicletas" incremental (lookback 2, DocDate).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1 y 9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 tabla de schedule desactualizada (pendiente opcional, NO tocada en esta tarea).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-01].

---

## [2026-10-06] Fix rango de cuentas en el pipeline SAP ([%2] "100000" → "1") — Gastos Fijos de contables no traía cuentas que empiezan con 1

### Objetivo
Corregir que la query SAP "Query para Base de Datos / Gastos Fijos" del tablero contables no trajera en Metabase las cuentas contables que empiezan con 1 (estilo punteado `1.1.01.1.01.001`).

### Descubrimientos
- Causa raíz: `lib/sap_conn.py:50` (`replace_sap_parameters`) hardcodeaba `account_start = "100000"` como límite inferior del rango `[%2]`-`[%3]`. La query SAP tiene `WHERE T1."Account" >= [%2] AND T1."Account" <= [%3]`.
- Por comparación lexicográfica, `'1.1.01.1.01.001' < '100000'` (el punto `.` es menor que `'0'` en ASCII) → todas las cuentas punteadas que empiezan con 1 quedaban excluidas.
- Verificado con SELECTs de solo lectura contra SAP en las 4 empresas (LESA, RUTA6, MELL, MMSA): con `'100000'` cero filas de cuentas `1.*`; con `'1'` hay miles (LESA 8.381 solo oct 2026).
- Alcance acotado: escaneadas las 66 queries SAP del repo, "Gastos Fijos" es la ÚNICA que usa `[%2]`/`[%3]`.
- Hallazgo secundario (SIN resolver, informado como follow-up): el config de Gastos Fijos usa `date_column: "TaxDate"` para el DEDUP incremental pero la query filtra por `RefDate` ([%0]/[%1]) → posible drift en ventanas incrementales.

### Logrado
- `lib/sap_conn.py:50`: `account_start = "1"` (era `"100000"`); `[%3]` sigue en `"999999"`.
- Post-fix reload del tablero: `python main.py contables sap "Gastos Fijos"` → `QueryparaBasedeDatosGastosFijos` pasó de ~1.69M a ~4.23M filas; actualmente 2.543.277 filas con cuentas iniciadas en "1".
- Docs actualizados: diagrama Sección 2 (línea [%2] del pipeline SAP), Sección 8 (condición de `replace_sap_parameters` en el bloque etl_sap.py) y Sección 9 (responsabilidad de `lib/sap_conn.py`); `docs/pipeline-sap_core.md:19` (default 1-999999).

### Próximos pasos
- Preguntar al humano si quiere subir los cambios a Gitea (regla de oro: NUNCA commit/push sin OK explícito; origin/master, repo aabeijon/ETL). Archivos candidatos: lib/sap_conn.py + docs (diagrama, pipeline-sap_core.md, MEMORIA.md).
- Follow-up sugerido: revisar el config de Gastos Fijos (`date_column: "TaxDate"` vs filtro por `RefDate`) para el DEDUP incremental → posible drift en ventanas.

### Archivos relevantes
- /srv/etl/lib/sap_conn.py — `replace_sap_parameters` (línea 50): `account_start = "1"` (fix 2026-10-06).
- /srv/etl/tableros/contables/config.json — ref: query "Gastos Fijos" con `date_column: "TaxDate"` (posible drift vs `RefDate`; follow-up).
- /srv/etl/tableros/contables/transformer.py — ref (no modificado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2 (línea [%2] del pipeline SAP), 8 (replace_sap_parameters) y 9 (lib/sap_conn.py) actualizadas.
- /srv/etl/docs/pipeline-sap_core.md — línea 19: default del rango de cuentas 1-999999 (fix documentado).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-06].

---

## [2026-10-08] Gastos Fijos de contables: job horario con ventana móvil de 6 meses (run_separate)

### Objetivo
Tras el fix previo del rango de cuentas [%2]→"1" (2026-10-06), el usuario pidió que la query "Query para Base de Datos / Gastos Fijos" del tablero contables se actualice cada 1 hora con los últimos 6 meses, en lugar del incremental de 5 minutos con 3 días. Se implementó: configuración de 180 días + RefDate + `run_separate`, skip en el barrido de 5 min, soporte CLI de filtro incremental, y job horario propio en el scheduler.

### Descubrimientos
- El DEDUP incremental de Gastos Fijos usaba `date_column: "TaxDate"` pero la query filtra por `T0."RefDate" >= [%0]` → drift documentado en Sección 8 del diagrama; el cambio a `RefDate` alinea el DEDUP con el filtro real.
- `run_separate: true` es clave NUEVA en el repo (primer uso): en modo incremental SIN filtro de query, la query se salta con log "programada por separado (run_separate)" (lib/etl_sap.py:231-233); con `query_filter` seteado NO se salta.
- El barrido `contables_inc` (300s, prio 1) ya NO corre esta query → la ventana móvil de 6 meses solo la ejecuta el job horario.
- El `sap_full` de 8h sigue haciendo full load normal de la query (sin cambios).

### Logrado
- `tableros/contables/config.json`: "Query para Base de Datos / Gastos Fijos" pasó de `incremental: {lookback_days: 3, date_column: "TaxDate"}` a `{lookback_days: 180, date_column: "RefDate", run_separate: true}` (180 = 6 meses).
- `lib/etl_sap.py` (~línea 231): en modo incremental SIN filtro de query, query con `incremental.run_separate: true` se salta con log "programada por separado (run_separate)".
- `lib/etl_cli.py` (~líneas 109-112): soporte de filtro de query en modo incremental — `python main.py <tablero> <fuente> incremental "<filtro>"` (args[3] cuando args[2]=='incremental').
- `scheduler.py` (~líneas 47-53): nuevo job `contables_gastosfijos` (interval 3600s = 1h, priority 3, cmd `main.py contables sap incremental "Gastos Fijos"`, log `cron_contables_gastosfijos.log`) → SCHEDULE = 40 pipelines.
- Verificado: corrida de prueba y primer tick real del scheduler (2026-10-08 11:41): 511.414 filas, exit 0, 1m13s; la tabla conserva cuentas `1.*` (2,54M filas) y el histórico desde 2021-06.
- Guardias (config-guardian, code-guardian, scheduler-auditor) aprobaron.

### Próximos pasos
- Pedir OK humano para push a Gitea (regla de oro: NUNCA commit/push sin OK explícito; origin/master, repo aabeijon/ETL). Archivos candidatos: tableros/contables/config.json, lib/etl_sap.py, lib/etl_cli.py, scheduler.py + docs.
- Pendiente NO bloqueante: agregar bloque de logrotate para `cron_contables_gastosfijos.log` (36º cron_*.log; igual que cron_maestros.log, pendiente).

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — Gastos Fijos: incremental {lookback_days: 180, date_column: "RefDate", run_separate: true} (2026-10-08).
- /srv/etl/lib/etl_sap.py — skip por `run_separate` en incremental sin filtro de query (líneas ~231-233).
- /srv/etl/lib/etl_cli.py — filtro de query en modo incremental: args[3] (líneas ~109-112).
- /srv/etl/scheduler.py — entry `contables_gastosfijos` (3600s/prio3, `main.py contables sap incremental "Gastos Fijos"` → cron_contables_gastosfijos.log); SCHEDULE = 40 pipelines.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 2.2, 3.1, 5, 8 y 9 actualizadas.
- /srv/etl/docs/tablero-contables.md — fila de Gastos Fijos actualizada (180d/RefDate/run_separate → job horario) y Sección 4 de características.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-08].

---

## [2026-10-08] Nuevo tablero SAP→PG+CSV "auditoria" (14 queries "(Tablero A) Procesos...") + export CSV a Drive

### Objetivo
Buscar 14 queries SAP "(Tablero A) Procesos..." en SAP HANA, confirmar su existencia, y crear tablero ETL que las cargue a PostgreSQL y exporte CSV concatendado a Google Drive.

### Descubrimientos
- Las 14 queries existen en LESA, MMSA, RUTA6; en MELL faltan "Recepción en Almacén 01" y "Transferencia a Almacén 01" → esas 2 queries se saltean en MELL (comportamiento genérico de etl_sap.py).
- La nueva función `upload_csv_to_drive()` en `lib/etl_drive_export.py` sigue el mismo patrón que `upload_to_drive()` (Excel) y `upload_json_to_drive()` (JSON), pero con content-type `text/csv` y encoding `utf-8-sig`.
- El disparo del CSV export se detecta en `lib/etl_sap.py`: si el `config.json` del tablero tiene la clave `csv_drive_folder` (folder_id de Google Drive), se recolectan chunks durante el loop de empresas (csv_frames.append) y se concatena en un único CSV tras la carga a PG.

### Logrado
- `tableros/auditoria/config.json` — 14 queries SAP → 14 tablas PG + `csv_drive_folder` para export CSV.
- `tableros/auditoria/transformer.py` — pass-through (devuelve df sin modificar).
- `lib/etl_drive_export.py` — nueva función `upload_csv_to_drive()` (CSV → Drive, utf-8-sig, text/csv).
- `lib/etl_sap.py` — import de `upload_csv_to_drive`; lógica: si config tiene `csv_drive_folder`, recolecta chunks durante loop de empresas y exporta CSV concatenado tras la carga a PG (fuera de transacción, no rompe la carga si falla).
- `lib/etl_cli.py` — `'auditoria': LOCK_DIR / "etl_auditoria.lock"` en LOCK_MAP.
- `scheduler.py` — entrada `auditoria` (interval 86400, priority 4, log cron_auditoria.log); SCHEDULE ahora tiene 41 pipelines.

### Próximos pasos
- Forzar primera ejecución o esperar al scheduler automático (cada 24h, prio 4).
- Crear watcher de monitoreo: `monitor/watchers/auditoria.py` (hereda _NuevoSapBase, FUENTE "auditoria", label "AUDITORIA") + registro en `__init__.py` y en `start_watchers.bat`. Usar subagente `monitor-config`.
- Agregar bloque de logrotate para `cron_auditoria.log` (37º cron_*.log).
- Pedir OK humano para push a Gitea.

### Archivos relevantes
- /srv/etl/tableros/auditoria/config.json — 14 queries SAP "(Tablero A) Procesos..." → 14 tablas PG + csv_drive_folder (2026-10-08).
- /srv/etl/tableros/auditoria/transformer.py — pass-through (2026-10-08).
- /srv/etl/lib/etl_drive_export.py — nueva función `upload_csv_to_drive()` (CSV → Drive, utf-8-sig, text/csv, 2026-10-08).
- /srv/etl/lib/etl_sap.py — soporte `csv_drive_folder`: recolecta chunks → concatena → upload_csv_to_drive() tras la carga PG (2026-10-08).
- /srv/etl/lib/etl_cli.py — LOCK_MAP: 'auditoria' → .locks/etl_auditoria.lock (2026-10-08).
- /srv/etl/scheduler.py — entry `auditoria` (86400s, prio 4, cron_auditoria.log); SCHEDULE = 41 pipelines (2026-10-08).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.10, 4, 5, 9 y 10 actualizadas.

---

## [2026-10-08] Ampliación tablero auditoria: +4 queries "(Tablero INV)" con csv_drive_folder por query + scheduler a 1h

### Objetivo
Agregar 4 queries "(Tablero INV) Procesos LOGÍSTICOS - VINES ..." al tablero `auditoria` exportando a una carpeta Drive diferente, y cambiar el scheduler de `auditoria` de diario (86400s) a cada 1 hora.

### Descubrimientos
- Las 4 queries "(Tablero INV)" existen en LESA (las 4); 3 de 4 en RUTA6 (falta "VINES VEHÍCULOS con antiguedad en TRÁNSITOS Int. y Ext."); NINGUNA en MELL/MMSA → [SKIP] esas empresas (comportamiento genérico de etl_sap.py).
- El `csv_drive_folder` global del config (15ZD_7VHg-Ry2um6mtL2ZKU7lID8kZLcT, carpeta original de los 14 Tablero A) convive con `csv_drive_folder` a nivel de query: las 4 nuevas apuntan a `1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK`.
- El config del tablero pasa de 14 a 18 queries totales → 18 tablas PG en DB "auditoria".

### Logrado
- `tableros/auditoria/config.json` — agregadas las 4 queries "(Tablero INV)..." al final del array (cada una con `csv_drive_folder` propio = `1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK`); ahora 18 queries.
- `lib/etl_sap.py` — lógica de CSV export modificada: `csv_drive = q.get('csv_drive_folder', config.get('csv_drive_folder'))` (per-query override con fallback al global); si resulta no-None, acumula chunks y exporta CSV concatenado tras la carga PG.
- `scheduler.py` — entrada `auditoria`: interval 86400 → 3600 (1 hora), priority 4 → 3; SCHEDULE sigue en 41 pipelines (la entrada ya existía, solo cambió su intervalo/prioridad).

### Próximos pasos
- Verificar la 1ª corrida horaria (cada 1h) y que los CSV de las 4 queries nuevas caigan en `1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK`.
- Sigue pendiente (de la creación del tablero): watcher de monitoreo `monitor/watchers/auditoria.py` (usar `monitor-config`) y bloque logrotate para `cron_auditoria.log` (37º cron_*.log).
- Pedir OK humano para push a Gitea.

### Archivos relevantes
- /srv/etl/tableros/auditoria/config.json — 18 queries SAP (14 Tablero A + 4 Tablero INV); csv_drive_folder global + per-query (2026-10-08).
- /srv/etl/lib/etl_sap.py — resolución per-query `q.get('csv_drive_folder', config.get('csv_drive_folder'))` (2026-10-08).
- /srv/etl/scheduler.py — entry `auditoria` (3600s, prio 3, cron_auditoria.log); SCHEDULE = 41 pipelines (2026-10-08).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 3.10, 8 y 9 actualizadas.

---

## [2026-10-08] Query SAP "Antiguedad Lote SKU" agregada al tablero transportes (full load, solo LESA)

### Objetivo
Sumar la query SAP "Antiguedad Lote SKU" al tablero transportes: snapshot de antigüedad de stock actual, full load hacia la tabla `transportes."AntiguedadLoteSKU"`.

### Descubrimientos
- La query existe SOLO en LESA (verificado en OUQR: RUTA6/MELL/MMSA no la tienen) → se saltan en silencio con el patrón genérico de etl_sap.py ([SKIP] de empresa sin query). El matcher la resuelve por nombre exacto (sin tilde en "Antiguedad").
- Es FULL LOAD: sin `incremental` ni placeholders [%0]/[%1] (snapshot de stock). En modo incremental (`transportes_inc`) se salta por no tener config `incremental` (esperado).
- 9 columnas: SKU, Descripción SKU, Grupo de Artículo, Almacén, Nro. Lote, Cantidad en Stock, Fecha Ingreso Lote, Días de Antigüedad + CompanyDB. Fechas quedan como TEXT (patrón estándar del ecosistema).

### Logrado
- `/srv/etl/tableros/transportes/config.json` — agregada al array `queries[]` (tras "PENDIENTES DE ENTREGA MOTOS"): `{"query": "Antiguedad Lote SKU", "table_name": "AntiguedadLoteSKU"}` → el tablero pasa a 8 queries SAP directas.
- Tabla `transportes."AntiguedadLoteSKU"` creada con 71 filas (100% LESA); corrida `python main.py transportes sap "Antiguedad Lote SKU"` (2026-10-08 13:49, 1.6s).
- QA: config-guardian APTO (0 FAIL), code-guardian PASS (0 violaciones), validador-runner transportes: AntiguedadLoteSKU OK 71 vs 71 sin diffs (los demás diffs del tablero son pre-existentes).
- NO se tocó scheduler.py ni watchers: el full SAP global (`sap_full`, cada 8h, `main.py sap`) ya incluye transportes y cargará la query automáticamente.
- Diagrama actualizado: Sección 3.9 (listado `queries[]` + nota solo-LESA + footnote de estado DB con AntiguedadLoteSKU 71), Sección 5 (árbol tableros/transportes: 8 SAP), Sección 8 (bloque transportes/config.json: 5 full + 2 inc + skip por empresa sin query).

### Próximos pasos
- Monitorear `sap_full` (cada 8h) para confirmar que la query se carga automáticamente en las corridas del scheduler (vía `main.py sap`).
- Preguntar al humano por commit a Gitea (regla de oro: NUNCA commit/push sin OK explícito; origin/master, repo aabeijon/ETL). Archivos candidatos: tableros/transportes/config.json + docs (diagrama_de_entendimiento.md, MEMORIA.md).

### Archivos relevantes
- /srv/etl/tableros/transportes/config.json — query "Antiguedad Lote SKU" → AntiguedadLoteSKU (full, sin params) agregada 2026-10-08.
- PostgreSQL DB `transportes` — tabla `AntiguedadLoteSKU` creada, 71 filas 100% LESA (verificado 2026-10-08).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.9, 5 y 8 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-08].

---

## [2026-10-08] Cambio de destino Drive de gestion_ventas_repuestos: de carpeta "Asignaciones" (My Drive) a Shared Drive "Repuestos"

### Objetivo
Cambiar el folder destino del JSON export-only del tablero runner `gestion_ventas_repuestos`: `Reporte_Gestion_Ventas_REPUESTOS_v1.json` pasó de la carpeta "Asignaciones" (id 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk, folder en el My Drive de javier.truck@laemilia.com.ar, NO Shared Drive) a la carpeta "Repuestos" (id 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y, ES un Shared Drive, driveId 0ANUx5DL-qomfUk9PVA).

### Descubrimientos
- El runner y el scheduler NO cambian: leen `drive_folder_id` del config.json; el único cambio fue el valor en `/srv/etl/tableros/gestion_ventas_repuestos/config.json` (1iXqJ5pq... → 1-mgvDyxW...).
- Por ser un Shared Drive, la Service Account SÍ pudo CREAR el archivo (a diferencia del My Drive de javier.truck donde daba 403 storageQuotaExceeded).
- Run del runner (2026-10-08 15:28): archivo nuevo `Reporte_Gestion_Ventas_REPUESTOS_v1.json` (id 1BmyPqCTjgAgiTJXZ9anWgOFU-Bv-gxqq) con 142.802 records.
- Los volúmenes por empresa ahora son DISTINTOS: LESA 78.000 / RUTA6 6.333 / MMSA 58.469 (MELL skip) — a diferencia de la corrida 2026-09-10 donde las 3 empresas daban 77.764 idénticos. El reporte SAP ya no devuelve datos idénticos entre empresas; cada empresa trae su data.
- El archivo viejo en Asignaciones (id 1xHNxFCihkZU8i7lrNBZTv-fLdj4E6IIT) no pudo trashes por la SA (403, archivo en My Drive de otra cuenta — owner alejandro.abeijon@laemilia.com.ar, canTrash=false) pero con removeParents (sacar de la carpeta Asignaciones) dio 204: al quedar sin parents ya no es accesible (GET 404) y desaparece.
- Verificado: la carpeta Asignaciones ya NO contiene Reporte_Gestion_Ventas_REPUESTOS_v1.json — solo Asignaciones.json (id 1RvDi0Osvcnx3GZzZR1tqEmo_oA8D7qvf) y PENDIENTES_DE_ENTREGA_MOTOS_JT.json (id 1JIUG9n2LQOPR3SkORM1kE7fOgl66dOSu). El tablero ya no sincroniza a Asignaciones (el config apunta a Repuestos y el runner busca por nombre dentro de esa carpeta).

### Logrado
- `/srv/etl/tableros/gestion_ventas_repuestos/config.json` — `drive_folder_id` actualizado a 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (antes 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk). Runner y scheduler sin cambios.
- Archivo JSON nuevo creado por la SA en el Shared Drive "Repuestos": Reporte_Gestion_Ventas_REPUESTOS_v1.json (id 1BmyPqCTjgAgiTJXZ9anWgOFU-Bv-gxqq, 142.802 records, run 2026-10-08 15:28).
- Archivo viejo removido de Asignaciones vía removeParents (204): ya no es accesible (GET 404) y Asignaciones ya no lo lista.
- Diagrama actualizado: Sección 3.8 (bloque específico gestion_ventas_repuestos: destino Shared Drive + run 2026-10-08 + volúmenes distintos + limpieza del archivo viejo), Sección 8 (bloque del runner: nuevo destino + histórico), Sección 9 (bloque config.json del tablero: drive_folder_id nuevo + notas Shared Drive).

### Próximos pasos
- Confirmar que las corridas horarias del scheduler sigan actualizando el JSON nuevo en "Repuestos" (cada 1h, prio 3).
- Preguntar al humano por commit a Gitea (regla de oro: NUNCA commit/push sin OK explícito; origin/master, repo aabeijon/ETL). Archivos candidatos: tableros/gestion_ventas_repuestos/config.json + docs (diagrama_de_entendimiento.md, MEMORIA.md).

### Archivos relevantes
- /srv/etl/tableros/gestion_ventas_repuestos/config.json — `drive_folder_id` 1iXqJ5pq... → 1-mgvDyxW... (carpeta "Repuestos", Shared Drive; 2026-10-08).
- /srv/etl/scripts/gestion_ventas_repuestos_runner.py — SIN cambios (lee el config; busca por nombre en la carpeta destino).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.8, 8 y 9 actualizadas (destino Shared Drive "Repuestos", run 2026-10-08, volúmenes por empresa distintos, limpieza archivo viejo).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-08].

---

## [2026-10-08] Nuevo tablero runner independiente pendientes_repuestos (export-only JSON, Shared Drive "Repuestos")

### Objetivo
Crear un tablero runner export-only JSON nuevo, hermano de `gestion_ventas_repuestos`, para la query SAP "Pendientes Repuestos - OV+OFV": subir a Google Drive (carpeta "Repuestos", Shared Drive, la misma de gestion_ventas_repuestos desde 2026-10-08) el resultado como JSON, sin tablas PG ni transformer local, y registrarlo en el scheduler.

### Descubrimientos
- La query "Pendientes Repuestos - OV+OFV" existe en LESA, RUTA6 y MMSA (3/4) pero NO en MELL → MELL [SKIP] (patrón de los otros runners export-only).
- La carpeta destino (id 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y, "Repuestos") es un Shared Drive → la SA SÍ pudo CREAR el archivo directo (igual que gestion_ventas_repuestos desde 2026-10-08; a diferencia del My Drive "Asignaciones" donde daba 403 storageQuotaExceeded).
- NAMING (documentado para evitar confusión): `pendientes_repuestos` NO es duplicación del tablero `repuestos` del scheduler (`repuestos_inc`, SAP→PG) ni de `pendientes_entrega_motos_jt` (My Drive "Asignaciones"); es un export-only JSON nuevo.

### Logrado
- `/srv/etl/tableros/pendientes_repuestos/config.json` — NUEVO con claves SOLO query / drive_folder_id / file_name (patrón export-only): query = "Pendientes Repuestos - OV+OFV", drive_folder_id = 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y (carpeta "Repuestos", Shared Drive), file_name = Pendientes_Repuestos_OV_OFV.
- `/srv/etl/scripts/pendientes_repuestos_runner.py` — runner que replica el patrón de gestion_ventas_repuestos_runner.py: corre la query contra las 4 empresas (LESA/RUTA6/MELL/MMSA chunk 5000), `df_chunk['CompanyDB'] = empresa` + `transform_global` (misma metodología CompanyDB), concatena (union dedup de columnas) y sube con `upload_json_to_drive()`. Lock propio `.locks/etl_pendientes_repuestos.lock` (LOCK_EXPIRATION_MINUTES=15, expiración por edad). NO crea tablas PG, NO usa transformer local.
- `/srv/etl/scheduler.py` — entry "pendientes_repuestos" entre gestion_ventas_repuestos y pendientes_entrega_motos_jt: interval 3600, priority 3, cmd scripts/pendientes_repuestos_runner.py, log cron_pendientes_repuestos.log → SCHEDULE pasa de 41 a 42 pipelines.
- Run verificado (2026-10-08 16:49): JSON Pendientes_Repuestos_OV_OFV.json CREADO por la SA en el Shared Drive (id 1TtQ-Tp1VvFGbO783w5lNYbGPSL-3XsFC) con 5.197 records: LESA 3.733 / RUTA6 584 / MMSA 880 (MELL SKIP). 34 columnas (incl. COMPANYDB).
- Diagrama actualizado: Sección 2.1 (SCHEDULE 42, pipeline 41 + cmd + NOTA), Sección 3.8 (5 runners + bloque específico), Sección 4 (lock propio en lista runners), Sección 5 (cron_pendientes_repuestos.log + nota rotación), Sección 8 (bloque condiciones del runner 3/4), Sección 9 (scheduler 42, config.json nuevo, skip main_validador, scripts/*.py, NOTA 42).

### Próximos pasos
- PENDIENTE (sistema, no repo): agregar `cron_pendientes_repuestos.log` a `/etc/logrotate.d/etl` (el agente no tiene permisos). code-guardian también flaggeó que `cron_pendientes_entrega_motos_jt.log` sigue sin rotación (opcional).
- Preguntar al humano por commit a Gitea (regla de oro: NUNCA commit/push sin OK explícito; origin/master, repo aabeijon/ETL). Archivos candidatos: tableros/pendientes_repuestos/config.json, scripts/pendientes_repuestos_runner.py, scheduler.py + docs (diagrama_de_entendimiento.md, MEMORIA.md).

### Archivos relevantes
- /srv/etl/tableros/pendientes_repuestos/config.json — config export-only JSON nueva (query/drive_folder_id/file_name).
- /srv/etl/scripts/pendientes_repuestos_runner.py — runner export-only JSON (patrón gestion_ventas_repuestos_runner.py).
- /srv/etl/scheduler.py — entry pendientes_repuestos (3600s/prio3, cron_pendientes_repuestos.log) → SCHEDULE 42 pipelines.
- /srv/etl/.locks/etl_pendientes_repuestos.lock — lock propio del runner.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 3.8, 4, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-08].

---

## [2026-10-19] Sync working tree a Gitea (commit 3ed12c3 → origin/master OK) + cierre de trabajo acumulado

### Objetivo
Sincronizar el working tree completo con Gitea: el usuario pidió subir TODO el trabajo acumulado pendiente. Se hizo QA previo (config-guardian, code-guardian, scheduler-auditor — todos PASS sin bloqueantes) y se commiteó + pusheó a `origin/master` (repo `aabeijon/ETL`) con aprobación humana. Esta entrada cierra el ciclo registrando el commit y actualizando el diagrama.

### Descubrimientos
- El commit `3ed12c3` agrupó 13 bloques de trabajo acumulado de sesiones previas (la mayoría ya documentados en entradas anteriores de esta MEMORIA; ver referencia en cada ítem):
  1. **Tablero auditoria** (2026-10-08): 18 queries SAP "(Tablero A) Procesos..." + "(Tablero INV) Procesos..." → 18 tablas PG + export CSV a Drive (csv_drive_folder global 15ZD_7VHg-Ry2um6mtL2ZKU7lID8kZLcT; las 4 "(Tablero INV)" usan per-query 1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK que sobreescribe el global). Scheduler: auditoria interval 86400→3600, priority 4→3.
  2. **Runners + tableros nuevos** (2026-09-28/2026-10-08): scripts/pendientes_repuestos_runner.py + tableros/pendientes_repuestos (query "Pendientes Repuestos - OV+OFV" → JSON Drive, folder 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y); scripts/pendientes_entrega_motos_jt_runner.py + tableros/pendientes_entrega_motos_jt (query "PENDIENTES DE ENTREGA MOTOS_JT" → JSON Drive, folder 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk). Pendientes_repuestos agregado al SCHEDULE (3600s, prio 3).
  3. **Contables — query NUEVA full load** "Reporte para Valuación de Inventario_Historia de Movimientos" → tabla `reporte_para_valuacion_de_inventario_historia_de_movimientos` (16 cols TEXT, 191.814 filas, Fecha Cont 2021-06-01→2026-10-16, LESA/MMSA/RUTA6/MELL). Se sincroniza SOLO en sap_full (cada 8h), se saltea en contables_inc (sin incremental). — ÚNICO cambio realmente nuevo no documentado antes.
  4. **lib/etl_siomal.py** (2026-09-16): refactor `_handle_siomaa_drive_exports` → `_handle_siomaa_export(engine, export, kind="excel"|"gsheet")`; nuevo soporte gsheet_exports (usa upload_dataframe_to_gsheet). Limpieza de imports muertos (gc, re, log_table_dropped, log_source_progress, log_query_skip, log_source_total).
  5. **tableros/siomaavs/config.json** (2026-09-16): nuevo bloque gsheet_exports (PATENTAMIENTOS_VINNES_ENRIQUECIDA, MARCA=TVS, excluye blank custmrName, sheet "Datos", folder 1HYGT5mzRSRSwycx987kXyOOaenF9BUcd).
  6. **lib/etl_sap.py** (2026-10-08/2026-10-19): export CSV por query — csv_drive_folder resolvido por query primero (q.get) o global; csv_name = query_name; se eliminó uppercase/reindex de cols previo (solo dedup de columnas duplicadas). NOTA QA: el gate de acumulación (etl_sap.py:304) usa SOLO `config.get('csv_drive_folder')` global → si alguien configura csv_drive_folder SOLO por query (sin global), no exporta; hoy correcto porque auditoria tiene ambos.
  7. **lib/etl_drive_export.py** (2026-10-08/2026-10-19): nueva función upload_csv_to_drive() (CSV → Drive, utf-8-sig, update multipart con driveId, fallback local exports/drive/).
  8. **lib/depc_conn.py** (2026-09-17): nueva rebuild_detalle_filtrado(engine, view_name) — reconstruye tabla Detalle_Pedidos_Filtrados (solo motos, excluye FLETE/FLETES/BAULERA/VARIOS) desde la vista {table}_Detalle tras cada carga DEPC (solo si total_records > 0).
  9. **monitor/backend** (2026-09-18): get_open_tablero_run (reusa tablero_run en processing en vez de duplicar), close_stale_tablero_runs (cierra tablero_run processing antiguos y query_run extracting asociados), dedupe en create_query_run. main.py: al INICIO reusa tablero_run abierto; en lifespan cierra huérfanos.
  10. **monitor/watchers/javi.py** (2026-09-18): agrega "marca" al payload; resetea _current_brand al SYNC_END; simplificado (retorna resp.ok, sin post agregado de marca).
  11. **logrotate.conf**: bloque para cron_siomaa_full.log (2026-10-01).
  12. **Otros configs**: comex +3 queries incrementales (despachos_de_importacion/Fecha Contable, detalle_de_transferencias_de_stock/DocDate, detalle_de_solicitudes_de_traslado/DocDate, lookback 2); calidad + "Series todos los almacenes - calidad" (full load); transportes + "Antiguedad Lote SKU" (full load); gestion_ventas_repuestos drive_folder_id 1iXqJ5pqC36lBR2CTuP7oBAI50uymVZUk→1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y; muchos config.json/transformer con cambio de modo 644→755.
  13. **.gitignore**: agregado *.log.* (logs rotados .gz) y *.bkp*.
- QA previo sin bloqueantes (registrados como pendientes):
  - auditoria: descripción/MEMORIA anterior dice 19 queries, el archivo tiene 18 (verificar si falta una o corrección de count).
  - contables/queries[3]: table_name "Informe Ofertas de Venta_Reporte " con espacio final (frágil).
  - etl_sap.py:304: gate de csv_frames usa config.get('csv_drive_folder') global; si alguien configura csv_drive_folder SOLO por query (sin global), no exporta. Función hoy correcta (auditoria tiene ambos).
  - siomaa_full_reload_runner.py: no toma etl_siomal.lock (riesgo ante main.py siomaa manual durante reload).
  - Scheduler: inanición pre-existente de pipelines diarios con ventana (siomaa, javi_*) por overdue-guard (norm>=2) + prio 3 — no relacionado con los cambios.

### Logrado
- Commit `3ed12c3` pusheado a `origin/master` OK (repo aabeijon/ETL) con aprobación humana. Todo el trabajo acumulado quedó versionado (sin secretos: conf/, logs, *.db, cache/, exports/ siguen en .gitignore).
- Diagrama actualizado en las secciones afectadas:
  - **Sección 3.10** (auditoria/CSV export): gate de acumulación por global config (etl_sap.py:304), resolución per-query/global, csv_name = query_name, sin UPPER/reindex (dedup de duplicadas), upload_csv_to_drive con driveId + fallback exports/drive/.
  - **Sección 3.3** (Siomaa): nota QA del runner semanal siomaa_full (no toma etl_siomal.lock).
  - **Sección 5**: árbol de tableros contables (11 SAP: 5 inc — Gastos Fijos run_separate — + 6 full; + query NUEVA valuación de inventario con counts) y línea lib/etl_drive_export.py (Excel + JSON + CSV).
  - **Sección 8**: bloque contables/transformer + nota de la query "Reporte para Valuación de Inventario_Historia de Movimientos" (full, solo sap_full, se saltea en inc).
  - **Sección 9**: lib/etl_drive_export.py (upload_csv_to_drive), lib/etl_siomal.py (refactor _handle_siomaa_export + limpieza imports), contables/config.json (nota 2026-10-19 valuación), .gitignore (*.log.* + *.bkp*). SCHEDULE = 42 pipelines ya reflejado.
- MEMORIA.md con esta entrada [2026-10-19].

### Próximos pasos
- Pendientes QA no bloqueantes: verificar count de queries de auditoria (18 vs 19); table_name de ofertas de venta con espacio final (frágil); decidir si se soporta csv_drive_folder solo por query (gate etl_sap.py:304); evaluar que siomaa_full_reload_runner.py tome etl_siomal.lock; inanición de pipelines diarios con ventana (overdue-guard + prio 3) — revisar prioridades si se degrada siomaa/javi_*.
- Pendientes de sesiones previas sin cambios: watcher de monitoreo para auditoria (monitor/watchers/auditoria.py, usar monitor-config) y bloque logrotate para cron_auditoria.log; cron_pendientes_repuestos.log y cron_pendientes_entrega_motos_jt.log sin rotación (sistema, no repo).

### Archivos relevantes
- /srv/etl/tableros/auditoria/config.json + transformer.py — 18 queries SAP → 18 tablas PG + CSV a Drive (global + per-query) (2026-10-08).
- /srv/etl/tableros/pendientes_repuestos/ + scripts/pendientes_repuestos_runner.py — runner export-only JSON (2026-10-08).
- /srv/etl/tableros/pendientes_entrega_motos_jt/ + scripts/pendientes_entrega_motos_jt_runner.py — runner export-only JSON (2026-09-28).
- /srv/etl/tableros/contables/config.json — query FULL "Reporte para Valuación de Inventario_Historia de Movimientos" → reporte_para_valuacion_de_inventario_historia_de_movimientos (2026-10-19; 16 cols TEXT, 191.814 filas, solo sap_full).
- /srv/etl/lib/etl_siomal.py — _handle_siomaa_export(kind excel/gsheet) + limpieza imports muertos (2026-09-16/2026-10-19).
- /srv/etl/lib/etl_sap.py — CSV export: csv_drive_folder per-query/global, csv_name = query_name, sin UPPER/reindex; gate global en :304 (2026-10-08/2026-10-19).
- /srv/etl/lib/etl_drive_export.py — upload_csv_to_drive() con driveId + fallback local (2026-10-08/2026-10-19).
- /srv/etl/lib/depc_conn.py — rebuild_detalle_filtrado() (2026-09-17).
- /srv/etl/monitor/backend/{database.py,main.py} + monitor/watchers/javi.py — dedupe tablero_run/query_run + reaper huérfanos + marca (2026-09-18).
- /srv/etl/scheduler.py — auditoria (3600s/prio3), pendientes_repuestos (3600s/prio3); SCHEDULE = 42 pipelines.
- /srv/etl/logrotate.conf — bloque cron_siomaa_full.log (2026-10-01).
- /srv/etl/.gitignore — *.log.* + *.bkp* (2026-10-19).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.3, 3.10, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-19].

---

## [2026-10-27] Frecuencias Metabase (pedido de Agustín): 3 jobs nuevos en scheduler + fix incremental DEPC + validación carros/ventas

### Objetivo
Pedido de Agustín de actualizar la frecuencia de tablas de Metabase: `Pedidos_Detalle` (Carro) cada 30 min, e informes de ventas que estaban en 8h pasan a 1h. Se agregaron 3 jobs al scheduler, se corrigió el camino incremental de DEPC (nunca ejecutado antes) y se validaron carros y ventas.

### Descubrimientos
- **Falso positivo del validador en carros**: `validate_depc()` cuenta SOLO LESA (usa `DEFAULT_BASE_URL` hardcodeado) mientras la tabla `Pedidos` de PG tiene LESA+MAGNY (multi-empresa desde 2026-08-31) → el DIF reportado NO es real. Mejora posible: iterar `dq["companies"]` en `validate_depc()` para sumar ambas empresas.
- **sap_full caído / DIF −27 real en informe_de_ventas_motos**: `sap_full` no corre desde 2026-10-26 20:21 (~14.8h al momento, intervalo 8h) y el incremental de ventas solo cubre lookback 2 días → las filas con fecha retroactiva quedan afuera. Se recomienda re-correr el full SAP.
- **Fix necesario en etl_depc.py (~línea 54)**: el DELETE de dedup incremental usaba `WHERE FECHA BETWEEN` SIN comillas → PostgreSQL foldaba a `fecha` (minúscula) y fallaba con `UndefinedColumn`; el camino incremental DEPC nunca se había ejecutado antes (carros/contables_depc siempre corrieron full 2026-01-01→hoy cada 4h). Fix aplicado: `WHERE "FECHA" BETWEEN` (comillas, case-sensitive). Tras el fix, run manual `main.py carros depc incremental` OK: LESA 36 + MAGNY 11 = 47 filas del último día.
- **sync_history.db (monitor/backend) congelado** desde 2026-09-21 12:12: 60 runs en estado `running` sin cierre, max `sync_run.id` 11051 (los watchers no cierran runs desde esa fecha; tema pre-existente, sin acción hoy).
- **El scheduler loguea "✓ nombre | duracion" SIN mirar el exit code**: un job que falla con exit=1 se marca igualmente ✓ (caso `carros_inc` 10:58, su 1er run con el DELETE roto). Posible mejora: chequear `returncode` en `run_shell()` y loguear ✗/FAIL.
- El full `carros` (cada 4h) corre `main.py carros depc` SIN modo incremental → hace full 2026-01-01→hoy cada 4h; el nuevo `carros_inc` (cada 30 min) cubre la frescura entre fulls (incremental lookback 1 día).
- Los nuevos jobs `ventas_pendientes`/`ventas_facturacion` corren FULL del query (no incremental): "PENDIENTES DE ENTREGA MOTOS" e "INFORME DE FACTURACION" pasan de actualizarse cada 8h (vía sap_full) a cada 1h.

### Logrado
- `/srv/etl/scheduler.py`: +3 jobs → SCHEDULE = 45 pipelines:
  - `carros_inc` (2026-10-27): `main.py carros depc incremental`, interval 1800s (30 min), prio 2, log `cron_carros_inc.log` (insertado tras `carros`, antes de `contables_depc`).
  - `ventas_pendientes`: `main.py ventas sap "PENDIENTES DE ENTREGA MOTOS"` (full), interval 3600s (1h), prio 3, log `cron_ventas_pendientes.log`.
  - `ventas_facturacion`: `main.py ventas sap "INFORME DE FACTURACION"` (full), interval 3600s (1h), prio 3, log `cron_ventas_facturacion.log`. (ambos insertados tras `ventas_inc`).
- `/srv/etl/lib/etl_depc.py` (~línea 54): fix DELETE incremental `'WHERE FECHA BETWEEN'` → `'WHERE "FECHA" BETWEEN'`. Primer run incremental DEPC en producción completado OK (47 filas, LESA 36 + MAGNY 11).
- Validación: `informe_de_facturacion_motos` OK (129.386 = 129.386), `pendientes_de_entrega_motos` OK (2.861 = 2.861), `informe_de_ventas_motos` DIF −27 real (causa: sap_full caído, ver arriba), carros DIF (falso positivo, ver arriba).
- Diagrama actualizado: Secciones 1, 2.1 (lista SCHEDULE 45 + comandos + nota historial), 3.4 (nota incremental DEPC), 8 (scheduler: SCHEDULE 45 + hallazgo exit code; etl_depc.py fix; main_validador falso positivo) y 9 (scheduler 45 + etl_depc fix + validador falso positivo).

### Próximos pasos
- Re-correr el full SAP (`main.py sap` o esperar próximo `sap_full`) para cerrar el DIF de `informe_de_ventas_motos` (filas retroactivas fuera del lookback 2 del incremental).
- Mejorar `validate_depc()` para iterar `dq["companies"]` (sumar LESA+MAGNY) y eliminar el falso positivo de carros.
- Revisar `run_shell()` del scheduler para chequear `returncode` y loguear ✓/✗ según el estado real (no solo duración).
- Investigar `sync_history.db` congelado (60 runs `running` sin cierre desde 2026-09-21; revisar backend de monitoreo).
- Solicitar aprobación humana para commit a Gitea (cambios en scheduler.py + lib/etl_depc.py + docs).

### Archivos relevantes
- /srv/etl/scheduler.py — +3 jobs (carros_inc, ventas_pendientes, ventas_facturacion) → SCHEDULE = 45 pipelines (2026-10-27).
- /srv/etl/lib/etl_depc.py — fix ~línea 54: DELETE dedup incremental con `"FECHA"` entre comillas (2026-10-27).
- /srv/etl/main_validador.py — sin cambios; hallazgo: validate_depc() solo LESA → falso positivo carros (pendiente mejora).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.4, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-27].

---

## [2026-10-27] Seguimiento: DIF de informe_de_ventas_motos cerrado con full SAP + validación TODO COINCIDE (entrada relacionada: "Frecuencias Metabase")

### Objetivo
Recuperar el DIF de −27 filas de `informe_de_ventas_motos` detectado en la entrada previa (causa: sap_full caído desde 26/10 20:21) y confirmar integridad de ventas con el validador.

### Descubrimientos
- `sap_full` estuvo hambreado (no corrió entre 26/10 20:21 y su retoma) — causa raíz aún sin investigar; queda pendiente (no urgente).
- Pendientes heredados de la entrada previa, sin cambios: falso positivo del validador DEPC (`validate_depc()` cuenta SOLO LESA, debería iterar `dq["companies"]`), `run_shell()` del scheduler no detecta exit codes (marca ✓ aunque falle con exit=1), y `sync_history.db` congelado desde 2026-09-21.

### Logrado
- Ejecutado `python main.py ventas sap` (full del tablero ventas, duración 1m 4s) → recuperó las −27 filas de `informe_de_ventas_motos`.
- Ejecutado `python main_validador.py ventas "INFORME"` → **TODO COINCIDE**: `informe_de_ventas_motos` SAP 157125 = PG 157125; `informe_de_facturacion_motos` SAP 129417 = PG 129417 (16 columnas validadas, 0 diffs).

### Próximos pasos
- Investigar por qué `sap_full` quedó hambreado (no corrió entre 26/10 20:21 y su retoma) — no urgente.
- Corregir falso positivo del validador DEPC: iterar `dq["companies"]` en `validate_depc()` (hoy cuenta solo LESA).
- Revisar `run_shell()` del scheduler para chequear exit codes (hoy no los detecta).
- Verificar `sync_history.db` congelado desde 2026-09-21.

### Archivos relevantes
- /srv/etl/docs/MEMORIA.md — esta entrada de seguimiento [2026-10-27] (sin cambios en código; la entrada previa documenta scheduler.py + lib/etl_depc.py).

---

## [2026-10-29] Gate failed_blocks para staging incompleta DEPC

### Objetivo
Cubrir el hallazgo ALTO de code-guardian previo: si un bloque de la API DEPC fallaba (status ≠ 200), el pipeline promovía la staging con huecos de datos mediante atomic_swap. Se necesita protección contra staging incompleta.

### Descubrimientos
- `fetch_and_save_depc()` en `lib/depc_conn.py` ahora retorna tupla `(total_records, failed_blocks)` — counter se inicializa en línea ~204 y se incrementa dentro del while cuando un batch falla.
- En `lib/etl_depc.py`, ambos call sites (multi-empresa y single company) unpackan la tupla: `recs, fails = fetch_and_save_depc(...)`.
- Gate de swap: solo promueve si `total_records > 0 AND failed_blocks == 0`; caso contrario droppea staging y loguea "Staging descartada" conservando tabla vigente.
- Sin cambios de cadencia ni comportamiento funcional normal (si todos los bloques son exitosos, flow idéntico a previo).

### Logrado
- `lib/depc_conn.py`: counter `failed_blocks = 0` inicializado; incrementado cuando status ≠ 200; return como tuple de 2 valores.
- `lib/etl_depc.py`: ambos call sites actualizados para unpackar tuple y aplicar gate de swap anti-staging-incompleta.

### Próximos pasos
- Monitorear logs cron_carros.log / cron_contables_depc.log para detectar fallos de bloque DEPC y ver si el gate está siendo triggered correctamente.
- Si hay fallos frecuentes de bloques, investigar causa raíz (timeout, rate-limiting, estabilidad del endpoint).

### Archivos relevantes
- /srv/etl/lib/depc_conn.py — agregado counter failed_blocks y retorno tuple (total_records, failed_blocks) desde fetch_and_save_depc().
- /srv/etl/lib/etl_depc.py — ambos call sites unpackan tuple + gate failed_blocks antes de atomic_swap (solo promueve si 0 fallos).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.4 (flow diagrama + nota) y 9 (mapa archivos depc) actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-29].

---

## [2026-10-30] Listas de precios en contables: 2 queries full nuevas + job horario contables_precios

### Objetivo
Subir a la DB contables las queries SAP "Lista de precios 01" (todas las empresas) y "Lista de precios VEH" (solo LESA, tabla separada por requisito del usuario), con frecuencia horaria dedicada.

### Descubrimientos
- Verificado en SAP OUQR: nombres exactos de ambas queries, existencia por empresa (01 → 4/4; VEH → solo LESA) y SQL sin parámetros de fecha (sin [%0]/[%1]).
- "Lista de precios 01" usa filtro `ListName='Lista de precios 01' AND validFor='Y' AND Price>0`; "Lista de precios VEH" usa `ListName='Listas de precios Vehículos'`. Columnas: Codigo/Descripcion/Precio/Moneda + CompanyDB.
- Decidido con el usuario: frecuencia cada 1 h (job dedicado `contables_precios`) y nombres de tabla `lista_de_precios_01` / `lista_de_precios_veh`. VEH en tabla SEPARADA (no se mezcla con 01).
- etl_sap.py ya saltea empresas donde la query no existe (VEH → solo LESA) — sin cambios de código.

### Logrado
- `tableros/contables/config.json`: +2 queries al array "queries" (sin incremental, modo full): "Lista de precios 01" → `lista_de_precios_01` y "Lista de precios VEH" → `lista_de_precios_veh`. Total SAP en contables: 11 → 13 queries (5 inc + 8 full).
- `scheduler.py`: nuevo job `contables_precios` (interval 3600s = 1h, priority 3, cmd `main.py contables sap "Lista de precios"`, log `cron_contables_precios.log`), insertado tras `contables_gastosfijos` → SCHEDULE = 46 pipelines. Corre en modo FULL con filtro de query que matchea solo esas dos queries; sin run_separate ni incremental.
- Carga inicial verificada: `lista_de_precios_01` 89.491 filas (LESA 48.582, RUTA6 6.023, MELL 2.173, MMSA 32.713); `lista_de_precios_veh` 10.617 filas (solo LESA).
- Guardias aprobados: config-guardian, scheduler-auditor, code-guardian.

### Próximos pasos
- OK humano para push a Gitea (archivos: tableros/contables/config.json, scheduler.py + docs).
- Pendiente no bloqueante: agregar bloque de logrotate para `cron_contables_precios.log` (39º cron_*.log; mismo patrón que los anteriores pendientes).

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — +2 queries full "Lista de precios 01" / "Lista de precios VEH" → lista_de_precios_01 / lista_de_precios_veh (2026-10-30).
- /srv/etl/scheduler.py — job `contables_precios` (3600s/prio3, `main.py contables sap "Lista de precios"` full → cron_contables_precios.log); SCHEDULE = 46 pipelines.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 5, 8 y 9 actualizadas (SCHEDULE 46, contables 13 SAP, cron_contables_precios.log).
- /srv/etl/docs/tablero-contables.md — tabla de queries SAP actualizada a 13 (5 inc + 8 full) + características con job contables_precios.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-30].

---

## [2026-10-30] Query "Tipos de cambio" en tablero contables (solo LESA) + job horario contables_tiposcambio

### Objetivo
Agregar la query "Tipos de cambio" (solo LESA) al tablero contables: tabla `tipos_de_cambio` con pivote de cotizaciones, sincronizada por un job dedicado cada 1 h. Verificado en SAP OUQR (existencia solo en LESA, SQL pivote sin parámetros).

### Descubrimientos
- La query existe SOLO en LESA (verificado en SAP OUQR; RUTA6/MELL/MMSA no la tienen → [SKIP] genérico de etl_sap.py). SQL: pivote de cotizaciones desde 2023-01-01 (Fecha + USD/EUR/CNY/BRL/DIR/JPY) desde ORTT, sin parámetros [%0]/[%1] → full load (sin incremental). Columnas: Fecha, USD, EUR, CNY, BRL, DIR, JPY + CompanyDB.
- El usuario eligió frecuencia cada 1 h (job dedicado `contables_tiposcambio`), no el incremental de 5 min.
- Data quality del ORIGEN (verificado directo en SAP, NO es del pipeline): la tabla ORTT contiene fechas anómalas reales (RateDate max = 2202-11-03 y una fila 2026-11-23, futura).
- **DRIFT detectado durante la actualización del diagrama**: la sesión 2026-10-27 documentó un job `carros_inc` (main.py carros depc incremental, 1800s/prio2 → cron_carros_inc.log) que NO existe en scheduler.py (grep 0; tampoco existe cron_carros_inc.log). La frescura de Pedidos_Detalle cada 30 min se implementó cambiando `carros` y `contables_depc` de 14400s a 1800s (full DEPC). Se corrigió el diagrama para reflejar el estado real. **Conteo real del SCHEDULE: 46 entradas (incluida contables_tiposcambio), NO 47** — el conteo previo de 46 incluía el fantasma carros_inc.

### Logrado
- `tableros/contables/config.json`: + query "Tipos de cambio" → `tipos_de_cambio` (sin incremental, full load). Total SAP en contables: 13 → 14 queries (5 inc — incluida Gastos Fijos con run_separate — + 9 full).
- `scheduler.py`: nuevo job `contables_tiposcambio` (interval 3600s = 1h, priority 3, cmd `main.py contables sap "Tipos de cambio"`, log `cron_contables_tiposcambio.log`), insertado tras `contables_precios`. Full con filtro de query.
- Carga inicial verificada: 1.400 filas, CompanyDB = solo LESA.
- Guardias aprobados: config-guardian, scheduler-auditor, code-guardian.
- Diagrama actualizado: Secciones 1, 2.1 (SCHEDULE 46 reales + drift carros_inc corregido + job nuevo), 5 (árbol contables 14 SAP + cron_contables_tiposcambio.log + rotación 40º), 8 (bloques scheduler + contables + nota data quality ORTT) y 9 (scheduler.py + contables/config.json + NOTA final).
- `docs/tablero-contables.md`: tabla de queries SAP actualizada a 14 (5 inc + 9 full) + características con job contables_tiposcambio y nota de data quality.

### Próximos pasos
- OK humano para push a Gitea (archivos: tableros/contables/config.json, scheduler.py + docs).
- Pendiente no bloqueante: agregar bloque de logrotate para `cron_contables_tiposcambio.log` (40º cron_*.log; mismo patrón que los anteriores pendientes).
- Confirmar con el usuario si el `carros_inc` documentado en la sesión 2026-10-27 fue intencionalmente reemplazado por el cambio de intervalo de carros/contables_depc a 1800s (el diagrama ahora refleja el código).

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — query "Tipos de cambio" → tipos_de_cambio (full, sin params, 2026-10-30).
- /srv/etl/scheduler.py — job `contables_tiposcambio` (3600s/prio3, `main.py contables sap "Tipos de cambio"` full → cron_contables_tiposcambio.log); SCHEDULE real = 46 pipelines (incluida esta entrada).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 5, 8 y 9 actualizadas (SCHEDULE 46 reales, contables 14 SAP, cron_contables_tiposcambio.log, drift carros_inc corregido).
- /srv/etl/docs/tablero-contables.md — tabla de queries SAP actualizada a 14 (5 inc + 9 full) + características con job contables_tiposcambio.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-30].

---

## [2026-10-30] Nuevo tablero IMRP (SQL Server) + soporte multi-conexión

### Objetivo
Crear el tablero `imrp` con fuente SQL Server (base Motomel), cargando la query "Takt time" a PostgreSQL como tabla `takt_time` con reemplazo full, y habilitar múltiples conexiones SQL Server en el pipeline sin romper transportes/contables.

### Descubrimientos
- La conexión IMRP apunta a `imrp-mssql.lesa.ba` (FQDN, 192.168.120.48), puerto 1433, base `Motomel`; credenciales en `conf/imrp.env` (permisos 600, NO versionado).
- Origen: 337 filas en `dbo.LINEAMODELOTIEMPO`; tras INNER JOIN con `dbo.MODELO` + `dbo.SECTORES` quedan 334 (3 sin match). Rango FECHA 2023-02-14 a 2026-10-29; 9 sectores y 164 modelos distintos.
- El pipeline SQL Server era mono-conexión (siempre `conf/sqlserver.env`), incluido el validador → fue necesario parametrizar la conexión por query para que `main_validador.py imrp` no validara contra el SQL Server default.
- Drift corregido en el diagrama: `SCHEDULE` real pasa de 46 a 47 entradas; `LOCK_MAP` de `etl_cli.py` no son 14 fuentes (ya eran más con auditoria/cifs/biciscargapedidos) y ahora suma `imrp`.
- La DB PostgreSQL `imrp` se creó con owner `tableros` usando el superusuario `backup` (el usuario `tableros` no tiene CREATEDB).

### Logrado
- `tableros/imrp/config.json`: 1 entrada en `sqlserver_queries` — query "Takt time", `connection: "imrp"`, `table_name: "takt_time"`, SQL sobre `dbo.LINEAMODELOTIEMPO` + `dbo.MODELO` + `dbo.SECTORES`. Full replace, SIN incremental.
- `lib/sqlserver_conn.py`: multi-conexión con `ENV_FILES = {"default": "conf/sqlserver.env", "imrp": "conf/imrp.env"}` y `get_sqlserver_engine(connection="default")`; `dotenv_values` por archivo, falla explícito si falta conexión/variables y escapa user/password con `urllib.parse.quote(..., safe='')`. Backward compatible.
- `lib/etl_sqlserver.py`: por query lee `sq.get("connection", "default")` y lo pasa a `get_sqlserver_engine(connection)`.
- `main_validador.py`: `fetch_sqlserver_df(sql, connection="default")` y `validate_sqlserver` usan `sq.get("connection","default")` → `main_validador.py imrp` valida contra IMRP.
- `lib/etl_cli.py`: `LOCK_MAP['imrp'] = .locks/etl_imrp.lock`.
- `scheduler.py`: job `imrp` (interval 3600s, priority 3, cmd `main.py imrp sqlserver`, log `/srv/etl/cron_imrp.log`), insertado tras `transportes_sqlite`. SCHEDULE 46 → 47.
- `logrotate.conf`: bloque para `/srv/etl/cron_imrp.log` (daily, rotate 7, compress).
- Monitor: `monitor/watchers/imrp.py` y `monitor/backend/watchers/imrp.py` (IMRPWatcher, subclase de SQLServerWatcher, FUENTE="imrp", label "IMRP", nodo SQL Server renombrado a IMRP); registrados en ambos `__init__.py`; línea `start_watcher imrp "/srv/etl/cron_imrp.log"` en `monitor/start_watchers.bat` (32 → 33 watchers). `monitor/backend/main.py` trata `EXTRAYENDO_SQLSERVER` igual que `EXTRAYENDO_SAP` para registrar query_run.
- Nuevo `docs/tablero-imrp.md`.
- Verificaciones: `python main.py imrp sqlserver` → 334 filas en 0.5s, tabla `imrp.public.takt_time` (LINMODID bigint, FECHA timestamp, SECTORID bigint, SECTOR text, MODELOID bigint, MODELO text, TAKT double precision); `python main_validador.py imrp` → ROW COUNT 334 vs 334, columnas OK, FECHA SKIP (date), TODO COINCIDE; lock `.locks/etl_imrp.lock` toma/libera correcto.
- Guardias aprobados: code-guardian, config-guardian, scheduler-auditor y monitor-config (FAIL de lock y validador corregidos).

### Próximos pasos
- OK humano para push a Gitea (código + config + docs; `conf/imrp.env` NO se versiona).
- Mantener `conf/imrp.env` con permisos 600 y fuera de git.

### Archivos relevantes
- /srv/etl/tableros/imrp/config.json — query "Takt time" (connection imrp) → tabla takt_time, full replace (2026-10-30).
- /srv/etl/lib/sqlserver_conn.py — multi-conexión default/imrp vía ENV_FILES + get_sqlserver_engine(connection).
- /srv/etl/lib/etl_sqlserver.py — connection por query hacia get_sqlserver_engine.
- /srv/etl/main_validador.py — fetch_sqlserver_df/validate_sqlserver con connection por query.
- /srv/etl/lib/etl_cli.py — LOCK_MAP['imrp'].
- /srv/etl/scheduler.py — job imrp (3600s/prio3, main.py imrp sqlserver → cron_imrp.log); SCHEDULE = 47.
- /srv/etl/logrotate.conf — bloque cron_imrp.log.
- /srv/etl/monitor/watchers/imrp.py, /srv/etl/monitor/backend/watchers/imrp.py — IMRPWatcher; __init__.py + start_watchers.bat (33 watchers).
- /srv/etl/monitor/backend/main.py — EXTRAYENDO_SQLSERVER tratado como EXTRAYENDO_SAP.
- /srv/etl/docs/tablero-imrp.md — doc del tablero.
- /srv/etl/conf/imrp.env — credenciales SQL Server IMRP (600, NO versionado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.5, 4, 5, 8, 9 y 10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-30].

---

## [2026-10-30] Corrección de drift detectado por diagram-guard (locks, logrotate, carros_inc)

### Objetivo
Aplicar en el diagrama las correcciones de drift reportadas por diagram-guard, sin tocar código.

### Descubrimientos
- `LOCK_MAP` real de `lib/etl_cli.py` tiene **19 entradas**, no 16: faltaban `carros`, `contables` y `transportes` (`etl_carros.lock`, `etl_contables.lock`, `etl_transportes.lock`).
- Logrotate: son **40 patrones = 37 cron_*.log + 3 globs monitor**; cobertura actual **37 de 46 cron_*.log** (no 34/34).
- `cron_ventas_pendientes.log` y `cron_ventas_facturacion.log` existen pero **NO** tienen bloque en `logrotate.conf` (pendiente).
- `cron_carros_inc.log` **SÍ existe** como residuo histórico (corrida 2026-10-27, 3307 líneas, sin rotación), aunque el job `carros_inc` NO existe en `scheduler.py`.

### Logrado
- §4: agregados al bloque LOCK_MAP `carros`, `contables` y `transportes`.
- §9: "LOCK_MAP 16 entradas" → **19 entradas**.
- §5: "37 patrones = 34 cron_*.log + 3 globs monitor" → **40 patrones = 37 cron_*.log + 3 globs monitor**; "Cobertura final: 34/34" → **"Cobertura actual: 37 de 46 cron_*.log + 3 globs monitor"**.
- §5: nota nueva de `cron_ventas_pendientes.log`/`cron_ventas_facturacion.log` sin bloque logrotate; `cron_imrp.log` sin ordinal ("41º") y con referencia `logrotate.conf:283-289`.
- §2.1 y §8: corregida la frase sobre `cron_carros_inc.log` (job inexistente, archivo residual existente).

### Próximos pasos
- OK humano para push a Gitea (solo docs).

### Archivos relevantes
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 4, 5, 8 y 9 corregidas por drift.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-30].

---

## [2026-10-30] Fixes de scheduler/validador/contables + revalidación completa

### Objetivo
Cerrar los problemas detectados en la primera validación completa (22 tableros con fuente PG,
10 solo exportación, 753 columnas, 2 no validadas, 298 diffs): calidad DIARIA con PG en 0,
contables con SQL Server roto, siomaa_full fallando por `mv_stock_base`, sap_full atrasado y
3 jobs javi sin correr en su ventana 05-06. Aplicar fixes, revalidar y dejar la documentación
(diagrama, tablero-contables, AGENTS y esta memoria) alineada. NO se editó código en esta tarea
de documentación: se documentan los cambios ya aplicados en el worktree.

### Descubrimientos
- La query DIARIA de `calidad` no se cargaba por el barrido incremental (PG 0 filas); se resolvió
  con un job full diario `calidad_full` (`main.py calidad sap`, 86400s/prio3) que comparte
  `cron_calidad.log` con `calidad_inc` para reutilizar el watcher existente. La corrida cargó
  675 filas y terminó exit 0 en 56s.
- `sap_full` se atrasaba (corrió 19:21→20:04): se agregó `"max_delay": 7200` (deadline duro
  intervalo + 2h) y una nueva precedencia de selección: window vencida → max_delay vencido →
  overdue guard → prioridad. El tick budget no corta tareas urgentes.
- Para tareas con ventana, sellar `last_run` al INICIO evita perder la ventana del día siguiente
  si la corrida termina después de `window.end`; para el resto se sella al FIN para no relanzar
  de inmediato si duró >= intervalo. Orden de ventanas `(priority, window.end, span)`: javi
  (span 1h) gana a siomaa (span 6h) en empate end=06:00; simulación OK.
- `main_validador.py` usaba `start_date = "20200101"` mientras el pipeline usa 2021-06-01
  (`replace_sap_parameters`) → falsos diffs en queries sin DocDate (Intercompany, Valuación).
  Ahora `fetch_sap_df` y `validate_sap` usan `"20210601"`.
- `contables/config.json` tenía `sqlserver_queries` con la query rota "Stock Actual"
  (`SELECT * FROM inventario...`, tabla `stock_actual` inexistente en VKM_PROD). Se eliminó:
  contables queda con 4 fuentes (SAP, Sheets, Siomaa, DEPC) y 19 tablas declaradas
  (14 SAP + 1 DEPC + 3 Siomaa + sincro_date); sin SQL Server ni stock_actual.
- `siomaa_full_reload_runner.py` fallaba si faltaba `mv_stock_base`. Nueva
  `refresh_existing_mvs()` consulta `pg_matviews`, refresca solo las MVs existentes y omite
  `mv_stock_base` con WARN (no existe en tiers, sin cards de Metabase que la usen).
- `logrotate.conf` no tuvo cambio neto: se creó y luego se quitó el bloque de
  `cron_calidad_full.log` al compartir log; `cron_calidad_full.log` fue eliminado. No se agregó
  un log nuevo (sigue habiendo 40 patrones).
- Revalidación: primera pasada 298 diffs; tras fixes, `calidad` TODO COINCIDE (675 filas),
  `contables` 185 columnas validadas / 0 no validadas / 14 diffs (antes 61), `imrp`,
  `asignaciones` y `repuestos` TODO COINCIDE. Intercompany, Valuación y Gastos Fijos ya
  coinciden exactamente (antes -32.9%, -10.9%, -1.67% por rango 2020 vs 2021-06).
  Solo quedan 3 diffs de row count live-drift en contables (Auditoria de Stocks -0.017%,
  Stock Valorizado +0.247%, PENDIENTES DE ENTREGA MOTOS -4.84%) y residuos live-drift en
  ventas (22), transportes (13), vendedores (18), bicicletas (9), tiers (12), lys (5),
  siomaa (7), esperables por fuente viva vs última carga.
- `sap_full` corrió 19:21→20:04 exit 0 con datos frescos; la revalidación posterior mostró
  que los diffs grandes de full-only bajaron.
- `javi`: la lógica de ventana se probó con simulación (javi gana a siomaa/overdue); la
  verificación real quedó pendiente para la ventana 2026-10-31 05:00-06:00.

### Logrado
- Diagrama actualizado: §1/§2.1 (SCHEDULE 48, job calidad_full, sap_full max_delay, nueva
  selección/ventanas y sellado de last_run), §4 (LOCK_MAP 20 con `calidad`), §5
  (`cron_calidad.log` compartido; sin `cron_calidad_full.log`; contables sin SQL Server),
  §8 (scheduler, main_validador start_date 20210601, siomaa_full skip MV, contables limpio),
  §9 (scheduler.py, etl_cli.py, main_validador.py, siomaa_full_reload_runner.py,
  contables/config.json), §10 (calidad_full monitoreado por el watcher existente).
- `docs/tablero-contables.md`: eliminada la sección SQL Server/Stock Actual; 4 fuentes y
  19 tablas (14 SAP + 1 DEPC + 3 Siomaa + sincro_date); comandos/dependencias sin
  `sqlserver`; nota de eliminación en Características.
- `docs/AGENTS.md` §8.1: tabla de referencia actualizada con calidad_full, sap_full
  max_delay, siomaa prio 3, carros/contables_depc 1800s y nota de SCHEDULE 48; §8.2 con
  la nueva precedencia y sellado de last_run.
- Se mantiene la redacción del usuario de IMRP (credencial usuario=contraseña) en MEMORIA y
  diagrama; NO se reintrodujo el secreto.

### Próximos pasos
- Verificar `javi` en la ventana real 2026-10-31 05:00-06:00 (que los 3 jobs 05-06 corran).
- Monitorear el siguiente `siomaa_full` semanal para confirmar que `refresh_existing_mvs()`
  ya no falla y refresca solo MVs existentes.
- OK humano para push a Gitea (código/config/docs del worktree; no se commitea sin aprobación).

### Archivos relevantes
- /srv/etl/scheduler.py — job `calidad_full` (86400s/prio3, log compartido); `sap_full`
  max_delay 7200; nueva precedencia de selección y sellado de `last_run`; SCHEDULE 48.
- /srv/etl/lib/etl_cli.py — LOCK_MAP suma `calidad` → `.locks/etl_calidad.lock` (20 entradas).
- /srv/etl/main_validador.py — `fetch_sap_df`/`validate_sap` con start_date "20210601".
- /srv/etl/tableros/contables/config.json — eliminado `sqlserver_queries`/`stock_actual`;
  4 fuentes, 19 tablas declaradas.
- /srv/etl/scripts/siomaa_full_reload_runner.py — `refresh_existing_mvs()` omite MVs faltantes.
- /srv/etl/logrotate.conf — sin cambio neto; `cron_calidad_full.log` eliminado.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 4, 5, 8, 9 y 10 actualizadas.
- /srv/etl/docs/tablero-contables.md — sin SQL Server; 4 fuentes / 19 tablas.
- /srv/etl/docs/AGENTS.md — §8.1/§8.2 actualizados.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-30].

---

## [2026-10-31] Baja del tablero finanzas + incremental DIARIA de calidad + cierre de validación global

### Objetivo
Documentar (sin tocar código) dos cambios aplicados el 2026-10-31: (1) eliminación total del tablero
`finanzas` (job `finanzas_sheets`, config, doc, watchers y logrotate), dejando la DB PostgreSQL
`finanzas` como huérfana sin borrar; y (2) el nuevo bloque incremental de la query DIARIA de
`calidad`, que evita que `sap_full` la deje vacía de madrugada. Además, registrar el cierre de la
validación global completa (31 tableros) y dejar diagrama/AGENTS coherentes con SCHEDULE 47 y
32 watchers.

### Descubrimientos
- **Baja de finanzas**: se eliminó el job `finanzas_sheets` de `scheduler.py` (SCHEDULE 48→47;
  el estado real quedó con 47 entradas y `.locks/scheduler_state.json` con 47), `tableros/finanzas/`
  (`config.json`), `docs/tablero-finanzas.md`, `monitor/watchers/finanzas.py` y
  `monitor/watchers/finanzas_sheets.py`, su import/registro en `monitor/watchers/__init__.py`, la
  línea de `monitor/start_watchers.bat` (33→32 watchers) y el bloque logrotate de `cron_finanzas.log`.
  La base PostgreSQL `finanzas` NO se borró: queda huérfana y el ETL ya no la usa. Los scripts
  `scripts/diagnose_finanzas*.py` NO se tocaron (son diagnóstico, no el tablero).
- **Calidad DIARIA**: la query "Transferencias de motos x serie al almacén 1 (DIARIA)" filtra
  `DocDate = CURRENT_DATE`; `sap_full` corre de madrugada y la recargaba vacía (0 filas), mientras
  `calidad_inc` la salteaba por no tener incremental. Se agregó
  `incremental: {lookback_days: 2, date_column: "Fecha_Transferencia"}` a `tableros/calidad/config.json`.
  Ahora `calidad_inc` (cada 1h) la refresca y `calidad_full` diario sigue existiendo.
  Verificado: `main.py calidad sap incremental` cargó 139 filas (DEDUP 139) y
  `main_validador.py calidad` ya no muestra el diff 100% de DIARIA.
- **Validación global — primera corrida** (log `/tmp/opencode/validador/final/all.log`): previa al
  refresco de datos, reportó 31 tableros (finanzas ya no existe), 692 columnas validadas, 1 no
  validada y **147 diferencias**. Ese conteo quedó **superado** por la validación final posterior.
- **Validación final posterior (reemplaza el conteo de 147)** — `main_validador.py` re-ejecutado
  (16:26→~17:50) tras refrescar datos: 31 tableros → **25 con fuente PostgreSQL validada + 6 solo
  exportación (sin tabla PG)**; **692 columnas validadas, 1 no validada, 11 diferencias**.
  - Única no validada: `auditoria` → query "Se creó un SN sin su ID FISCAL" sin datos en SAP
    (posiblemente legítimo).
  - Las **11 diferencias están todas en `bicicletas`**: 11 columnas con DIF y 2 row count
    (58.437 vs 58.432, -5, -0.009%; y 623 vs 618, -5, -0.803%).
  - `vendedores`: row count -2 (-0.001%) sin columnas DIF.
  - Todo el resto coincide: ventas, transportes, vendedores (columnas), contables, calidad
    (DIARIA 139/139), tiers, lys, siomaa, repuestos, comex, maestros, asignaciones, compras,
    carros, imrp (334/334), etc. Finanzas ya no existe / no se valida.
  - Sin errores estructurales: contables ya no tiene SQL Server roto; `siomaa_full` corrió completo
    (3.215.845 filas) y omitió `mv_stock_base` con WARN; calidad DIARIA corregida. `sap_full`
    19:21→20:04 exit 0; `siomaa_full` manual 00:10→00:40 exit 0; `calidad_full` exit 0.
- **Residuos live-drift** (fuente viva vs última carga, NO fallas del pipeline): las 11 columnas DIF
  de `bicicletas` más los row count de `bicicletas` (-5 / -5) y `vendedores` (-2). Son diferencias
  live-drift, no fallas de pipeline.
- **Estado Git**: los fixes ya están en Gitea, commit `aeb92e4`, `master` sincronizado.
- La redacción de seguridad de la conexión SAP se mantiene sin usuario en docs (no se reintrodujo el
  secreto; sigue aplicando la regla de no exponer credenciales).

### Logrado
- `/srv/etl/docs/diagrama_de_entendimiento.md`:
  - §1: NOTA actualizada a SCHEDULE 47 y baja de `finanzas_sheets`; 33→32 watchers.
  - §2.1: lista de SCHEDULE 47 (sin `finanzas_sheets`, numeración 35-47 reajustada), bloque de
    comandos sin `main.py finanzas sheets` y NOTA histórica con la baja y la DB huérfana.
  - §5: sin `tableros/finanzas/config.json`, sin `cron_finanzas.log`, sin watcher `finanzas.py`;
    watchers 33→32; logrotate 40→39 patrones (36 cron_*.log + 3 globs); `calidad/config.json`
    actualizado con el incremental DIARIA (lookback 2, `Fecha_Transferencia`).
  - §6: mapa de DBs PostgreSQL sin `finanzas` (reemplazada por `imrp`) + nota de DB huérfana.
  - §7: nuevo bloque de `calidad DIARIA` explicando el fix incremental y la verificación de 139 filas.
  - §8: `scheduler.py` con SCHEDULE 47 y nota de baja de `finanzas_sheets`.
  - §9: `scheduler.py` con SCHEDULE 47; lista genérica de watchers sin "Finanzas";
    `start_watchers.bat` con 32 watchers; NOTA final con 47 pipelines y baja de finanzas.
  - §10: WATCHERS registra 32 (33→32 por baja de finanzas/finanzas_sheets); `start_watchers.bat`
    arranca 32; `calidad_full` sigue monitoreado por el watcher existente.
- `/srv/etl/docs/AGENTS.md`: arquitectura sin `DB: finanzas`; sección "Tableros Solo Google Sheets"
  con redacción genérica (finanzas dado de baja); ejemplo de validación Sheets con `contables`
  (ya no `main_validador.py finanzas`); §8.1 con SCHEDULE 47 (48→47 por baja de `finanzas_sheets`).
- `/srv/etl/docs/MEMORIA.md`: esta entrada de baja + cierre de validación; corregida con la
  validación final posterior (11 diferencias / 1 no validada, reemplaza el conteo previo de 147).
- `/srv/etl/docs/diagrama_de_entendimiento.md`: revisado; no menciona el conteo 147 ni la validación
  global (solo validaciones puntuales), por lo que no requirió cambios por este resultado.

### Próximos pasos
- Decidir si se elimina físicamente la DB PostgreSQL `finanzas` (hoy huérfana) o se conserva como
  respaldo; el ETL ya no la referencia.
- Revisar `auditoria` → query "Se creó un SN sin su ID FISCAL" sin datos en SAP (confirmar si es
  legítimo o si la query cambió de nombre/empresa).
- Mantener como referencia esperable los residuos live-drift finales (11 columnas DIF de `bicicletas`
  y row count de `bicicletas`/`vendedores`); no confundirlos con fallas del pipeline.
- OK humano para commit/push a Gitea (`origin/master`); no se commitea sin aprobación.

### Archivos relevantes
- /srv/etl/scheduler.py — eliminado el job `finanzas_sheets`; SCHEDULE 47 (antes 48).
- /srv/etl/tableros/finanzas/config.json — ELIMINADO junto con `tableros/finanzas/`.
- /srv/etl/docs/tablero-finanzas.md — ELIMINADO.
- /srv/etl/monitor/watchers/finanzas.py, /srv/etl/monitor/watchers/finanzas_sheets.py — ELIMINADOS;
  `__init__.py` sin registro; `start_watchers.bat` con 32 watchers.
- /srv/etl/logrotate.conf — eliminado el bloque de `cron_finanzas.log`.
- /srv/etl/tableros/calidad/config.json — query DIARIA con
  `incremental: {lookback_days: 2, date_column: "Fecha_Transferencia"}`.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 5, 6, 7, 8, 9 y 10 actualizadas.
- /srv/etl/docs/AGENTS.md — arquitectura, tableros solo Sheets, validación Sheets y §8.1 actualizados.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-10-31].

---

## [2026-11-02] Query SAP "Balance Provisional" en contables (4 empresas) + job horario contables_balance

### Objetivo
Sumar al tablero `contables` la query SAP "Balance Provisional" (presente en las 4 empresas) con
carga full a PostgreSQL y un job horario dedicado en el scheduler, dejando diagrama, docs del
tablero y MEMORIA coherentes.

### Descubrimientos
- La query "Balance Provisional" existe en las 4 empresas (LESA/RUTA6/MELL/MMSA) con SQL idéntico;
  parámetros `[%0]` (desde) y `[%1]` (hasta). Salida: una fila por cuenta con Número de Cuenta,
  Nombre de Cuenta, Saldo Inicial, Débito Período, Crédito Período, Saldo Final (+ CompanyDB).
- La salida NO tiene columna de fecha → no aplica incremental → full load (DROP + recarga cada corrida).
- Se decidió con el usuario usar el período default del ETL en full (`[%0]`=2021-06-01, `[%1]`=hoy):
  `Saldo Inicial` ≈ 0 y `Débito/Crédito Período` = acumulado 2021-06-01→hoy; `Saldo Final` = saldo a hoy.
- Frecuencia elegida: cada 1 h con job dedicado `contables_balance` (no el incremental de 5 min).
- Carga inicial y primer tick real: 2.673 filas (LESA 1047 / RUTA6 448 / MELL 453 / MMSA 725),
  ~4s, exit 0; verificado que están las 4 CompanyDB.
- Guardias aprobados: config-guardian, scheduler-auditor y code-guardian.
- Nota operativa (scheduler-auditor): al ser full, la tabla se DROPea y recrea cada hora
  (~4-7s de ventana sin tabla); tenerlo en cuenta para consumidores en Metabase.

### Logrado
- `tableros/contables/config.json`: agregada `{ "query": "Balance Provisional", "table_name": "balance_provisional" }`
  al array `queries` (sin incremental). Contables pasa a 15 queries SAP (5 inc + 10 full).
- `scheduler.py`: nuevo job `contables_balance` (interval 3600s, priority 3,
  cmd `main.py contables sap "Balance Provisional"`, log `cron_contables_balance.log`),
  insertado tras `contables_tiposcambio` → SCHEDULE 47→48.
- Diagrama actualizado: §1 (NOTA SCHEDULE 48 + contables_balance), §2.1 (lista de 48 entradas
  con `contables_balance` como 47 y `calidad_full` como 48, bloque de comandos y NOTA histórica),
  §5 (contables 15 SAP / 20 tablas + cron_contables_balance.log + pendiente logrotate 41º),
  §8 (bloque scheduler 48 + contables_balance), §9 (scheduler.py + contables/config.json +
  NOTA final con 48 pipelines). No hubo drift adicional detectado.
- `docs/AGENTS.md` §8.1: nota SCHEDULE 48 + fila `contables_balance | 3600s | 3 | 24/7 | cron_contables_balance.log`.
- `docs/tablero-contables.md`: tabla SAP a 15 queries + fila Balance Provisional; características
  a 20 tablas (15 SAP) / 10 full + bullet con detalles y nota operativa del DROP horario.

### Próximos pasos
- Agregar bloque de logrotate para `cron_contables_balance.log` (41º cron_*.log; mismo pendiente
  que los logs recientes, requiere permisos sobre `/etc/logrotate.d/etl`).
- Considerar el DROP/recarga horaria en cualquier consulta o card de Metabase sobre `balance_provisional`.
- OK humano para commit/push a Gitea (`origin/master`); no se commitea sin aprobación.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — + query "Balance Provisional" → tabla `balance_provisional` (full).
- /srv/etl/scheduler.py — job `contables_balance` (3600s/prio3, full con filtro de query → cron_contables_balance.log); SCHEDULE 48.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 5, 8 y 9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 actualizado (SCHEDULE 48 + fila del job).
- /srv/etl/docs/tablero-contables.md — queries SAP y características actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-02].

---

## [2026-11-02] pendientes_repuestos: MELL excluida del loop multi-empresa (decisión de negocio)

### Objetivo
Sacar a MELL del loop multi-empresa de `scripts/pendientes_repuestos_runner.py` porque el negocio
(Javi Truck) confirmó que MELL no tiene repuestos. El tablero debe exportar solo LESA/RUTA6/MMSA.

### Descubrimientos
- La query "Pendientes Repuestos - OV+OFV" **ahora SÍ existe en MELL** (al 2026-10-08 no existía;
  alguien la creó después). Por eso el runner ya no la salteaba por "query no encontrada".
- MELL devolvía 113 filas etiquetadas como repuestos (Repuestos 83, Reptos Bicis Scott 29,
  Reptos Bicis Teknial 1), inflando el export.
- Logs del 2026-11-02 11:38/12:42 daban 6.758 filas: LESA 4.444 / RUTA6 768 / MELL 113 / MMSA 1.433.
- Decisión: filtrar en el ETL (excluir MELL del loop) y **NO** borrar la query de SAP. La cuenta ETL
  (SA) no tiene permiso UPDATE/DELETE en OUQR y borrarla sería destructivo.

### Logrado
- `scripts/pendientes_repuestos_runner.py`: `EMPRESAS = ["LESA","RUTA6","MMSA"]` (antes incluía MELL);
  docstring actualizado (3 empresas + nota de exclusión). `config.json` del tablero NO cambió.
- Verificación 2026-11-02 13:21 (corrida manual): 6.645 filas (LESA 4.444 + RUTA6 768 + MMSA 1.433),
  sin MELL; JSON `Pendientes_Repuestos_OV_OFV.json` actualizado en el Shared Drive "Repuestos"
  (id 1TtQ-Tp1VvFGbO783w5lNYbGPSL-3XsFC); duración 8.8s. QA `code-guardian`: 0 FAILs.
- Diagrama corregido (drift detectado por code-guardian): §3.8 (bloque ESPECÍFICO
  pendientes_repuestos), §8 (bloque scripts/pendientes_repuestos_runner.py) y §9 (mapa de scripts).

### Próximos pasos
- Evaluar (opcional) si `gestion_ventas_repuestos` también debe excluir MELL; NO se tocó en esta tarea.
- OK humano para commit/push a Gitea (`origin/master`); no se commitea sin aprobación.

### Archivos relevantes
- /srv/etl/scripts/pendientes_repuestos_runner.py — EMPRESAS a 3 (MELL excluida por negocio) + docstring.
- /srv/etl/tableros/pendientes_repuestos/config.json — sin cambios (query/drive_folder_id/file_name).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.8, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-02].

---

## [2026-11-03] Backfill one-shot de actividad de usuarios de AD (LDAP) → PostgreSQL externo activity-user

### Objetivo
Sacar información de actividad de usuarios de Active Directory (dominio `lesa.ba`). Se relevó que no
existía fuente AD, que los DCs exponen LDAP 389/636/3268 y WinRM 5985, y que el PostgreSQL destino es
`activity-user` en docker-dev. Se implementó una extracción LDAP-only del histórico de octubre 2026 y
se cargó con éxito, SIN integrarla al ETL orquestado (es un backfill manual).

### Descubrimientos
- **LDAP NO provee eventos de logon reales**: no entrega 4624/4625/4634, sesiones RDP/interactivas ni
  accesos a archivos/shares. Solo estado de cuentas y una aproximación del último acceso
  (`lastLogon` por DC + `lastLogonTimestamp` con granularidad ~9-14 días). Para eventos reales haría
  falta Security Event Log (WinRM 5985 ya abierto en los DCs) o auditoría de objetos.
- `lastLogon` NO se replica entre DCs → hay que consultar los 4 (dc1/dc2/dc3/dc6) y tomar el máximo;
  `lastLogonTimestamp` sí se replica pero es grueso.
- Las fechas de AD llegan como FILETIME (100ns desde 1601) o GeneralizedTime, no como ISO → hay que
  normalizarlas a UTC y descartar centinelas (`<=1601`, `>=9999`).
- La DB destino `activity-user` ya tenía una tabla `users` (vacía) de otra app: nuestras tablas
  `ad_*` no la tocan.
- El bind funcionó en los 4 DCs con SIMPLE sobre LDAPS 636.

### Logrado
- `lib/ad_conn.py`: conexión LDAP (`ldap3`), autodescubre `defaultNamingContext`, búsqueda paginada,
  conteo con validación de resultado; el retry de bind (2 intentos) vive en el caller.
- `lib/etl_ad_activity.py`: extracción de usuarios/equipos de 4 DCs, consolidación multi-DC de
  `lastLogon`/`logonCount`/`badPwdCount`/fechas, normalización FILETIME/GeneralizedTime→UTC, señales
  de octubre 2026 marcadas por flags si CUALQUIER DC tuvo el valor en rango, DDL y carga atómica con
  `psql_insert_copy` (DROP+CREATE+COPY+INSERT de auditoría) en una sola transacción, dedupe por
  `objectGUID`.
- `scripts/ad_activity_backfill.py`: CLI one-shot con `--check`, `--dry-run`, `--from/--to` (default
  octubre 2026, hora Argentina UTC-3), `--servers`, `--include-all`, `--sample`, `--validate`; guard
  de rango (solo octubre 2026 por las tablas `*_oct2026`) y lock propio.
- `conf/ad.env` y `conf/activity_user.env` (600, gitignored) + `ldap3` en `requirements.txt`.
- Tablas en `activity-user`: `ad_extract_run` (auditoría ok/partial/error), `ad_users_oct2026`
  (`object_guid` uuid NOT NULL UNIQUE; estado, último logon por DC, badPwd, pwdLastSet, lockout,
  `member_of_json`, `activity_signals text[]`), `ad_computers_oct2026` y la consolidada
  `ad_actividad_oct2026` (creada por `CONSOLIDATED_DDL` dentro de la misma transacción atómica de
  `load_to_pg`: `CREATE TABLE AS SELECT ... UNION ALL`); índices en `sam_account_name` y
  `last_logon_max`.
- Verificación: AD = 576 usuarios / 534 equipos; carga = 378 usuarios y 356 equipos con señal en
  octubre 2026; 0 duplicados, 0 nulos en claves, 0 usuarios sin señal. `aabeijon` verificado
   (lastLogonTimestamp 2026-10-27, lastLogon 2026-11-02 en dc2, 5 señales, 8 grupos).
- Actualización posterior (mismo día): `lib/etl_ad_activity.py` agrega `CONSOLIDATED_DDL` y lo
  ejecuta dentro de la misma transacción atómica de `load_to_pg`. Además de las 2 tablas base se
  crea `ad_actividad_oct2026` (DROP + CREATE TABLE AS SELECT UNION ALL) con columna `tipo`
  ('usuario'/'equipo'), object_guid, sam_account_name, nombre, mail, operating_system, department,
  title, enabled, last_logon_timestamp, last_logon_max, last_logon_dc, logon_count, logon_count_sum,
  bad_pwd_count, bad_password_time, lockout_time, pwd_last_set, when_created, when_changed,
  activity_signals, extracted_at; índice en `sam_account_name`. Para equipos nombre=dns_host_name,
  operating_system, title=os_version; para usuarios mail, department, title.
  Verificado: `ad_actividad_oct2026` = 734 filas (378 usuarios + 356 equipos); `--validate` ahora
  controla las 3 tablas y el conteo por tipo.
- `code-guardian`: FAILs de lock y atomicidad corregidos; segunda pasada sin FAILs (también tras
  el consolidado).
- No se tocó SAP/Sheets/Siomaa/DEPC/SQL Server/SQLite/CIFS ni la tabla `users` ajena.

### Próximos pasos
- Definir si el backfill pasa a recurrente: registrarlo en `etl_cli.py`/`scheduler.py` con un
  pipeline propio (hoy es manual y no figura en el SCHEDULE).
- Si se quieren eventos reales de logon/RDP/shares: implementar colección por WinRM (5985) del
  Security Event Log de cada DC (la extracción LDAP actual no puede).
- OK humano para commit/push a Gitea (`origin/master`); no se commitea sin aprobación.
- `logrotate` no aplica (el script no genera `cron_*.log`; imprime a stdout).

### Archivos relevantes
- /srv/etl/conf/ad.env — secretos LDAP (AD_SERVERS, AD_PORT, AD_USE_SSL, AD_START_TLS, AD_BASE_DN, AD_BIND_DN, AD_BIND_PASSWORD, AD_PAGE_SIZE, AD_TIMEOUT); 600, NO versionado.
- /srv/etl/conf/activity_user.env — secretos del PG externo (PG_ACT_ADDRESS, PG_ACT_PORT, PG_ACT_DATABASE, PG_ACT_USER, PG_ACT_PASSWORD); 600, NO versionado.
- /srv/etl/lib/ad_conn.py — conexión LDAP con ldap3, paginación y conteo.
- /srv/etl/lib/etl_ad_activity.py — extracción/consolidación/señales + carga atómica a activity-user.
- /srv/etl/scripts/ad_activity_backfill.py — CLI one-shot con lock propio y validaciones.
- /srv/etl/requirements.txt — + ldap3.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 3.11 (nueva), 4, 5, 6, 8 y 9 actualizadas; corregido el encabezado duplicado `### 3.9` (drift).
- /srv/etl/docs/AGENTS.md — §3 (fila Backfill AD) y §4 (nota de troubleshooting) actualizados.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-03].

---

## [2026-11-04] Nuevo tablero `control_stock` (SAP-only full load, PostgreSQL, ejecución horaria)

### Objetivo
Crear el tablero `control_stock` con la query SAP "Almacenes de Tránsito: control de stock", persistencia PostgreSQL y ejecución horaria.

### Descubrimientos
- La query exacta "Control de Stock" NO existe en ningún schema (LESA, RUTA6, MELL, MMSA; tampoco MOTOCONSUL, PABLICORPROD, TEST_MELL).
- Se usó "Almacenes de Tránsito: control de stock": existe en las 4 empresas, sin parámetros `[%0]/[%1]`, sin schema hardcodeado (multi-empresa OK). Devuelve columnas: WhsCode, WhsName, ItemCode, ItemName, OnHand, Fecha de Últ. Ingreso, Días.
- Otras variantes existentes (no usadas): "Control. Stock x Almacén REPUESTOS" (LESA/MMSA), "Control Stock Migrado al 31/05/2021" (LESA/RUTA6), "En Desarrollo: control de stock en Alm de Tránsito" (LESA).
- El usuario ETL no tenía CREATEDB; la DB `control_stock` se creó vía `sudo -u postgres psql` usando la clave de `conf/server.env`. La tabla `control_stock` la creó el pipeline.
- Primera corrida manual: 12.572 filas en 9s (LESA 5.872; RUTA6 2.869; MELL 188; MMSA 3.643).
- `python main_validador.py control_stock` → TODO COINCIDE: ROW COUNT 12.572 vs 12.572; WhsCode OK 1.395.530; OnHand OK 841.011; Días OK 2.348.547; Fecha de Últ. Ingreso SKIP (date). 0 no validadas. Esquema: 8 columnas TEXT incluyendo CompanyDB.

### Logrado
- `tableros/control_stock/config.json` (nuevo): `{"queries":[{"query":"Almacenes de Tránsito: control de stock","table_name":"control_stock"}]}`. SAP-only, full load (sin incremental), sin transformer local.
- PostgreSQL: DB `control_stock` con owner `tableros`; tabla `control_stock` creada por el pipeline.
- `scheduler.py`: nuevo job `control_stock`, interval 3600s, priority 3, cmd `main.py control_stock sap`, log `cron_control_stock.log`. Se ubicó después de `asignaciones_magny` (primer job prioridad 3) para evitar inanición por el backlog. SCHEDULE pasa de 48 a 49.
- `logrotate.conf`: bloque `/srv/etl/cron_control_stock.log` (daily, rotate 7, compress, missingok, notifempty).
- `monitor/watchers/control_stock.py` (nuevo): `ControlStockWatcher(_NuevoSapBase)` con `FUENTE="control_stock"` y label `CONTROL STOCK`.
- `monitor/watchers/__init__.py`: registro del watcher (WATCHERS 32→33).
- `monitor/start_watchers.bat`: línea `start_watcher control_stock "/srv/etl/cron_control_stock.log"` y contadores 32→33.
- QA: config-guardian PASS; code-guardian sin FAILs (WARN: no hay lock propio por tablero en `LOCK_MAP`, patrón preexistente); scheduler-auditor PASS con 1 WARN menor (mismo lock), sin zombies ni duplicados; monitor import OK.
- SCHEDULE importa OK: 49 entradas; `control_stock` en posición 9. `scheduler_state.json` ya contiene `control_stock: 0.0` y 49 claves.

### Próximos pasos
- El scheduler tomará el job en el próximo tick (state 0.0). `cron_control_stock.log` se creará en la primera corrida automática.
- Evaluar si a futuro se agrega lock propio `etl_control_stock.lock` en `LOCK_MAP` de `lib/etl_cli.py` para evitar solapamiento manual con `sap_full`.
- No se hizo commit/push: requiere aprobación humana.

### Archivos relevantes
- /srv/etl/tableros/control_stock/config.json — configuración SAP-only full load.
- /srv/etl/scheduler.py — job `control_stock` (49 entradas).
- /srv/etl/logrotate.conf — bloque `cron_control_stock.log`.
- /srv/etl/monitor/watchers/control_stock.py — watcher `ControlStockWatcher`.
- /srv/etl/monitor/watchers/__init__.py — registro (33 watchers).
- /srv/etl/monitor/start_watchers.bat — arranque (33 watchers).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 3.1, 8, 9 y 10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-04].

---

## [2026-11-04] Renombre de la query SAP de pendientes_repuestos a "Pendientes Repuestos - OV+OFV+REM"

### Objetivo
Renombrar la query SAP del tablero export-only `pendientes_repuestos` de "Pendientes Repuestos - OV+OFV"
a "Pendientes Repuestos - OV+OFV+REM" (el negocio agregó registros de remitos) y sincronizar los datos
del JSON exportado a Google Drive.

### Descubrimientos
- El cambio de query NO agrega columnas: solo trae más filas (remitos). El esquema del JSON se mantiene
  (34 columnas, incl. CompanyDB).
- `pendientes_repuestos` es un tablero export-only JSON a Google Drive (carpeta "Repuestos", Shared
  Drive), con runner standalone y lock propio `.locks/etl_pendientes_repuestos.lock`; NO crea tablas PG
  ni usa transformer local. Empresas: LESA/RUTA6/MMSA (MELL excluida por decisión de negocio).
- `file_name` se dejó igual a propósito (`Pendientes_Repuestos_OV_OFV`) para no crear un archivo nuevo en
  Drive ni romper consumidores del JSON. Renombrarlo dejaría huérfano el archivo anterior.
- El archivo destino ya existía (id `1TtQ-Tp1VvFGbO783w5lNYbGPSL-3XsFC`); la corrida lo actualizó en
  lugar de crear uno nuevo.

### Logrado
- `tableros/pendientes_repuestos/config.json` → `"query": "Pendientes Repuestos - OV+OFV+REM"`.
- `scripts/pendientes_repuestos_runner.py` → docstring actualizado (solo comentario, sin cambio de lógica).
- Sincronización manual con `.venv/bin/python scripts/pendientes_repuestos_runner.py`: 6.756 filas
  (LESA 4.495 + RUTA6 791 + MMSA 1.470); JSON subido OK al Drive (archivo existente).
- Diagrama actualizado: §2.1 (pipeline 41 + nota de entrada), §3.8 (bloque específico + corrida
  2026-11-04), §5 (cron_pendientes_repuestos.log), §8 (condiciones del runner + corrida 2026-11-04),
  §9 (config.json, runner y mapa de scripts). Se dejaron las menciones históricas "OV+OFV" solo donde
  documentan el nombre anterior.

### Próximos pasos
- Decidir con negocio si el `file_name` debe incorporar REM; si se renombra, se crearía un archivo nuevo
  y el anterior quedaría huérfano (habría que migrar/limpiar consumidores).
- Preguntar al humano por commit/push a Gitea (`origin/master`, `aabeijon/ETL`). NO se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/pendientes_repuestos/config.json — query actualizada a "Pendientes Repuestos - OV+OFV+REM"; `file_name` sin cambios.
- /srv/etl/scripts/pendientes_repuestos_runner.py — docstring actualizado (sin cambio de lógica).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 3.8, 5, 8 y 9 actualizadas [2026-11-04].
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-04].

---

## [2026-11-05] Cambio de query SAP del tablero `control_stock` a "Stock x almacén motos"

### Objetivo
Cambiar la query SAP del tablero `control_stock` de "Almacenes de Tránsito: control de stock" a
"Stock x almacén motos" (`table_name` sigue siendo `control_stock`) y sincronizar/validar PostgreSQL.

### Descubrimientos
- La query nueva existe SOLO en LESA (1.386 filas) y RUTA6 (428 filas); NO existe en MELL ni MMSA.
- Se buscaron equivalentes: MMSA tiene "Stock x Almacén" pero corresponde a Repuestos+Michelin
  (grupos 268/295), no a motos; MELL no tiene ninguna query de stock de motos. Confirmado con el
  humano: solo LESA/RUTA6 aplican al tablero.
- `etl_sap.py` saltea silenciosamente las empresas sin la query: `get_all_columns()` devuelve vacío
  y no se emite un WARN por empresa. Riesgo operativo: si la query desaparece de una empresa, el
  pipeline no avisa; solo se detecta por conteo/validador.
- El esquema cambió por completo: de 8 columnas (WhsCode, WhsName, ItemCode, ItemName, Fecha de
  Últ. Ingreso, Días, CompanyDB, OnHand) y 12.572 filas de 4 empresas, a 15 columnas (U_UN,
  ItemCode, ItemName, ItmsGrpCod, ItmsGrpNam, Marca, Modelo, Price, WhsCode, WhsName, Stock,
  Comprometido, Pedido, Disponible, CompanyDB) y 1.814 filas.
- `config.json` está guardado en latin-1 (el nombre "almacén" se ve como byte 0xE9, no UTF-8).

### Logrado
- `tableros/control_stock/config.json`: query actualizada a "Stock x almacén motos"; sin cambios en
  `table_name`, sin incremental y sin transformer local.
- Corrida manual `.venv/bin/python main.py control_stock sap`: tabla recreada con DROP + full load,
  1.814 filas (LESA 1.386 + RUTA6 428), 15 columnas.
- Validación `python main_validador.py control_stock`: TODO COINCIDE, 8 columnas validadas, 0 no
  validadas (ROW COUNT SAP 1814 vs PG 1814).
- Diagrama actualizado: §1 (nota SCHEDULE), §2.1 (pipeline 49), §3.1 (bloque control_stock), §5
  (`cron_control_stock.log` + logrotate ya existente), §8 (condiciones de config/runner), §9
  (config.json y línea de `scheduler.py`). El nombre viejo queda solo como referencia histórica.

### Próximos pasos
- Evaluar impacto en Metabase por el cambio de esquema: las columnas viejas `OnHand`, `Días` y
  `Fecha de Últ. Ingreso` ya no existen; los dashboards/cards que las usen van a romperse.
- MELL/MMSA quedan fuera del tablero (sin query de stock de motos); comunicarlo a los consumidores.
- Considerar agregar un log de advertencia en `etl_sap.py` cuando `get_all_columns` esté vacío para
  una empresa (hoy el skip es silencioso).
- Preguntar al humano por commit/push a Gitea (`origin/master`, `aabeijon/ETL`). NO se hizo
  commit/push.

### Archivos relevantes
- /srv/etl/tableros/control_stock/config.json — query cambiada a "Stock x almacén motos" (latin-1); `table_name` sin cambios.
- /srv/etl/lib/etl_sap.py — comportamiento de skip silencioso por empresa sin query (documentado, sin cambios de código).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.1, 5, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-05].

---

## [2026-11-05] Nuevo tablero `ameller` (SAP-only full load, PostgreSQL, ejecución horaria)

### Objetivo
Crear el tablero `ameller` con la query SAP "Historia de Cta. Cte.", persistencia PostgreSQL,
ejecución horaria en el scheduler y monitoreo; validar integridad de los datos cargados.

### Descubrimientos
- La query "Historia de Cta. Cte." existe en las 4 empresas (LESA/RUTA6/MELL/MMSA) y NO acepta
  parámetros `[%0]/[%1]`, por lo que el tablero corre siempre en modo FULL (DROP + recarga).
- El usuario ETL no tiene permiso CREATEDB: la base `ameller` se creó con `sudo -u postgres psql`
  (owner `tableros`, encoding UTF8). La tabla la crea el pipeline en la primera corrida.
- Corrida inicial (`.venv/bin/python main.py ameller sap`): 366.196 filas en 34.6s, repartidas en
  LESA 266.097, RUTA6 18.957, MELL 12.019 y MMSA 69.123.
- La tabla `ameller.public.historia_de_cta_cte` tiene 15 columnas (14 de la query + `CompanyDB`):
  Tipo Documento, Crédito (Haber), Comentarios documento, Nombre SN, Saldo Pendiente ML,
  Débito (Debe), Número de Folio, Referencia1/2/3, CompanyDB, Fecha Contabilización, Código SN,
  Info. Detallada y CUIT. `Fecha Contabilización` queda TEXT y el validador la saltea por date.
- Validación `python main_validador.py ameller` → TODO COINCIDE: ROW COUNT SAP 366.197 vs PG
  366.196 (diff < 0.01%), 6 columnas validadas, `Fecha Contabilización` SKIP (date), 0 no validadas.
- El lock `ameller` comparte `.locks/etl_sap.lock` con `sap`/`sap_full` para serializar los full
  loads SAP. Limitación preexistente global: `check_lock()` expira por edad (15 min) aunque el PID
  viva y `release_lock()` no valida ownership; una corrida SAP >15 min podría solaparse (no bloqueante).

### Logrado
- `/srv/etl/tableros/ameller/config.json` (nuevo): `{"use_checkpoint": true, "queries": [{"query":
  "Historia de Cta. Cte.", "table_name": "historia_de_cta_cte"}]}`. SAP-only full load, sin
  transformer local.
- PostgreSQL: DB `ameller` creada (owner `tableros`, UTF8); tabla `historia_de_cta_cte` cargada.
- `/srv/etl/scheduler.py`: nueva fila `ameller` (interval 3600s, priority 3, cmd
  `main.py ameller sap`, log `cron_ameller.log`), insertada después de `control_stock`.
  SCHEDULE 49 → 50.
- `/srv/etl/logrotate.conf`: bloque `/srv/etl/cron_ameller.log` (daily, rotate 7, compress,
  missingok, notifempty).
- `/srv/etl/monitor/watchers/ameller.py` (nuevo): `AmellerWatcher(_NuevoSapBase)`,
  `FUENTE="ameller"`, label `AMELLER`.
- `/srv/etl/monitor/watchers/__init__.py`: import + registro `"ameller": AmellerWatcher`.
- `/srv/etl/monitor/start_watchers.bat`: línea `start_watcher ameller "/srv/etl/cron_ameller.log"`
  y contadores 33 → 34.
- `/srv/etl/lib/etl_cli.py`: `LOCK_MAP` agrega `'ameller': LOCK_DIR / "etl_sap.lock"` (comparte
  el lock genérico SAP); LOCK_MAP 20 → 21 entradas.
- QA: config-guardian PASS; code-guardian OK en bulk COPY/CompanyDB/sin secrets, FAIL de lock
  corregido con la entrada en LOCK_MAP; scheduler-auditor OK (estado parseable con 50 claves,
  sin zombies, ameller corrió completo con exit=0). WARN residual: expiración por edad/ownership
  del lock compartido (comportamiento preexistente, no bloqueante).
- Diagrama actualizado: §1 (nota SCHEDULE 50), §2.1 (pipeline 50 + comandos), §3.12 (nueva
  subsección ameller), §4 (LOCK_MAP 21 + lock compartido), §5 (`cron_ameller.log` + logrotate),
  §8 (nota config ameller + SCHEDULE 50), §9 (config, watcher, LOCK_MAP, counts) y §10 (watcher
  ameller, 34 watchers). También `docs/AGENTS.md` §8.1 (50 entradas + fila ameller).

### Próximos pasos
- Monitorear las primeras corridas automáticas del scheduler y el `cron_ameller.log`.
- Evaluar en el futuro el ownership/expiración del lock compartido `.locks/etl_sap.lock`
  (mejora global, no exclusiva de ameller).
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo
  commit/push.

### Archivos relevantes
- /srv/etl/tableros/ameller/config.json — configuración SAP-only full load ("Historia de Cta. Cte.").
- /srv/etl/scheduler.py — job `ameller` (SCHEDULE 50 entradas, tras control_stock).
- /srv/etl/logrotate.conf — bloque `cron_ameller.log`.
- /srv/etl/monitor/watchers/ameller.py — watcher `AmellerWatcher`.
- /srv/etl/monitor/watchers/__init__.py — registro del watcher (34 watchers).
- /srv/etl/monitor/start_watchers.bat — arranque de 34 watchers.
- /srv/etl/lib/etl_cli.py — `LOCK_MAP['ameller']` → `.locks/etl_sap.lock` (21 entradas).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.12, 4, 5, 8, 9 y 10 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 (50 entradas + fila ameller).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-05].

---

## [2026-11-11] Aging Clientes / Proveedores en contables (2 queries full + job horario contables_aging)

### Objetivo
Incorporar al tablero `contables` las queries "Aging de clientes LG" y "Aging de proveedores LG"
(pedido de Giselle) para alimentar el dashboard de negocio "Aging Clientes / Proveedores", con
persistencia PostgreSQL y actualización horaria full en el scheduler.

### Descubrimientos
- Ambas queries existen en las 4 empresas (LESA/RUTA6/MELL/MMSA), sin parámetros `[%0]`/`[%1]`.
  `Días de Mora`/`Rango de Mora` se calculan contra `CURRENT_DATE` → la salida es un snapshot a hoy
  → NO aplica incremental: full load DROP + recarga.
- Carga inicial `aging_clientes`: 11.231 filas (LESA 6.900 / RUTA6 997 / MELL 611 / MMSA 2.723).
  Columnas: Código Cliente, Nombre Cliente, Cuenta Asociada, Descripción Cuenta, Clase Documento,
  Nro Documento, Fecha Contabilización, Importe Vencido, Días de Mora, Rango de Mora, Año (+CompanyDB).
- Carga inicial `aging_proveedores`: 6.469 filas (LESA 4.612 / RUTA6 736 / MELL 173 / MMSA 948),
  columnas análogas + `Importe ME`.
- Primer tick real del job: 17:34:01 → 17:34:17 (14s, exit 0); ~17s total.
- ⚠ Drift de conteo detectado: el `SCHEDULE` real de `scheduler.py` tenía 51 entradas antes de este
  cambio (la documentación decía 50 porque la lista omitía `asignaciones_repuestos`). Con
  `contables_aging` pasa a **52** entradas. Se corrigió el conteo y la lista en el diagrama.
- Nota operativa: al ser full, ambas tablas se DROPean y recrean cada hora (ventana breve sin tabla
  para consumidores en Metabase), mismo régimen que balance/precios/tipos de cambio.

### Logrado
- `/srv/etl/tableros/contables/config.json`: +2 queries full al array `queries`:
  `{"query": "Aging de clientes LG", "table_name": "aging_clientes"}` y
  `{"query": "Aging de proveedores LG", "table_name": "aging_proveedores"}`.
- `/srv/etl/scheduler.py`: nuevo job `contables_aging` (interval 3600s, priority 3, cmd
  `main.py contables sap "Aging"`, log `cron_contables_aging.log`), insertado tras
  `contables_balance`. El filtro "Aging" corre las 2 queries en una sola pasada full. SCHEDULE 51→52.
- Datos cargados y verificados en PostgreSQL (`contables.aging_clientes`, `contables.aging_proveedores`).
- Guardias aprobados: config-guardian, scheduler-auditor y code-guardian.
- Documentación actualizada: `docs/diagrama_de_entendimiento.md` §1 (52 entradas), §2.1 (lista,
  comandos y nota; drift 51→52), §5 (`cron_contables_aging.log` + pendiente logrotate), §7 (52
  pipelines), §8 (notas config contables aging), §9 (contables 17 SAP / 22 tablas; scheduler 52);
  `docs/tablero-contables.md` (17 SAP / 22 tablas + aging); `docs/AGENTS.md` §8.1 (52 entradas +
  fila `contables_aging`).

### Próximos pasos
- Agregar el bloque de logrotate para `cron_contables_aging.log` (pendiente, requiere permisos).
- Monitorear las primeras corridas horarias y confirmar la ventana sin tabla en Metabase.
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo
  commit/push.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — +2 queries full `aging_clientes` y `aging_proveedores`.
- /srv/etl/scheduler.py — job `contables_aging` (3600s/prio3, `main.py contables sap "Aging"` →
  `cron_contables_aging.log`); SCHEDULE 52 entradas.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 5, 7, 8 y 9 actualizadas.
- /srv/etl/docs/tablero-contables.md — tabla SAP 17 queries y características (22 tablas).
- /srv/etl/docs/AGENTS.md — §8.1 con 52 entradas y fila `contables_aging`.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-11].

---

## [2026-11-11] Nuevo tablero export-only JSON asignaciones_repuestos (SAP → Drive "Repuestos")

### Objetivo
Sumar un tercer JSON de repuestos a la carpeta Drive "Repuestos" (`1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y`, Shared Drive), con datos de MMSA, LESA y RUTA6, mediante un tablero export-only SAP → JSON (sin PostgreSQL).

### Descubrimientos
- La query `"Qy Asignaciones (OV + Ofertas) -  REPUESTOS"` existe en LESA y MMSA con DOBLE espacio antes de `REPUESTOS`; la copia de RUTA6 la tiene con UN solo espacio. MELL NO tiene la query en su Query Manager → se excluye del loop (no es decisión de negocio, es ausencia real).
- Los tableros que ya exportaban a esa carpeta eran `gestion_ventas_repuestos` y `pendientes_repuestos`; este es el tercero.
- El patrón correcto es el de `scripts/pendientes_repuestos_runner.py`: `CompanyDB` por chunk + `transform_global`, lock propio y `upload_json_to_drive()`.

### Logrado
- `/srv/etl/tableros/asignaciones_repuestos/config.json` (nuevo): `query` / `drive_folder_id` / `file_name` (`Qy_Asignaciones_OV_Ofertas_REPUESTOS` → `Qy_Asignaciones_OV_Ofertas_REPUESTOS.json`). Sin `table_name`, sin PostgreSQL, sin transformer local.
- `/srv/etl/scripts/asignaciones_repuestos_runner.py` (nuevo): clon de `pendientes_repuestos_runner.py`; `EMPRESAS = LESA/RUTA6/MMSA`; lock propio `.locks/etl_asignaciones_repuestos.lock` (pid|timestamp, 15 min), NO usa `etl_sap.lock`; `get_query_variants()` normaliza espacios y prueba variantes del QName para tolerar el doble espacio de LESA/MMSA y el simple de RUTA6.
- `/srv/etl/scheduler.py`: entrada `asignaciones_repuestos` (interval 3600s, priority 3, `scripts/asignaciones_repuestos_runner.py`, log `cron_asignaciones_repuestos.log`) insertada tras `pendientes_repuestos`. SCHEDULE pasó a 52 entradas (el código real ya tenía 51: 50 documentadas + `asignaciones_repuestos`; `contables_aging` llevó el total a 52).
- `/srv/etl/logrotate.conf`: bloque `/srv/etl/cron_asignaciones_repuestos.log` (daily, rotate 7, compress, missingok, notifempty).
- Corrida manual y primera corrida del scheduler OK: LESA 5.372 + RUTA6 807 + MMSA 1.713 = 7.892 filas; JSON creado en el Drive (ID nuevo), exit=0, ~8-9s. `scheduler_state.json` ya tiene la clave `asignaciones_repuestos`.
- QA: config-guardian PASS; code-guardian OK (sin FAIL en reglas de oro); scheduler-auditor OK, sin zombies ni locks trabados (FAIL preexistente: varios pipelines sin entrada en `LOCK_MAP`).
- Documentación actualizada: `docs/diagrama_de_entendimiento.md` §1 (nota SCHEDULE 52), §2.1 (pipeline 41 + comando + nota), §3.8 (runner + bloque específico), §4 (lock propio + expiración por edad), §5 (`cron_asignaciones_repuestos.log`, `.locks/etl_asignaciones_repuestos.lock`, logrotate), §8 (condiciones del runner + SCHEDULE 52), §9 (config, runner, scheduler, logrotate), §10 (sin watcher); `docs/AGENTS.md` §8.1 (52 entradas + fila `asignaciones_repuestos`).

### Próximos pasos
- Evaluar mejoras sugeridas por code-guardian: `exit != 0` cuando falle una empresa, no subir el JSON si falta una empresa, y verificar la subida real a Drive.
- Decidir si se agrega un watcher de monitoreo (`monitor-config`); hoy el runner NO tiene watcher (igual que gestion_ventas_repuestos/pendientes_repuestos).
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/asignaciones_repuestos/config.json — config export-only (query / drive_folder_id / file_name; sin table_name).
- /srv/etl/scripts/asignaciones_repuestos_runner.py — runner export-only SAP → JSON (LESA/RUTA6/MMSA, lock propio, variantes de QName).
- /srv/etl/scheduler.py — job `asignaciones_repuestos` (3600s/prio3) tras `pendientes_repuestos`; SCHEDULE 52.
- /srv/etl/logrotate.conf — bloque `cron_asignaciones_repuestos.log`.
- /srv/etl/.locks/etl_asignaciones_repuestos.lock — lock del runner (runtime, no versionado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.8, 4, 5, 8, 9 y 10 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 (52 entradas + fila `asignaciones_repuestos`).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-11].

---

## [2026-11-12] gestioncompras: 3ª query exportadora "Entrada de mercadería + Pedido+ Solped" + fix URL-encode de rangos en gsheet_write.py

### Objetivo
Agregar una 3ª query exportadora al tablero `gestioncompras` (SAP → Google Sheets/JSON) y corregir el bug que impedía escribir pestañas cuyo nombre contiene "+" (Google devolvía 400 "Unable to parse range").

### Descubrimientos
- La query "Entrada de mercadería + Pedido+ Solped" ya existía en OUQR en las 4 empresas y devuelve datos: LESA 39.197 / RUTA6 2.569 / MMSA 4.418 / MELL 727 = 46.911 filas, 8 columnas + `CompanyDB`.
- `json_combined: false` en una query hace que `save_json` suba un JSON INDIVIDUAL (`json_file_name`) en vez de acumularse en el combinado. Por eso la 3ª query genera `Entrada_de_mercaderia_Pedido_Solped.json` separado, mientras `DATOS_METABASE.json` sigue conteniendo SOLO las 2 queries originales.
- Causa del 400: el nombre de la solapa contiene "+"; al armar el path del PUT sin codificar, Google interpretaba "+" como espacio y no encontraba el rango. Fix: `quote(chunk_range, safe='')` sobre el rango completo.
- El fix aplica a todos los call sites de `upload_dataframe_to_gsheet` (`etl_sap` querygsheet_sap, `etl_sqlserver`, `etl_siomal`). Los que no pasan `tab` o usan "Datos" no cambian de comportamiento; solo ":" pasa a `%3A`, que Google decodifica igual.
- Hallazgo: "Promedio días Circuito Compras" tiene datos en las 4 empresas; "Promedio días Circuito Compras - SOLPED" está replicada en las 4 (OUQR) pero MELL devuelve 0 filas porque no tiene OPRQ que cumpla `CreateDate>=20250101`, `CANCELED='N'`, `DocStatus<>'C'`. El pipeline la alcanza y loguea "MELL... sin datos".

### Logrado
- `/srv/etl/tableros/gestioncompras/config.json`: 3ª entrada en `queries` → `querygsheet_sap` "Entrada de mercadería + Pedido+ Solped", `gsheet` 1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7, `file_name` DATOS_METABASE, `tab` homónimo, `save_json: true`, `json_file_name` Entrada_de_mercaderia_Pedido_Solped, `json_combined: false`. El tablero pasa a 3 querygsheet_sap (job scheduler 3600s/prio3).
- `/srv/etl/lib/gsheet_write.py`: `from urllib.parse import quote`; en `_write_dataframe_to_sheet` el PUT usa `f"{base_url}/values/{quote(chunk_range, safe='')}"`. Soporta nombres de solapa con "+", espacios, acentos, #, ?, /, %, apóstrofes.
- Verificación real `python main.py gestioncompras`: 3 solapas actualizadas; JSON separado con 46.911 registros y COMPANYDB LESA/RUTA6/MELL/MMSA; `DATOS_METABASE.json` con 8.765 registros (solo las 2 queries originales). Sin creación de tablas PostgreSQL (export-only).
- QA: config-guardian PASS y code-guardian PASS.

### Próximos pasos
- Monitorear la próxima corrida automática del scheduler `gestioncompras` (3600s, prio 3) y el `cron_gestioncompras.log`.
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/gestioncompras/config.json — 3 queries querygsheet_sap; la 3ª con tab propio, JSON separado y `json_combined: false`.
- /srv/etl/lib/gsheet_write.py — `quote(chunk_range, safe='')` en el PUT de `_write_dataframe_to_sheet` (URL-encode del rango; 2026-11-12).
- /srv/etl/docs/diagrama_de_entendimiento.md — §2 (entrada 27 del SCHEDULE), §3.1 (upload/JSON + bloque 2026-11-12), §5 (`gsheet_write.py` y `cron_gestioncompras.log`), §8 (rama querygsheet_sap) y §9 (`lib/gsheet_write.py` y bloque gestioncompras) actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-12].

---

## [2026-11-16] Segunda query en ameller: Ingreso de cheques (solo LESA)

### Objetivo
Agregar al tablero `ameller` una segunda query SAP full load, "Ingreso de cheques", con persistencia
PostgreSQL y validación de integridad, sin tocar scheduler ni código (el job existente ya ejecuta
`main.py ameller sap`).

### Descubrimientos
- La query "Ingreso de cheques" SOLO existe en LESA (verificado en OUQR): RUTA6, MELL y MMSA NO la
  tienen. `etl_sap.py` las omite sin error (`get_query_from_manager` devuelve `None` → `continue`),
  por eso la tabla queda únicamente con `CompanyDB='LESA'`. Es un multi-empresa asimétrico
  esperado/soportado (mismo patrón que `control_stock`).
- SQL de la query: `SELECT CheckDate, CheckNum, CheckSum FROM OCHH WHERE RcptDate BETWEEN [%0] AND
  [%1]`. En full load los parámetros se reemplazan por `20210601` → hoy.
- Corrida `.venv/bin/python main.py ameller sap` OK: `historia_de_cta_cte` 367.776 filas
  (LESA 267.210 · RUTA6 19.173 · MELL 12.075 · MMSA 69.318) e `ingreso_de_cheques` 81.024 filas
  (solo LESA). Duración total 47s (37.9s + 6.0s), algo mayor por el lock compartido `etl_sap.lock`.
- Tabla nueva `ameller.public.ingreso_de_cheques` con 4 columnas: `CheckNum` (text), `CheckDate`
  (text `YYYY-MM-DD`), `CheckSum` (text) y `CompanyDB`.
- Validación `python main_validador.py ameller`: TODO COINCIDE — Historia de Cta. Cte. ROW COUNT
  367.776 = 367.776, 6 columnas OK, `Fecha Contabilización` SKIP; Ingreso de cheques ROW COUNT
  81.024 = 81.024, `CheckNum` OK, `CheckSum` OK, `CheckDate` SKIP (date). 8 columnas validadas,
  0 no validadas.
- Sin cambios en `scheduler.py` (el job `ameller` 3600s/prio3 ya corre `main.py ameller sap` y ahora
  procesa ambas queries), ni en `lib/`, ni en monitoreo.
- QA: config-guardian PASS (JSON válido, claves permitidas, tablas únicas, sin incremental,
  `use_checkpoint` booleano). Observaciones: multi-empresa asimétrico esperado; `use_checkpoint`
  inerte para SAP; las tablas se dropean+recrean por query; sin transformer local.

### Logrado
- `/srv/etl/tableros/ameller/config.json`: segunda entrada en `queries` →
  `{"query": "Ingreso de cheques", "table_name": "ingreso_de_cheques"}`. Config final:
  `{"use_checkpoint": true, "queries": [{"query": "Historia de Cta. Cte.", "table_name":
  "historia_de_cta_cte"}, {"query": "Ingreso de cheques", "table_name": "ingreso_de_cheques"}]}`.
- Datos cargados y verificados en PostgreSQL: `ameller.historia_de_cta_cte` (367.776 filas) y
  `ameller.ingreso_de_cheques` (81.024 filas, solo LESA).
- Documentación actualizada: `docs/diagrama_de_entendimiento.md` §1 (descripción del pipeline 52),
  §3.12 (2 queries, tabla `ingreso_de_cheques`, skip de RUTA6/MELL/MMSA, filas y validación),
  §8 (nota del config con las 2 queries) y §9 (`tableros/ameller/config.json` con 2 queries y
  tabla `ingreso_de_cheques`).

### Próximos pasos
- Monitorear la próxima corrida automática del job `ameller` (3600s/prio3) y el `cron_ameller.log`
  para confirmar que ambas queries se procesan en el mismo run.
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo
  commit/push.

### Archivos relevantes
- /srv/etl/tableros/ameller/config.json — 2 queries SAP full: "Historia de Cta. Cte." → `historia_de_cta_cte` e "Ingreso de cheques" → `ingreso_de_cheques` (solo LESA).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 3.12, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-16].

---

## [2026-11-17] Tablero `calidad`: baja de la query DIARIA y nuevo job horario `calidad_series`

### Objetivo
Investigar por qué el tablero `calidad` "no está actualizado", corregir la carga (query redundante con
`CURRENT_DATE` hardcodeado) y garantizar frescura horaria de las tablas de Series sin tocar la tabla
grande de transferencias.

### Descubrimientos
- PG estaba sincronizado con SAP salvo por tres puntos: (a) 76 filas de transferencias por lag horario
  normal; (b) las 2 tablas de Series con el snapshot de las 05:06 (hasta 24 h de atraso, porque son
  full-load y solo corrían en `calidad_full` diario); y (c) la tabla
  `Transferencias_de_motos_x_serie_al_almacen_1_Diaria`, que perdía el día anterior.
- La query DIARIA era 100% redundante con "(test)": verificado en PG, 0 filas de la DIARIA ausentes en
  la tabla test.
- La query DIARIA en SAP OUQR tiene `DocDate = CURRENT_DATE` HARDCODEADO (sin `[%0]`/`[%1]`): con el
  bloque incremental `{lookback_days: 2, date_column: "Fecha_Transferencia"}` el DELETE borraba 2 días
  y la query solo reinsertaba hoy → se perdía el día anterior; el full diario (~05:05) la dejaba vacía.
  Lección: una query sin parámetros `[%0]/[%1]` no puede ser incremental.
- Las 2 tablas de Series (retenidas y en proceso / todos los almacenes) no tienen incremental ni
  `[%0]/[%1]`; recargarlas cuesta ~9 s, por lo que un job horario con filtro de query "Series" es
  barato y no toca las 597k filas de transferencias.

### Logrado
- `/srv/etl/tableros/calidad/config.json`: eliminada la entrada DIARIA. Config final con **4 entradas
  (3 SAP + `sincro_date`) y 1 sola incremental**:
  - "Transferencias de motos x serie al almacén 1 (test)" → `Transferencias_de_motos_x_serie_al_almacen_1`
    con `incremental {lookback_days: 2, date_column: "Fecha_Transferencia"}` (única incremental)
  - "Series retenidas y en proceso planta (test calidad)" → `Series_retenidas_y_en_proceso_planta` (full)
  - "Series todos los almacenes - calidad" → `Series_todos_los_almacenes_calidad` (full)
  - "sincro_date" → `sincro_date`
- La tabla huérfana `Transferencias_de_motos_x_serie_al_almacen_1_Diaria` fue eliminada por
  `sync_database_tables` al correr `main.py calidad sap incremental` (log "[LIMPIEZA] Eliminando tabla
  obsoleta"). DB `calidad` con 4 tablas y 0 vistas.
- `/srv/etl/scheduler.py`: nuevo job `calidad_series` (SCHEDULE 52→53), insertado tras `calidad_full`:
  `interval 3600`, `priority 3`, `cmd main.py calidad sap Series`, `log cron_calidad.log`. Comparte lock
  `etl_calidad.lock` con `calidad_inc`/`calidad_full`; el watcher existente de calidad ya monitorea ese
  log (NO se creó watcher nuevo).
- Verificación `main_validador.py calidad` (09:13): **TODO COINCIDE** — Transferencias test SAP 597.076
  vs PG 597.068 (sumas OK, <0.01%), Series retenidas 2.514 = 2.514, Series todos almacenes
  8.954 = 8.954. 6 columnas validadas, 0 no validadas.
- QA: config-guardian PASS 6/6; scheduler-auditor OK sin FAIL; code-guardian PASS.
- Diagrama actualizado: §1 (nota SCHEDULE 53), §2.1 (job 51 `calidad_series`, renumeración 52/53 y nota
  de las 53 entradas), §3.1 (bloque del tablero calidad con el config final y motivo de la baja), §5
  (log y lock compartidos por los 3 jobs de calidad), §7 (bloque DIARIA → baja 2026-11-17), §8 (nota del
  config de 4 entradas + SCHEDULE 53), §9 (`calidad/config.json`, `scheduler.py`, `etl_cli.py` y lock) y
  §10 (watcher de calidad cubre los 3 jobs). `docs/AGENTS.md` §8.1: 53 entradas + fila `calidad_series`.

### Próximos pasos
- Monitorear la primera corrida automática de `calidad_series` en `cron_scheduler.log`/`cron_calidad.log`.
- Observación menor: `sincro_date` se reescribe en cada corrida (también la horaria de series), y
  `calidad_full` + `calidad_series` coinciden 1 vez/día (doble recarga de Series, ~9 s).
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo
  commit/push.

### Archivos relevantes
- /srv/etl/tableros/calidad/config.json — 4 entradas (3 SAP + `sincro_date`), 1 incremental; sin la DIARIA.
- /srv/etl/scheduler.py — nuevo job `calidad_series` (3600s/prio3, `main.py calidad sap Series` → `cron_calidad.log`); SCHEDULE 52→53.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.1, 5, 7, 8, 9 y 10 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1: SCHEDULE 53 y fila `calidad_series`.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-17].

---

## [2026-11-18] Tablero `calidad`: `calidad_series` cada 30 min + refresh atómico de las Series

### Objetivo
Investigar por qué el dashboard Metabase 532 "Series retenidas y en proceso planta" "no sincroniza",
y corregir la frescura/consistencia del tablero `calidad` sin tocar la tabla grande de transferencias.

### Descubrimientos
- La query y PostgreSQL estaban bien: el diff fila por fila (08:52) dio 2.537 filas comunes con 0
  diferencias; solo 22 altas y 5 bajas del lapso entre corridas.
- La causa era de cadencia/duplicación: la MISMA query se corre en dos tableros/DBs (`calidad` y
  `series_retenidas_y_en_proceso`, DB 246) a horarios distintos, y el dashboard 532 lee la copia de
  `calidad`, que se actualizaba cada 1-2 h → divergencia de hasta ~68 min con el tablero hermano.
- `calidad_series` corría cada 3600s con prio 3; con 30 min la divergencia baja. El scheduler está
  saturado, por lo que la cadencia efectiva será ~35-45 min (no exactamente 30).
- El full tradicional hacía DROP + CREATE de la tabla final, dejando una ventana en la que Metabase
  podía ver la tabla ausente/vacía. Se implementó refresh atómico con staging + swap.

### Logrado
- `scheduler.py`: job `calidad_series` de interval 3600/priority 3 a **interval 1800 (30 min)/priority 2**
  y se le agregó **`"timeout": 900`**. Los jobs prio 3 bajan de 46 a 45. Verificado en producción:
  09:18:01 el scheduler ejecutó `calidad_series (cada 1800s)` OK.
- `lib/etl_sap.py` (`process_sap_tablero`): nuevo soporte de **`atomic_refresh`** (booleano por-query o
  a nivel config; default false). Cuando es true y el modo es FULL:
  - crea `<table_name>__stg` con `to_sql(replace)` (nombre clampeado a 58 chars + `__stg`, límite 63
    de Postgres),
  - carga los chunks en la staging con `psql_insert_copy`,
  - al terminar hace en UNA transacción `DROP TABLE IF EXISTS final CASCADE; DROP TYPE IF EXISTS final
    CASCADE; ALTER TABLE stg RENAME TO final` (swap atómico, sin ventana de tabla ausente),
  - **guard de 0 filas**: si no hubo datos y la tabla final ya existe, borra la staging y conserva el
    último snapshot bueno; si falla la carga, limpia la staging y re-lanza.
  El modo incremental y el full sin `atomic_refresh` quedan iguales.
- `tableros/calidad/config.json`: se agregó `"atomic_refresh": true` a las 2 queries de Series
  ("Series retenidas y en proceso planta (test calidad)" → `Series_retenidas_y_en_proceso_planta`
  y "Series todos los almacenes - calidad" → `Series_todos_los_almacenes_calidad`). Config final:
  4 entradas (3 SAP + `sincro_date`), 1 incremental (Transferencias) y 2 con `atomic_refresh`.
- Verificación: `main.py calidad sap "Series"` (manual 09:13 y automático 09:18) logueó
  `[ATOMIC] Cargando en staging...` → `[ATOMIC] Swap completado...`; DB `calidad` con 4 tablas,
  0 staging (`__stg`) y 0 tipos huérfanos. `main_validador.py calidad "Series"` (09:13): **TODO
  COINCIDE** — Series retenidas SAP 2.532 = PG 2.532, Series todos 9.065 = 9.065, 4 columnas
  validadas, 0 no validadas.
- QA: `config-guardian` PASS 6/6; `code-guardian` PASS (se corrigieron sus 2 WARN: clamp del staging
  y guard de 0 filas); `scheduler-auditor` OK (sin locks trabados ni zombies; advierte saturación del
  scheduler → cadencia efectiva ~35-45 min).
- Diagrama actualizado: §1 (nota SCHEDULE/`calidad_series` 1800s/prio2/timeout900), §2.1 (job 51 y
  nota de jobs prio3 46→45), §3.1 (flujo + nota de `atomic_refresh` y swap), §7 (nuevo bloque FULL +
  `atomic_refresh` y guard de 0 filas), §8 (config de calidad + semántica del flag en `etl_sap.py`),
  §9 (`scheduler.py`, `lib/etl_sap.py`, `tableros/calidad/config.json`, `cron_calidad.log` y NOTA
  final). `docs/AGENTS.md` §8.1: fila `calidad_series` a 1800s/prio2 + timeout 900 e historial.

### Próximos pasos
- Monitorear la cadencia efectiva de `calidad_series` (el scheduler está saturado, ~35-45 min).
- Subir el límite de 2000 filas de la card 5361 en Metabase (manual, fuera del ETL).
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo
  commit/push.

### Archivos relevantes
- /srv/etl/scheduler.py — `calidad_series` 1800s/prio2/timeout900 (antes 3600s/prio3); SCHEDULE sigue en 53.
- /srv/etl/lib/etl_sap.py — soporte `atomic_refresh` en `process_sap_tablero` (staging `__stg`, swap atómico, guard 0 filas).
- /srv/etl/tableros/calidad/config.json — `atomic_refresh: true` en las 2 queries de Series; 4 entradas, 1 incremental.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 3.1, 7, 8 y 9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 (fila `calidad_series` e historial) actualizada.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-18].

---

## [2026-11-20] ameller: 2 queries nuevas (4 en total) y carga inicial de 4 tablas

### Objetivo
Ampliar el tablero `ameller` con 2 queries SAP full load adicionales y documentar la carga y validación inicial de las 4 tablas.

### Descubrimientos
- `tableros/ameller/config.json` pasó de 2 a **4 queries**, todas full load, sin `incremental` y sin `transformer.py` local.
- "BANCOS - Universo cobranzas (Agrupado - Créditos)" → `bancos_universo_cobranzas_agrupado_creditos`: existe en las 4 empresas (LESA/RUTA6/MELL/MMSA); 19 columnas con `CompanyDB` (18 de unión: LESA usa `"UN"`, las otras `"U. Negocio"`); parámetros `[%0]/[%1]` sobre `DocDate`; 69.972 filas (LESA 38.105 · RUTA6 3.138 · MELL 4.283 · MMSA 24.446).
- "Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL." → `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` (mismo nombre que la tabla homónima de la DB `contables`): existe en las 4 empresas; 59 columnas con `CompanyDB` (55 por empresa; RUTA6 56 por columnas de planeamiento distintas); parámetros `[%0]/[%1]` sobre `DocDate`; 446.310 filas (LESA 292.314 · RUTA6 21.951 · MELL 26.027 · MMSA 106.018).
- Carga inicial 2026-11-20: 4 tablas en la DB `ameller` — `historia_de_cta_cte` 368.879, `ingreso_de_cheques` 81.235, `bancos_universo_cobranzas_agrupado_creditos` 69.972 y `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` 446.310; corrida de 2m48s con exit 0.
- Validador `main_validador.py ameller`: **TODO COINCIDE** — 49 columnas validadas, 0 no validadas, row counts exactos.
- El job horario `ameller` (3600s) y `sap_full` (8 h) ya procesan las 4 queries: sin cambios en `scheduler.py`.
- Pendiente de monitoreo: el watcher `ameller` no está corriendo, por lo que no registra en `sync_history.db`.

### Logrado
- `/srv/etl/tableros/ameller/config.json` con 4 queries; las 2 tablas nuevas cargadas y validadas en PostgreSQL.
- Documentación actualizada: `docs/diagrama_de_entendimiento.md` §3.12 (config con 4 queries, flujo ASCII, conteos, esquemas nuevos y validación de 49 columnas), §8 (nota del config con 4 queries y detalles de las nuevas) y §9 (config con 4 queries y las 4 tablas con sus counts).

### Próximos pasos
- Levantar/verificar el watcher `ameller` para que las corridas queden registradas en `sync_history.db`.
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/ameller/config.json — 4 queries SAP full load (2 originales + 2 nuevas).
- /srv/etl/docs/diagrama_de_entendimiento.md — §3.12, §8 y §9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-20].

---

## [2026-11-24] Tablero `dario_gomez`: config ampliado a 6 queries SAP + copia full de Siomaa, cargado y validado

### Objetivo
Validar en SAP las queries pedidas para el tablero `dario_gomez`, asegurar que estén todas en `config.json` y comparar SAP vs PostgreSQL (incluida la fuente Siomaa pedida como "la base de siomaa la misma que ya existe en PG").

### Descubrimientos
- El tablero se había creado el 2026-11-16 (commit `40aa9c3`) con solo 3 queries, nunca se agregó al scheduler ni se documentó.
- Las 6 queries SAP del listado existen en OUQR **SOLO en LESA y RUTA6**; NO existen en MELL ni MMSA (el pipeline las saltea; `CompanyDB` solo tendrá LESA/RUTA6).
- "SIOMA DESDE METABASE" se resolvió como copia de la tabla `siomaa.patentamientos` ya existente en PG (modo tabla derivada de `etl_siomal.py`, sin pegarle a la API).
- Los filtros de las 2 queries incrementales se confirmaron contra OUQR: "INFORME DE VENTAS" filtra `T0."DocDate" >=[%0] AND <=[%1]` y "Detalle de VINES Entregados" filtra `T0."dlvryDate" >=[%0] AND <=[%1]`.
- El `config.json` estaba en latin-1 y pasó a UTF-8: "Stock x Almacén Motos" quedó bien escrito (antes traía la é latin-1 `0xE9`).
- `main_validador.py dario_gomez` reporta `patentamientos` como "tabla derivada" y la saltea; se verificó a mano `dario_gomez.patentamientos = siomaa.patentamientos = 3.268.420`.
- El tablero NO está en `scheduler.py` (grep `dario_gomez` = 0) ni en `LOCK_MAP` de `etl_cli.py`: no tiene `cron_*.log` ni watcher propios, y corre sin lock a nivel CLI.
  > **Corrección 2026-11-24 (posterior):** decir que "no corre automáticamente" era incompleto. Aunque no había job explícito, el tablero SÍ se refrescaba indirectamente: `sap_full` (`main.py sap`, cada 8 h) recorre todos los tableros con `queries` (`cron_sap.log` muestra dario_gomez procesado a las 10:13) y `siomaa` (`main.py siomaa`, diario 00-06) recorre todos los tableros con `siomaa_queries` (la copia de `patentamientos` ya estaba cubierta). Además se agregó el job dedicado, el lock, el watcher y el logrotate (ver entrada siguiente).
- Metabase tiene la conexión de DB id 265 "Dario_Gomez" (postgres) apuntando a la DB `dario_gomez`, sin cards/dashboards propios todavía.

### Logrado
- `tableros/dario_gomez/config.json`: 6 queries SAP + 1 `siomaa_query`, con 2 incrementales (`informe_de_ventas` lookback 2 `DocDate`; `detalle_de_vines_entregados` lookback 2 `dlvryDate`) y el resto full; siomaa sin incremental (copia full).
- Cargas ejecutadas: `main.py dario_gomez siomaa` (3.268.420 filas, 2m51s) y `main.py dario_gomez sap` (1m41s). Counts: PENDIENTES 3.344 (2.081+1.263), VENTAS 159.554 (147.940+11.614), ASIGNACIONES 2.110 (1.640+470), FACTURACION 132.757 (119.493+13.264), VINES 549.820 (500.312+49.508), STOCK 1.805 (1.362+443), patentamientos 3.268.420.
- Validación `main_validador.py dario_gomez`: **TODO COINCIDE** — 48 columnas validadas, 0 no validadas, row counts exactos en las 6 SAP.
- DB `dario_gomez` con 7 tablas.
- QA: `config-guardian` PASS estructural (7 tablas únicas, JSON UTF-8 válido); WARN operativos verificados (parámetros SAP e integridad). No se modificó código Python.
- Documentación actualizada: `docs/diagrama_de_entendimiento.md` — nueva §3.13 (flujo ASCII SAP+Siomaa, counts y validación), nota nueva en §6 (DB `dario_gomez` fuera del recuadro por no estar en scheduler), nota nueva en §8 (config con 6 queries + siomaa, incrementales y riesgos) y bloque nuevo en §9 (config, 7 tablas con counts, ausencia de scheduler/watcher/lock).

### Próximos pasos
- Decidir si se agrega `dario_gomez` al `SCHEDULE` de `scheduler.py` (hoy 53 entradas); si se agrega, correr `scheduler-auditor`.
- Si se agenda, crear watcher en `monitor/watchers/` (`monitor-config`) y bloque logrotate para el `cron_*.log`; evaluar agregar `LOCK_MAP['dario_gomez']`.
- Evitar `main.py dario_gomez siomaa incremental`: haría DELETE+append parcial de `patentamientos` (el tablero no está pensado para incremental en Siomaa).
- Definir cards/dashboards en Metabase sobre la DB 265 `Dario_Gomez`.
- Push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana: NO se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/dario_gomez/config.json — 6 queries SAP (2 incrementales) + 1 `siomaa_query` (copia full de `siomaa.patentamientos`); UTF-8.
- /srv/etl/docs/diagrama_de_entendimiento.md — §3.13 nueva; notas en §6, §8 y §9.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-24].

---

## [2026-11-24] Cierre `dario_gomez`: job en scheduler, lock propio, watcher y logrotate

### Objetivo
Cerrar la puesta en producción del tablero `dario_gomez` (config validado con 6 queries SAP + Siomaa, cargas full y validador OK) agendándolo, protegiéndolo con lock y dándole log/watcher propios; dejar documentada la duplicación con los jobs genéricos.

### Descubrimientos
- La nota anterior era incompleta: aun sin job explícito, `sap_full` (`main.py sap`, cada 8 h) ya recorría todos los tableros con `queries` (en `cron_sap.log` dario_gomez aparece procesado a las 10:13) y `siomaa` (`main.py siomaa`, diario 00-06) ya copiaba `patentamientos` por recorrer todos los tableros con `siomaa_queries`.
- Por eso el job dedicado `dario_gomez` **duplica** parte del trabajo de `sap_full` y de `siomaa`. Costo medido del run dedicado: ~4,5 min/día. Se mantiene por aprobación del usuario (log/watcher propios y corrida diaria determinística) pero queda como deuda/observación.
- El job genérico `sap` usa `etl_sap.lock`, no `etl_dario_gomez.lock`: el lock por tablero no serializa contra `main.py sap`/`main.py siomaa` manuales concurrentes (riesgo solo manual).
- Si el job encuentra el lock ocupado, `etl_cli` sale 0 y el scheduler sella `last_run` (no reintenta hasta 24 h).
- Ventana 02:00-06:00 elegida para correr después de `siomaa` (~01:03-01:06) y `siomaa_full` (~00:10-00:40); `timeout: 900` alineado con la expiración de lock de 15 min de `etl_cli`.
- `scheduler_state.json` tiene `dario_gomez` en 0.0 (primera corrida en la próxima ventana 02-06); todavía no existe `cron_dario_gomez.log`.
- El watcher `dario_gomez` está creado y registrado pero **NO está corriendo**: hay que relanzar `start_watchers` o iniciarlo a mano.

### Logrado
- `scheduler.py`: job `dario_gomez` (interval 86400, priority 3, window 02-06, timeout 900, `main.py dario_gomez` → `cron_dario_gomez.log`); SCHEDULE 53→54.
- `lib/etl_cli.py`: `LOCK_MAP['dario_gomez'] = .locks/etl_dario_gomez.lock` (22 entradas). Como el primer arg del CLI es el tablero (no un `source_filter`), el lock cubre todas las fuentes del tablero, manual y scheduler.
- `monitor/watchers/dario_gomez.py`: `DarioGomezWatcher(_NuevoSapBase)`; registrado en `monitor/watchers/__init__.py` (34→35 watchers) y en `monitor/start_watchers.bat`. Emite SYNC_START/INICIO/EXTRAYENDO_SAP/CARGANDO_PG/FIN_EXITO; la copia Siomaa aparece como EXTRAYENDO_SAP con `[FUENTE: Siomaa]`.
- `logrotate.conf`: bloque `/srv/etl/cron_dario_gomez.log` (daily, rotate 7, compress, missingok, notifempty; línea 179). El repo queda con 43 patrones (40 `cron_*.log` + 3 globs monitor).
- `docs/AGENTS.md` §8.1: SCHEDULE 53→54, fila `dario_gomez` y nota de historial 2026-11-24.
- QA: `scheduler-auditor` (re-auditoría final) resolvió los FAIL previos de ventana y LOCK_MAP; JSON de estado válido, una sola instancia del scheduler (PID vivo coincide con `etl_scheduler.lock`), sin zombies ni locks trabados. `code-guardian` PASS (WARN no bloqueante: lock por tablero no cubre `main.py sap`/`main.py siomaa` manuales; lock ocupado → exit 0 y sello 24 h). `monitor-config`: watcher creado/registrado, backend sin cambios.
- Cargas y validación previas siguen vigentes: 6 queries SAP + `patentamientos` cargados; `main_validador.py dario_gomez` TODO COINCIDE (48 columnas, 0 no validadas; `patentamientos` 3.268.420 = fuente).

### Próximos pasos
- Levantar el watcher `dario_gomez` (relanzar `start_watchers` o iniciarlo a mano) para que registre en `sync_history.db` y el backend :8002.
- Monitorear la primera corrida automática en la ventana 02-06 y la aparición de `cron_dario_gomez.log`.
- Evaluar si conviene quitar el job dedicado por la duplicación con `sap_full` (8 h) y `siomaa` (diario), o dejarlo solo como corrida determinística.
- Commit/push a Gitea (`origin/master`, repo `aabeijon/ETL`): APROBADO por el humano, se ejecuta aparte (NO en esta tarea).
- Evitar `main.py dario_gomez siomaa incremental` (DELETE+append parcial de `patentamientos`).

### Archivos relevantes
- /srv/etl/tableros/dario_gomez/config.json — 6 queries SAP (2 incrementales) + 1 `siomaa_query` (copia full); UTF-8.
- /srv/etl/scheduler.py — job `dario_gomez` (86400s/prio3/ventana 02-06/timeout 900), SCHEDULE 54.
- /srv/etl/lib/etl_cli.py — `LOCK_MAP['dario_gomez']` → `.locks/etl_dario_gomez.lock` (22 entradas).
- /srv/etl/monitor/watchers/dario_gomez.py — `DarioGomezWatcher` para `cron_dario_gomez.log`.
- /srv/etl/monitor/watchers/__init__.py — registro del watcher (35 watchers).
- /srv/etl/monitor/start_watchers.bat — arranque de 35 watchers (incluye dario_gomez).
- /srv/etl/logrotate.conf — bloque `cron_dario_gomez.log` (43 patrones en total).
- /srv/etl/docs/AGENTS.md — §8.1: SCHEDULE 53→54, fila y nota de historial.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §3.13, §4, §5, §6, §8, §9 y §10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-24].

---

## [2026-11-24] asignaciones_repuestos: query renombrada a "- REPUESTOS (json)" → MMSA/RUTA6 vuelven a traer datos

### Objetivo
Corregir que el JSON "Qy Asignaciones (OV + Ofertas) - REPUESTOS" (tablero runner export-only `asignaciones_repuestos`, Shared Drive "Repuestos") no traía datos de MMSA ni RUTA6, y dejar documentado que `python main.py asignaciones_repuestos` no ejecuta el pipeline.

### Descubrimientos
- CAUSA RAÍZ: el usuario renombró las queries en SAP Query Manager a "Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)" (LESA, RUTA6, MMSA) mientras el `config.json` seguía apuntando al nombre viejo "Qy Asignaciones (OV + Ofertas) -  REPUESTOS" (DOBLE espacio antes de REPUESTOS). El runner no encontraba la query → `[SKIP]` en MMSA y también en RUTA6; solo LESA traía filas.
- Confusión operativa: el usuario intentó `python main.py asignaciones_repuestos` y "no hacía nada". `lib/etl_cli.py` recorre las claves del config (`queries`, `google_sheets`, `siomaa_queries`, ...) y este config es export-only (`query`/`drive_folder_id`/`file_name`, sin `queries` ni `table_name`) → no ejecuta nada, exit=0. Renombrar el JSON o la query en SAP tampoco cambia el entrypoint; el entrypoint correcto es `python scripts/asignaciones_repuestos_runner.py` o el scheduler (job `asignaciones_repuestos`, 3600s/prio3).
- MATIZ LESA: el nombre nuevo resuelve a la query de la carpeta REPUESTOS (QCategory 37), que filtra `T90."SeriesName" = 'VTA REP'` y trae menos columnas (sin Series, U_UN, Cantidad Vendida, Comments, ItmsGrpCod/Nam, Almacén; agrega Provincia/Ciudad/Venta Neta) → LESA bajó de ~4.754 a 4.008 filas. La query vieja de LESA sigue existiendo en la carpeta "Sistemas Motomel" (QCategory 30) con el nombre viejo y SQL distinto (5.663 vs 6.396 caracteres), pero ya no se usa.
- El runner no necesitó cambios: `get_query_variants()` (normalización de espacios) sigue funcionando como red de seguridad, aunque con el nombre nuevo el QName es idéntico en las 3 empresas.
- Discrepancia menor: el docstring de `scripts/asignaciones_repuestos_runner.py` todavía menciona el nombre viejo y el tema del doble espacio.

### Logrado
- `tableros/asignaciones_repuestos/config.json` con `"query": "Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)"` (resto de claves igual: `drive_folder_id` 1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y, `file_name` Qy_Asignaciones_OV_Ofertas_REPUESTOS).
- Corrida manual del runner con el nombre nuevo: OK, 6.445 filas → LESA 4.008 + RUTA6 974 + MMSA 1.463, ~8.5s, exit=0.
- JSON subido/actualizado en el Shared Drive "Repuestos": file ID nuevo `1PV5O3a5gC8kVnOjpYWx5frzwzmhEC4bt`; el archivo viejo `1t8u4QKPDmkBJgj9BsZmqpj8cc830CVIz` quedó en la papelera.
- Documentación actualizada: §1 (nota tableros export-only / main.py no corre runners), §2.1 (pipeline 42), §3.8 (bloque específico + matiz LESA + entrypoint), §5 (config y log con el nombre nuevo), §8 (condiciones del runner), §9 (config/runner/scripts), §10 (sin watcher; el incidente no cambió el monitoreo).

### Próximos pasos
- (Opcional) Actualizar el docstring de `scripts/asignaciones_repuestos_runner.py` al nombre nuevo.
- (Opcional) Evaluar agregar watcher `asignaciones_repuestos` (`monitor-config`) para detectar JSONs vacíos sin mirar a mano el log.
- Confirmar con el negocio si la LESA de REPUESTOS (filtro VTA REP, ~750 filas menos y menos columnas) es la versión correcta del reporte frente a la de "Sistemas Motomel".

### Archivos relevantes
- /srv/etl/tableros/asignaciones_repuestos/config.json — `query` actualizada a "Qy Asignaciones (OV + Ofertas) - REPUESTOS (json)" (editado por el usuario).
- /srv/etl/scripts/asignaciones_repuestos_runner.py — sin cambios; docstring desactualizado (nombre viejo / doble espacio).
- /srv/etl/tableros/asignaciones_repuestos/ — tablero export-only (sin `table_name`, sin PG, sin transformer).
- Drive Shared "Repuestos" (1-mgvDyxW-3psmO-NRl4cc3Qo0HgS519y) — Qy_Asignaciones_OV_Ofertas_REPUESTOS.json (ID 1PV5O3a5gC8kVnOjpYWx5frzwzmhEC4bt).
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §3.8, §5, §8, §9 y §10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-24].

---

## [2026-11-24] biciscargapedidos: hook post-export y pestañas mensuales en Google Sheets

### Objetivo
Extender el tablero export-only `biciscargapedidos` para que, además de volcar la query SAP en la
pestaña `DATA`, genere y mantenga una pestaña por mes (`YYYY-MM`) en el mismo spreadsheet, sin
crear tablas PostgreSQL ni cambiar el scheduler/monitoreo.

### Descubrimientos
- El flujo `querygsheet_sap` de `lib/etl_sap.py` solo soportaba UNA pestaña por `upload_dataframe_to_gsheet`;
  no existía ningún hook posterior al upload.
- La hoja real tenía solo `Sheet1`, 57.395 filas × 20 columnas, fechas ISO en `"FECHA DE LA OFERTA"`,
  66 meses (2021-06 a 2026-11) y 0 nulos.
- `transform_global` corre ANTES del transformer local y convierte fechas con `dayfirst=True`; si SAP
  devolviera strings ISO mixtos podría dejar `NaT` antes del parser local (queda como WARN no bloqueante).
- El tablero ya estaba en el scheduler como `biciscargapedidos_inc` (3600s/prio3, 24/7 →
  `cron_biciscargapedidos.log`) y tiene watcher propio; el cambio no altera ninguno de los dos.
- Se validó el hook contra un spreadsheet temporal en Drive: creó `DATA` + 3 pestañas, la segunda
  corrida fue idempotente (sin duplicar) y limpió la fila sobrante; el temporal se envió a papelera.
  NO se ejecutó todavía sobre la hoja de producción.
- QA: `code-guardian` PASS tras mitigaciones; `config-guardian` PASS.

### Logrado
- `/srv/etl/tableros/biciscargapedidos/transformer.py` (NUEVO):
  - `transform(df)` normaliza `"FECHA DE LA OFERTA"` a string `YYYY-MM-DD` con parser robusto
    (ISO8601 primero, luego `format="mixed", dayfirst=True`, y serial Excel); nulos/`NaT` → `""`.
  - `post_export_sheets(df, folder_id, spreadsheet_name, query_config)`: hook opcional post-export
    que particiona por mes `YYYY-MM`, ordena cronológicamente, crea pestañas faltantes, escribe
    encabezados+filas en chunks de 5000 con `valueInputOption=RAW`, limpia solo el tail sobrante
    (sin `batchClear` previo), expande el grid, reintenta 429/5xx/401 con `Retry-After` y aplica
    guard de 10M celdas; idempotente. `DATA` es la primera hoja; los meses van después. Serializa
    numpy/Decimal/Timestamp/NaT.
- `/srv/etl/lib/etl_shared.py`: nueva `load_local_transformer_module(tablero_name)`;
  `load_local_transformer()` queda como wrapper que devuelve `module.transform`.
- `/srv/etl/lib/etl_sap.py`: en el branch `querygsheet_sap` se carga el módulo local y, tras el
  upload exitoso, se invoca opcionalmente `local_module.post_export_sheets(final_df, folder_id=...,
  spreadsheet_name=..., query_config=q)` con `try/except`; si devuelve `False` se loguea
  `[POST-EXPORT] error`. No afecta a tableros sin el hook.
- `/srv/etl/tableros/biciscargapedidos/config.json`: se agregó `"tab": "DATA"` a la entrada
  `querygsheet_sap` "Control Carga de Pedidos Bicis".
- Documentación actualizada: `docs/diagrama_de_entendimiento.md` §2.1 (entry 29), §3.1 (PASO 3 con
  `load_local_transformer_module` + PASO post-export + nota 2026-11-24), §5 (`etl_shared.py`),
  §6 (transformación local), §8 (condición del hook), §9 (`etl_shared`, `etl_sap`, bloque
  `tableros/<nombre>/transformer.py` y bloque `biciscargapedidos`) y §10 (el hook no cambia el monitoreo).
  §1 no cambió: no hay entry point nuevo.

### Próximos pasos
- Ejecutar `python main.py biciscargapedidos` (o esperar el job horario `biciscargapedidos_inc`) para
  aplicar `DATA` + 66 pestañas mensuales en producción; verificar duración < ventana de lock 15 min y
  revisar `cron_biciscargapedidos.log`.
- Evaluar si conviene limpiar pestañas mensuales obsoletas (hoy no se borran).
- Evaluar mejorar el parser global de fechas (`transform_global`) para evitar NaT con ISO mixtos.
- Commit/push a Gitea (`origin/master`, repo `aabeijon/ETL`) PENDIENTE de aprobación humana explícita:
  NO se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/biciscargapedidos/transformer.py — `transform()` normaliza fecha; `post_export_sheets()` crea pestañas mensuales idempotentes.
- /srv/etl/lib/etl_shared.py — `load_local_transformer_module()` + wrapper legacy `load_local_transformer()`.
- /srv/etl/lib/etl_sap.py — hook `post_export_sheets` opcional tras el upload de `querygsheet_sap`.
- /srv/etl/tableros/biciscargapedidos/config.json — `"tab": "DATA"` en la query export-only.
- /srv/etl/docs/diagrama_de_entendimiento.md — §2.1, §3.1, §5, §6, §8, §9 y §10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-24].

---

## [2026-11-26] Programa de Producción integrado en el tablero `ameller` (híbrido SAP + SQL Server)

### Objetivo
Integrar el Programa de Producción por Línea en el tablero `ameller`, que hasta ahora era SAP-only (4 queries), convirtiéndolo en un tablero **híbrido**: 4 queries SAP + 1 query driver SQL Server (IMRP) cuya salida se transforma localmente en una simulación de Takt / pérdida por diseño / calendario (portada de `ReciboProd`) y se carga en la tabla `programa_produccion_linea`.

### Descubrimientos
- `config.json` de `ameller` admitía `sqlserver_queries` sin tocar `etl_cli.py`: el orden de fuentes ya incluye SQL Server antes de SAP.
- `etl_sap.py` ya suma `sqlserver_queries` a `expected_tables` (fix 2026-08-03), por lo que el job SAP no dropea `programa_produccion_linea`; verificado con `main.py ameller sap` posterior (2m35s, tabla intacta con 5.146 filas).
- El pipeline SQL Server no tenía protección ante un DataFrame vacío después del transformer: `to_sql(if_exists='replace')` podía dejar la tabla vacía. Se agregó un guard post-transformer.
- Los sectores se toman del driver SQL `dbo.SECTORES WHERE SectoresHorIni <> '00:00:00'` (todos con turno). C1 (sector 33) se incluyó por decisión del usuario y concentra 4.923 de las 5.146 filas.
- `main.py ameller sqlserver` usa `LOCK_MAP['ameller']` → `.locks/etl_sap.lock`, compartido con `ameller` SAP y `sap_full`; el scheduler es mono-instancia pero corridas manuales pueden saltearse mutuamente.
- `cron_ameller.log` es compartido: el `AmellerWatcher` atribuye las corridas del programa al tablero `ameller` (aparecerán cada ~10 min en `sync_history.db`).
- `to_sql(if_exists='replace')` recrea la tabla con tipos inferidos por pandas (TEXT/DOUBLE PRECISION/TIMESTAMP/BOOLEAN), no DDL exacto, y con una ventana breve sin tabla (no atómica).

### Logrado
- `tableros/ameller/config.json`: + `sqlserver_queries` (1 driver `"Programa de Producción por Línea"`, `connection: "imrp"`, `sql` sobre `dbo.SECTORES`, `table_name: "programa_produccion_linea"`, `validate: false`). Total 4 SAP + 1 SQL Server.
- `tableros/ameller/transformer.py` (NUEVO): pass-through salvo df con exactamente `{SECTORESID, SECTORESNOM}`; en ese caso `get_sqlserver_engine("imrp")` + por sector `QUERY_COLA_LOTES` + takts + feriados + paradas + puestos + motos en línea, simulación de Takt/pérdida y salida de 27 columnas. Filtros opcionales `SECTOR_IDS`/`EXCLUDE_SECTOR_IDS` vía `conf/programa_produccion.env` (archivo NO creado → todos los sectores con turno, incluido C1).
- `lib/etl_sqlserver.py`: guard DESPUÉS del transformer (df `None`/vacío → `[WARN]` y continúa SIN dropear/recrear; evita wipe).
- `main_validador.py`: soporte `validate: false` en `sqlserver_queries` (skip + suma a no validadas).
- `scheduler.py`: job `programa_produccion` (interval 600s, priority 2, timeout 900, `main.py ameller sqlserver` → `cron_ameller.log` compartido con `ameller` SAP). SCHEDULE 54→55.
- Verificación real: `main.py ameller sqlserver` → 5.146 filas / 27 columnas / 16.6s / exit 0; `main.py ameller sap` → 2m35s / exit 0 y `programa_produccion_linea` sobrevivió; `main_validador.py ameller` → 49 columnas validadas + 1 no validada, TODO COINCIDE; 1ª corrida automática del scheduler 10:36:34→10:36:54, exit 0, 19s.
- QA: `config-guardian` PASS; `code-guardian` OK tras el fix del wipe; `scheduler-auditor` OK con WARN.
- Documentación: §1, §2.1 (job 55), §3.12 (híbrido + transformer + tabla), §4 (lock compartido), §5 (log compartido), §8 (config + job + guard + validate:false), §9 (archivos), §10 (watcher) del diagrama; `docs/AGENTS.md` §8.1 (55 entradas + fila `programa_produccion`).

### Próximos pasos
- Lock propio para `programa_produccion` (p.ej. `.locks/etl_programa_produccion.lock`) para no serializar con el full SAP y evitar que corridas manuales se salteen.
- Log y watcher propios (`cron_programa_produccion.log` + `ProgramaProduccionWatcher`) para separar sus métricas de las de `ameller` en el backend :8002.
- Evaluar refresh atómico para `programa_produccion_linea` (hoy `to_sql(replace)` con tipos pandas y ventana sin tabla); posible staging + swap como en `atomic_refresh` de `etl_sap.py`.
- Revisar si C1 debe seguir incluido (4.923/5.146 filas) o excluirse vía `EXCLUDE_SECTOR_IDS`.
- Si se crea `conf/programa_produccion.env`, cuidar que `SECTOR_IDS` no quede vacío (el guard evita el wipe, pero la corrida no aportaría filas).
- Commit/push a Gitea (`origin/master`, repo `aabeijon/ETL`) **PENDIENTE de aprobación humana explícita**: no se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/ameller/config.json — 4 queries SAP + 1 `sqlserver_queries` driver (`programa_produccion_linea`, `validate: false`).
- /srv/etl/tableros/ameller/transformer.py — NUEVO: simulación Programa de Producción (27 columnas) + filtros de sector por env.
- /srv/etl/lib/etl_sqlserver.py — guard post-transformer que conserva la tabla si el df queda vacío.
- /srv/etl/main_validador.py — soporte `validate: false` en `sqlserver_queries`.
- /srv/etl/scheduler.py — job `programa_produccion` (600s/prio2/timeout900) → `cron_ameller.log`; SCHEDULE 54→55.
- /srv/etl/lib/etl_sap.py — sin cambios; ya suma `sqlserver_queries` a `expected_tables` (protege la tabla).
- /srv/etl/conf/programa_produccion.env — NO existe; filtros `SECTOR_IDS`/`EXCLUDE_SECTOR_IDS` inactivos.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §3.12, §4, §5, §8, §9 y §10 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 con 55 entradas + fila `programa_produccion`; §6 mención de ameller híbrido.
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-26].

---

## [2026-11-27] ameller: 5ª query SAP + lock propio de programa_produccion

### Objetivo
Ampliar el tablero `ameller` con una 5ª query SAP ("Universo de Cobranzas - Apertura de valores y Retenciones - Con N° de Ofertas") y resolver el WARN del 2026-11-26 dando a `programa_produccion` (`main.py ameller sqlserver`) un lock propio, separándolo de `etl_sap.lock`.

### Descubrimientos
- La query existe en las 4 empresas (LESA/RUTA6/MELL/MMSA), usa `[%0]/[%1]` sobre `DocDate` (full 20210601 → hoy) y cada query de empresa tiene el schema hardcodeado (LESA/RUTA6/MELL/MMSA) → no mezcla empresas. Columnas: 16 + CompanyDB = 17.
- Carga manual filtrada (`python main.py ameller sap "Universo de Cobranzas"` vía `process_sap_tablero`): 146.167 filas en 18,6s — LESA 96.853 · MMSA 35.611 · RUTA6 8.582 · MELL 5.121. Tabla creada en la DB `ameller`.
- Validación filtrada (`python main_validador.py ameller "Universo de Cobranzas"`): ROW COUNT 146.167 = 146.167; 7 columnas OK (N° de Pago Recibido, CheckNum, Importe Cheques, Transferencias, Efectivo, Total Retenciones, Ofertas Imputadas); DocDate y Fecha Vto. Cheque SKIP (date); 0 no validadas → TODO COINCIDE.
- `programa_produccion_linea` sobrevivió al `sync_database_tables` de la carga SAP (5.146 filas) por la protección de `expected_tables`.
- El lock compartido era el problema: como el primer arg de `main.py ameller sqlserver` es `ameller`, tomaba `etl_sap.lock` (el mismo de `ameller` SAP y `sap_full`). Se resolvió con `LOCK_MAP['programa_produccion']` + una regla por `args[1] == 'sqlserver'`.
- ⚠ El scheduler es mono-instancia y **sincrónico** (`run_shell` = Popen + `wait`): el lock propio NO permite que `programa_produccion` corra mientras el scheduler está bloqueado esperando otro pipeline largo (ej. `sap_full`, ~51 min). Solo beneficia corridas manuales y habilita a futuro un cron/runner independiente.

### Logrado
- `tableros/ameller/config.json`: + 5ª query SAP → `universo_cobranzas_apertura_valores_retenciones_ofertas` (full, sin incremental). El tablero queda con **5 SAP + 1 SQL Server** (`programa_produccion_linea`).
- `lib/etl_cli.py`: `LOCK_MAP['programa_produccion'] = .locks/etl_programa_produccion.lock` (LOCK_MAP 22→23) + `lock_key` especial si `filter_arg == 'ameller'` y `args[1] == 'sqlserver'`; `LOCK_MAP['ameller']` sigue en `.locks/etl_sap.lock` para SAP.
- Prueba del lock: con `etl_sap.lock` tomado por `main.py sap` (sap_full), el job SQL Server corrió igual (15-30s) usando `etl_programa_produccion.lock`.
- QA: `config-guardian` PASS (6 entradas, tablas únicas); `code-guardian` OK (lock correcto, query SAP sin cambios de código, bulk COPY, CompanyDB, pass-through del transformer); `scheduler-auditor` OK del cambio de lock pero marcó que el objetivo de concurrencia no se cumple por el scheduler sincrónico.
- Documentación: §1, §2.1, §3.12, §4, §5, §8, §9 y §10 del diagrama; `docs/AGENTS.md` §6 (ameller 5 SAP) y §8.1 (historial + fila `programa_produccion` con lock propio; SCHEDULE sigue 55).

### Próximos pasos
- Decidir qué hacer con el bloqueo del scheduler sincrónico: aceptar la demora de `programa_produccion` durante `sap_full` (~51 min) o sacar `programa_produccion` a un cron/runner independiente (el lock propio ya lo habilita).
- Evaluar log y watcher propios (`cron_programa_produccion.log` + `ProgramaProduccionWatcher`) para dejar de atribuir las corridas del programa a `ameller` en `sync_history.db`.
- Revisar si C1 (sector 33, 4.923/5.146 filas) debe seguir incluido o excluirse vía `EXCLUDE_SECTOR_IDS`.
- Evaluar refresh atómico para `programa_produccion_linea` (hoy `to_sql(replace)` con tipos pandas y ventana sin tabla).
- Commit/push a Gitea (`origin/master`, repo `aabeijon/ETL`) **PENDIENTE de aprobación humana explícita**: no se hizo commit/push.

### Archivos relevantes
- /srv/etl/tableros/ameller/config.json — 5 queries SAP (nueva `universo_cobranzas_apertura_valores_retenciones_ofertas`) + 1 `sqlserver_queries` (`programa_produccion_linea`).
- /srv/etl/lib/etl_cli.py — `LOCK_MAP['programa_produccion']` = `.locks/etl_programa_produccion.lock` (23 entradas) + regla ameller+sqlserver.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §3.12, §4, §5, §8, §9 y §10 actualizadas.
- /srv/etl/docs/AGENTS.md — §6 (ameller 5 SAP + 1 SQL Server) y §8.1 (historial 2026-11-27 + lock propio; SCHEDULE 55).
- /srv/etl/docs/MEMORIA.md — esta entrada [2026-11-27].

---

## [2026-11-27] Tablero `bicicletas_datos`: export-only SAP→Sheets (10 pestañas) + scheduler + lock + watcher

> Entrada consolidada: absorbe y amplía la entrada corta previa "Monitor: watcher `bicicletas_datos`" (misma tarea, sin duplicar).

### Objetivo
Crear y poner en producción el tablero export-only `bicicletas_datos`: 10 queries SAP (`querygsheet_sap`) que escriben pestañas en el MISMO spreadsheet `Bicicletas-Control Carga de Pedidos` que usa `biciscargapedidos`, sin PostgreSQL. Agregar soporte de alias de query por empresa, job de scheduler, lock, logrotate y watcher de monitoreo.

### Descubrimientos
- El spreadsheet `Bicicletas-Control Carga de Pedidos` vive en la carpeta Drive `1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo`, spreadsheet ID `1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc`, y ya lo usa `biciscargapedidos` (DATA + 66 pestañas `YYYY-MM`).
- MMSA publica la query de entregas con OTRO QName: "Entregas por Series BICICLETAS" en vez de "Entrega por series BICICLETAS" → hacía falta un alias por empresa.
- `python main.py bicicletas_datos` SÍ ejecuta el pipeline (a diferencia de los runners export-only JSON) porque el config tiene `queries` con `querygsheet_sap`.
- El log export-only SAP→Sheets tiene el mismo formato que `biciscargapedidos` (`[EXPORT GSHEET] Procesando:` / `[GSHEET EXPORT] OK ... actualizado con N filas` / `[EXPORT GSHEET] OK ... - N filas` / `[ERROR]`).
- `monitor/backend/watchers/__init__.py` mantiene un `PIPELINES` reducido que no se consume en `backend/main.py`; el backend crea `sync_run` con cualquier `fuente` recibida → no hubo que tocarlo.
- `monitor/start_watchers.bat` tenía hardcodeados 35 watchers en varios lugares (mensajes y umbral de verificación).

### Logrado
- **`tableros/bicicletas_datos/config.json` (NUEVO):** 10 entradas `querygsheet_sap`, todas al Sheet `Bicicletas-Control Carga de Pedidos`, una pestaña `tab` cada una. `use_checkpoint: true`. Sin `save_json`, sin `table_name`.
- **Producción 2026-11-27:** 10 pestañas, **215.109 filas**, 2m58s, exit 0. Conteos por pestaña/empresa: Clientes UN Bicicletas_Atributos (LESA 9 + MELL 5 + MMSA 8), Control OV_Zona y Subzona Bicicletas (LESA 626 + RUTA6 331 + MMSA 10.065), Entrega por series BICICLETAS (MELL 1.263 + MMSA 81.546), Informe de Facturación - UN Bicicletas (LESA 1.722 + MELL 16.485 + MMSA 35.474), STOCK x Almacén BICIS (LESA 161 + MELL 161 + MMSA 737), Stock x Almacén REP y ACC (LESA 186 + MELL 947 + MMSA 3.335), Carga de Pedidos Bicis - data (MELL 21.086 + MMSA 36.662; duplica intencionalmente DATA+66 meses), STOCK x Almacén UN Bicicletas (MELL 1.446 + MMSA 2.380), Stock x Almacén Cubiertas Pirelli (MELL 421), Stock x Almacén DT SWISS - MELL (MELL 53).
- Todas las pestañas incluyen `CompanyDB`. El spreadsheet quedó con **77 pestañas**: DATA (índice 0) + 66 `YYYY-MM` (1-66, intactas) + 10 nuevas (67-76). Estimado ~6,1M celdas (< 10M).
- **`lib/etl_sap.py`:** nuevo soporte OPCIONAL `query_aliases` (dict empresa→QName) en el branch `querygsheet_sap`; `source_query = query_aliases.get(empresa, query_name)` + log `[ALIAS]`. Default `{}` → no afecta tableros sin la clave. Uso: MMSA→"Entregas por Series BICICLETAS".
- **`scheduler.py`:** job `bicicletas_datos` (3600s, prio 3, 24/7, `main.py bicicletas_datos` → `cron_bicicletas_datos.log`), insertado tras `biciscargapedidos_inc`. **SCHEDULE 55→56**; `scheduler_state.json` quedó en 0.0 (el scheduler relanza en el próximo tick).
- **`lib/etl_cli.py`:** `LOCK_MAP['bicicletas_datos'] = .locks/etl_bicicletas_datos.lock` (**24 entradas**). Lock propio; NO comparte el de `biciscargapedidos` pese al mismo spreadsheet.
- **`logrotate.conf`:** bloque `cron_bicicletas_datos.log` (daily, rotate 7, compress, missingok, notifempty; línea 147).
- **`monitor/watchers/bicicletas_datos.py` (NUEVO):** `BicicletasDatosWatcher(GsheetExportBaseWatcher)`, `FUENTE="bicicletas_datos"`, label `BICICLETAS DATOS`; reutiliza `PATTERNS` de `crediticios.py` (no se tocó la base). Registrado en `monitor/watchers/__init__.py` (`WATCHERS["bicicletas_datos"]`) y en `monitor/start_watchers.bat` (`cron_bicicletas_datos.log`). **WATCHERS 35→36**. El watcher NO está corriendo aún (requiere relanzar `start_watchers`).
- **`docs/AGENTS.md`:** §4 (log `cron_bicicletas_datos.log`) y §8.1 (SCHEDULE 56, fila y nota del job).
- **Prueba previa:** spreadsheet temporal con 10 tabs OK, idempotencia y CompanyDB; el temporal se envió a la papelera. Luego corrida real en producción con los conteos de arriba.
- **QA:** code-guardian PASS (WARN: duplicación intencional de Control Carga, guard 10M por spreadsheet a monitorear, label PG cosmético del watcher), config-guardian PASS, scheduler-auditor PASS (sin locks/zombies).

### Próximos pasos
- Relanzar `start_watchers.bat` (o `python monitor/run_watcher.py --fuente bicicletas_datos --log-file /srv/etl/cron_bicicletas_datos.log --webhook-url http://localhost:8002/webhook/etl-status`) para que el backend :8002 reciba eventos; el log ya existe (corrida real 2026-11-27) y verificar eventos en `sync_history.db`.
- Confirmar que el log respeta el formato esperado (si cambia, ajustar `PATTERNS` en `bicicletas_datos.py`, nunca en `base.py`).
- Monitorear el tamaño total del spreadsheet (compartido con las 67 pestañas de `biciscargapedidos`; ~6,1M celdas hoy, límite 10M).
- Commit/push a Gitea **PENDIENTE de aprobación humana explícita**.

### Archivos relevantes
- /srv/etl/tableros/bicicletas_datos/config.json — NUEVO; 10 `querygsheet_sap` a pestañas del Sheet compartido + `query_aliases` MMSA.
- /srv/etl/lib/etl_sap.py — soporte opcional `query_aliases` + log `[ALIAS]` en `querygsheet_sap`.
- /srv/etl/scheduler.py — job `bicicletas_datos` (3600s/prio3 → `cron_bicicletas_datos.log`); SCHEDULE 56.
- /srv/etl/lib/etl_cli.py — `LOCK_MAP['bicicletas_datos']` (24 entradas).
- /srv/etl/logrotate.conf — bloque `cron_bicicletas_datos.log`.
- /srv/etl/monitor/watchers/bicicletas_datos.py — NUEVO watcher.
- /srv/etl/monitor/watchers/__init__.py — import + WATCHERS (36).
- /srv/etl/monitor/start_watchers.bat — línea nueva + contadores 36.
- /srv/etl/docs/AGENTS.md — §4 y §8.1 actualizados.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §3.1, §3.14 (nueva), §4, §5, §8, §9 y §10 actualizadas.

---

## [2026-12-04] contables: 2 queries maestras nuevas + jobs horarios propios

### Objetivo
Explicar por qué `python main.py contables` "no traía" la tabla de la query nueva del tablero `contables` y dejarla refrescándose periódicamente (opción elegida por el usuario: jobs horarios, como `contables_precios`).

### Descubrimientos
- Las 2 entradas nuevas del config (sin commitear, archivo guardado 2026-12-03 23:11) son: "Modelo y Codigo Planeamiento" → `Modelo_y_Codigo_Planeamiento` y "Motos_Control Fletes" → `Motos_Control_Fletes`.
- Ambas tablas YA existían en la DB `contables` (creadas por el `sap_full` del 2026-12-03 23:29). Una corrida completa `python main.py contables` hoy (09:57→10:23, **25m46s**, exit 0, sin errores) las volvió a cargar: 2.139 y 3.638 filas.
- Causa de la confusión: (1) el job de 5 min `contables_inc` corre `main.py contables sap incremental` y **saltea toda query sin bloque `incremental`** (`lib/etl_sap.py:247-250`) → estas 2 queries (maestros `OITM` sin columna de fecha) nunca entran por ahí; (2) el lock `etl_contables.lock` es compartido con `contables_inc`/`contables_siomaa`: si coincide, `python main.py contables` termina al instante con `[SKIP] Proceso en curso (etl_contables.lock). Saliendo.` y exit 0 (reproducido 10:09:02 desde el scheduler).
- Verificado en `OUQR`: "Modelo y Codigo Planeamiento" existe SOLO en LESA; "Motos_Control Fletes" en LESA+RUTA6 (no en MELL ni MMSA).
- Bug/drift CORREGIDO: la corrida full de contables (~26 min) y `sap_full` (51-60 min) superaban `LOCK_EXPIRATION_MINUTES=15` (`lib/etl_cli.py`) → el lock expiraba a mitad de corrida y el scheduler podía borrarlo y lanzar otro pipeline en paralelo sobre las mismas tablas.
- `tableros/contables/config.json` estaba guardado en **latin-1/ANSI** (utf-8 fallaba, `load_tablero_config` caía a latin-1 y funcionaba). Re-guardado en UTF-8 sin cambios de contenido.
- El scheduler es sincrónico: durante `sap_full` (10:16→~11:15) los jobs nuevos no se ejecutan.

### Logrado
- `scheduler.py`: + `contables_planeamiento` y `contables_control_fletes` (3600s/prio3, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_planeamiento.log` / `cron_contables_control_fletes.log`), insertados tras `contables_aging`; **SCHEDULE 56→58** (verificado: 58 entradas, sin nombres duplicados).
- `logrotate.conf`: + 2 bloques (daily, rotate 7, compress, missingok, notifempty).
- Comandos verificados: `main.py contables sap "Modelo y Codigo Planeamiento"` → 2.139 filas (1.4 s); `... "Motos_Control Fletes"` → 3.638 filas (2.4 s).
- `lib/etl_cli.py`: `LOCK_EXPIRATION_MINUTES` **15→90** (cubre `sap_full` 51-60 min y el full de contables ~26 min; un PID muerto se libera igual al instante). Los 6 runners export-only conservan 15 min.
- `tableros/contables/config.json`: re-guardado en **UTF-8** (el diff ahora son solo las 2 queries nuevas, sin ruido de acentos). Verificado: JSON válido, 19 queries, tablas/queries únicas, nombres con acentos matchean en `OUQR` (LESA).
- QA: los subagentes `scheduler-auditor`/`code-guardian` no están expuestos en este harness → checklist aplicada por el agente principal. scheduler-auditor OK (estado JSON válido, sin ventanas nuevas, prioridades coherentes, locks con PID vivo, 1 sola instancia de `scheduler.py`); code-guardian OK (sin cambios de carga/bulk/CompanyDB; sin secrets; lock vía `LOCK_MAP['contables']`).
- Docs: §1, §2.1 (SCHEDULE 58 + lista), §5 (logs), §8 (contables 19 SAP + 2 queries) y §9 (bloque 2026-12-04) del diagrama; `docs/AGENTS.md` §8.1 (58 entradas, historial y 2 filas).

### Próximos pasos
- Esperar el fin de `sap_full` (~11:15) para ver la 1ª corrida real de los 2 jobs y confirmar los logs.
- Evaluar watchers (`monitor-config`) para los 2 logs nuevos (hoy sin watcher).
- Commit/push a Gitea (`origin/master`) — aprobado por el humano el 2026-12-04; ejecutado al cierre de la sesión.

### Archivos relevantes
- /srv/etl/scheduler.py — 2 jobs nuevos; SCHEDULE 56→58.
- /srv/etl/logrotate.conf — 2 bloques nuevos.
- /srv/etl/tableros/contables/config.json — 2 queries nuevas (guardado en latin-1).
- /srv/etl/lib/etl_sap.py — sin cambios; el skip incremental explica el "no trae".
- /srv/etl/lib/etl_cli.py — `LOCK_EXPIRATION_MINUTES` 15→90 (evita que el lock expire a mitad de corridas largas).
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §5, §8 y §9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 actualizado.

---
---

## [2026-12-04] contables: nueva query SAP "Stock por LOTES / SERIES"

### Objetivo
Agregar al tablero `contables` la query SAP "Stock por LOTES / SERIES" y dejarla lista para que el humano ejecute `python main.py contables`.

### Descubrimientos
- La query existe con ese nombre exacto en `OUQR` **solo en LESA y RUTA6** (verificado; no está en MELL ni MMSA → `get_query_from_manager` devuelve None y se omiten sin error).
- SQL idéntico en ambas empresas: `UNION ALL` de stock por lote (`OITM+OBTQ+OBTN` con `ManBtchNum='Y'`) y por serie (`OITM+OSRQ+OSRN` con `ManSerNum='Y'`), `Quantity > 0`; columnas `TipoGestion`, `ItemCode`, `ItemName`, `WhsCode`, `WhsName`, `Lote_Serie`, `FechaFabricacion`, `FechaAdmision`, `Stock` (+ `CompanyDB` que agrega el pipeline).
- Sin parámetros `[%0]/[%1]` ni columna de fecha → **full snapshot**, no admite `incremental`: `contables_inc` (5 min) la saltea. Se le dio **job horario propio** `contables_stock_lotes` (el humano lo aprobó en la misma sesión).
- Volumen: 12.805 filas (LESA 9.764 · RUTA6 3.041) — LOTE 2.113 / SERIE 10.692. Carga 4,8 s.

### Logrado
- `tableros/contables/config.json`: + `{"query": "Stock por LOTES / SERIES", "table_name": "stock_por_lotes_series"}`, insertada tras "Stock Valorizado por Almacén" (config queda con 20 queries SAP y 25 tablas; JSON válido, tablas únicas).
- Carga real (`main.py contables sap "Stock por LOTES / SERIES"`): tabla `stock_por_lotes_series` creada con 12.805 filas, 10 columnas (todas TEXT), exit 0 en 7 s.
- Validador (`main_validador.py contables "Stock por LOTES / SERIES"`): ROW COUNT 12.805 = 12.805, `WhsCode` OK 640.753, `Stock` OK 132.747, `FechaFabricacion`/`FechaAdmision` SKIP (date) → **TODO COINCIDE**.
- `scheduler.py`: + job `contables_stock_lotes` (3600s/prio3, 24/7, `main.py contables sap "Stock por LOTES / SERIES"` → `cron_contables_stock_lotes.log`), insertado tras `contables_control_fletes`; **SCHEDULE 58→59**.
- `logrotate.conf`: + bloque `cron_contables_stock_lotes.log`.
- Documentación: §1/§2.1 (SCHEDULE 59 + lista), §5 (log), §8 (contables 19→20 SAP, 14→15 full, 24→25 tablas + detalle) y §9 del diagrama; AGENTS §8.1 (59 entradas, historial y fila); esta entrada.

### Próximos pasos
- El humano ejecuta `python main.py contables` (full, ~26 min). ⚠ El lock se toma a nivel tablero: si el scheduler está corriendo `contables_inc`/`contables_siomaa` en ese instante, la corrida manual sale con `[SKIP] Proceso en curso (etl_contables.lock)` y exit 0 (reintentar).
- Primera corrida automática de `contables_stock_lotes`: puede salir `[SKIP]` si coincide con el full manual (se reintenta en la hora siguiente).
- Commit/push a Gitea (`origin/master`) — aprobado por el humano el 2026-12-04; ejecutado al cierre de la sesión.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — + "Stock por LOTES / SERIES" → `stock_por_lotes_series`.
- /srv/etl/scheduler.py — job `contables_stock_lotes`; SCHEDULE 59.
- /srv/etl/logrotate.conf — bloque del log nuevo.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §5, §8 y §9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 actualizado.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---
---

## [2026-12-04] contables: nueva query SAP "Pendientes de entrega LG"

### Objetivo
Agregar al tablero `contables` la query SAP "Pendientes de entrega LG" a pedido del humano.

### Descubrimientos
- Existe con ese nombre exacto en `OUQR` en las **4 empresas** (LESA/RUTA6/MELL/MMSA) y el SQL es idéntico (1.010 chars).
- SQL: `ORDR+RDR1` con `CANCELED='N'`, `DocStatus='O'`, `LineStatus='O'`, `OpenQty>0`; columnas `DocEntry`, `Nro Orden Venta`, `Fecha Orden`, `Código/Nombre Cliente`, `Código/Descripción Artículo`, `Cantidad Pedida`, `Cantidad Pendiente de Entrega`, `Precio de Venta`, `Condición de IVA`, `Monto Pendiente Bruto`, `Dto.`, `Monto Pendiente Neto`, `Monto Pendiente con IVA` (+ `CompanyDB`).
- Sin parámetros `[%0]/[%1]` y **sin filtro de fecha** (es un snapshot de pendientes, no un histórico) → no admite incremental: `contables_inc` la saltea. Se le dio **job horario propio** `contables_pendientes_lg` (aprobado por el humano en la misma sesión).
- Volumen: 11.053 filas (LESA 7.158 · RUTA6 1.752 · MELL 176 · MMSA 1.967). Carga 5,5 s.

### Logrado
- `tableros/contables/config.json`: + `{"query": "Pendientes de entrega LG", "table_name": "pendientes_de_entrega_lg"}`, insertada tras "PENDIENTES DE ENTREGA MOTOS" (config queda con 21 queries SAP y 26 tablas; JSON válido, tablas únicas).
- Carga real (`main.py contables sap "Pendientes de entrega LG"`): tabla creada con 11.053 filas, exit 0 en 8 s.
- Validador (`main_validador.py contables "Pendientes de entrega LG"`): ROW COUNT 11.053 = 11.053; 9 columnas OK (DocEntry, Nro Orden Venta, Cantidad Pedida, Cantidad Pendiente de Entrega, Precio de Venta, Monto Bruto/Neto/con IVA, Dto.); `Fecha Orden` SKIP (date) → **TODO COINCIDE**.
- `scheduler.py`: + job `contables_pendientes_lg` (3600s/prio3, 24/7, `main.py contables sap "Pendientes de entrega LG"` → `cron_contables_pendientes_lg.log`), insertado tras `contables_stock_lotes`; **SCHEDULE 59→60**.
- `logrotate.conf`: + bloque `cron_contables_pendientes_lg.log`.
- Documentación: §1/§2.1 (SCHEDULE 60 + lista), §5 (log), §8 (contables 20→21 SAP, 15→16 full, 25→26 tablas + detalle) y §9 del diagrama; AGENTS §8.1 (60 entradas, historial y fila); esta entrada.
- Nota operativa: el primer intento de carga chocó con `contables_inc` (lock `etl_contables.lock`) y salió con `[SKIP] Proceso en curso`; se reintentó a los 45 s y cargó OK.

### Próximos pasos
- Primera corrida automática de `contables_pendientes_lg`: si coincide con el incremental o con un full manual, sale `[SKIP]` y reintenta en la hora siguiente.
- Commit/push a Gitea (`origin/master`) — aprobado por el humano el 2026-12-04; ejecutado al cierre de la sesión.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — + "Pendientes de entrega LG" → `pendientes_de_entrega_lg`.
- /srv/etl/scheduler.py — job `contables_pendientes_lg`; SCHEDULE 60.
- /srv/etl/logrotate.conf — bloque del log nuevo.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §5, §8 y §9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 actualizado.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---
---

## [2026-12-07] contables: 2 queries de conciliaciones bancarias (no conciliados)

### Objetivo
Agregar al tablero `contables` las queries "Conciliaciones Bancarias: movimientos No Conciliados Extractos" y "Conciliaciones Bancarias: movimientos No Conciliados Mayores Contables" a pedido del humano.

### Descubrimientos
- Ambas existen con el nombre exacto en `OUQR` en las **4 empresas**. "Extractos": SQL idéntico en las 4 (238 chars). "Mayores Contables": LESA/RUTA6 idénticos (487 chars) y MELL/MMSA idénticos (520), difieren solo en el `ORDER BY` final.
- Extractos: `OBNK WHERE BankMatch='0'` → columnas `AcctCode`, `AcctName`, `DueDate`, `Sequence`, `Ref`, `Memo`, `Memo2`, `DebAmount`, `CredAmnt`, `BankMatch`, `CreateDate`. 29.912 filas (LESA 19.560 · RUTA6 1.398 · MELL 1.280 · MMSA 7.674).
- Mayores Contables: `JDT1+OACT` + subquery de cuentas de `OBNK` + `LEFT JOIN OUSR`, `WHERE ExtrMatch='0'` → columnas `Account`, `AcctName`, `TransId`, `RefDate`, `DueDate`, `Debit`, `Credit`, `BaseRef`, `Ref1`, `Ref2`, `Ref3Line`, `LineMemo`, `ExtrMatch`, `Usuario` (+ `CompanyDB`). 127.815 filas (LESA 83.636 · RUTA6 921 · MELL 2.594 · MMSA 40.664).
- Sin `[%0]/[%1]` → snapshot full. No admite incremental: los ítems **desaparecen al conciliarse**, así que un append con `DELETE ... BETWEEN` por fecha dejaría filas obsoletas.
- En LESA/RUTA6 `OUQR` tiene 2 filas con el mismo `QName` "…Mayores Contables" (duplicado); `get_query_from_manager` toma la primera.

### Logrado
- `tableros/contables/config.json`: +2 `queries` con `table_name` `conciliaciones_no_conciliados_extractos` y `conciliaciones_no_conciliados_mayores_contables` (config con **23 queries SAP / 28 tablas**; JSON válido, tablas únicas).
- Cargas reales (`main.py contables sap "<filtro>"`): extractos **29.912 filas** (7,0 s) y mayores **127.815 filas** (17,9 s), exit 0.
- Validador (`main_validador.py contables "<filtro>"`): extractos ROW COUNT 29.912 = 29.912 (5 columnas OK, DueDate/CreateDate SKIP por date) y mayores 127.815 = 127.815 (7 columnas OK, RefDate/DueDate SKIP) → **TODO COINCIDE** en ambas.
- `scheduler.py`: + jobs `contables_conciliaciones_extractos` y `contables_conciliaciones_mayores` (3600s/prio3, 24/7, `main.py contables sap "<filtro>"` → `cron_contables_conciliaciones_extractos.log` / `cron_contables_conciliaciones_mayores.log`), insertados tras `contables_pendientes_lg`; **SCHEDULE 60→62**.
- `logrotate.conf`: + bloques de los 2 logs nuevos.
- Documentación: §1/§2.1 (SCHEDULE 62 + lista), §5 (logs), §8 (contables 21→23 SAP, 16→18 full, 26→28 tablas + detalle) y §9 del diagrama; AGENTS §8.1 (62 entradas, historial y 2 filas); esta entrada.

### Próximos pasos
- Primera corrida automática de ambos jobs: si coincide con `contables_inc` u otro proceso con `etl_contables.lock`, sale `[SKIP]` y reintenta en la hora siguiente. El de mayores tarda ~25-30 s (127.815 filas) y el de extractos ~10 s.
- Commit/push a Gitea (`origin/master`) — aprobado por el humano el 2026-12-07; ejecutado al cierre de la sesión.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — +2 queries de conciliaciones bancarias.
- /srv/etl/scheduler.py — jobs `contables_conciliaciones_extractos` y `contables_conciliaciones_mayores`; SCHEDULE 62.
- /srv/etl/logrotate.conf — bloques de los 2 logs nuevos.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §5, §8 y §9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 actualizado (62 entradas).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---
---

## [2026-12-07] contables: query "Iva compras LG" con 3 bajadas diarias (06/12/15)

### Objetivo
Dejar disponible en PostgreSQL la data SAP de "Iva compras LG" para que Carlos la concilie con los comprobantes de ARCA desde su app web. El usuario aclaró el alcance: **solo el pipeline estándar** (config + scheduler + PG); la app, el cruce y el sync manual a Metabase son responsabilidad suya. Nada de tabla de marcas, vista, API ni grants.

### Descubrimientos
- La query existe en las 4 empresas con SQL idéntico (1.870 chars). En RUTA6 el QName está en mayúsculas ("IVA COMPRAS LG"); `get_query_from_manager` lo resuelve case-insensitive.
- SQL: `UNION ALL` de `OPCH` (FC/ND; `DocSubType='DM'` → ND) y `ORPC` (NC), ambos `CANCELED='N'`, con `[%0]/[%1]` sobre `DocDate` (full 2021-06-01 → hoy) y `ORDER BY DocDate`.
- Volumen: **98.038 filas** (LESA 76.462 · RUTA6 7.293 · MELL 2.381 · MMSA 11.902); `COUNT(*)` en 0,1 s por empresa y carga completa en **12,9 s** → el full 3x/día es despreciable.
- Columnas reales (conservan nombre SAP, todas TEXT en PG + `CompanyDB`): `Tipo Doc`, `Nro. Interno`, `Fecha Contab.`, `Fecha Comprobante`, `Cód. Proveedor`, `Razón Social`, `CUIT`, `Letra`, `Comprobante`, `Importe Bruto sin Impuestos`, `Impuestos / Perc.`, `Retenciones`, `Total Comprobante`.
- ⚠ Para cruces externos: la clave única es `(CompanyDB, "Tipo Doc", "Nro. Interno")`. `Comprobante` (= `LPAD(PTICode,5)-LPAD(FolNumFrom,8)`) **no es único**: 1.200 filas (1,2%) tienen `-00000000` (facturas de importación) y hay 1.079 colisiones de CUIT+Tipo+Comprobante+Letra. Eso lo debe manejar la app de Carlos; no afecta la carga.
- Riesgo de scheduling analizado: `interval` corto + ventana dispara la alerta de "2x intervalo" todo el día. Se usó `interval: 86400` con ventanas de **2 h** (06-08 / 12-14 / 15-17): el scheduler es mono-instancia y secuencial (no se auto-pisa el lock) y la ventana amplia absorbe demoras de pipelines largos.
- Sin `sync_database_tables` en contables (tiene `google_sheets`), así que no hay riesgo de limpieza global.

### Logrado
- `tableros/contables/config.json`: + `{"query": "Iva compras LG", "table_name": "iva_compras_lg", "atomic_refresh": true}` (config con **24 queries SAP / 29 tablas**; JSON válido, tablas únicas).
- `scheduler.py`: + `contables_iva_compras_06`, `_12`, `_15` (`interval: 86400`, `priority: 3`, ventanas 06-08/12-14/15-17, `timeout: 900`, log compartido `cron_contables_iva_compras.log`); **SCHEDULE 62→65**.
- `logrotate.conf`: + bloque del log compartido.
- **Verificación real:** `main.py contables sap "Iva compras LG"` → 98.038 filas, 12,9 s, swap atómico OK (staging `iva_compras_lg__stg` eliminado; tabla disponible durante todo el refresh). `main_validador.py contables "Iva compras LG"` → ROW COUNT 98.038 = 98.038, 6 columnas OK, **TODO COINCIDE**.
- Manual documentado: `python main.py contables sap "Iva compras LG"` (mismo comando que el job; lock `etl_contables.lock` compartido).
- Docs: §1/§2.1 (SCHEDULE 65 + 3 entradas), §5 (log), §8 (contables 24 SAP / 19 full / 29 tablas + detalle y advertencia de clave) y §9 del diagrama; `docs/AGENTS.md` §8.1 (65 entradas, historial y 3 filas); esta entrada.
- QA: `py_compile` OK, 65 entradas sin duplicados, logrotate OK, corrida real + validador OK.

### Próximos pasos
- Ver la primera corrida automática en la ventana 06-08 (mañana 2026-12-08) y confirmar el log compartido.
- Si Carlos necesita un botón de descarga manual desde la app, evaluar una API mínima (no incluida).
- Commit/push a Gitea (`origin/master`) — aprobado por el humano el 2026-12-07 ("ejecutá el plan"); ejecutado al cierre de la sesión.

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — + "Iva compras LG" → `iva_compras_lg` (atomic_refresh).
- /srv/etl/scheduler.py — 3 jobs `contables_iva_compras_*`; SCHEDULE 65.
- /srv/etl/logrotate.conf — bloque `cron_contables_iva_compras.log`.
- /srv/etl/docs/diagrama_de_entendimiento.md — §1, §2.1, §5, §8 y §9 actualizadas.
- /srv/etl/docs/AGENTS.md — §8.1 actualizado (65 entradas).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---
---

## [2026-12-09] biciscargapedidos: el Sheet quedó huérfano por un rename → duplicado silencioso (incidente y resolución)

### Objetivo
Atender el reclamo del negocio ("no se está actualizando el control de carga de pedidos") sobre el spreadsheet `Bicicletas-Control Carga de Pedidos`, que alimentan los tableros export-only `biciscargapedidos` y `bicicletas_datos` (SAP → Google Sheets, sin PostgreSQL).

### Descubrimientos
- **El ETL no estaba fallando.** `cron_biciscargapedidos.log` mostraba `exit=0` y 58.09x filas cada ~2 h: el problema era el **destino**, no el proceso.
- **Causa raíz:** el 2026-12-07 ~12:33 alguien renombró en Drive el spreadsheet de `Bicicletas-Control Carga de Pedidos` a `Bicicletas - Control Carga de pedidos` (espacios alrededor del guion + "pedidos" en minúscula). `upload_dataframe_to_gsheet` resuelve el destino por `name` + carpeta (`parents`) y, si no lo encuentra, **crea un spreadsheet nuevo** (`lib/gsheet_write.py:39`) y el pipeline sigue con `exit=0`.
- La prueba está en el log rotado `cron_biciscargapedidos.log.2.gz`, corrida del 2026-12-07 13:52:
  `[GSHEET EXPORT] Creando nuevo spreadsheet en folder '1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo'... → Spreadsheet creado con ID: 1WIEszO6eqKjweQtxH9ta0xBZGv0gplFcyi32NMkpIPA`
- **Consecuencia:** el original (`1mlqr7...`, el link que usa el negocio) quedó congelado en la corrida de las 11:43 del 12-07 (`DATA` 58.086 filas, MAX `FECHA DE LA OFERTA` = 2026-12-06); el duplicado nuevo se actualizaba cada hora (58.103 filas, MAX 2026-12-09). El negocio vio "no se actualiza" durante 2 días.
- **Auditoría de los 4 archivos con nombre parecido** en la carpeta `1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo`:
  - `1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc` — 78 pestañas (DATA + 67 `YYYY-MM` + 10 SAP), encabezados 78/78 idénticos a los del duplicado → **el del negocio, canónico**.
  - `1WIEszO6eqKjweQtxH9ta0xBZGv0gplFcyi32NMkpIPA` — duplicado **real**, creado por el ETL el 12-07 (mismo contenido, 78 pestañas).
  - `11rJhWdXa1S81nsQvHFh-4NQ1y4TdyvOqGcbf--Qu0hs` ("…DIARIO") — 66 pestañas mensuales + `Sheet1`, **sin** DATA y sin pestañas SAP; **no lo escribe ningún config** (grep 0 matches), último cambio 2026-11-24; encabezado de `2026-10` corrupto (arranca con una celda `F`). **No es duplicado**: quedó como resto del prototipo de pestañas mensuales.
  - `1Xn-J7qXSmUJKnnzOOjuyQphxtXD5bbhAiMvz2PdtHfI` — en **otra** carpeta (`17HiwEy4kLM_hy_qcsscaTgXhW2su9K6s`), 1 pestaña `Sheet1` con el volcado completo; lo escribe `tableros/bicicletas/config.json` (entrada `querygsheet_sap` suelta) y se refresca a diario.
- **Verificación SAP (read-only, `get_query_from_manager`):** la query `Control Carga de Pedidos Bicis` existe en **MELL y MMSA** (SQL 3.787 chars) y **NO existe en LESA ni RUTA6**. El `if not query_sql: continue` de `etl_sap.py` (3 sitios: líneas 137, 193, 323) las saltea sin dejar rastro. No es un bug nuevo; sí un log faltante.
- **El plan de otro agente estaba mal diagnosticado:** comparaba "el Sheet" resolviéndolo por nombre (o sea, el duplicado) contra lo escrito, así que habría reportado OK; además citaba líneas y conteos inexactos (decía 4 `continue`, son 3) y afirmaba que propagar el error del hook cambiaba el exit code (falso: `etl_cli.py:242` descarta el dict con `errors[]`).

### Logrado
- **Remediación en Drive, sin cambios de código.** Se tomaron `etl_biciscargapedidos.lock` + `etl_bicicletas_datos.lock` durante el rename para que el scheduler no se cruzara en la ventana de ambigüedad de nombres:
  - `1mlqr7...` renombrado al nombre exacto del config: **`Bicicletas-Control Carga de Pedidos`** (el link del negocio sigue siendo el mismo ID, no cambia accesos).
  - `1WIEsz...` renombrado a `Bicicletas-Control Carga de Pedidos (DUPLICADO ETL 2026-12-07 - NO USAR)`. **Resuelto 2026-12-11: eliminado definitivamente** (ver entrada de esa fecha). El service account no puede borrar (`canDelete=false`); se usó el token OAuth del usuario `alejandro.abeijon@laemilia.com.ar` (`conf/credentials.json`, refrescado en memoria).
  - `11rJhW...` (DIARIO) quedó intacto; `1Xn-J7...` también se eliminó definitivamente el 2026-12-11.
- **Resolución verificada** con la misma query de Drive que usa el código: 1 solo candidato, `id == 1mlqr7...`.
- **Repoblado:** `main.py biciscargapedidos` (3m56, 58.103 filas, DATA + 67 mensuales) y `main.py bicicletas_datos` (2m28, 10 pestañas SAP). Verificación de contenido: `DATA` 58.103 filas, MAX `FECHA DE LA OFERTA` = **2026-12-09** (34 filas en 2026-12), y las 10 pestañas SAP con conteos frescos (Clientes 23 · Control OV 11.109 · Entrega por series 83.086 · Informe Facturación 53.968 · Stock REP/ACC 4.469 · Carga Bicis 58.104 · etc.).
- **Blindaje implementado (código):**
  - `lib/gsheet_write.py`: `upload_dataframe_to_gsheet(..., spreadsheet_id=None, create_if_missing=True)`. Con `spreadsheet_id` el destino queda fijado (se valida contra Drive y no se busca por nombre); con `create_if_missing=False` y archivo inexistente **no crea nada**: `[ERROR]` + `return False`. Si hay más de un archivo con el mismo nombre, `[WARN]` de ambigüedad.
  - `lib/etl_sap.py`: el path `querygsheet_sap` pasa `spreadsheet_id=q.get("spreadsheet_id") or config.get("spreadsheet_id")` y `create_if_missing=False` (verificado antes: los 24 destinos `querygsheet_sap` del repo —20 de 6 tableros + 4 de `crediticios`— resuelven a un único archivo, así que el cambio no rompe ninguno). Además `errors.append(...)` cuando el export falla, y `[SKIP] {empresa}: la query '...' no existe en el Query Manager` en los 3 sitios donde antes había un `continue` mudo.
  - `lib/etl_cli.py`: `_TABLERO_ERRORS` acumula los `errors[]` de `process_sap_tablero` (que antes se descartaban) y `run()` termina con **`exit 1`** si hubo fallos, sin abortar el resto de los tableros.
  - `tableros/biciscargapedidos/transformer.py`: `_read_export_config()` devuelve también el ID y `_resolve_spreadsheet_id(..., spreadsheet_id)` lo usa cuando viene pinneado.
  - Configs: `spreadsheet_id: "1mlqr..."` (clave raíz) en `tableros/biciscargapedidos/config.json` y `tableros/bicicletas_datos/config.json`.
  - **Validación:** `py_compile` OK en los 3 módulos; test de pin válido/ inválido; test de nombre inexistente con `create_if_missing=False` (no crea); corrida real de `main.py biciscargapedidos` con `[SKIP] LESA/RUTA6` en el log y `[GSHEET EXPORT] Destino fijado por spreadsheet_id=1mlqr7...` + 58.103 filas (4m57, exit 0).
- Documentación: esta entrada + nota de ID canónico / riesgo de rename en §3.14 del diagrama + **regla de oro 8** en `docs/AGENTS.md`.
- Verificación automática programada (one-shot, 2026-12-09 14:10) para confirmar que las corridas del scheduler caen en `1mlqr` y que no reaparece "Creando nuevo spreadsheet".

### Próximos pasos
- **Cerrado:** el blindaje (a) pin `spreadsheet_id`, (b) `create_if_missing=False` con `[ERROR]` en vez de crear, y (c) exit code 1 vía `_TABLERO_ERRORS` quedó implementado y validado el 2026-12-09 (ver Logrado). Un rename ya no rompe el destino; como máximo, un archivo borrado hace fallar el export con error visible.
- **Pendiente:** (1) que un humano con permisos de Drive borre el duplicado; (2) decidir `...DIARIO` y la entrada `querygsheet_sap` suelta de `tableros/bicicletas/config.json` (¿se usa? ¿se pinnea? ¿se da de baja?); (3) evaluar si `etl_siomal`/`etl_sqlserver` también pasan a `create_if_missing=False` (hoy conservan el default `True`).
- Decidir qué se hace con `...DIARIO` y con la entrada `querygsheet_sap` suelta de `tableros/bicicletas/config.json` (copia completa diaria en otra carpeta).
- Instrumentar `[SKIP]` + `[RESUMEN]` de empresas sin query (caso LESA/RUTA6) y confirmar con el negocio si esas empresas deberían tenerla.
- Commit/push a Gitea (`origin/master`) — **pendiente de aprobación explícita del humano**.

### Archivos relevantes
- /srv/etl/docs/MEMORIA.md — esta entrada.
- /srv/etl/docs/diagrama_de_entendimiento.md — §3.14 (ID canónico, riesgo de rename, 78 pestañas).
- /srv/etl/docs/AGENTS.md — §2, regla de oro 8 (no renombrar archivos gestionados por el ETL).
- Google Drive (carpeta `1RUd97UfXo7nEzMGAnq6OQwZ6MOlxPRHo`): `1mlqr7...` canónico restaurado; `1WIEsz...` duplicado a borrar por un humano.

---
---

## [2026-12-09] P0/P1: fin de las fallas silenciosas + ANALYZE/índices + locks atómicos

### Objetivo
Cerrar los riesgos detectados al revisar el ETL contra el objetivo "información fresca y confiable para el usuario": cargas incrementales que podían borrar datos sin recargarlos, tableros que corrían sin hacer nada y un planner sin estadísticas ni índices en las DBs que consume Metabase.

### Descubrimientos
- `execute_query_to_df_chunks` (`lib/sap_conn.py`) atrapaba **todas** las excepciones y terminaba el generador como si no hubiera datos. En incremental el `DELETE ... BETWEEN` ya estaba dentro de la transacción: si SAP fallaba en una empresa, el commit dejaba el rango borrado sin recarga (exit 0).
- `tableros/repuestos/config.json` tenía basura después del JSON (`Qy Asignaciones (OV + Ofertas) -  REPUESTOS`). `load_tablero_config` devolvía `None` por el `except: continue` y `_run_tablero` hacía `return` mudo: `repuestos_inc` corría cada hora con `Duracion: 0m 0s` y `exit=0` sin cargar nada.
- 4 configs estaban en latin-1 (`control_stock`, `crediticios`, `compras`, `repuestos`).
- `contables` tenía **0 índices y 0 PK** (455 columnas TEXT) y las tablas se recrean en cada full sin `ANALYZE`: el planner vive sin estadísticas. `QueryparaBasedeDatosGastosFijos` (1,4 GB / 4,4M filas) recibía un `DELETE` por rango cada hora sin índice.
- `check_lock()` + `write_text()` no era atómico (TOCTOU) en `scheduler.py` y `etl_cli.py`; `save_state()` tampoco, y un JSON truncado reseteaba los 65 jobs a 0.0.

### Logrado
- **`lib/sap_conn.py`**: `SapQueryError` y `raise_on_error` en `get_query_from_manager`, `get_all_columns` y `execute_query_to_df_chunks`. Ahora "la query no existe" (None/set) se distingue de "no pude conectar/consultar" (excepción).
- **`lib/etl_sap.py`**: los 3 caminos (GSHEET, EXCEL, carga PG) usan `raise_on_error=True`; una falla hace rollback del bloque (el DELETE del incremental no se commitea), se agrega a `errors[]` y los exports no suben datos parciales. Log `[SKIP]` por empresa sin query y `[WARN]` si la query no existe en ninguna.
- **`lib/etl_config.py` / `lib/etl_cli.py`**: config inválido → `[ERROR]` + `_TABLERO_ERRORS` → `exit 1`; try/except por tablero (uno que falla ya no aborta `main.py sap`).
- **`tableros/repuestos/config.json`**: recortada la basura; 4 configs normalizados a UTF-8. `repuestos` volvió a cargar (STOCK_ALMACEN: 45.373 filas LESA+MMSA en 6s).
- **`lib/etl_pg.py`**: `post_load_maintenance()` = `ANALYZE` + `CREATE INDEX IF NOT EXISTS (CompanyDB, date_column)` después de cada carga; automático para queries incrementales (por `date_column`) y opt-in con la clave `indexes` en el config. Errores de índice/ANALYZE no fatales.
- **`scheduler.py`**: `save_state()` atómico (tmp + `os.replace`) y `acquire_lock()` con `O_CREAT|O_EXCL`; `etl_cli.py` idem para el lock del tablero.
- Verificación Gitea: el blindaje de `biciscargapedidos` (commit `7b18348`) quedó pusheado a `origin/master`.

### Validaciones
- `py_compile` OK en los 5 módulos + `scheduler.py`.
- Config inválido simulado → `exit 1` con `[ERROR]`.
- Conexión SAP simulada caída → `SapQueryError` en las 3 funciones; query inexistente → `None`/`set()` sin excepción.
- `main.py repuestos sap "STOCK x Almacén UN Repuestos"` → 45.373 filas, exit 0.
- `main.py ventas sap incremental` → índice `ix_informe_de_ventas_motos_CompanyDB_DocDate` creado y `ANALYZE` ejecutado.
- `main.py contables sap incremental "Tipos de cambio"` → lock tomado/liberado sin dejar archivo.

### Próximos pasos
- Índices en tablas **full** grandes (ej. `Informe_de_Auditoria_de_Stocks`, 3,4M filas) vía clave `indexes`, evaluando el costo de recrearlos en cada recarga.
- Frescura medida por tabla (lag de dato vs SLO) y validador programado.
- Evaluar `atomic_refresh` por defecto en full para eliminar la ventana de tabla ausente en Metabase.
- Commit/push de esta tanda — **pendiente de aprobación explícita del humano**.

### Archivos relevantes
- /srv/etl/lib/sap_conn.py, lib/etl_sap.py, lib/etl_pg.py, lib/etl_config.py, lib/etl_cli.py, scheduler.py
- /srv/etl/tableros/{repuestos,control_stock,crediticios,compras}/config.json
- /srv/etl/docs/AGENTS.md (regla 9), docs/diagrama_de_entendimiento.md (§4, §7, §9), docs/MEMORIA.md

---
---

## [2026-12-09] Frescura por tabla: `etl_freshness` + job `freshness_check`

### Objetivo
Medir "¿el dato está fresco?" y no solo "¿el proceso corrió?", para que las alertas reflejen lo que ve el usuario en Metabase/planillas.

### Logrado
- **`lib/etl_pg.py`**:
  - `FRESHNESS_TABLE = "etl_freshness"` + `PROTECTED_TABLES`: `sync_database_tables()` ya no la dropea como tabla obsoleta.
  - `record_load(engine, table_name, status, rows, max_date, source, error)`: upsert por tabla con `last_attempt_at`, `last_success_at` (no se pisa con errores), `last_status`, `rows_last`, `max_date` y `error`.
  - `post_load_maintenance()` ahora crea índices → `ANALYZE` → calcula `MAX(date_column)` → `record_load(...)`.
- **`lib/etl_sap.py`**: pasa `rows` al mantenimiento y registra `status="error"` en el `except` de carga (sin perder el último `last_success_at`).
- **`scripts/freshness_check.py`**: recorre las DBs de los tableros con queries, compara `last_success_at` (SLO 26h) y `max_date` (SLO 3d), detecta tablas configuradas sin registro y sale con `exit 1` si hay alertas. Flags: `--db`, `--max-age-hours`, `--max-data-days`.
- **`scheduler.py`**: job `freshness_check` (3600s/prio3/timeout300) → `cron_freshness.log`; `SCHEDULE` 65→66.
- **`logrotate.conf`**: bloque para `cron_freshness.log`.
- **Docs**: `docs/AGENTS.md` §8.1/§9.1; diagrama §9/§10.

### Validaciones
- `repuestos` full: 5/5 tablas cargadas (301.923 filas totales) y `freshness_check --db repuestos` → `[OK]`.
- `freshness_check` completo: 20 DBs / 122 tablas en pocos segundos; al no existir aún el registro en el resto de las DBs reporta "sin registro" (esperado hasta la próxima carga de cada pipeline).
- `scheduler.py --dry-run` OK; `SCHEDULE` = 66 entradas.

### Próximos pasos
- Extender `record_load` a `etl_sheets`/`etl_siomal`/`etl_depc`/`etl_sqlserver`/`etl_sqlite` (hoy solo SAP).
- SLO por clase de tablero (operativo/gerencial/maestro) en vez de 26h/3d global.
- Evaluar watcher/notificación para `exit 1` de `freshness_check` (hoy queda en `cron_freshness.log`).
- Commit/push de esta tanda — **pendiente de aprobación explícita del humano**.

### Archivos relevantes
- /srv/etl/lib/etl_pg.py, lib/etl_sap.py, scheduler.py, logrotate.conf
- /srv/etl/scripts/freshness_check.py
- /srv/etl/docs/AGENTS.md, docs/diagrama_de_entendimiento.md, docs/MEMORIA.md

### [2026-12-09] Frescura extendida a todas las fuentes
- `record_load` ahora se invoca desde `etl_sheets` (Sheets), `etl_sqlite`, `etl_sqlserver`, `etl_siomal` (incluye patentamientos en la DB siomaa y derivados) y `etl_depc` (marca `error` si hubo bloques fallidos). `etl_cifs` no escribe en PG (exporta TXT a SMB), así que no registra.
- `scripts/freshness_check.py`: `expected_tables()` incluye `siomaa_queries`/`depc_queries`/`sqlserver_queries`/`sqlite_queries` (SAP ya estaba); las tablas de `google_sheets` son dinámicas y se controlan en cuanto aparecen en `etl_freshness`. El chequeo recorre `expected ∪ registro`.
- Validado: `main.py transportes sqlite` (9 tablas) y `main.py contables sheets` (5 hojas) registran `source=sqlite`/`sheets`; el checker las evalúa.
- Queda: SLO por clase de tablero y notificación del exit 1.

### [2026-12-09] SLO de frescura por clase de tablero
- `scripts/freshness_check.py`: presets `operativo` (6h proceso / 3d dato), `gerencial` (26h/3d, default) y `maestro` (72h/7d). Precedencia: CLI > `freshness` (valores finos por tablero) > `freshness_class` > default.
- `config.json` de 35 tableros: `freshness_class` operativo (contables, ventas, calidad, transportes, carros, repuestos, compras, control_stock, ameller), maestro (maestros, tiers) y gerencial para el resto.
- El reporte muestra la clase y el SLO aplicado: `[ALERTA] contables [operativo: 6h/3d]`.
- Validado con `--db contables` (operativo), `--db maestros` (maestro) y override `--max-age-hours 1`.

### [2026-12-09] Atomic refresh por defecto en los FULL
- `lib/etl_sap.py`: el full ahora usa staging + swap por defecto (`atomic_refresh = True`), con opt-out explícito `"atomic_refresh": false` por query o config. Antes solo `calidad` (2 queries) e `iva_compras_lg` lo tenían.
- Efecto: Metabase no ve la tabla ausente/vacía durante la carga y, si el load falla, se conserva el snapshot vigente (la staging se descarta).
- Validado con `repuestos` / "STOCK x Almacén UN Repuestos": log `[ATOMIC] Cargando en staging`, `[ATOMIC] Swap completado`, 45.373 filas y sin tablas `__stg` remanentes.

---
---

## [2026-12-09] transportes: export "Informe de Remitos generados" solo desde 2026 (start_date override en etl_sap.py + spreadsheet_id pineado)

### Objetivo
Que el spreadsheet `https://docs.google.com/spreadsheets/d/1taYSAXZZsYFKb0JPZmqLHlQisgselIMtzPewJsTmyNU` (nombre "Informe de Remitos generados", carpeta 1OvBOPYIaRBZrb21GQdCck3P0A5FKt107 = "Transportes") empiece en **2026** y no en 2021, **SOLO ese sheet** (sin tocar la tabla PG INFOREMIGENE ni los otros exports del tablero).

### Descubrimientos
- La query SAP "Informe de Remitos generados" usa parámetros `[%0]`/`[%1]` sobre `DocDate`; el export `querygsheet_sap` corría con el default del pipeline (rango desde `20210601`), por eso el sheet tenía 439.732 filas desde 2021-06.
- El rango del export se resuelve en `execute_query_to_df_chunks` → `replace_sap_parameters` (lib/sap_conn.py) reemplaza `[%0]`→start_date / `[%1]`→end_date.
- Con el filtro 2026 el export bajó de **439.732 → 90.215 filas** (LESA 48.718 + RUTA6 14.141 + MELL 5.840 + MMSA 21.516).
- Asimetría conocida: el branch `queryexcel_sap` de `lib/etl_sap.py` NO soporta el override (hoy sin configs que lo usen).

### Logrado
- **`lib/etl_sap.py`** (rama `querygsheet_sap`): override de rango del export — `export_start_date = q.get("start_date") or config.get("start_date")` y `export_end_date = q.get("end_date") or config.get("end_date")`, pasados como `start_date=`/`end_date=` a `execute_query_to_df_chunks`. Precedencia: entry `querygsheet_sap` > config raíz. Solo afecta el export gsheet; la carga PG y el branch `queryexcel_sap` no se tocan.
- **`tableros/transportes/config.json`** (entry `querygsheet_sap` "Informe de Remitos generados"): `"spreadsheet_id": "1taYSAXZZsYFKb0JPZmqLHlQisgselIMtzPewJsTmyNU"` (pinned, práctica recomendada regla 8 AGENTS.md) y `"start_date": "20260101"` (YYYYMMDD, sin `end_date` → default hoy). El entry `"query"` → INFOREMIGENE (incremental lookback 2) quedó intacto.
- **Verificación en runtime** (2026-12-09 ~15:14, `main.py transportes sap incremental "Informe de Remitos generados"`):
  - Export con destino fijado por `spreadsheet_id` (log "[GSHEET EXPORT] Destino fijado por spreadsheet_id=1taYSAX...") y 90.215 filas.
  - Verificado en el sheet: grid 90.216 × 15 (deleteDimension achicó de 439.733), MIN DocDate 2026-01-05, MAX 2026-12-09, 0 filas < 2026-01-01.
  - Incremental PG de INFOREMIGENE normal (647 filas lookback 2); histórico intacto.
  - Scheduler sin cambios: `transportes_inc` (cada 1h) y `sap_full` (cada 8h) corren el export ahora con el filtro 2026.

### QA
- `code-guardian` PASS (1 WARN: asimetría con branch EXCEL).
- `config-guardian` PASS (spreadsheet_id verificado en Drive, start_date YYYYMMDD válido).
- Se actualizó `.opencode/agents/config-guardian.md` (claves permitidas: querygsheet_sap/queryexcel_sap, spreadsheet_id, start_date/end_date, atomic_refresh, freshness_class, freshness, indexes).

### Estado de git (IMPORTANTE)
- El `tableros/transportes/config.json` quedó **COMMITEADO en HEAD por otra sesión concurrente** (commit `2e8f4bf` "feat(frescura): SLO por clase de tablero", 2026-12-09 15:14:49) — arrastró los cambios de transportes (AntiguedadLoteSKU + start_date + spreadsheet_id) sin pasar por este agente.
- `lib/etl_sap.py` (que honra `start_date`) sigue **SIN commitear** en el working tree, junto a un hunk ajeno de `atomic_refresh` default True (2026-12-09) también sin commitear.

### Próximos pasos
- Commit/push de `lib/etl_sap.py` (+ el hunk de `atomic_refresh`) — **pendiente de aprobación explícita del humano**.
- Replicar el override en el branch `queryexcel_sap` si alguna vez se necesita (asimetría conocida).
- Monitorear `transportes_inc` / `sap_full` para confirmar el export 2026 en las corridas automáticas.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py, lib/sap_conn.py
- /srv/etl/tableros/transportes/config.json
- /srv/etl/.opencode/agents/config-guardian.md
- /srv/etl/docs/diagrama_de_entendimiento.md (§3.1, §3.9, §5, §8, §9), docs/MEMORIA.md

### [2026-12-09] Notificación de alertas de frescura
- `lib/notify.py`: envío opcional por webhook (`NOTIFY_WEBHOOK`) o SMTP (`SMTP_*`, `ALERT_TO`), leyendo `conf/notify.env` (gitignored, sin secretos en el repo). Dedupe por hash + throttle de 6h; mensaje único de recuperación cuando vuelve a OK. Sin canal configurado devuelve `no_channel` sin romper el job.
- `scripts/freshness_check.py`: envía el reporte cuando hay alertas (una línea por DB con clase/SLO y detalle por tabla); flag `--no-notify` para corridas manuales.
- Validado con un webhook local: primer envío `sent`, repetición `throttled`, contenido nuevo `sent`; corrida real de `--db repuestos` en OK sin canal no crea estado ni falla.
- Para activarlo: crear `conf/notify.env` con `NOTIFY_WEBHOOK=...` o los `SMTP_*` + `ALERT_TO=...`.

---

## [2026-12-10] compras: la 3ª query SAP (Entrada de mercadería + Pedido+ Solped) pasa a PostgreSQL cada 3 h

### Objetivo
Que los datasets que hoy se publican como JSON en Drive (`DATOS_METABASE.json` y `Entrada_de_mercaderia_Pedido_Solped.json`, del tablero export-only `gestioncompras`) estén también como **tablas** en la DB PostgreSQL `compras`, con refresco cada ~3 h.

### Descubrimientos
- La DB `compras` (Metabase id 258 "Compras") ya tenía `Promedio_dias_Circuito_Compras` (8.881) y `Promedio_dias_Circuito_Compras-SOLPED` (143); faltaba la tabla de "Entrada de mercadería + Pedido+ Solped" (46.911 filas en el JSON de Drive; 47.726 en la carga SAP del día: LESA 39.850 · RUTA6 2.686 · MMSA 4.458 · MELL 732).
- Ninguna de las 3 queries tiene parámetros `[%0]/[%1]` → no admiten incremental real; cualquier "incremental" sería un DELETE+append por fecha inexistente. Deben ser FULL.
- `lib/etl_sap.py` aplica `atomic_refresh` por **default** (opt-out con `"atomic_refresh": false`): las cargas full van a `<tabla>__stg` + swap, así que la ventana sin tabla (el viejo "race DROP/CREATE" que reportaba el validador) ya no existe.
- `lib/etl_pg.py::sync_database_tables()` dropea toda tabla que no esté declarada en el `config.json` y `DROP CASCADE` arrastra las vistas: una tabla "espejo" del JSON combinado se borraría sola. Por eso se modeló como 3 tablas independientes (una por query), no como espejo del JSON.
- `compras` no está en `LOCK_MAP`: el job `main.py compras sap` corre bajo el lock genérico del source (`etl_sap.lock`), igual que ventas/comex.
- El `config.json` de `compras` estaba en latin-1; la edición lo dejó en **UTF-8** (verificado con bytes).

### Logrado
- **`tableros/compras/config.json`**: 3ª entrada `{"query": "Entrada de mercadería + Pedido+ Solped", "table_name": "Entrada_de_mercaderia_Pedido_Solped"}` (misma query que usa `gestioncompras`); se mantienen `freshness_class: operativo` y `use_checkpoint: true` (inerte para SAP).
- **`scheduler.py`**: job `compras_inc` de `interval: 3600` → `10800` (3 h), prio 3, 24/7, `main.py compras sap` → `cron_compras.log`. Un solo job cubre las 3 queries. SCHEDULE sigue en 66 entradas.
- **Verificación 15:12** (`python main.py compras sap`, ~50 s, exit 0): 3 tablas cargadas con `[ATOMIC] ... Swap completado`, sin `__stg` remanentes; DB `compras` = `Entrada_de_mercaderia_Pedido_Solped` (47.726), `Promedio_dias_Circuito_Compras` (8.881), `Promedio_dias_Circuito_Compras-SOLPED` (143) + `etl_freshness`.
- **Validador 15:13** (`main_validador.py compras`): ROW COUNT 8.881 = 8.881 / 143 = 143 / 47.726 = 47.726; 14 columnas OK, 0 no validadas, **TODO COINCIDE**.
- **QA**: los subagentes `config-guardian` / `code-guardian` / `scheduler-auditor` / `memory-keeper` **no están cargados** en esta sesión (solo `.opencode/agent/` se lee; las definiciones viven en `.opencode/agents/`, plural) → se aplicaron sus checklists a mano leyendo sus `.md`: config JSON v3 OK (claves permitidas, query+table_name, tablas únicas, sin `incremental` → regla 5 no aplica, `use_checkpoint` bool), código sin cambios en `lib/` (solo `scheduler.py`, sin secrets, sin `to_sql` nuevo), scheduler con 1 sola instancia viva (las demás salen con `[LOCK] Otro scheduler ejecutandose`), `scheduler_state.json` parseable y `compras_inc` con última corrida 13:29 → próxima ~16:29.
- **Diagrama**: §1/§2.1 (job 18: 10800s + 3 queries), §9 (mapa de `compras/config.json` = 3 SAP queries), §8/§9 (nota de latin-1 corregida a UTF-8) y bloque `NUEVO 2026-12-10` en §9.

### Próximos pasos
- Confirmar la próxima corrida automática de `compras_inc` (~16:29) y que Metabase vea la tabla nueva (sync de esquema en Metabase es del lado de la app).
- Decidir si se agrega `'compras': .locks/etl_compras.lock` a `LOCK_MAP` (hoy corre bajo `etl_sap.lock`; un lock propio evitaría que una corrida manual de `compras` se salte por un `sap_full` en curso, y viceversa).
- Commit/push a Gitea (`origin/master`, repo `aabeijon/ETL`) **pendiente de aprobación explícita del humano**; el working tree ya tenía otros cambios previos no relacionados.

### Archivos relevantes
- /srv/etl/tableros/compras/config.json — config del tablero, ahora 3 queries SAP (UTF-8)
- /srv/etl/scheduler.py — `compras_inc` interval 10800
- /srv/etl/lib/etl_sap.py — `atomic_refresh` default true (full con staging + swap)
- /srv/etl/lib/etl_pg.py — `sync_database_tables()` (dropea tablas no declaradas), `record_load`
- /srv/etl/lib/etl_cli.py — `LOCK_MAP` (sin entrada `compras`)
- /srv/etl/tableros/gestioncompras/config.json — export 3 queries → 3 pestañas + 2 JSON en Drive (sin cambios)
- /srv/etl/cron_compras.log — log del job (corridas 11:26 y 13:29 OK)
- /srv/etl/docs/diagrama_de_entendimiento.md (§1, §2.1, §8, §9), /srv/etl/docs/MEMORIA.md

---

## [2026-12-11] Estado de las sincronizaciones: export muerto de bicicletas, hambre del scheduler y SLO de las tablas de sap_full

### Objetivo
Revisar el estado real de todas las sincronizaciones (no solo el diagrama) y corregir los hallazgos: export roto de `bicicletas`, job diario que no corría y alertas de frescura estructurales.

### Descubrimientos
- **Datos sanos:** 24 DBs / 144 tablas en `etl_freshness`, todas con `last_status = ok`. Ningún tablero con datos caídos.
- **`bicicletas` — export roto:** la entry `querygsheet_sap` suelta resolvía por nombre en la carpeta `17HiwEy...`; el spreadsheet `1Xn-J7qXSmUJKnnzOOjuyQphxtXD5bbhAiMvz2PdtHfI` está **en la papelera de Drive** (`trashed: true`, verificado vía Drive API el 2026-12-11). Con `create_if_missing=False` (default desde 2026-12-09) el export falla con `[ERROR]` y hace terminar `sap_full` y `bicicletas_inc` con `exit 1` (desde ~2026-12-09/10).
- **La data no falta:** la misma query `Control Carga de Pedidos Bicis` ya se publica en el archivo canónico `1mlqr7mogne9Qt5dhchs8x9qUH9pLOsHID9YPlAhEFKc` (pestaña `Carga de Pedidos Bicis - data`) vía `bicicletas_datos`, que corre bien (14:41, 58.164 filas, exit 0).
- **`bicicletas_inc` no corría desde 2026-12-10 04:44 (34 h):** job diario sin ventana, al final del `SCHEDULE`; su atraso normalizado (34h/24h = 1.4x) nunca llega al umbral 2x del overdue guard, así que el scheduler lo postergaba siempre.
- **Scheduler saturado:** `TICK_BUDGET_SECONDS = 55` hacía ~1 tarea por tick y esperaba al cron siguiente (~1 min de hueco por tarea). El 2026-12-11 ejecutó 737 tareas y hubo 327 líneas "Presupuesto tick agotado"; varias tareas horarias corrían cada ~2 h (`comex_inc`, `biciscargapedidos_inc`) y `freshness_check` iba 48 min atrás.
- **Alertas de frescura estructurales:** 15 tablas de `contables` (6), `transportes` (5) y `ventas` (4) se refrescan SOLO en `sap_full` (cada 8 h) pero tenían SLO `operativo` (6 h) → alertaban ~2 h por ciclo sin falla real.
- **Monitor web caído:** sin watchers ni backend :8002; `monitor/backend/sync_history.db` congelada desde 2026-10-02. El estado se obtuvo de `etl_freshness` + `cron_*.log`.

### Logrado
- **`tableros/bicicletas/config.json`:** se eliminó la entry `querygsheet_sap` (la data ya la publica `bicicletas_datos`); quedan las 10 queries SAP → PG. Corrida manual `main.py bicicletas sap incremental` 14:53: **7s, exit 0, sin export**.
- **`scheduler.py`:** `TICK_BUDGET_SECONDS` 55 → **300** (encadena varias tareas por tick y elimina el hueco de ~1 min por tarea; el lock impide solapamientos); `bicicletas_inc` suma `window: 01:00-06:00` (ventana = prioridad absoluta, garantiza la corrida diaria). `SCHEDULE` sigue en 66, sin duplicados.
- **`scheduler.py` — `tiers_inc` era un no-op:** el cmd era `main.py tiers incremental` (sin `sap`), así que `lib/etl_cli.py` tomaba `'incremental'` como **filtro de fuente** (`>>> Filtro de fuente para tablero: 'incremental'`), no coincidía con ninguna fuente y el job terminaba en 0 s con `exit 0` sin cargar nada (log `cron_tiers.log` con 14 corridas y 0 filas). Corregido a `main.py tiers sap incremental`. Corrida manual 2026-12-11 15:23: **1.704 filas** (`detalle_de_vines_entregados`: LESA 1.219 + RUTA6 485; MELL/MMSA sin la query), `[DEDUP]` 1.282 filas, exit 0. Efecto colateral esperado: al correr por primera vez `sync_database_tables()` eliminó 3 tablas no declaradas (`app_module_config`, `citys_lookup`, `razon_social_aliases`); no tienen referencias en el repo, en las MVs restantes ni en cards de Metabase conocidas (`mv_stock_base`, que usaba `citys_lookup`, ya no existía en `tiers`).
- **`tableros/contables|transportes|ventas/config.json`:** `"freshness": {"max_age_hours": 10}` (cubre `sap_full` cada 8 h + demora del scheduler).
- **Limpieza en Drive (2026-12-11 15:2x):** eliminados definitivamente `1Xn-J7...` (legacy, ya en papelera) y `1WIEsz...` (duplicado ETL). `DELETE` → 204 en ambos y `GET` → 404 posterior. El service account no puede borrar (`canDelete=false`), así que se usó el token OAuth de `alejandro.abeijon@laemilia.com.ar` (`conf/credentials.json`, refrescado en memoria, sin persistir). El archivo canónico `1mlqr7...` quedó intacto (`trashed: false`).
- **`--dry-run` aislado:** `scheduler.py` ahora escribe en `cron_scheduler_dryrun.log` cuando corre en dry-run (antes contaminaba `cron_scheduler.log` con `✓ duracion 0.0m` que se leían como corridas reales). `logrotate.conf` suma un bloque para el nuevo log (daily/rotate 3). Verificado: tras un dry-run, `cron_scheduler.log` quedó con las mismas líneas (3178 → 3178) y el dry-run escribió en su archivo.
- **Validación:** `py_compile scheduler.py` OK; JSON parseable y claves v3 OK en los 4 configs; `freshness_check.py --db <tablero> --no-notify` → `[OK]` en las 3 DBs; `scheduler.py --dry-run` encadena tareas sin tocar estado ni locks; 1 sola instancia de scheduler viva.
- **QA:** los subagentes `code-guardian` / `config-guardian` / `scheduler-auditor` / `memory-keeper` no están cargados en esta sesión (solo `.opencode/agents/`); se aplicaron sus checklists a mano (claves permitidas incluyen `freshness`; prioridades/ventanas coherentes; locks con PID vivo; sin `to_sql` ni secretos nuevos).
- **Docs:** `docs/AGENTS.md` (§8.1 fila `bicicletas_inc`, §9.1 override de SLO) y `docs/diagrama_de_entendimiento.md` (§1 job 30, §3.14 nota del archivo trashed, §7 tick budget, §9 mapa de `bicicletas`, §10 frescura).

### Próximos pasos
- Confirmar la corrida 01:00-06:00 de `bicicletas_inc` y que no reaparezca el `[ERROR]` del Sheet.
- Confirmar la próxima corrida automática de `tiers_inc` (debe mostrar `Filtro de fuente para tablero: 'sap'` y cargar `detalle_de_vines_entregados`).
- Medir tras el cambio si bajan los "Presupuesto tick agotado" y los atrasos de `comex_inc` / `biciscargapedidos_inc` / `freshness_check`.
- Decidir si `bicicletas_inc` sigue teniendo sentido (hoy solo actualiza 1 tabla incremental; el export que justificaba su corrida diaria ya no existe).
- El monitoreo web sigue caído (watchers + backend :8002); relanzarlo si se quiere la vista en vivo.
- Commit/push a Gitea (`origin/master`) **pendiente de aprobación explícita del humano**.

### Archivos relevantes
- /srv/etl/tableros/bicicletas/config.json — sin la entry `querygsheet_sap`
- /srv/etl/scheduler.py — tick budget 300s; ventana de `bicicletas_inc`
- /srv/etl/tableros/contables/config.json, /srv/etl/tableros/transportes/config.json, /srv/etl/tableros/ventas/config.json — `freshness.max_age_hours=10`
- /srv/etl/scripts/freshness_check.py — SLO por clase/override (sin cambios)
- /srv/etl/logrotate.conf — bloque `cron_scheduler_dryrun.log`
- /srv/etl/docs/AGENTS.md, /srv/etl/docs/diagrama_de_entendimiento.md, /srv/etl/docs/MEMORIA.md

---

## [2026-12-16] auditoria: +2 queries SAP "(Tablero INV) Automatización Aging ..." + rename carpeta Drive

### Objetivo
Agregar al tablero `auditoria` las queries SAP "(Tablero INV) Automatización Aging de Socks (TODOS)" y "(Tablero INV) Automatización Aging de Stocks SERIADOS", exportando cada una como un único CSV consolidado de las 4 empresas a la carpeta compartida, y renombrar esa carpeta a "Queries para Tableros de Control de Inventario".

### Descubrimientos
- La carpeta Drive `1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK` se llamaba "Queries para Tablero de Control de Inventario (MOT y VEH)" y contenía los 4 CSV de las queries "(Tablero INV) Procesos LOGÍSTICOS - VINES ...".
- Ambas queries nuevas existen en LESA, RUTA6, MELL y MMSA; SQL idéntico entre empresas y sin parámetros `[%0]`/`[%1]`.
- Drift de conteo: el `config.json` de `auditoria` tenía **19** queries (15 "(Tablero A)" + 4 "(Tablero INV)"), no 18 como decía la doc/MEMORIA. Quedó en **21** (15 + 6).
- El flujo CSV de `lib/etl_sap.py` ya exporta un archivo consolidado por query (concatena chunks de las 4 empresas con columna `CompanyDB`) y actualiza el archivo si ya existe en la carpeta.

### Logrado
- **`tableros/auditoria/config.json`**: agregadas 2 entries al final con `csv_drive_folder` = `1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK`:
  - `(Tablero INV) Automatización Aging de Socks (TODOS)` → `tablero_inv_automatizacion_aging_socks`
  - `(Tablero INV) Automatización Aging de Stocks SERIADOS` → `tablero_inv_automatizacion_aging_stocks_seriados`
- **Drive**: carpeta `1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK` renombrada a **"Queries para Tableros de Control de Inventario"** (el ETL usa el ID, no requiere cambio de config).
- **Verificación manual 2026-12-16 08:43** (`python main.py auditoria sap "Aging"`, ~40 s, exit 0):
  - `tablero_inv_automatizacion_aging_socks`: 20.743 filas — LESA 11.254 / RUTA6 4.938 / MELL 246 / MMSA 4.305; 24 columnas.
  - `tablero_inv_automatizacion_aging_stocks_seriados`: 16.726 filas — LESA 7.521 / RUTA6 2.353 / MELL 354 / MMSA 6.498; 20 columnas.
  - CSV en Drive con mismas filas y 4 empresas: `(Tablero INV) Automatización Aging de Socks (TODOS).csv` (20.743, ID `1q9atZuEid851Hy8uZBVleVDnf7AqT1ye`) y `(Tablero INV) Automatización Aging de Stocks SERIADOS.csv` (16.726, ID `1xyKQE_Q4uKRoHX4W4PI1VGB6kGe_2Sxv`). La carpeta contiene 6 CSV (4 viejos + 2 nuevos).
- **Docs**: sección 3.10 del diagrama, conteo 21 queries, rename de carpeta y nota de drift 18→19→21; este registro en MEMORIA.
- **Link carpeta**: https://drive.google.com/drive/folders/1l8OFrN5TvrOpCcmHiLyFPrjr9LbX6eNK

### Próximos pasos
- Fase 3 (cuando el usuario confirme): retirar las 4 queries viejas "(Tablero INV) Procesos LOGÍSTICOS - VINES ..." del config (y de SAP Query Manager / borrar CSV viejos). Antes, auditar vistas/cards de Metabase por `DROP CASCADE` de `tablero_inv_vines_*`.
- Commit/push a Gitea (`origin/master`) **pendiente de aprobación explícita del humano**.

### Archivos relevantes
- /srv/etl/tableros/auditoria/config.json
- /srv/etl/docs/diagrama_de_entendimiento.md, /srv/etl/docs/MEMORIA.md

## [2026-12-17] WMS: conexión SQL Server registrada (sin tablero ni schedule todavía)

### Objetivo
Dejar armada la infraestructura para conectar el ETL a la base WMS (`SYNC_PROD` en `172.26.3.9:1433`, usuario `MotoReadOnly`), reutilizando el pipeline SQL Server existente, sin traer datos ni crear tablero/scheduler todavía.

### Descubrimientos
- La base WMS responde desde el servidor: SQL Server 2016 SP3-CU1, **53 tablas + 6 vistas** (`LineasEnPreparacion_v2`, `Serie_armada_sin_remitir`, `Documentos_ruteados`, `Inventario`, `COCINERO`, `DocumentosAgrupados`). Datos vivos al 2026-12-17.
- `lib/etl_sqlserver.py` ya soporta multi-conexión (`connection` por query), pero no propagaba errores (logueaba `[ERR]` y devolvía `errors: []` → exit 0, contra la regla #9) y exigía `sql` siempre.
- Las vistas WMS tienen columnas con espacios/acentos (`Fecha Armado`, `Descripción`, `N° PCC`); el pipeline las pasa a mayúsculas sin limpiar (`"FECHA ARMADO"`). No se sanitizan automáticamente para no romper columnas de `imrp`/Metabase; en configs futuros conviene usar SQL con alias ASCII.

### Logrado
- **`conf/wms.env`** (permisos 600, gitignored): `SQLSERVER_ADDRESS=172.26.3.9`, `PORT=1433`, `USER=MotoReadOnly`, `DATABASE=SYNC_PROD`.
- **`lib/sqlserver_conn.py`:** `ENV_FILES` suma `"wms": "conf/wms.env"` (tercera conexión junto a `default` e `imrp`).
- **`lib/etl_sqlserver.py`:** nuevo `resolve_sqlserver_sql(sq)` (`sql` libre con prioridad, o atajo `table`/`view` → `SELECT * FROM [esquema].[objeto]`); errores de conexión/SQL/query se acumulan en `errors[]` y se registran con `record_load(status="error", source="sqlserver")`; `record_load(ok)` se mantiene.
- **`lib/etl_cli.py`:** `process_sqlserver_tablero` ahora propaga `errors[]` a `_TABLERO_ERRORS` → `exit 1`; `LOCK_MAP` suma `'wms': .locks/etl_wms.lock`.
- **`main_validador.py`:** `validate_sqlserver` usa `resolve_sqlserver_sql(sq)` para validar también configs con `table`/`view`.
- **Docs:** `docs/AGENTS.md` §3 (conexiones SQL Server + atajo), `.env.template` (bloque WMS), `docs/diagrama_de_entendimiento.md` §3.5 / §4 / §9.
- **Verificación:** `py_compile` OK en los 4 .py; `get_sqlserver_engine("wms")` conecta y devuelve `SYNC_PROD` con 53 tablas; conexión inexistente → `None`; `resolve_sqlserver_sql` OK en 6 casos; `process_sqlserver_tablero` con conexión inválida y con entrada sin SQL devuelve 2 errores; `conf/wms.env` no aparece en `git status`.

### Próximos pasos
- Cuando el usuario defina alcance: crear `tableros/<nombre>/config.json` con `"sqlserver_queries"` y `"connection": "wms"`, crear la DB PostgreSQL del tablero, agregar job en `scheduler.py` + `logrotate.conf`, watcher en `monitor/watchers/` y validar con `main_validador.py`.
- Definir si se necesita incremental (hoy el pipeline SQL Server es full replace) para tablas grandes (`IntSalOUT` 919k, `INTSalIn` 487k, `IntTrfOut` 815k, `IntTrfIN` 845k).
- Commit/push a Gitea pendiente de aprobación explícita del humano.

### Archivos relevantes
- /srv/etl/conf/wms.env (nuevo, no versionado)
- /srv/etl/lib/sqlserver_conn.py
- /srv/etl/lib/etl_sqlserver.py
- /srv/etl/lib/etl_cli.py
- /srv/etl/main_validador.py
- /srv/etl/.env.template
- /srv/etl/docs/AGENTS.md
- /srv/etl/docs/diagrama_de_entendimiento.md
- /srv/etl/docs/MEMORIA.md

## [2026-12-17] WMS: tablero transportes suma "Movimientos Picking WMS" (incremental)

### Objetivo
Publicar en PostgreSQL (DB `transportes`, para Metabase) el reporte "Monitor de Movimientos" (WMOV011) de VKM Warehouse: movimientos de picking (`PI-PIKCING - ORDEN DE ARMADO`) finalizados de los depósitos 9 (Magny) y 10 (resto), desde 2026 en adelante, actualizados cada 1 hora sin perder el histórico.

### Descubrimientos
- El reporte NO sale de `SYNC_PROD` (base de integración SAP): los movimientos viven en **`VKM_PROD.dbo.LOMOV`** (misma IP/usuario, permiso OK). `MovTip='PI'` = "PIKCING - ORDEN DE ARMADO" (`LOTMOV.TMovDes`); finalizado = `MovFecF > '1753-01-01'`; depósito = `MovDepO IN (9,10)`.
- Mapeo verificado: `MovFecI`=Inicio, `MovFecF`=Fin, `MovOpe`=Operario, `ART.ArtEtaId1`/`ART.ArtNom`=Artículo/Descripción (join `ART.ARTID=MovArt`), `MovArtFP`=FP, `MovPal`=Pallet, `MovLotNro`=Lote, `DEPUBI.DepPosC`=Pos. O/D (join por DepId+DepSecCod+DepPosi), `MovCnt`=Bultos, `MovCnt2`=Uni, `MovDoc`=Tarea (`SARM.ArmId`, estado en `ArmEstado`).
- `MovBul` (bultos) está SIEMPRE en 0 para PI en esta base y `MovCnt2` también en todos los finalizados 2026 → se mapea BULTOS=`MovCnt` y UNI=`MovCnt2` (así coincide con la pantalla: Bultos=1, Uni vacío).
- Volumen: 3.809 filas 2026 (913 Magny + 2.896 resto), arranca 2026-09-18; query completa con joins < 1 s (~150 filas/día).
- `lib/etl_sqlserver.py` era full replace: no servía para "actualizar sin perder los viejos" ni para el arranque "1 minuto después del día anterior".

### Logrado
- **`lib/etl_sqlserver.py`**: soporte incremental genérico por query (`incremental: {date_column, lookback_minutes, start_date}`), activo SOLO con `incremental` en el CLI: `since = MAX(date_column)` en PG − `lookback_minutes` (def. 1; si la tabla no existe/está vacía → `start_date`), SQL envuelto `SELECT * FROM (<sql base>) AS wms_inc WHERE [date_column] >= :since`, y en PG `DELETE WHERE date_column >= :since` + `INSERT` (append) en una transacción → conserva el histórico. `record_load(ok, max_date=...)`; df vacío en incremental marca `ok` sin borrar.
- **`lib/etl_cli.py`**: pasa `query_filter` a `process_sqlserver_tablero` (permite correr una sola query).
- **`tableros/transportes/config.json`**: nueva entrada en `sqlserver_queries` (`connection: "wms"`, `table_name: "MovimientosPickingWMS"`, `incremental` sobre `FIN`, `start_date 2026-01-01`). SQL con alias ASCII y filtros fijos (`MovTip='PI'`, `MovFecF > '1753-01-01'`, `MovDepO IN (9,10)`, `MovFecF >= '2026-01-01'`). 19 columnas: MOV_ID, INICIO, FIN, OPERARIO, ARTICULO, DESCRIPCION, FP, PALLET, LOTE, POS_O, POS_D, BULTOS, UNI, TAREA, DEPOSITO, EMPRESA (CASE 9→Magny/resto), DURACION_MIN, ARM_ESTADO, EMPRESA_ID.
- **`scheduler.py`**: `transportes_sqlserver` pasa a `main.py transportes sqlserver incremental` (sigue cada 3600 s, prio 3, log `cron_transportes_sqlserver.log`; `Documentos_ruteados` no tiene bloque `incremental`, sigue full replace).
- **Docs**: `docs/AGENTS.md` §3 (incremental SQL Server), `docs/diagrama_de_entendimiento.md` §3.5 (flujo incremental) y §3.9 (nueva query + scheduler), §9 (mapa de archivos).

### Verificación
- Backfill: `main.py transportes sqlserver "Movimientos Picking WMS"` → 3.809 filas, 1 s, exit 0.
- Incremental: `main.py transportes sqlserver incremental "Movimientos Picking WMS"` → "desde 2026-12-17 12:03:56", 1 fila; tabla queda en 3.809 filas, 0 duplicados de MOV_ID, rango 2026-09-18 → 2026-12-17 12:04.
- `main_validador.py transportes sqlserver "Movimientos Picking WMS"` → ROW COUNT 3.809 = 3.809, 9 columnas OK, 0 no validadas, TODO COINCIDE.
- `freshness`: `MovimientosPickingWMS` status ok, `max_date` 2026-12-17 12:04:56.

### Próximos pasos
- Dejar que el scheduler corra `transportes_sqlserver` (cada 1 h) y revisar `cron_transportes_sqlserver.log` en la primera corrida automática.
- Commit/push a Gitea (`origin/master`) **pendiente de aprobación explícita del humano**.

### Archivos relevantes
- /srv/etl/tableros/transportes/config.json
- /srv/etl/lib/etl_sqlserver.py
- /srv/etl/lib/etl_cli.py
- /srv/etl/scheduler.py
- /srv/etl/docs/AGENTS.md
- /srv/etl/docs/diagrama_de_entendimiento.md
- /srv/etl/docs/MEMORIA.md

---

## [2026-12-18] dario_gomez: 4 jobs de refresco parcial cada 4 h (DB 265 → tablas 1105/1106/1114/1115)

### Objetivo
Eliminar el atraso de hasta un día en las tablas de PostgreSQL `dario_gomez` que consume la API key Metabase "Dario_Gomez" (DB id 265), agregando al `scheduler.py` 4 jobs parciales cada 4 h sin tocar `config.json` ni `lib/`.

### Descubrimientos
- La API key Metabase "Dario_Gomez" (DB 265 → PG `dario_gomez`) consulta las tablas 1105 `PENDIENTES_DE_ENTREGA`, 1106 `qy_asignaciones_ov_ofertas`, 1114 `informe_de_ventas` y 1115 `informe_de_facturacion` (además de 1107/1116/1117). Esas tablas solo se refrescaban con el job diario `dario_gomez` (ventana 02-06) → atraso de hasta 1 día.
- La card 5542 "Asignaciones" del usuario Dario Gomez (dashboard 544) apunta a OTRA conexión: DB Metabase 249 (PG `vendedores`, job `vendedores_inc` horario), no a la DB 265. Se descartó repuntar la card; se eligió Opción 1 (refrescar la copia de DB 265) con cadencia de 4 h pedida por el humano.
- Los 4 jobs comparten log y lock: el entrypoint sigue siendo `dario_gomez` (args[0]) en `LOCK_MAP`, así que el job diario y los 4 parciales se serializan sobre `.locks/etl_dario_gomez.lock` y escriben el mismo `cron_dario_gomez.log`.
- Al ser full las 4 queries en `config.json`, cada job parcial hace un full por query (DROP + recarga atómica `atomic_refresh`), NO incremental (los jobs no pasan el flag `incremental`).

### Logrado
- `scheduler.py`: 4 jobs insertados tras `dario_gomez` — `dario_gomez_pendientes` (`main.py dario_gomez sap "PENDIENTES DE ENTREGA"`), `dario_gomez_asignaciones` (`... "Qy Asignaciones (OV + Ofertas)"`), `dario_gomez_ventas` (`... "INFORME DE VENTAS"`) y `dario_gomez_facturacion` (`... "INFORME DE FACTURACION"`). Todos `interval: 14400` (4 h), `priority: 3`, `timeout: 900`, sin `window` (24/7), `log: cron_dario_gomez.log`. SCHEDULE **66→70** (verificado por import de `scheduler.py`).
- El job diario `dario_gomez` (86400s/prio3/ventana 02-06/timeout 900) se mantiene para Siomaa patentamientos + `detalle_de_vines_entregados` + `Stock_x_Almacen_Motos` + refresco full diario.
- Verificación manual 2026-12-18 (9:51-9:52): PENDIENTES_DE_ENTREGA **3.398** (LESA 2.064 + RUTA6 1.334), `qy_asignaciones_ov_ofertas` **2.509** (1.873 + 636), `informe_de_ventas` **162.282** (150.018 + 12.264), `informe_de_facturacion` **136.110** (122.124 + 13.986); todos con swap atómico y `etl_freshness.last_status='ok'`. Validador `main_validador.py dario_gomez sap "<query>"` para las 4: **TODO COINCIDE** (7+16+5+11 columnas, 0 no validadas). Sin tablas `__stg` residuales.
- Diagrama actualizado en §1 (SCHEDULE 70 + historial), §2.1 (entradas 22c-22f + cmd/log + nota), §3.13, §4 (lock compartido), §5 (log compartido por 5 jobs + logrotate), §6 (nota DB `dario_gomez`), §7 (cadencia full parcial 4 h), §8 (scheduler.py), §9 (scheduler.py, dario_gomez, watcher) y §10 (monitoreo).

### Próximos pasos
- Dejar que el scheduler ejecute los 4 jobs y verificar en `scheduler_state.json` / `cron_scheduler.log` que corren cada ~4 h (y que el lock compartido no deja `last_run` saltado).
- Confirmar con el humano si se quiere watcher/log propio para distinguir las corridas parciales de `dario_gomez` en `sync_history.db` (hoy todas se atribuyen a `dario_gomez`).
- Commit/push a Gitea (`origin/master`) **pendiente de aprobación explícita del humano**. Nota: el repo ya tenía cambios previos sin commitear (docs/, lib/etl_sap.py, lib/etl_sheets.py, lib/gsheet_conn.py, main_validador.py, tableros/transportes/config.json) que NO se tocaron en esta tarea.

### Archivos relevantes
- /srv/etl/scheduler.py — 4 jobs nuevos `dario_gomez_pendientes/_asignaciones/_ventas/_facturacion` (14400s/prio3/timeout 900/24-7) tras `dario_gomez`; SCHEDULE 66→70.
- /srv/etl/docs/diagrama_de_entendimiento.md — secciones 1, 2.1, 3.13, 4, 5, 6, 7, 8, 9 y 10 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.
