"""Trend following strategy.

Long-term trend following using MA crossover + Donchian channel confirmation.
Classic managed-futures style adapted to equities.

Signals:
- Enter LONG when fast MA > slow MA AND close > middle Donchian
- Enter SHORT when fast MA < slow MA AND close < middle Donchian
- EXIT (opposite) when conditions flip

We use a "if-have-position-send-exit-signal" pattern, with explicit
strength inversion when an opposite signal arrives.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class TrendFollowingStrategy(Strategy):
    """MA cross + Donchian confirmation trend-following.

    Emits a fresh signal every bar:
    - +strength (BUY) when uptrend, -strength (SELL) when downtrend, 0 when flat
    - The strength drives the position size in the backtest engine.
    """

    name = "trend_following"
    description = "MA cross with Donchian channel confirmation"
    version = "0.1.0"

    def __init__(self, fast: int = 20, slow: int = 60,
                 donchian: int = 80, **kwargs: Any) -> None:
        super().__init__(fast=fast, slow=slow, donchian=donchian, **kwargs)
        if fast >= slow:
            raise ValueError("fast must be < slow")
        if donchian < slow:
            raise ValueError("donchian must be >= slow")

    def warmup_period(self) -> int:
        return max(self.params["slow"], self.params["donchian"]) + 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        signals: list[Signal] = []
        p = self.params
        for symbol, df in bars_by_symbol.items():
            if df is None or len(df) < self.warmup_period():
                continue
            close = df["close"]
            high = df["high"]
            low = df["low"]

            fast_ma = close.rolling(p["fast"]).mean()
            slow_ma = close.rolling(p["slow"]).mean()

            donchian_high = high.rolling(p["donchian"]).max()
            donchian_low = low.rolling(p["donchian"]).min()
            donchian_mid = (donchian_high + donchian_low) / 2

            if len(close) < 1:
                continue
            f = fast_ma.iloc[-1]
            s = slow_ma.iloc[-1]
            c = close.iloc[-1]
            mid = donchian_mid.iloc[-1]

            if pd.isna(f) or pd.isna(s) or pd.isna(mid) or pd.isna(c):
                continue

            # Determine desired side
            if f > s and c > mid:
                # Uptrend -> LONG with strength proportional to gap
                strength = min(1.0, (f - s) / s / 0.05)
                signals.append(Signal(
                    symbol=symbol, datetime=current_time, side=Side.BUY,
                    strength=strength, strategy_id=self.strategy_id,
                ))
            elif f < s and c < mid:
                # Downtrend -> SHORT
                strength = min(1.0, (s - f) / s / 0.05)
                signals.append(Signal(
                    symbol=symbol, datetime=current_time, side=Side.SELL,
                    strength=-strength, strategy_id=self.strategy_id,
                ))
            # else: no signal (existing position will be reduced by backtest engine)
        return signals
