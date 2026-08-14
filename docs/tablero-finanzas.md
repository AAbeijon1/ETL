# Tablero: Finanzas

## 1. Definición del Tablero
Propósito: Reportes financieros desde Google Sheets. Ubicación: `tableros/finanzas/config.json`.

## 2. Configuración
| Propiedad | Valor |
|-----------|-------|
| Document ID | `1JbvobCXiQsunaBZDRESqOQLPVekpENd_` |
| Fuente | Google Sheets (sin SAP/Siomaa) |

## 3. Dependencias
- **Pipeline requerido:** Sheets (`python main.py finanzas sheets`)
- **API:** Google Sheets API vía `gspread`

## 4. Características
- Solo fuente Google Sheets (sin conexión SAP ni Siomaa)
- No pasa por transformación global de CompanyDB
- Se valida con `main_validador.py finanzas` comparando Sheets vs PostgreSQL
- Carga completa por hoja (mode='replace')