# Tablero: Asignaciones

## 1. Definición del Tablero
Propósito: Reporte de órdenes de venta y ofertas asignadas. Ubicación: `tableros/asignaciones/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Qy Asignaciones (OV + Ofertas) | `qy_asignaciones_ov_ofertas` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py asignaciones sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- Full load (sin incremental)
- Tabla sincronizada antes de cargar