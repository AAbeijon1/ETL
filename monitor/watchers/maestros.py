from .nuevos import _NuevoSapBase


class MaestrosWatcher(_NuevoSapBase):
    """Watcher del pipeline 'maestros' (scheduler: main.py maestros sap → cron_maestros.log).

    El tablero maestros (tableros/maestros/config.json) ejecuta queries SAP
    multi-empresa con el mismo formato de log que el resto de los pipelines
    SAP ya monitoreados:
      - INICIO / >>> INICIO (ciclo) / [ts] >>> Iniciando proceso para tablero
      - * Procesando query: <q> [FUENTE: SAP]
      - Tabla: <q> → <tabla>
      - filas por empresa (LESA/RUTA6/MELL/MMSA... N filas | sin datos)
      - OK <q>: N filas (dur)  |  [SKIP] <q>: razón  |  [ERROR] <q>: detalle
      - >>> FIN: ... | Duracion: Xm Ys  y  [ts] FIN (exit=N)
    Hereda de _NuevoSapBase (nuevos.py), igual que siomaavs/tiers/vinnes.
    """

    FUENTE = "maestros"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "MAESTROS"}


if __name__ == "__main__":
    MaestrosWatcher.main()