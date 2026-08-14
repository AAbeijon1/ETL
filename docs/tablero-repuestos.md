# Tablero: Repuestos

## 1. Definición del Tablero
Propósito: Reporte de ventas, facturación y stock de repuestos. Ubicación: `tableros/repuestos/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| REPUESTOS_INFORME DE FACTURACION | `FACTURACION` | SAP OUQR |
| REPUESTOS_INFORME DE VENTAS | `VENTAS` | SAP OUQR |
| QY Stock UN Repuestos | `STOCK_UN` | SAP OUQR |
| PENDIENTES DE ENTREGA UN REPUESTOS | `PENDIENTES_ENTREGA` | SAP OUQR |
| STOCK x Almacén UN Repuestos | `STOCK_ALMACEN` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py repuestos sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- Full load (sin incremental)
- Tabla sincronizada antes de cargar