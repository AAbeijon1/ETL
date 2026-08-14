from .nuevos import _NuevoSapBase


class VinnesWatcher(_NuevoSapBase):
    FUENTE = "vinnes"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "VINNES"}


if __name__ == "__main__":
    VinnesWatcher.main()
