# Pipeline: DEPC (API de Pedidos Externa)

## 1. Propósito y Origen de Datos
Extrae datos de pedidos del sistema externo DEPC (https://pedidos.motomel.com.ar). Procesa lotes de 1000 registros por request y transforma la estructura anidada de detalles de pedido.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/depc.env`
- **Variables:**
  - `DEPC_API_KEY`: Token de autenticación API (header `X-API-KEY`)

## 3. Lógica de Negocio y Procesamiento

### 3.1 Batching de Fechas
- Divide el rango de fechas en bloques de 30 días
- Procesa cada bloque con límite de 1000 registros por request

### 3.2 Normalización de Estructura
- **Campo `detalles`:** JSON array que se convierte a texto plano
- **Campos planos:** id, cliente, estado, vendedor, fecha, total, cantidad_unidades, area
- **Limpieza Unicode:** Reemplaza caracteres `\xa0` y `\u00a0` problemáticos

### 3.3 Procesamiento por Estado
- Permite filtrar por ID de estado específico
- Si no se especifica, procesa todos los estados

### 3.4 Generación de Vista Detallada
- Crea una vista `tablero_detalle` que desanida los campos de `detalles`:
  - producto
  - codigo_sap
  - cantidad
  - subtotal

## 4. Destino y Transaccionalidad
- **Base destino:** PostgreSQL (tabla nombre = tablero)
- **Transaccionalidad:** Cada bloque de fechas tiene su propia transacción
  - Si falla un bloque, se hace `ROLLBACK` solo de ese rango
- **Modo inicial vs incremental:**
  - Inicial: `mode='replace'`, crea tabla y vista
  - Incremental: `mode='append'`

## 5. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `fetch_and_save_depc()` | `lib/depc_conn.py:89-184` | Pipeline principal |
| `fetch_depc_batch()` | `lib/depc_conn.py:26-59` | Request a API con parámetros |
| `normalize_pedido()` | `lib/depc_conn.py:69-86` | Normalización de registro |

## 6. Consideraciones
- **Default start_date:** 2026-01-01 (ajustar según necesidad)
- **Timeout API:** 60 segundos por request
- **Límite máximo:** 1000 registros por request (configurable)