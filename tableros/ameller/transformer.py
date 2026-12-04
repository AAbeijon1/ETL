import os
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import bindparam, text

from lib.sqlserver_conn import get_sqlserver_engine


ZONA_ARGENTINA = ZoneInfo("America/Argentina/Buenos_Aires")

CHECKPOINTS_SUBIDA = (1, 4, 8, 15, 17, 21, 23, 25, 27, 29, 31, 33, 35)
CHECKPOINTS_FABRICACION = (2, 5, 9, 18, 22, 24, 26, 28, 30, 32, 34, 36)

DIAS_MOTOS_EN_LINEA = 30


QUERY_COLA_LOTES = """
WITH ProgramaProduccion AS (
    SELECT TOP 1
        LotesID, LotesAnt, LotesFecIni, LotesSectoresID, ModeloID,
        LotesTasaDia, LotesEnsambladas, 1 AS OrdenSecuencia
    FROM LOTES
    WHERE LotesFecIni <> '1753-01-01 00:00:00.000'
      AND LotesSectoresID = :sector_id
    ORDER BY LotesFecIni DESC

    UNION ALL

    SELECT
        L.LotesID, L.LotesAnt, L.LotesFecIni, L.LotesSectoresID, L.ModeloID,
        L.LotesTasaDia, L.LotesEnsambladas, CTE.OrdenSecuencia + 1
    FROM LOTES L
    INNER JOIN ProgramaProduccion CTE ON L.LotesAnt = CTE.LotesID
),
DetalleLotes AS (
    SELECT
        P.LotesID, P.LotesAnt, P.LotesFecIni, P.ModeloID, P.LotesSectoresID,
        S.SectoresNom, S.SectoresHorIni, S.SectoresHorFin, M.ModeloNom,
        P.OrdenSecuencia, LC.ContenedorID,
        CAST(CI.Orden AS VARCHAR) + ISNULL('/' + CAST(NULLIF(CI.ContenedorIngresoSub, '') AS VARCHAR), '') AS Orden_Sub,
        LOG.FechaArribo,
        LC.LotesContCant AS [Lote Plan],
        LC.LotesContCantFab AS [Lote Fab],
        ISNULL(C.ContenedorEnsambleCant, 0) AS Total,
        ISNULL((
            SELECT TOP 1 CR.ContenedorRetencionesCant
            FROM CONTENEDORRETENCIONES CR
            WHERE CR.ContenedorID = LC.ContenedorID
            ORDER BY CR.ContenedorRetencionesID DESC
        ), 0) AS Retenidas,
        CASE WHEN EXISTS (
            SELECT 1 FROM CONTENEDORRETENCIONES CR2
            WHERE CR2.ContenedorID = LC.ContenedorID
              AND CR2.ContenedorRetencionesCant > 0
        ) THEN 1 ELSE 0 END AS TuvoRetencionHistorica,
        (
            SELECT COUNT(DISTINCT CU.ContenedorUnidadesID)
            FROM CONTENEDORUNIDADES CU
            INNER JOIN UNIDADESESTADOS UE ON CU.UnidadesEstadosID = UE.UnidadesEstadosID
            WHERE CU.ContenedorID = LC.ContenedorID
              AND CU.UnidadesEstadosID <> 0
        ) AS Fabricadas,
        1 AS TipoFila,
        ISNULL(LC.ContenedorOrden, 0) AS ContenedorOrden
    FROM ProgramaProduccion P
    LEFT JOIN SECTORES S ON P.LotesSectoresID = S.SectoresID
    LEFT JOIN MODELO M ON P.ModeloID = M.ModeloID
    INNER JOIN LOTESCONTENEDORES LC ON P.LotesID = LC.LotesID
    INNER JOIN CONTENEDOR C ON LC.ContenedorID = C.ContenedorID
    LEFT JOIN CONTENEDORINGRESO CI ON C.ContenedorIngresoID = CI.ContenedorIngresoID
    LEFT JOIN LOGISTICO LOG ON LTRIM(RTRIM(CI.Orden)) = LTRIM(RTRIM(LOG.Orden))

    UNION ALL

    SELECT
        P.LotesID, P.LotesAnt, P.LotesFecIni, P.ModeloID, P.LotesSectoresID,
        S.SectoresNom, S.SectoresHorIni, S.SectoresHorFin, M.ModeloNom,
        P.OrdenSecuencia, 999999999 AS ContenedorID,
        '* ' + CAST(L.Orden AS VARCHAR) AS Orden_Sub,
        L.FechaArribo,
        LL.LotesLogCant AS [Lote Plan],
        0 AS [Lote Fab],
        ISNULL(L.Cantidad, 0) AS Total,
        0 AS Retenidas,
        0 AS TuvoRetencionHistorica,
        0 AS Fabricadas,
        2 AS TipoFila,
        0 AS ContenedorOrden
    FROM ProgramaProduccion P
    LEFT JOIN SECTORES S ON P.LotesSectoresID = S.SectoresID
    LEFT JOIN MODELO M ON P.ModeloID = M.ModeloID
    INNER JOIN LOTESLOGISTICO LL ON P.LotesID = LL.LotesID
    INNER JOIN LOGISTICO L ON LL.LogisticoOrd = L.Orden
)
SELECT
    LotesID, LotesFecIni, ModeloID, LotesSectoresID, SectoresNom,
    SectoresHorIni, SectoresHorFin, ModeloNom, Orden_Sub, FechaArribo,
    OrdenSecuencia, TipoFila,
    Total, Retenidas, TuvoRetencionHistorica, Fabricadas,
    CASE WHEN TipoFila = 2 THEN 0 ELSE (Total - Fabricadas) END AS Existencia,
    CASE WHEN TipoFila = 2 THEN 0 ELSE (Total - Fabricadas - Retenidas) END AS Disponible,
    [Lote Plan],
    [Lote Fab],
    CASE WHEN TipoFila = 2 THEN [Lote Plan] ELSE ([Lote Plan] - [Lote Fab]) END AS [Lote Resto]
FROM DetalleLotes
ORDER BY OrdenSecuencia ASC, TipoFila ASC, ContenedorOrden ASC, ContenedorID ASC
OPTION (MAXRECURSION 0);
"""


QUERY_MOTOS_EN_LINEA = text("""
SELECT TOP (:n) s.ContenedorUnidadesID, m.ModeloID, m.ModeloNom, s.FecSubida
FROM (
    SELECT uch.ContenedorUnidadesID, MAX(uch.UnidadesCheckPointsFec) AS FecSubida
    FROM dbo.UNIDADESCHECKPOINTS uch
    INNER JOIN dbo.CHECKPOINTS cp ON uch.CheckPointsID = cp.CheckPointsID
    WHERE cp.SectoresID = :sid
      AND uch.CheckPointsID IN :subida
      AND uch.UnidadesCheckPointsFec >= DATEADD(day, -:dias, GETDATE())
    GROUP BY uch.ContenedorUnidadesID
) s
INNER JOIN dbo.CONTENEDORUNIDADES cu ON s.ContenedorUnidadesID = cu.ContenedorUnidadesID
LEFT JOIN dbo.CONTENEDOR c ON cu.ContenedorID = c.ContenedorID
LEFT JOIN dbo.MODELO m ON c.ModeloID = m.ModeloID
WHERE NOT EXISTS (
    SELECT 1
    FROM dbo.UNIDADESCHECKPOINTS f
    INNER JOIN dbo.CHECKPOINTS cpf ON f.CheckPointsID = cpf.CheckPointsID
    WHERE f.ContenedorUnidadesID = s.ContenedorUnidadesID
      AND cpf.SectoresID = :sid
      AND f.CheckPointsID IN :fabricacion
)
ORDER BY s.FecSubida DESC
""").bindparams(
    bindparam("subida", expanding=True),
    bindparam("fabricacion", expanding=True),
)


QUERY_TAKTS = """
SELECT ModeloID, LineaModeloTakt, LinModFec
FROM LINEAMODELOTIEMPO
WHERE LinModSectID = :sector_id
ORDER BY LinModFec ASC, LinModID ASC
"""


QUERY_FERIADOS = """
SELECT FeriadosFec, FeriadosHorIni, FeriadosHorFin, FeriadosHor
FROM FERIADOS
WHERE SectoresID = :sector_id OR SectoresID IS NULL
"""


QUERY_PARADAS = """
SELECT ParProgFec, ParProgHorIni, ParProgHorFin
FROM PARADASPROGRAMADAS
WHERE SectoresID = :sector_id
  AND ParProgFec >= CAST(GETDATE() AS DATE)
ORDER BY ParProgFec, ParProgHorIni
"""


QUERY_PUESTOS = "SELECT ConveyorsPos FROM Conveyors WHERE SectoresID = :sector_id"


COLUMNAS = [
    ("calculado_en", None), ("sector_id", None), ("sector_nom", None),
    ("posicion", None), ("orden_lote", None), ("lote_id", None),
    ("modelo_id", None), ("modelo_nom", None), ("orden_sub", None),
    ("es_logistico", None), ("fecha_arribo", None),
    ("total", None), ("fabricadas", None), ("retenidas", None),
    ("tuvo_retencion", None), ("existencia", None), ("disponible", None),
    ("lote_plan", None), ("lote_fab", None), ("lote_resto", None),
    ("takt_min", None), ("takt_calculo_min", None),
    ("inicio", None), ("fin", None), ("subida_fin", None),
    ("bajada_inicio", None), ("dias_diff", None),
]


def ahora_argentina():
    return datetime.now(ZONA_ARGENTINA).replace(tzinfo=None)


def _a_time(valor):
    return valor.time() if hasattr(valor, "time") else valor


def _a_date(valor):
    return valor.date() if hasattr(valor, "date") else valor


def parse_time_str(valor, hora_default, minuto_default):
    if not valor:
        return time(hora_default, minuto_default)
    try:
        partes = str(valor).split(":")
        return time(int(partes[0]), int(partes[1]))
    except (ValueError, IndexError):
        return time(hora_default, minuto_default)


def get_feriados(conn, sector_id):
    feriados = {}
    for f in conn.execute(text(QUERY_FERIADOS), {"sector_id": sector_id}).mappings():
        fec = _a_date(f["FeriadosFec"])
        if f["FeriadosHor"] and float(f["FeriadosHor"]) > 0:
            feriados[fec] = (_a_time(f["FeriadosHorIni"]), _a_time(f["FeriadosHorFin"]))
        else:
            feriados[fec] = (None, None)
    return feriados


def get_paradas(conn, sector_id):
    paradas = []
    for p in conn.execute(text(QUERY_PARADAS), {"sector_id": sector_id}).mappings():
        fec = p["ParProgFec"].date()
        paradas.append((
            datetime.combine(fec, _a_time(p["ParProgHorIni"])),
            datetime.combine(fec, _a_time(p["ParProgHorFin"])),
        ))
    return paradas


def get_all_takts(conn, sector_id):
    takts = {}
    for r in conn.execute(text(QUERY_TAKTS), {"sector_id": sector_id}).mappings():
        takts.setdefault(r["ModeloID"], []).append(
            {"fec": _a_date(r["LinModFec"]), "takt": float(r["LineaModeloTakt"])}
        )
    return takts


def find_takt(modelo_id, fecha, takts):
    vigente = None
    for entry in takts.get(modelo_id, []):
        if entry["fec"] <= fecha:
            vigente = entry["takt"]
        else:
            break
    return vigente


def get_conveyor_pos(conn, sector_id):
    valor = conn.execute(text(QUERY_PUESTOS), {"sector_id": sector_id}).scalar()
    return int(valor) if valor else 0


def obtener_motos_en_linea(conn, sector_id, conveyor_pos):
    n = max(int(conveyor_pos or 0), 0)
    if n == 0:
        return []
    motos = conn.execute(QUERY_MOTOS_EN_LINEA, {
        "n": n,
        "sid": sector_id,
        "dias": DIAS_MOTOS_EN_LINEA,
        "subida": list(CHECKPOINTS_SUBIDA),
        "fabricacion": list(CHECKPOINTS_FABRICACION),
    }).mappings().all()

    filas = []
    for moto in reversed(motos):
        if filas and filas[-1]["ModeloID"] == moto["ModeloID"]:
            filas[-1]["Lote Resto"] += 1
        else:
            filas.append({
                "ModeloID": moto["ModeloID"],
                "ModeloNom": moto["ModeloNom"],
                "Lote Resto": 1,
                "FechaArribo": None,
                "EnLinea": True,
            })
    return filas


def get_day_schedule(fecha, default_ini, default_fin, feriados):
    if fecha in feriados:
        ini, fin = feriados[fecha]
        if ini and fin:
            return True, ini, fin
        return False, None, None
    if fecha.weekday() >= 5:
        return False, None, None
    return True, default_ini, default_fin


def get_next_working_day(dt, default_ini, default_fin, feriados):
    siguiente = dt + timedelta(days=1)
    while not get_day_schedule(siguiente.date(), default_ini, default_fin, feriados)[0]:
        siguiente += timedelta(days=1)
    return siguiente


def _inicio_proximo_dia(dt, default_ini, default_fin, feriados):
    dia = get_next_working_day(dt, default_ini, default_fin, feriados)
    _, ini, _ = get_day_schedule(dia.date(), default_ini, default_fin, feriados)
    return datetime.combine(dia.date(), ini)


def add_working_minutes(start_dt, minutes, default_ini, default_fin, paradas, feriados):
    current = start_dt
    restante = float(minutes)

    while restante > 0:
        laboral, hora_ini, hora_fin = get_day_schedule(
            current.date(), default_ini, default_fin, feriados
        )
        if not laboral:
            current = _inicio_proximo_dia(current, default_ini, default_fin, feriados)
            continue

        en_parada = False
        for p_ini, p_fin in paradas:
            if p_ini <= current < p_fin:
                current = p_fin
                en_parada = True
                break
        if en_parada:
            continue

        dt_ini = datetime.combine(current.date(), hora_ini)
        dt_fin = datetime.combine(current.date(), hora_fin)
        if current < dt_ini:
            current = dt_ini
            continue
        if current >= dt_fin:
            current = _inicio_proximo_dia(current, default_ini, default_fin, feriados)
            continue

        proximo_evento = dt_fin
        for p_ini, _ in paradas:
            if p_ini > current and p_ini.date() == current.date():
                proximo_evento = min(proximo_evento, p_ini)
                break

        disponibles = (proximo_evento - current).total_seconds() / 60.0
        if restante <= disponibles:
            current += timedelta(minutes=restante)
            restante = 0
        else:
            restante -= disponibles
            current = proximo_evento

    for p_ini, p_fin in paradas:
        if p_ini <= current < p_fin:
            current = p_fin
    return current


def hora_de_arranque(now, default_ini, default_fin, feriados, paradas):
    laboral, hora_ini, hora_fin = get_day_schedule(now.date(), default_ini, default_fin, feriados)
    arranque = None
    if laboral:
        dt_ini = datetime.combine(now.date(), hora_ini)
        dt_fin = datetime.combine(now.date(), hora_fin)
        if now < dt_ini:
            arranque = dt_ini
        elif now <= dt_fin:
            arranque = now
    if arranque is None:
        arranque = _inicio_proximo_dia(now, default_ini, default_fin, feriados)
    for p_ini, p_fin in paradas:
        if p_ini <= arranque < p_fin:
            arranque = p_fin
    return arranque


def _cantidad_fila(row):
    return float(row.get("Lote Resto") or 0)


def _motos_siguientes(rows, desde, cantidad, fecha, takts):
    corridas = []
    restante = float(cantidad)
    j = desde
    while j < len(rows) and restante > 0:
        qty = _cantidad_fila(rows[j])
        takt = find_takt(rows[j].get("ModeloID"), fecha, takts) if qty > 0 else None
        if takt is not None:
            motos = min(qty, restante)
            corridas.append((motos, float(takt), rows[j].get("ModeloNom")))
            restante -= motos
        j += 1
    return corridas


def _segmentos_fila(rows, i, current_time, takts, conveyor_pos):
    n = max(int(conveyor_pos or 0) - 1, 0)
    row = rows[i]
    fecha = current_time.date()
    takt = find_takt(row["ModeloID"], fecha, takts)
    qty = _cantidad_fila(row)
    if takt is None or qty <= 0:
        return None

    takt = float(takt)
    cola = min(n, qty)
    tramos = []
    if qty - cola > 0:
        tramos.append((qty - cola, takt))

    if cola > 0:
        desde_ventana = n - cola
        acumulado = 0.0
        maximo = takt
        for motos, takt_sig, _ in _motos_siguientes(rows, i + 1, n, fecha, takts):
            maximo = max(maximo, takt_sig)
            unidades = min(acumulado + motos, n) - max(acumulado, desde_ventana)
            acumulado += motos
            if unidades > 0:
                tramos.append((unidades, maximo))
        unidades = n - max(acumulado, desde_ventana)
        if unidades > 0:
            tramos.append((unidades, maximo))

    resultado = []
    for unidades, takt_tramo in tramos:
        if resultado and resultado[-1][1] == takt_tramo:
            resultado[-1] = (resultado[-1][0] + unidades, takt_tramo)
        else:
            resultado.append((unidades, takt_tramo))
    return resultado


def calcular_secuencia(rows, arranque, default_ini, default_fin, paradas,
                       feriados, takts, conveyor_pos, motos_en_linea):
    secuencia = list(motos_en_linea) + list(rows)
    n_pos = max(int(conveyor_pos or 0), 0)
    cortes = []

    def minutos_bajada(k):
        if k <= 0:
            return 0.0
        motos_antes, minutos_antes = 0.0, 0.0
        for motos_fin, minutos_fin, takt_tramo in cortes:
            if k <= motos_fin:
                return minutos_antes + (k - motos_antes) * takt_tramo
            motos_antes, minutos_antes = motos_fin, minutos_fin
        return minutos_antes

    def a_fecha(minutos_trabajo):
        return add_working_minutes(arranque, minutos_trabajo, default_ini, default_fin, paradas, feriados)

    current_time = arranque
    motos, minutos = 0.0, 0.0
    for i, row in enumerate(secuencia):
        tramos = _segmentos_fila(secuencia, i, current_time, takts, conveyor_pos)
        takt = find_takt(row.get("ModeloID"), current_time.date(), takts)
        row["Takt"] = float(takt) if takt is not None else None
        row["TaktCalculo"] = None
        row["InicioDT"] = row["FinDT"] = row["SubidaFinDT"] = row["BajadaIniDT"] = None
        row["DiasDiff"] = None
        if tramos is None:
            continue

        primera = motos + 1
        minutos_subida = minutos_bajada(primera - n_pos) if n_pos > 0 else minutos
        motos_antes, minutos_antes = motos, minutos
        for unidades, takt_tramo in tramos:
            motos += unidades
            minutos += unidades * takt_tramo
            cortes.append((motos, minutos, takt_tramo))

        inicio = a_fecha(minutos_subida)
        fin = a_fecha(minutos)
        if n_pos > 0:
            minutos_subida_ultima = minutos_bajada(motos - n_pos)
        else:
            minutos_subida_ultima = minutos - tramos[-1][1]

        row["InicioDT"] = inicio
        row["FinDT"] = fin
        row["SubidaFinDT"] = a_fecha(minutos_subida_ultima)
        row["BajadaIniDT"] = a_fecha(minutos_bajada(primera))
        row["TaktCalculo"] = (minutos - minutos_antes) / (motos - motos_antes)
        current_time = fin

        arribo = row.get("FechaArribo")
        if arribo and hasattr(arribo, "year") and arribo.year > 1900:
            row["DiasDiff"] = (inicio.date() - arribo.date()).days


def calcular_programa_sector(conn, sector_id, now):
    filas = [dict(r) for r in conn.execute(
        text(QUERY_COLA_LOTES), {"sector_id": sector_id}
    ).mappings().all()]
    if not filas:
        return []

    paradas = get_paradas(conn, sector_id)
    feriados = get_feriados(conn, sector_id)
    takts = get_all_takts(conn, sector_id)
    conveyor_pos = get_conveyor_pos(conn, sector_id)
    default_ini = parse_time_str(filas[0].get("SectoresHorIni"), 6, 0)
    default_fin = parse_time_str(filas[0].get("SectoresHorFin"), 15, 0)

    arranque = hora_de_arranque(now, default_ini, default_fin, feriados, paradas)
    motos_en_linea = obtener_motos_en_linea(conn, sector_id, conveyor_pos)
    calcular_secuencia(filas, arranque, default_ini, default_fin, paradas,
                       feriados, takts, conveyor_pos, motos_en_linea)
    return filas


def _fecha_valida(valor):
    return valor if valor and hasattr(valor, "year") and valor.year > 1900 else None


def _int(valor):
    return int(valor) if valor is not None else None


def _num(valor):
    return round(float(valor), 3) if valor is not None else None


def a_registro(row, posicion, calculado_en, sector_id, sector_nom):
    return {
        "calculado_en": calculado_en,
        "sector_id": sector_id,
        "sector_nom": row.get("SectoresNom") or sector_nom,
        "posicion": posicion,
        "orden_lote": _int(row.get("OrdenSecuencia")),
        "lote_id": _int(row.get("LotesID")),
        "modelo_id": _int(row.get("ModeloID")),
        "modelo_nom": row.get("ModeloNom"),
        "orden_sub": row.get("Orden_Sub"),
        "es_logistico": row.get("TipoFila") == 2,
        "fecha_arribo": _fecha_valida(row.get("FechaArribo")),
        "total": _num(row.get("Total")),
        "fabricadas": _num(row.get("Fabricadas")),
        "retenidas": _num(row.get("Retenidas")),
        "tuvo_retencion": bool(row.get("TuvoRetencionHistorica")),
        "existencia": _num(row.get("Existencia")),
        "disponible": _num(row.get("Disponible")),
        "lote_plan": _num(row.get("Lote Plan")),
        "lote_fab": _num(row.get("Lote Fab")),
        "lote_resto": _num(row.get("Lote Resto")),
        "takt_min": _num(row.get("Takt")),
        "takt_calculo_min": _num(row.get("TaktCalculo")),
        "inicio": row.get("InicioDT"),
        "fin": row.get("FinDT"),
        "subida_fin": row.get("SubidaFinDT"),
        "bajada_inicio": row.get("BajadaIniDT"),
        "dias_diff": _int(row.get("DiasDiff")),
    }


def _sector_ids_env():
    load_dotenv("conf/programa_produccion.env")
    include = {
        int(x) for x in os.getenv("SECTOR_IDS", "").split(",") if x.strip()
    }
    exclude = {
        int(x) for x in os.getenv("EXCLUDE_SECTOR_IDS", "").split(",") if x.strip()
    }
    return include, exclude


def _calcular_todo(sectores, now):
    include, exclude = _sector_ids_env()
    if include:
        sectores = [s for s in sectores if s["SectoresID"] in include]
    if exclude:
        sectores = [s for s in sectores if s["SectoresID"] not in exclude]

    engine = get_sqlserver_engine("imrp")
    if not engine:
        print("    - [ERROR] No se pudo conectar a SQL Server (imrp)")
        return []

    registros = []
    try:
        with engine.connect() as conn:
            for s in sectores:
                sid = s["SectoresID"]
                nom = s["SectoresNom"]
                try:
                    filas = calcular_programa_sector(conn, sid, now)
                except Exception as e:
                    print(f"    - [ERROR] Sector {sid}: {e}")
                    continue
                for posicion, fila in enumerate(filas, start=1):
                    registros.append(a_registro(fila, posicion, now, sid, nom))
                print(f"    - Sector {sid} ({nom}): {len(filas)} filas")
    finally:
        engine.dispose()

    print(f"    - Programa de producción: {len(registros)} filas")
    return registros


def transform(df):
    if df is None or df.empty:
        return df

    columnas = set(df.columns)
    if columnas != {"SECTORESID", "SECTORESNOM"}:
        return df

    sectores = []
    for _, row in df.iterrows():
        try:
            sid = int(row["SECTORESID"])
        except (TypeError, ValueError):
            continue
        sectores.append({"SectoresID": sid, "SectoresNom": row["SECTORESNOM"]})

    if not sectores:
        return pd.DataFrame(columns=[c for c, _ in COLUMNAS])

    registros = _calcular_todo(sectores, ahora_argentina())
    return pd.DataFrame(registros, columns=[c for c, _ in COLUMNAS])
