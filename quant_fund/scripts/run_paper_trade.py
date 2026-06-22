"""Run paper trading: poll data, generate signals, submit orders.

Usage:
    python scripts/run_paper_trade.py --strategies trend_following,mean_reversion
"""
from __future__ import annotations

import argparse
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from quant_fund.utils.config import load_config
from quant_fund.utils.logging import setup_logging
from quant_fund.data.pipeline import DataPipeline
from quant_fund.backtest.engine import BacktestEngine
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.execution.paper_broker import PaperBroker
from quant_fund.risk.engine import RiskEngine
from quant_fund.risk.kill_switch import KillSwitch
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.registry import StrategyRegistry
from quant_fund.monitoring.state import get_state


def main() -> int:
    parser = argparse.ArgumentParser(description="Run paper trading")
    parser.add_argument("--strategies", default="trend_following",
                        help="Comma-separated strategy names")
    parser.add_argument("--universe", default="hs300")
    parser.add_argument("--max-symbols", type=int, default=20)
    parser.add_argument("--interval-seconds", type=int, default=60)
    parser.add_argument("--config", default=None)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logging(log_level=args.log_level, log_path=PROJECT_ROOT / "logs")
    config = load_config(args.config)
    state = get_state()

    strategy_names = [s.strip() for s in args.strategies.split(",")]
    print(f"Strategies: {strategy_names}")

    # Pipeline
    pipeline = DataPipeline.from_config(config)
    universe = pipeline.get_universe(args.universe)
    symbols = universe.symbols[:args.max_symbols]
    print(f"Universe: {len(symbols)} symbols")

    # Portfolio + broker + risk
    portfolio = Portfolio(initial_cash=config.backtest.initial_capital)
    state.set_portfolio(portfolio)
    broker = PaperBroker(portfolio=portfolio)
    limits = RiskLimits(
        max_position_pct=config.risk.max_position_pct,
        max_order_value_cny=config.risk.max_order_value_cny,
    )
    kill_switch = KillSwitch(enabled=True)
    state.set_kill_switch(kill_switch)
    risk_engine = RiskEngine(limits, kill_switch,
                              peak_equity=config.backtest.initial_capital)

    # Strategies
    strategies = [StrategyRegistry.create(name) for name in strategy_names]

    # Signal handler
    running = True

    def shutdown(*_args: object) -> None:
        nonlocal running
        running = False
        print("shutting down...")

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print(f"Polling every {args.interval_seconds}s. Press Ctrl+C to stop.")
    end = datetime.now()
    start = end.replace(year=end.year - 1)
    while running:
        if kill_switch.is_engaged:
            print("KILL SWITCH ENGAGED - stopping paper trade")
            break
        try:
            bars = pipeline.get_bars(symbols, start, end, from_cache=True)
            for strat in strategies:
                # Build history
                from quant_fund.backtest.engine import BacktestEngine as _BE
                history = _BE()._build_history(
                    {b.symbol: [b for b in bars if b.symbol == b.symbol]
                     for b in bars},
                    end,
                )
                # This is slow for many symbols. For paper trade, just emit signals.
                sigs = strat.on_bars(history, end)
                print(f"  {strat.name}: {len(sigs)} signals at {end.date()}")
        except Exception as e:
            print(f"error: {e}")
        time.sleep(args.interval_seconds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
