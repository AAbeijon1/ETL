# Pipeline: SAP Core Engine (Extracción Multi-Empresa)

## 1. Propósito y Origen de Datos
Extrae datos de SAP HANA desde el Query Manager (tabla `OUQR`) para múltiples empresas (LESA, RUTA6, MELL, MMSA). Ejecuta cada query configurado en `config.json` contra las 4 empresas y une los resultados con la columna `CompanyDB` para identificar el origen.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/sap.env`
- **Variables:**
  - `SAP_ADDRESS`: IP o hostname del servidor SAP HANA
  - `SAP_PORT`: Puerto de conexión (ej: 30015)
  - `SAP_USER`: Usuario de autenticación SAP
  - `SAP_PASSWORD`: Contraseña de autenticación

## 3. Lógica de Transformación y Negocio
- **Multi-Empresa:** Itera sobre `EMPRESAS = ["LESA", "RUTA6", "MELL", "MMSA"]`
- **Reemplazo de Parámetros:** Sustituye placeholders SAP:
  - `[%0]` → Fecha inicio (default: 20210601)
  - `[%1]` → Fecha fin (default: hoy)
  - `[%2]`, `[%3]` → Rango de cuentas (default: 1-999999; fix 2026-10-06: el inferior era "100000" y excluía cuentas punteadas tipo 1.1.01.x porque lexicográficamente `'1.1...' < '100000'`)
- **Transformación Global:** Aplica `transform_global()` que:
  - Agrega columna `CompanyDB` con nombre de empresa
  - Normaliza columnas de fecha a formato `YYYY-MM-DD`
- **Chunking:** Procesa resultados en trozos de 5000 filas para evitar memory overflow

## 4. Destino y Transaccionalidad
- **Origen:** SAP HANA (esquemas LESA, RUTA6, MELL, MMSA)
- **Motor de Carga:** PostgreSQL vía `lib/etl_pg.py`
- **Transaccionalidad:** Cada tabla procesada tiene su propia transacción con `engine.begin()`
  - Si falla cualquier empresa o chunk, se hace `ROLLBACK` total de la tabla

## 4.1 Sincronización de Esquema
- **Tablas de Google Sheets:** Se descubren automáticamente y se agregan a `expected_tables`
- **Limpieza selectiva:** `sync_database_tables()` NO elimina tablas de Google Sheets si están definidas en config.json
- **Orden de procesamiento:** Google Sheets se procesa primero, luego SAP

## 5. Flujo de Datos
```
config.json → etl_sap.py → sap_conn.py (OUQR) → DataFrame Pandas → transformer.py → etl_pg.py (COPY)
```

## 6. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `get_query_from_manager()` | `lib/sap_conn.py:83-116` | Obtiene SQL del Query Manager SAP |
| `execute_query_to_df_chunks()` | `lib/sap_conn.py:118-157` | Ejecución con chunking (5k filas) |
| `replace_sap_parameters()` | `lib/sap_conn.py:19-67` | Sustitución de parámetros `[%0]`, `[%1]`, etc. |
| `process_sap_tablero()` | `lib/etl_sap.py:18-286` | Orquesta extracción y carga por query |

## 7. Exportación a Google Sheets y Excel
El pipeline soporta exportación directa de queries SAP a formatos externos:

### 7.1 Exportación a Google Sheets (`querygsheet_sap`)

Tableros como `crediticios` y `transporteplanta` utilizan este mecanismo para exportar datos SAP directamente a Google Sheets sin crear tablas PostgreSQL.
- **Configuración:**
```json
{
  "querygsheet_sap": "Nombre de la query",
  "gsheet": "FOLDER_ID_DERIVE",
  "file_name": "nombre_archivo.xlsx"
}
```
- **Flujo:** Ejecuta query multi-empresa → combina resultados → sube a Google Drive como Excel
- **Tabla destino:** NO crea tabla PostgreSQL, solo archivo en Drive

### 7.2 Exportación a Excel en Google Drive (`queryexcel_sap`)
- **Configuración:**
```json
{
  "queryexcel_sap": "Nombre de la query",
  "excel": "FOLDER_ID_DRIVE",
  "file_name": "nombre_archivo.xlsx"
}
```
- **Flujo:** Similar a `querygsheet_sap` pero con manejo diferente de hojas
- **Uso típico:** Tarifarios, listados para Metabase