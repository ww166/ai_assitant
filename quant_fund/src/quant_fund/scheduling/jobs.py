"""Built-in scheduled jobs."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from loguru import logger

from quant_fund.data.pipeline import DataPipeline


def daily_data_sync_job(pipeline: DataPipeline, universe_name: str = "hs300",
                         lookback_days: int = 7) -> dict[str, Any]:
    """Daily data sync: fetch the last `lookback_days` for the universe."""
    try:
        universe = pipeline.get_universe(universe_name)
        end = datetime.now()
        start = end - timedelta(days=lookback_days)
        result = pipeline.sync_symbols(universe.symbols, start, end)
        logger.info(f"data sync: {sum(1 for v in result.values() if v > 0)} "
                    f"of {len(result)} symbols updated")
        return {"ok": True, "updated": sum(1 for v in result.values() if v > 0),
                "total": len(result)}
    except Exception as e:
        logger.exception(f"data sync failed: {e}")
        return {"ok": False, "error": str(e)}


def daily_pnl_report_job(portfolio: Any) -> dict[str, Any]:
    """Compute and log daily PnL."""
    if portfolio is None or not portfolio.equity_history:
        return {"ok": False, "error": "no portfolio data"}
    last = portfolio.equity_history[-1]
    initial = portfolio.initial_cash
    pnl = last["equity"] - initial
    pnl_pct = pnl / initial if initial else 0
    logger.info(
        f"daily report: equity={last['equity']:.2f} PnL={pnl:.2f} ({pnl_pct:.2%})"
    )
    return {
        "ok": True, "equity": last["equity"],
        "pnl": pnl, "pnl_pct": pnl_pct,
    }
