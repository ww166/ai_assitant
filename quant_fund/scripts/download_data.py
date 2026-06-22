"""Download historical data for a universe of stocks.

Usage:
    python scripts/download_data.py --universe hs300 --start 2020-01-01 --end 2024-12-31
    python scripts/download_data.py --universe all --start 2024-01-01 --end 2024-12-31
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from quant_fund.utils.config import load_config
from quant_fund.utils.logging import setup_logging
from quant_fund.data.pipeline import DataPipeline
from quant_fund.data.storage.parquet_store import ParquetStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Download A-share data")
    parser.add_argument("--universe", default="hs300",
                        choices=["all", "hs300", "sz50", "zz500", "zz1000"])
    parser.add_argument("--start", default="2020-01-01")
    parser.add_argument("--end", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--config", default=None, help="Path to config YAML")
    parser.add_argument("--refresh-universe", action="store_true",
                        help="Force refresh of the universe list")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logging(log_level=args.log_level, log_path=PROJECT_ROOT / "logs")
    config = load_config(args.config)

    pipeline = DataPipeline.from_config(config)
    health = pipeline.health_check()
    print(f"Data source health: {health}")
    if not any(health.values()):
        print("ERROR: no healthy data sources")
        return 1

    print(f"Refreshing universe: {args.universe}")
    universe = pipeline.get_universe(args.universe, force_refresh=args.refresh_universe)
    print(f"Universe: {len(universe)} symbols")

    start = datetime.strptime(args.start, "%Y-%m-%d")
    end = datetime.strptime(args.end, "%Y-%m-%d")
    print(f"Fetching data {start.date()} -> {end.date()}")
    result = pipeline.sync_symbols(universe.symbols, start, end)
    total_bars = sum(result.values())
    n_ok = sum(1 for v in result.values() if v > 0)
    print(f"Done: {n_ok}/{len(result)} symbols, {total_bars} bars total")

    # Show fetch log
    store = ParquetStore(config.data.storage_path)
    log_df = store.read_fetch_log()
    if not log_df.empty:
        n_ok_log = log_df["ok"].sum() if "ok" in log_df.columns else 0
        n_err = len(log_df) - int(n_ok_log)
        print(f"Fetch log: {int(n_ok_log)} ok, {n_err} errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
