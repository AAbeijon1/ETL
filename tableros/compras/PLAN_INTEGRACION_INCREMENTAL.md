# Plan de Integración: Incremental SAP post-aprobación

## 1. Disparador
Cuando el equipo SAP confirme que agregaron los parámetros `[%0]`/`[%1]`
en las 19 queries listadas.

## 2. Verificación previa (por query)

Antes de tocar configs, verificar que el filtro funciona:

```bash
cd /srv/etl
python3 scripts/analyze_incremental.py
```

Confirmar que el output muestre `Parametros [%0]: True` para cada query
modificada por SAP.

También ejecutar manualmente con rango acotado para ver que responde rápido:

```bash
python3 main.py ventas sap
```

## 3. Aplicar configuración incremental

Ejecutar el script que agrega `incremental` a las queries que ahora tienen
`[%0]`/`[%1]`:

```bash
cd /srv/etl
python3 scripts/apply_incremental.py
```

Esto modifica los `config.json` de los tableros afectados:

| Tablero | Queries a aplicar |
|---------|-------------------|
| asignaciones | Qy Asignaciones (OV + Ofertas) |
| bicicletas | Ultimo Costo/Precios Bicicletas |
| calidad | Transferencias de motos x serie |
| compras | Promedio días Circuito Compras |
| contables | PENDIENTES DE ENTREGA |
| lys | Qy Asignaciones, Listado Ordendes, Informe Remitos |
| repuestos | FACTURACION, VENTAS, PENDIENTES |
| series_retenidas | Series retenidas planta |
| tiers | Detalle VINES, MKTG Ofertas |
| transportes | Qy Asignaciones, Informe Remitos |
| vendedores | Ventas, Asignaciones, Facturación, Ofertas |
| ventas | INFORME VENTAS, FACTURACION, PENDIENTES, Asignaciones, Stock |
| vinnes | Detalle VINES Entregados |

## 4. Ajustar cron

Cambiar la frecuencia del pipeline SAP:

```cron
# Estado actual: cada 30 min full load
*/30 * * * * cd /srv/etl && python3 main.py sap

# Nuevo esquema:
# Full load 1 vez al dia a las 6am
0 6 * * * cd /srv/etl && python3 main.py sap
# Incremental cada 5 min (solo queries con lookback)
*/5 * * * * cd /srv/etl && python3 main.py contables sap incremental
```

## 5. Verificación post-cambio

```bash
# Ver que las tablas tengan datos consistentes
python main_validador.py ventas

# Monitorear tiempo de ejecucion
tail -f /srv/etl/cron_sap.log

# Cada query deberia ejecutarse en < 5s (vs 30-90s antes)
```

## 6. Rollback

Si algo sale mal, los backups estan en:

```bash
/srv/etl/cache/config_backups/*_config_backup.json
```

Restaurar con:

```bash
cp cache/config_backups/ventas_config_backup.json tableros/ventas/config.json
```

Y revertir el cron al estado anterior.
