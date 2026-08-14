# Tablero: Ventas (Motos)

## 1. Definición del Tablero
Propósito: Reporte integral de ventas, facturación y stock de motos. Ubicación: `tableros/ventas/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| INFORME DE VENTAS | `informe_de_ventas_motos` | SAP OUQR |
| Qy Asignaciones (OV + Ofertas) - Comercial | `qy_asignaciones_ov_ofertas_comercial` | SAP OUQR |
| PENDIENTES DE ENTREGA | `pendientes_de_entrega_motos` | SAP OUQR |
| QY Stock Motos | `qy_stock_motos` | SAP OUQR |
| Stock Motos Almacenes 1 y 80 - Tableros | `stock_motos_almacenes_1_80_tableros` | SAP OUQR |
| Stock x Almacén Motos | `stock_x_almac_n_motos` | SAP OUQR |
| INFORME DE FACTURACION | `informe_de_facturacion_motos` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py ventas sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **Transformaciones:** Global (CompanyDB + normalización de fechas)

## 4. Características
- **INFORME DE VENTAS** tiene `incremental` (lookback: 2 días, DocDate)
- Resto de queries: full load
- Tabla sincronizada con `sync_database_tables()` antes de cargar