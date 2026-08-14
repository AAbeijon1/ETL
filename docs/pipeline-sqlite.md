# Pipeline: SQLite (iframe-metabase)

## Propósito
Lee bases SQLite de `/srv/iframes-metabase/tablas/sqlite/db/` y las carga a PostgreSQL.

## Variables de Entorno
Ruta estática: `/srv/iframes-metabase/tablas/sqlite/db/`

## Configuración JSON
```json
{"query_iframe": "/ruta/al/archivo.db", "table_name": "nombre_tabla_pg"}
```

## Transaccionalidad
Cada tabla tiene su propia transacción con `engine.begin()`.

## Funciones
- `process_sqlite_tablero()` en `lib/etl_sqlite.py`