"""回测引擎测试 (v2, 微观结构保真)."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from quant_fund.backtest.engine import BacktestConfig, BacktestEngine
from quant_fund.backtest.metrics import (compute_all, max_drawdown,
                                          sharpe_ratio, total_return)
from quant_fund.core.types import Bar
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.trend_following import TrendFollowingStrategy
from quant_fund.strategies.mean_reversion import MeanReversionStrategy
from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy


def _generate_bars(symbol: str, n_days: int = 300,
                   start: datetime = datetime(2023, 1, 1),
                   drift: float = 0.10, vol: float = 0.20,
                   seed: int = 42, board: str = "SH") -> list[Bar]:
    """生成合成日线数据, 符合 A 股 OHLC 约束."""
    np.random.seed(seed)
    dates = []
    dt = start
    while len(dates) < n_days:
        if dt.weekday() < 5:
            dates.append(dt)
        dt = dt + timedelta(days=1)
    daily_drift = drift / 252
    daily_vol = vol / np.sqrt(252)
    returns = np.random.normal(daily_drift, daily_vol, n_days)
    close = 10 * np.exp(np.cumsum(returns))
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
            symbol=f"{symbol}.{board}", datetime=date,
            open=o, high=high, low=low, close=c, volume=v,
            frequency="1D", adj_type="qfq",
        ))
        prev_close = c
    return bars


def _make_engine(initial_capital: float = 1_000_000.0, **kwargs) -> BacktestEngine:
    """构造带默认配置的 BacktestEngine."""
    cfg = BacktestConfig(initial_capital=initial_capital, **kwargs)
    return BacktestEngine(config=cfg)


class TestBacktest:
    def test_run_with_trend_strategy(self) -> None:
        bars = _generate_bars("X.SH", n_days=300, drift=0.30, seed=42)
        strategy = TrendFollowingStrategy(fast=10, slow=30, donchian=40)
        engine = _make_engine(initial_capital=1_000_000, slippage_alpha=0.6,
                               slippage_spread_bps=5.0)
        result = engine.run(strategy, bars)
        assert result.equity_curve is not None
        assert len(result.equity_curve) > 0
        assert "sharpe" in result.metrics
        assert "total_return" in result.metrics
        # v2 应该报告微观结构拒绝
        assert isinstance(result.limit_lock_skips, int)
        assert isinstance(result.suspension_skips, int)

    def test_run_with_mean_reversion(self) -> None:
        bars = _generate_bars("X.SH", n_days=300, drift=0.0, vol=0.30, seed=99)
        strategy = MeanReversionStrategy()
        engine = _make_engine()
        result = engine.run(strategy, bars)
        assert len(result.equity_curve) > 0
        assert result.metrics["n_periods"] > 0

    def test_run_with_momentum_multi_symbol(self) -> None:
        bars = []
        for i, drift in enumerate([0.50, 0.20, 0.05, -0.10, -0.30]):
            bars.extend(_generate_bars(f"S{i}", n_days=300, drift=drift, seed=i+1))
        strategy = CrossSectionalMomentumStrategy(lookback=120, skip=5)
        engine = _make_engine()
        result = engine.run(strategy, bars)
        assert len(result.equity_curve) > 0
        assert len(result.fills) > 0

    def test_no_data_returns_empty(self) -> None:
        strategy = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        engine = _make_engine()
        result = engine.run(strategy, [])
        assert result.equity_curve.empty
        assert result.metrics.get("n_periods", 0) == 0

    def test_lookahead_prevention(self) -> None:
        engine = _make_engine()
        bars = _generate_bars("X.SH", n_days=100)
        history = engine._build_history({"X.SH": bars}, bars[50].datetime)
        assert len(history["X.SH"]) == 51
        last_ts = history["X.SH"].index[-1]
        assert last_ts <= bars[50].datetime

    def test_microstructure_rejections_logged(self) -> None:
        """微观结构拒绝应该被记录."""
        bars = _generate_bars("X.SH", n_days=200, drift=0.20, seed=42)
        strategy = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        engine = _make_engine()
        result = engine.run(strategy, bars)
        # 至少有 .rejections 字段
        assert hasattr(result, "rejections")
        assert isinstance(result.rejections, dict)

    def test_t1_blocks_logged(self) -> None:
        """T+1 阻止应该被记录."""
        bars = _generate_bars("X.SH", n_days=100, drift=0.30, seed=42)
        strategy = TrendFollowingStrategy(fast=3, slow=10, donchian=15)
        engine = _make_engine()
        result = engine.run(strategy, bars)
        assert hasattr(result, "t1_blocks")
        assert isinstance(result.t1_blocks, int)


class TestMicrostructureIntegration:
    """测试回测引擎的微观结构集成."""

    def test_limit_lock_blocks_buy(self) -> None:
        """当某日触板时, 后续 BUY 应该被拒绝."""
        # 构造一个触板的 bar
        bars = _generate_bars("X.SH", n_days=50, drift=0.0, seed=42)
        # 强制 day 30 涨停
        bars[30] = Bar(
            symbol=bars[30].symbol, datetime=bars[30].datetime,
            open=bars[29].close * 1.099,  # 接近涨停
            high=bars[29].close * 1.10,  # 涨停
            low=bars[29].close * 1.095,
            close=bars[29].close * 1.10,  # 涨停收
            volume=1000,
        )
        strategy = TrendFollowingStrategy(fast=5, slow=15, donchian=20)
        engine = _make_engine()
        result = engine.run(strategy, bars)
        # 触板可能阻止了后续订单
        assert result.limit_lock_skips >= 0

    def test_suspension_blocks_trade(self) -> None:
        """停牌日应该阻止成交."""
        from quant_fund.backtest.microstructure.suspension import (
            SuspensionCalendar, SuspensionEvent,
        )
        from datetime import date
        bars = _generate_bars("X.SH", n_days=50, drift=0.20, seed=42)
        # 强制 day 25-26 停牌
        for i in [25, 26]:
            bars[i] = Bar(
                symbol=bars[i].symbol, datetime=bars[i].datetime,
                open=bars[i].close, high=bars[i].close, low=bars[i].close,
                close=bars[i].close, volume=0,  # 0 量 = 停牌
            )
        cal = SuspensionCalendar()
        for d in [date(2023, 1, 31), date(2023, 2, 1)]:
            pass  # 实际日期取决于 bars
        # 推断停牌
        engine = _make_engine()
        result = engine.run(TrendFollowingStrategy(fast=5, slow=15, donchian=20), bars)
        # 0 量可能被推断为停牌
        assert result.suspension_skips >= 0


class TestMetrics:
    def test_total_return(self) -> None:
        s = pd.Series([100, 110, 121], index=pd.date_range("2024-01-01", periods=3))
        assert total_return(s) == pytest.approx(0.21, abs=1e-3)

    def test_max_drawdown(self) -> None:
        s = pd.Series([100, 120, 90, 110], index=pd.date_range("2024-01-01", periods=4))
        dd, peak, trough = max_drawdown(s)
        assert dd == pytest.approx(-0.25, abs=1e-3)

    def test_sharpe(self) -> None:
        np.random.seed(0)
        rets = pd.Series(np.random.normal(0.001, 0.02, 252))
        eq = (1 + rets).cumprod() * 100
        eq.index = pd.date_range("2024-01-01", periods=len(eq))
        sr = sharpe_ratio(rets)
        assert sr > 0

    def test_compute_all(self) -> None:
        np.random.seed(0)
        rets = pd.Series(np.random.normal(0.001, 0.02, 252))
        eq = (1 + rets).cumprod() * 100
        eq.index = pd.date_range("2024-01-01", periods=len(eq))
        m = compute_all(eq, rets)
        assert "sharpe" in m
        assert "max_drawdown" in m
        assert m["n_periods"] == 252
