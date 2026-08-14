# Pipeline: Google Sheets (Integración con Drive)

## 1. Propósito y Origen de Datos
Extrae datos desde hojas de cálculo de Google Drive, realiza limpieza de headers y carga a PostgreSQL. Soporta múltiples hojas por documento y múltiples documentos por tablero.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/gsheets.json`
- ** Tipo:** Service Account JSON (no contiene credenciales sensibles en este archivo)
- **Scopes requeridos:** `https://www.googleapis.com/auth/spreadsheets.readonly`, `https://www.googleapis.com/auth/drive.readonly`

## 3. Lógica de Negocio y Procesamiento

### 3.1 Descubrimiento de Hojas
- Usa Google Drive API para listar hojas en un spreadsheet
- Identifica tablas por nombre de hoja
- Obtiene columnas directamente sin descargar datos primeramente

### 3.2 Limpieza de Nombres de Columna
- **Patrón `clean_columns()` en `lib/etl_sheets.py:9-54`:**
  - Manejo especial de fechas en headers (ej: "Mar 26" → "mar-26")
  - Deduplicación con sufijos numéricos (ej: "Column", "Column_1", "Column_2")
  - Truncamiento a 60 caracteres para evitar overflow PostgreSQL

### 3.3 Procesamiento por Hoja
1. Crear tabla vacía con esquema de columnas limpias
2. Descargar datos completos de la hoja
3. Aplicar limpieza de columnas al DataFrame
4. Reindexar con columnas esperadas (agrega columnas faltantes como vacías)
5. Cargar vía COPY FROM STDIN

## 4. Destino y Transaccionalidad
- **Base destino:** PostgreSQL (tabla nombre = nombre limpio de hoja)
- **Transaccionalidad:** Cada hoja tiene su propia transacción con `engine.begin()`
  - Si falla la carga de una hoja, se revierte y continúa con la siguiente
- **Modo:** Siempre `if_exists='replace'` (recarga completa por hoja)

## 5. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `process_sheets_tablero()` | `lib/etl_sheets.py:57-132` | Pipeline principal por tablero |
| `discover_all_hojas_from_spreadsheet()` | `lib/gsheet_conn.py` | Listado de hojas |
| `fetch_sheet_dataframe_direct()` | `lib/gsheet_conn.py` | Descarga directa de hoja |

## 6. Cache Inteligente
- Los archivos Excel se cachean en `cache/excel/{file_id}.xlsx`
- Se compara `modifiedTime` con versión remota
- Si remoto es más nuevo, fuerza descarga