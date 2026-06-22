"""Regime 检测器测试."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from quant_fund.regime.detector import MarketRegime, RegimeDetector


def make_trending(n: int = 200, drift: float = 0.001, vol: float = 0.01,
                   seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    rets = np.random.normal(drift, vol, n)
    close = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame({
        "close": close, "open": close, "high": close * 1.005,
        "low": close * 0.995, "volume": 1e6,
    }, index=pd.date_range("2023-01-01", periods=n))


class TestRegimeDetector:
    def test_bull_market(self) -> None:
        df = make_trending(drift=0.003, vol=0.01, n=200)  # 强趋势
        d = RegimeDetector()
        state = d.detect(df)
        # 强上升 + 20 日动量 > 0 -> BULL
        assert state.regime in (MarketRegime.BULL, MarketRegime.SIDEWAYS)
        assert state.trend_strength > 0
        assert state.momentum_20d > 0

    def test_bear_market(self) -> None:
        df = make_trending(drift=-0.003, vol=0.01, n=200)
        d = RegimeDetector()
        state = d.detect(df)
        assert state.regime in (MarketRegime.BEAR, MarketRegime.SIDEWAYS)
        assert state.momentum_20d < 0

    def test_crash(self) -> None:
        df = make_trending(drift=0.001, vol=0.01, n=60)
        # 模拟 20 日内 -20% 暴跌
        df.iloc[-20:, df.columns.get_loc("close")] *= 0.80
        d = RegimeDetector()
        state = d.detect(df)
        assert state.regime == MarketRegime.CRASH
        assert state.confidence > 0.5

    def test_sideways(self) -> None:
        np.random.seed(0)
        rets = np.random.normal(0, 0.005, 200)
        close = 100 + np.cumsum(rets) * 0.1  # 极小动量
        df = pd.DataFrame({"close": close}, index=pd.date_range("2023-01-01", periods=200))
        d = RegimeDetector()
        state = d.detect(df)
        # 弱动量 + 短均线接近长均线 -> SIDEWAYS 或弱 BULL/BEAR
        assert state.regime in (MarketRegime.SIDEWAYS,
                                  MarketRegime.BULL, MarketRegime.BEAR)

    def test_breadth_override(self) -> None:
        # 强上升趋势但市场宽度 < 30% -> SIDEWAYS
        df = make_trending(drift=0.003, vol=0.01, n=200)
        d = RegimeDetector()
        state = d.detect(df, breadth=0.2)
        # bull 阈值触发, 但 breadth < 0.3 修正
        if state.momentum_20d >= 0.05:  # 确实是 bull
            assert state.regime == MarketRegime.SIDEWAYS

    def test_too_short_data(self) -> None:
        df = make_trending(n=30)  # 不够 60 日
        d = RegimeDetector()
        state = d.detect(df)
        assert state.regime == MarketRegime.SIDEWAYS
        assert state.confidence == 0.0

    def test_to_dict(self) -> None:
        df = make_trending(n=200)
        d = RegimeDetector()
        state = d.detect(df)
        d_dict = state.to_dict()
        assert "regime" in d_dict
        assert "confidence" in d_dict
        assert "momentum_20d" in d_dict
        assert "volatility_20d" in d_dict
        assert "timestamp" in d_dict
