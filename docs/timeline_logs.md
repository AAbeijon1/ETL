# Timeline de Ejecución — ETL Scheduler

29 pipelines. El scheduler ejecuta **1 pipeline por tick de cron** (cada 60s).

---
## Leyenda

| Símbolo | Significado |
|---------|-------------|
| **Pri 1** | contables_inc — Siempre gana, ejecuta cada ~6 min |
| **Pri 2** | sheets, stockmotos, finanzas_sheets — Ejecutan en gaps |
| **Pri 3** | 18 pipelines — ~62 min de intervalo, deriva ~+3 min/h |
| **Pri 4** | sap_full — ~3 veces/día, bloquea el scheduler ~15 min |
| **Pri 5** | siomaa, carros — 1 vez/día, baja prioridad |

---
## Validación del modelo contra datos reales

Los valores base se calibraron con logs reales a las 05:xx y 14:xx del 2026-07-21:

| Pipeline | Real 05:xx | Real 14:xx | Modelo 05:xx | Modelo 14:xx | Error |
|----------|-----------|-----------|-------------|-------------|-------|
| calidad_inc | 05:01 | 14:28 | 05:01 | 14:28 | ✓ |
| vendedores_inc | 05:02 | 14:30 | 05:02 | 14:30 | ✓ |
| unificacion_inc | 05:05 | 14:32 | 05:05 | 14:32 | ✓ |
| series_inc | 05:06 | 14:34 | 05:06 | 14:34 | ✓ |
| repuestos_inc | 05:07 | 14:35 | 05:07 | 14:35 | ✓ |
| compras_inc | 05:09 | 14:37 | 05:09 | 14:37 | ✓ |
| transporteplanta | 05:11 | 14:38 | 05:11 | 14:38 | ✓ |
| gestioncompras | 05:12 | 14:41 | 05:12 | 14:41 | ✓ |
| asignaciones | 05:13 | 14:42 | 05:13 | 14:42 | ✓ |
| biciscargapedidos_inc | 05:14 | 14:43 | 05:14 | 14:43 | ✓ |
| crediticios | 05:50 | 14:05 | 05:50 | 14:05 | ✓ |
| ventas_inc | 05:55 | 14:25 | 05:55 | 14:26 | ✓ |
| transportes_inc | 05:59 | 14:26 | 05:59 | 14:30 | off by 4 |

---
## Cronograma minuto a minuto (24h)

### 00:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :01 | lys_inc | 3 | cron_lys.log | |
| :02 | tiers_inc | 3 | cron_tiers.log | |
| :02 | siomaa | 5 | cron_siomal.log | — ventana 00-06 |
| :03 | vinnes_inc | 3 | cron_vinnes.log | |
| :04 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :09 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :15 | carros | 5 | cron_carros.log | — horario variable |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :26 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :38 | ventas_inc | 3 | cron_ventas.log | |
| :39 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :42 | crediticios | 3 | cron_crediticios.log | |
| :42 | transportes_inc | 3 | cron_transportes.log | |
| :46 | calidad_inc | 3 | cron_calidad.log | |
| :46 | vendedores_inc | 3 | cron_vendedores.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | unificacion_inc | 3 | cron_unificacion.log | |
| :50 | series_inc | 3 | cron_series.log | |
| :52 | repuestos_inc | 3 | cron_repuestos.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :54 | sheets | 2 | cron_sheets.log | — ~32 min |
| :54 | compras_inc | 3 | cron_compras.log | |
| :56 | transporteplanta | 3 | cron_transporteplanta.log | |
| :56 | gestioncompras | 3 | cron_gestioncompras.log | |
| :57 | asignaciones | 3 | cron_asignaciones.log | |
| :58 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :59 | bicicletas_inc | 3 | cron_bicicletas.log | |

### 01:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | asignaciones | 3 | cron_asignaciones.log | |
| :01 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :02 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :04 | lys_inc | 3 | cron_lys.log | |
| :05 | tiers_inc | 3 | cron_tiers.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | vinnes_inc | 3 | cron_vinnes.log | |
| :07 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :07 | siomaa | 5 | cron_siomal.log | — ventana 00-06 |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :11 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :28 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :41 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :41 | ventas_inc | 3 | cron_ventas.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :43 | crediticios | 3 | cron_crediticios.log | |
| :45 | transportes_inc | 3 | cron_transportes.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | calidad_inc | 3 | cron_calidad.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | vendedores_inc | 3 | cron_vendedores.log | |
| :53 | unificacion_inc | 3 | cron_unificacion.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :54 | series_inc | 3 | cron_series.log | |
| :55 | repuestos_inc | 3 | cron_repuestos.log | |
| :56 | sheets | 2 | cron_sheets.log | — ~32 min |
| :57 | compras_inc | 3 | cron_compras.log | |
| :59 | transporteplanta | 3 | cron_transporteplanta.log | |
| :59 | gestioncompras | 3 | cron_gestioncompras.log | |

### 02:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | compras_inc | 3 | cron_compras.log | |
| :02 | transporteplanta | 3 | cron_transporteplanta.log | |
| :02 | gestioncompras | 3 | cron_gestioncompras.log | |
| :03 | asignaciones | 3 | cron_asignaciones.log | |
| :04 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :05 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :07 | lys_inc | 3 | cron_lys.log | |
| :08 | tiers_inc | 3 | cron_tiers.log | |
| :09 | vinnes_inc | 3 | cron_vinnes.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | siomaa | 5 | cron_siomal.log | — ventana 00-06 |
| :13 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :30 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :43 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :45 | crediticios | 3 | cron_crediticios.log | |
| :45 | ventas_inc | 3 | cron_ventas.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | transportes_inc | 3 | cron_transportes.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :52 | calidad_inc | 3 | cron_calidad.log | |
| :53 | vendedores_inc | 3 | cron_vendedores.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :56 | unificacion_inc | 3 | cron_unificacion.log | |
| :57 | series_inc | 3 | cron_series.log | |
| :58 | sheets | 2 | cron_sheets.log | — ~32 min |
| :58 | repuestos_inc | 3 | cron_repuestos.log | |

### 03:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | sheets | 2 | cron_sheets.log | — ~32 min |
| :00 | series_inc | 3 | cron_series.log | |
| :01 | repuestos_inc | 3 | cron_repuestos.log | |
| :03 | compras_inc | 3 | cron_compras.log | |
| :05 | transporteplanta | 3 | cron_transporteplanta.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | gestioncompras | 3 | cron_gestioncompras.log | |
| :07 | asignaciones | 3 | cron_asignaciones.log | |
| :08 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :09 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :11 | lys_inc | 3 | cron_lys.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | tiers_inc | 3 | cron_tiers.log | |
| :13 | vinnes_inc | 3 | cron_vinnes.log | |
| :14 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :15 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :17 | siomaa | 5 | cron_siomal.log | — ventana 00-06 |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :32 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :45 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :47 | crediticios | 3 | cron_crediticios.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | ventas_inc | 3 | cron_ventas.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :52 | transportes_inc | 3 | cron_transportes.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | calidad_inc | 3 | cron_calidad.log | |
| :56 | vendedores_inc | 3 | cron_vendedores.log | |
| :59 | unificacion_inc | 3 | cron_unificacion.log | |

### 04:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :02 | sheets | 2 | cron_sheets.log | — ~32 min |
| :02 | unificacion_inc | 3 | cron_unificacion.log | |
| :03 | series_inc | 3 | cron_series.log | |
| :04 | repuestos_inc | 3 | cron_repuestos.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | compras_inc | 3 | cron_compras.log | |
| :08 | transporteplanta | 3 | cron_transporteplanta.log | |
| :09 | gestioncompras | 3 | cron_gestioncompras.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | asignaciones | 3 | cron_asignaciones.log | |
| :11 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :14 | lys_inc | 3 | cron_lys.log | |
| :15 | tiers_inc | 3 | cron_tiers.log | |
| :16 | vinnes_inc | 3 | cron_vinnes.log | |
| :17 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :17 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :22 | siomaa | 5 | cron_siomal.log | — ventana 00-06 |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :34 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :37 | sap_full | 4 | cron_sap.log | — ~15 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :47 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | crediticios | 3 | cron_crediticios.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :52 | ventas_inc | 3 | cron_ventas.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :56 | transportes_inc | 3 | cron_transportes.log | |
| :58 | calidad_inc | 3 | cron_calidad.log | |
| :59 | vendedores_inc | 3 | cron_vendedores.log | |

### 05:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :01 | calidad_inc | 3 | cron_calidad.log | |
| :01 | javi_benelli | 3 | cron_javi.log | — ventana 5-6 |
| :02 | vendedores_inc | 3 | cron_vendedores.log | |
| :04 | sheets | 2 | cron_sheets.log | — ~32 min |
| :05 | unificacion_inc | 3 | cron_unificacion.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | series_inc | 3 | cron_series.log | |
| :07 | repuestos_inc | 3 | cron_repuestos.log | |
| :08 | javi_motomel | 3 | cron_javi.log | — ventana 5-6 |
| :09 | compras_inc | 3 | cron_compras.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :11 | transporteplanta | 3 | cron_transporteplanta.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | gestioncompras | 3 | cron_gestioncompras.log | |
| :13 | asignaciones | 3 | cron_asignaciones.log | |
| :14 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :15 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :15 | javi_suzuki | 3 | cron_javi.log | — ventana 5-6 |
| :17 | lys_inc | 3 | cron_lys.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | tiers_inc | 3 | cron_tiers.log | |
| :19 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :19 | vinnes_inc | 3 | cron_vinnes.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :20 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :27 | siomaa | 5 | cron_siomal.log | — ventana 00-06 |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :36 | sap_full | 4 | cron_sap.log | — ~15 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | crediticios | 3 | cron_crediticios.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | ventas_inc | 3 | cron_ventas.log | |
| :59 | transportes_inc | 3 | cron_transportes.log | |

### 06:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :01 | javi_morbidelli | 3 | cron_javi.log | — ventana 6-7 |
| :02 | transportes_inc | 3 | cron_transportes.log | |
| :04 | calidad_inc | 3 | cron_calidad.log | |
| :05 | vendedores_inc | 3 | cron_vendedores.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | sheets | 2 | cron_sheets.log | — ~32 min |
| :08 | unificacion_inc | 3 | cron_unificacion.log | |
| :09 | series_inc | 3 | cron_series.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | repuestos_inc | 3 | cron_repuestos.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | compras_inc | 3 | cron_compras.log | |
| :14 | transporteplanta | 3 | cron_transporteplanta.log | |
| :15 | gestioncompras | 3 | cron_gestioncompras.log | |
| :16 | asignaciones | 3 | cron_asignaciones.log | |
| :17 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :20 | lys_inc | 3 | cron_lys.log | |
| :21 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :21 | tiers_inc | 3 | cron_tiers.log | |
| :22 | vinnes_inc | 3 | cron_vinnes.log | |
| :23 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :33 | sap_full | 4 | cron_sap.log | — ~15 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :38 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :51 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :52 | crediticios | 3 | cron_crediticios.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :58 | ventas_inc | 3 | cron_ventas.log | |

### 07:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :02 | ventas_inc | 3 | cron_ventas.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | transportes_inc | 3 | cron_transportes.log | |
| :07 | calidad_inc | 3 | cron_calidad.log | |
| :08 | sheets | 2 | cron_sheets.log | — ~32 min |
| :08 | vendedores_inc | 3 | cron_vendedores.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :11 | unificacion_inc | 3 | cron_unificacion.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | series_inc | 3 | cron_series.log | |
| :13 | repuestos_inc | 3 | cron_repuestos.log | |
| :15 | compras_inc | 3 | cron_compras.log | |
| :17 | transporteplanta | 3 | cron_transporteplanta.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | gestioncompras | 3 | cron_gestioncompras.log | |
| :19 | asignaciones | 3 | cron_asignaciones.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :20 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :21 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :23 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :23 | lys_inc | 3 | cron_lys.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :24 | tiers_inc | 3 | cron_tiers.log | |
| :25 | vinnes_inc | 3 | cron_vinnes.log | |
| :26 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :33 | sap_full | 4 | cron_sap.log | — ~15 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :53 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :53 | crediticios | 3 | cron_crediticios.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |

### 08:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :05 | ventas_inc | 3 | cron_ventas.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :09 | transportes_inc | 3 | cron_transportes.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | sheets | 2 | cron_sheets.log | — ~32 min |
| :10 | calidad_inc | 3 | cron_calidad.log | |
| :11 | vendedores_inc | 3 | cron_vendedores.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :14 | unificacion_inc | 3 | cron_unificacion.log | |
| :15 | series_inc | 3 | cron_series.log | |
| :16 | repuestos_inc | 3 | cron_repuestos.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | compras_inc | 3 | cron_compras.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :20 | transporteplanta | 3 | cron_transporteplanta.log | |
| :22 | gestioncompras | 3 | cron_gestioncompras.log | |
| :22 | carros | 5 | cron_carros.log | — horario variable |
| :23 | asignaciones | 3 | cron_asignaciones.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :24 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :25 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :25 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :27 | lys_inc | 3 | cron_lys.log | |
| :28 | tiers_inc | 3 | cron_tiers.log | |
| :29 | vinnes_inc | 3 | cron_vinnes.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :30 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :42 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :55 | crediticios | 3 | cron_crediticios.log | |

### 09:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :09 | ventas_inc | 3 | cron_ventas.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | sheets | 2 | cron_sheets.log | — ~32 min |
| :13 | calidad_inc | 3 | cron_calidad.log | |
| :13 | transportes_inc | 3 | cron_transportes.log | |
| :14 | vendedores_inc | 3 | cron_vendedores.log | |
| :17 | unificacion_inc | 3 | cron_unificacion.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | series_inc | 3 | cron_series.log | |
| :19 | repuestos_inc | 3 | cron_repuestos.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :21 | compras_inc | 3 | cron_compras.log | |
| :23 | transporteplanta | 3 | cron_transporteplanta.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :25 | gestioncompras | 3 | cron_gestioncompras.log | |
| :26 | asignaciones | 3 | cron_asignaciones.log | |
| :27 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :27 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :28 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :30 | lys_inc | 3 | cron_lys.log | |
| :31 | tiers_inc | 3 | cron_tiers.log | |
| :32 | vinnes_inc | 3 | cron_vinnes.log | |
| :33 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :44 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :57 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :57 | crediticios | 3 | cron_crediticios.log | |

### 10:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | ventas_inc | 3 | cron_ventas.log | |
| :14 | sheets | 2 | cron_sheets.log | — ~32 min |
| :16 | calidad_inc | 3 | cron_calidad.log | |
| :16 | transportes_inc | 3 | cron_transportes.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | vendedores_inc | 3 | cron_vendedores.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :20 | unificacion_inc | 3 | cron_unificacion.log | |
| :22 | series_inc | 3 | cron_series.log | |
| :22 | repuestos_inc | 3 | cron_repuestos.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :24 | compras_inc | 3 | cron_compras.log | |
| :26 | transporteplanta | 3 | cron_transporteplanta.log | |
| :28 | gestioncompras | 3 | cron_gestioncompras.log | |
| :29 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :29 | asignaciones | 3 | cron_asignaciones.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :30 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :31 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :33 | lys_inc | 3 | cron_lys.log | |
| :34 | tiers_inc | 3 | cron_tiers.log | |
| :35 | vinnes_inc | 3 | cron_vinnes.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :46 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :58 | crediticios | 3 | cron_crediticios.log | |
| :59 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |

### 11:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | crediticios | 3 | cron_crediticios.log | |
| :01 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | carros | 5 | cron_carros.log | — horario variable |
| :15 | ventas_inc | 3 | cron_ventas.log | |
| :16 | sheets | 2 | cron_sheets.log | — ~32 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :19 | calidad_inc | 3 | cron_calidad.log | |
| :19 | transportes_inc | 3 | cron_transportes.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :21 | vendedores_inc | 3 | cron_vendedores.log | |
| :23 | unificacion_inc | 3 | cron_unificacion.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :25 | series_inc | 3 | cron_series.log | |
| :26 | repuestos_inc | 3 | cron_repuestos.log | |
| :28 | compras_inc | 3 | cron_compras.log | |
| :29 | transporteplanta | 3 | cron_transporteplanta.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :31 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :31 | gestioncompras | 3 | cron_gestioncompras.log | |
| :32 | asignaciones | 3 | cron_asignaciones.log | |
| :33 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :34 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | lys_inc | 3 | cron_lys.log | |
| :37 | tiers_inc | 3 | cron_tiers.log | |
| :38 | vinnes_inc | 3 | cron_vinnes.log | |
| :39 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |

### 12:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :02 | crediticios | 3 | cron_crediticios.log | |
| :03 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | sheets | 2 | cron_sheets.log | — ~32 min |
| :19 | ventas_inc | 3 | cron_ventas.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :22 | calidad_inc | 3 | cron_calidad.log | |
| :23 | transportes_inc | 3 | cron_transportes.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :24 | vendedores_inc | 3 | cron_vendedores.log | |
| :26 | unificacion_inc | 3 | cron_unificacion.log | |
| :28 | series_inc | 3 | cron_series.log | |
| :29 | repuestos_inc | 3 | cron_repuestos.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :31 | compras_inc | 3 | cron_compras.log | |
| :32 | transporteplanta | 3 | cron_transporteplanta.log | |
| :33 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :34 | gestioncompras | 3 | cron_gestioncompras.log | |
| :35 | asignaciones | 3 | cron_asignaciones.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :37 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :39 | lys_inc | 3 | cron_lys.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | tiers_inc | 3 | cron_tiers.log | |
| :41 | vinnes_inc | 3 | cron_vinnes.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :42 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :58 | sap_full | 4 | cron_sap.log | — ~15 min |

### 13:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :04 | crediticios | 3 | cron_crediticios.log | |
| :05 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :20 | sheets | 2 | cron_sheets.log | — ~32 min |
| :22 | ventas_inc | 3 | cron_ventas.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :25 | calidad_inc | 3 | cron_calidad.log | |
| :26 | transportes_inc | 3 | cron_transportes.log | |
| :27 | vendedores_inc | 3 | cron_vendedores.log | |
| :29 | unificacion_inc | 3 | cron_unificacion.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :31 | series_inc | 3 | cron_series.log | |
| :32 | repuestos_inc | 3 | cron_repuestos.log | |
| :34 | compras_inc | 3 | cron_compras.log | |
| :35 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :35 | transporteplanta | 3 | cron_transporteplanta.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :38 | gestioncompras | 3 | cron_gestioncompras.log | |
| :39 | asignaciones | 3 | cron_asignaciones.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :41 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :43 | lys_inc | 3 | cron_lys.log | |
| :44 | tiers_inc | 3 | cron_tiers.log | |
| :45 | vinnes_inc | 3 | cron_vinnes.log | |
| :46 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :52 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | sap_full | 4 | cron_sap.log | — ~15 min |

### 14:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :05 | crediticios | 3 | cron_crediticios.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :07 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :22 | sheets | 2 | cron_sheets.log | — ~32 min |
| :22 | carros | 5 | cron_carros.log | — horario variable |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :26 | ventas_inc | 3 | cron_ventas.log | |
| :28 | calidad_inc | 3 | cron_calidad.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :30 | vendedores_inc | 3 | cron_vendedores.log | |
| :30 | transportes_inc | 3 | cron_transportes.log | |
| :32 | unificacion_inc | 3 | cron_unificacion.log | |
| :34 | series_inc | 3 | cron_series.log | |
| :35 | repuestos_inc | 3 | cron_repuestos.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :37 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :37 | compras_inc | 3 | cron_compras.log | |
| :38 | transporteplanta | 3 | cron_transporteplanta.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :41 | gestioncompras | 3 | cron_gestioncompras.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :42 | asignaciones | 3 | cron_asignaciones.log | |
| :43 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :44 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :46 | lys_inc | 3 | cron_lys.log | |
| :47 | tiers_inc | 3 | cron_tiers.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | vinnes_inc | 3 | cron_vinnes.log | |
| :49 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :53 | sap_full | 4 | cron_sap.log | — ~15 min |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :54 | sheets | 2 | cron_sheets.log | — 2ª ejec |

### 15:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :07 | crediticios | 3 | cron_crediticios.log | |
| :09 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :24 | sheets | 2 | cron_sheets.log | — ~32 min |
| :29 | ventas_inc | 3 | cron_ventas.log | |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :31 | calidad_inc | 3 | cron_calidad.log | |
| :33 | vendedores_inc | 3 | cron_vendedores.log | |
| :33 | transportes_inc | 3 | cron_transportes.log | |
| :35 | unificacion_inc | 3 | cron_unificacion.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :37 | series_inc | 3 | cron_series.log | |
| :38 | repuestos_inc | 3 | cron_repuestos.log | |
| :39 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | compras_inc | 3 | cron_compras.log | |
| :41 | transporteplanta | 3 | cron_transporteplanta.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :44 | gestioncompras | 3 | cron_gestioncompras.log | |
| :45 | asignaciones | 3 | cron_asignaciones.log | |
| :46 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :47 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | lys_inc | 3 | cron_lys.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | tiers_inc | 3 | cron_tiers.log | |
| :51 | vinnes_inc | 3 | cron_vinnes.log | |
| :52 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :56 | sheets | 2 | cron_sheets.log | — 2ª ejec |

### 16:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :09 | crediticios | 3 | cron_crediticios.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :11 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :26 | sheets | 2 | cron_sheets.log | — ~32 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :32 | ventas_inc | 3 | cron_ventas.log | |
| :34 | calidad_inc | 3 | cron_calidad.log | |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | vendedores_inc | 3 | cron_vendedores.log | |
| :36 | transportes_inc | 3 | cron_transportes.log | |
| :38 | unificacion_inc | 3 | cron_unificacion.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | series_inc | 3 | cron_series.log | |
| :41 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :41 | repuestos_inc | 3 | cron_repuestos.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :43 | compras_inc | 3 | cron_compras.log | |
| :44 | transporteplanta | 3 | cron_transporteplanta.log | |
| :47 | gestioncompras | 3 | cron_gestioncompras.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | asignaciones | 3 | cron_asignaciones.log | |
| :49 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :52 | lys_inc | 3 | cron_lys.log | |
| :53 | tiers_inc | 3 | cron_tiers.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :54 | vinnes_inc | 3 | cron_vinnes.log | |
| :55 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :58 | sheets | 2 | cron_sheets.log | — 2ª ejec |

### 17:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | crediticios | 3 | cron_crediticios.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :13 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :28 | sheets | 2 | cron_sheets.log | — ~32 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | ventas_inc | 3 | cron_ventas.log | |
| :37 | calidad_inc | 3 | cron_calidad.log | |
| :39 | vendedores_inc | 3 | cron_vendedores.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | transportes_inc | 3 | cron_transportes.log | |
| :41 | unificacion_inc | 3 | cron_unificacion.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :43 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :43 | series_inc | 3 | cron_series.log | |
| :44 | repuestos_inc | 3 | cron_repuestos.log | |
| :46 | compras_inc | 3 | cron_compras.log | |
| :47 | transporteplanta | 3 | cron_transporteplanta.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | gestioncompras | 3 | cron_gestioncompras.log | |
| :51 | asignaciones | 3 | cron_asignaciones.log | |
| :52 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :53 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | lys_inc | 3 | cron_lys.log | |
| :56 | tiers_inc | 3 | cron_tiers.log | |
| :57 | vinnes_inc | 3 | cron_vinnes.log | |
| :58 | siomaavs_inc | 3 | cron_siomaavs.log | |

### 18:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | tiers_inc | 3 | cron_tiers.log | |
| :01 | vinnes_inc | 3 | cron_vinnes.log | |
| :02 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :02 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | crediticios | 3 | cron_crediticios.log | |
| :15 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :30 | sheets | 2 | cron_sheets.log | — ~32 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :39 | ventas_inc | 3 | cron_ventas.log | |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | calidad_inc | 3 | cron_calidad.log | |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :42 | vendedores_inc | 3 | cron_vendedores.log | |
| :43 | transportes_inc | 3 | cron_transportes.log | |
| :44 | unificacion_inc | 3 | cron_unificacion.log | |
| :45 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :46 | series_inc | 3 | cron_series.log | |
| :47 | repuestos_inc | 3 | cron_repuestos.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | compras_inc | 3 | cron_compras.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | transporteplanta | 3 | cron_transporteplanta.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :54 | gestioncompras | 3 | cron_gestioncompras.log | |
| :55 | asignaciones | 3 | cron_asignaciones.log | |
| :56 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :57 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :59 | lys_inc | 3 | cron_lys.log | |

### 19:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :02 | lys_inc | 3 | cron_lys.log | |
| :03 | tiers_inc | 3 | cron_tiers.log | |
| :04 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :04 | vinnes_inc | 3 | cron_vinnes.log | |
| :05 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :14 | crediticios | 3 | cron_crediticios.log | |
| :17 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :32 | sheets | 2 | cron_sheets.log | — ~32 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :43 | calidad_inc | 3 | cron_calidad.log | |
| :43 | ventas_inc | 3 | cron_ventas.log | |
| :45 | vendedores_inc | 3 | cron_vendedores.log | |
| :47 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :47 | unificacion_inc | 3 | cron_unificacion.log | |
| :47 | transportes_inc | 3 | cron_transportes.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | series_inc | 3 | cron_series.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | repuestos_inc | 3 | cron_repuestos.log | |
| :52 | compras_inc | 3 | cron_compras.log | |
| :53 | transporteplanta | 3 | cron_transporteplanta.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :57 | gestioncompras | 3 | cron_gestioncompras.log | |
| :58 | asignaciones | 3 | cron_asignaciones.log | |
| :59 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |

### 20:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | gestioncompras | 3 | cron_gestioncompras.log | |
| :01 | asignaciones | 3 | cron_asignaciones.log | |
| :02 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :03 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :05 | lys_inc | 3 | cron_lys.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :06 | tiers_inc | 3 | cron_tiers.log | |
| :07 | vinnes_inc | 3 | cron_vinnes.log | |
| :08 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :16 | crediticios | 3 | cron_crediticios.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :19 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :34 | sheets | 2 | cron_sheets.log | — ~32 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :41 | carros | 5 | cron_carros.log | — horario variable |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :46 | calidad_inc | 3 | cron_calidad.log | |
| :46 | ventas_inc | 3 | cron_ventas.log | |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | vendedores_inc | 3 | cron_vendedores.log | |
| :49 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :50 | unificacion_inc | 3 | cron_unificacion.log | |
| :50 | transportes_inc | 3 | cron_transportes.log | |
| :52 | series_inc | 3 | cron_series.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :54 | repuestos_inc | 3 | cron_repuestos.log | |
| :56 | compras_inc | 3 | cron_compras.log | |
| :56 | transporteplanta | 3 | cron_transporteplanta.log | |

### 21:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :03 | gestioncompras | 3 | cron_gestioncompras.log | |
| :04 | asignaciones | 3 | cron_asignaciones.log | |
| :05 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :08 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :08 | lys_inc | 3 | cron_lys.log | |
| :09 | tiers_inc | 3 | cron_tiers.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | vinnes_inc | 3 | cron_vinnes.log | |
| :11 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :17 | crediticios | 3 | cron_crediticios.log | |
| :17 | sap_full | 4 | cron_sap.log | — ~15 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :21 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :36 | sheets | 2 | cron_sheets.log | — ~32 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :49 | calidad_inc | 3 | cron_calidad.log | |
| :49 | ventas_inc | 3 | cron_ventas.log | |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :51 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :52 | vendedores_inc | 3 | cron_vendedores.log | |
| :53 | unificacion_inc | 3 | cron_unificacion.log | |
| :53 | transportes_inc | 3 | cron_transportes.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :56 | series_inc | 3 | cron_series.log | |
| :57 | repuestos_inc | 3 | cron_repuestos.log | |
| :59 | compras_inc | 3 | cron_compras.log | |
| :59 | transporteplanta | 3 | cron_transporteplanta.log | |

### 22:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | repuestos_inc | 3 | cron_repuestos.log | |
| :02 | compras_inc | 3 | cron_compras.log | |
| :02 | transporteplanta | 3 | cron_transporteplanta.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :06 | gestioncompras | 3 | cron_gestioncompras.log | |
| :07 | asignaciones | 3 | cron_asignaciones.log | |
| :08 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :09 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :11 | lys_inc | 3 | cron_lys.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | tiers_inc | 3 | cron_tiers.log | |
| :13 | vinnes_inc | 3 | cron_vinnes.log | |
| :14 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :14 | sap_full | 4 | cron_sap.log | — ~15 min |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :19 | crediticios | 3 | cron_crediticios.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :23 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :38 | sheets | 2 | cron_sheets.log | — ~32 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :52 | calidad_inc | 3 | cron_calidad.log | |
| :53 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :53 | ventas_inc | 3 | cron_ventas.log | |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | vendedores_inc | 3 | cron_vendedores.log | |
| :56 | unificacion_inc | 3 | cron_unificacion.log | |
| :57 | transportes_inc | 3 | cron_transportes.log | |
| :59 | series_inc | 3 | cron_series.log | |

### 23:00

| Min | Pipeline | Pri | Log | Notas |
|-----|----------|-----|-----|-------|
| :00 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :00 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :00 | transportes_inc | 3 | cron_transportes.log | |
| :02 | series_inc | 3 | cron_series.log | |
| :03 | repuestos_inc | 3 | cron_repuestos.log | |
| :05 | compras_inc | 3 | cron_compras.log | |
| :05 | transporteplanta | 3 | cron_transporteplanta.log | |
| :06 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :10 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :10 | gestioncompras | 3 | cron_gestioncompras.log | |
| :11 | asignaciones | 3 | cron_asignaciones.log | |
| :12 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :12 | sheets | 2 | cron_sheets.log | — 2ª ejec |
| :12 | biciscargapedidos_inc | 3 | cron_biciscargapedidos.log | |
| :13 | bicicletas_inc | 3 | cron_bicicletas.log | |
| :13 | sap_full | 4 | cron_sap.log | — ~15 min |
| :15 | lys_inc | 3 | cron_lys.log | |
| :16 | tiers_inc | 3 | cron_tiers.log | |
| :17 | vinnes_inc | 3 | cron_vinnes.log | |
| :18 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :18 | siomaavs_inc | 3 | cron_siomaavs.log | |
| :20 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :21 | crediticios | 3 | cron_crediticios.log | |
| :24 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :25 | finanzas_sheets | 2 | cron_finanzas.log | — 2ª ejec |
| :30 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :30 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :36 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :40 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :40 | sheets | 2 | cron_sheets.log | — ~32 min |
| :42 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :48 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :50 | stockmotos | 2 | cron_stockmotos.log | — cada 10 min |
| :54 | contables_inc | 1 | cron_inc.log | — cada 6 min |
| :55 | finanzas_sheets | 2 | cron_finanzas.log | — ~30 min |
| :55 | calidad_inc | 3 | cron_calidad.log | |
| :56 | ventas_inc | 3 | cron_ventas.log | |
| :58 | vendedores_inc | 3 | cron_vendedores.log | |
| :59 | unificacion_inc | 3 | cron_unificacion.log | |

---
## Tabla de deriva — Pipelines Pri 3

Pipeline | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| calidad_inc | :46 | :49 | :52 | :55 | :58 | :01 | :04 | :07 | :10 | :13 | :16 | :19 | :22 | :25 | :28 | :31 | :34 | :37 | :40 | :43 | :46 | :49 | :52 | :55 |
| vendedores_inc | :46 | :50 | :53 | :56 | :59 | :02 | :05 | :08 | :11 | :14 | :18 | :21 | :24 | :27 | :30 | :33 | :36 | :39 | :42 | :45 | :48 | :52 | :55 | :58 |
| unificacion_inc | :50 | :53 | :56 | :59 | :02 | :05 | :08 | :11 | :14 | :17 | :20 | :23 | :26 | :29 | :32 | :35 | :38 | :41 | :44 | :47 | :50 | :53 | :56 | :59 |
| series_inc | :50 | :54 | :57 | :00 | :03 | :06 | :09 | :12 | :15 | :18 | :22 | :25 | :28 | :31 | :34 | :37 | :40 | :43 | :46 | :49 | :52 | :56 | :59 | :02 |
| repuestos_inc | :52 | :55 | :58 | :01 | :04 | :07 | :10 | :13 | :16 | :19 | :22 | :26 | :29 | :32 | :35 | :38 | :41 | :44 | :47 | :50 | :54 | :57 | :00 | :03 |
| compras_inc | :54 | :57 | :00 | :03 | :06 | :09 | :12 | :15 | :18 | :21 | :24 | :28 | :31 | :34 | :37 | :40 | :43 | :46 | :49 | :52 | :56 | :59 | :02 | :05 |
| transporteplanta | :56 | :59 | :02 | :05 | :08 | :11 | :14 | :17 | :20 | :23 | :26 | :29 | :32 | :35 | :38 | :41 | :44 | :47 | :50 | :53 | :56 | :59 | :02 | :05 |
| gestioncompras | :56 | :59 | :02 | :06 | :09 | :12 | :15 | :18 | :22 | :25 | :28 | :31 | :34 | :38 | :41 | :44 | :47 | :50 | :54 | :57 | :00 | :03 | :06 | :10 |
| asignaciones | :57 | :00 | :03 | :07 | :10 | :13 | :16 | :19 | :23 | :26 | :29 | :32 | :35 | :39 | :42 | :45 | :48 | :51 | :55 | :58 | :01 | :04 | :07 | :11 |
| biciscargapedidos_inc | :58 | :01 | :04 | :08 | :11 | :14 | :17 | :20 | :24 | :27 | :30 | :33 | :36 | :40 | :43 | :46 | :49 | :52 | :56 | :59 | :02 | :05 | :08 | :12 |
| bicicletas_inc | :59 | :02 | :05 | :09 | :12 | :15 | :18 | :21 | :25 | :28 | :31 | :34 | :37 | :41 | :44 | :47 | :50 | :53 | :57 | :00 | :03 | :06 | :09 | :13 |
| lys_inc | :01 | :04 | :07 | :11 | :14 | :17 | :20 | :23 | :27 | :30 | :33 | :36 | :39 | :43 | :46 | :49 | :52 | :55 | :59 | :02 | :05 | :08 | :11 | :15 |
| tiers_inc | :02 | :05 | :08 | :12 | :15 | :18 | :21 | :24 | :28 | :31 | :34 | :37 | :40 | :44 | :47 | :50 | :53 | :56 | :00 | :03 | :06 | :09 | :12 | :16 |
| vinnes_inc | :03 | :06 | :09 | :13 | :16 | :19 | :22 | :25 | :29 | :32 | :35 | :38 | :41 | :45 | :48 | :51 | :54 | :57 | :01 | :04 | :07 | :10 | :13 | :17 |
| siomaavs_inc | :04 | :07 | :10 | :14 | :17 | :20 | :23 | :26 | :30 | :33 | :36 | :39 | :42 | :46 | :49 | :52 | :55 | :58 | :02 | :05 | :08 | :11 | :14 | :18 |
| crediticios | :42 | :43 | :45 | :47 | :48 | :50 | :52 | :53 | :55 | :57 | :58 | :00 | :02 | :04 | :05 | :07 | :09 | :10 | :12 | :14 | :16 | :17 | :19 | :21 |
| ventas_inc | :38 | :41 | :45 | :48 | :52 | :55 | :58 | :02 | :05 | :09 | :12 | :15 | :19 | :22 | :26 | :29 | :32 | :36 | :39 | :43 | :46 | :49 | :53 | :56 |
| transportes_inc | :42 | :45 | :49 | :52 | :56 | :59 | :02 | :06 | :09 | :13 | :16 | :19 | :23 | :26 | :30 | :33 | :36 | :40 | :43 | :47 | :50 | :53 | :57 | :00 |

---
## Resumen por pipeline

| Pipeline | Pri | Intervalo | Ejec/día | Ventana | Log |
|----------|-----|-----------|----------|---------|-----|
| contables_inc | 1 | 5 min | ~240 | 24h | cron_inc.log |
| sheets | 2 | 30 min | ~45 | 24h | cron_sheets.log |
| stockmotos | 2 | 10 min | ~144 | 24h | cron_stockmotos.log |
| finanzas_sheets | 2 | 30 min | ~45 | 24h | cron_finanzas.log |
| calidad_inc | 3 | ~62 min | ~23 | 24h | cron_calidad.log |
| vendedores_inc | 3 | ~62 min | ~23 | 24h | cron_vendedores.log |
| unificacion_inc | 3 | ~62 min | ~23 | 24h | cron_unificacion.log |
| series_inc | 3 | ~62 min | ~23 | 24h | cron_series.log |
| repuestos_inc | 3 | ~62 min | ~23 | 24h | cron_repuestos.log |
| compras_inc | 3 | ~62 min | ~23 | 24h | cron_compras.log |
| transporteplanta | 3 | ~62 min | ~23 | 24h | cron_transporteplanta.log |
| gestioncompras | 3 | ~62 min | ~23 | 24h | cron_gestioncompras.log |
| asignaciones | 3 | ~62 min | ~23 | 24h | cron_asignaciones.log |
| biciscargapedidos_inc | 3 | ~62 min | ~23 | 24h | cron_biciscargapedidos.log |
| bicicletas_inc | 3 | ~62 min | ~23 | 24h | cron_bicicletas.log |
| lys_inc | 3 | ~62 min | ~23 | 24h | cron_lys.log |
| tiers_inc | 3 | ~62 min | ~23 | 24h | cron_tiers.log |
| vinnes_inc | 3 | ~62 min | ~23 | 24h | cron_vinnes.log |
| siomaavs_inc | 3 | ~62 min | ~23 | 24h | cron_siomaavs.log |
| crediticios | 3 | ~62 min | ~23 | 24h | cron_crediticios.log |
| ventas_inc | 3 | ~62 min | ~23 | 24h | cron_ventas.log |
| transportes_inc | 3 | ~62 min | ~23 | 24h | cron_transportes.log |
| javi_benelli | 3 | 24h | ~1 | 05-06 | cron_javi.log |
| javi_motomel | 3 | 24h | ~1 | 05-06 | cron_javi.log |
| javi_suzuki | 3 | 24h | ~1 | 05-06 | cron_javi.log |
| javi_morbidelli | 3 | 24h | ~1 | 06-07 | cron_javi.log |
| sap_full | 4 | ~8h | ~3 | 24h | cron_sap.log |
| siomaa | 5 | 24h | ~1 | 00-06 | cron_siomal.log |
| carros | 5 | 24h | ~1 | 24h | cron_carros.log |

---
## Notas

- **Deriva**: Cada ciclo Pri 3 se desplaza ~2-3 min por la acumulación de ejecuciones. Se reinicia cuando el scheduler se detiene.
- **sap_full**: Bloquea el scheduler ~15 min mientras corre. Ningún otro pipeline se ejecuta durante ese tiempo.
- **crediticios**: Tarda ~60s, el doble que la mayoría. Contribuye más a la deriva general.
- **Nuevos**: bicicletas, lys, tiers, vinnes, siomaavs se agregaron recientemente, sin datos históricos de deriva. Se estiman por posición en SCHEDULE.
- **Ventana 00-06**: siomaa solo corre si el scheduler está activo. Si se reinicia a las 02:00, puede correr más tarde dentro de la ventana.
- **Ventana 05-07**: javi_* corre una vez al día en su ventana. Si no entra por alta prioridad de otros, se posterpa al día siguiente.