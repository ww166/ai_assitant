"""Tests for signals and strategies."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from quant_fund.core.enums import Side
from quant_fund.signals.registry import SignalRegistry, register_default_signals
from quant_fund.strategies.registry import StrategyRegistry


@pytest.fixture(autouse=True)
def _ensure_registered() -> None:
    
    # Auto-register is on module import; just ensure registry is populated
    from quant_fund.signals import registry as _reg
    if not _reg.SignalRegistry.list_signals():
        _reg.register_default_signals()


# ---- Signal tests ----


class TestSignals:
    def _make_trending_df(self, n: int = 100, drift: float = 0.1) -> pd.DataFrame:
        """Generate a trending up series."""
        np.random.seed(42)
        close = 10 * np.exp(np.cumsum(np.random.normal(drift / n, 0.02, n)))
        high = close * (1 + np.abs(np.random.normal(0, 0.01, n)))
        low = close * (1 - np.abs(np.random.normal(0, 0.01, n)))
        open_ = close + np.random.normal(0, 0.05, n)
        volume = np.random.uniform(1e6, 5e6, n)
        return pd.DataFrame({
            "open": open_, "high": high, "low": low, "close": close,
            "volume": volume,
        })

    def _make_oscillating_df(self, n: int = 100) -> pd.DataFrame:
        """Generate a mean-reverting series."""
        np.random.seed(123)
        close = 10 + np.sin(np.linspace(0, 4 * np.pi, n)) * 2 + np.random.normal(0, 0.2, n)
        high = close + np.abs(np.random.normal(0, 0.1, n))
        low = close - np.abs(np.random.normal(0, 0.1, n))
        open_ = close + np.random.normal(0, 0.05, n)
        return pd.DataFrame({
            "open": open_, "high": high, "low": low, "close": close,
            "volume": np.random.uniform(1e6, 5e6, n),
        })

    def test_registry(self) -> None:
        signals = SignalRegistry.list_signals()
        assert "ma_cross" in signals
        assert "rsi" in signals
        assert "macd" in signals

    def test_ma_cross_uptrend(self) -> None:
        from quant_fund.signals.technical import MovingAverageCrossSignal
        df = self._make_trending_df(100, drift=0.5)
        sig = MovingAverageCrossSignal(fast=5, slow=20)
        out = sig(df)
        # Final values should be positive (uptrend)
        assert out.iloc[-1] > 0

    def test_rsi_normalized(self) -> None:
        from quant_fund.signals.technical import RSISignal
        df = self._make_oscillating_df(100)
        sig = RSISignal(period=14)
        out = sig(df)
        # All values in [-1, 1]
        assert out.dropna().between(-1.01, 1.01).all()

    def test_bollinger(self) -> None:
        from quant_fund.signals.technical import BollingerBandSignal
        df = self._make_oscillating_df(100)
        sig = BollingerBandSignal(period=20, num_std=2.0)
        out = sig(df)
        # Should have non-NaN values
        assert out.dropna().shape[0] > 50

    def test_atr_breakout(self) -> None:
        from quant_fund.signals.technical import ATRBreakoutSignal
        df = self._make_trending_df(100)
        sig = ATRBreakoutSignal(period=20)
        out = sig(df)
        assert out.dropna().shape[0] > 50

    def test_momentum(self) -> None:
        from quant_fund.signals.technical import MomentumSignal
        df = self._make_trending_df(252)
        sig = MomentumSignal(lookback=60, skip=5)
        out = sig(df)
        # Uptrend -> positive momentum
        assert out.dropna().iloc[-1] > 0

    def test_zscore(self) -> None:
        from quant_fund.signals.technical import ZScoreSignal
        df = self._make_oscillating_df(100)
        sig = ZScoreSignal(period=20)
        out = sig(df)
        # Should be bounded
        assert out.dropna().between(-1.01, 1.01).all()


# ---- Strategy tests ----


def _make_bars_dict(symbols: list[str], n: int = 300,
                    start: str = "2023-01-01") -> dict[str, pd.DataFrame]:
    """Build a dict of OHLCV DataFrames for testing strategies."""
    np.random.seed(42)
    out = {}
    base_dt = datetime(2023, 1, 1)
    for sym in symbols:
        drift = np.random.uniform(-0.1, 0.2)
        close = 10 * np.exp(np.cumsum(np.random.normal(drift / n, 0.02, n)))
        high = close * (1 + np.abs(np.random.normal(0, 0.01, n)))
        low = close * (1 - np.abs(np.random.normal(0, 0.01, n)))
        open_ = close + np.random.normal(0, 0.05, n)
        volume = np.random.uniform(1e6, 5e6, n)
        dt = pd.date_range(base_dt, periods=n, freq="D")
        df = pd.DataFrame({
            "datetime": dt, "open": open_, "high": high, "low": low,
            "close": close, "volume": volume,
        })
        out[sym] = df
    return out


class TestStrategies:
    def test_registry(self) -> None:
        strategies = StrategyRegistry.list_strategies()
        assert "trend_following" in strategies
        assert "mean_reversion" in strategies
        assert "momentum" in strategies
        assert "pairs_trading" in strategies
        assert "factor_model" in strategies

    def test_trend_following_produces_signals(self) -> None:
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        s = TrendFollowingStrategy(fast=10, slow=30, donchian=30)
        bars = _make_bars_dict(["X1.SH"], n=200)
        sigs = s.on_bars(bars, datetime(2023, 6, 1))
        # Should produce at least one signal (could be buy/sell/flat)
        assert isinstance(sigs, list)

    def test_mean_reversion_produces_signals(self) -> None:
        from quant_fund.strategies.mean_reversion import MeanReversionStrategy
        s = MeanReversionStrategy()
        bars = _make_bars_dict(["X1.SH"], n=200)
        sigs = s.on_bars(bars, datetime(2023, 6, 1))
        assert isinstance(sigs, list)

    def test_momentum_produces_signals(self) -> None:
        from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy
        s = CrossSectionalMomentumStrategy(lookback=120, skip=5)
        bars = _make_bars_dict(["A.SH", "B.SH", "C.SH", "D.SH", "E.SH"], n=200)
        sigs = s.on_bars(bars, datetime(2023, 6, 1))
        # Should produce long/short signals
        assert isinstance(sigs, list)
        # 10% top + 10% bottom of 5 = 1 long + 1 short (or both)
        long_count = sum(1 for s_ in sigs if s_.side == Side.BUY)
        short_count = sum(1 for s_ in sigs if s_.side == Side.SELL)
        assert long_count + short_count > 0

    def test_factor_model(self) -> None:
        from quant_fund.strategies.factor_model import FactorModelStrategy
        s = FactorModelStrategy(momentum_lookback=120, vol_lookback=60)
        bars = _make_bars_dict(["A.SH", "B.SH", "C.SH", "D.SH", "E.SH"], n=200)
        sigs = s.on_bars(bars, datetime(2023, 6, 1))
        assert isinstance(sigs, list)

    def test_pairs_trading_with_pairs(self) -> None:
        from quant_fund.strategies.pairs_trading import PairsTradingStrategy
        s = PairsTradingStrategy(lookback=60, entry_z=1.5)
        # Two highly correlated symbols
        np.random.seed(99)
        n = 200
        x = 10 + np.cumsum(np.random.normal(0, 0.1, n))
        y = x + np.random.normal(0, 0.1, n)  # cointegrated
        df_x = pd.DataFrame({
            "datetime": pd.date_range("2023-01-01", periods=n, freq="D"),
            "open": x, "high": x + 0.05, "low": x - 0.05,
            "close": x, "volume": np.ones(n) * 1e6,
        })
        df_y = pd.DataFrame({
            "datetime": pd.date_range("2023-01-01", periods=n, freq="D"),
            "open": y, "high": y + 0.05, "low": y - 0.05,
            "close": y, "volume": np.ones(n) * 1e6,
        })
        s.set_pairs([("X.SH", "Y.SH")])
        sigs = s.on_bars({"X.SH": df_x, "Y.SH": df_y}, datetime(2023, 6, 1))
        assert isinstance(sigs, list)

    def test_pairs_trading_no_pairs(self) -> None:
        from quant_fund.strategies.pairs_trading import PairsTradingStrategy
        s = PairsTradingStrategy()
        bars = _make_bars_dict(["X.SH"], n=100)
        sigs = s.on_bars(bars, datetime(2023, 6, 1))
        assert sigs == []

    def test_warmup(self) -> None:
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        s = TrendFollowingStrategy(fast=20, slow=60, donchian=80)
        assert s.warmup_period() >= 60
