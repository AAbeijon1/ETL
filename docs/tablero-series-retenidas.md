# Tablero: Series Retenidas y en Proceso

## 1. Definición del Tablero
Propósito: Reporte de series de vehículos retenidas y en proceso en planta (área de calidad). Ubicación: `tableros/series_retenidas_y_en_proceso/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Series retenidas y en proceso planta (test calidad) | `series_retenidas_y_en_proceso_planta_test_calidad` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py series_retenidas_y_en_proceso sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- Full load (sin incremental)
- Tabla sincronizada antes de cargar