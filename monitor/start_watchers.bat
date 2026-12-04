#!/usr/bin/env bash
# ─── Watchers ETL Monitor — 192.168.83.15 ───
# Uso: bash start_watchers.bat
set -e

MONITOR_DIR="/srv/etl/monitor"
PYTHONPATH="/srv/etl/monitor/pylibs${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH
WEBHOOK_URL="${WEBHOOK_URL:-http://localhost:8002/webhook/etl-status}"
TAIL_RUNS=1

echo "=== ETL Monitor — Watchers ==="
echo "Servidor: 192.168.83.15"
echo "Directorio: $MONITOR_DIR"
echo "Webhook: $WEBHOOK_URL"
echo ""

# ── Limpiar watchers existentes ──
echo "[1/3] Limpiando watchers existentes..."
pkill -f "run_watcher.py" 2>/dev/null || true
sleep 1
echo "   ✓ Procesos anteriores terminados"
echo ""

# ── Iniciar watchers ──
echo "[2/3] Iniciando 36 watchers..."

start_watcher() {
  local fuente="$1"
  local log_file="$2"
  local log_watcher="$MONITOR_DIR/watcher_${fuente}.log"

  nohup python3 "$MONITOR_DIR/run_watcher.py" \
    --fuente "$fuente" \
    --log-file "$log_file" \
    --webhook-url "$WEBHOOK_URL" \
    --tail-runs "$TAIL_RUNS" \
    > "$log_watcher" 2>&1 &

  echo "   → ${fuente} (PID $!) → ${log_file}"
}

cd "$MONITOR_DIR"

start_watcher sap              "/srv/etl/cron_sap.log"
start_watcher sheets           "/srv/etl/cron_sheets.log"
start_watcher siomaa           "/srv/etl/cron_siomal.log"
start_watcher depc             "/srv/etl/cron_depc.log"
start_watcher sqlserver        "/srv/etl/cron_sqlserver.log"
start_watcher imrp             "/srv/etl/cron_imrp.log"
start_watcher sqlite           "/srv/etl/cron_sqlite.log"
start_watcher inc              "/srv/etl/cron_inc.log"
start_watcher asignaciones     "/srv/etl/cron_asignaciones.log"
start_watcher carros           "/srv/etl/cron_carros.log"
start_watcher contables_depc   "/srv/etl/cron_contables_depc.log"
start_watcher crediticios      "/srv/etl/cron_crediticios.log"
start_watcher gestioncompras   "/srv/etl/cron_gestioncompras.log"
start_watcher transporteplanta "/srv/etl/cron_transporteplanta.log"
start_watcher ventas           "/srv/etl/cron_ventas.log"
start_watcher transportes      "/srv/etl/cron_transportes.log"
start_watcher calidad          "/srv/etl/cron_calidad.log"
start_watcher vendedores       "/srv/etl/cron_vendedores.log"
start_watcher unificacion      "/srv/etl/cron_unificacion.log"
start_watcher series           "/srv/etl/cron_series.log"
start_watcher repuestos        "/srv/etl/cron_repuestos.log"
start_watcher compras          "/srv/etl/cron_compras.log"
start_watcher comex            "/srv/etl/cron_comex.log"
start_watcher biciscargapedidos "/srv/etl/cron_biciscargapedidos.log"
start_watcher bicicletas_datos "/srv/etl/cron_bicicletas_datos.log"
start_watcher stockmotos "/srv/etl/cron_stockmotos.log"
start_watcher javi "/srv/etl/cron_javi.log"
start_watcher bicicletas "/srv/etl/cron_bicicletas.log"
start_watcher lys "/srv/etl/cron_lys.log"
start_watcher tiers "/srv/etl/cron_tiers.log"
start_watcher vinnes "/srv/etl/cron_vinnes.log"
start_watcher siomaavs "/srv/etl/cron_siomaavs.log"
start_watcher maestros "/srv/etl/cron_maestros.log"
start_watcher control_stock "/srv/etl/cron_control_stock.log"
start_watcher ameller "/srv/etl/cron_ameller.log"
start_watcher dario_gomez "/srv/etl/cron_dario_gomez.log"

sleep 2
echo "   ✓ Todos los watchers lanzados"
echo ""

# ── Verificar ──
echo "[3/3] Verificando procesos..."
COUNT=$(ps aux | grep run_watcher | grep -v grep | wc -l)
echo "   → $COUNT watchers corriendo (esperados: 36)"

if [ "$COUNT" -ge 36 ]; then
  echo "=== ✅ $COUNT watchers corriendo ==="
  echo ""
  echo "Para ver logs: tail -f $MONITOR_DIR/watcher_{fuente}.log"
else
  echo "=== ⚠️  Solo $COUNT/36 watchers activos ==="
  echo "   Revisá errores:"
  echo "   for f in $MONITOR_DIR/watcher_*.log; do"
  echo "     echo \"--- \$f ---\"; tail -5 \"\$f\"; echo"
  echo "   done"
fi
