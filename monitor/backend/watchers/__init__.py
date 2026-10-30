from .sap import SapWatcher
from .sheets import SheetsWatcher
from .siomaa import SiomaaWatcher
from .depc import DEPCWatcher
from .sqlserver import SQLServerWatcher
from .imrp import IMRPWatcher
from .sqlite import SQLiteWatcher

WATCHERS = {
    "sap": SapWatcher,
    "sheets": SheetsWatcher,
    "siomaa": SiomaaWatcher,
    "depc": DEPCWatcher,
    "sqlserver": SQLServerWatcher,
    "imrp": IMRPWatcher,
    "sqlite": SQLiteWatcher,
}

PIPELINES = {}
for key, cls in WATCHERS.items():
    PIPELINES[key] = dict(cls.PIPELINE)
    PIPELINES[key]["fuente"] = key
