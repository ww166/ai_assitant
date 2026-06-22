"""Portfolio: multi-symbol position tracking, PnL accounting, equity curve."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any

import pandas as pd

from quant_fund.core.types import Fill, Position


class Portfolio:
    """Multi-symbol portfolio: tracks positions, cash, equity, PnL."""

    def __init__(self, initial_cash: float = 1_000_000.0) -> None:
        self.initial_cash = float(initial_cash)
        self.cash = Decimal(str(initial_cash))
        self.positions: dict[str, Position] = {}
        self.fills: list[Fill] = []
        self.equity_history: list[dict[str, Any]] = []
        self._trade_count = 0

    def position(self, symbol: str) -> Position:
        """Get current position in a symbol (zero if not held)."""
        return self.positions.get(symbol, Position(symbol))

    def has_position(self, symbol: str) -> bool:
        return symbol in self.positions and self.positions[symbol].quantity != 0

    def apply_fill(self, fill: Fill, commission_rate: float = 0.0003,
                   commission_min: float = 5.0) -> None:
        """Apply a fill: update cash, position, PnL.

        commission: explicit commission from fill is preserved; we
        additionally apply rate-based commission if not provided.
        """
        pos = self.positions.get(fill.symbol, Position(fill.symbol))
        pos.apply_fill(fill)
        self.positions[fill.symbol] = pos
        # Cash impact: BUY decreases cash, SELL increases
        if fill.side.value == "BUY":
            self.cash -= (fill.notional + fill.commission)
        else:  # SELL
            # SELL: cash += price*qty - commission
            self.cash += fill.notional - fill.commission
        self.fills.append(fill)
        self._trade_count += 1

    def update_market_prices(self, prices: dict[str, float]) -> None:
        """Mark positions to market."""
        for sym, price in prices.items():
            if sym in self.positions:
                self.positions[sym].update_market_price(price)

    def market_value(self) -> Decimal:
        """Sum of all position market values."""
        return sum(
            (self.positions[s].market_value for s in self.positions),
            Decimal(0),
        )

    def equity(self) -> Decimal:
        """Total equity = cash + market value of positions."""
        return self.cash + self.market_value()

    def total_pnl(self) -> Decimal:
        return self.equity() - Decimal(str(self.initial_cash))

    def unrealized_pnl(self) -> Decimal:
        return sum(
            (self.positions[s].unrealized_pnl for s in self.positions),
            Decimal(0),
        )

    def realized_pnl(self) -> Decimal:
        return sum(
            (self.positions[s].realized_pnl for s in self.positions),
            Decimal(0),
        )

    def snapshot(self, dt: datetime) -> dict[str, Any]:
        """Record current state into history."""
        snap = {
            "datetime": dt,
            "cash": float(self.cash),
            "market_value": float(self.market_value()),
            "equity": float(self.equity()),
            "realized_pnl": float(self.realized_pnl()),
            "unrealized_pnl": float(self.unrealized_pnl()),
            "n_positions": sum(1 for p in self.positions.values() if p.quantity != 0),
        }
        self.equity_history.append(snap)
        return snap

    def equity_series(self) -> pd.DataFrame:
        """Return equity history as a DataFrame."""
        if not self.equity_history:
            return pd.DataFrame()
        return pd.DataFrame(self.equity_history).set_index("datetime")

    def total_exposure(self) -> Decimal:
        """Total absolute exposure (sum of |position value|)."""
        return sum(
            (abs(self.positions[s].market_value) for s in self.positions
             if self.positions[s].quantity != 0),
            Decimal(0),
        )

    def net_exposure(self) -> Decimal:
        """Long exposure - short exposure (signed)."""
        return sum(
            (self.positions[s].market_value for s in self.positions
             if self.positions[s].quantity > 0),
            Decimal(0),
        ) - sum(
            (abs(self.positions[s].market_value) for s in self.positions
             if self.positions[s].quantity < 0),
            Decimal(0),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "initial_cash": self.initial_cash,
            "cash": float(self.cash),
            "market_value": float(self.market_value()),
            "equity": float(self.equity()),
            "total_pnl": float(self.total_pnl()),
            "n_positions": sum(1 for p in self.positions.values() if p.quantity != 0),
            "n_trades": self._trade_count,
            "positions": {s: p.to_dict() for s, p in self.positions.items() if p.quantity != 0},
        }
