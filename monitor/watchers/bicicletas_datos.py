from .crediticios import GsheetExportBaseWatcher


class BicicletasDatosWatcher(GsheetExportBaseWatcher):
    FUENTE = "bicicletas_datos"
    PIPELINE = {**GsheetExportBaseWatcher.PIPELINE, "label": "BICICLETAS DATOS"}
