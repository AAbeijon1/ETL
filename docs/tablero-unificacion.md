# Tablero: Unificacion

## 1. Definición del Tablero
Propósito: Unificación de datos de Unidades Negocio, Vendedores y Clientes. Ubicación: `tableros/unificacion/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| MetaBase: Unificación UN / Vend / Clientes | `metabase_unificaci_n_un_vend_clientes` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py unificacion sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- Full load (sin incremental)
- Tabla sincronizada antes de cargar