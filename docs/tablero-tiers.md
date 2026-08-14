# Tablero: Tiers

## 1. Definición del Tablero
Propósito: Reporte de VINES entregados y datos de patentamientos con clasificación de Tiers. Ubicación: `tableros/tiers/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Detalle de VINES Entregados | `detalle_de_vines_entregados` | SAP OUQR |
| MKTG: Informe Ofertas de Venta y Rentabilidad MOTOS | `mktg_informe_ofertas_de_venta_y_rentabilidad_motos` | SAP OUQR |
| Patentamientos | `patentamientos_tiers` | PostgreSQL (`siomaa.patentamientos`) - Modo Derivado |

## 3. Características
- **Detalle de VINES Entregados** tiene `incremental` (lookback: 2 días, dlvryDate)
- **Patentamientos** se obtiene vía modo derivado desde `siomaa.patentamientos`
- Trigger automático: se actualiza cuando se cargan datos desde API Siomaa

## 4. Aislamiento de Datos
- **Origen crudo:** `siomaa.patentamientos` (solo lectura)
- **Destino enriquecido:** `tiers.patentamientos_tiers` (con columna `tiers`)
- **Garantía:** NUNCA se sobrescribe `patentamientos` original

## 4. Transformación Local
El `transformer.py` clasifica motos en 5 Tiers basados en Cilindrada, Marca y Tipo de Moto:
- **5. SUPER PREMIUM:** ≥ 800 cc
- **4. PREMIUM:** 500-800 cc (marcas premium o off-road) o 290-500 cc (marcas premium/off-road)
- **3. HIGH:** 290-500 cc (no premium) o 130-290 cc
- **2. MID-LEVEL:** 130-290 cc
- **1. ENTRY:** > 0 y < 130 cc

## 6. Dependencias
- **Pipeline requerido:** SAP + Siomaa (`python main.py tiers siomaa`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **API Siomaa:** Modo derivado (lectura desde PostgreSQL)

## 7. Características Adicionales
- Combina múltiples fuentes (SAP + PostgreSQL)
- Orden de procesamiento: Siomaa (derivado) → SAP
- **Flujo de patentamientos:** Lee de `siomaa.patentamientos` → transformer local (`tiers`) → `tiers.patentamientos_tiers`
- **Modo derivado:** Usa `source_table` y `source_db` para evitar llamadas redundantes a la API