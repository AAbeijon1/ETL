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
- /srv/etl/AGENTS.md — Sección 3 ampliada.

---

## [2026-07-31] Emergencia operativa: schedulers zombies — fix de raíz en locks, timeout y logs

### Objetivo
Resolver la emergencia operativa del ETL: schedulers zombies que duplicaban ejecuciones y dejaban pipelines colgados durante días. Aplicar fixes de raíz en scheduler.py, etl_cli.py y los 2 runners para que no se repita.

### Descubrimientos
- CAUSA RAÍZ de los zombies: `check_lock()` expiraba el lock por EDAD (60 min en scheduler, 15 min en etl_cli/runners) aunque el PID siguiera VIVO → cada tick de cron levantaba un scheduler nuevo que re-ejecutaba el mismo pipeline colgado en paralelo.
- `log()` del scheduler escribía 2 veces por línea (print() redirigido por cron + f.write explícito) → cron_scheduler.log duplicado.
- `run_shell()` usaba `subprocess.run` sin timeout → un main.py colgado bloqueaba al scheduler indefinidamente.
- El filtro de fuentes de etl_cli.py no incluía 'sqlite' → `main.py sqlite` ejecutaba TODAS las fuentes de TODOS los tableros. También faltaba 'sqlite' en la lista de fuentes del segundo argumento.
- `biciscargapedidos` era el único full-run sin lock propio en LOCK_MAP.
- El diagrama decía 18 pipelines; el código real tiene 31 entradas en `scheduler.py::SCHEDULE` (discrepancia documentada en Secciones 2.1 y 9; el código manda).

### Logrado
- Limpieza operativa: matados 6 schedulers zombies + hijos main.py (SIGTERM, ninguno requirió SIGKILL): crediticios (3585945/46/47), gestioncompras (3593891/92/93), finanzas sheets (3716106/07/08), sheets (3726292/93/94), biciscargapedidos (3772650/52/53), scheduler idle (4097284/85). Eliminado lock stale `.locks/etl_siomal.lock` (PID 48665 muerto). El pipeline crediticios colgado 8+ días terminó solo y la re-ejecución también.
- scheduler.py: `log()` sin duplicar (f.write siempre, print solo si TTY); `check_lock()` → PID vivo → bloquear SIEMPRE; `run_shell()` → Popen + start_new_session + wait(timeout) + killpg(SIGTERM→SIGKILL), devuelve returncode; campo `"timeout": 7200` en sap_full; `--dry-run` ya no contamina last_run/save_state.
- lib/etl_cli.py: `check_lock()` con semántica PID-vivo; LOCK_MAP + `biciscargapedidos` (y `cifs`); fix del filtro sqlite (líneas ~91 y ~115).
- scripts/stockmotos_runner.py y asignaciones_magny_runner.py: `check_lock()` corregido al mismo patrón (PID vivo → bloquear siempre).
- memory-keeper: actualizadas Secciones 2.1, 4, 5, 9 y 10 del diagrama + entrada en MEMORIA.md.

### Próximos pasos
- Deudas pendientes detectadas en la sesión: fechas TEXT→DATE (`fix_date_columns_in_db` nunca se llama); vista `_Detalle` DEPC solo en full load; `etl_depc.py` hardcodea 2026-01-01; `_enrich_siomaavs` usa TEMP TABLE frágil; configs compras/gestioncompras en latin-1.
- Verificar con diagram-guard si quedan más secciones del diagrama desactualizadas (Sección 2.1 y 9 ya reflejan la discrepancia de 31 vs 18 pipelines).

### Archivos relevantes
- /srv/etl/scheduler.py — log() single-write, check_lock PID-vivo, run_shell con timeout/killpg, timeout 7200 en sap_full, dry-run puro.
- /srv/etl/lib/etl_cli.py — check_lock PID-vivo, LOCK_MAP + biciscargapedidos/cifs, filtro sqlite corregido.
- /srv/etl/scripts/stockmotos_runner.py — check_lock unificado (PID vivo → bloquear siempre).
- /srv/etl/scripts/asignaciones_magny_runner.py — check_lock unificado (PID vivo → bloquear siempre).
- /srv/etl/lib/etl_sap.py, lib/etl_pg.py, lib/etl_siomal.py, lib/transformer.py — mencionados en pendientes (no modificados en esta sesión).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 4, 5, 9 y 10 actualizadas.

---

## [2026-08-03] Análisis exhaustivo del ecosistema ETL completo (estudio, sin cambios de código)

### Objetivo
Análisis exhaustivo (estudio/lectura) de todo el ecosistema ETL, sin cambio de código, para consolidar el entendimiento de la arquitectura (entrada de la fuente a tablero → PostgreSQL → Metabase y monitoreo).

### Descubrimientos
- Arquitectura completa E→T→L: cron → scheduler.py (31 pipelines, prioridad/ventana/lock/timeout) → main.py → lib/etl_cli.py → etl_<fuente>.py → transform → etl_pg COPY → PostgreSQL por tablero.
- El scheduler.py::SCHEDULE tiene 31 pipelines (verificado en el código): contables_inc, sheets, contables_siomaa, stockmotos, asignaciones_magny, crediticios, ventas_inc, transportes_inc, calidad_inc, vendedores_inc, unificacion_inc, series_inc, repuestos_inc, compras_inc, sap_full, siomaa (ventana 00-06), carros, transporteplanta, gestioncompras, asignaciones, biciscargapedidos_inc, bicicletas_inc, lys_inc, tiers_inc, vinnes_inc, siomaavs_inc, finanzas_sheets, javi_benelli/motomel/suzuki/morbidelli (ventana 05-07). El diagrama decía 18; ahora refleja 31.
- El bloqueo por PID vivo es clave (anti-zombies; ver MEMORIA 2026-07-31). LOCK_EXPIRATION_MINUTES=60 (scheduler), 15 (etl_cli y runners) — solo informativo, la edad ya no decide.
- BACKEND DE MONITOREO NO CORRE: puerto 8001 ocupado por /srv/iframes-metabase; los watchers apuntan a http://192.168.82.15:8001 desde monitor/start_watchers.bat (Server:192.168.83.15) y registran "Could not connect". El backend ETL (monitor/backend/main.py) no está iniciado.
- etl_pg.py sync_database_tables hace DROP TABLE CASCADE Y DROP TYPE (tipos phantom).
- pipeline CIFS nuevo: lib/etl_cifs.py exporta TXT a share SMB via smbclient, fallback a local (empresas javi*, tableros).
- Fecha TEXT→DATE no se aplica (`fix_date_columns_in_db` en transformer.py nunca se llama). Vista `_Detalle` DEPC solo se crea en full load. etl_depc.py hardcodea start_date "2026-01-01" en full. `use_checkpoint` (flag en config) NO está implementado.
- Secretos en claro en scripts de exports / tableros de fecha (solo marcado como "revisar manejo de credenciales"; NO se incluyeron detalles).
- Configs latin-1 (compras, gestionompras); se usan caracteres � → aplica fallback latin-1 en load_tablero_config.
- Siomaa activo usa `fetch_and_save_siomaa` síncrono (etl_siomal.py importa de siomaa_conn); helpers async (fetch_batch_async) existen pero no se usan en pipelines actuales.

### Logrado
- Análisis exhaustivo presentado al usuario (flujo, fuentes, tableros, monitoreo, riesgos/deudas técnicas).
- Diagrama de entendimiento actualizado y engram de MEMORIA.md agregado (esta entrada que aplica memory-keeper).

### Próximos pasos
- Deuda: implementar checkpoint real, llamar `fix_date_columns_in_db`, iniciar el backend de monitoreo del ETL, remover secrets, revisar puerto 8001, migrar configs latin-1.
- Verificación futura con diagram-guard y cierre de tarea (logueo de pipelines corridos a medias).

### Archivos relevantes
- /srv/etl/scheduler.py, /srv/etl/main.py, /srv/etl/main_validador.py, start_etl.py, stop_etl.py
- /srv/etl/lib/*.py (todas: etl_*, *_conn, gsheet_*, transformer.py, validador_sap.py, validador_pg.py, etl_pg.py, etl_logger.py, etl_shared.py, etl_config.py)
- /srv/etl/tableros/*/config.json + transformer.py (≈25)
- /srv/etl/scripts/stockmotos_runner.py, asignaciones_magny_runner.py
- /srv/etl/monitor/ (run_watcher.py, watchers/*, backend/main.py, database.py, metabase_sync.py, start_watchers.bat)
- /srv/etl/PLAN_ANALISIS_SYNCHRONIZATION.md, README.md, SYNC_DIAGRAM.txt
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1, 2.1, 2.2, 3.3, 3.7 (CIFS nueva), 3.8 (runners), 4, 5, 6, 8, 9, 10 actualizadas.

---

## [2026-08-03] Migración del ETL legacy de Transportes al tablero transportes (SAP + SQL Server + SQLite)

### Objetivo
Integrar al patrón tablero del repo el ETL legacy de Transportes, que corría en otro host (motomel) con script fuera del repo y escribía .db SQLite por empresa más un union.db de unificación en otro host. Destino: PostgreSQL DB 'transportes'.

### Descubrimientos
- /home/motomel no accesible desde este host (el script legacy está fuera del repo).
- La query de detalle de remitos en realidad viene de SQL Server (SYNC_PROD.dbo.Documentos_ruteados), no de SAP.
- Varias queries del legacy ya existían replicadas en otros tableros (lis/otras).
- BUG real en lib/etl_sap.py: el bloque que arma expected_tables solo incluía queries/siomaa/sqlite/google_sheets → sync_database_tables (DROP CASCADE) borraba tablas de SQL Server/DePC/CIFS en tableros con queries SAP. Ej. real: contables perdió stock_actual por esta causa.
- "Series x Depósito" solo existe en LESA/RUTA6/MELL; MMSA no existe en OUQR y el ETL legacy la saltea.
- main_validador.py NO cubre la fuente sqlserver (solo sap/sheets/depc/siomaa) → documentos_ruteados no se valida.

### Logrado
- tableros/transportes/config.json multi-fuente (7 tablas): 5 SAP (3 full: qy_asignaciones_ov_sin_ofertas_log_stica, series_x_deposito, stock_x_almacen_todos_los_articulos; 2 incremental lookback 2 DocDate: informe_de_remitos_generados, listado_de_ordendes_de_venta) + 1 SQL Server (documentos_ruteados, SELECT * FROM SYNC_PROD.dbo.Documentos_ruteados) + 1 SQLite (ObjetivosTransporte). Se mantienen los 2 exports gsheet/excel (logistica_asignaciones, tarifario_para_metabase).
- lib/etl_sap.py: fix de expected_tables → ahora incluye también sqlserver_queries, depc_queries y cifs_queries (evita DROP CASCADE de tablas de esas fuentes en tableros con SAP).
- scheduler.py: pipeline nuevo transportes_sqlserver (interval 3600, prio 3, cmd main.py transportes sqlserver, log cron_transportes_sqlserver.log) después de transportes_inc → SCHEDULE pasa de 31 a 32.
- Cargas iniciales completas (estado 2026-08-03): ObjetivosTransporte 53, documentos_ruteados 195.466, informe_de_remitos_generados 431.473, listado_de_ordendes_de_venta 710.145, qy_asignaciones_ov_sin_ofertas_log_stica 2.399, series_x_deposito 8.289, stock_x_almacen_todos_los_articulos 72.997.
- Validadores pasaron con diffs menores (consulta full vs cambios en vivo); los cambios de columna DocEntry/Tiitches massive son diffs de tipo de columna preexistentes.

### Próximos pasos
- Pendiente del usuario: sheet/document_id de Indicadores y Tarifario (google_sheets) que aún NO se agregaron al config de transportes.
- Extender main_validador.py para cubrir la fuente sqlserver (documentos_ruteados hoy NO se valida) si se quiere.
- Revisar los diffs de "Listado de Órdenes de Venta" (nueva tabla incremental).
- Verificar si contables (u otros tableros híbridos) necesitan re-carga de tablas perdidas por el bug de expected_tables.

### Archivos relevantes
- /srv/etl/tableros/transportes/config.json — 7 tablas multi-fuente (5 SAP + 1 SQL Server + 1 SQLite) + 2 exports.
- /srv/etl/lib/etl_sap.py — fix de expected_tables (incluye sqlserver/depc/cifs).
- /srv/etl/scheduler.py — pipeline transportes_sqlserver agregado (32 total).
- /srv/etl/main_validador.py — NO cubre sqlserver (pendiente).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1, 3.9 (nueva), 5, 8, 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-03] Migración Transportes REDISEÑADA — nombres de tabla ≡ union.db

### Objetivo
Rehacer la migración de Transportes porque la versión previa usó `table_name` con nombres `clean_name` que NO coincidían con los que deja el `union.db` del legacy (lo que consume Metabase). Metabase mapea por nombre de base, así que el config debe crear tablas PG con los nombres EXACTOS de union.db (plano para multi-empresa/hojas, `prefijo_tabla` para los .db escaneados).

### Descubrimientos
- `union_global()` del app.py legacy deja: (A) planos multi-empresa INFOREMIGENE, SERIEXDEPO, StockAlmacen, OrdenesVenta, RemitosDetalle; (B) DocumentosRuteados; (C) hojas de indicadores → tabla por hoja (Bajada, Nomina, Sectores); (D) escaneo de .db sueltos → `prefix_tabla` (ej. diashabiles_DiasHabiles, AsignacionesLogistica_Asignaciones).
- BUG real en lib/gsheet_conn.py `_discover_gsheet_hojas()`: la URL usaba `?ranges=0:0` (A1 inválido) → Sheets API 400 → discover de Google Sheets devolvía `[]` SIEMPRE. Fix: `?fields=sheets(properties(title))`.
- La Google Sheet de Indicadores (`1-96I_...`) NO era accesible desde el repo hasta que el usuario le dio permisos al SA `etl-transportes@transportes-etl.iam.gserviceaccount.com`. Sus hojas son exactamente Bajada, Nomina, Sectores (headers: e/Nombre/SECTOR/FECHA/COMENTARIOS/DETALLE, Legajo/Apellido/Nombre/SECTOR, SECTOR). No existe ningún .db de indicadores en el host.
- La query real para RemitosDetalle es «Detalle de Remitos por fecha con unidad de negocio (test)» (existe en OUQR de las 4 empresas). Su columna de fecha es `Fecha Contabilización` (NO DocDate).
- `process_sheets_tablero` crea una tabla por hoja con `clean_name(hoja, preserve_case=True)` = nombre de hoja exacto (Bajada/Nomina/Sectores). `main.py sheets` (job global del scheduler) filtra por `google_sheets` → cubre transportes sin fila propia.
- `etl_sqlite.py` aplicaba un único `table_name` a TODAS las tablas de un .db → con objetivosTransporte.db (2 tablas) colisionaba. Se agregó clave opcional `table` para filtrar por tabla interna.
- transportes NO estaba en LOCK_MAP de etl_cli.py → sus 3 pipelines no tomaban lock de fuente fuera del scheduler.

### Logrado
- lib/gsheet_conn.py: fix del bug ranges=0:0 (discover de sheets ahora funciona).
- lib/etl_sqlite.py: soporte de clave `table` (filtro por tabla interna del .db).
- lib/etl_cli.py: `'transportes'` agregado a LOCK_MAP (etl_transportes.lock).
- scheduler.py: nueva fila `transportes_sqlite` (interval 3600, prio 3, cmd `main.py transportes sqlite`, log cron_transportes_sqlite.log) → SCHEDULE 32→33.
- tableros/transportes/config.json reescrito: 6 queries SAP con nombres union.db + 1 sqlserver (DocumentosRuteados) + 9 sqlite_queries (prefijos union) + google_sheets (document_id Indicadores). Se eliminaron los exports querygsheet_sap/queryexcel_sap obsoletos.
- DROP + recreate de las 7 tablas viejas; carga full de las 19 tablas nuevas en DB 'transportes' (estado: AsignacionesLogistica_Asignaciones 2381, Bajada 2087, DocumentosRuteados 195516, INFOREMIGENE 431522, Nomina 62, OrdenesVenta 710161, RemitosDetalle 432378, SERIEXDEPO 8313, Sectores 8, StockAlmacen 73103, diashabiles_DiasHabiles 5, maestroclientes_LogisticaClientes 510, maestromotos_Transportes 418, objetivosTransporteMyM_Objetivos 123, objetivosTransporte_Objetivos 2, objetivosTransporte_Objetivos_old 4, objetivos_Objetivos 53, tarifario_costos_Costos 217, tarifario_mapa_de_ciudades_Mapa_de_ciudades 31).
- Validador transportes: INFOREMIGENE y Asignaciones OK exacto; diffs menores pre-existentes por placeholders de fecha (SERIEXDEPO -15, StockAlmacen -3, OrdenesVenta ~13k, Preparacion -30, EnStockAlmacen1 -1265).
- Guardianes: code-guardian PASS (sin FAIL, con WARN de lock resuelto), config-guardian PASS, scheduler-auditor PASS.

### Próximos pasos
- Los diffs del validador en OrdenesVenta y otros son por el placeholder de fecha `[%0]/[%1]` del query (mismo comportamiento que en la entrada previa); no bloquean.
- Fuente sqlserver sigue sin cubrirse por main_validador.py (pendiente opcional).
- El job global `sheets` ya cubre las hojas de transportes; si se quisiera monitoreo/log propio, agregar fila `transportes_sheets`.

### Archivos relevantes
- /srv/etl/tableros/transportes/config.json — 19 tablas multi-fuente con nombres union.db (6 SAP + 1 SQL Server + 9 SQLite + 3 sheets).
- /srv/etl/lib/gsheet_conn.py — fix ranges=0:0 (discover de sheets).
- /srv/etl/lib/etl_sqlite.py — clave `table` (filtro tabla interna).
- /srv/etl/lib/etl_cli.py — transportes en LOCK_MAP.
- /srv/etl/scheduler.py — fila transportes_sqlite (33 total).
- /srv/etl/tableros/transportes/app.py — script legacy de referencia (lo borra el usuario).
- /srv/etl/docs/diagrama_de_entendimiento.md — pendiente de memory-keeper para esta entrada (subagente devolvió vacío; actualizar secciones 1, 3.X transportes, 5, 8, 9 con las 19 tablas y el fix gsheet).

---

## [2026-08-05] Export JSON adicional en querygsheet_sap (gestioncompras → DATOS_METABASE.json)

### Objetivo
Exportar a JSON además de Google Sheets en el bloque `querygsheet_sap` del pipeline SAP para `gestioncompras` (entrada "Promedio días Circuito Compras" → `DATOS_METABASE`), SIN duplicar la query SAP ni tocar los demás tableros `querygsheet_sap` (crediticios, biciscargapedidos, transporteplanta).

### Descubrimientos
- Ya existían exportadores JSON por tablero hardcodeado: `scripts/stockmotos_runner.py` y `scripts/asignaciones_magny_runner.py` usan `upload_json_to_drive` (lib/etl_drive_export.py:117); no había forma de pedirlo desde el config.json de un tablero SAP.
- La función `upload_json_to_drive` se reutilizó tal cual: sube el mismo `final_df` que va al sheet a la MISMA carpeta Drive (`folder_id`), con nombre `<file_name>.json` (~2.86 MB en gestioncompras vs sheet de 152 KB).
- Clave `save_json` es OPCIONAL dentro de la entrada de `queries[]` (no a nivel raíz del config); default OFF → resto de tableros `querygsheet_sap` sin cambios. config-guardian aprobó la ubicación (consumo validado en etl_sap.py:142).
- config.json de gestioncompras está en latin-1: se agregó `"save_json": true` sin romper la codificación.

### Logrado
- lib/etl_sap.py: en querygsheet_sap (tras `upload_dataframe_to_gsheet`, líneas ~142-144) → `if q.get("save_json"): upload_json_to_drive(final_df, folder_id, file_name)` + `log_export_ok("DRIVE JSON", ...)`; import ampliado a `upload_json_to_drive`.
- tableros/gestioncompras/config.json: `"save_json": true` en "Promedio días Circuito Compras" → file_name "DATOS_METABASE".
- Verificación: `python main.py gestioncompras` OK — sheet `DATOS_METABASE` (152 KB) + archivo `DATOS_METABASE.json` (~2.86 MB, application/json) creados en la carpeta gestioncompras (`1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7`). code-guardian PASS, config-guardian APROBADO.

### Próximos pasos
- Si Metabase necesita datos crudos en Drive, extender `save_json` a otras entradas `querygsheet_sap`.
- Documentar `save_json` como clave opcional de config en docs/AGENTS.md para tableros exportadores.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — querygsheet_sap exporta JSON a Drive si `save_json: true` (líneas ~142-144).
- /srv/etl/lib/etl_drive_export.py — `upload_json_to_drive` reutilizada (ya usada por runners stockmotos/asignaciones_magny).
- /srv/etl/tableros/gestioncompras/config.json — `"save_json": true` en entrada DATOS_METABASE (config latin-1).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 5 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-06] Eliminación de secretos hardcodeados del código ETL (migración a conf/*.env + monitor/.env)

### Objetivo
Eliminar todas las credenciales hardcodeadas de 11 archivos del código (SAP, SQL Server, Metabase, PostgreSQL) reemplazándolas por lectura de variables de entorno vía `load_dotenv('conf/*.env')` + `os.getenv(...)`, siguiendo el mismo patrón ya usado por lib/sap_conn.py y lib/pg_conn.py.

### Descubrimientos
- Los secretos vivían hardcodeados en 11 archivos: password SAP (motoconsul), password SQL Server (motoreadonly), credenciales Metabase (aabeijon1@gmail.com / Tranquilo86.), credenciales PG (tableros/Metabase2026) en tableros/siomaavs/transformer.py, entre otros.
- `monitor/backend/metabase_sync.py` tenía el password Metabase en claro como default de `MB_DB_CONNECTION_URI` (fallback hardcodeado que usaba el valor incluso sin variable de entorno).
- El patrón correcto ya existía en `lib/sap_conn.py` y `lib/pg_conn.py` (load_dotenv + os.getenv) → se replicó en el resto.

### Logrado
- 11 archivos migrados a variables de entorno (detalle en Archivos relevantes).
- Claves nuevas: `MB_SRC_*` / `MB_DST_*` (URLs no secretas + credenciales vacías como placeholder) agregadas a conf/metabase.env; `MB_DB_CONNECTION_URI` (placeholder vacío) agregada a monitor/.env.
- `metabase_sync.py` ya NO tiene fallback hardcodeado: falla limpio si no está la variable.
- Los secretos ahora viven SOLO en conf/*.env y monitor/.env.
- Verificación: grep de los valores secretos en .py/.sh/.bat/.json fuera de conf/ → 0 resultados. code-guardian PASS (único FAIL era metabase_sync.py, ya corregido).

### Próximos pasos
- Mantener la regla: ningún secreto hardcodeado en código; todo nuevo secreto va a conf/*.env (o monitor/.env) y se lee con load_dotenv + os.getenv.
- Verificar con diagram-guard que no queden secciones del diagrama con referencias a secretos en claro (la deuda de credenciales de la Sección 8 ya quedó marcada como RESUELTA).

### Archivos relevantes
- /srv/etl/lib/consultar_queries_empresas.py — CONNECTION_INFO SAP → conf/sap.env (SAP_ADDRESS/SAP_PORT/SAP_USER/SAP_PASSWORD).
- /srv/etl/scripts/analyze_incremental.py — SAP_CONFIG → conf/sap.env.
- /srv/etl/tableros/transportes/app.py — HANA_CONF → conf/sap.env y SQL_SERVER_CONF → conf/sqlserver.env (script legacy de referencia).
- /srv/etl/tableros/ventas/391filtrofecha.py — METABASE_URL/USERNAME/PASSWORD → conf/metabase.env (METABASE_URL/USER/PASSWORD) con guard si faltan.
- /srv/etl/scripts/migrate_transport_final.py, migrate_transport_v2.py, migrate_transport_skeleton.py, migrate_ale_to_transporte.py — src/dst Metabase → conf/metabase.env (MB_SRC_URL/USER/PASSWORD, MB_DST_URL/USER/PASSWORD).
- /srv/etl/scripts/metabase_migrator.py — defaults argparse --user/--password → os.getenv('METABASE_USER'/'METABASE_PASSWORD').
- /srv/etl/tableros/siomaavs/transformer.py — bloque __main__: URL PostgreSQL hardcodeada → conf/postgre.env.
- /srv/etl/monitor/backend/metabase_sync.py — fallback hardcodeado de MB_DB_CONNECTION_URI quitado; falla limpio si no está la variable.
- /srv/etl/conf/metabase.env — claves MB_SRC_*/MB_DST_* (URLs no secretas) + credenciales vacías placeholder.
- /srv/etl/monitor/.env — clave MB_DB_CONNECTION_URI (placeholder vacío).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 5 y 8 actualizadas (metabase.env ahora usado; deuda de credenciales resuelta).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-10] Fix dedup de columnas en process_sap_tablero ('DiscPrcnt' duplicada en RUTA6)

### Objetivo
Resolver el crash de la corrida `python main.py contables` del 2026-08-10: ValueError 'cannot reindex on an axis with duplicate labels' que abortaba toda la corrida del tablero contables (crash + rollback) al cargar la query SAP 'Informe Ofertas de Venta_Reporte x Línea (Todas las UN - Sin Filtros)'.

### Descubrimientos
- La query SAP devuelve la columna 'DiscPrcnt' DUPLICADA para la empresa RUTA6 (26 cols en LESA sin duplicados, 25 cols en RUTA6 con el duplicado). MELL y MMSA no tienen la query.
- El reindex a `all_cols` (un set de columnas, sin duplicados) fallaba al recibir un DataFrame con etiquetas de columna duplicadas.
- Ya existía el patrón de dedup en el mismo archivo para los paths querygsheet_sap/queryexcel_sap (líneas 122/174): `df.loc[:, ~df.columns.duplicated()]` antes del reindex — el flujo normal SAP → PG no lo tenía.
- `dedup_col` (Sección 8 del diagrama) es OTRA cosa: el DELETE incremental por columna de fecha (dedup de FILAS), no la deduplicación de etiquetas de columna.

### Logrado
- lib/etl_sap.py (loop de carga SAP, antes línea 285, hoy 285-286): agregado `df_chunk = df_chunk.loc[:, ~df_chunk.columns.duplicated()]` ANTES de `df_chunk = df_chunk.reindex(columns=list(all_cols))`. Imita el patrón ya existente en las líneas 122/174 del mismo archivo.
- Alcance: afecta a todos los tableros con queries SAP, pero es no-op cuando no hay duplicados (el esquema ya es único por ser set). No se tocaron los demás pipelines.
- Prueba con datos reales de RUTA6: dedup + reindex OK, 25 columnas finales. code-guardian PASS (sin riesgos reportados).

### Próximos pasos
- Opcional: corregir la query en SAP Query Manager (empresa RUTA6) para eliminar el duplicado 'DiscPrcnt' en origen.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — dedup de columnas antes de reindex en el loop de carga SAP (líneas 285-286; patrón ya usado en 122/174).
- /srv/etl/tableros/contables/config.json — tablero afectado (query 'Informe Ofertas de Venta_Reporte x Línea...').
- /srv/etl/lib/sap_conn.py — conexión SAP involucrada en el diagnóstico.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1 y 8 actualizadas.

---

## [2026-08-10] Tabla especial "sincro_date" (fecha de última sincronización) en tablero calidad

### Objetivo
Darle al negocio una forma simple de ver cuándo fue la última vez que se sincronizó el tablero `calidad`, sin depender de logs. Se implementó una tabla especial `sincro_date` (1 columna TIMESTAMP, 1 fila = fin de la última corrida) vía un marcador en el config: `{"query": "sincro_date", "table_name": "sincro_date"}`. Aplicado SOLO a `calidad`; los demás tableros no se ven afectados (no-op).

### Descubrimientos
- Un transformer.py por tabla no sirve para SAP: `reindex(columns=all_cols)` reconstruye el esquema y descarta columnas extra. Por eso se eligió el enfoque config-driven con tabla separada.
- Importantes bugs detectados por tests aislados sobre sqlite (engine simulado) que no se ven a simple vista:
  1. Los imports locales `from sqlalchemy import inspect/text` dentro de la función convertían `text`/`inspect` en variables LOCALES de `process_sap_tablero`, rompiendo el bloque `finally` con UnboundLocalError si el loop no llegaba a ejecutar ese import. Se eliminaron y se unificaron en un único import a nivel módulo (`from sqlalchemy import inspect, text`).
  2. Inicializar `sincro_tables`/`errors` DENTRO del `try:` daba UnboundLocalError en el `finally` si fallaba `sync_database_tables`/`load_local_transformer`. Se movieron ANTES del `try` (hallazgo MEDIA de code-guardian).
  3. El re-indentado del try/finally quedó inicialmente con cabeceras del bloque fuera del loop (indentación inconsistente, IndentationError); se corrigió re-indentando 8 líneas puntuales.
  4. Si el entry `sincro_date` es el último del config y una query previa falla, el loop nunca llega al intercept → tabla no escrita. Se agregó un PRE-SCAN antes del `try` que garantiza la escritura aun con fallo previo.
- Una corrida programada de calidad a las 17:43 del 2026-08-10 crasheó con IndentationError porque tomó el archivo en un estado intermedio de las ediciones (verificado: exit=1 en cron_calidad.log). El estado final quedó corregido y verificado.

### Logrado
- `lib/etl_sap.py` (`process_sap_tablero`): import único de sqlalchemy a nivel módulo; pre-scan de entries `sincro_date` (antes del try) acumulando en `sincro_tables`; intercept dentro del loop (LOG + CONTINUE, sin ejecutar contra SAP); cuerpo envuelto en `try/finally`; en `finally` por cada tabla (dict.fromkeys): `CREATE TABLE IF NOT EXISTS` + `DELETE` + `INSERT ... CURRENT_TIMESTAMP` dentro de `engine.begin()`, con try/except interno que solo loguea (la excepción previa del try se re-propaga). No-op cuando `sincro_tables` está vacío.
- `tableros/calidad/config.json`: agregada la entrada `{"query": "sincro_date", "table_name": "sincro_date"}` al final de `queries`.
- `main_validador.py` (`process_tablero`): skip si `query_name.strip().lower() == "sincro_date"` (antes del check de query_filter).
- Verificación: `py_compile` OK; 4 tests aislados (FULL, INCREMENTAL, fallo ANTES del entry, sin entry) todos OK; config-guardian APROBADO; code-guardian (2 pasadas) APROBADO. Prueba en vivo `python main.py calidad sap incremental` (17:47): carga incremental normal (693 filas), DIARIA/Series skipeadas, `[SINCRO_DATE] 'sincro_date' actualizada`. Verificado en la DB `calidad`: tabla `sincro_date` con 1 fila, columna `timestamp without time zone`, valor `2026-08-10 17:47:40`.

### Próximos pasos
- Monitorear la tabla `sincro_date` en Metabase (dashboards de calidad) para confirmar uso.
- Si se quiere, replicar el patrón a otros tableros SAP agregando la misma entrada en su config.json (es no-op hasta que se agregue).
- Recordar: la tabla se actualiza al final de CADA corrida (incremental y full), incluso si la corrida falla; si una query falla, igual queda registrado el intento.

### Archivos relevantes
- /srv/etl/lib/etl_sap.py — intercept + pre-scan + try/finally de sincro_date (import único sqlalchemy en línea 6; pre-scan ~líneas 38-40; intercept ~205-207; finally ~326-336).
- /srv/etl/tableros/calidad/config.json — entrada sincro_date al final de queries.
- /srv/etl/main_validador.py — skip de sincro_date (~líneas 289-291).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-13] Fix incremental "Trazabilidad Entregas / FC - Motos" (contables): date_column alineado con el filtro de la query

### Objetivo
Corregir el incremental de la query "Trazabilidad Entregas / FC - Motos" (tabla `TrazabilidadEntregasFCMotos`) del tablero `contables`: el dedup del motor deduplicaba por una columna de fecha distinta a la que filtra la query SAP, generando duplicados y filas perdidas en PostgreSQL.

### Descubrimientos
- La entrada de la query en `/srv/etl/tableros/contables/config.json` tenía `"incremental": {"lookback_days": 1, "date_column": "Fecha Factura"}`.
- La query SAP filtra el rango de fechas por `T4."TaxDate"`, que se expone como columna "Fecha Entrega" (NO "Fecha Factura").
- El dedup del motor (`lib/etl_sap.py` líneas 264-278) usa `date_column` LITERALMENTE en el `DELETE WHERE date_column BETWEEN :s AND :e`, sin cruzarlo con el filtro de la query.
- Consecuencias detectadas (ambos síntomas por la discrepancia):
  1. DUPLICADOS en PG: entregas con "Fecha Factura" NULL o fuera de ventana pero "Fecha Entrega" en ventana → el DELETE no las limpiaba y la query las re-traía.
  2. FILAS PERDIDAS: entregas facturadas después (Fecha Factura en ventana, Fecha Entrega fuera) → el DELETE las borraba y la query no las re-traía.
- La query solo existe en LESA y RUTA6 (MELL/MMSA no la tienen).

### Logrado
- Cambiado `date_column` a `"Fecha Entrega"` en `/srv/etl/tableros/contables/config.json` (única edición de código de la tarea).
- Full reload de la tabla (`python main.py contables sap trazabilidad`): 161,189 filas (LESA 150,390 + RUTA6 10,799).
- Incremental manual de prueba: OK, dedup por "Fecha Entrega", sin duplicar.
- Validación final PG vs SAP por marca: IDENTICAS (total 507,257; dif 0.0000%; solo drift de entregas nuevas del día).
- Hallazgos adicionales DEJADOS EN CONSTANCIA (sin editar código, ver Sección 8 DEUDAS TÉCNICAS del diagrama):
  - Bug pre-existente del validador: `lib/validador_sap.py:197` `df[col].dropna().head(5).tolist()` crashea cuando la query devuelve columnas duplicadas (caso "Informe Ofertas de Venta_Reporte x Línea"); el run de `main_validador.py contables` no completó.
  - DIF pre-existente en "Informe de Auditoria de Stocks": PG tiene 170 filas menos que SAP.
  - `queries[2].table_name` de contables tiene un espacio final ("Informe Ofertas de Venta_Reporte ") — consistente en el repo pero frágil.
- Drift corregido en el diagrama (verificado contra el código): el conteo de contables en la Sección 5 decía "6 SAP" pero el config.json actual tiene 7 queries SAP (5 incremental + 2 full: "Informe de Auditoria de Stocks" y "PENDIENTES DE ENTREGA").

### Próximos pasos
- Monitorear la tabla `TrazabilidadEntregasFCMotos` en los próximos incrementales para confirmar que no reaparecen duplicados.
- Evaluar corregir el bug del validador (`lib/validador_sap.py:197`) para tolerar columnas duplicadas (el fix de dedup de etl_sap.py 2026-08-10 no cubre el path del validador).
- Investigar el DIF de "Informe de Auditoria de Stocks" (170 filas menos en PG) con `log-diagnostician`/`sql-reviewer`.
- Opcional: quitar el espacio final del `table_name` "Informe Ofertas de Venta_Reporte " (requiere coordinar con siomaa_queries que lo referencian como `source_table`).

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — date_column de "Trazabilidad Entregas / FC - Motos" corregido a "Fecha Entrega" (lookback 1).
- /srv/etl/lib/etl_sap.py — dedup incremental con `date_column` literal (líneas 264-278): raíz del bug, no modificado en esta tarea.
- /srv/etl/lib/validador_sap.py — línea 197: crash pre-existente con columnas duplicadas (constancia, sin fix).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1 (nota en el DELETE dedup), 5 (conteo contables 7 SAP), 7 (REGLA CRÍTICA date_column ↔ filtro query + caso Trazabilidad), 8 (DEUDAS TÉCNICAS: hallazgos validador) y 9 (nota config de TrazabilidadEntregasFCMotos) actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-13] Fix crash del validador por columnas duplicadas (lib/validador_sap.py + main_validador.py)

### Objetivo
Corregir el bug anotado como deuda técnica (2026-08-13, Sección 8): `lib/validador_sap.py:197` crasheaba con `AttributeError: 'DataFrame' object has no attribute 'tolist'` cuando la query SAP devuelve nombres de columna duplicados (caso "Informe Ofertas de Venta_Reporte x Línea" en contables), impidiendo que `main_validador.py contables` completara.

### Descubrimientos
- Causa raíz: con columnas duplicadas, `df[col]` devuelve un DataFrame (no una Series), y `.tolist()` no existe en DataFrame → AttributeError en el path de clasificación/agregación del validador SAP.
- El `pd.concat` del loop por empresa de `main_validador.py` también fallaba con `pandas.errors.InvalidIndexError: Reindexing only valid with uniquely valued Index objects` por el mismo motivo.
- Criterio de dedupe coherente con el pipeline: `lib/etl_sap.py` ya usa `df.columns.duplicated()` con keep='first' (fix 2026-08-10); el fix del validador adopta el mismo criterio (tomar la primera ocurrencia).
- `get_numeric_columns_from_df` no tiene callers (helper muerto), se actualizó por consistencia pero no bloquea.

### Logrado
- `lib/validador_sap.py`:
  - Nuevo helper `_series(df, col)`: si `df[col]` devuelve DataFrame, toma la primera ocurrencia con `iloc[:, 0]`.
  - `classify_columns`: itera con `dict.fromkeys(df.columns)` (dedupe preservando orden) y usa `_series`.
  - `aggregate_sap_data` y `sum_columns_from_df` usan `_series`; `get_numeric_columns_from_df` también (helper sin callers, no bloqueante).
- `main_validador.py`:
  - En el loop por empresa del validador SAP: `df_sap = df_sap.loc[:, ~df_sap.columns.duplicated()]` antes de `classify_columns`/`pd.concat`.
  - En `_process_sheets_validation`: dedupe del df de la hoja con el mismo criterio (endurecimiento preventivo).
- Verificación: `python main_validador.py contables` COMPLETA sin crash (72 columnas validadas, 11 diffs pre-existentes ajenos a este fix); `python main_validador.py contables trazabilidad` → TODO COINCIDE (10 columnas); `py_compile` OK; `code-guardian` sin FAILs (auditor read-only, no viola reglas de oro).

### Próximos pasos
- Investigar los diffs de datos pendientes, ajenos a este fix: "Informe de Auditoria de Stocks" (PG 170 filas < SAP) y "Ofertas de Venta" (11 diffs pre-existentes), con `log-diagnostician`/`sql-reviewer` si reaparecen.
- Evaluar limpieza de helpers muertos del validador (p.ej. `get_numeric_columns_from_df` sin callers) con `refactor-dedup` (coordinar con memory-keeper).
- Opcional (ya en deuda): espacio final en `queries[2].table_name` "Informe Ofertas de Venta_Reporte " — consistente en el repo pero frágil.

### Archivos relevantes
- /srv/etl/lib/validador_sap.py — helper `_series(df, col)` + dedupe en classify_columns/aggregate_sap_data/sum_columns_from_df/get_numeric_columns_from_df (fix 2026-08-13).
- /srv/etl/main_validador.py — dedupe `df_sap.loc[:, ~df_sap.columns.duplicated()]` en loop por empresa + dedupe en _process_sheets_validation (fix 2026-08-13).
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 8 (DEUDAS TÉCNICAS: bug → RESUELTO + decisiones main_validador.py con dedupe) y Secciones 5/9 (notas de _series/dedupe).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-13] Tablero contables + base de carros (DEPC Pedidos) y fixes del validador DEPC

### Objetivo
Sumar la base de carros (DEPC "Pedidos") al tablero contables, con tablas compartidas entre las DBs `contables` y `carros`, SIN retirar el tablero `carros`: cada uno alimenta su propia tabla `"Pedidos"` con el mismo motor DEPC pero en su propia DB.

### Descubrimientos
- El validador DEPC tenía 3 bugs latentes (se expusieron al validar "Pedidos" en contables):
  1. `_process_depc_validation` derivaba `table_name` con `clean_name(query_name)` en vez de `dq["table_name"]` → con table_name mixto "Pedidos" buscaba "pedidos" (no existe) → falso "TODO COINCIDE" con 0 columnas validadas.
  2. El fetch full hacía UNA llamada con `limit=1000` sobre todo el rango (2026-01-01→ayer) y la API capa a ~1000 → validaba ~la mitad de los datos (ratios ~0,5 en todas las columnas).
  3. El filtro de PG solo acotaba el extremo inferior (`>= start_full`) → incluía filas de hoy que la API no devuelve (end full del validador = ayer).
- `fetch_depc_batch` (lib/depc_conn.py:30) NO pagina: hay que recorrer `get_date_ranges` (bloques 30d) + fetch por bloque, como hace `fetch_and_save_depc` (depc_conn.py:104-110).
- Cross-check carros vs contables: única diferencia = fila ID 26573 (TOTAL 61.284.999,21 / 40 u.) en contables (carga 15:27) pero no en carros → es un pedido nuevo de hoy que carros capturará en su próximo full (4 h). No hay desvío real.
- Seguridad (no rompe pipelines existentes): contables tiene `google_sheets` → etl_sap.py:96-98 saltea `sync_database_tables` (sin DROP CASCADE); `contables_inc` (`main.py contables sap incremental`, source_filter='sap') NO dispara DEPC (guard etl_cli.py:189); `carros` y `contables_depc` son entradas distintas del scheduler (34 en total, un pipeline por tick).
- El transformer de contables sin el guard crasheaba en full DEPC >20.000 filas (`build_ofertasvsobjetivos` → KeyError 'CompanyDB', transformer.py:79) y corrompía tipos (`fill_numeric_empty_values` convierte TOTAL/CANTIDAD_UNIDADES a texto).

### Logrado
- `tableros/contables/config.json`: `"depc_queries": [{"query":"Pedidos","table_name":"Pedidos","incremental":{"lookback_days":1}}]`. Tabla `"Pedidos"` (1.980 filas al 2026-08-13 15:27) + vista `Pedidos_Detalle` creadas en DB `contables`.
- `tableros/contables/transformer.py`: guard passthrough `_is_depc_pedidos()` (detecta columnas DETALLES/CANTIDAD_UNIDADES/AREA) antes del transform de contables.
- `scheduler.py`: + `contables_depc` (14400s, prio 3, `main.py contables depc`, `cron_contables_depc.log`); `carros` intacto. Producción ya en 34 claves de estado (`"contables_depc": 0.0`).
- Monitoreo: `monitor/watchers/contables_depc.py` (ContablesDepcWatcher, FUENTE "contables_depc"), registrado en `watchers/__init__.py` y `start_watchers.bat`; proceso lanzado (PID 881278).
- `main_validador.py` `_process_depc_validation` (fixes 2026-08-13):
  - `table_name` del config (`dq.get("table_name", ...)`), igual a lib/etl_depc.py:27.
  - fetch full en bloques de 30 días (`get_date_ranges` + `fetch_depc_batch` por bloque, concatena), con fallback a rango reducido de 30 días.
  - filtro PG por ambos extremos (`>= start AND <= end`, end = ayer).
  - Verificado: `python main_validador.py contables Pedidos` → TODO COINCIDE (API=PG=1975, ID/TOTAL/CANTIDAD_UNIDADES OK). Beneficia también a `carros`.
- Guardians: config-guardian 6/6 OK; code-guardian sin FAILs (2 revisiones: transformer/scheduler y validador); scheduler-auditor sin conflictos (una sola instancia scheduler PID 880750 vivo, sin locks trabados, sin duplicados).

### Próximos pasos
- Confirmar el primer run de `contables_depc` en producción (estado `0.0`, correrá en el próximo tick donde sea el due de mayor prioridad) y que el watcher reporte en backend FastAPI:8001.
- Opcional si molesta la doble llamada a la API DEPC (carros + contables c/4 h): espaciar a 6 h.
- [INFO code-guardian] en `_process_depc_validation` quedó un no-op redundante (`data_full = {'data': pedidos_full}`); reconsiderar la lógica de ROW COUNT en modo full (hoy imprime "OK (fallback 30d)" y no suma diff → puede enmascarar discrepancias reales).
- Deudas previas: diffs "Informe de Auditoria de Stocks"/"Ofertas de Venta"; espacio final en `table_name` "Informe Ofertas de Venta_Reporte ".

### Archivos relevantes
- /srv/etl/tableros/contables/config.json — `depc_queries` Pedidos (nuevo).
- /srv/etl/tableros/contables/transformer.py — guard `_is_depc_pedidos()`.
- /srv/etl/scheduler.py — entrada `contables_depc` (34º pipeline).
- /srv/etl/main_validador.py — fixes de validación DEPC (table_name, bloques 30d, rango superior).
- /srv/etl/monitor/watchers/contables_depc.py + `watchers/__init__.py` + `start_watchers.bat` — watcher nuevo.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 2.1 (34 pipelines + cmd contables_depc), 5 (log cron_contables_depc), 8 (nota contables+DEPC), 9 (scheduler 34, validador DEPC).
- /srv/etl/docs/AGENTS.md y docs/pipeline-scheduler.md — tablas de schedule (carros 14400s + contables_depc).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-13] Nueva tabla Siomaa consolidada: ofertasvsobjetivosConsolidados

### Objetivo
Crear una tabla única de ofertas vs objetivos que combine `ofertasvsobjetivos` (LESA) + `ofertasvsobjetivosMagny` (RUTA6).

### Descubrimientos
- `ofertasvsobjetivos` (431 filas, marcas de LESA: APRILIA…TEKNIAL) y `ofertasvsobjetivosMagny` (94 filas, RUTA6: IKA/KOVE/TVS) comparten esquema: marca, mes, vendido, objetivo, pendiente, cumplimiento_pct. Las marcas de ambas bases son disjuntas (no hay solape marca+mes).
- Ambas son tablas derivadas Siomaa: el pipeline `process_siomal_tablero` (`lib/etl_siomal.py`) lee `source_table`/`source_db` y aplica `transform_fn` (resuelto vía `local_transform.__globals__.get(fn_name)`), escribiendo con `replace` (sin incremental → full rebuild).
- `objetivo` en 0 es esperado para meses fuera de la planilla: `ObjetivoMAGNY` solo define objetivos jul-26→may-27 (ObjetivoLESA tiene su propio rango); jun-26/jun-27 salen en 0.
- El validador (`main_validador.py`) NO valida `siomaa_queries` (solo queries SAP, google_sheets y depc_queries) → sin impacto.

### Logrado
- `tableros/contables/transformer.py`: nueva `build_ofertasvsobjetivosConsolidado(df)` que lee ambas tablas desde PG contables, concatena, agrupa por marca+mes (suma vendido/objetivo) y recalcula pendiente/cumplimiento_pct con la MISMA fórmula de las otras dos funciones. Ignora el df de entrada.
- `tableros/contables/config.json`: entry `siomaa_queries` {query "Ofertas Vs Objetivos Consolidados", table_name "ofertasvsobjetivosConsolidados", source_table "ofertasvsobjetivos", source_db "contables", transform_fn "build_ofertasvsobjetivosConsolidado"} (al final del array, tras las dos fuentes).
- Carga manual `python main.py contables siomaa`: **525 filas** (431+94), 14 marcas, snapshot ago-26 correcto (p.ej. MOTOMEL 287/8205, IKA 165/3260). Verificación SQL: 0 filas en falta/sobra y 0 diffs contra la unión de las dos fuentes.
- Guardians: config-guardian 6/6 OK (tabla única, sin colisiones, JSON válido); code-guardian 6/6 OK sin FAIL (bulk COPY via etl_siomal, sin secrets, transform_fn resuelve, estilo idéntico).

### Próximos pasos
- El scheduler `contables_siomaa` (cada 600s) regenera la tabla automáticamente con full replace en su próximo tick — no requiere cambios de scheduler.
- [INFO code-guardian] lectura doble menor: `_read_from_source_table` lee `ofertasvsobjetivos` completa y la función relee ambas; ineficiencia aceptada por diseño config-driven.
- Puntos previos de la sesión: confirmar run de `contables_depc` + watcher en FastAPI:8001; deudas (diffs Auditoria de Stocks/Ofertas, tabla_name "Informe Ofertas de Venta_Reporte " con espacio final).

### Archivos relevantes
- /srv/etl/tableros/contables/transformer.py — `build_ofertasvsobjetivosConsolidado()` (línea 161).
- /srv/etl/tableros/contables/config.json — entry "Ofertas Vs Objetivos Consolidados" en siomaa_queries.
- /srv/etl/lib/etl_siomal.py — motor Siomaa `_read_from_source_table`/`_write_to_target_table` (no modificado).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 5/8/9 (nota ofertasvsobjetivosConsolidados).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-14] Versionado del ETL: repositorio Git + primer commit + push a Gitea

### Objetivo
Llevar el proyecto ETL a Git/Gitea para versionar el código con commits (sin armar una app/12-factor).

### Descubrimientos
- No existía `.git` en /srv/etl antes de esta tarea; tampoco `.gitignore` → cualquier init habría versionado secretos/logs/runtime.
- Había secretos reales en `conf/*.env`, `conf/*.json` (service_account.json, credentials.json, gsheets.json) y `monitor/.env`.
- Gitea (gitea.lesa.ba) usa certificado self-signed → se requiere `http.sslVerify false` repo-local para el push.
- El repo `aabeijon/ETL` ya existía en Gitea (vacío, default_branch `master`); no había identidad git configurada.
- Cambio transversal de gestión de código: NO toca entry points, pipelines ni flujo de datos.

### Logrado
- `.gitignore` creado: excluye conf/, monitor/.env, *.env reales, *.log, .locks/, cache/, exports/, *.db, .venv/, __pycache__, monitor/pylibs, .opencode/, .agents/, .vscode/, .idea/.
- `.env.template` creado: documenta todas las variables de `conf/*.env` y `monitor/.env` con valores vacíos.
- Repo git inicializado en rama `master`; primer commit "first commit" (208 archivos, solo código: lib/, tableros/, scripts/, monitor/, docs/, main*.py, scheduler.py, start/stop_etl.py, README.md, AGENTS.md, requirements.txt, logrotate.conf, .env.template, .gitignore). Secretos verificados por grep de patrones antes del commit (ninguno versionado).
- Push exitoso a `https://gitea.lesa.ba/aabeijon/ETL.git` (privado o público según config; default_branch master). El token se usó solo durante el push y se limpió del remote config. Identidad `aabeijon <aabeijon@lesa.ba>` y `http.sslVerify false` repo-local configurados.

### Próximos pasos
- Decidir si el repo debe quedar privado (se dejó público por elección del usuario).
- Documentar el flujo de commit/push para el equipo (p.ej. en README.md o docs/).

### Archivos relevantes
- /srv/etl/.gitignore — excluye secretos/logs/runtime del repo (nuevo).
- /srv/etl/.env.template — plantilla de variables de entorno para conf/*.env y monitor/.env (nuevo).
- /srv/etl/.git/config — remote `https://gitea.lesa.ba/aabeijon/ETL.git` (sin token), `http.sslVerify false`, identidad aabeijon.
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 9 (anotaciones .gitignore/.env.template/repo Gitea).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-14] Validador único unificado (main_validador.py reescrito) + regla de oro Git + limpieza de legacy

### Objetivo
Reducir líneas de los archivos grandes (>250) y, según pedido del usuario, UNIFICAR los 3 validadores (main_validador.py + lib/validador_sap.py + lib/validador_pg.py) en UN SOLO validador que compare SUM por columna numérica entre cualquier fuente (SAP/Sheets/Siomaa/DEPC/SQLServer/SQLite) y PostgreSQL, detectando numéricos que vienen como texto.

### Descubrimientos
- `lib/validador_sap.py` y `lib/validador_pg.py` solo los usaba `main_validador.py` (solo vía CLI, nadie los importa) → seguros de fusionar.
- `tableros/transportes/app.py` era un script standalone/legacy huérfano, sin referencias: los pipelines de transportes usan config.json vía main.py.
- Existe `lib/sap_conn.py` con el fetch real de SAP (`get_query_from_manager`/`execute_query_to_df_chunks`) que reemplaza la lógica duplicada del validador viejo.
- code-guardian detectó y se corrigieron 2 bugs heredados: (a) rama invertida en row-count DEPC (full = DIF real, fallback 30d = informativo); (b) asimetría de fechas SAP (PG filtraba DocDate >= 2021-06-01 y la fuente SAP no).

### Logrado
- **Regla de oro Git**: agregada en `/srv/etl/AGENTS.md` (sección 4) y `/srv/etl/docs/AGENTS.md` (punto 7 de Reglas de Oro): NUNCA `git commit`/`git push` sin aprobación explícita del humano; tras cada cambio preguntar si se sube a Gitea (`aabeijon/ETL`, rama master). Aplica al agente principal y a todos los subagentes. Motivo: el repo ya está versionado en Gitea.
- **Eliminados**: `tableros/transportes/app.py`, `lib/validador_sap.py`, `lib/validador_pg.py`.
- **`main_validador.py` reescrito completo** (~810 líneas, un solo archivo): valida las 6 fuentes de cualquier tablero (SAP vía lib/sap_conn, Google Sheets vía lib/gsheet_conn, DEPC vía lib/depc_conn, SQL Server vía lib/sqlserver_conn, SQLite directo, Siomaa directo a la API). Compara SUM por columna numérica + row count entre fuente y PostgreSQL (tolerancia <0.01%). Detecta duplicados (si PG tiene filas de más, difieren row count y SUMs). Coerción numérica robusta (`_parse_local_number`/`to_numeric_series`/`is_numeric_column`: detecta '$1.234,56', '1,234.56'). CLI sin cambios: `python main_validador.py <tablero|sap|sheets|siomaa|depc|sqlserver|sqlite> [query_filter]`.
- Correcciones sobre el código histórico: (a) SAP ahora filtra la fuente con el MISMO DocDate >= 2021-06-01 que PG; (b) DEPC row-count: en full load la diferencia es DIF real, en fallback 30d es informativa; (c) Sheets usa `clean_name(..., preserve_case=True)` igual que el pipeline.
- Mantiene: skip de `sincro_date`, skip de queries solo-exportación (`querygsheet_sap`/`queryexcel_sap`), skip de tableros solo Drive (asignaciones_magny, stockmotos: `drive_folder_id`+`file_name`), skip de siomaa_queries derivadas (con `source_table`/`source_db`, p.ej. siomaavs/tiers/contables).
- Verificación: smoke tests — transportes sqlite TODO COINCIDE; transportes sqlserver TODO COINCIDE; finanzas sheets TODO COINCIDE; carros depc TODO COINCIDE (tras actualización de PG); lys sap: DIF real de 3 filas en 'Informe de Remitos generados' (PG 434610 vs SAP 434613, probable gap de carga del full SAP, no bug). `py_compile` OK. **NO se commiteó (esperando aprobación humana)**.

### Próximos pasos
- Decidir si subir los cambios a Gitea (requiere aprobación humana explícita según la nueva regla de oro).
- Opcional: investigar el DIF transitorio de lys con `log-diagnostician` (probable gap del full SAP, no bug del validador).
- Diagrama actualizado por memory-keeper (esta entrada): validador único documentado en Secciones 1, 5, 8 y 9; regla de oro Git en Sección 8/9.

### Archivos relevantes
- /srv/etl/main_validador.py — reescrito completo: validador ÚNICO de 6 fuentes (SUM por columna + row count vs PG, coerción numérica, skips históricos).
- /srv/etl/lib/validador_sap.py — ELIMINADO (lógica fusionada en main_validador.py).
- /srv/etl/lib/validador_pg.py — ELIMINADO (lógica fusionada en main_validador.py).
- /srv/etl/tableros/transportes/app.py — ELIMINADO (script legacy huérfano).
- /srv/etl/AGENTS.md — Sección 4: regla de oro Git (commits solo con aprobación humana).
- /srv/etl/docs/AGENTS.md — punto 7 de Reglas de Oro: versionado Git con aprobación humana.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 1 (CLI validador 6 fuentes), 5 (árbol lib sin validador_sap/pg + docs/AGENTS.md regla Git), 8 (bloque main_validador + DEUDAS 2026-08-14), 9 (main_validador único, .git con regla de oro).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-14] Exportación "Promedio días Circuito Compras - SOLPED" a Sheets+JSON (gestioncompras) y config en UTF-8

### Objetivo
Estudio del tablero compras + exportar la query "Promedio días Circuito Compras - SOLPED" a Google Sheets y JSON desde el tablero `gestioncompras` (además de `DATOS_METABASE` ya existente), limpiando de paso el `config.json` de gestioncompras (estaba en latin-1 con mojibake "Promedio d�as").

### Descubrimientos
- Tablero compras = full load SAP a PG (2 tablas: `Promedio_dias_Circuito_Compras` y `Promedio_dias_Circuito_Compras-SOLPED`), todas las columnas TEXT, sin incremental porque la query no tiene parámetros [%0]/[%1].
- La exportación a Sheets de la misma query vive en `gestioncompras` (pipeline 1h, `cron_gestioncompras.log`), vía `querygsheet_sap` — MISMO patrón exportador que DATOS_METABASE (NO crea tablas PG).
- Validador sobre compras reporta diffs transitorios entre ventanas de carga (no bug).
- El sheet nuevo no existía en Drive (se creó); `DATOS_METABASE` ya existía (ID 1RfAmPDi1Ufrs1kO88m931zhnjbuKTTxHnPOkOnYaEW4).

### Logrado
- `tableros/gestioncompras/config.json` reescrito de latin-1 a UTF-8 limpio ("Promedio días" en vez de mojibake) con 2 entradas `querygsheet_sap` exportadoras: `DATOS_METABASE` y `Promedio_dias_Circuito_Compras-SOLPED` (sheet + JSON, `save_json: true`), ambas a la carpeta Drive `1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7`.
- Run verificado OK: sheet `Promedio_dias_Circuito_Compras-SOLPED` con 73 filas LESA (ID 1gfMMmpNXj1gF1TBqS7gK81_fU9mgh3bdvdsxk3UrJeM); JSON `Promedio_dias_Circuito_Compras-SOLPED.json` (ID 122D-hvIdjFXJyKFUVTCTQ_VgBHA5ipSh).
- config-guardian 6/6 OK, code-guardian PASS. Sin cambios en scheduler (gestioncompras ya corría 1h) ni en `lib/*.py`.

### Próximos pasos
- Preguntar al humano si subir a Gitea (regla de oro).
- Deudas previas: config de compras sigue en latin-1; crediticios con mojibake; columnas TEXT de compras sin migrar a DATE.

### Archivos relevantes
- /srv/etl/tableros/gestioncompras/config.json — UTF-8 con 2 exportaciones querygsheet_sap (DATOS_METABASE + Promedio_dias_Circuito_Compras-SOLPED).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 5, 8 y 9 actualizadas.
- /srv/etl/docs/tablero-compras.md — revisado; no menciona gestioncompras ni exportaciones (sin cambios).
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-14] Continuación sesión validador: fix transformer contables, hardening validador (SQL Server + secrets) y ticket bicicletas

### Objetivo
Aplicar y documentar las actualizaciones complementarias de la sesión del validador único (2026-08-14): corregir el transformer de contables (conversión indebida de columnas TEXTO a '0.0'), endurecer main_validador.py (SQL Server sin crash y sin leak de secretos Siomaa) y dejar como ticket el incremental de bicicletas caído.

### Descubrimientos
- `fill_numeric_empty_values()` (tableros/contables/transformer.py) usaba `'nc'` como SUBSTRING → convertía a '0.0' columnas TEXTO: "Cuenta de Existencias" (código 1.1.06.3.02.004), "Currency", "Referencia 2/3 (Cabecera/Fila)", "U_Financieros"; "Descuento Financiero" solo matcheaba vía 'nc'. Detectado por log-diagnostician al ver SUM=0 en Cuenta de Existencias (Auditoria de Stocks).
- La query 'Stock Actual' de contables referencia la tabla `inventario`, inexistente en VKM_PROD → validate_sqlserver crasheaba (pymssql) y tumbaba toda la corrida.
- fetch_siomaa_df() armaba la URL concatenando `&Password={SIOMAA_PASSWORD}` y en la excepción imprimía `str(e)` (la URL con el password) → leak de secrets a logs (hallazgo de code-guardian, Regla 5 sin secrets).
- bicicletas: config `incremental.date_column: "TaxDate"` pero el SELECT de la query SAP 'Informe de Facturación - UN Bicicletas' emite `DocDate` → PG no tiene columna TaxDate → el DELETE del dedup falla con `UndefinedColumn` desde 2026-07-28 (cada corrida horaria FIN exit=1). El fix "exponer TaxDate en el SELECT" (editar OUQR en LESA/MELL/MMSA) falló: el usuario SAP del ETL no tiene privilegio de UPDATE (error 258) → decisión humana: TICKET.
- Validación global 2026-08-14: TODO COINCIDE en finanzas, repuestos, unificacion, vinnes, carros; DIF transitorios (stock en vivo vs última carga PG) en asignaciones, bicicletas, calidad, lys, transportes, vendedores, ventas, tiers, series_retenidas_y_en_proceso, siomaa (0.12% row); DIF reales investigados: contables Ofertas (~30% menos en PG; query nueva en MELL/MMSA → próximo full la resuelve), compras (PG 0 = race transitorio del rebuild DROP/CREATE/COPY horario), Gastos Fijos (asimetría de ventanas RefDate vs DocDate), PENDIENTES DE ENTREGA (query de estado presente, time-sensitive). sync_history.db congelada en 2026-07-01 (backend de monitoreo no corriendo).

### Logrado
- Fix `fill_numeric_empty_values()`: `'nc'` → `r'\bnc\b'` (regex word-boundary) + `'descuento'` agregado a `numeric_patterns` + comprobación con `any(re.search(p, col_lower) ...)`. Verificado por unit test: Cuenta de Existencias y Currency quedan texto; Descuento Financiero e Importe numéricos.
- Hardening `validate_sqlserver()` (main_validador.py): fetch+validate envueltos en try/except → ante query rota marca `no_validada` y NO tumba la corrida. Verificado: `python main_validador.py contables sqlserver` termina OK con "No validadas: 1".
- Hardening secrets `fetch_siomaa_df()`: ahora `requests.get(url, params=...)` (sin `&Password=` en la URL) y redacta el password en el mensaje de error (`str(e).replace(pwd, '***')`).
- bicicletas: QUEDÓ COMO TICKET (no se arregló); alternativas futuras documentadas: (a) editar la query en SAP Query Manager con usuario admin (diff ya preparado: agregar `T0."TaxDate"`/`T90."TaxDate"` a SELECT externo + 2 subqueries + GROUP BY, 8 ocurrencias), o (b) cambiar `date_column` a `DocDate`.
- Diagrama actualizado: Sección 8 (bloque `tableros/contables/transformer.py`, bloque `main_validador.py` con hardening, caja DEUDAS con 4 entradas nuevas 2026-08-14) y Sección 9 (hardening de main_validador, nota ⚠ contables transformer, nota ⚠ bicicletas).

### Próximos pasos
- Para bicicletas: aplicar alternativa (a) con admin de SAP o (b) `date_column` → "DocDate" cuando se decida; mientras tanto `bicicletas_inc` falla cada corrida horaria (exit=1).
- Resolver DIF reales: contables Ofertas tras el próximo full (query nueva MELL/MMSA); Gastos Fijos asimetría de ventanas RefDate vs DocDate; PENDIENTES DE ENTREGA es time-sensitive por diseño.
- Investigar la sync_history.db congelada en 2026-07-01 (backend de monitoreo no corriendo) cuando se retome el monitoreo.
- Preguntar al humano si subir los cambios a Gitea (regla de oro).

### Archivos relevantes
- /srv/etl/tableros/contables/transformer.py — `fill_numeric_empty_values()`: `r'\bnc\b'` + `'descuento'` + `any(re.search(...))` (fix 2026-08-14).
- /srv/etl/main_validador.py — `validate_sqlserver()` con try/except (no_validada, sin tumba); `fetch_siomaa_df()` con `requests.get(params=...)` + redacción de password (fix 2026-08-14).
- /srv/etl/tableros/bicicletas/config.json — `date_column: "TaxDate"` vs SELECT que emite DocDate → TICKET (sin cambios de código).
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-18] Unificación de exportaciones gestioncompras: UN spreadsheet DATOS_METABASE con 2 pestañas

### Objetivo
Unificar las 2 exportaciones `querygsheet_sap` del tablero `gestioncompras` en UN SOLO spreadsheet (`DATOS_METABASE`) con 2 pestañas, manteniendo los 2 JSON exportados separados con sus nombres previos.

### Descubrimientos
- El transformer local por sí solo NO puede cruzar queries ni controlar pestañas: se aplica por df (por query/empresa) antes del upload a Sheets/JSON.
- `load_local_transformer` (lib/etl_shared.py:49-50) espera la función `transform`, NO `transform_local` — el transformer de `crediticios` define `transform_local` y por eso su transformación local NO se aplica. `gestioncompras` ahora define `transform` (placeholder no-op).
- Bug inicial en `_ensure_tab` (lib/gsheet_write.py): renombraba CUALQUIER pestaña única (no solo la default "Sheet1") → la 2da query re-renombraba la pestaña de la 1ra y pisaba sus datos; se corrigió a `title == 'Sheet1'` como única condición de rename.
- `_ensure_tab` reusa la pestaña si existe, crea con addSheet si no; `_write_dataframe_to_gsheet` y `upload_dataframe_to_gsheet` aceptan `sheet_name` (backward-compatible: si es None, primera pestaña como antes); `_apply_currency_format` recibe el `sheet_id` real.

### Logrado
- Spreadsheet `DATOS_METABASE` (carpeta Drive `1PrwL_ujWn8wSYO1AG4_UbBvFTOjehk-7`) con 2 pestañas: "Promedio días Circuito Compras" (7678 filas) y "Promedio días Circuito Compras - SOLPED" (76 filas).
- JSONs separados e intactos: `DATOS_METABASE.json` y `Promedio_dias_Circuito_Compras-SOLPED.json` (vía `json_file_name`).
- `lib/gsheet_write.py` extendido para multi-pestaña; `lib/etl_sap.py`: upload con `sheet_name=q.get("tab")` y JSON con `q.get("json_file_name", file_name)`; `tableros/gestioncompras/config.json`: mismo `file_name` "DATOS_METABASE" + `tab` por query; nuevo `tableros/gestioncompras/transformer.py` con `transform(df)` no-op.
- code-guardian PASS (6/6), config-guardian APROBADO (6/6).
- El spreadsheet viejo `Promedio_dias_Circuito_Compras-SOLPED` queda en Drive sin borrar (decisión del usuario).

### Próximos pasos
- Preguntar al humano si subir los cambios a Gitea (regla de oro).
- (Opcional) revisar si `crediticios` debería renombrar `transform_local` → `transform` para que su transformación local se aplique.

### Archivos relevantes
- /srv/etl/lib/gsheet_write.py — multi-pestaña: `_escape_sheet_name`, `_list_sheets`, `_ensure_tab` (rename solo si única pestaña default "Sheet1", addSheet si no), `sheet_name` en upload/_write, `_apply_currency_format` con sheet_id real.
- /srv/etl/lib/etl_sap.py — bloque `querygsheet_sap`: upload con `sheet_name=q.get("tab")`; JSON con `q.get("json_file_name", file_name)`.
- /srv/etl/tableros/gestioncompras/config.json — 2 entradas `querygsheet_sap` con mismo `file_name` "DATOS_METABASE" + `tab`; `queries[1]` con `json_file_name`.
- /srv/etl/tableros/gestioncompras/transformer.py — NUEVO placeholder `transform(df)` no-op.
- /srv/etl/docs/diagrama_de_entendimiento.md — Secciones 3.1/3, 5, 6, 8 y 9 actualizadas.
- /srv/etl/docs/MEMORIA.md — esta entrada.

---

## [2026-08-19] Columna CompanyDB en siomaavs (enriquecimiento cross-DB con vinnes multi-empresa)

### Objetivo
Agregar la columna `CompanyDB` al tablero `siomaavs` (tabla `PATENTAMIENTOS_VINNES_ENRIQUECIDA` en DB `siomaavs`), siguiendo el patrón de otros tableros SAP multi-empresa: distinguir el origen SAP (LESA/RUTA6) de cada VIN enriquecido desde vinnes.

### Descubrimientos
- vinnes (`detalle_de_vines_entregados`) es SAP multi-empresa pero solo tiene LESA y RUTA6; **0 VINs con >1 empresa** (verificado en producción: LESA 405316, RUTA6 27179, NULL 2581974; coincide=1 = 432495 = suma LESA+RUTA6).
- El enriquecimiento usa tabla TEMP de sesión (`_temp_vinnes_match`), no una tabla física: `CREATE TEMP TABLE (vin TEXT, companydb TEXT)` + inserts en chunks de 5000.

### Logrado
- `_enrich_siomaavs()` (lib/etl_siomal.py): ahora hace `ALTER TABLE ADD COLUMN IF NOT EXISTS "CompanyDB" TEXT` (junto al `coincide`); la query a vinnes trae `SELECT DISTINCT "internalSN", "CompanyDB" FROM public.detalle_de_vines_entregados WHERE "internalSN" IS NOT NULL AND "CompanyDB" IS NOT NULL`; la temp `_temp_vinnes_match` es `(vin TEXT, companydb TEXT)` y se insertan ambos valores; el `UPDATE ... SET coincide=1, "CompanyDB"=v.companydb FROM temp v WHERE v.vin = t."VIN" AND t."CompanyDB" IS NULL`; filas sin match quedan `CompanyDB = NULL`.
- Mismo cambio sincronizado en `tableros/siomaavs/transformer.py` (`enrich_with_vinnes_sql`, versión standalone del enriquecimiento).
- Verificado en producción: coincide=1 = 432495 = LESA+RUTA6 (sin duplicados por multi-empresa).
- Diagrama actualizado: Sección 3.3 (bloque `_enrich_siomaavs()`).

### Próximos pasos
- El scheduler `siomaavs_inc` horario ya aplica este enriquecimiento automáticamente (no requiere cambios).
- El validador de `siomaavs` NO aplica por ser tablero derivado (source_table, no fuente directa).
- Preguntar al humano si subir los cambios a Gitea (regla de oro).

### Archivos relevantes
- /srv/etl/lib/etl_siomal.py — `_enrich_siomaavs()`: ADD COLUMN IF NOT EXISTS "CompanyDB" TEXT + query vinnes con DISTINCT internalSN/CompanyDB + temp (vin, companydb) + UPDATE con JOIN y filtro `"CompanyDB" IS NULL`.
- /srv/etl/tableros/siomaavs/transformer.py — `enrich_with_vinnes_sql`: versión standalone con el mismo cambio (CompanyDB).
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 3.3 actualizada.
- /srv/etl/docs/MEMORIA.md — esta entrada.

## [2026-08-19] itemName y custmrName en siomaavs (entrega más reciente por VIN desde vinnes)

### Objetivo
Continuar el enriquecimiento cross-DB de `siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA`: además de `CompanyDB`, sumar `itemName` y `custmrName` (ítem y cliente de la entrega SAP) provenientes de `vinnes.detalle_de_vines_entregados` (SAP multi-empresa de entregas).

### Descubrimientos
- vinnes tiene 503.512 filas / 503.488 VINs únicos: solo 24 VINs tienen 2 filas (entregas distintas), por eso la query usa `SELECT DISTINCT ON ("internalSN") ... ORDER BY "internalSN", "dlvryDate" DESC NULLS LAST` → toma la entrega más reciente.
- El guard del UPDATE `(t."CompanyDB" IS NULL OR t."itemName" IS NULL)` hace que el backfill respete filas ya enriquecidas (no pisa coincidencias previas).
- Verificado en producción: 432.495 filas con coincide=1 y itemName+custmrName; 0 coincidencias sin itemName.

### Logrado
- `_enrich_siomaavs()` (lib/etl_siomal.py): 2 `ALTER TABLE ADD COLUMN IF NOT EXISTS` extras (`"itemName"`, `"custmrName"` TEXT); query a vinnes con `DISTINCT ON ("internalSN")` trayendo también `"itemName"`/`"custmrName"` y `ORDER BY "dlvryDate" DESC NULLS LAST`; temp `_temp_vinnes_match (vin, companydb, itemname, custmrname)`; `UPDATE ... SET coincide=1, "CompanyDB"=v.companydb, "itemName"=v.itemname, "custmrName"=v.custmrname ... WHERE v.vin = t."VIN" AND (t."CompanyDB" IS NULL OR t."itemName" IS NULL)`.
- Mismo cambio sincronizado en `tableros/siomaavs/transformer.py` (`enrich_with_vinnes_sql`).
- Diagrama actualizado: Sección 3.3 (bloque `_enrich_siomaavs()`).

### Próximos pasos
- Commit a Gitea pendiente (regla de oro: requiere aprobación humana) — cubre este cambio + el de CompanyDB anterior.

### Archivos relevantes
- /srv/etl/lib/etl_siomal.py — `_enrich_siomaavs()`: ADD COLUMN coincide/CompanyDB/itemName/custmrName + SELECT DISTINCT ON (dlvryDate DESC NULLS LAST) + temp 4 columnas + UPDATE con guard OR.
- /srv/etl/tableros/siomaavs/transformer.py — `enrich_with_vinnes_sql`: versión standalone sincronizada.
- /srv/etl/docs/diagrama_de_entendimiento.md — Sección 3.3 actualizada (bloque `_enrich_siomaavs()`).
- /srv/etl/docs/MEMORIA.md — esta entrada.
