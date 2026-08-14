# Tablero: VINNES

## 1. Definición del Tablero
Propósito: Detalle de VINES entregados. Ubicación: `tableros/vinnes/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Detalle de VINES Entregados | `detalle_de_vines_entregados` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py vinnes sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- Tiene `incremental` (lookback: 2 días, dlvryDate)
- Tabla sincronizada antes de cargar