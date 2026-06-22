"""Paper broker: simulated order execution.

Models realistic execution:
- Slippage: random around a base level
- Commission: per-order minimum + per-share rate
- Stamp tax: 0.1% on sell side (A-share rule)
- T+1 settlement: positions cannot be sold on the same day bought
- Partial fills: large orders fill over multiple time steps (simplified)
"""

from __future__ import annotations

import random
import uuid
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Any

from loguru import logger

from quant_fund.core.enums import OrderStatus, OrderType, Side
from quant_fund.core.exceptions import BrokerError, OrderRejected
from quant_fund.core.types import Fill, Order
from quant_fund.portfolio.portfolio import Portfolio


class PaperBroker:
    """Simulated broker for paper trading and backtesting."""

    def __init__(self, portfolio: Portfolio,
                 commission_rate: float = 0.0003,
                 commission_min: float = 5.0,
                 stamp_tax_rate: float = 0.001,
                 slippage_bps: float = 5.0,
                 slippage_random_bps: float = 5.0,
                 t_plus_one: bool = True,
                 allow_fractional: bool = False,
                 lot_size: int = 100) -> None:
        self.portfolio = portfolio
        self.commission_rate = commission_rate
        self.commission_min = commission_min
        self.stamp_tax_rate = stamp_tax_rate
        self.slippage_bps = slippage_bps
        self.slippage_random_bps = slippage_random_bps
        self.t_plus_one = t_plus_one
        self.allow_fractional = allow_fractional
        self.lot_size = lot_size
        self._open_orders: dict[str, Order] = {}
        self._filled_orders: dict[str, Order] = {}
        self._buy_dates: dict[str, datetime] = {}
        self._rng = random.Random(42)
        self._price_provider: Callable[[str], float] | None = None

    def set_price_provider(self, provider: Callable[[str], float]) -> None:
        self._price_provider = provider

    def submit_order(self, order: Order) -> Order:
        """Submit an order. Returns the order (with status SUBMITTED)."""
        if order.quantity <= 0:
            raise OrderRejected(f"quantity must be positive: {order.quantity}")
        if not self.allow_fractional and order.quantity % self.lot_size != 0:
            raise OrderRejected(
                f"A-share: quantity must be multiple of {self.lot_size}, got {order.quantity}"
            )
        # T+1 check
        if self.t_plus_one and order.side == Side.SELL:
            last_buy = self._buy_dates.get(order.symbol)
            if last_buy and order.created_at and last_buy.date() == order.created_at.date():
                raise OrderRejected(
                    f"T+1 rule: cannot sell {order.symbol} on same day as purchase"
                )
        # Pre-fill check
        if order.side == Side.BUY and order.price:
            cost = Decimal(str(order.price)) * Decimal(str(order.quantity))
            cost += Decimal(str(max(self.commission_min, float(cost) * self.commission_rate)))
            if cost > self.portfolio.cash:
                raise OrderRejected(
                    f"insufficient cash: need {cost}, have {self.portfolio.cash}"
                )

        order.status = OrderStatus.SUBMITTED
        order.submitted_at = order.created_at or datetime.now()
        if not order.broker_order_id:
            order.broker_order_id = f"PB-{uuid.uuid4().hex[:8]}"
        self._open_orders[order.client_order_id] = order
        return order

    def fill_order(self, order: Order, market_price: float,
                    timestamp: datetime, fill_fraction: float = 1.0) -> Fill | None:
        """Fill an order at a given market price.

        fill_fraction: 0 < fraction <= 1.0 (1.0 = full fill).
        Returns the Fill, or None if order is not in open_orders
        or is not marketable.
        """
        if order.client_order_id not in self._open_orders:
            return None
        if order.is_complete:
            return None

        if order.order_type == OrderType.MARKET:
            slippage = (self.slippage_bps
                        + self._rng.uniform(0, self.slippage_random_bps)) / 10000.0
            if order.side == Side.BUY:
                fill_price = market_price * (1 + slippage)
            else:
                fill_price = market_price * (1 - slippage)
        elif order.order_type == OrderType.LIMIT:
            # BUY LIMIT: fill if market <= limit (we'd pay up to limit)
            # SELL LIMIT: fill if market >= limit (we'd accept down to limit)
            if order.side == Side.BUY and market_price <= (order.price or 0):
                fill_price = order.price or market_price
            elif order.side == Side.SELL and market_price >= (order.price or float("inf")):
                fill_price = order.price or market_price
            else:
                return None  # not marketable
        else:
            raise BrokerError(f"unsupported order type: {order.order_type}")

        fill_qty = order.quantity * fill_fraction
        if not self.allow_fractional:
            fill_qty = int(fill_qty // self.lot_size) * self.lot_size
        if fill_qty <= 0:
            return None

        notional = Decimal(str(fill_price)) * Decimal(str(fill_qty))
        commission = max(
            Decimal(str(self.commission_min)),
            notional * Decimal(str(self.commission_rate)),
        )
        if order.side == Side.SELL:
            commission += notional * Decimal(str(self.stamp_tax_rate))

        slippage_bps = (fill_price - market_price) / market_price * 10000.0
        fill = Fill(
            order_client_id=order.client_order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=float(fill_qty),
            price=fill_price,
            commission=commission,
            timestamp=timestamp,
            broker_order_id=order.broker_order_id,
            slippage_bps=slippage_bps,
        )

        # Update order
        order.filled_quantity += fill.quantity
        if order.filled_quantity > 0:
            order.avg_fill_price = (
                (order.avg_fill_price * (order.filled_quantity - fill.quantity)
                 + fill.price * fill.quantity) / order.filled_quantity
            )
        if order.filled_quantity >= order.quantity - 1e-9:
            order.status = OrderStatus.FILLED
            order.filled_at = timestamp
        else:
            order.status = OrderStatus.PARTIAL

        # Apply to portfolio
        self.portfolio.apply_fill(fill)

        # Track T+1
        if order.side == Side.BUY:
            self._buy_dates[order.symbol] = timestamp

        if order.is_complete:
            self._open_orders.pop(order.client_order_id, None)
            self._filled_orders[order.client_order_id] = order
        return fill

    def cancel_order(self, client_order_id: str) -> bool:
        order = self._open_orders.pop(client_order_id, None)
        if order is None:
            return False
        order.status = OrderStatus.CANCELLED
        return True

    def open_orders(self) -> list[Order]:
        return list(self._open_orders.values())

    def filled_orders(self) -> list[Order]:
        return list(self._filled_orders.values())

    def reset(self) -> None:
        self._open_orders.clear()
        self._filled_orders.clear()
        self._buy_dates.clear()
