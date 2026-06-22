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
                    peak_equity: float, day_pnl_pct: float = 0.0,
                    price_hint: float | None = None) -> list[RiskCheckResult]:
        """Run all checks and return list of (allowed, reason).

        price_hint: 由调用方传入的当前/预期成交价 (e.g. next_bar.open).
            优先使用此价格估算 notional, 防止 Market order 绕过
            max_order_value_cny 检查. 不传则退化为 portfolio
            position 的 last_price; 仍无则保守地直接拒绝.
        """
        results: list[RiskCheckResult] = []

        # 1. Order value limit
        # 三层 fallback 计算 notional (防御性):
        #   优先级: price_hint > order.price (LIMIT) > pos.last_price
        #   若三层都无, 保守拒绝 (避免 market order 绕过检查)
        notional = float(order.notional()) if order.price is not None else 0.0
        if notional <= 0 and order.quantity > 0:
            est_price = 0.0
            if price_hint is not None and price_hint > 0:
                est_price = float(price_hint)
            else:
                pos = portfolio.position(order.symbol)
                if pos.last_price > 0:
                    est_price = float(pos.last_price)
            if est_price > 0:
                notional = est_price * order.quantity
            else:
                # 三层 fallback 都失败 -> 保守拒绝
                # 这正是修复缺陷 #5 的核心: 宁可错杀, 不可漏过
                results.append(RiskCheckResult(
                    allowed=False, limit_name="max_order_value",
                    reason=("cannot estimate notional: no price_hint, "
                            f"order.price=None, pos.last_price=0 "
                            f"(quantity={order.quantity}, "
                            f"max_order_value_cny={self.max_order_value_cny})"),
                ))
                # 已经拒绝, 跳过后续检查
                return results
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
    def _project_position_notional(order: Order, portfolio: Portfolio,
                                      price_hint: float | None = None) -> float:
        """Estimate the notional of the position after the order is filled.

        price_hint: 优先使用的预期成交价 (避免新 symbol 时 last_price=0).
        """
        existing = portfolio.position(order.symbol)
        # 估算 order notional: price_hint > order.price > pos.last_price > 0 拒绝
        order_notional = 0.0
        if order.price is not None and order.price > 0:
            order_notional = float(order.price) * order.quantity
        elif price_hint is not None and price_hint > 0:
            order_notional = float(price_hint) * order.quantity
        elif existing.last_price > 0:
            order_notional = existing.last_price * order.quantity
        else:
            # 无任何价格参考 -> 保守返回 0 (后续 max_position_pct 检查会用
            # 0/order.quantity=0 兜底. 调用方应传 price_hint)
            return 0.0
        existing_notional = abs(existing.quantity * existing.last_price)             if existing.last_price > 0 else 0.0
        if order.side.value == "BUY":
            if existing.quantity >= 0:
                return existing_notional + order_notional
            return max(0.0, order_notional - existing_notional)
        # SELL
        if existing.quantity <= 0:
            return existing_notional + order_notional
        return max(0.0, order_notional - existing_notional)
