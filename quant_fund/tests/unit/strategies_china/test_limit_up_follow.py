"""涨停板预期策略测试."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from quant_fund.strategies.china_specific.limit_up_follow import (
    LimitUpFollowStrategy,
)


def make_strong_bar(n: int = 30, change_pct: float = 0.095,
                     vol_ratio: float = 2.0) -> pd.DataFrame:
    """构造一个最后一天大涨 9.5% 的日线."""
    np.random.seed(0)
    close = np.full(n, 10.0)
    close[-2] = 10.0
    close[-1] = 10.0 * (1 + change_pct)
    volume = np.full(n, 1_000_000.0)
    volume[-1] = 1_000_000 * vol_ratio
    volume[:-1] = np.random.uniform(800_000, 1_200_000, n - 1)
    # 振幅 > 3% (策略要求)
    high = close * 1.02
    low = close * 0.98
    open_ = close + np.random.normal(0, 0.05, n)
    high = np.maximum(np.maximum(high, open_), close)
    low = np.minimum(np.minimum(low, open_), close)
    df = pd.DataFrame({
        "open": open_, "high": high, "low": low,
        "close": close, "volume": volume,
    }, index=pd.date_range("2024-01-01", periods=n, freq="D"))
    return df


class TestLimitUpFollow:
    def test_no_signal_when_flat(self) -> None:
        s = LimitUpFollowStrategy()
        df = make_strong_bar(change_pct=0.0)
        bars = {"600000.SH": df}
        sigs = s.on_bars(bars, df.index[-1].to_pydatetime())
        assert sigs == []

    def test_strong_buy(self) -> None:
        s = LimitUpFollowStrategy()
        df = make_strong_bar(change_pct=0.095, vol_ratio=2.0)
        bars = {"600000.SH": df}
        sigs = s.on_bars(bars, df.index[-1].to_pydatetime())
        assert len(sigs) == 1
        assert sigs[0].side.value == "BUY"
        assert sigs[0].strength > 0.9

    def test_insufficient_volume_no_signal(self) -> None:
        s = LimitUpFollowStrategy(volume_ratio=2.0)
        df = make_strong_bar(change_pct=0.095, vol_ratio=1.0)  # 不放量
        bars = {"600000.SH": df}
        sigs = s.on_bars(bars, df.index[-1].to_pydatetime())
        assert sigs == []

    def test_already_limit_up_no_signal(self) -> None:
        """已经涨停 (>9.9%) 不算预期 (一字板)."""
        s = LimitUpFollowStrategy()
        df = make_strong_bar(change_pct=0.105, vol_ratio=2.0)  # 10.5% (主板触板)
        bars = {"600000.SH": df}
        sigs = s.on_bars(bars, df.index[-1].to_pydatetime())
        assert sigs == []

    def test_small_amplitude_no_signal(self) -> None:
        s = LimitUpFollowStrategy()
        df = make_strong_bar(change_pct=0.095, vol_ratio=2.0)
        # 强制振幅小
        df.iloc[-1, df.columns.get_loc("high")] = df.iloc[-1]["close"] * 1.001
        df.iloc[-1, df.columns.get_loc("low")] = df.iloc[-1]["close"] * 0.9995
        bars = {"600000.SH": df}
        sigs = s.on_bars(bars, df.index[-1].to_pydatetime())
        assert sigs == []

    def test_warmup(self) -> None:
        s = LimitUpFollowStrategy(lookback=20)
        assert s.warmup_period() == 21
