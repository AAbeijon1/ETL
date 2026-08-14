# Diagramas y Flujos del Ecosistema ETL

## 1. Arquitectura Modular

El sistema está diseñado para ser ligero y desacoplado. Cada módulo tiene una responsabilidad única.

```text
╔════════════════════════════════════════════════════════════════════════════════════════════════════
                               ARQUITECTURA DEL SISTEMA ETL (BUSINESS INTELLIGENCE)
════════════════════════════════════════════════════════════════════════════════════════════════════

   [ DISPARADORES ]          [ ORQUESTACIÓN Y CONTROL ]              [ CAPA DE CONFIGURACIÓN ]
  ──────────────────        ────────────────────────────            ───────────────────────────
   (A) Cron (* * * * *) ──▶ [ scheduler.py ]                       /srv/etl/tableros/
   (B) Manual CLI      ──▶   [ main.py → etl_cli.py ]             └── <nombre_tablero>/
                                │                                       ├── config.json
                                ▼                                       ├── transformer.py
                          [ .locks/ + etl_cli.py ]                      └── ...
                                │
                                └─▶ Loop de Tableros ──┐
                                                       ▼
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
                                     └─▶ Regex Date: YYYY-MM-DD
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
 DB: ventas                                                                    (Forense de Datos)
 DB: finanzas                                                                  ├─▶ SUM(Origen)
 DB: contables                                     ◀───────────────────────────┤       vs
 DB: ...                                                                       └─▶ SUM(Destino)
                                                                                  (Error < 0.01%)
      │
      ▼
 [ METABASE ] ──▶ (Dashboards de Negocio)
════════════════════════════════════════════════════════════════════════════════════════════════════
```

## 2. El Ciclo de Vida de una Query SAP

El flujo desde que se detecta una query en SAP hasta que llega a PostgreSQL:

   1. **Descubrimiento**: `etl_sap` consulta el Query Manager (`OUQR`/`OWTR`) de las 4 empresas.
2. **Esquema**: Se obtiene la unión de todas las columnas posibles entre las 4 fuentes.
3. **Preparación**: Si tabla existe → `DROP TABLE`; Crea tabla vacía → `replace`.
4. **Extracción**: Se ejecuta la query en bloques de 5,000 filas por empresa.
5. **Transformación Global**: `lib/transformer.py` inyecta `CompanyDB` y formatea fechas.
6. **Transformación Local**: Si existe `tableros/<nombre>/transformer.py`, se aplica.
7. **Carga**: `psql_insert_copy` envía el bloque vía `COPY` (Bulk) con `append` para no sobrescribir datos de empresas anteriores.

## 3. Sistema de Validación (Integridad)

Para asegurar que no hay pérdida de datos, `main_validador.py` realiza lo siguiente:

```text
  SAP HANA (Origen)                   PostgreSQL (Destino)
  ─────────────────                   ────────────────────
  SELECT COUNT(*)     ──── Compare ────▶ SELECT COUNT(*)
  SELECT SUM(Importe) ──── Compare ────▶ SELECT SUM(Importe)
                               │
                               ▼
                    ¿Diferencia < 0.01%?
                    (Si no, EXIT 1)
```

## 4. Schedule de Pipelines (Scheduler Interno)

El sistema usa `scheduler.py` que se ejecuta vía cron `* * * * *` (cada 60s). Un solo scheduler decide qué pipeline ejecutar según prioridad y ventana horaria.

| Pipeline | Intervalo | Prioridad | Ventana | Log |
| :--- | :--- | :--- | :--- | :--- |
| **contables_inc** | 300s (5 min) | 1 | 24/7 | `cron_inc.log` |
| **sheets** | 1800s (30 min) | 2 | 24/7 | `cron_sheets.log` |
| **crediticios** | 3600s (1 hora) | 3 | 24/7 | `cron_crediticios.log` |
| **transporteplanta** | 3600s (1 hora) | 3 | 24/7 | `cron_transporteplanta.log` |
| **sap_full** | 28800s (8 horas) | 4 | 24/7 | `cron_sap.log` |
| **siomaa** | 86400s (24 horas) | 5 | 00:00-06:00 | `cron_siomal.log` |
| **carros** | 86400s (24 horas) | 5 | 24/7 | `cron_carros.log` |

## 5. Gestión de Locks (Anti-solapamiento)

El sistema genera archivos `.lock` en `/srv/etl/.locks/`. 
- Si el proceso anterior sigue vivo (verificado por PID), la nueva ejecución termina con `SKIP`.
- Si el lock tiene más de 15 minutos, se considera "zombie" y se elimina automáticamente.

## 6. Comandos de Ejecución Comunes

| Comando | Descripción |
|---------|-------------|
| `python main.py` | Ejecuta todos los tableros |
| `python main.py sap` | Solo pipeline SAP (todos los tableros con queries) |
| `python main.py sheets` | Solo pipeline Google Sheets |
| `python main.py siomaa` | Solo pipeline Siomaa API |
| `python main.py depc` | Solo pipeline DEPC |
| `python main.py sqlserver` | Solo pipeline SQL Server |
| `python scheduler.py` | Arranca el scheduler manualmente |
| `python main.py <tablero>` | Tablero específico (todas sus fuentes) |
| `python main.py <tablero> sap` | Tablero filtrado por fuente |
| `python main.py <tablero> sap incremental` | Tablero en modo incremental (solo queries configuradas) |
| `python main_validador.py <tablero>` | Valida integridad del tablero |

## 7. Sincronización Incremental

### Modo Incremental
- Activado con: `python main.py contables sap incremental`
- Solo ejecuta queries que tengan `"incremental": {"lookback_days": N}` en config.json
- Usa `lookback_days` para determinar rango de fechas retroactivo (`start_date`, `end_date`)
- INSERT con `append` en lugar de `replace` para evitar duplicados
- **Nota**: El flujo full load también usa `append` después de `DROP TABLE` para preservar datos de todas las empresas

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
- Lock file: `/srv/etl/.locks/cron_inc.lock` con expiración 15 min

## 8. Tableros Especiales

### Tableros Solo Google Sheets
Algunos tableros (ej: `finanzas`) solo tienen `google_sheets` en su config.json. Estos:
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
Tableros que combinan múltiples fuentes (ej: `contables` tiene `queries` + `sqlserver_queries`):
- Se procesan en orden: Google Sheets → Siomaa → DEPC → SQL Server → SQLite → SAP
- Cada fuente actualiza su tabla correspondiente

### Tableros con Excel Adjunto
Tableros como `transportes` pueden tener queries con archivos Excel adjuntos via parámetros `queryexcel_sap` y `excel`:
- Se descargan los archivos desde Google Drive
- Se procesan como hojas adicionales del spreadsheet principal

### Cache Inteligente de Excel
- Los archivos Excel se cachean en `cache/excel/`
- Se verifica `modifiedTime` contra la versión en Google Drive
- Si el remoto es más nuevo, se fuerza la descarga automáticamente
- Las hojas vacías o sin columnas se saltan silenciosamente

## 9. Validación de Integridad

### Validación SAP
```bash
python main_validador.py ventas  # Compara SAP vs PostgreSQL por empresa
```

### Validación Google Sheets  
```bash
python main_validador.py finanzas  # Compara Sheets vs PostgreSQL
```

El validador:
- Obtiene datos frescos desde la fuente
- Calcula sumas y conteos de columnas numéricas
- Compara contra PostgreSQL (tolerancia < 0.01%)
- Reporta discrepancias con detalle de columna y empresa/fuente