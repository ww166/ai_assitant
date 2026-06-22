"""Technical indicator signals.

Each signal computes a value in [-1, 1] representing the "longness" of the
position. These are the building blocks of trend, mean-reversion, and
momentum strategies.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from quant_fund.signals.base import Signal


class MovingAverageCrossSignal(Signal):
    """MA crossover: +1 when fast > slow, -1 when fast < slow.

    params: fast=10, slow=30, ma_type="sma"|"ema"
    """

    name = "ma_cross"
    description = "Moving average crossover signal"

    def __init__(self, fast: int = 10, slow: int = 30, ma_type: str = "sma",
                 **kwargs: Any) -> None:
        super().__init__(fast=fast, slow=slow, ma_type=ma_type, **kwargs)
        if fast <= 0 or slow <= 0:
            raise ValueError("fast/slow must be positive")
        if fast >= slow:
            raise ValueError("fast must be < slow")

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        if p["ma_type"] == "ema":
            fast_ma = df["close"].ewm(span=p["fast"], adjust=False).mean()
            slow_ma = df["close"].ewm(span=p["slow"], adjust=False).mean()
        else:
            fast_ma = df["close"].rolling(p["fast"]).mean()
            slow_ma = df["close"].rolling(p["slow"]).mean()
        # raw value: (fast - slow) / slow as a fractional gap
        return (fast_ma - slow_ma) / slow_ma.replace(0, np.nan)


class RSISignal(Signal):
    """Relative Strength Index (mean reversion style).

    Returns +1 when RSI is low (oversold - buy), -1 when overbought.
    params: period=14, oversold=30, overbought=70
    """

    name = "rsi"
    description = "RSI mean-reversion signal"

    def __init__(self, period: int = 14, oversold: float = 30,
                 overbought: float = 70, **kwargs: Any) -> None:
        super().__init__(period=period, oversold=oversold,
                         overbought=overbought, **kwargs)
        if period <= 0:
            raise ValueError("period must be positive")

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        delta = df["close"].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1.0 / p["period"], adjust=False).mean()
        avg_loss = loss.ewm(alpha=1.0 / p["period"], adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - 100 / (1 + rs)
        # Map RSI to signal: low RSI -> positive signal (oversold = buy)
        # high RSI -> negative signal (overbought = sell)
        # Linear interpolation
        signal = (p["overbought"] - rsi) / (p["overbought"] - p["oversold"]) * 2 - 1
        return signal.clip(-1, 1)


class MACDSignal(Signal):
    """MACD signal: histogram normalized by close price.

    params: fast=12, slow=26, signal_period=9
    """

    name = "macd"
    description = "MACD momentum signal"

    def __init__(self, fast: int = 12, slow: int = 26,
                 signal_period: int = 9, **kwargs: Any) -> None:
        super().__init__(fast=fast, slow=slow, signal_period=signal_period,
                         **kwargs)
        if fast >= slow:
            raise ValueError("fast must be < slow")

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        ema_fast = df["close"].ewm(span=p["fast"], adjust=False).mean()
        ema_slow = df["close"].ewm(span=p["slow"], adjust=False).mean()
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=p["signal_period"], adjust=False).mean()
        hist = macd - signal_line
        # Normalize by close price
        return hist / df["close"].replace(0, np.nan)


class BollingerBandSignal(Signal):
    """Bollinger band mean-reversion signal.

    +1 at lower band (buy), -1 at upper band (sell).
    params: period=20, num_std=2.0
    """

    name = "bollinger"
    description = "Bollinger band mean-reversion signal"

    def __init__(self, period: int = 20, num_std: float = 2.0, **kwargs: Any) -> None:
        super().__init__(period=period, num_std=num_std, **kwargs)

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        mid = df["close"].rolling(p["period"]).mean()
        std = df["close"].rolling(p["period"]).std()
        upper = mid + p["num_std"] * std
        lower = mid - p["num_std"] * std
        # %B: where is close within the bands
        # 0 = lower band, 1 = upper band
        band_width = (upper - lower).replace(0, np.nan)
        pct_b = (df["close"] - lower) / band_width
        # Convert to [-1, 1] signal: 1.0 - 2*pct_b
        # pct_b=0 -> signal=+1 (buy at lower band)
        # pct_b=0.5 -> signal=0 (middle)
        # pct_b=1 -> signal=-1 (sell at upper band)
        return 1.0 - 2 * pct_b


class ATRBreakoutSignal(Signal):
    """ATR-based volatility breakout (trend-following).

    +1 when close > upper channel (breakout), -1 when close < lower.
    params: period=20, multiplier=2.0
    """

    name = "atr_breakout"
    description = "ATR-based volatility breakout"

    def __init__(self, period: int = 20, multiplier: float = 2.0,
                 **kwargs: Any) -> None:
        super().__init__(period=period, multiplier=multiplier, **kwargs)

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        high = df["high"]
        low = df["low"]
        close = df["close"]
        prev_close = close.shift(1)
        tr = pd.concat([
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1.0 / p["period"], adjust=False).mean()
        mid = close.rolling(p["period"]).mean()
        upper = mid + p["multiplier"] * atr
        lower = mid - p["multiplier"] * atr
        # Distance from middle, scaled by ATR
        return ((close - mid) / atr.replace(0, np.nan)).clip(-3, 3) / 3


class MomentumSignal(Signal):
    """N-period momentum (cross-sectional style).

    +1 when strong positive momentum, -1 when strong negative.
    params: lookback=60, skip=5 (avoid mean-reversion at 1-day scale)
    """

    name = "momentum"
    description = "N-period price momentum"

    def __init__(self, lookback: int = 60, skip: int = 5, **kwargs: Any) -> None:
        super().__init__(lookback=lookback, skip=skip, **kwargs)
        if lookback <= 0 or skip < 0:
            raise ValueError("lookback must be positive, skip >= 0")

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        # Return over [t-skip-N, t-skip]
        ret = df["close"].pct_change(periods=p["lookback"], fill_method=None) \
                .shift(p["skip"])
        # Z-score the return vs its own history
        mean = ret.rolling(252, min_periods=60).mean()
        std = ret.rolling(252, min_periods=60).std()
        z = (ret - mean) / std.replace(0, np.nan)
        return z.clip(-3, 3) / 3


class ZScoreSignal(Signal):
    """Mean reversion: z-score of close vs its rolling mean.

    params: period=20
    """

    name = "zscore"
    description = "Rolling z-score mean-reversion"

    def __init__(self, period: int = 20, **kwargs: Any) -> None:
        super().__init__(period=period, **kwargs)

    def compute(self, df: pd.DataFrame) -> pd.Series:
        p = self.params
        mean = df["close"].rolling(p["period"]).mean()
        std = df["close"].rolling(p["period"]).std()
        z = (df["close"] - mean) / std.replace(0, np.nan)
        # Mean-reverting: high z -> short, low z -> long
        return -z.clip(-3, 3) / 3
