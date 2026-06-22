"""Mean reversion strategies.

Buy oversold conditions, sell overbought. Uses Bollinger Bands + RSI.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.strategies.base import Strategy


class MeanReversionStrategy(Strategy):
    """Bollinger band + RSI mean-reversion."""

    name = "mean_reversion"
    description = "Bollinger band + RSI mean reversion"
    version = "0.1.0"

    def __init__(self, bb_period: int = 20, bb_std: float = 2.0,
                 rsi_period: int = 14, rsi_oversold: float = 30,
                 rsi_overbought: float = 70,
                 exit_zscore: float = 0.5, **kwargs: Any) -> None:
        super().__init__(
            bb_period=bb_period, bb_std=bb_std, rsi_period=rsi_period,
            rsi_oversold=rsi_oversold, rsi_overbought=rsi_overbought,
            exit_zscore=exit_zscore, **kwargs,
        )

    def warmup_period(self) -> int:
        return max(self.params["bb_period"], self.params["rsi_period"]) + 1

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        signals: list[Signal] = []
        p = self.params
        for symbol, df in bars_by_symbol.items():
            if df is None or len(df) < self.warmup_period():
                continue
            close = df["close"]
            mid = close.rolling(p["bb_period"]).mean()
            std = close.rolling(p["bb_period"]).std()
            upper = mid + p["bb_std"] * std
            lower = mid - p["bb_std"] * std

            # RSI
            delta = close.diff()
            gain = delta.clip(lower=0)
            loss = -delta.clip(upper=0)
            avg_gain = gain.ewm(alpha=1.0 / p["rsi_period"], adjust=False).mean()
            avg_loss = loss.ewm(alpha=1.0 / p["rsi_period"], adjust=False).mean()
            rs = avg_gain / avg_loss.replace(0, pd.NA)
            rsi = 100 - 100 / (1 + rs)

            c = close.iloc[-1]
            l = lower.iloc[-1]
            u = upper.iloc[-1]
            r = rsi.iloc[-1]
            if pd.isna(c) or pd.isna(l) or pd.isna(u) or pd.isna(r):
                continue

            # Buy when oversold (close <= lower band AND RSI < oversold)
            if c <= l and r < p["rsi_oversold"]:
                strength = min(1.0, (p["rsi_oversold"] - r) / 30 + 0.5)
                signals.append(Signal(
                    symbol=symbol, datetime=current_time, side=Side.BUY,
                    strength=strength, strategy_id=self.strategy_id,
                ))
            # Sell when overbought
            elif c >= u and r > p["rsi_overbought"]:
                strength = -min(1.0, (r - p["rsi_overbought"]) / 30 + 0.5)
                signals.append(Signal(
                    symbol=symbol, datetime=current_time, side=Side.SELL,
                    strength=strength, strategy_id=self.strategy_id,
                ))
        return signals
