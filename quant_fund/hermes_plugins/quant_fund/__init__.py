"""Hermes plugin entry point for quant_fund.

This module exposes the standard Hermes plugin interface:
- 6 lifecycle hooks (init, on_load, on_unload, on_command, on_event, on_tick)
- Command registration
- Config binding

When loaded by Hermes (hermes plugin load quant_fund), the `register`
function is called, which registers all commands.

When NOT loaded by Hermes, the `register` function is a no-op and
quant_fund can be used standalone via its own CLI.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# Plugin metadata
PLUGIN_NAME = "quant_fund"
PLUGIN_VERSION = "0.1.0"

# State shared across hook invocations
_state: dict[str, Any] = {
    "config": None,
    "pipeline": None,
    "scheduler": None,
    "active": False,
}


def init(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Hermes hook: plugin initialization.

    Called once when the plugin is loaded.
    """
    from quant_fund.utils.config import load_config
    from quant_fund.data.pipeline import DataPipeline
    from quant_fund.utils.logging import setup_logging

    cfg = load_config() if config is None else config
    setup_logging(log_level=cfg.monitoring.log_level,
                  log_path=cfg.monitoring.log_path)
    pipeline = DataPipeline.from_config(cfg)
    _state["config"] = cfg
    _state["pipeline"] = pipeline
    _state["active"] = True
    logger.info(f"quant_fund plugin initialized (env={cfg.env})")
    return {
        "name": PLUGIN_NAME,
        "version": PLUGIN_VERSION,
        "config_loaded": True,
        "data_sources": list(pipeline.health_check()),
    }


def on_load() -> None:
    """Hermes hook: called after the plugin is loaded."""
    logger.info("quant_fund plugin loaded")


def on_unload() -> None:
    """Hermes hook: called before plugin is unloaded."""
    from quant_fund.data.sources.baostock_source import BaostockDataSource
    if _state.get("pipeline"):
        for s in _state["pipeline"].sources:
            if isinstance(s, BaostockDataSource):
                s.close()
    _state["active"] = False
    logger.info("quant_fund plugin unloaded")


def on_tick() -> dict[str, Any]:
    """Hermes hook: called on the 3-minute cron tick.

    Performs a quick health check and returns status.
    """
    if not _state["active"]:
        return {"status": "inactive"}
    pipeline = _state["pipeline"]
    health = pipeline.health_check() if pipeline else {}
    return {
        "status": "ok",
        "data_sources": health,
        "ts": datetime.now().isoformat(),
    }


def on_event(event: dict[str, Any]) -> None:
    """Hermes hook: called for each event in the event bus.

    quant_fund doesn't subscribe to specific events; this is a no-op.
    """
    pass


# ---- Commands ----


def cmd_backtest(strategy: str, start: str = "2022-01-01",
                 end: str = "2024-12-31", universe: str = "hs300",
                 max_symbols: int = 30, **_: Any) -> dict[str, Any]:
    """Run a backtest and return a summary dict."""
    from quant_fund.backtest.engine import BacktestEngine
    from quant_fund.risk.limits import RiskLimits
    from quant_fund.strategies.registry import StrategyRegistry

    pipeline = _state["pipeline"]
    cfg = _state["config"]
    u = pipeline.get_universe(universe)
    symbols = u.symbols[:max_symbols]
    start_dt = datetime.strptime(start, "%Y-%m-%d")
    end_dt = datetime.strptime(end, "%Y-%m-%d")
    bars = pipeline.get_bars(symbols, start_dt, end_dt, from_cache=True)
    strat = StrategyRegistry.create(strategy)
    engine = BacktestEngine(
        initial_capital=cfg.backtest.initial_capital,
        slippage_bps=cfg.backtest.slippage_bps,
        target_vol=0.15,
        risk_limits=RiskLimits(
            max_position_pct=cfg.risk.max_position_pct,
            max_order_value_cny=cfg.risk.max_order_value_cny,
        ),
    )
    result = engine.run(strat, bars)
    return {
        "strategy": strategy,
        "metrics": result.metrics,
        "n_fills": len(result.fills),
        "n_orders": len(result.orders),
    }


def cmd_data_sync(universe: str = "hs300",
                  lookback_days: int = 30, **_: Any) -> dict[str, Any]:
    """Sync data for a universe."""
    from datetime import timedelta
    pipeline = _state["pipeline"]
    u = pipeline.get_universe(universe)
    end = datetime.now()
    start = end - timedelta(days=lookback_days)
    result = pipeline.sync_symbols(u.symbols, start, end)
    return {
        "ok": True,
        "universe": universe,
        "updated": sum(1 for v in result.values() if v > 0),
        "total": len(result),
    }


def cmd_dashboard(port: int = 8765, host: str = "127.0.0.1",
                   **_: Any) -> dict[str, Any]:
    """Start the dashboard (blocking)."""
    import uvicorn
    from quant_fund.monitoring.dashboard.app import create_app
    app = create_app()
    uvicorn.run(app, host=host, port=port, log_level="info")
    return {"ok": True, "port": port}


def cmd_strategies(**_: Any) -> dict[str, Any]:
    """List registered strategies."""
    from quant_fund.strategies.registry import StrategyRegistry
    return {"strategies": StrategyRegistry.list_strategies()}


# ---- Registration ----


def register(registry: Any | None = None) -> dict[str, Any]:
    """Register the plugin with a Hermes registry (or print info if None).

    If `registry` is provided, register all commands. Otherwise, return
    a manifest that the host can use.
    """
    manifest = {
        "name": PLUGIN_NAME,
        "version": PLUGIN_VERSION,
        "hooks": ["init", "on_load", "on_unload", "on_tick", "on_event"],
        "commands": ["backtest", "data-sync", "dashboard", "strategies"],
    }
    if registry is None:
        return manifest
    # Register hooks
    if hasattr(registry, "add_hook"):
        registry.add_hook("init", init)
        registry.add_hook("on_load", on_load)
        registry.add_hook("on_unload", on_unload)
        registry.add_hook("on_tick", on_tick)
        registry.add_hook("on_event", on_event)
    # Register commands
    if hasattr(registry, "add_command"):
        registry.add_command("backtest", cmd_backtest)
        registry.add_command("data-sync", cmd_data_sync)
        registry.add_command("dashboard", cmd_dashboard)
        registry.add_command("strategies", cmd_strategies)
    return manifest


if __name__ == "__main__":
    # Standalone: just print the manifest
    import json
    print(json.dumps(register(None), indent=2))
