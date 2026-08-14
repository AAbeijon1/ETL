# INSTRUCCIONES DEL PROYECTO ETL

## 1. Recuperación de contexto (al iniciar un chat)
Tu PRIMERA acción antes de responder debe ser:
1. Leer `/srv/etl/docs/AGENTS.md` (reglas y convenciones del repo).
2. Leer `/srv/etl/docs/diagrama_de_entendimiento.md` — NO las 1300 líneas: leé SOLO las secciones relevantes a la tarea, ubicándolas por su ENCABEZADO (los números de línea cambian con cada edición). Estructura del documento:
   - `## 1. PUNTOS DE ENTRADA (Entry Points)`
   - `## 2. DIAGRAMA DE DETECCIÓN DEL MOTOR (Árbol de Decisión Completo)`
   - `## 3. DIAGRAMA DE CADA PIPELINE (Flujo Interno)` — subsecciones `### 3.X` (3.2 = Google Sheets → process_sheets_tablero())
   - `## 4. DIAGRAMA DEL SISTEMA DE LOCKS`
   - `## 5. DIAGRAMA DEL FLUJO DE ARCHIVOS Y LOGS`
   - `## 6. DIAGRAMA DEL FLUJO DE DATOS (Data Flow)`
   - `## 7. DIAGRAMA DEL CICLO INCREMENTAL vs FULL`
   - `## 8. MAPA DE CONDICIONES Y DECISIONES (Por Archivo)`
   - `## 9. MAPA DE CADA ARCHIVO Y SU RESPONSABILIDAD`
   - `## 10. DIAGRAMA DEL SISTEMA DE MONITOREO`
   - `## 11. LEYENDA DE SÍMBOLOS`
3. Leer la ÚLTIMA entrada de `/srv/etl/docs/MEMORIA.md` para tomar contexto de conversaciones previas.
4. Ojo: el diagrama puede estar desactualizado respecto al código real. Si algo contradice el código, confiá en el código y notá la discrepancia al reportar.

## 2. Actualización de memoria — AUTOMÁTICA
Al finalizar cada tarea o conversación relevante, cuando ocurra ALGUNO de estos eventos:
- Se creó, modificó o eliminó un archivo del proyecto.
- Cambió la arquitectura, un pipeline o un punto de entrada.

DEBES invocar automáticamente al subagente `memory-keeper` (herramienta Task), SIN esperar a que el usuario lo pida, reportándole:
1. Qué cambio se realizó.
2. Qué secciones del diagrama se vieron afectadas (con número/encabezado de sección).
3. El resumen de la conversación (objetivo, descubrimientos, logrado, próximos pasos, archivos relevantes).

REGLAS del disparo automático:
- NO invoques a memory-keeper por las ediciones que el propio memory-keeper haga en `docs/`. Solo responde a cambios de tareas tuyas.
- Tampoco lo invoques por micro-cambios triviales: agrupá varios cambios de una misma sesión en UNA invocación al final de la tarea.
- Si `memory-keeper` no estuviera disponible, actualizá `/srv/etl/docs/diagrama_de_entendimiento.md` y `/srv/etl/docs/MEMORIA.md` directamente siguiendo sus reglas.

## 3. Subagentes de control de calidad — DISPARO AUTOMÁTICO y BAJO DEMANDA
Estos subagentes complementan a memory-keeper: vigilan el código, la config, el scheduler y la integridad de datos. Aplican las mismas reglas generales del disparo automático (agrupar micro-cambios, no re-invocar por ediciones de subagentes).

### Disparo automático (tras cambios tuyos)
- **`code-guardian`** — invocalo SIEMPRE que modifiques código: `lib/*.py`, `main*.py`, `scheduler.py`, `scripts/*.py`, `tableros/*/transformer.py`. Reporta checklist contra las reglas de oro (bulk loading COPY, CompanyDB, locks, incremental, sin secrets, clean_name). NO edita: solo revisa.
- **`config-guardian`** — invocalo SIEMPRE que crees/modifiques un `tableros/*/config.json`. Valida estructura (JSON, claves, query+table_name, tablas únicas, lookback_days, use_checkpoint). NO verifica existencia de queries en SAP/Drive (las replican bajo demanda).
- **`scheduler-auditor`** — invocalo SIEMPRE que modifiques `scheduler.py` o `scheduler_state.json`. Audita ventanas, prioridades, estado y locks; detecta instancias duplicadas/zombies del scheduler con `ps aux` y reporta pipelines corridos a medias (sugiere el `kill <PID>`, no lo ejecuta).

### Bajo demanda (manual)
- **`log-diagnostician`** — cuando haya un error de pipeline/tablero: cruza `cron_*.log` con `sync_history.db` y diagnostica la causa raíz.
- **`validador-runner`** — para verificar integridad de datos: ejecuta `python main_validador.py <tablero|fuente>` y resume OK/diffs/no validadas.
- **`diagram-guard`** — cuando se sospeche que el diagrama quedó desactualizado: compara código real vs `diagrama_de_entendimiento.md` (firmas, pipelines, fuentes) y propone el diff para que `memory-keeper` lo aplique. NO edita.
- **`schema-integrity`** — ANTES de modificar un tablero en producción: audita la DB de destino (tablas/vistas existentes, vistas `_Detalle`, riesgo de DROP CASCADE de `etl_pg.py`) y recomienda dry-run del validador.
- **`sql-reviewer`** — ante "¿por qué este tablero tarda?": revisa incremental vs full, tipos de columna (fechas en TEXT), índices y uso de `sync_database_tables`.
- **`refactor-dedup`** — para unificar lógica duplicada (etl_sap vs querygsheet vs queryexcel vs runners) y eliminar código muerto SIN cambiar comportamiento. Coordinar con `memory-keeper`.
- **`pipeline-builder`** — para crear un tablero nuevo o conectar una fuente nueva siguiendo el patrón del repo (etl_<fuente>.py con retry/cache, config.json, transformer.py, registro en etl_cli.py, fila en scheduler.py). Después de usarlo, invocar `config-guardian` + `code-guardian`.
- **`monitor-config`** — al agregar un pipeline/tablero nuevo sin monitoreo: genera el watcher en `monitor/watchers/` para que aparezca en el backend FastAPI:8001.

### Orden típico al cerrar una tarea de código
1. `code-guardian` (y `config-guardian`/`scheduler-auditor` si aplica) → validación de calidad.
2. `validador-runner` si el cambio afecta datos de un tablero.
3. `memory-keeper` → actualizar diagrama + MEMORIA.md.
4. Si el validador reportó diffs o hay error, `log-diagnostician` para profundizar.
5. Si se agregó un pipeline/tablero o fuente nueva: `monitor-config` + `pipeline-builder` ya se usaron en su creación; `diagram-guard` puede verificar drift del diagrama antes de cerrar.

## 4. Regla de oro — Versionado Git (Gitea) con aprobación humana
- **NUNCA ejecutar `git commit`, `git push`, `git add` masivos ni inicializar repos sin aprobación explícita del humano.**
- Tras cada cambio del proyecto (código, config, docs, etc.), el agente DEBE preguntar al humano si quiere subir los cambios a Gitea (`origin/master`, repo `aabeijon/ETL`).
- Solo se sube con el OK explícito del humano. Aplica al agente principal y a TODOS los subagentes (memory-keeper, code-guardian, etc.).
- Los archivos de secretos (`conf/`, `monitor/.env`, `*.env` reales), logs, `cache/`, `exports/`, `*.db`, `.venv/`, `__pycache__` NUNCA se versionan (ver `.gitignore`).
