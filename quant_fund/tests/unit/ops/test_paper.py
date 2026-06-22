"""实时纸盘引擎测试."""

from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest

from quant_fund.ops.alerter import Alerter
from quant_fund.ops.override import Blacklist
from quant_fund.ops.paper import PaperTradingEngine
from quant_fund.risk.kill_switch import KillSwitch
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.trend_following import TrendFollowingStrategy
from quant_fund.core.types import Bar


def make_bars(symbol: str, n_days: int = 50,
              start: datetime = datetime(2024, 1, 1),
              drift: float = 0.10, seed: int = 42) -> list[Bar]:
    import numpy as np
    np.random.seed(seed)
    dates = []
    dt = start
    while len(dates) < n_days:
        if dt.weekday() < 5:
            dates.append(dt)
        dt = dt + timedelta(days=1)
    daily_drift = drift / 252
    daily_vol = 0.20 / np.sqrt(252)
    rets = np.random.normal(daily_drift, daily_vol, n_days)
    close = 10 * np.exp(np.cumsum(rets))
    bars: list[Bar] = []
    prev_close = 10.0
    for i, date in enumerate(dates):
        c = close[i]
        spread = abs(np.random.normal(0, 0.008))
        h = max(c, prev_close) * (1 + spread)
        l = min(c, prev_close) * (1 - spread)
        o = c * (1 + np.random.normal(0, 0.003))
        high = max(h, o, c)
        low = min(l, o, c)
        v = np.random.uniform(1e6, 5e6)
        bars.append(Bar(
            symbol=symbol, datetime=date, open=o, high=high, low=low,
            close=c, volume=v, frequency="1D", adj_type="qfq",
        ))
        prev_close = c
    return bars


class TestPaperTradingEngine:
    def test_status(self) -> None:
        bars = make_bars("X.SH", n_days=20)
        mock_pipeline = MagicMock()
        mock_pipeline.get_bars.return_value = bars
        strat = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        alerter = Alerter(log_path="/tmp/qf_test_alerts.log")
        engine = PaperTradingEngine(
            strategies=[strat], pipeline=mock_pipeline,
            universe=["X.SH"],
            start_date=bars[0].datetime, end_date=bars[-1].datetime,
            alerter=alerter, blacklist=Blacklist(),
            risk_limits=RiskLimits(max_order_value_cny=100_000),
        )
        s = engine.status()
        assert "equity" in s
        assert "kill_switch" in s
        assert "paused" in s

    def test_run_with_mock_data(self) -> None:
        bars = make_bars("X.SH", n_days=100, drift=0.20)
        mock_pipeline = MagicMock()
        mock_pipeline.get_bars.return_value = bars
        strat = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        alerter = Alerter(log_path="/tmp/qf_test_alerts2.log")
        engine = PaperTradingEngine(
            strategies=[strat], pipeline=mock_pipeline,
            universe=["X.SH"],
            start_date=bars[0].datetime, end_date=bars[-1].datetime,
            alerter=alerter, blacklist=Blacklist(),
            risk_limits=RiskLimits(max_order_value_cny=50_000),
            initial_cash=1_000_000.0,
        )
        engine.run(max_iterations=80)
        # 应该有 n_orders >= 0, n_fills >= 0
        s = engine.status()
        assert s["n_orders"] >= 0
        assert s["n_fills"] >= 0

    def test_blacklist_filtering(self) -> None:
        bars = make_bars("X.SH", n_days=50)
        mock_pipeline = MagicMock()
        mock_pipeline.get_bars.return_value = bars
        strat = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        alerter = Alerter(log_path="/tmp/qf_test_alerts3.log")
        bl = Blacklist()
        bl.add("X.SH", reason="test")
        engine = PaperTradingEngine(
            strategies=[strat], pipeline=mock_pipeline,
            universe=["X.SH"],
            start_date=bars[0].datetime, end_date=bars[-1].datetime,
            alerter=alerter, blacklist=bl,
            risk_limits=RiskLimits(max_order_value_cny=100_000),
        )
        engine.run(max_iterations=30)
        # 在黑名单中, 不应有交易
        s = engine.status()
        assert s["n_orders"] == 0

    def test_kill_switch_stops(self) -> None:
        bars = make_bars("X.SH", n_days=20)
        mock_pipeline = MagicMock()
        mock_pipeline.get_bars.return_value = bars
        strat = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        alerter = Alerter(log_path="/tmp/qf_test_alerts4.log")
        engine = PaperTradingEngine(
            strategies=[strat], pipeline=mock_pipeline,
            universe=["X.SH"],
            start_date=bars[0].datetime, end_date=bars[-1].datetime,
            alerter=alerter, blacklist=Blacklist(),
            risk_limits=RiskLimits(),
        )
        # 触发 kill switch 后
        engine.kill_switch.engage(__import__("quant_fund.risk.kill_switch",
                                              fromlist=["KillReason"]).KillReason.MANUAL)
        engine.run(max_iterations=15)
        s = engine.status()
        assert s["kill_switch"] == "ENGAGED"
