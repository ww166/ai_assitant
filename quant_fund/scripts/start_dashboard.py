"""Start the monitoring dashboard.

Usage:
    python scripts/start_dashboard.py --port 8765
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import uvicorn
from quant_fund.utils.config import load_config
from quant_fund.utils.logging import setup_logging
from quant_fund.monitoring.dashboard.app import create_app


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--config", default=None)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logging(log_level=args.log_level, log_path=PROJECT_ROOT / "logs")
    config = load_config(args.config)

    app = create_app()
    print(f"Starting dashboard at http://{args.host}:{args.port}")
    print(f"Config: env={config.env}, dashboard={config.monitoring.dashboard_host}:"
          f"{config.monitoring.dashboard_port}")
    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level.lower())
    return 0


if __name__ == "__main__":
    sys.exit(main())
