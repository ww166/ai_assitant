"""Multi-strategy + Regime-aware wrapper 测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.regime.detector import MarketRegime
from quant_fund.strategies.base import Strategy
from quant_fund.strategies.mean_reversion import MeanReversionStrategy
from quant_fund.strategies.multi_strategy import RegimeAwareMultiStrategy
from quant_fund.strategies.trend_following import TrendFollowingStrategy


def _make_index_df(n: int = 100, base: float = 3000.0) -> pd.DataFrame:
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    prices = base + np.cumsum(np.random.randn(n) * 5)
    return pd.DataFrame({
        "open": prices, "high": prices + 10,
        "low": prices - 10, "close": prices,
        "volume": [1e8] * n,
    }, index=dates)


def _make_stock_df(n: int = 100) -> pd.DataFrame:
    np.random.seed(7)
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    prices = 100 + np.cumsum(np.random.randn(n) * 1)
    return pd.DataFrame({
        "open": prices, "high": prices + 1,
        "low": prices - 1, "close": prices,
        "volume": [1e6] * n,
    }, index=dates)


class TestRegimeAwareMultiStrategy:
    def test_empty_strategies(self) -> None:
        ms = RegimeAwareMultiStrategy()
        sigs = ms.on_bars({}, datetime.now())
        assert sigs == []

    def test_default_strategies(self) -> None:
        ms = RegimeAwareMultiStrategy(strategies=[
            TrendFollowingStrategy(),
            MeanReversionStrategy(),
        ])
        assert len(ms.strategies) == 2
        assert ms.combiner is not None

    def test_warmup_period(self) -> None:
        ms = RegimeAwareMultiStrategy(strategies=[
            TrendFollowingStrategy(short_window=20, long_window=60),
        ], warmup_bars=100)
        assert ms.warmup_period() == 100

    def test_add_strategy(self) -> None:
        ms = RegimeAwareMultiStrategy()
        ms.add_strategy(TrendFollowingStrategy())
        assert len(ms.strategies) == 1
        assert "trend_following" in ms.combiner._weights

    def test_on_bars_with_index(self) -> None:
        ms = RegimeAwareMultiStrategy(
            strategies=[TrendFollowingStrategy(short_window=20, long_window=60)],
            index_symbol="000300.SH",
        )
        idx = _make_index_df(100)
        stock = _make_stock_df(100)
        bars = {"000300.SH": idx, "600519.SH": stock}
        sigs = ms.on_bars(bars, datetime(2024, 4, 15))
        assert isinstance(sigs, list)

    def test_on_bars_no_index(self) -> None:
        ms = RegimeAwareMultiStrategy(
            strategies=[TrendFollowingStrategy()],
            index_symbol="000300.SH",
        )
        stock = _make_stock_df(100)
        bars = {"600519.SH": stock}
        sigs = ms.on_bars(bars, datetime(2024, 4, 15))
        assert isinstance(sigs, list)
        assert ms._last_regime is not None
        assert ms._last_regime.regime == MarketRegime.SIDEWAYS

    def test_strategy_failure_handled(self) -> None:
        bad = MagicMock(spec=Strategy)
        bad.name = "bad"
        bad.on_bars.side_effect = RuntimeError("boom")
        good = TrendFollowingStrategy()
        ms = RegimeAwareMultiStrategy(strategies=[bad, good])
        idx = _make_index_df(100)
        stock = _make_stock_df(100)
        bars = {"000300.SH": idx, "600519.SH": stock}
        sigs = ms.on_bars(bars, datetime(2024, 4, 15))
        assert isinstance(sigs, list)

    def test_regime_aware_weights(self) -> None:
        ms = RegimeAwareMultiStrategy(
            strategies=[TrendFollowingStrategy()],
        )
        ms.combiner.set_regime_weights(MarketRegime.BULL, {
            "trend_following": 0.8,
        })
        weights = ms.combiner.get_active_weights()
        assert "trend_following" in weights
