# Logs del ETL — Referencia de Contenido

Listado completo de archivos de log con un ejemplo de corrida completa cada uno.

---

## cron_scheduler.log

Log del orquestador secuencial. Se ejecuta cada 60s vía cron y decide qué pipeline ejecutar.

**Tamaño:** 3.8 MB | **Líneas:** 71,169 | **Ejecuciones:** cíclico

```
[2026-07-01 08:28:01] Scheduler iniciado
[2026-07-01 08:28:01] Schedule:
[2026-07-01 08:28:01]   contables_inc        cada 300s  prioridad 1
[2026-07-01 08:28:01]   sheets               cada 1800s  prioridad 2
[2026-07-01 08:28:01]   crediticios          cada 3600s  prioridad 3
[2026-07-01 08:28:01]   sap_full             cada 28800s  prioridad 4
[2026-07-01 08:28:01]   siomaa               cada 86400s  prioridad 5
[2026-07-01 08:28:01]   carros               cada 86400s  prioridad 5
[2026-07-01 08:28:01] Respiro entre pipelines: 30s
[2026-07-01 08:28:01] → contables_inc (primera ejecucion)
[2026-07-01 08:28:02]   [DRY-RUN] /srv/etl/.venv/bin/python /srv/etl/main.py contables sap incremental >> /srv/etl/cron_inc.log
[2026-07-01 08:28:31] ✓ contables_inc | REST 30s
```

---

## cron_inc.log (contables)

Pipeline **contables** en modo incremental. Procesa 6 queries SAP + sincronización con Google Sheets y SQL Server.

**Tamaño:** 18.8 MB | **Líneas:** 318,244 | **Ejecuciones:** ~9,000

```
============================================================
>>> MODO INCREMENTAL ACTIVADO <<<

>>> INICIO: 2026-07-01 11:17
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> contables
[2026-07-01 11:17:02] >>> Iniciando proceso para tablero: contables
    - [INCREMENTAL] Procesando en modo incremental
    - [INCREMENTAL] Activado - usando fechas reducidas
    - [GS] Agregada tabla esperada: UnidadesPpto2026
    - [GS] Agregada tabla esperada: Hoja1
    - Nota: Google Sheets detectado, no se eliminan tablas de GS
  * Procesando query: Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL. [FUENTE: SAP]
    - Tabla: Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL. → ReportedeGestinVentasConsolidadoVBAULERASYPUBL
    - [INCREMENTAL] Usando append a tabla existente
    - [DEDUP] Limpiadas 1198 filas entre 2026-06-29 y 2026-07-01
    - LESA... 710 filas (incremental: 20260629 a 20260701)
    - RUTA6... 82 filas (incremental: 20260629 a 20260701)
    - MELL... 19 filas (incremental: 20260629 a 20260701)
    - MMSA... 389 filas (incremental: 20260629 a 20260701)
    - OK Reporte de Gestión - Ventas (-Consolidado-) V. BAULERAS Y PUBL.: 1,200 filas (5.9s)
  * Procesando query: Informe de Auditoria de Stocks [FUENTE: SAP]
    - [SKIP] Informe de Auditoria de Stocks: no tiene configuracion incremental
  * Procesando query: Informe Ofertas de Venta_Reporte x Línea (Todas las UN - Sin Filtros) [FUENTE: SAP]
    - [INCREMENTAL] Usando append a tabla existente
    - [DEDUP] Limpiadas 1290 filas entre 2026-06-29 y 2026-07-01
    - LESA... 1,010 filas (incremental: 20260629 a 20260701)
    - RUTA6... 280 filas (incremental: 20260629 a 20260701)
    - OK Informe Ofertas de Venta_Reporte x Línea (Todas las UN - Sin Filtros): 1,290 filas (6.5s)

>>> FIN: 2026-07-01 11:18 | Duracion: 0m 42s
============================================================
```

---

## cron_sap.log (Full SAP)

Pipeline completo de SAP. Procesa **todos** los tableros con queries SAP en una sola ejecución (cada 8h).

**Tamaño:** 1.4 MB | **Líneas:** 26,077 | **Ejecuciones:** ~116

```
============================================================

>>> INICIO: 2026-07-01 17:33
----------------------------------------

>>> Filtrando por fuente: SAP
>>> Tableros a procesar: ventas, transportes, vendedores, bicicletas, unificacion, contables, vinnes,
    series_retenidas_y_en_proceso, repuestos, crediticios, tiers, asignaciones, lys, calidad, compras

>>> ventas
[2026-07-01 17:33:02] >>> Iniciando proceso para tablero: ventas
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: INFORME DE VENTAS [FUENTE: SAP]
    - Tabla: INFORME DE VENTAS → informe_de_ventas_motos
    - Tabla 'informe_de_ventas_motos' eliminada (se recreara con tipos correctos).
    - Tabla 'informe_de_ventas_motos' preparada con 16 columnas.
    - LESA... 137,661 filas
    - RUTA6... 8,783 filas
    - OK INFORME DE VENTAS: 146,444 filas (14.9s)
  * Procesando query: Qy Asignaciones (OV + Ofertas) - Comercial [FUENTE: SAP]
    - Tabla: Qy Asignaciones (OV + Ofertas) - Comercial → qy_asignaciones_ov_ofertas_comercial
    - Tabla 'qy_asignaciones_ov_ofertas_comercial' eliminada (se recreara con tipos correctos).
    - Tabla 'qy_asignaciones_ov_ofertas_comercial' preparada con 31 columnas.
    - LESA... 2,837 filas
    - RUTA6... 815 filas
    - MMSA... sin datos
    - OK Qy Asignaciones (OV + Ofertas) - Comercial: 3,652 filas (4.0s)
  * Procesando query: PENDIENTES DE ENTREGA [FUENTE: SAP]
    - Tabla: PENDIENTES DE ENTREGA → pendientes_de_entrega_motos
    - LESA... 2,836 filas
    - RUTA6... 573 filas
    - OK PENDIENTES DE ENTREGA: 3,409 filas (2.8s)

>>> FIN: 2026-07-01 17:49 | Duracion: 15m 53s
============================================================
```

---

## cron_ventas.log

Pipeline **ventas** en modo incremental. 7 queries SAP, con lookback de 2 días en INFORME DE VENTAS.

**Tamaño:** 443 KB | **Líneas:** 8,490 | **Ejecuciones:** ~364

```
============================================================
>>> MODO INCREMENTAL ACTIVADO <<<

>>> INICIO: 2026-07-13 15:55
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> ventas
[2026-07-13 15:55:02] >>> Iniciando proceso para tablero: ventas
    - [INCREMENTAL] Procesando en modo incremental
    - [INCREMENTAL] Activado - usando fechas reducidas
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: INFORME DE VENTAS [FUENTE: SAP]
    - [INCREMENTAL] Usando append a tabla existente
    - [DEDUP] Limpiadas 105 filas entre 2026-07-11 y 2026-07-13
    - LESA... 91 filas (incremental: 20260711 a 20260713)
    - RUTA6... 14 filas (incremental: 20260711 a 20260713)
    - OK INFORME DE VENTAS: 105 filas (2.5s)
  * Procesando query: Qy Asignaciones (OV + Ofertas) - Comercial [FUENTE: SAP]
    - [SKIP] no tiene configuracion incremental
  * Procesando query: PENDIENTES DE ENTREGA [FUENTE: SAP]
    - [SKIP] no tiene configuracion incremental

>>> FIN: 2026-07-13 15:55 | Duracion: 0m 8s
============================================================
```

---

## cron_transportes.log

Pipeline **transportes** incremental. SAP + export a Google Sheets y Excel a Drive.

**Tamaño:** 430 KB | **Líneas:** 8,465 | **Ejecuciones:** ~364

```
============================================================
>>> MODO INCREMENTAL ACTIVADO <<<

>>> INICIO: 2026-07-13 14:55
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> transportes
[2026-07-13 14:55:02] >>> Iniciando proceso para tablero: transportes
    - [INCREMENTAL] Procesando en modo incremental
    - [INCREMENTAL] Activado - usando fechas reducidas
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: Qy Asignaciones (OV sin Ofertas) - Logistica [FUENTE: SAP]
    - [SKIP] no tiene configuracion incremental
  * Procesando query: Informe de Remitos generados [FUENTE: SAP]
    - [INCREMENTAL] Usando append a tabla existente
    - [DEDUP] Limpiadas 184 filas entre 2026-07-11 y 2026-07-13
    - LESA... 151 filas (incremental: 20260711 a 20260713)
    - RUTA6... 33 filas (incremental: 20260711 a 20260713)
    - MELL... 2 filas (incremental: 20260711 a 20260713)
    - MMSA... 71 filas (incremental: 20260711 a 20260713)
    - OK Informe de Remitos generados: 257 filas (4.1s)
  * [EXPORT GSHEET] Qy Asignaciones (OV sin Ofertas) - Logistica
    - LESA... 2,188 filas / RUTA6... 555 filas
    - [GSHEET EXPORT] OK: logistica_asignaciones - 2,743 filas
  * [EXPORT EXCEL] Qy Asignaciones (OV sin Ofertas) - Logistica
    - [DRIVE EXPORT] Preparando Excel para tarifario_para_metabase...
    - [WARN] Drive fallo (403), guardando localmente...
    - [LOCAL] Guardado en: exports/drive/tarifario_para_metabase.xlsx

>>> FIN: 2026-07-13 14:55 | Duracion: 0m 13s
============================================================
```

---

## cron_vendedores.log

Pipeline **vendedores** completo. 5 queries SAP full load.

**Tamaño:** 516 KB | **Líneas:** 9,756 | **Ejecuciones:** ~360

```
============================================================

>>> INICIO: 2026-07-13 14:57
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> vendedores
[2026-07-13 14:57:02] >>> Iniciando proceso para tablero: vendedores
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: QY Informe de Ventas - Vendedores C/Pend [FUENTE: SAP]
    - Tabla → qy_informe_de_ventas_vendedores_c_pend
    - LESA... 61,693 filas / RUTA6... 4,176 filas
    - OK: 65,869 filas (13.5s)
  * Procesando query: Qy Contador de Ofertas Abiertas por Vendedor [FUENTE: SAP]
    - Tabla → qy_contador_de_ofertas_abiertas_por_vendedor
    - LESA... 13 filas / RUTA6... 4 filas
    - OK: 17 filas (2.2s)
  * Procesando query: Qy Facturacion (Vendedores) [FUENTE: SAP]
    - Tabla → qy_facturacion_vendedores
    - LESA... 162,891 filas / RUTA6... 10,716 filas
    - OK: 173,607 filas (17.4s)

>>> FIN: 2026-07-13 14:58 | Duracion: 0m 45s
============================================================
```

---

## cron_unificacion.log

Pipeline **unificacion** (unificación de clientes). 1 query SAP.

**Tamaño:** 211 KB | **Líneas:** 4,860 | **Ejecuciones:** ~360

```
============================================================

>>> INICIO: 2026-07-13 15:03
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> unificacion
[2026-07-13 15:03:02] >>> Iniciando proceso para tablero: unificacion
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: MetaBase: Unificacion UN / Vend / Clientes [FUENTE: SAP]
    - Tabla → metabase_unificacion_un_vend_clientes
    - LESA... 7,910 filas
    - MELL... 5,624 filas
    - MMSA... 6,701 filas
    - OK: 20,235 filas (3.8s)

>>> FIN: 2026-07-13 15:03 | Duracion: 0m 5s
============================================================
```

---

## cron_series.log

Pipeline **series_retenidas_y_en_proceso**. 1 query SAP full load.

**Tamaño:** 223 KB | **Líneas:** 4,680 | **Ejecuciones:** ~360

```
============================================================

>>> INICIO: 2026-07-13 15:04
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> series_retenidas_y_en_proceso
[2026-07-13 15:04:02] >>> Iniciando proceso para tablero: series_retenidas_y_en_proceso
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: Series retenidas y en proceso planta (test calidad) [FUENTE: SAP]
    - Tabla → series_retenidas_y_en_proceso_planta_test_calidad
    - LESA... 2,158 filas
    - RUTA6... 514 filas
    - OK: 2,672 filas (3.4s)

>>> FIN: 2026-07-13 15:04 | Duracion: 0m 5s
============================================================
```

---

## cron_repuestos.log

Pipeline **repuestos** full load. 5 queries SAP.

**Tamaño:** 442 KB | **Líneas:** 9,666 | **Ejecuciones:** ~358

```
============================================================

>>> INICIO: 2026-07-13 15:06
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> repuestos
[2026-07-13 15:06:02] >>> Iniciando proceso para tablero: repuestos
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: REPUESTOS_INFORME DE FACTURACION [FUENTE: SAP]
    - Tabla → FACTURACION
    - LESA... 47,257 filas / MMSA... 29,764 filas
    - OK: 77,021 filas (10.1s)
  * Procesando query: REPUESTOS_INFORME DE VENTAS [FUENTE: SAP]
    - Tabla → VENTAS
    - LESA... 96,142 filas / MMSA... 54,550 filas
    - OK: 150,692 filas (15.2s)
  * Procesando query: QY Stock UN Repuestos [FUENTE: SAP]
    - Tabla → STOCK_UN
    - LESA... 10 filas / MMSA... 6,089 filas
    - OK: 6,099 filas (2.3s)
  * Procesando query: PENDIENTES DE ENTREGA UN REPUESTOS [FUENTE: SAP]
    - Tabla → PENDIENTES_ENTREGA
    - LESA... 3,812 filas / MMSA... 1,972 filas
    - OK: 5,784 filas (2.7s)
  * Procesando query: STOCK x Almacen UN Repuestos [FUENTE: SAP]
    - Tabla → STOCK_ALMACEN
    - LESA... 21,770 filas / MMSA... 16,751 filas
    - OK: 38,521 filas (6.3s)

>>> FIN: 2026-07-13 15:06 | Duracion: 0m 38s
============================================================
```

---

## cron_crediticios.log

Pipeline **crediticios**. Exporta 3 queries SAP a Google Sheets.

**Tamaño:** 796 KB | **Líneas:** 16,969 | **Ejecuciones:** ~924

```
============================================================

>>> INICIO: 2026-07-01 11:39
----------------------------------------

>>> crediticios
[2026-07-01 11:39:02] >>> Iniciando proceso para tablero: crediticios
  * [EXPORT GSHEET] Procesando: Universo de Cobranzas [FUENTE: SAP]
    - LESA... 28,667 filas / RUTA6... 5,054 filas
    - MELL... 1,934 filas / MMSA... 10,703 filas
    - [GSHEET EXPORT] OK: 'Universo de Cobranzas...' actualizado con 46,358 filas.
  * [EXPORT GSHEET] Procesando: Informe Crediticio (XLSX) [FUENTE: SAP]
    - LESA... 25,340 filas / RUTA6... 253 filas
    - MELL... 20,945 filas / MMSA... 22,983 filas
    - [GSHEET EXPORT] OK: 'Informe Crediticio (XLSX)' actualizado con 69,521 filas.

>>> FIN: 2026-07-01 11:40 | Duracion: 1m 0s
============================================================
```

---

## cron_calidad.log

Pipeline **calidad** incremental. 3 queries SAP. Contiene errores conocidos (UndefinedColumn).

**Tamaño:** 418 KB | **Líneas:** 7,796 | **Ejecuciones:** ~346

```
============================================================
ERROR:lib.etl_sap:[ERROR] Fallo carga transaccional para Transferencias_de_motos_x_serie_al_almacen_1:
(psycopg2.errors.UndefinedColumn) column "DocDate" does not exist
LINE 1: ..." WHERE "DocDate" BETWEEN %(s)s AND %(e)s
>>> MODO INCREMENTAL ACTIVADO <<<

>>> INICIO: 2026-07-13 14:56
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> calidad
[2026-07-13 14:56:02] >>> Iniciando proceso para tablero: calidad
    - [INCREMENTAL] Procesando en modo incremental
    - [INCREMENTAL] Activado - usando fechas reducidas
  * Procesando query: Transferencias de motos x serie al almacen 1 (test) [FUENTE: SAP]
    - [INCREMENTAL] Usando append a tabla existente
    - [DEDUP] ERROR: column "DocDate" does not exist

>>> FIN: 2026-07-13 14:56 | Duracion: 0m 7s
============================================================
```

---

## cron_compras.log

Pipeline **compras** full load. 1 query SAP.

**Tamaño:** 201 KB | **Líneas:** 5,012 | **Ejecuciones:** ~358

```
============================================================

>>> INICIO: 2026-07-13 15:08
----------------------------------------
>>> Filtro de fuente para tablero: 'sap'


>>> compras
[2026-07-13 15:08:02] >>> Iniciando proceso para tablero: compras
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: Promedio dias Circuito Compras [FUENTE: SAP]
    - Tabla → Promedio_dias_Circuito_Compras
    - LESA... 5,864 filas / RUTA6... 827 filas
    - MELL... 38 filas / MMSA... 453 filas
    - OK: 7,182 filas (5.5s)

>>> FIN: 2026-07-13 15:08 | Duracion: 0m 7s
============================================================
```

---

## cron_asignaciones.log

Pipeline **asignaciones** full load. 1 query SAP.

**Tamaño:** 256 KB | **Líneas:** 5,952 | **Ejecuciones:** ~496

```
============================================================

>>> INICIO: 2026-07-10 13:46
----------------------------------------

>>> asignaciones
[2026-07-10 13:46:02] >>> Iniciando proceso para tablero: asignaciones
    - Sincronizando base de datos (limpiando tablas no deseadas)...
  * Procesando query: Qy Asignaciones (OV + Ofertas) [FUENTE: SAP]
    - Tabla → qy_asignaciones_ov_ofertas
    - LESA... 2,228 filas
    - RUTA6... 568 filas
    - OK: 2,796 filas (2.5s)

>>> FIN: 2026-07-10 13:46 | Duracion: 0m 4s
============================================================
```

---

## cron_biciscargapedidos.log

Pipeline **biciscargapedidos**. Exporta query SAP a Google Sheets.

**Tamaño:** 151 KB | **Líneas:** 3,444 | **Ejecuciones:** ~306

```
============================================================

>>> INICIO: 2026-07-14 17:37
----------------------------------------

>>> biciscargapedidos
[2026-07-14 17:37:02] >>> Iniciando proceso para tablero: biciscargapedidos
  * [EXPORT GSHEET] Procesando: Control Carga de Pedidos Bicis
    - MMSA... 34,555 filas
    - [GSHEET EXPORT] OK: 'Bicicletas-Control Carga de Pedidos' actualizado con 34,555 filas.

>>> FIN: 2026-07-14 17:37 | Duracion: 0m 23s
============================================================
```

---

## cron_carros.log

Pipeline **carros** incremental. API DEPC (pedidos Motomel).

**Tamaño:** 22 KB | **Líneas:** 600 | **Ejecuciones:** ~40

```
============================================================
>>> MODO INCREMENTAL ACTIVADO <<<

>>> INICIO: 2026-07-02 10:50
----------------------------------------
>>> Filtro de fuente para tablero: 'depc'


>>> carros
[2026-07-02 10:50:02] >>> Iniciando proceso para tablero: carros
    - [INCREMENTAL] Procesando en modo incremental
    - [INCREMENTAL] Modo incremental activado
  * Procesando query: Pedidos [FUENTE: DEPC]
    - Tabla → Pedidos
    - [INCREMENTAL] Pedidos: 2026-07-01 a 2026-07-02
    - [API DEPC] Descargando incremental desde 2026-07-01...
    - [API DEPC] Bloques a procesar: 1
    - [DEPC] BATCH 2026-07-01 al 2026-07-01: sin datos
    - [DEPC] Total: 0 registros
    - OK Pedidos: sin datos (0.9s)

>>> FIN: 2026-07-02 10:50 | Duracion: 0m 0s
============================================================
```

---

## cron_sheets.log

Pipeline Google Sheets completo. Procesa finanzas y contables desde Google Sheets a PostgreSQL.

**Tamaño:** 3.8 MB | **Líneas:** 87,411 | **Ejecuciones:** ~1,730

```
============================================================

>>> INICIO: 2026-07-01 11:42
----------------------------------------

>>> Filtrando por fuente: SHEETS
>>> Tableros a procesar: finanzas, contables

>>> finanzas
[2026-07-01 11:42:02] >>> Iniciando proceso para tablero: finanzas
  * Procesando query: Cartera [FUENTE: Sheets]
    - Tabla: Cartera (19 filas, 5.3s)
  * Procesando query: Resultado Financiero Lesa [FUENTE: Sheets]
    - Tabla: ResultadoFinancieroLesa (15 filas, 4.5s)
  * Procesando query: Resultado Financiero Magny [FUENTE: Sheets]
    - Tabla: ResultadoFinancieroMagny (2 filas, 4.5s)
  * Procesando query: Conciliacion [FUENTE: Sheets]
    - Tabla: Conciliacion (8 filas, 5.1s)
  * Procesando query: TC [FUENTE: Sheets]
    - Tabla: TC (1 filas, 4.6s)
  * Procesando query: Alycs [FUENTE: Sheets]
    - Tabla: Alycs (7 filas, 4.5s)
  * Procesando query: Compras [FUENTE: Sheets]
    - Tabla: Compras (1 filas, 4.7s)

>>> FIN: 2026-07-01 11:42 | Duracion: 0m 41s
============================================================
```

---

## cron_siomal.log

Pipeline **Siomaa** completo. Procesa patentamientos desde API Siomaa + tableros tiers y siomaavs.

**Tamaño:** 42 KB | **Líneas:** 997 | **Ejecuciones:** ~38

```
============================================================

>>> INICIO: 2026-07-03 00:00
----------------------------------------

>>> Filtrando por fuente: SIOMAA
>>> Tableros a procesar: siomaa, tiers, siomaavs

>>> siomaa
[2026-07-03 00:00:02] >>> Iniciando proceso para tablero: siomaa
  * Procesando query: Patentamientos [FUENTE: Siomaa]
    - [INCREMENTAL] Patentamientos: 2026-06-30 a 2026-07-03
    - [API SIOMAA] Descargando incremental desde 2026-06-30...
    - [SIOMAA] BATCH 2026-06-30 al 2026-07-02: 8,048 registros
    - [SIOMAA] Total: 8,048 registros
    - OK Patentamientos: 8,048 filas (9.5s)

>>> tiers
[2026-07-03 00:00:12] >>> Iniciando proceso para tablero: tiers
  * Procesando query: Patentamientos [FUENTE: Siomaa]
    - [DERIVADO] Leyendo desde siomaa.patentamientos (incremental)
    - OK Patentamientos: 8,048 filas (1.8s)

>>> siomaavs
[2026-07-03 00:00:14] >>> Iniciando proceso para tablero: siomaavs
  * Procesando query: PATENTAMIENTOS_VINNES_ENRIQUECIDA [FUENTE: Siomaa]
    - [DERIVADO] Leyendo desde siomaa.patentamientos (incremental)
    - [SIOMAAVS] Ejecutando enriquecimiento con VINNES...
    - OK PATENTAMIENTOS_VINNES_ENRIQUECIDA: 8,048 filas (1.9s)

>>> FIN: 2026-07-03 00:00 | Duracion: 0m 17s
============================================================
```

---

## cron_gestioncompras.log

Pipeline **gestioncompras**. Exporta query SAP a Google Sheets (DATOS_METABASE).

**Tamaño:** 276 KB | **Líneas:** 7,193 | **Ejecuciones:** ~588

```
============================================================

>>> INICIO: 2026-07-08 15:46
----------------------------------------

>>> gestioncompras
[2026-07-08 15:46:02] >>> Iniciando proceso para tablero: gestioncompras
  * [EXPORT GSHEET] Procesando: Promedio dias Circuito Compras
    - LESA... 5,818 filas / RUTA6... 805 filas
    - MELL... 38 filas / MMSA... 449 filas
    - [GSHEET EXPORT] OK: 'DATOS_METABASE' actualizado con 7,110 filas.

>>> FIN: 2026-07-08 15:46 | Duracion: 0m 6s
============================================================
```

---

## cron_transporteplanta.log

Pipeline **transporteplanta**. Exporta query SAP a Google Sheets (DATOS_METABASE).

**Tamaño:** 263 KB | **Líneas:** 6,535 | **Ejecuciones:** ~594

```
============================================================

>>> INICIO: 2026-07-08 12:14
----------------------------------------

>>> transporteplanta
[2026-07-08 12:14:02] >>> Iniciando proceso para tablero: transporteplanta
  * [EXPORT GSHEET] Procesando: Qy Asignaciones (OV sin Ofertas) - Logistica
    - LESA... 2,229 filas / RUTA6... 546 filas
    - [GSHEET EXPORT] OK: 'DATOS_METABASE' actualizado con 2,775 filas.

>>> FIN: 2026-07-08 12:14 | Duracion: 0m 6s
============================================================
```

---

## cron_stockmotos.log

Pipeline **stockmotos** (script independiente). Exporta Stock x Almacen Motos desde SAP a Google Drive como JSON.

**Tamaño:** 17 KB | **Líneas:** 304 | **Ejecuciones:** ~14

```
============================================================
[2026-07-21 12:05:02] >>> INICIO stockmotos
[2026-07-21 12:05:02]   Query SAP: Stock x Almacen Motos
[2026-07-21 12:05:02]   Folder Drive: 1AR8idFWifBnQEiCo16Hwlm68eVYpr6OI
[2026-07-21 12:05:02]   LESA... (1487 filas)
[2026-07-21 12:05:03]   RUTA6... (403 filas)
[2026-07-21 12:05:04]   [SKIP] MELL: query no encontrada
[2026-07-21 12:05:04]   [SKIP] MMSA: query no encontrada
[2026-07-21 12:05:04]   Total combinado: 1890 filas
    - [DRIVE JSON EXPORT] OK: Stock_x_Almacen_Motos.json - 1890 filas
[2026-07-21 12:05:07] >>> FIN stockmotos (5.2s)
============================================================
```

---

## cron_javi.log

Pipeline **javi** (CIFS/SMB). Exporta VINES de 4 marcas a archivos TXT en red local (SMB).

**Tamaño:** 23 KB | **Líneas:** 329 | **Ejecuciones:** ~5

```

>>> INICIO: 2026-07-21 14:26
----------------------------------------
>>> Filtro de fuente para tablero: 'cifs'


>>> javi
[2026-07-21 14:26:00] >>> Iniciando proceso para tablero: javi
  * Procesando query: VINES Benelli entre fechas TEST [FUENTE: CIFS]
    - LESA... 33,232 filas
    - [EXPORT CIFS] OK: //10.1.1.226/benelli/VINES.txt - 33,232 filas
    - OK: 33,232 filas (9.1s)
  * Procesando query: VINES Morbidelli entre fechas TEST [FUENTE: CIFS]
    - LESA... 35,196 filas
    - [EXPORT CIFS] OK: //10.1.1.226/benelli/VINES.txt - 35,196 filas
    - OK: 35,196 filas (1.9s)
  * Procesando query: VINES Motomel entre fechas TEST [FUENTE: CIFS]
    - LESA... 448,179 filas
    - [EXPORT CIFS] OK: //10.1.1.226/motomel/VINES.txt - 448,179 filas
    - OK: 448,179 filas (22.3s)
  * Procesando query: VINES Suzuki entre fechas TEST [FUENTE: CIFS]
    - LESA... 471,101 filas
    - [EXPORT CIFS] OK: //10.1.1.226/suzuki/VINES.txt - 471,101 filas
    - OK: 471,101 filas (3.1s)

>>> FIN: 2026-07-21 14:26 | Duracion: 0m 37s
----------------------------------------
```

---

## cron_finanzas.log

Pipeline **finanzas** (Google Sheets). 8 hojas desde un spreadsheet de finanzas.

**Tamaño:** 3.8 KB | **Líneas:** 87 | **Ejecuciones:** ~2

```
============================================================

>>> INICIO: 2026-07-21 14:19
----------------------------------------
>>> Filtro de fuente para tablero: 'sheets'


>>> finanzas
[2026-07-21 14:19:02] >>> Iniciando proceso para tablero: finanzas
  * Procesando query: Cartera [FUENTE: Sheets] → 19 filas (4.9s)
  * Procesando query: Resultado Financiero Lesa [FUENTE: Sheets] → 18 filas (4.7s)
  * Procesando query: Resultado Financiero Magny [FUENTE: Sheets] → 2 filas (5.5s)
  * Procesando query: Conciliacion [FUENTE: Sheets] → 21 filas (4.8s)
  * Procesando query: TC [FUENTE: Sheets] → 1 filas (4.7s)
  * Procesando query: Alycs [FUENTE: Sheets] → 7 filas (4.8s)
  * Procesando query: Compras [FUENTE: Sheets] → sin datos (4.6s)
  * Procesando query: Ventas-Caida [FUENTE: Sheets] → sin datos (6.1s)

>>> FIN: 2026-07-21 14:19 | Duracion: 0m 40s
============================================================
```

---

## Resumen

| Log | Tablero | Fuente | Tamaño | Ejecuciones |
|-----|---------|--------|--------|-------------|
| cron_scheduler.log | — | orquestador | 3.9 MB | cíclico |
| cron_inc.log | contables | SAP + GS + SQL Server | 18.8 MB | ~9,000 |
| cron_sap.log | todos SAP | SAP | 1.5 MB | ~116 |
| cron_sheets.log | finanzas, contables | Google Sheets | 3.8 MB | ~1,730 |
| cron_ventas.log | ventas | SAP | 443 KB | ~364 |
| cron_transportes.log | transportes | SAP + GS + SQLite | 430 KB | ~364 |
| cron_vendedores.log | vendedores | SAP | 516 KB | ~360 |
| cron_repuestos.log | repuestos | SAP | 442 KB | ~358 |
| cron_compras.log | compras | SAP | 201 KB | ~358 |
| cron_unificacion.log | unificacion | SAP | 211 KB | ~360 |
| cron_series.log | series_retenidas | SAP | 223 KB | ~360 |
| cron_calidad.log | calidad | SAP | 418 KB | ~346 |
| cron_asignaciones.log | asignaciones | SAP | 256 KB | ~496 |
| cron_crediticios.log | crediticios | SAP → GS | 796 KB | ~924 |
| cron_biciscargapedidos.log | biciscargapedidos | SAP → GS | 151 KB | ~306 |
| cron_gestioncompras.log | gestioncompras | SAP → GS | 276 KB | ~588 |
| cron_transporteplanta.log | transporteplanta | SAP → GS | 263 KB | ~594 |
| cron_carros.log | carros | DEPC API | 22 KB | ~40 |
| cron_siomal.log | siomaa, tiers, siomaavs | Siomaa API | 42 KB | ~38 |
| cron_stockmotos.log | stockmotos | SAP → Drive | 17 KB | ~14 |
| cron_javi.log | javi | CIFS/SMB | 23 KB | ~5 |
| cron_finanzas.log | finanzas | Google Sheets | 3.8 KB | ~2 |
