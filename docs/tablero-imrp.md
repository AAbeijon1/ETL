# Tablero: IMRP — Takt time

## 1. Propósito
Extraer el Takt time por línea/modelo/sector desde la base de IMRP (SQL Server) y dejarlo disponible en PostgreSQL para Metabase.

## 2. Origen de Datos
- **Servidor:** `imrp-mssql.lesa.ba` (FQDN; resuelve a `192.168.120.48`), puerto `1433`
- **Motor:** Microsoft SQL Server 2017
- **Base:** `Motomel`
- **Credenciales:** `conf/imrp.env` (permisos 600, NO versionado)
- **Tablas origen:** `dbo.LINEAMODELOTIEMPO` (337 filas), `dbo.MODELO`, `dbo.SECTORES`
- **Query:** `tableros/imrp/config.json` → clave `sqlserver_queries`, campo `sql`

```sql
SELECT LMT.LinModID, LMT.LinModFec AS Fecha, S.SectoresID AS SectorID, S.SectoresNom AS Sector,
       M.ModeloID, M.ModeloNom AS Modelo, LMT.LineaModeloTakt AS Takt
FROM dbo.LINEAMODELOTIEMPO AS LMT
INNER JOIN dbo.MODELO AS M ON LMT.ModeloID = M.ModeloID
INNER JOIN dbo.SECTORES AS S ON LMT.LinModSectID = S.SectoresID
ORDER BY Fecha
```

## 3. Destino
- **DB PostgreSQL:** `imrp` (owner `tableros`)
- **Tabla:** `public.takt_time`
- **Modo:** FULL replace (`if_exists='replace'`) en cada corrida
- **Carga:** `COPY FROM STDIN` vía `psql_insert_copy`
- **Columnas (en mayúsculas por el pipeline SQL Server):** `LINMODID`, `FECHA`, `SECTORID`, `SECTOR`, `MODELOID`, `MODELO`, `TAKT`

> Nota: al consultar por SQL crudo, los nombres de columna en mayúsculas deben ir entre comillas dobles (ej. `"FECHA"`), igual que el resto de tablas del pipeline SQL Server.

## 4. Ejecución
| Comando | Descripción |
|---------|-------------|
| `python main.py imrp sqlserver` | Corre solo la fuente SQL Server del tablero |
| `python main.py imrp` | Corre todas las fuentes del tablero (hoy solo SQL Server) |

## 5. Scheduler
- **Job:** `imrp`
- **Intervalo:** 3600s (1 hora)
- **Prioridad:** 3
- **Comando:** `main.py imrp sqlserver`
- **Log:** `cron_imrp.log`

## 6. Monitoreo
- Watcher: `monitor/watchers/imrp.py` (subclase de `SQLServerWatcher`, `FUENTE="imrp"`)
- Registrado en `monitor/watchers/__init__.py`, `monitor/backend/watchers/__init__.py` y `monitor/start_watchers.bat`

## 7. Verificación (2026-10-30)
- Filas cargadas: **334** (de 337 en `LINEAMODELOTIEMPO`; 3 sin match en los inner join)
- Rango de fechas: 2023-02-14 a 2026-10-29
- 9 sectores y 164 modelos distintos
- Tipos destino: `LINMODID bigint`, `FECHA timestamp`, `SECTORID bigint`, `SECTOR text`, `MODELOID bigint`, `MODELO text`, `TAKT double precision`

## 8. Archivos involucrados
- `conf/imrp.env` — conexión IMRP (no versionado)
- `tableros/imrp/config.json` — query y tabla destino
- `lib/sqlserver_conn.py` — soporte de conexiones múltiples (`default`, `imrp`)
- `lib/etl_sqlserver.py` — lectura del campo `connection` por query
- `scheduler.py` — job `imrp`
- `logrotate.conf` — rotación de `cron_imrp.log`
- `monitor/watchers/imrp.py` (+ copia en `monitor/backend/watchers/`)
