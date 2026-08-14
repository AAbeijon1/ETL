# Tablero: Siomaa

## 1. Definición del Tablero
Propósito: Datos crudos de patentamientos vehiculares. Ubicación: `tableros/siomaa/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Patentamientos | `patentamientos` | API Siomaa |

## 3. Dependencias
- **Pipeline requerido:** Siomaa (`python main.py siomaa siomaa`)
- **API:** Siomaa REST API
- **Base destino:** PostgreSQL base `siomaa`

## 4. Características
- Full load (sin incremental)
- Descarga por rangos de 30 días
- Sin enriquecimiento con VINNES