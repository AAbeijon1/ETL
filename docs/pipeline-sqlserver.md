# Pipeline: SQL Server (Extracción desde Base de Datos)

## 1. Propósito y Origen de Datos
Extrae datos desde una base de datos SQL Server mediante queries SQL configurables. Permite integrar fuentes de datos relacionales que no están disponibles en SAP, Siomaa o Google Sheets.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/sqlserver.env`
- **Variables:**
  - `SQLSERVER_ADDRESS`: Host del servidor SQL Server
  - `SQLSERVER_PORT`: Puerto de conexión (default: 1433)
  - `SQLSERVER_USER`: Usuario de autenticación
  - `SQLSERVER_PASSWORD`: Contraseña de autenticación
  - `SQLSERVER_DATABASE`: Nombre de la base de datos (default: master)

## 3. Lógica de Negocio y Procesamiento
- **Conexión:** Usa `pyodbc` con `ODBC Driver 17 for SQL Server`
- **Transformación:** Aplica `transform_global()` para normalización de fechas y nombres de columnas
- **Chunking:** Procesa en lotes de 5000 filas para evitar memory overflow

## 4. Destino y Transaccionalidad
- **Motor de Conexión:** SQLAlchemy `create_engine`
- **Mecanismo de Carga:** `COPY FROM STDIN` vía `psql_insert_copy()`
- **Transaccionalidad:** Todas las cargas están envueltas en `with engine.begin():` garantizando atomicidad

## 5. Configuración en config.json
```json
{
  "sqlserver_queries": [
    {
      "query": "Nombre de la query",
      "sql": "SELECT * FROM tabla WHERE fecha >= @start_date",
      "table_name": "nombre_tabla_destino"
    }
  ]
}
```

## 6. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `get_sqlserver_engine()` | `lib/sqlserver_conn.py:10-22` | Factory de engine SQL Server |
| `fetch_sqlserver_to_dataframe()` | `lib/sqlserver_conn.py:42-47` | Ejecución de query y retorno DataFrame |
| `process_sqlserver_tablero()` | `lib/etl_sqlserver.py:13-56` | Pipeline principal por tablero |