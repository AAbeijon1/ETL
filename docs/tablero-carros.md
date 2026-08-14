# Tablero: Carros

## 1. Definición del Tablero
Propósito: Reporte de pedidos del sistema DEPC (externo). Ubicación: `tableros/carros/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen | Incremental |
|-------|---------------|--------|-------------|
| Pedidos | `Pedidos` | API DEPC | Sí (lookback_days: 1) |

## 3. Esquema de Tabla `Pedidos`
| Campo | Tipo | Descripción |
|-------|------|-------------|
| ID | INTEGER | Identificador único del pedido |
| CLIENTE | TEXT | Nombre del cliente |
| ESTADO | TEXT | Estado del pedido |
| VENDEDOR | TEXT | Nombre del vendedor |
| FECHA | DATE | Fecha del pedido |
| TOTAL | NUMERIC | Monto total del pedido |
| CANTIDAD_UNIDADES | INTEGER | Cantidad total de unidades |
| AREA | TEXT | Área/sucursal |
| DETALLES | JSON | Array de items con producto, modelo, codigo_sap, cantidad, subtotal |

## 4. Vista Generada: `Pedidos_Detalle`
Se genera automáticamente con desanidamiento de `DETALLES`:
```sql
CREATE VIEW "Pedidos_Detalle" AS
SELECT 
    p."ID" as pedido_id,
    p."CLIENTE",
    p."ESTADO",
    p."VENDEDOR",
    p."FECHA",
    p."TOTAL",
    p."CANTIDAD_UNIDADES",
    p."AREA",
    json_array_elements(p."DETALLES"::json)->>'producto' as producto,
    json_array_elements(p."DETALLES"::json)->>'nombre_modelo' as modelo,
    json_array_elements(p."DETALLES"::json)->>'codigo_sap' as codigo_sap,
    (json_array_elements(p."DETALLES"::json)->>'cantidad')::int as cantidad,
    (json_array_elements(p."DETALLES"::json)->>'subtotal')::numeric as subtotal
FROM "Pedidos" p
```

## 5. Dependencias
- **Pipeline requerido:** DEPC (`python main.py carros depc`)
- **API:** DEPC (https://pedidos.motomel.com.ar)
- **Transformaciones:** Normalización de JSON `detalles`, limpieza Unicode

## 6. Características
- Modo incremental con `lookback_days: 1`
- Límite: 1000 registros por request (configurable en `MAX_LIMIT`)
- Timeout API: 60 segundos
- Genera vista `Pedidos_Detalle` con desanidamiento de detalles
- Transaccionalidad: cada bloque de fechas tiene su propia transacción