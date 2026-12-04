from .sap import SapWatcher
from .sheets import SheetsWatcher
from .siomaa import SiomaaWatcher
from .depc import DEPCWatcher
from .sqlserver import SQLServerWatcher
from .imrp import IMRPWatcher
from .sqlite import SQLiteWatcher
from .inc import IncWatcher
from .asignaciones import AsignacionesWatcher
from .carros import CarrosWatcher
from .contables_depc import ContablesDepcWatcher
from .crediticios import CrediticiosWatcher, GestionComprasWatcher, TransportePlantaWatcher
from .biciscargapedidos import BicisCargaPedidosWatcher
from .bicicletas_datos import BicicletasDatosWatcher
from .stockmotos import StockmotosWatcher
from .javi import JaviWatcher
from .nuevos import (
    VentasWatcher, TransportesWatcher, CalidadWatcher,
    VendedoresWatcher, UnificacionWatcher, SeriesWatcher,
    RepuestosWatcher, ComprasWatcher,
)
from .comex import ComexWatcher
from .bicicletas import BicicletasWatcher
from .lys import LysWatcher
from .tiers import TiersWatcher
from .vinnes import VinnesWatcher
from .siomaavs import SiomaavsWatcher
from .maestros import MaestrosWatcher
from .control_stock import ControlStockWatcher
from .ameller import AmellerWatcher
from .dario_gomez import DarioGomezWatcher

WATCHERS = {
    "sap": SapWatcher,
    "sheets": SheetsWatcher,
    "siomaa": SiomaaWatcher,
    "depc": DEPCWatcher,
    "sqlserver": SQLServerWatcher,
    "imrp": IMRPWatcher,
    "sqlite": SQLiteWatcher,
    "inc": IncWatcher,
    "asignaciones": AsignacionesWatcher,
    "carros": CarrosWatcher,
    "contables_depc": ContablesDepcWatcher,
    "crediticios": CrediticiosWatcher,
    "gestioncompras": GestionComprasWatcher,
    "transporteplanta": TransportePlantaWatcher,
    "ventas": VentasWatcher,
    "transportes": TransportesWatcher,
    "calidad": CalidadWatcher,
    "vendedores": VendedoresWatcher,
    "unificacion": UnificacionWatcher,
    "series": SeriesWatcher,
    "repuestos": RepuestosWatcher,
    "compras": ComprasWatcher,
    "comex": ComexWatcher,
    "biciscargapedidos": BicisCargaPedidosWatcher,
    "bicicletas_datos": BicicletasDatosWatcher,
    "stockmotos": StockmotosWatcher,
    "javi": JaviWatcher,
    "bicicletas": BicicletasWatcher,
    "lys": LysWatcher,
    "tiers": TiersWatcher,
    "vinnes": VinnesWatcher,
    "siomaavs": SiomaavsWatcher,
    "maestros": MaestrosWatcher,
    "control_stock": ControlStockWatcher,
    "ameller": AmellerWatcher,
    "dario_gomez": DarioGomezWatcher,
}

PIPELINES = {}
for key, cls in WATCHERS.items():
    PIPELINES[key] = dict(cls.PIPELINE)
    PIPELINES[key]["fuente"] = key
