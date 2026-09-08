from .nuevos import _NuevoSapBase


class ComexWatcher(_NuevoSapBase):
    FUENTE = "comex"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "COMEX"}


if __name__ == "__main__":
    ComexWatcher.main()