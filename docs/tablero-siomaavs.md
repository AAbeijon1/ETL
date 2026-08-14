# Tablero: Siomaavs

## 1. Definición del Tablero
Propósito: Patentamientos con enriquecimiento de VINNES (detalles de entrega). Ubicación: `tableros/siomaavs/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen | Incremental |
|-------|---------------|--------|-------------|
| PATENTAMIENTOS_VINNES_ENRIQUECIDA | `patentamientos_vinnes_enriquecida` | API Siomaa + VINNES | Sí (lookback_days: 1) |

## 3. Dependencias
- **Pipeline requerido:** Siomaa (`python main.py siomaavs siomaa`)
- **API:** Siomaa REST API
- **Base destino:** PostgreSQL base `siomaavs`

## 4. Características
- Modo incremental con `lookback_days: 1`
- Enriquecimiento automático con tabla `detalle_de_vines_entregados` de base `vinnes`
- Columna `coincide` (INTEGER) indica si el VIN está en la base de entrega
- Orden de procesamiento: Primero se descarga la API, luego el enriquecimiento

## 5. Flujo de Datos
```
config.json → etl_siomal.py → siomaa_conn.py (API) → transformer local → etl_pg.py (COPY)
                                    ↓
                          vinnes_conn.py (enriquecimiento)
```

## 6. Transaccionalidad
- Cada bloque de fechas tiene su propia transacción con `engine.begin()`
- Si falla un bloque, se hace `ROLLBACK` solo de ese rango
- Los bloques exitosos permanecen cargados