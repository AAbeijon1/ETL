# Tablero: Créditicios

## 1. Definición del Tablero
Propósito: Reportes de cobranza y estado crediticio. Exporta datos desde SAP HANA hacia Google Sheets. Ubicación: `tableros/crediticios/config.json`.

## 2. Queries e Ingesta
| Query | Destino | Origen |
|-------|---------|--------|
| Universo de Cobranzas - Apertura de valores y Retenciones (XLSX) | Google Sheet | SAP OUQR (querygsheet_sap) |
| Informe Crediticio (XLSX) | Google Sheet | SAP OUQR (querygsheet_sap) |

## 3. Dependencias
- **Pipeline requerido:** SAP + Export (`python main.py crediticios`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- **NO crea tablas PostgreSQL** — solo exporta a Google Sheets
- Ejecuta queries SAP multi-empresa, consolida resultados y sube a Drive
- Carpeta destino en Google Drive: `1ddYePI3kDopGzwb5N_3VI7FNi8YRhJ_b`
- **Pipeline requerido:** SAP (`python main.py crediticios`)
- Datos exportados: ~46K filas (Universo Cobranzas) + ~69K filas (Informe Crediticio)