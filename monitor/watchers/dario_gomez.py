from .nuevos import _NuevoSapBase


class DarioGomezWatcher(_NuevoSapBase):
    """Watcher del tablero 'dario_gomez' (scheduler: main.py dario_gomez → cron_dario_gomez.log).

    Tablero híbrido: Siomaa (copia full derivada de siomaa.patentamientos) y luego
    6 queries SAP (solo LESA/RUTA6). Usa el logger estándar (lib/etl_logger.py):
      - INICIO / >>> INICIO (ciclo) / [ts] >>> Iniciando proceso para tablero
      - * Procesando query: <q> [FUENTE: Siomaa|SAP]
      - Tabla: <q> → <tabla>
      - - [DERIVADO] Leyendo desde siomaa.patentamientos
      - - Tabla '<tabla>' preparada / eliminada
      - - OK <q>: N filas (dur)  |  [SKIP] <q>: razón  |  [ERROR] <q>: detalle
      - >>> FIN: ... | Duracion: Xm Ys  y  [ts] FIN (exit=N)
    Hereda de _NuevoSapBase (nuevos.py), igual que ameller/maestros.
    """

    FUENTE = "dario_gomez"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "DARIO GOMEZ"}


if __name__ == "__main__":
    DarioGomezWatcher.main()
