# Pipeline: Siomaa (API REST de Patentamientos)

## 1. Propósito y Origen de Datos
Extrae datos de patentamientos vehiculares desde la API REST de Siomaa (https://siomaa.com). Procesa lotes de hasta 30 días por request para evitar timeouts y limitaciones de memoria. Los datos se enriquecen con información de la base `vinnes` cuando está disponible.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/siomaa.env`
- **Variables:**
  - `SIOMAA_USER`: Usuario de autenticación API
  - `SIOMAA_PASSWORD`: Contraseña de autenticación API
- **Endpoint:** `https://siomaa.com/V2/aPI/MotosApi/ObtenerPatentamientos`

## 3. Lógica de Negocio y Procesamiento

### 3.1 Batching de Fechas
- Divide el rango de fechas en bloques de 30 días
- Procesa cada bloque secuencialmente
- Fecha máxima: día anterior al actual

### 3.2 Limpieza de Datos
- Convierte todos los nombres de columna a mayúsculas
- Extrae solo la parte de fecha de columnas `FECHA` (elimina timestamp)

### 3.3 Enriquecimiento con VINNES
- Consulta tabla `detalle_de_vines_entregados` en base `vinnes`
- Agrega columna `coincide` (INTEGER) indicando si el VIN está en la base de entrega
- Proceso solo si la tabla existe en el esquema

### 3.4 Carga Dual: Siomaa vs Siomaavs
- Si `tablero_name == "siomaavs"`: Guarda en base `siomaavs` (patentamientos + enriquecimiento)
- Si `tablero_name == "siomaa"`: Guarda solo en base `siomaa` (crudos)

## 4. Destino y Transaccionalidad
- **Base destino:** PostgreSQL (bases `siomaa` o `siomaavs`)
- **Transaccionalidad:** Cada bloque de fechas tiene su propia transacción
  - Si falla un bloque, se hace `ROLLBACK` solo de ese rango
  - Los bloques exitosos permanecen cargados
- **Modo inicial vs incremental:**
  - Inicial: `mode='replace'` para primer bloque
  - Incremental: `mode='append'` para bloques subsiguientes

## 5. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `fetch_and_save_siomaa()` | `lib/siomaa_conn.py:53-131` | Descarga y carga con transaccionalidad |
| `get_date_ranges()` | `lib/siomaa_conn.py:14-21` | Genera rangos de 30 días |
| `process_siomal_tablero()` | `lib/etl_siomal.py:164-209` | Orquesta pipeline por query |

## 6. Modo "Derivado" (Lectura desde PostgreSQL)

El pipeline soporta el modo `source_table` para evitar llamadas redundantes a la API externa:

- **Parámetros nuevos en `siomaa_queries`:**
  - `source_table`: Nombre de la tabla PostgreSQL origen
  - `source_db`: Base de datos origen (`siomaa`, `siomaavs`, o `engine` por defecto)

- **Flujo alternativo:**
  ```
  source_table (PostgreSQL) → _read_from_source_table() → transform_func → to_sql()
  ```

- **Uso típico:** Tableros que consumen datos previamente ingestados (ej: `tiers` → `patentamientos`)

## 7. Actualización de Dependientes Post-Carga
Cuando `process_siomal_tablero()` finaliza la carga de `Patentamientos`, los tableros dependientes se actualizan **vía filtro de fuente** (`main.py siomaa`), no mediante triggers automáticos:

1. **`main.py siomaa`** (filtro de fuente):
   - Recorre todos los tableros con `siomaa_queries` + tableros `siomaa` y `siomaavs`
   - Actualiza en cadena: `siomaa.patentamientos` → `tiers.patentamientos_tiers` → `siomaavs.PATENTAMIENTOS_VINNES_ENRIQUECIDA` + export Drive

Los triggers `_trigger_siomaavs_update()` / `_trigger_tiers_update()` **YA NO EXISTEN** en el código (grep 0 matches en `lib/etl_siomal.py`). Los dependientes solo se actualizan vía el filtro de fuente `siomaa`.

**Nota**: `tiers_inc` (`main.py tiers sap incremental`) solo toca fuente SAP — **NO** actualiza `tiers.patentamientos_tiers`.

## 8. Manejo de Errores
- Errores de red/API se loggean pero no detienen el proceso
- Errores de carga PostgreSQL detienen el bloque actual y lanzan excepción