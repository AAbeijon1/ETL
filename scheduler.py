#!/usr/bin/env python3
import os
import sys
import time
import json
import signal
import subprocess
import pathlib
from datetime import datetime

BASE_DIR = "/srv/etl"
VENV_PYTHON = os.path.join(BASE_DIR, ".venv", "bin", "python")
LOCK_DIR = pathlib.Path(os.path.join(BASE_DIR, ".locks"))
LOCK_FILE = LOCK_DIR / "etl_scheduler.lock"
STATE_FILE = LOCK_DIR / "scheduler_state.json"
LOCK_EXPIRATION_MINUTES = 60

REST_SECONDS = 30
# Presupuesto por invocacion cron: mientras haya tareas vencidas que quepan en
# este presupuesto, se ejecutan en cadena (1 pipeline por invocacion era la
# causa de la inanicion de fulls/sap_full). Cron relanza cada 60s.
# 2026-12-11: 55s -> 300s. Con 55s la mayoria de las corridas terminaba en 1
# tarea y esperaba al proximo cron (~1 min de hueco por tarea), lo que dejaba
# ~40% de capacidad ociosa: las tareas del final del SCHEDULE se atrasaban 1-2h
# y `bicicletas_inc` quedo 34h sin correr. Con 300s se encadenan varias tareas
# por tick y el lock del scheduler evita que los cron de mas se superpongan.
TICK_BUDGET_SECONDS = 300
DRY_RUN = "--dry-run" in sys.argv
# Timeout por pipeline: evita que un main.py colgado bloquee el scheduler
# indefinidamente (caso crediticios, 8 días colgado). Se matará el grupo de
# procesos del pipeline si excede este límite.
DEFAULT_TASK_TIMEOUT = 3600  # 1 hora

SCHEDULE = [
    {
        "name": "contables_inc",
        "interval": 300,
        "priority": 1,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_inc.log"),
    },
    {
        "name": "sheets",
        "interval": 1800,
        "priority": 2,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "sheets"],
        "log": os.path.join(BASE_DIR, "cron_sheets.log"),
    },
    {
        "name": "contables_siomaa",
        "interval": 600,
        "priority": 2,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "siomaa"],
        "log": os.path.join(BASE_DIR, "cron_siomaa.log"),
    },
    {
        "name": "contables_gastosfijos",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "incremental", "Gastos Fijos"],
        "log": os.path.join(BASE_DIR, "cron_contables_gastosfijos.log"),
    },
    {
        "name": "contables_precios",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Lista de precios"],
        "log": os.path.join(BASE_DIR, "cron_contables_precios.log"),
    },
    {
        "name": "contables_tiposcambio",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Tipos de cambio"],
        "log": os.path.join(BASE_DIR, "cron_contables_tiposcambio.log"),
    },
    {
        "name": "contables_balance",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Balance Provisional"],
        "log": os.path.join(BASE_DIR, "cron_contables_balance.log"),
    },
    {
        "name": "contables_aging",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Aging"],
        "log": os.path.join(BASE_DIR, "cron_contables_aging.log"),
    },
    {
        # Maestro de artículos: modelo/código de planeamiento (solo LESA).
        # Sin columna de fecha -> no puede ir en contables_inc (incremental); corre full.
        "name": "contables_planeamiento",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Modelo y Codigo Planeamiento"],
        "log": os.path.join(BASE_DIR, "cron_contables_planeamiento.log"),
    },
    {
        # Maestro de artículos para control de fletes (LESA + RUTA6).
        # Sin columna de fecha -> no puede ir en contables_inc (incremental); corre full.
        "name": "contables_control_fletes",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Motos_Control Fletes"],
        "log": os.path.join(BASE_DIR, "cron_contables_control_fletes.log"),
    },
    {
        # Stock actual por lote/serie (LESA + RUTA6): snapshot sin fecha.
        # Sin columna de fecha -> no puede ir en contables_inc (incremental); corre full.
        "name": "contables_stock_lotes",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Stock por LOTES / SERIES"],
        "log": os.path.join(BASE_DIR, "cron_contables_stock_lotes.log"),
    },
    {
        # Pendientes de entrega LG (4 empresas): snapshot sin fecha.
        # Sin columna de fecha -> no puede ir en contables_inc (incremental); corre full.
        "name": "contables_pendientes_lg",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Pendientes de entrega LG"],
        "log": os.path.join(BASE_DIR, "cron_contables_pendientes_lg.log"),
    },
    {
        # Conciliaciones bancarias: extractos no conciliados (4 empresas), snapshot sin fecha.
        "name": "contables_conciliaciones_extractos",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "movimientos No Conciliados Extractos"],
        "log": os.path.join(BASE_DIR, "cron_contables_conciliaciones_extractos.log"),
    },
    {
        # Conciliaciones bancarias: mayores contables no conciliados (4 empresas), snapshot sin fecha.
        "name": "contables_conciliaciones_mayores",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "movimientos No Conciliados Mayores Contables"],
        "log": os.path.join(BASE_DIR, "cron_contables_conciliaciones_mayores.log"),
    },
    {
        # Iva compras LG (comprobantes de proveedores contabilizados, 4 empresas).
        # Bajada 3x/dia: ventana 6-8. Ventana amplia = tolera demoras del scheduler
        # sincronico sin alertas falsas (interval 86400) ni corridas duplicadas.
        "name": "contables_iva_compras_06",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 6, "end": 8},
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Iva compras LG"],
        "log": os.path.join(BASE_DIR, "cron_contables_iva_compras.log"),
    },
    {
        # Iva compras LG - franja mediodia (ventana 12-14).
        "name": "contables_iva_compras_12",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 12, "end": 14},
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Iva compras LG"],
        "log": os.path.join(BASE_DIR, "cron_contables_iva_compras.log"),
    },
    {
        # Iva compras LG - franja tarde (ventana 15-17).
        "name": "contables_iva_compras_15",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 15, "end": 17},
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "sap", "Iva compras LG"],
        "log": os.path.join(BASE_DIR, "cron_contables_iva_compras.log"),
    },
    {
        "name": "stockmotos",
        "interval": 600,
        "priority": 2,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "stockmotos_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_stockmotos.log"),
    },
    {
        "name": "asignaciones_magny",
        "interval": 600,
        "priority": 2,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "asignaciones_magny_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_asignaciones_magny.log"),
    },
    {
        "name": "control_stock",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "control_stock", "sap"],
        "log": os.path.join(BASE_DIR, "cron_control_stock.log"),
    },
    {
        "name": "ameller",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "ameller", "sap"],
        "log": os.path.join(BASE_DIR, "cron_ameller.log"),
    },
    {
        "name": "programa_produccion",
        "interval": 600,
        "priority": 2,
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "ameller", "sqlserver"],
        "log": os.path.join(BASE_DIR, "cron_ameller.log"),
    },
    {
        "name": "gestion_ventas_repuestos",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "gestion_ventas_repuestos_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_gestion_ventas_repuestos.log"),
    },
    {
        "name": "pendientes_repuestos",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "pendientes_repuestos_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_pendientes_repuestos.log"),
    },
    {
        "name": "asignaciones_repuestos",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "asignaciones_repuestos_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_asignaciones_repuestos.log"),
    },
    {
        "name": "pendientes_entrega_motos_jt",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "pendientes_entrega_motos_jt_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_pendientes_entrega_motos_jt.log"),
    },
    {
        "name": "crediticios",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "crediticios"],
        "log": os.path.join(BASE_DIR, "cron_crediticios.log"),
    },
    {
        "name": "ventas_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "ventas", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_ventas.log"),
    },
    {
        "name": "ventas_pendientes",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "ventas", "sap", "PENDIENTES DE ENTREGA MOTOS"],
        "log": os.path.join(BASE_DIR, "cron_ventas_pendientes.log"),
    },
    {
        "name": "ventas_facturacion",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "ventas", "sap", "INFORME DE FACTURACION"],
        "log": os.path.join(BASE_DIR, "cron_ventas_facturacion.log"),
    },
    {
        "name": "transportes_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "transportes", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_transportes.log"),
    },
    {
        "name": "transportes_sqlserver",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "transportes", "sqlserver", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_transportes_sqlserver.log"),
    },
    {
        "name": "transportes_sqlite",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "transportes", "sqlite"],
        "log": os.path.join(BASE_DIR, "cron_transportes_sqlite.log"),
    },
    {
        "name": "imrp",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "imrp", "sqlserver"],
        "log": os.path.join(BASE_DIR, "cron_imrp.log"),
    },
    {
        "name": "calidad_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "calidad", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_calidad.log"),
    },
    {
        "name": "calidad_full",
        "interval": 86400,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "calidad", "sap"],
        "log": os.path.join(BASE_DIR, "cron_calidad.log"),
    },
    {
        "name": "calidad_series",
        "interval": 1800,
        "priority": 2,
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "calidad", "sap", "Series"],
        "log": os.path.join(BASE_DIR, "cron_calidad.log"),
    },
    {
        "name": "vendedores_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "vendedores", "sap"],
        "log": os.path.join(BASE_DIR, "cron_vendedores.log"),
    },
    {
        "name": "unificacion_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "unificacion", "sap"],
        "log": os.path.join(BASE_DIR, "cron_unificacion.log"),
    },
    {
        "name": "series_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "series_retenidas_y_en_proceso", "sap"],
        "log": os.path.join(BASE_DIR, "cron_series.log"),
    },
    {
        "name": "repuestos_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "repuestos", "sap"],
        "log": os.path.join(BASE_DIR, "cron_repuestos.log"),
    },
    {
        "name": "compras_inc",
        "interval": 10800,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "compras", "sap"],
        "log": os.path.join(BASE_DIR, "cron_compras.log"),
    },
    {
        "name": "maestros",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "maestros", "sap"],
        "log": os.path.join(BASE_DIR, "cron_maestros.log"),
    },
    {
        "name": "comex_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "comex", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_comex.log"),
    },
    {
        "name": "sap_full",
        "interval": 28800,
        "priority": 4,
        "max_delay": 7200,
        "timeout": 7200,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "sap"],
        "log": os.path.join(BASE_DIR, "cron_sap.log"),
    },
    {
        "name": "siomaa",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 0, "end": 6},
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "siomaa"],
        "log": os.path.join(BASE_DIR, "cron_siomal.log"),
    },
    {
        "name": "dario_gomez",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 2, "end": 6},
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "dario_gomez"],
        "log": os.path.join(BASE_DIR, "cron_dario_gomez.log"),
    },
    {
        # 2026-12-18: refresco cada 4h de las 4 tablas de DB 265 consumidas por la
        # API key "Dario_Gomez" (Metabase: asignador/forecast) que antes quedaban
        # desactualizadas hasta la corrida diaria 02-06. Comparten lock y log con
        # el job diario (que sigue cubriendo Siomaa + VINES + stock).
        "name": "dario_gomez_pendientes",
        "interval": 14400,
        "priority": 3,
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "dario_gomez", "sap", "PENDIENTES DE ENTREGA"],
        "log": os.path.join(BASE_DIR, "cron_dario_gomez.log"),
    },
    {
        "name": "dario_gomez_asignaciones",
        "interval": 14400,
        "priority": 3,
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "dario_gomez", "sap", "Qy Asignaciones (OV + Ofertas)"],
        "log": os.path.join(BASE_DIR, "cron_dario_gomez.log"),
    },
    {
        "name": "dario_gomez_ventas",
        "interval": 14400,
        "priority": 3,
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "dario_gomez", "sap", "INFORME DE VENTAS"],
        "log": os.path.join(BASE_DIR, "cron_dario_gomez.log"),
    },
    {
        "name": "dario_gomez_facturacion",
        "interval": 14400,
        "priority": 3,
        "timeout": 900,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "dario_gomez", "sap", "INFORME DE FACTURACION"],
        "log": os.path.join(BASE_DIR, "cron_dario_gomez.log"),
    },
    {
        "name": "auditoria",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "auditoria"],
        "log": os.path.join(BASE_DIR, "cron_auditoria.log"),
    },
    {
        # Frescura por tabla: lee etl_freshness de cada DB y sale con exit 1
        # si alguna tabla supera el SLO de proceso (26h) o de dato (3d).
        "name": "freshness_check",
        "interval": 3600,
        "priority": 3,
        "timeout": 300,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "freshness_check.py")],
        "log": os.path.join(BASE_DIR, "cron_freshness.log"),
    },
    {
        "name": "siomaa_full",
        "interval": 604800,
        "priority": 4,
        "window": {"start": 0, "end": 6},
        "timeout": 7200,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "scripts", "siomaa_full_reload_runner.py")],
        "log": os.path.join(BASE_DIR, "cron_siomaa_full.log"),
    },
    {
        "name": "carros",
        "interval": 1800,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "carros", "depc"],
        "log": os.path.join(BASE_DIR, "cron_carros.log"),
    },
    {
        "name": "contables_depc",
        "interval": 1800,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "contables", "depc"],
        "log": os.path.join(BASE_DIR, "cron_contables_depc.log"),
    },
    {
        "name": "transporteplanta",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "transporteplanta"],
        "log": os.path.join(BASE_DIR, "cron_transporteplanta.log"),
    },
    {
        "name": "gestioncompras",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "gestioncompras"],
        "log": os.path.join(BASE_DIR, "cron_gestioncompras.log"),
    },
    {
        "name": "asignaciones",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "asignaciones"],
        "log": os.path.join(BASE_DIR, "cron_asignaciones.log"),
    },
    {
        "name": "biciscargapedidos_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "biciscargapedidos"],
        "log": os.path.join(BASE_DIR, "cron_biciscargapedidos.log"),
    },
    {
        "name": "bicicletas_datos",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "bicicletas_datos"],
        "log": os.path.join(BASE_DIR, "cron_bicicletas_datos.log"),
    },
    {
        "name": "bicicletas_inc",
        "interval": 86400,
        "priority": 3,
        # Sin ventana quedaba al final del SCHEDULE y podia pasar dias sin ser
        # elegido (atraso normalizado < 2x). Ventana diaria = prioridad absoluta.
        "window": {"start": 1, "end": 6},
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "bicicletas", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_bicicletas.log"),
    },
    {
        "name": "lys_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "lys", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_lys.log"),
    },
    {
        "name": "tiers_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "tiers", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_tiers.log"),
    },
    {
        "name": "vinnes_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "vinnes", "sap", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_vinnes.log"),
    },
    {
        "name": "siomaavs_inc",
        "interval": 3600,
        "priority": 3,
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "siomaavs", "siomaa", "incremental"],
        "log": os.path.join(BASE_DIR, "cron_siomaavs.log"),
    },
    {
        "name": "javi_benelli",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 5, "end": 6},
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "javi", "cifs", "benelli"],
        "log": os.path.join(BASE_DIR, "cron_javi.log"),
    },
    {
        "name": "javi_motomel",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 5, "end": 6},
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "javi", "cifs", "motomel"],
        "log": os.path.join(BASE_DIR, "cron_javi.log"),
    },
    {
        "name": "javi_suzuki",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 5, "end": 6},
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "javi", "cifs", "suzuki"],
        "log": os.path.join(BASE_DIR, "cron_javi.log"),
    },
    {
        "name": "javi_morbidelli",
        "interval": 86400,
        "priority": 3,
        "window": {"start": 6, "end": 7},
        "cmd": [VENV_PYTHON, os.path.join(BASE_DIR, "main.py"), "javi", "cifs", "morbidelli"],
        "log": os.path.join(BASE_DIR, "cron_javi.log"),
    },
]

SCHEDULE_LOG = os.path.join(BASE_DIR, "cron_scheduler.log")
# Los --dry-run van a un log aparte: no deben mezclarse con el registro real de
# ejecuciones (un `✓ duracion 0.0m` en cron_scheduler.log se lee como corrida).
SCHEDULE_DRYRUN_LOG = os.path.join(BASE_DIR, "cron_scheduler_dryrun.log")


def load_state():
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text())
            return {p["name"]: data.get(p["name"], 0.0) for p in SCHEDULE}
        except (json.JSONDecodeError, ValueError):
            pass
    return {p["name"]: 0.0 for p in SCHEDULE}


def save_state(state):
    # Escritura atómica: si el proceso muere a mitad del write, el JSON queda
    # truncado y load_state() resetea TODO a 0.0 (estampida de los 65 jobs).
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2))
    os.replace(tmp, STATE_FILE)


def check_lock():
    if DRY_RUN:
        return True
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    if LOCK_FILE.exists():
        content = LOCK_FILE.read_text().strip()
        if "|" in content:
            pid, ts_str = content.split("|")
            try:
                lock_time = datetime.fromisoformat(ts_str)
                pid = int(pid)
            except ValueError:
                LOCK_FILE.unlink(missing_ok=True)
                return True
            # ¿El proceso que tomó el lock sigue vivo? Si sí, bloquear SIEMPRE,
            # aunque el lock tenga más de LOCK_EXPIRATION_MINUTES. Expirar por
            # edad con el PID vivo era la causa de schedulers paralelos que
            # re-ejecutaban el mismo pipeline colgado.
            try:
                os.kill(pid, 0)
                print(f"[LOCK] Otro scheduler ejecutandose (PID {pid}). Saliendo.")
                return False
            except OSError:
                pass  # PID muerto -> lock stale, se puede tomar
            elapsed = (datetime.now() - lock_time).total_seconds() / 60
            if elapsed > LOCK_EXPIRATION_MINUTES:
                print(f"[LOCK] Lock stale (PID {pid} muerto, {elapsed:.0f}min), eliminando...")
            LOCK_FILE.unlink(missing_ok=True)
            return True
    return True


def acquire_lock():
    # O_EXCL es atómico: evita que dos schedulers pasen el check_lock() a la vez
    # y ejecuten el mismo pipeline en paralelo (TOCTOU del write_text).
    if DRY_RUN:
        return True
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(LOCK_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    try:
        os.write(fd, f"{os.getpid()}|{datetime.now().isoformat()}".encode())
    finally:
        os.close(fd)
    return True


def release_lock():
    if DRY_RUN:
        return
    LOCK_FILE.unlink(missing_ok=True)


def in_window(window):
    if not window:
        return True
    h = datetime.now().hour
    start = window["start"]
    end = window["end"]
    if start <= end:
        return start <= h < end
    else:
        return h >= start or h < end


def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    # Bajo cron el stdout ya se redirige a SCHEDULE_LOG; si además escribimos
    # el archivo explícitamente, cada línea se duplica. Solo imprimir en TTY
    # (ejecución manual) y guardar SIEMPRE por f.write.
    # En --dry-run se escribe en SCHEDULE_DRYRUN_LOG para no contaminar el
    # registro real de ejecuciones.
    target = SCHEDULE_DRYRUN_LOG if DRY_RUN else SCHEDULE_LOG
    if sys.stdout.isatty():
        print(line, flush=True)
    try:
        with open(target, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


def run_shell(cmd, logfile, timeout=DEFAULT_TASK_TIMEOUT):
    if DRY_RUN:
        log(f"  [DRY-RUN] {' '.join(cmd)} >> {logfile}")
        return
    with open(logfile, "a") as f:
        f.write(f"\n{'='*60}\n")
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INICIO\n")
        f.write(f"{'='*60}\n")
        f.flush()
        # start_new_session: el pipeline corre en su propio grupo de procesos
        # para poder matarlo completo (con sus hijos) ante un timeout.
        proc = subprocess.Popen(
            cmd, stdout=f, stderr=subprocess.STDOUT, start_new_session=True
        )
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pgid = os.getpgid(proc.pid)
            log(f"⚠ TIMEOUT {timeout}s en {' '.join(cmd)} → SIGTERM al grupo {pgid}")
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] TIMEOUT {timeout}s\n")
            f.flush()
            try:
                os.killpg(pgid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                log(f"⚠ SIGTERM ignorado → SIGKILL al grupo {pgid}")
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                proc.wait()
        result = proc.returncode
        f.write(f"{'='*60}\n")
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] FIN (exit={result})\n")
        f.write(f"{'='*60}\n")
    return result


def main():
    if not check_lock():
        sys.exit(0)
    if not acquire_lock():
        print("[LOCK] Otro scheduler tomó el lock en paralelo. Saliendo.")
        sys.exit(0)

    def cleanup(signum=None, frame=None):
        release_lock()
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    try:
        last_run = load_state()
        now = time.time()

        # ═══ ALERTA: pipelines que no corrieron en 2x su intervalo ═══
        for p in SCHEDULE:
            last = last_run.get(p["name"], 0.0)
            if last and p["interval"] > 0:
                age = (now - last) / p["interval"]
                if age >= 2:
                    log(f"⚠ ALERTA: {p['name']} no corre desde hace {age:.1f}x su intervalo "
                        f"({(now-last)/3600:.1f}h) → revisar")

        # Presupuesto por invocacion: ejecutar en cadena las tareas vencidas
        # mientras quepan en TICK_BUDGET_SECONDS. Cron relanza cada 60s.
        tick_start = time.time()
        ran = 0
        while True:
            now = time.time()
            due = []
            skipped = []
            for p in SCHEDULE:
                last = last_run.get(p["name"], 0.0)
                if last == 0.0 or (now - last) >= p["interval"]:
                    if not in_window(p.get("window")):
                        skipped.append(p["name"])
                    else:
                        due.append(p)

            if not due:
                msg = "Nada pendiente"
                if skipped:
                    msg += f" (+{len(skipped)} fuera de ventana: {', '.join(skipped)})"
                log(msg)
                break

            # Tareas con ventana horaria: prioridad absoluta mientras estén
            # vencidas y dentro de su ventana. Si no se ejecutan ahora, pierden
            # el día (caso javi_* / siomaa).
            urgent = False
            windowed = [p for p in due if p.get("window")]
            if windowed:
                task = sorted(windowed, key=lambda x: (
                    x["priority"],
                    x["window"]["end"],
                    ((x["window"]["end"] - x["window"]["start"]) % 24) or 24,
                ))[0]
                urgent = True
            else:
                # Tareas con deadline duro: intervalo + max_delay. Evita que
                # sap_full quede postergado indefinidamente por el overdue guard.
                hard_due = []
                for p in due:
                    last = last_run.get(p["name"], 0.0)
                    if last and p.get("max_delay") and (now - last) >= p["interval"] + p["max_delay"]:
                        hard_due.append(p)
                if hard_due:
                    task = max(hard_due, key=lambda x: (now - last_run.get(x["name"], now)) / x["interval"])
                    urgent = True
                else:
                    due.sort(key=lambda x: x["priority"])

                    # Overdue guard: si alguna tarea quedó vencida por más de un intervalo
                    # completo, prioriza por grado de atraso real (atraso/interval) en vez
                    # de solo por prioridad. Evita que pipelines de prioridad alta con
                    # intervalos cortos (ej: contables_inc cada 300s) acaparen el tick y
                    # dejen hambreadas a tareas diarias (ej: siomaa). En grado normal no
                    # altera la priorización.
                    task = due[0]
                    best_norm = None
                    for p in due:
                        last = last_run.get(p["name"], 0.0)
                        if last:
                            norm = (now - last) / p["interval"]
                            if norm >= 2 and (best_norm is None or norm > best_norm):
                                best_norm = norm
                                task = p

            # Si ya se agotó el presupuesto del tick y la tarea elegida NO es
            # urgente (ventana/deadline duro) ni está gravemente atrasada,
            # ceder al próximo cron en vez de arrancarla.
            elapsed_tick = time.time() - tick_start
            if elapsed_tick >= TICK_BUDGET_SECONDS and not urgent:
                last = last_run.get(task["name"], 0.0)
                overdue_norm = (now - last) / task["interval"] if last else 0.0
                if overdue_norm < 2:
                    log(f"Presupuesto tick agotado ({elapsed_tick:.0f}s); cede al próximo cron ({len(due)} tareas vencidas)")
                    break

            logfile_name = os.path.basename(task["log"])
            if last_run.get(task["name"], 0.0) != 0.0:
                elapsed = now - last_run[task["name"]]
                log(f"→ {task['name']} (cada {task['interval']}s → {logfile_name}) (pasaron {elapsed:.0f}s)")
            else:
                log(f"→ {task['name']} (cada {task['interval']}s → {logfile_name}) (primera ejecucion)")

            t0 = time.time()
            result = run_shell(task["cmd"], task["log"], timeout=task.get("timeout", DEFAULT_TASK_TIMEOUT))
            actual_duration = time.time() - t0
            dur_min = actual_duration / 60

            if actual_duration > task["interval"]:
                log(f"⚠ {task['name']} | duracion {dur_min:.1f}m > intervalo {task['interval']}s")
            else:
                log(f"✓ {task['name']} | duracion {dur_min:.1f}m")
            ran += 1

            # Para tareas con ventana, sellar el inicio (evita que una corrida
            # que termina después de window.end pierda la ventana del día
            # siguiente). Para el resto, sellar el fin: si duró >= intervalo,
            # no se relanza inmediatamente en el próximo tick.
            last_run[task["name"]] = t0 if task.get("window") else time.time()
            if not DRY_RUN:
                save_state(last_run)

            if actual_duration <= 120:
                time.sleep(min(REST_SECONDS, 10))

            if time.time() - tick_start >= TICK_BUDGET_SECONDS:
                log(f"Presupuesto tick agotado ({time.time() - tick_start:.0f}s) tras {ran} tareas")
                break

    finally:
        release_lock()


if __name__ == "__main__":
    main()
