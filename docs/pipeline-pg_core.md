# Pipeline: PostgreSQL Core Engine (Carga Masiva)

## 1. Propósito y Origen de Datos
Este pipeline es el encargado de la capa de persistencia y carga de datos hacia PostgreSQL. Recibe DataFrames procesados de los pipelines de extracción (SAP, Siomaa, Sheets) y los carga de forma eficiente utilizando la sentencia `COPY FROM STDIN`, que permite un rendimiento masivo evitando el overhead de múltiples sentencias `INSERT`.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/postgre.env`
- **Variables:**
  - `POSTGRE_ADDRESS`: Host del servidor PostgreSQL
  - `POSTGRE_PORT`: Puerto de conexión (default: 5432)
  - `POSTGRE_USER`: Usuario de conexión
  - `POSTGRE_PASSWORD`: Contraseña de autenticación

## 3. Lógica de Transformación y Negocio
No realiza transformaciones propias. Es el mecanismo de carga final.
- Recibe DataFrames ya transformados por `transformer.py` (global) y `transformer.py` local (por tablero).
- Aplica limpieza de esquema mediante `sync_database_tables()` que elimina tablas obsoletas.

## 4. Destino y Transaccionalidad
- **Motor de Conexión:** SQLAlchemy `create_engine`
- **Mecanismo de Carga:** `COPY FROM STDIN` vía `psql_insert_copy()`
- **Transaccionalidad:** Todas las cargas están envueltas en `with engine.begin() as conn:` garantizando:
  - **Atomicidad:** Si falla un chunk, se hace `ROLLBACK` de toda la transacción
  - **Consistencia:** Los chunks 1, 2, 3... no quedan datos parciales si el N falla
- **Tablas Obsoletas:** `sync_database_tables()` elimina tablas que ya no están en `expected_tables` del config.json

## 5. Funciones Principales
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `psql_insert_copy()` | `lib/etl_pg.py:6-20` | Inserción masiva vía COPY FROM STDIN |
| `sync_database_tables()` | `lib/etl_pg.py:23-36` | Sincronización de esquema (DROP de tablas obsoletas) |
| `get_pg_engine()` | `lib/pg_conn.py:8-26` | Factory de engines por base de datos (ventas, finanzas, contables) |