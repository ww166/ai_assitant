"""Risk limits definitions and validators.

Each limit is a function that takes a portfolio + proposed order and
returns a tuple (allowed, reason). If `allowed` is False, the order
must be rejected.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from quant_fund.core.types import Order
from quant_fund.portfolio.portfolio import Portfolio


@dataclass(frozen=True, slots=True)
class RiskCheckResult:
    """Result of a risk check."""

    allowed: bool
    limit_name: str
    reason: str = ""
    details: dict[str, Any] | None = None

    def __bool__(self) -> bool:
        return self.allowed


class RiskLimits:
    """Collection of risk limits applied pre-trade."""

    def __init__(self,
                 max_position_pct: float = 0.10,
                 max_strategy_pct: float = 0.30,
                 max_total_leverage: float = 1.0,
                 max_drawdown_pct: float = 0.25,
                 max_daily_loss_pct: float = 0.05,
                 max_correlation: float = 0.7,
                 max_orders_per_day: int = 100,
                 max_order_value_cny: float = 1_000_000.0) -> None:
        self.max_position_pct = max_position_pct
        self.max_strategy_pct = max_strategy_pct
        self.max_total_leverage = max_total_leverage
        self.max_drawdown_pct = max_drawdown_pct
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_correlation = max_correlation
        self.max_orders_per_day = max_orders_per_day
        self.max_order_value_cny = max_order_value_cny

    def check_order(self, order: Order, portfolio: Portfolio,
                    peak_equity: float, day_pnl_pct: float = 0.0) -> list[RiskCheckResult]:
        """Run all checks and return list of (allowed, reason)."""
        results: list[RiskCheckResult] = []

        # 1. Order value limit
        notional = float(order.notional())
        if notional > self.max_order_value_cny:
            results.append(RiskCheckResult(
                allowed=False, limit_name="max_order_value",
                reason=f"order notional {notional:.2f} > limit {self.max_order_value_cny}",
            ))

        # 2. Position size limit
        equity = float(portfolio.equity())
        if equity > 0:
            new_position_notional = self._project_position_notional(order, portfolio)
            new_pct = new_position_notional / equity
            if new_pct > self.max_position_pct:
                results.append(RiskCheckResult(
                    allowed=False, limit_name="max_position_pct",
                    reason=f"projected position {new_pct:.1%} > {self.max_position_pct:.0%}",
                ))

        # 3. Total leverage
        if equity > 0:
            current_exposure = float(portfolio.total_exposure())
            new_exposure = current_exposure + notional
            leverage = new_exposure / equity
            if leverage > self.max_total_leverage:
                results.append(RiskCheckResult(
                    allowed=False, limit_name="max_leverage",
                    reason=f"leverage {leverage:.2f}x > {self.max_total_leverage:.2f}x",
                ))

        # 4. Drawdown limit
        if peak_equity > 0:
            dd = (peak_equity - equity) / peak_equity
            if dd >= self.max_drawdown_pct:
                results.append(RiskCheckResult(
                    allowed=False, limit_name="max_drawdown",
                    reason=f"drawdown {dd:.1%} >= {self.max_drawdown_pct:.0%}",
                ))

        # 5. Daily loss limit
        if day_pnl_pct < -self.max_daily_loss_pct:
            results.append(RiskCheckResult(
                allowed=False, limit_name="max_daily_loss",
                reason=f"day PnL {day_pnl_pct:.1%} < -{self.max_daily_loss_pct:.0%}",
            ))

        # If no rejections, add an "ok" result
        if not any(not r.allowed for r in results):
            results.append(RiskCheckResult(allowed=True, limit_name="all_passed"))
        return results

    @staticmethod
    def _project_position_notional(order: Order, portfolio: Portfolio) -> float:
        """Estimate the notional of the position after the order is filled."""
        existing = portfolio.position(order.symbol)
        existing_notional = abs(existing.quantity * existing.last_price)
        order_notional = float(order.notional())
        if order.side.value == "BUY":
            if existing.quantity >= 0:
                return existing_notional + order_notional
            return max(0, order_notional - existing_notional)
        # SELL
        if existing.quantity <= 0:
            return existing_notional + order_notional
        return max(0, order_notional - existing_notional)
