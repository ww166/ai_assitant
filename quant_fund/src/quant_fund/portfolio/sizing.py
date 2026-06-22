"""Position sizing strategies.

- Volatility targeting: scale position to a target annualized vol
- Kelly: f* = (p*win - loss) / win, multiplied by a fraction (0.25 default)
- Fixed fraction: simple % of equity
- Equal weight: 1/n of capital

All sizers return a quantity in shares. Use `sizer` factory below for unified API.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


def annual_vol(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Compute annualized volatility from a returns series."""
    if returns is None or len(returns) < 2:
        return 0.0
    return float(returns.std(ddof=0) * math.sqrt(periods_per_year))


def vol_target_size(target_vol: float, realized_vol: float,
                    capital: float, price: float,
                    max_position_pct: float = 0.10) -> float:
    """Size position to hit a target annualized vol, capped by max_position_pct.

    Position notional = capital * min(target_vol / realized_vol, max_position_pct)
    Position size = notional / price
    """
    if price <= 0 or realized_vol <= 0 or target_vol <= 0 or capital <= 0:
        return 0.0
    raw_fraction = min(target_vol / realized_vol, max_position_pct)
    notional = capital * raw_fraction
    return notional / price


def kelly_fraction(win_rate: float, win_loss_ratio: float) -> float:
    """Full Kelly fraction: f* = p - q/b, where b = win/loss ratio."""
    if win_loss_ratio <= 0 or not 0 <= win_rate <= 1:
        return 0.0
    return max(0.0, win_rate - (1 - win_rate) / win_loss_ratio)


def fractional_kelly(win_rate: float, win_loss_ratio: float,
                     fraction: float = 0.25) -> float:
    """Fractional Kelly (e.g. 1/4 Kelly) - safer than full Kelly."""
    return kelly_fraction(win_rate, win_loss_ratio) * fraction


def equal_weight_size(n_symbols: int, capital: float, price: float) -> float:
    """Equal-weight position size (no leverage)."""
    if n_symbols <= 0 or price <= 0 or capital <= 0:
        return 0.0
    return (capital / n_symbols) / price


def fixed_fraction_size(capital: float, fraction: float, price: float) -> float:
    """Position size as a fixed fraction of capital."""
    if not 0 < fraction <= 1 or price <= 0 or capital <= 0:
        return 0.0
    return (capital * fraction) / price


def clip_lot_size(quantity: float, lot_size: int = 100) -> int:
    """Round down to a whole number of lots (A-share standard 100 shares)."""
    if lot_size <= 0 or quantity <= 0:
        return 0
    return int(quantity // lot_size) * lot_size


@dataclass(slots=True)
class Sizer:
    """Unified position sizer.

    methods:
      "vol_target" - vol-targeted
      "equal_weight" - 1/N of capital
      "fixed_fraction" - X% of capital
      "kelly" - fractional Kelly (requires win stats)
    """

    method: str = "vol_target"
    target_vol: float = 0.10
    fixed_fraction: float = 0.10
    kelly_fraction: float = 0.25
    max_position_pct: float = 0.10

    def size(self, capital: float, price: float,
             realized_vol: float | None = None,
             n_open: int | None = None,
             win_rate: float | None = None,
             win_loss_ratio: float | None = None) -> float:
        """Compute the position size in shares."""
        if self.method == "vol_target":
            rv = realized_vol if realized_vol is not None else 0.30
            return vol_target_size(
                self.target_vol, rv, capital, price,
                max_position_pct=self.max_position_pct,
            )
        if self.method == "equal_weight":
            n = n_open if (n_open is not None and n_open > 0) else 1
            return equal_weight_size(n, capital, price)
        if self.method == "fixed_fraction":
            return fixed_fraction_size(capital, self.fixed_fraction, price)
        if self.method == "kelly":
            if win_rate is None or win_loss_ratio is None:
                return fixed_fraction_size(capital, self.fixed_fraction, price)
            f = fractional_kelly(win_rate, win_loss_ratio, self.kelly_fraction)
            return fixed_fraction_size(capital, f, price)
        raise ValueError(f"unknown sizer method: {self.method}")
