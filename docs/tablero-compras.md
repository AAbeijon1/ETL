# Tablero: Compras

## 1. Definición del Tablero
Propósito: Reporte de tiempos de circuito de compras. Ubicación: `tableros/compras/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Promedio días Circuito Compras | `Promedio_dias_Circuito_Compras` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py compras sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **Transformaciones:** Global (CompanyDB + normalización de fechas)

## 4. Características
- Full load (sin incremental)
- Tabla sincronizada con `sync_database_tables()` antes de cargar
