from .nuevos import _NuevoSapBase


class SiomaavsWatcher(_NuevoSapBase):
    FUENTE = "siomaavs"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "SIOMAA VS"}


if __name__ == "__main__":
    SiomaavsWatcher.main()
