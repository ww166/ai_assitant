"""Risk engine: combines limits, kill switch, and portfolio state.

This is the public API for the rest of the system.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from loguru import logger

from quant_fund.core.types import Order
from quant_fund.portfolio.portfolio import Portfolio
from quant_fund.risk.kill_switch import KillSwitch, KillReason
from quant_fund.risk.limits import RiskLimits, RiskCheckResult


class RiskEngine:
    """Top-level risk engine."""

    def __init__(self, limits: RiskLimits, kill_switch: KillSwitch,
                 peak_equity: float = 0.0) -> None:
        self.limits = limits
        self.kill_switch = kill_switch
        self._peak_equity = peak_equity

    def update_peak_equity(self, equity: float) -> None:
        self._peak_equity = max(self._peak_equity, equity)

    def current_drawdown(self, equity: float) -> float:
        if self._peak_equity <= 0:
            return 0.0
        return max(0.0, (self._peak_equity - equity) / self._peak_equity)

    def check_order(self, order: Order, portfolio: Portfolio,
                    day_pnl_pct: float = 0.0,
                    price_hint: float | None = None
                    ) -> tuple[bool, list[RiskCheckResult]]:
        """Run all risk checks. Returns (allowed, list_of_check_results).

        price_hint: 预期成交价 (e.g. next_bar.open + 滑点). 由调用方
        (backtest engine / orchestrator) 传入, 用于准确估算 market
        order 的 notional, 防止绕过 max_order_value_cny 检查.
        """
        if self.kill_switch.is_engaged:
            reason = (f"kill switch engaged: "
                      f"{self.kill_switch.reason} - {self.kill_switch.message}")
            return False, [RiskCheckResult(allowed=False,
                                           limit_name="kill_switch", reason=reason)]
        equity = float(portfolio.equity())
        self.update_peak_equity(equity)
        results = self.limits.check_order(
            order, portfolio, peak_equity=self._peak_equity,
            day_pnl_pct=day_pnl_pct,
            price_hint=price_hint,
        )
        any_reject = any(not r.allowed for r in results)
        if any_reject:
            self.kill_switch.record_violation()
            for r in results:
                if not r.allowed:
                    logger.warning(
                        f"risk REJECT [{r.limit_name}]: {r.reason}"
                    )
        else:
            self.kill_switch.record_compliance()
        return (not any_reject), results

    def on_equity_update(self, equity: float,
                          day_pnl_pct: float = 0.0) -> None:
        """Update peak equity and check kill switch."""
        self.update_peak_equity(equity)
        if self._peak_equity > 0:
            dd = self.current_drawdown(equity)
            self.kill_switch.check_and_maybe_engage(dd, day_pnl_pct)
