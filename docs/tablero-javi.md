# Tablero: Javi (VINES Export a CIFS)

## 1. Definición del Tablero
Propósito: Exportar datos de VINES (Números de Serie) desde SAP HANA hacia shares de red CIFS para consumo de sistemas externos. Ubicación: `tableros/Javi/config.json`.

## 2. Queries e Ingesta

| Marca | Query SAP | Share CIFS | Archivo | Modo |
|-------|-----------|------------|---------|------|
| Benelli | VINES Benelli entre fechas TEST | `//10.1.1.226/benelli` | `VINES.txt` | Incremental (2d) |
| Morbidelli | VINES Morbidelli entre fechas TEST | `//10.1.1.226/benelli` | `VINES.txt` | Incremental (2d) |
| Motomel | VINES Motomel entre fechas TEST | `//10.1.1.226/motomel` | `VINES.txt` | Incremental (2d) |
| Suzuki | VINES Suzuki entre fechas TEST | `//10.1.1.226/suzuki` | `VINES.txt` | Incremental (2d) |

> **Nota:** Benelli y Morbidelli comparten el mismo share CIFS (`//10.1.1.226/benelli`). Se ejecutan en ventanas horarias distintas para no pisarse.

## 3. Columnas Exportadas
Cada archivo contiene 3 columnas pipe-delimited, sin header:
1. `DistNumber` — Número de Serie / VIN
2. `MODELO` — Modelo de la moto
3. `U_N_MOTOR` — Número de motor

## 4. Dependencias
- **Pipeline requerido:** CIFS (`python main.py Javi cifs`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)
- **Montaje CIFS:** Requiere `sudo` con permisos para `mount -t cifs`

## 5. Características
- **NO crea tablas PostgreSQL** — Solo exporta TXT a shares de red
- Formato `|` pipe-delimited (legible por sistemas externos)
- Fallback local si el montaje CIFS falla
- Incremental con lookback de 2 días
- Lock propio: `etl_cifs.lock`

## 6. Ejecución
```bash
# Tablero completo (todas las marcas)
python main.py Javi cifs

# Marca específica
python main.py Javi cifs benelli
python main.py Javi cifs motomel
python main.py Javi cifs suzuki
python main.py Javi cifs morbidelli

# Solo pipeline CIFS (todos los tableros que lo usen)
python main.py cifs
```
