from .sqlserver import SQLServerWatcher


class IMRPWatcher(SQLServerWatcher):
    FUENTE = "imrp"

    PIPELINE = {
        **SQLServerWatcher.PIPELINE,
        "label": "IMRP",
        "nodes": [
            {"key": "espera",    "label": "ESPERA / INICIO"},
            {"key": "sqlserver", "label": "IMRP"},
            {"key": "pg",        "label": "PG"},
        ],
    }
