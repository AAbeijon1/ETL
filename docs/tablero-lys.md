# Tablero: LYS (Logística, Ventas y Stock)

## 1. Definición del Tablero
Propósito: Reporte integrado de órdenes de venta, stock por almacén y remitos generados. Ubicación: `tableros/lys/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Listado de Órdenes de Venta (todas las Unidades de Negocio) | `ListadoderdendesdeVentatodaslasUnidadesdeNegocio` | SAP OUQR |
| Stock x Almacén_Todos los Artículos | `StockxAlmacn_TodoslosArtculos` | SAP OUQR |
| Informe de Remitos generados | `InformedeRemitosgenerados` | SAP OUQR |
| Qy Asignaciones (OV sin Ofertas) - Logística | `QyAsignacionesOVsinOfertasLogstica` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py lys sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **Transformaciones:** Global (CompanyDB + normalización de fechas)

## 4. Características
- **Informe de Remitos generados** y **Stock x Almacén** tienen `incremental` (lookback: 2 días)
- Resto de queries: full load
- Tabla sincronizada con `sync_database_tables()` antes de cargar