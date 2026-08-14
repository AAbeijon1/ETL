from .nuevos import _NuevoSapBase


class TiersWatcher(_NuevoSapBase):
    FUENTE = "tiers"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "TIERS"}


if __name__ == "__main__":
    TiersWatcher.main()
