# Tablero: Contables

## 1. Definición del Tablero
Propósito: Reportes de gestión contable, stock, ofertas, gastos fijos y trazabilidad. Ubicación: `tableros/contables/config.json`.

## 2. Queries e Ingesta

### SAP (6 queries, 5 con incremental)
| Query | Tabla Destino | Origen | Incremental |
|-------|---------------|--------|-------------|
| Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL. | `ReportedeGestinVentasConsolidadoVBAULERASYPUBL` | SAP OUQR | lookback: 2d, DocDate |
| Informe de Auditoria de Stocks | `Informe_de_Auditoria_de_Stocks` | SAP OUQR | No |
| Informe Ofertas de Venta_Reporte x Línea | `Informe Ofertas de Venta_Reporte` | SAP OUQR | lookback: 2d, DocDate |
| PENDIENTES DE ENTREGA | `pendientesdeentrega` | SAP OUQR | No |
| Informe Órdenes de Venta_Reporte x Línea | `InformerdenesdeVenta_ReportexLneaTodaslasUNSinFiltros` | SAP OUQR | lookback: 1d, DocDate |
| Query para Base de Datos / Gastos Fijos | `QueryparaBasedeDatosGastosFijos` | SAP OUQR | lookback: 180d (6 meses), RefDate, run_separate → job horario contables_gastosfijos |
| Trazabilidad Entregas / FC - Motos | `TrazabilidadEntregasFCMotos` | SAP OUQR | lookback: 1d, Fecha Factura |

### Google Sheets
| Documento | Hojas |
|-----------|-------|
| 1P9NTdEREjhLh6TrpzxTcpkotUeky7J8G | UnidadesPpto2026, Hoja1 |

### SQL Server
| Query | Tabla | SQL |
|-------|-------|-----|
| Stock Actual | `stock_actual` | `SELECT * FROM inventario WHERE fecha = CAST(GETDATE() AS DATE)` |

## 3. Dependencias
- **Pipeline requerido:** SAP + Sheets + SQL Server (`python main.py contables` o `python main.py contables sap incremental`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **Transformaciones:** Global (CompanyDB + normalización de fechas)

## 4. Características
- Tablero más complejo del ecosistema: 3 fuentes, 10 tablas
- Modo incremental para 5 queries SAP (lookback 1-2 días; Gastos Fijos: 180 días / RefDate / run_separate → job horario propio `contables_gastosfijos` cada 1h con ventana móvil de 6 meses)
- Modo full load para 2 queries SAP (Auditoria Stocks, Pendientes Entrega)
- Google Sheets se procesa primero, detecta hojas automáticamente
- SQL Server se procesa antes que SAP por orden de pipelines
