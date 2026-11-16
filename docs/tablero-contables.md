# Tablero: Contables

## 1. Definición del Tablero
Propósito: Reportes de gestión contable, stock, ofertas, gastos fijos y trazabilidad. Ubicación: `tableros/contables/config.json`.

## 2. Queries e Ingesta

### SAP (17 queries, 5 con incremental)
| Query | Tabla Destino | Origen | Incremental |
|-------|---------------|--------|-------------|
| Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL. | `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` | SAP OUQR | lookback: 2d, DocDate |
| Informe de Auditoria de Stocks | `Informe_de_Auditoria_de_Stocks` | SAP OUQR | No |
| Stock Valorizado por Almacén | `Stock_Valorizado_por_Almacen` | SAP OUQR | No |
| Informe Ofertas de Venta_Reporte x Línea | `Informe Ofertas de Venta_Reporte` | SAP OUQR | lookback: 2d, DocDate |
| PENDIENTES DE ENTREGA MOTOS | `pendientesdeentrega` | SAP OUQR | No |
| Reporte para Valuación de Inventario_Historia de Movimientos | `reporte_para_valuacion_de_inventario_historia_de_movimientos` | SAP OUQR | No (solo sap_full 8h) |
| Intercompany | `intercompany` | SAP OUQR | No |
| Producción: análisis de EP y RP vinculdas a Orden de Fab. v1 | `produccion_analisis_de_ep_y_rp_vinculdas_a_orden_de_fab` | SAP OUQR | No |
| Informe Órdenes de Venta_Reporte x Línea | `InformerdenesdeVenta_ReportexLneaTodaslasUNSinFiltros` | SAP OUQR | lookback: 1d, DocDate |
| Query para Base de Datos / Gastos Fijos | `QueryparaBasedeDatosGastosFijos` | SAP OUQR | lookback: 180d (6 meses), RefDate, run_separate → job horario contables_gastosfijos |
| Trazabilidad Entregas / FC - Motos | `TrazabilidadEntregasFCMotos` | SAP OUQR | lookback: 1d, Fecha Factura |
| Lista de precios 01 | `lista_de_precios_01` | SAP OUQR | No (full, job contables_precios 1h) |
| Lista de precios VEH | `lista_de_precios_veh` | SAP OUQR | No (full, job contables_precios 1h) |
| Tipos de cambio | `tipos_de_cambio` | SAP OUQR (solo LESA) | No (full, job contables_tiposcambio 1h) |
| Balance Provisional | `balance_provisional` | SAP OUQR | No (full, job contables_balance 1h) |
| Aging de clientes LG | `aging_clientes` | SAP OUQR | No (full, job contables_aging 1h) |
| Aging de proveedores LG | `aging_proveedores` | SAP OUQR | No (full, job contables_aging 1h) |

### Google Sheets
| Documento | Hojas |
|-----------|-------|
| 1P9NTdEREjhLh6TrpzxTcpkotUeky7J8G | UnidadesPpto2026, Hoja1 |

## 3. Dependencias
- **Pipelines requeridos:** SAP + Sheets + Siomaa + DEPC (`python main.py contables`,
  `python main.py contables sap incremental`, `python main.py contables siomaa`,
  `python main.py contables depc`). Ya NO se invoca `sqlserver`.
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **Transformaciones:** Global (CompanyDB + normalización de fechas)

## 4. Características
- Tablero más complejo del ecosistema: **4 fuentes** (SAP, Sheets, Siomaa, DEPC) y **22 tablas declaradas** (17 SAP + 1 DEPC + 3 Siomaa + sincro_date). Ya NO incluye SQL Server ni `stock_actual` (eliminados 2026-10-30).
- Modo incremental para 5 queries SAP (lookback 1-2 días; Gastos Fijos: 180 días / RefDate / run_separate → job horario propio `contables_gastosfijos` cada 1h con ventana móvil de 6 meses)
- Modo full load para 12 queries SAP (Auditoria Stocks, Stock Valorizado, Pendientes Entrega, Valuación Inventario, Intercompany, Producción EP/RP, Lista de precios 01, Lista de precios VEH, Tipos de cambio, Balance Provisional, Aging de clientes LG, Aging de proveedores LG)
- **Listas de precios (2026-10-30):** 2 queries full nuevas → `lista_de_precios_01` (existe en las 4 empresas: LESA/RUTA6/MELL/MMSA; filtro `ListName='Lista de precios 01' AND validFor='Y' AND Price>0`; carga inicial 89.491 filas) y `lista_de_precios_veh` (SOLO LESA; filtro `ListName='Listas de precios Vehículos'`; 10.617 filas; tabla SEPARADA por requisito del usuario). Corren por el job horario propio `contables_precios` (cada 1h, full, filtro query "Lista de precios") → `cron_contables_precios.log`. Sin incremental → se saltean en `contables_inc`.
- **Tipos de cambio (2026-10-30):** query full nueva → `tipos_de_cambio` (SOLO LESA; pivote de cotizaciones desde 2023-01-01 — Fecha + USD/EUR/CNY/BRL/DIR/JPY — desde ORTT, sin parámetros [%0]/[%1] → full; carga inicial 1.400 filas, CompanyDB=LESA). Corre por el job horario propio `contables_tiposcambio` (cada 1h, full, filtro query "Tipos de cambio") → `cron_contables_tiposcambio.log`. Sin incremental → se saltea en `contables_inc`. Nota de datos: la tabla ORTT de SAP contiene fechas anómalas reales (RateDate max = 2202-11-03 y una fila 2026-11-23, futura) — data quality del origen, NO del pipeline (verificado directo en SAP).
- **Balance Provisional (2026-11-02):** query full nueva → `balance_provisional` (existe en las 4 empresas LESA/RUTA6/MELL/MMSA con SQL idéntico; parámetros `[%0]`=desde y `[%1]`=hasta → con el default del ETL en full: 2021-06-01→hoy; salida de una fila por cuenta con Número de Cuenta, Nombre de Cuenta, Saldo Inicial, Débito Período, Crédito Período, Saldo Final + CompanyDB; SIN columna de fecha → no aplica incremental → full load DROP + recarga). Carga inicial 2.673 filas (LESA 1047 / RUTA6 448 / MELL 453 / MMSA 725), ~4s, exit 0. Corre por el job horario propio `contables_balance` (cada 1h, full, filtro query "Balance Provisional") → `cron_contables_balance.log`; se saltea en `contables_inc`. ⚠ Operativo: al ser full, la tabla se DROPea y recrea cada hora (~4-7s de ventana sin tabla) — tenerlo en cuenta para consumidores en Metabase.
- **Aging Clientes / Proveedores (2026-11-05, pedido de Giselle):** 2 queries full nuevas para el tablero de negocio "Aging Clientes / Proveedores" → `aging_clientes` ("Aging de clientes LG"; 4 empresas; 11.231 filas: LESA 6.900 / RUTA6 997 / MELL 611 / MMSA 2.723; columnas Código Cliente, Nombre Cliente, Cuenta Asociada, Descripción Cuenta, Clase Documento, Nro Documento, Fecha Contabilización, Importe Vencido, Días de Mora, Rango de Mora, Año + CompanyDB) y `aging_proveedores` ("Aging de proveedores LG"; 4 empresas; 6.469 filas: LESA 4.612 / RUTA6 736 / MELL 173 / MMSA 948; columnas análogas + Importe ME). Sin parámetros `[%0]`/`[%1]`; Días de Mora/Rango de Mora se calculan contra `CURRENT_DATE` → snapshot a hoy → full load DROP + recarga. Corren juntas por el job horario propio `contables_aging` (cada 1h, full, filtro query "Aging") → `cron_contables_aging.log`; se saltean en `contables_inc`. ⚠ Operativo: ventana breve sin tabla cada hora para consumidores en Metabase (mismo régimen que balance/precios/tipos).
- Google Sheets se procesa primero, detecta hojas automáticamente
- DEPC (Pedidos) se procesa antes que SAP por orden de pipelines; ya NO hay paso SQL Server
