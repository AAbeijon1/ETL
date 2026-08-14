# Flujo del Tablero Contable

## Tablas y Configuración Incremental

| Query | Tabla PostgreSQL | Incremental | lookback_days |
|-------|------------------|-------------|---------------|
| Reporte de Gestión Ventas | ReportedeGestinVentasConsolidadoVBAULERASYPUBL | ✅ | 2 |
| PENDIENTES DE ENTREGA | PENDIENTESDEENTREGA | ❌ | - |
| Informe Órdenes de Venta | InformerdenesdeVenta_ReportexLneaTodaslasUNSinFiltros | ✅ | 1 |
| Query Gastos Fijos | QueryparaBasedeDatosGastosFijos | ✅ | 3 |
| Trazabilidad Entregas | TrazabilidadEntregasFCMotos | ✅ | 1 |
| Patentamientos (Siomaa) | Patentamientos | ✅ | 1 |

## Diagrama ASCII del Flujo

```text
main.py contables sap incremental
         │
         ▼
etl_cli.py --incremental flag detected
         │
         ▼
etl_sap.py -- incremental_mode=True
         │
         ├── For each query IN config:
         │   ├── IF incremental=true AND has SAP params [%0]/[%1]:
         │   │     └─▶ SELECT last_date FROM table
         │   │     └─▶ INSERT start_date/end_date calculated
         │   │     └─▶ APPEND mode (not replace)
         │   │
         │   ├── IF incremental=true AND NO SAP params:
         │   │     └─▶ SKIP (ej: PENDIENTES DE ENTREGA)
         │   │
         │   └── IF incremental=false:
         │         └─▶ SKIP (solo full load)
         │
         ▼
sap_conn.py --get_incremental_dates()
         │
         ▼
execute_query_to_df_chunks() with date range
```

## Archivos Involucrados

```
main.py
    └── lib/etl_cli.py (orquestador, detección incremental)
            ├── lib/etl_config.py (carga config.json)
            ├── lib/etl_sap.py ⭐ (SAP pipeline con incremental)
            │       └── lib/sap_conn.py (get_incremental_dates, execute_query_to_df_chunks)
            ├── lib/etl_siomal.py (Siomaa pipeline con incremental)
            │       └── lib/siomaa_conn.py (fetch_and_save_siomaa)
            └── lib/etl_pg.py (psql_insert_copy COPY FROM STDIN)
```

## Comandos

- `*/5 * * * * python main.py contables sap incremental` → cron_inc.log
- `python main.py contables sap` → full load (todas las queries incluido PENDIENTES DE ENTREGA)

## Casos Especiales

- **PENDIENTES DE ENTREGA**: No tiene parámetros SAP [%0]/[%1], se procesa solo en full load
- **Queries sin incremental**: Se saltan en modo incremental para evitar appends duplicados
- **Lock file**: `/srv/etl/.locks/cron_inc.lock` con expiración automática 15 min