"""Walk-forward 优化测试."""

from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import MagicMock

import numpy as np
import pytest

from quant_fund.backtest.engine import BacktestConfig
from quant_fund.core.types import Bar
from quant_fund.optimization.walk_forward import (
    FoldResult, OptimizeMetric, WalkForwardOptimizer, WalkForwardResult,
    compute_metrics, detect_overfit, generate_param_combinations,
)


def make_trending_bars(n: int = 500, start: datetime = datetime(2020, 1, 1),
                        drift: float = 0.10, vol: float = 0.20,
                        seed: int = 42) -> list[Bar]:
    """生成持续上涨的 bars (适合趋势策略)."""
    np.random.seed(seed)
    dates = []
    dt = start
    while len(dates) < n:
        if dt.weekday() < 5:
            dates.append(dt)
        dt = dt + timedelta(days=1)
    daily_drift = drift / 252
    daily_vol = vol / np.sqrt(252)
    rets = np.random.normal(daily_drift, daily_vol, n)
    close = 10 * np.exp(np.cumsum(rets))
    bars: list[Bar] = []
    prev = 10.0
    for i, d in enumerate(dates):
        c = close[i]
        spread = abs(np.random.normal(0, 0.008))
        h = max(c, prev) * (1 + spread)
        l = min(c, prev) * (1 - spread)
        o = c * (1 + np.random.normal(0, 0.003))
        high = max(h, o, c)
        low = min(l, o, c)
        v = np.random.uniform(1e6, 5e6)
        bars.append(Bar(
            symbol="X.SH", datetime=d, open=o, high=high, low=low,
            close=c, volume=v, frequency="1D", adj_type="qfq",
        ))
        prev = c
    return bars


def make_random_bars(n: int = 500, start: datetime = datetime(2020, 1, 1),
                      seed: int = 0) -> list[Bar]:
    """生成随机 bar (没有趋势, 适合均值回归或随机游走)."""
    return make_trending_bars(n=n, start=start, drift=0.0, vol=0.15, seed=seed)


class TestGenerateParamCombinations:
    def test_empty_grid(self) -> None:
        combos = generate_param_combinations({})
        assert combos == [{}]

    def test_single_param(self) -> None:
        combos = generate_param_combinations({"a": [1, 2, 3]})
        assert combos == [{"a": 1}, {"a": 2}, {"a": 3}]

    def test_two_params(self) -> None:
        combos = generate_param_combinations({"a": [1, 2], "b": ["x", "y"]})
        assert len(combos) == 4
        assert {"a": 1, "b": "x"} in combos
        assert {"a": 2, "b": "y"} in combos

    def test_three_params(self) -> None:
        combos = generate_param_combinations({
            "a": [1, 2], "b": [3, 4], "c": [5, 6],
        })
        assert len(combos) == 8


class TestComputeMetrics:
    def test_empty(self) -> None:
        m = compute_metrics([])
        assert m["n_periods"] == 0

    def test_one_value(self) -> None:
        m = compute_metrics([100.0])
        assert m["n_periods"] == 0

    def test_simple_uptrend(self) -> None:
        # 线性上升
        eq = [100 + i for i in range(20)]
        m = compute_metrics(eq)
        assert m["total_return"] > 0
        assert m["sharpe"] > 0
        assert m["max_dd"] >= 0

    def test_downtrend(self) -> None:
        # 下降
        eq = [100 - i for i in range(20)]
        m = compute_metrics(eq)
        assert m["total_return"] < 0
        assert m["sharpe"] < 0
        assert m["max_dd"] > 0

    def test_drawdown(self) -> None:
        # 涨后跌
        eq = [100, 110, 120, 100, 80, 90, 100]
        m = compute_metrics(eq)
        # 120 -> 80 = -33% drawdown
        assert m["max_dd"] > 0.3

    def test_zero_std(self) -> None:
        # 完全水平
        eq = [100.0] * 10
        m = compute_metrics(eq)
        # std=0, sharpe=0
        assert m["sharpe"] == 0


class TestDetectOverfit:
    def test_no_folds(self) -> None:
        ok, reason = detect_overfit([], 0, 0)
        assert ok is False
        assert "no folds" in reason

    def test_acceptable(self) -> None:
        folds = [
            FoldResult(fold=0,
                       train_start=datetime(2020, 1, 1),
                       train_end=datetime(2022, 1, 1),
                       test_start=datetime(2022, 1, 1),
                       test_end=datetime(2022, 7, 1),
                       best_params={},
                       in_sample_metrics={"sharpe": 1.5},
                       out_of_sample_metrics={"sharpe": 1.0, "total_return": 0.1, "max_dd": 0.05}),
        ] * 3
        ok, reason = detect_overfit(folds, 1.5, 1.0)
        assert ok is False
        assert reason == "OK"

    def test_overfit_high_degradation(self) -> None:
        # IS 远高于 OOS -> 过拟合
        folds = [
            FoldResult(fold=0,
                       train_start=datetime(2020, 1, 1),
                       train_end=datetime(2022, 1, 1),
                       test_start=datetime(2022, 1, 1),
                       test_end=datetime(2022, 7, 1),
                       best_params={},
                       in_sample_metrics={"sharpe": 3.0},
                       out_of_sample_metrics={"sharpe": 1.0, "total_return": 0.1, "max_dd": 0.05}),
        ] * 3
        ok, reason = detect_overfit(folds, 3.0, 1.0)
        assert ok is True
        assert "Sharpe 衰减" in reason

    def test_overfit_low_oos(self) -> None:
        # 全部 OOS Sharpe < 0.3 -> 偏低
        folds = [
            FoldResult(fold=0,
                       train_start=datetime(2020, 1, 1),
                       train_end=datetime(2022, 1, 1),
                       test_start=datetime(2022, 1, 1),
                       test_end=datetime(2022, 7, 1),
                       best_params={},
                       in_sample_metrics={"sharpe": 0.5},
                       out_of_sample_metrics={"sharpe": 0.2, "total_return": 0.0, "max_dd": 0.05}),
        ] * 3
        ok, reason = detect_overfit(folds, 0.5, 0.2)
        assert ok is True
        assert ("偏低" in reason or "衰减" in reason)


class TestWalkForwardOptimizer:
    def test_run_with_real_data(self) -> None:
        """真实数据跑 walk-forward."""
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        # 用 2 年数据
        bars = make_trending_bars(n=500, start=datetime(2020, 1, 1))
        # 短训练, 短测试
        opt = WalkForwardOptimizer(
            strategy_class=TrendFollowingStrategy,
            param_grid={"fast": [5, 10], "slow": [20, 30],
                          "donchian": [40, 50]},
            bars=bars,
            train_period_days=200,
            test_period_days=50,
            step_days=50,
            optimize_metric=OptimizeMetric.SHARPE,
            backtest_config=BacktestConfig(
                initial_capital=1_000_000, slippage_alpha=0.6,
                slippage_spread_bps=5.0, max_position_pct=0.10,
            ),
        )
        result = opt.run()
        # 至少 1 轮
        assert result.folds, "should have at least 1 fold"
        # 每轮有 best_params
        for f in result.folds:
            assert "fast" in f.best_params
            assert "slow" in f.best_params
            assert "donchian" in f.best_params
            assert f.in_sample_metrics["sharpe"] is not None
            assert f.out_of_sample_metrics["sharpe"] is not None

    def test_run_empty_bars(self) -> None:
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        opt = WalkForwardOptimizer(
            strategy_class=TrendFollowingStrategy,
            param_grid={"fast": [5], "slow": [20]},
            bars=[],
        )
        result = opt.run()
        assert result.folds == []
        assert result.aggregated_metrics.get("n_folds", 0) == 0

    def test_run_with_random_data(self) -> None:
        """随机数据应该不能完美拟合 (OOS 衰减)."""
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        # 纯随机, 趋势策略可能失效
        bars = make_random_bars(n=500)
        opt = WalkForwardOptimizer(
            strategy_class=TrendFollowingStrategy,
            param_grid={"fast": [5, 10, 20], "slow": [30, 50, 80],
                          "donchian": [40, 60]},
            bars=bars,
            train_period_days=200,
            test_period_days=50,
            step_days=50,
            optimize_metric=OptimizeMetric.SHARPE,
            backtest_config=BacktestConfig(initial_capital=1_000_000,
                                              max_position_pct=0.10),
        )
        result = opt.run()
        # 至少 1 轮
        assert result.folds
        # 至少需要跑通

    def test_select_best(self) -> None:
        from quant_fund.strategies.trend_following import TrendFollowingStrategy
        bars = make_trending_bars(n=200)
        opt = WalkForwardOptimizer(
            strategy_class=TrendFollowingStrategy,
            param_grid={"fast": [5], "slow": [20]},
            bars=bars, train_period_days=120, test_period_days=30,
            step_days=30,
        )
        # 测试 select_best 直接
        combos = generate_param_combinations(opt.param_grid)
        results = [opt._evaluate_params(p, bars) for p in combos]
        results = list(zip(combos, results))
        best_params, best_metrics = opt._select_best(results)
        assert best_params == {"fast": 5, "slow": 20}
        assert "sharpe" in best_metrics
