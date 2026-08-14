from .crediticios import GsheetExportBaseWatcher


class BicisCargaPedidosWatcher(GsheetExportBaseWatcher):
    FUENTE = "biciscargapedidos"
    PIPELINE = {**GsheetExportBaseWatcher.PIPELINE, "label": "BICIS CARGA PEDIDOS"}
