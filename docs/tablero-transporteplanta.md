# Tablero: Transporte Planta

## 1. Definición del Tablero
Propósito: Exportar asignaciones logísticas desde SAP HANA hacia Google Sheets para el equipo de transporte planta. Ubicación: `tableros/transporteplanta/config.json`.

## 2. Queries e Ingesta
| Query | Destino | Origen |
|-------|---------|--------|
| Qy Asignaciones (OV sin Ofertas) - Logística | Google Sheet | SAP OUQR (querygsheet_sap) |

## 3. Dependencias
- **Pipeline requerido:** SAP + Export (`python main.py transporteplanta`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- **NO crea tablas PostgreSQL** — solo exporta a Google Sheets
- Ejecuta queries SAP multi-empresa, consolida resultados y sube a Drive
- Carpeta destino en Google Drive: `1-Ce53rqR1WvdIUjaqeclrGd-RYYH5mzs`
- Archivo generado: `DATOS_METABASE`
- **Transformación local:** Agrega columna `Dias de Diferencia` calculada desde `Fecha Actualización`
- Misma query SAP que el tablero `transportes` pero con carpeta destino y archivo diferente
