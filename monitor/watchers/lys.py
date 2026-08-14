from .nuevos import _NuevoSapBase


class LysWatcher(_NuevoSapBase):
    FUENTE = "lys"
    PIPELINE = {**_NuevoSapBase.PIPELINE, "label": "LYS"}


if __name__ == "__main__":
    LysWatcher.main()
