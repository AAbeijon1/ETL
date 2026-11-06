from .nuevos import _NuevoSapBase


class ControlStockWatcher(_NuevoSapBase):
    FUENTE = "control_stock"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "CONTROL STOCK"}
