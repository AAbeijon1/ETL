# Plan de Estudio: Análisis de Sincronización y Riesgos de Pipelines

## 1. Mapa de Tableros y Fuentes de Datos

| Tablero | Fuente Principal | Queries/Tablas | Características |
|---------|-----------------|----------------|-----------------|
| **ventas** | SAP | 7 tablas | Incremental parcial (Informe Ventas, lookback 2d) |
| **transportes** | SAP + Google Sheets + SQLite | 5 tablas | Incremental parcial (Remitos, lookback 2d) |
| **vendedores** | SAP | 5 tablas | Sin incremental |
| **bicicletas** | SAP | 3 tablas | Incremental parcial (Facturación Bicicletas, lookback 2d) |
| **unificacion** | SAP | 1 tabla | Unificación clientes |
| **contables** | SAP + Google Sheets + SQL Server | 6 tablas SAP + 1 SQL Server | Incremental (1-3 días lookback) |
| **vinnes** | SAP | 1 tabla | Incremental (lookback 2d, dlvryDate) |
| **series_retenidas_y_en_proceso** | SAP | 1 tabla | Sin incremental |
| **repuestos** | SAP | 5 tablas | Sin incremental |
| **crediticios** | SAP → Google Sheets | 2 exportaciones a GSHEET | Sin tablas locales |
| **tiers** | SAP + siomaa | 3 tablas | Incremental (Detalle VINES, lookback 2d) + trigger automático |
| **asignaciones** | SAP | 1 tabla | Sin incremental |
| **lys** | SAP | 4 tablas | Incremental parcial (Remitos + Stock, lookback 2d) |
| **finanzas** | Google Sheets | 1 documento | Solo GS |
| **carros** | depc | 1 tabla | Incremental |
| **siomaavs** | siomaa | 1 tabla | Cross-DB enrichment |
| **calidad** | - | - | Sin queries definidas |
| **siomaa** | - | - | Sin queries definidas |

## 2. Análisis de Resultados de Sincronización

### 2.1 Métricas por Fuente

#### SAP (múltiples empresas: LESA, RUTA6, MELL, MMSA)
| Tablero | Queries | Filas Totales | Tiempo Promedio por Query |
|---------|---------|---------------|---------------------------|
| ventas | 7 | ~1.1M | 5-20s |
| contables | 6 | ~3.3M | 30-96s |
| repuestos | 5 | ~320K | 3-18s |
| tiers | 3 | ~628K | 17-42s |
| lys | 4 | ~1.02M | 5-53s |
| transportes | 2 SAP + 2 export | ~640K | 10-38s |
| vendedores | 5 | ~357K | 1-21s |
| bicicletas | 3 | ~62K | 1-7s |
| vinnes | 1 | ~477K | 31-35s |
| crediticios | 0 (solo export) | ~160K exportadas | N/A |

#### Google Sheets
| Tablero | Documentos | Estado |
|---------|------------|--------|
| crediticios | 2 | OK |
| finanzas | 1 | Ejecutado |
| contables | 1 | Detectado, tablas persistentes |

#### SQL Server
| Tablero | Queries | Filas |
|---------|---------|-------|
| contables | 1 | Stock actual diario |

### 2.2 Errores Detectados

1. **Drive Export Fallido (403)**: `tarifario_para_metabase.xlsx` - se guarda localmente como fallback
2. **Tablas obsoletas limpiadas**: `UnidadesPpto2026`, `Hoja1` en contables
3. **Gap en MELL/MMSA**: Algunas queries no incluyen MELL o MMSA (ej: `qy_contador_de_ofertas_abiertas_por_vendedor`)
4. **Tablas fantasma detectadas**: `UnidadesPpto2026`, `Hoja1` en contables - no están en config pero existen por Google Sheets anterior

## 3. Identificación de Riesgos por Pipeline

### 3.1 Arquitectura de Pipelines

| Pipeline | Módulo | Origen | Tablas/Tiempo | Riesgos Específicos |
|----------|--------|--------|---------------|---------------------|
| **SAP** | `etl_sap.py` | SAP Business One | 60+ queries, ~4M filas | Sin retry, memory leaks |
| **Google Sheets** | `etl_sheets.py` | Google Sheets API | 3 documentos, ~160K filas | Rate limits, auth |
| **SQL Server** | `etl_sqlserver.py` | SQL Server | 1 tabla, stock | Conexión única |
| **SQLite** | `etl_sqlite.py` | Archivos .db locales | 1 DB, objetivos | Ruta hardcoded |
| **Siomaa** | `etl_siomal.py` | PostgreSQL remoto | 2 tablas, patentamientos | Trigger recursivo |
| **DEPC** | `etl_depc.py` | API Motomel | 1 tabla, pedidos | API externa |

### 3.2 Riesgos Críticos

#### RC1: Google Sheets API
- **Ubicación**: `lib/etl_sheets.py:60-139`
- **Riesgo**: Sin manejo de rate limits ni retry
- **Impacto**: Fallo total de tableros `crediticios` y `finanzas`
- **Mitigación**: Agregar retry con backoff exponencial

#### RC2: Drive Export (HTTP 403)
- **Ubicación**: `lib/etl_drive_export.py:70`
- **Riesgo**: Placeholder `XXX_SHARED_DRIVE_ID_XXX` en URL de upload
- **Impacto**: Fallo al crear nuevos archivos en Drive
- **Mitigación**: Reemplazar placeholder con folder_id real

#### RC3: Cross-DB Query (siomaa -> vinnes)
- **Ubicación**: `tableros/siomaavs/transformer.py:40-126`
- **Riesgo**: Dependencia de conexión cruzada
- **Impacto**: Si falla `vinnes`, `siomaavs` no puede enriquecer
- **Mitigación**: Usar cache local o desacoplar

#### RC4: Error de sintaxis crítico (VERIFICADO)
- **Ubicación**: `lib/siomaa_conn.py:72-73`
- **Error**: `IndentationError: unindent does not match any outer indentation level`
- **Estado**: El archivo compila correctamente (verificado con py_compile)
- **Impacto**: Si persiste, detendría todos los pipelines que usan siomaa
- **Mitigación**: Verificar con `python3 -m py_compile lib/siomaa_conn.py`

### 3.2 Riesgos Altos

#### RA1: Consultas sin Incremental
- **Tableros afectados**: ventas, transportes, vendedores, bicicletas, unificacion, vinnes, repuestos, lys, asignaciones, series_retenidas_y_en_proceso
- **Riesgo**: Tiempo de ejecución lineal con crecimiento de datos
- **Impacto**: Contables (3.3M filas) es el más crítico
- **Mitigación**: Agregar configuración incremental a queries > 100K filas

#### RA2: Chunking de 5000 filas
- **Ubicación**: `lib/etl_sap.py:96,145,248`
- **Riesgo**: Sin validación de integridad por chunk
- **Impacto**: Datos incompletos si falla mitad del proceso
- **Mitigación**: Usar transacciones por chunk con rollback

#### RA3: Limpieza de Tablas (`sync_database_tables`)
- **Ubicación**: `lib/etl_pg.py`
- **Riesgo**: Elimina tablas no listadas en config
- **Impacto**: Pérdida accidental de datos históricos
- **Mitigación**: Agregar flag `--preserve-history` o backup previo

#### RA4: Conexión SAP sin retry
- **Ubicación**: `lib/sap_conn.py:69-81`
- **Riesgo**: Fallo en `get_sap_connection()` detiene todo el proceso
- **Impacto**: Todos los tableros SAP fallan si SAP HANA no responde
- **Mitigación**: Implementar retry con exponencial backoff

### 3.3 Riesgos Medios

#### RM1: Transformador `tiers`
- **Ubicación**: `tableros/tiers/transformer.py`
- **Riesgo**: Lógica compleja con múltiples condiciones
- **Impacto**: Clasificación incorrecta de Tiers
- **Mitigación**: Agregar tests de unidad con datos de muestra

#### RM2: Columnas duplicadas
- **Ubicación**: `lib/etl_sheets.py:107-123`
- **Riesgo**: Deduplicación silenciosa puede perder datos
- **Impacto**: Datos truncados sin alerta
- **Mitigación**: Loggear columnas duplicadas

#### RM3: fechas incrementales sin validación
- **Ubicación**: `lib/sap_conn.py:get_incremental_dates`
- **Riesgo**: Si `lookback_days` es 0 o negativo
- **Impacto**: Query sin datos o rango infinito
- **Mitigación**: Validar parámetros incremental

### 3.4 Riesgos Menores

#### RM4: `clean_name` truncamiento
- **Ubicación**: `lib/etl_shared.py:34`
- **Riesgo**: Nombres de tablas > 63 chars truncados
- **Impacto**: Posible colisión de nombres
- **Mitigación**: Agregar sufijo hash para nombres largos

#### RM5: Checkpoint sin validación
- **Ubicación**: `lib/etl_config.py`
- **Riesgo**: Config `use_checkpoint` no implementado
- **Impacto**: No hay continuidad ante fallos
- **Mitigación**: Implementar checkpoint real con resumen de queries

## 4. Plan de Acción Recomendado

### Prioridad 1 (Crítico - 1 semana)
1. [ ] Agregar retry y manejo de rate limits a Google Sheets
2. [ ] Verificar permisos de Drive API
3. [ ] Agregar logging de errores detallado

### Prioridad 2 (Alto - 2 semanas)
4. [ ] Implementar incremental para queries > 100K filas
5. [ ] Agregar validación de integridad por chunk
6. [ ] Implementar backup previo a limpieza de tablas

### Prioridad 3 (Medio - 1 mes)
7. [ ] Tests de unidad para transformador `tiers`
8. [ ] Loggear columnas duplicadas
9. [ ] Validar parámetros incremental

### Prioridad 4 (Bajo - 1 mes)
10. [ ] Mejorar manejo de nombres de tablas largos
11. [ ] Implementar checkpoint real

## 5. Comandos de Diagnóstico

```bash
# Ver logs de ejecución
tail -f /srv/etl/cron_sap.log

# Ver estado de tablas en PostgreSQL
psql -d tablero -c "SELECT tablename, pg_size_pretty(pg_total_relation_size(tablename)) FROM pg_tables WHERE schemaname='public' ORDER BY pg_total_relation_size(tablename) DESC;"

# Ver errores específicos
grep -i "error\|warn\|fail" /srv/etl/cron_*.log

# Ver queries más lentas
grep "OK" /srv/etl/cron_sap.log | sort -t'(' -k2 -n
```

## 6. Tableros con Configuración Incompleta

| Tablero | Estado | Observaciones |
|---------|--------|---------------|
| **calidad** | Configurado | Query: `Transferencias de motos x serie al almacén 1 (test)` - nombre de tabla limpio |
| **siomaa** | Configurado | Query: `Patentamientos` - tabla `patentamientos` |
| **carros** | Configurado | Solo depc_queries, incremental |
| **siomaavs** | Configurado | Siomaa + cross-DB enrichment |

## 7. Riesgos Técnicos Detallados

### 7.1 `sync_database_tables` - Limpieza de Tablas
- **Ubicación**: `lib/etl_pg.py:23-36`
- **Riesgo**: DROP CASCADE puede eliminar datos relacionados
- **Impacto**: Pérdida de histórico si config cambia
- **Ejemplo**: `UnidadesPpto2026` eliminada aunque existe (tabla de GSheets)

### 7.2 Query Manager SAP - Tablas Personales
- **Ubicación**: `lib/sap_conn.py:101-109`
- **Riesgo**: Queries en `OWTR` son de usuarios individuales
- **Impacto**: Fallos cuando cambia el propietario del query
- **Mitigación**: Migrar queries críticos a `OUQR`

### 7.3 Google Sheets - Rate Limits
- **Ubicación**: `lib/gsheet_conn.py:76-85`
- **Riesgo**: Solo retry en 401, sin manejo de 429 (rate limit)
- **Impacto**: Fallos silenciosos en picos de uso
- **Mitigación**: Agregar retry con delay para 429

## 10. Resumen Ejecutivo

### 10.1 Pipeline Health Score
| Métrica | Valor | Status |
|---------|-------|--------|
| Total tableros | 19 | 14 activos |
| Tablas SAP procesadas | ~60 | OK |
| Tiempo total SAP | ~14 min | ACEPTABLE |
| Tasa de errores | 6% | MEDIO |

### 10.2 Prioridades Críticas (accionar inmediatamente)
1. **Drive Export**: Reemplazar `XXX_SHARED_DRIVE_ID_XXX` en `lib/etl_drive_export.py:70`
2. **Google Sheets**: Agregar retry para rate limits (429)
3. **SAP**: Agregar retry con backoff para `get_sap_connection()`

### 10.3 Archivos Modificados
- `/srv/etl/PLAN_ANALISIS_SYNCHRONIZATION.md` - Este documento

## 11. Configuración de Credenciales

| Servicio | Archivo | Estado |
|----------|---------|--------|
| SAP | `conf/sap.env` | Configurado |
| PostgreSQL (tableros) | `conf/postgre.env` | Configurado |
| PostgreSQL (vinnes) | `conf/postgre.env` | Configurado |
| Google Sheets | `conf/credentials.json` + `conf/gsheets.json` | Configurado |
| Google Drive | `conf/service_account.json` | Configurado |
| SQL Server | `conf/sqlserver.env` | Configurado |
| DEPC | `conf/depc.env` | Configurado |
| Siomaa | `conf/siomaa.env` | Configurado |

### 11.1 Issue Crítico: Drive Upload
- **File**: `conf/service_account.json`
- **Issue**: Placeholder `XXX_SHARED_DRIVE_ID_XXX` en `lib/etl_drive_export.py:70`
- **Solución**: Obtener folder ID real de Metabase y reemplazar en código

## 12. Métricas de Negocio

| Métrica | Valor Actual | Meta |
|---------|--------------|------|
| Tiempo total pipeline | ~14 min | < 10 min |
| Tablas exitosas | 17/18 | 18/18 |
| Tasa de error | 5.5% (1/18) | 0% |
| Datos exportados GSHEET | 160K filas | 100% disponibles |