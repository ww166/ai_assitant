"""In-memory state store for the dashboard.

In production, this should be replaced with Redis or a DB.
The state contains:
- portfolio: Portfolio instance
- backtest_results: latest backtest results per strategy
- pnl_history: list of equity snapshots
- kill_switch: current state
- alerts: recent alerts
"""

from __future__ import annotations

import threading
from collections import defaultdict
from collections.abc import Iterator
from datetime import datetime
from typing import Any

from quant_fund.backtest.engine import BacktestResult
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.risk.kill_switch import KillSwitch


class AppState:
    """Thread-safe application state."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.portfolio: Portfolio | None = None
        self.kill_switch: KillSwitch | None = None
        self.backtest_results: dict[str, BacktestResult] = {}
        self.alerts: list[dict[str, Any]] = []
        self._equity_snapshots: list[dict[str, Any]] = []
        self._fill_log: list[dict[str, Any]] = []
        self._max_alerts = 100

    def set_portfolio(self, portfolio: Portfolio) -> None:
        with self._lock:
            self.portfolio = portfolio

    def set_kill_switch(self, ks: KillSwitch) -> None:
        with self._lock:
            self.kill_switch = ks

    def add_backtest_result(self, name: str, result: BacktestResult) -> None:
        with self._lock:
            self.backtest_results[name] = result

    def add_alert(self, severity: str, code: str, message: str,
                  details: dict[str, Any] | None = None) -> None:
        with self._lock:
            self.alerts.append({
                "timestamp": datetime.now().isoformat(),
                "severity": severity, "code": code, "message": message,
                "details": details or {},
            })
            if len(self.alerts) > self._max_alerts:
                self.alerts = self.alerts[-self._max_alerts:]

    def add_equity_snapshot(self, snap: dict[str, Any]) -> None:
        with self._lock:
            self._equity_snapshots.append(snap)
            if len(self._equity_snapshots) > 5000:
                self._equity_snapshots = self._equity_snapshots[-5000:]

    def add_fill(self, fill: dict[str, Any]) -> None:
        with self._lock:
            self._fill_log.append(fill)
            if len(self._fill_log) > 1000:
                self._fill_log = self._fill_log[-1000:]

    def summary(self) -> dict[str, Any]:
        with self._lock:
            p = self.portfolio
            return {
                "equity": float(p.equity()) if p else 0.0,
                "cash": float(p.cash) if p else 0.0,
                "market_value": float(p.market_value()) if p else 0.0,
                "n_positions": sum(1 for pos in (p.positions.values() if p else [])
                                   if pos.quantity != 0),
                "n_fills": len(p.fills) if p else 0,
                "n_backtests": len(self.backtest_results),
                "kill_switch_engaged": (self.kill_switch.is_engaged
                                          if self.kill_switch else False),
                "n_alerts": len(self.alerts),
            }

    def positions(self) -> list[dict[str, Any]]:
        with self._lock:
            if not self.portfolio:
                return []
            return [pos.to_dict() for pos in self.portfolio.positions.values()
                    if pos.quantity != 0]

    def equity_curve(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._equity_snapshots)

    def recent_fills(self, n: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._fill_log[-n:])

    def alerts_recent(self, n: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            return list(self.alerts[-n:])

    def backtest_metric(self, name: str) -> dict[str, Any] | None:
        with self._lock:
            r = self.backtest_results.get(name)
            if r is None:
                return None
            return {"config": r.config, "metrics": r.metrics,
                    "n_fills": len(r.fills), "n_orders": len(r.orders)}


# Global singleton
_state: AppState | None = None


def get_state() -> AppState:
    global _state
    if _state is None:
        _state = AppState()
    return _state


def reset_state() -> None:
    global _state
    _state = None
