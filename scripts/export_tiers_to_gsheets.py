import argparse
import gc
import math
import sys

from sqlalchemy import text

from lib.etl_logger import log_info
from lib.gsheet_write import upload_dataframe_to_gsheet
from lib.pg_conn import get_pg_engine
import pandas as pd

DEFAULT_FOLDER_ID = "1NCK7FvHbCT2yEyEJ4sp6em-01aJdipZs"
CHUNK_ROWS = 330000
WRITE_CHUNK = 5000
THROTTLE_SECONDS = 1.1

SIMPLE_TABLES = [
    ("detalle_de_vines_entregados", "Tiers - Detalle de VINES Entregados"),
    (
        "mktg_informe_ofertas_de_venta_y_rentabilidad_motos",
        "Tiers - MKTG Ofertas de Venta y Rentabilidad Motos",
    ),
]

PATENTAMIENTOS_TABLE = "patentamientos_tiers"


def _export(df, folder_id, name):
    log_info(f"[EXPORT] {name}: {len(df):,} filas x {len(df.columns)} cols")
    ok = upload_dataframe_to_gsheet(
        df,
        folder_id,
        name,
        sheet_name="Datos",
        chunk_size=WRITE_CHUNK,
        throttle_seconds=THROTTLE_SECONDS,
    )
    log_info(f"[EXPORT] {name}: {'OK' if ok else 'FALLO'}")
    return ok


def export_simple(engine, folder_id):
    total_ok = 0
    for table, name in SIMPLE_TABLES:
        df = pd.read_sql(text(f'SELECT * FROM public."{table}" ORDER BY ctid'), engine)
        if _export(df, folder_id, name):
            total_ok += 1
        del df
        gc.collect()
    return total_ok


def export_patentamientos(engine, folder_id):
    total_ok = 0
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                f'SELECT substr("FECHA",1,4) AS anio, count(*) AS n '
                f'FROM public."{PATENTAMIENTOS_TABLE}" GROUP BY 1 ORDER BY 1'
            )
        ).fetchall()

    for anio, n in rows:
        parts = max(1, math.ceil(n / CHUNK_ROWS))
        for part in range(parts):
            offset = part * CHUNK_ROWS
            limit = min(CHUNK_ROWS, n - offset)
            label = f"Tiers - Patentamientos {anio} ({part + 1} de {parts})"
            log_info(f"[EXPORT] Leyendo {label}: filas {offset + 1}-{offset + limit} de {n:,}")
            df = pd.read_sql(
                text(
                    f'SELECT * FROM public."{PATENTAMIENTOS_TABLE}" '
                    f'WHERE substr("FECHA",1,4) = :anio '
                    f"ORDER BY ctid LIMIT :limit OFFSET :offset"
                ),
                engine,
                params={"anio": anio, "limit": limit, "offset": offset},
            )
            if _export(df, folder_id, label):
                total_ok += 1
            del df
            gc.collect()
    return total_ok


def main():
    parser = argparse.ArgumentParser(description="Exporta las tablas del tablero tiers a Google Sheets")
    parser.add_argument("--folder-id", default=DEFAULT_FOLDER_ID)
    parser.add_argument("--only", choices=["simple", "patentamientos"], help="Exportar solo un grupo")
    args = parser.parse_args()

    engine = get_pg_engine("tiers")
    if engine is None:
        log_info("[ERROR] No se pudo conectar a la DB tiers")
        return 1

    ok = 0
    expected = 0
    if args.only in (None, "simple"):
        expected += len(SIMPLE_TABLES)
        ok += export_simple(engine, args.folder_id)
    if args.only in (None, "patentamientos"):
        with engine.connect() as conn:
            n = conn.execute(text(f'SELECT count(*) FROM public."{PATENTAMIENTOS_TABLE}"')).scalar()
        expected += math.ceil(n / CHUNK_ROWS)
        ok += export_patentamientos(engine, args.folder_id)

    log_info(f"[EXPORT] Finalizado: {ok}/{expected} spreadsheets OK")
    return 0 if ok == expected else 2


if __name__ == "__main__":
    sys.exit(main())
