# Pipeline: Transformer (Transformación Global)

## 1. Propósito y Origen de Datos
Pipeline de transformación que se aplica antes de la carga a PostgreSQL. Normaliza datos provenientes de SAP y otros orígenes para cumplir con los estándares de esquema y tipo de datos de la base de destino.

## 2. Variables de Entorno Requeridas
No requiere variables de entorno sensibles. Lee configuración de conexión PostgreSQL únicamente para validación opcional.

## 3. Lógica de Transformación y Negocio
### 3.1 Columna `CompanyDB` (OBLIGATORIA)
- **Origen:** Extraído de `EMPRESAS = ["LESA", "RUTA6", "MELL", "MMSA"]`
- **Propósito:** Identificar el origen de cada fila para reportes consolidados
- **Implementación:** `df['CompanyDB'] = company_name` en `etl_sap.py:185` y `etl_siomal.py:190`

### 3.2 Normalización de Fechas
- **Patrones detectados:** Columnas cuyo nombre contiene `date` o `fecha`
- **Formato salida:** `YYYY-MM-DD` (compatible PostgreSQL DATE)
- **Implementación:** `convert_date_columns()` en `lib/transformer.py:5-19`
  - Usa `pd.to_datetime()` con `errors='coerce'`
  - Formatea a string ISO para inserción limpia

### 3.3 Limpieza de Nombres de Tabla
- **Función:** `clean_name()` en `lib/etl_shared.py:9-34`
- **Reglas:**
  - Elimina acentos Unicode (NFD normalization)
  - Reemplaza caracteres no alfanuméricos con `_` (modo SAP) o los elimina (modo Sheets)
  - Trunca a 63 caracteres (límite PostgreSQL)
  - Agrega prefijo `v` si empieza con dígito
  - Genera hash MD5 de 6 caracteres como fallback si resultado vacío

## 4. Transformación Local por Tablero
Cada tablero puede tener su propio `transformer.py` en `tableros/<nombre>/transformer.py`:
- Se carga dinámicamente mediante `importlib.util`
- Se aplica después de la transformación global
- Recibe el DataFrame y debe retornar el DataFrame transformado

## 5. Integración con Pipeline
- **Orden de ejecución:**
  1. Extracción (SAP/Siomaa/Sheets)
  2. **`transform_global()`** (obligatorio)
  3. **Transformación local** (opcional)
  4. Carga (PostgreSQL via COPY)

## 6. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `transform_global()` | `lib/transformer.py:49-57` | Agrega CompanyDB y normaliza fechas |
| `convert_date_columns()` | `lib/transformer.py:5-19` | Conversión de columnas fecha |
| `load_local_transformer()` | `lib/etl_shared.py:43-51` | Carga transformer local por tablero |