from .nuevos import _NuevoSapBase


class AmellerWatcher(_NuevoSapBase):
    FUENTE = "ameller"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "AMELLER"}
