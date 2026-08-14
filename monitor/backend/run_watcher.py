#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path
from dotenv import load_dotenv
from watchers import WATCHERS

dotenv_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path)

parser = argparse.ArgumentParser(description="ETL Monitor — Universal Log Watcher")
parser.add_argument(
    "--fuente", type=str, required=True,
    choices=list(WATCHERS.keys()),
    help="Pipeline source to watch",
)
parser.add_argument(
    "--log-file", type=str, required=True,
    help="Path to the log file",
)
parser.add_argument(
    "--webhook-url", type=str,
    default="http://localhost:8001/webhook/etl-status",
    help="Backend webhook URL",
)
parser.add_argument(
    "--tail-runs", type=int, default=0,
    help="Process only the last N sync runs from the log (0 = all)",
)
args = parser.parse_args()

if args.fuente not in WATCHERS:
    print(f"Unknown fuente '{args.fuente}'. Available: {list(WATCHERS.keys())}")
    sys.exit(1)

watcher_cls = WATCHERS[args.fuente]
watcher = watcher_cls(args.webhook_url)
watcher.follow(Path(args.log_file), tail_runs=args.tail_runs)
