# Flujo de Trabajo: Tabla Patentamientos (Siomaa)

Este documento describe el flujo completo de datos para la tabla `Patentamientos` que alimenta múltiples tableros del ecosistema BI.

## 📋 Tableros Involucrados

| Tablero | Base de Datos | Tabla | Fuente |
|---------|--------------|-------|--------|
| **siomaa** | `siomaa` | `Patentamientos` | API Siomaa |
| **contables** | `contables` | `Patentamientos` | SAP (queries) + Siomaa (siomaa_queries) |
| **tiers** | `tiers` | `Patentamientos` | SAP (queries) + Siomaa (siomaa_queries) |
| **siomaavs** | `siomaavs` | `PATENTAMIENTOS_VINNES_ENRIQUECIDA` | API Siomaa (enriquecido con VINNES) |

---

## 🔄 Flujo de Datos - Diagrama ASCII

```text
                    ┌─────────────────────────────────────┐
                    │           API SIOMAA                  │
                    │  https://siomaa.com/V2/aPI/...       │
                    │  (Patentamientos diarios)          │
                    └─────────────────┬───────────────────┘
                                      │
                                      │ 1. Descarga por bloques de 30 días
                                      │    (desde 2023-01-01 hasta ayer)
                                      │
                    ┌─────────────────▼───────────────────┐
                    │   fetch_and_save_siomaa()           │
                    │   lib/siomaa_conn.py              │
                    │                                     │
                    │  - GET request a la API           │
                    │  - Parsea JSON a DataFrame        │
                    │  - Normaliza columnas (UPPER)     │
                    │  - Formatea fechas (YYYY-MM-DD)   │
                    └─────────────────┬───────────────────┘
                                      │
                                      │ 2. Aplica transformer local (si existe)
                                      │    lib/etl_siomal.py → transformer.py
                                      │
                    ┌─────────────────▼───────────────────┐
                    │  COPY FROM STDIN (Bulk Load)      │
                    │  lib/etl_pg.py → psql_insert_copy   │
                    │                                     │
                    │  → Tabla Patentamientos           │
                    └─────────────────┬───────────────────┘
                                      │
                                      │ 3. Si tablero = siomaavs:
                                      │    Enriquecimiento cruzado
                    ┌─────────────────▼───────────────────┐
                    │  enrich_with_vinnes_sql()         │
                    │  tableros/siomaavs/transformer.py │
                    │                                     │
                    │  → Une VIN de patentamientos      │
                    │    con tabla vinnes:              │
                    │    detalle_de_vines_entregados    │
                    │  → Agrega columna 'coincide'      │
                    └─────────────────┬───────────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                 │                 │
                    ▼                 ▼                 ▼
            ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
            │   siomaa     │  │  contables   │  │    tiers     │
            │ Patentamien- │  │ Patentamien- │  │ Patentamien- │
            │   tos        │  │   tos        │  │   tos        │
            └──────────────┘  └──────────────┘  └──────────────┘
                    │                 │                 │
                    │                 │                 │
                    ▼                 ▼                 ▼
            ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
            │   ✓ datos    │  │   ✓ datos    │  │   ✓ datos    │
            │   2026-05-21 │  │   2026-05-21 │  │   2026-05-21 │
            └──────────────┘  └──────────────┘  └──────────────┘
```

## 🔄 Sincronización Incremental

### Modo Incremental (Patentamientos)
- Activado con: `python main.py contables siomaa incremental` o `python main.py siomaa siomaa incremental`
- La tabla `Patentamientos` soporta `lookback_days: 1` en config.json
- Solo procesa los últimos N días configurados (ej: 1 día)
- Evita reprocesar toda la historia (1,990,331 registros)

### Configuración:
```json
{
  "siomaa_queries": [
    {
      "name": "Patentamientos",
      "endpoint": "Patentamientos",
      "incremental": true,
      "lookback_days": 1
    }
  ]
}
```

### Flujo Incremental vs Full Load:
- **Full**: Descarga todos los días desde 2023-01-01 hasta ayer
- **Incremental**: Solo descarga los últimos N días (`lookback_days`)

---

## 📊 Estado Actual de las Tablas

| Base | Tabla | Registros | Última Fecha |
|------|-------|-----------|------------|
| siomaa | Patentamientos | 1,990,331 | 2026-05-21 ✅ |
| contables | Patentamientos | 1,990,331 | 2026-05-21 ✅ |
| tiers | Patentamientos | 1,990,331 | 2026-05-21 ✅ |
| siomaavs | PATENTAMIENTOS_VINNES_ENRIQUECIDA | 1,990,331 | 2026-05-21 ✅ |

---

## 🚀 Cómo Ejecutar

```bash
# Sincronizar todos los tableros con datos de Siomaa
python main.py siomaa

# Sincronizar solo un tablero específico
python main.py siomaa siomaa

# Verificar integridad
python main_validador.py contables  # Verifica SAP vs PG
```

---

## 📝 Notas para Agentes de IA

- El flujo es **idempotente**: siempre elimina la tabla (`DROP TABLE`) y la recrea con `append` para todos los registros multi-empresa
- Los bloques de 30 días evitan timeouts en la API externa
- El `COPY FROM STDIN` es 10x más rápido que INSERT estándar
- El enriquecimiento VINNES es específico de `siomaavs` (cross-database)