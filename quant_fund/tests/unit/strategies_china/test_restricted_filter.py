"""限售解禁过滤器测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from quant_fund.data.china_specific.restricted_release import ReleaseEvent
from quant_fund.strategies.china_specific.restricted_filter import (
    ReleasePressureFilter,
)


def make_event(symbol: str, date: datetime,
                pct: float = 0.05) -> ReleaseEvent:
    return ReleaseEvent(
        date=date, symbol=symbol, name="X", release_type="定向增发",
        release_shares=1e8, actual_release_shares=1e8,
        actual_release_value=1e9, pct_of_market_cap=pct,
        close_before=10, pct_before_20d=0, pct_after_20d=0,
    )


class TestReleasePressureFilter:
    def test_no_event(self) -> None:
        f = ReleasePressureFilter()
        assert f.pressure_score("X.SH", datetime(2024, 12, 1)) == 0

    def test_extreme_pressure(self) -> None:
        f = ReleasePressureFilter()
        ev = make_event("X.SH", datetime(2024, 12, 15), pct=0.12)
        f._cache = [ev]
        # 解禁日
        score = f.pressure_score("X.SH", datetime(2024, 12, 15))
        assert score >= 0.9
        # 10 天前
        score_pre = f.pressure_score("X.SH", datetime(2024, 12, 5))
        assert 0.4 < score_pre < score

    def test_high_pressure(self) -> None:
        f = ReleasePressureFilter()
        ev = make_event("X.SH", datetime(2024, 12, 15), pct=0.07)
        f._cache = [ev]
        score = f.pressure_score("X.SH", datetime(2024, 12, 15))
        assert 0.4 < score < 0.6

    def test_outside_window(self) -> None:
        f = ReleasePressureFilter()
        ev = make_event("X.SH", datetime(2024, 12, 15))
        f._cache = [ev]
        # 30 天前
        assert f.pressure_score("X.SH", datetime(2024, 11, 15)) == 0

    def test_should_reduce(self) -> None:
        f = ReleasePressureFilter()
        ev = make_event("X.SH", datetime(2024, 12, 15), pct=0.15)
        f._cache = [ev]
        should_reduce, mult = f.should_reduce("X.SH", datetime(2024, 12, 15))
        assert should_reduce is True
        assert mult == 0.0  # 极端压力 -> 清仓

    def test_should_reduce_moderate(self) -> None:
        f = ReleasePressureFilter()
        ev = make_event("X.SH", datetime(2024, 12, 15), pct=0.07)
        f._cache = [ev]
        should_reduce, mult = f.should_reduce("X.SH", datetime(2024, 12, 14))
        assert should_reduce is True
        assert mult == 0.5  # 中等压力 -> 减半

    def test_should_reduce_no(self) -> None:
        f = ReleasePressureFilter()
        ev = make_event("X.SH", datetime(2024, 12, 15), pct=0.02)
        f._cache = [ev]
        should_reduce, mult = f.should_reduce("X.SH", datetime(2024, 12, 15))
        assert should_reduce is False
        assert mult == 1.0
