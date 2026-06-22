"""Core domain types: Bar, Quote, Order, Fill, Position, Portfolio, Signal.

All financial domain primitives are frozen dataclasses that are:
- Immutable (frozen=True) for thread safety and predictability
- Validated in __post_init__ for invariant enforcement
- Use Decimal for monetary values where exactness matters
- Use float for prices/quantities where market convention dictates
- ISO-8601 strings for datetimes at boundaries, datetime objects internally
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal
from typing import Any

import pandas as pd
import polars as pl

from quant_fund.core.enums import (
    AssetClass,
    Exchange,
    OrderStatus,
    OrderType,
    PositionSide,
    Side,
    TimeInForce,
)

# Type aliases
Symbol = str  # e.g., "600000.SH" or "000001.SZ"
Price = float
Quantity = float
Cash = Decimal  # Use Decimal for cash to avoid float drift


@dataclass(frozen=True, slots=True)
class Bar:
    """OHLCV bar. Adjusted for splits/dividends according to adj_type.

    All OHLC fields must be positive. Volume must be non-negative.
    High >= max(Open, Close), Low <= min(Open, Close).
    """

    symbol: Symbol
    datetime: datetime
    open: Price
    high: Price
    low: Price
    close: Price
    volume: float
    amount: float = 0.0  # 成交额 (turnover in CNY)
    frequency: str = "1D"  # Frequency value
    adj_type: str = "NONE"  # AdjustmentType value

    def __post_init__(self) -> None:
        if self.open <= 0 or self.high <= 0 or self.low <= 0 or self.close <= 0:
            raise ValueError(f"Bar prices must be positive: {self}")
        if self.high < self.open or self.high < self.close or self.high < self.low:
            raise ValueError(f"High must be the highest price: {self}")
        if self.low > self.open or self.low > self.close or self.low > self.high:
            raise ValueError(f"Low must be the lowest price: {self}")
        if self.volume < 0:
            raise ValueError(f"Volume must be non-negative: {self}")
        if self.amount < 0:
            raise ValueError(f"Amount must be non-negative: {self}")

    @property
    def typical_price(self) -> Price:
        """(H + L + C) / 3 - used for volume-weighted calculations."""
        return (self.high + self.low + self.close) / 3.0

    @property
    def range_pct(self) -> float:
        """Bar range as percentage of open: (H - L) / O."""
        if self.open == 0:
            return 0.0
        return (self.high - self.low) / self.open

    @property
    def return_pct(self) -> float:
        """Bar-to-bar return: (C - O) / O."""
        if self.open == 0:
            return 0.0
        return (self.close - self.open) / self.open

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict for DataFrame construction."""
        return {
            "symbol": self.symbol,
            "datetime": self.datetime,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "amount": self.amount,
            "frequency": self.frequency,
            "adj_type": self.adj_type,
        }


@dataclass(frozen=True, slots=True)
class Quote:
    """Snapshot of a symbol's market state (last tick/quote)."""

    symbol: Symbol
    datetime: datetime
    last: Price
    bid: Price
    ask: Price
    bid_size: Quantity
    ask_size: Quantity
    open: Price
    high: Price
    low: Price
    prev_close: Price
    volume: float

    def __post_init__(self) -> None:
        if self.last <= 0 or self.bid <= 0 or self.ask <= 0:
            raise ValueError(f"Quote prices must be positive: {self}")
        if self.ask < self.bid:
            raise ValueError(f"Ask must be >= bid: {self}")

    @property
    def spread(self) -> Price:
        return self.ask - self.bid

    @property
    def spread_bps(self) -> float:
        """Bid-ask spread in basis points (1bp = 0.01%)."""
        if self.bid == 0:
            return 0.0
        return (self.ask - self.bid) / self.bid * 10000.0

    @property
    def mid_price(self) -> Price:
        return (self.bid + self.ask) / 2.0


@dataclass(frozen=True, slots=True)
class Instrument:
    """Tradable instrument metadata."""

    symbol: Symbol
    name: str
    asset_class: AssetClass
    exchange: Exchange
    lot_size: Quantity = 100  # A股最小买入 100 股
    tick_size: Price = 0.01
    listed_date: datetime | None = None
    delisted_date: datetime | None = None
    industry: str = ""
    is_st: bool = False  # Special Treatment (ST/*ST) flag
    is_suspended: bool = False

    def __post_init__(self) -> None:
        if self.lot_size <= 0:
            raise ValueError(f"lot_size must be positive: {self.lot_size}")
        if self.tick_size <= 0:
            raise ValueError(f"tick_size must be positive: {self.tick_size}")

    def is_tradable_on(self, dt: datetime) -> bool:
        """Return True if instrument is tradable on the given date."""
        if self.is_suspended:
            return False
        if self.listed_date and dt < self.listed_date:
            return False
        if self.delisted_date and dt >= self.delisted_date:
            return False
        return True


@dataclass(frozen=True, slots=True)
class Signal:
    """Trading signal emitted by a strategy.

    strength in [-1, 1]: -1 = full short, 0 = flat, 1 = full long.
    confidence in [0, 1]: 0 = lowest, 1 = highest.
    metadata can hold strategy-specific context for diagnostics.
    """

    symbol: Symbol
    datetime: datetime
    side: Side
    strength: float = 1.0
    confidence: float = 1.0
    strategy_id: str = ""
    target_price: Price | None = None
    stop_loss: Price | None = None
    take_profit: Price | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not -1.0 <= self.strength <= 1.0:
            raise ValueError(f"strength must be in [-1, 1]: {self.strength}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be in [0, 1]: {self.confidence}")
        if math.isnan(self.strength) or math.isnan(self.confidence):
            raise ValueError(f"strength and confidence cannot be NaN: {self}")


@dataclass(slots=True)
class Order:
    """Order to be submitted to a broker.

    Order IDs are assigned by the broker on submit. Before that, client_order_id
    is used to track the order through the system.
    """

    client_order_id: str
    symbol: Symbol
    side: Side
    order_type: OrderType
    quantity: Quantity
    price: Price | None = None  # Required for LIMIT
    time_in_force: TimeInForce = TimeInForce.DAY
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Quantity = 0.0
    avg_fill_price: Price = 0.0
    broker_order_id: str = ""
    created_at: datetime | None = None
    submitted_at: datetime | None = None
    filled_at: datetime | None = None
    strategy_id: str = ""
    reject_reason: str = ""

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError(f"quantity must be positive: {self.quantity}")
        if self.order_type == OrderType.LIMIT and self.price is None:
            raise ValueError("LIMIT order requires a price")
        if self.order_type == OrderType.MARKET and self.price is not None:
            raise ValueError("MARKET order should not have a price")
        if self.price is not None and self.price <= 0:
            raise ValueError(f"price must be positive: {self.price}")

    @property
    def remaining_quantity(self) -> Quantity:
        return max(0.0, self.quantity - self.filled_quantity)

    @property
    def is_complete(self) -> bool:
        return self.status in (OrderStatus.FILLED, OrderStatus.CANCELLED,
                               OrderStatus.REJECTED, OrderStatus.EXPIRED)

    @property
    def is_active(self) -> bool:
        return self.status in (OrderStatus.PENDING, OrderStatus.SUBMITTED,
                              OrderStatus.PARTIAL)

    def notional(self) -> Decimal:
        """Compute order notional value (CNY)."""
        if self.price is None:
            return Decimal(0)
        return Decimal(str(self.price)) * Decimal(str(self.quantity))


@dataclass(frozen=True, slots=True)
class Fill:
    """Execution report for a filled (or partially filled) order."""

    order_client_id: str
    symbol: Symbol
    side: Side
    quantity: Quantity
    price: Price
    commission: Cash
    timestamp: datetime
    broker_order_id: str = ""
    slippage_bps: float = 0.0

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError(f"quantity must be positive: {self.quantity}")
        if self.price <= 0:
            raise ValueError(f"price must be positive: {self.price}")
        if self.commission < 0:
            raise ValueError(f"commission must be non-negative: {self.commission}")

    @property
    def notional(self) -> Cash:
        return Decimal(str(self.price)) * Decimal(str(self.quantity))

    @property
    def total_cost(self) -> Cash:
        if self.side == Side.BUY:
            return self.notional + self.commission
        return self.notional - self.commission


@dataclass(slots=True)
class Position:
    """Position in a single symbol.

    quantity: positive for long, negative for short, 0 for flat.
    avg_cost: average entry price (excluding commission).
    """

    symbol: Symbol
    quantity: Quantity = 0.0
    avg_cost: Price = 0.0
    realized_pnl: Cash = field(default_factory=lambda: Decimal(0))
    last_price: Price = 0.0
    opened_at: datetime | None = None
    strategy_id: str = ""

    def __post_init__(self) -> None:
        if self.quantity != 0 and self.avg_cost <= 0:
            raise ValueError(f"avg_cost must be positive when quantity != 0: {self}")

    @property
    def side(self) -> PositionSide:
        if self.quantity > 0:
            return PositionSide.LONG
        if self.quantity < 0:
            return PositionSide.SHORT
        return PositionSide.FLAT

    @property
    def market_value(self) -> Cash:
        if self.quantity == 0 or self.last_price <= 0:
            return Decimal(0)
        return Decimal(str(self.last_price)) * Decimal(str(abs(self.quantity)))

    @property
    def unrealized_pnl(self) -> Cash:
        if self.quantity == 0 or self.last_price <= 0:
            return Decimal(0)
        diff = Decimal(str(self.last_price)) - Decimal(str(self.avg_cost))
        return diff * Decimal(str(self.quantity))

    @property
    def total_pnl(self) -> Cash:
        return self.realized_pnl + self.unrealized_pnl

    def update_market_price(self, price: Price) -> None:
        if price <= 0:
            raise ValueError(f"price must be positive: {price}")
        self.last_price = price

    def apply_fill(self, fill: Fill) -> None:
        """Update position based on a fill event."""
        from quant_fund.core.enums import Side as S
        qty_delta = fill.quantity if fill.side == S.BUY else -fill.quantity
        new_qty = self.quantity + qty_delta

        if self.quantity == 0 or (self.quantity > 0 and qty_delta > 0) or \
           (self.quantity < 0 and qty_delta < 0):
            # Opening or adding to position
            new_cost = (self.avg_cost * abs(self.quantity)
                        + fill.price * abs(qty_delta))
            new_abs = abs(self.quantity) + abs(qty_delta)
            if new_abs > 0:
                self.avg_cost = new_cost / new_abs
        else:
            # Reducing or flipping position
            if abs(qty_delta) <= abs(self.quantity):
                # Partial or full close - realize PnL
                close_qty = min(abs(qty_delta), abs(self.quantity))
                pnl_per_share = (fill.price - self.avg_cost)
                if self.quantity < 0:
                    pnl_per_share = -pnl_per_share
                self.realized_pnl += Decimal(str(pnl_per_share)) * Decimal(str(close_qty))
            else:
                # Flip - realize on the closed portion
                close_qty = abs(self.quantity)
                pnl_per_share = (fill.price - self.avg_cost)
                if self.quantity < 0:
                    pnl_per_share = -pnl_per_share
                self.realized_pnl += Decimal(str(pnl_per_share)) * Decimal(str(close_qty))
                # New side cost basis
                self.avg_cost = fill.price

        self.quantity = new_qty
        self.last_price = fill.price
        if self.opened_at is None and self.quantity != 0:
            self.opened_at = fill.timestamp

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "quantity": self.quantity,
            "side": self.side.value,
            "avg_cost": self.avg_cost,
            "last_price": self.last_price,
            "market_value": float(self.market_value),
            "unrealized_pnl": float(self.unrealized_pnl),
            "realized_pnl": float(self.realized_pnl),
            "total_pnl": float(self.total_pnl),
            "opened_at": self.opened_at,
            "strategy_id": self.strategy_id,
        }


# Helper: convert list[Bar] to pandas/polars DataFrame
def bars_to_dataframe(bars: list[Bar]) -> pd.DataFrame:
    """Convert a list of Bar to a pandas DataFrame sorted by datetime."""
    if not bars:
        return pd.DataFrame(columns=["symbol", "datetime", "open", "high", "low",
                                      "close", "volume", "amount"])
    df = pd.DataFrame([b.to_dict() for b in bars])
    df["datetime"] = pd.to_datetime(df["datetime"])
    df = df.sort_values(["symbol", "datetime"]).reset_index(drop=True)
    return df


def bars_to_polars(bars: list[Bar]) -> pl.DataFrame:
    """Convert a list of Bar to a polars DataFrame."""
    if not bars:
        return pl.DataFrame(schema={
            "symbol": pl.Utf8, "datetime": pl.Datetime,
            "open": pl.Float64, "high": pl.Float64,
            "low": pl.Float64, "close": pl.Float64,
            "volume": pl.Float64, "amount": pl.Float64,
        })
    return pl.from_dicts([b.to_dict() for b in bars]).sort(["symbol", "datetime"])
