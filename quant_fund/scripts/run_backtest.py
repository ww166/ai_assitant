"""Run a backtest for one or more strategies.

Usage:
    python scripts/run_backtest.py --strategy trend_following --start 2022-01-01 --end 2024-12-31
    python scripts/run_backtest.py --strategies trend_following,mean_reversion --universe hs300
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from quant_fund.utils.config import load_config
from quant_fund.utils.logging import setup_logging
from quant_fund.data.pipeline import DataPipeline
from quant_fund.backtest.engine import BacktestEngine
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.registry import StrategyRegistry


def run_one(strategy_name: str, params: dict, bars: list, config) -> dict:
    """Run a single backtest and return its summary."""
    strategy = StrategyRegistry.create(strategy_name, **params)
    print(f"Running backtest: {strategy_name} with {len(bars)} bars")
    engine = BacktestEngine(
        initial_capital=config.backtest.initial_capital,
        commission_rate=config.backtest.commission_rate,
        commission_min=config.backtest.commission_min,
        stamp_tax_rate=config.backtest.stamp_tax_rate,
        slippage_bps=config.backtest.slippage_bps,
        target_vol=0.15,
        max_position_pct=config.risk.max_position_pct,
        risk_limits=RiskLimits(
            max_position_pct=config.risk.max_position_pct,
            max_order_value_cny=config.risk.max_order_value_cny,
            max_total_leverage=config.risk.max_total_leverage,
        ),
    )
    result = engine.run(strategy, bars)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a backtest")
    parser.add_argument("--strategy", help="Single strategy to run")
    parser.add_argument("--strategies", help="Comma-separated list")
    parser.add_argument("--universe", default="hs300")
    parser.add_argument("--start", default="2022-01-01")
    parser.add_argument("--end", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--max-symbols", type=int, default=30,
                        help="Cap on symbols (for speed)")
    parser.add_argument("--output", help="Path to save results JSON")
    parser.add_argument("--config", default=None)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    if not args.strategy and not args.strategies:
        print("ERROR: specify --strategy or --strategies")
        return 1
    if args.strategy:
        strategies = [args.strategy]
    else:
        strategies = [s.strip() for s in args.strategies.split(",")]

    setup_logging(log_level=args.log_level, log_path=PROJECT_ROOT / "logs")
    config = load_config(args.config)

    pipeline = DataPipeline.from_config(config)
    print(f"Loading universe: {args.universe}")
    universe = pipeline.get_universe(args.universe)
    symbols = universe.symbols[:args.max_symbols]
    print(f"Selected {len(symbols)} symbols (cap={args.max_symbols})")

    start = datetime.strptime(args.start, "%Y-%m-%d")
    end = datetime.strptime(args.end, "%Y-%m-%d")
    print(f"Loading bars {start.date()} -> {end.date()}")
    bars = pipeline.get_bars(symbols, start, end, from_cache=True)
    print(f"Loaded {len(bars)} bars")

    summaries = {}
    for strat_name in strategies:
        try:
            result = run_one(strat_name, {}, bars, config)
            m = result.metrics
            print(f"\n=== {strat_name} ===")
            print(f"  Periods:       {m.get('n_periods', 0)}")
            print(f"  Total return:  {m.get('total_return', 0):.2%}")
            print(f"  Annualized:    {m.get('annualized_return', 0):.2%}")
            print(f"  Sharpe:        {m.get('sharpe', 0):.2f}")
            print(f"  Sortino:       {m.get('sortino', 0):.2f}")
            print(f"  Max DD:        {m.get('max_drawdown', 0):.2%}")
            print(f"  Win rate:      {m.get('win_rate', 0):.2%}")
            print(f"  Trades:        {len(result.fills)}")
            summaries[strat_name] = {
                "config": result.config,
                "metrics": m,
                "n_fills": len(result.fills),
                "n_orders": len(result.orders),
            }
        except Exception as e:
            print(f"ERROR running {strat_name}: {e}")
            import traceback
            traceback.print_exc()

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w") as f:
            json.dump(summaries, f, indent=2, default=str)
        print(f"\nResults saved to {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
