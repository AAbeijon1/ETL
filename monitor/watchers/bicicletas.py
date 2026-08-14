from .nuevos import _NuevoSapBase


class BicicletasWatcher(_NuevoSapBase):
    FUENTE = "bicicletas"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "BICICLETAS"}


if __name__ == "__main__":
    BicicletasWatcher.main()
