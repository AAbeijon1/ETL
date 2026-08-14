# Tablero: Transportes

## 1. Definición del Tablero
Propósito: Reporte de órdenes de venta sin ofertas enfocado a logística. Ubicación: `tableros/transportes/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Qy Asignaciones (OV sin Ofertas) - Logística | `qy_asignaciones_ov_sin_ofertas_log_stica` | SAP OUQR |
| Informe de Remitos generados | `informe_de_remitos_generados` | SAP OUQR |
| Qy Asignaciones (OV sin Ofertas) - Logística (Excel) | `logistica_asignaciones` | SAP + Excel |
| Qy Asignaciones (OV sin Ofertas) - Logística (Tarifario) | `tarifario_para_metabase` | SAP + Excel |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py transportes sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- **Informe de Remitos generados** tiene `incremental` (lookback: 2 días)
- Resto de queries: full load
- Tabla sincronizada antes de cargar
- Soporta Excel adjunto via `queryexcel_sap` y `excel` parameters