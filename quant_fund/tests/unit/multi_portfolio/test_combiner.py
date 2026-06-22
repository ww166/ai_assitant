"""多策略组合器测试."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.portfolio.multi.combiner import (
    StrategyCombiner, StrategyPerformance, StrategyWeight,
)
from quant_fund.regime.detector import MarketRegime, RegimeState


def make_sig(symbol: str, side: Side, strength: float,
              dt: datetime | None = None,
              strategy_id: str = "test") -> Signal:
    return Signal(
        symbol=symbol, datetime=dt or datetime.now(),
        side=side, strength=strength, strategy_id=strategy_id,
    )


class TestStrategyPerformance:
    def test_empty(self) -> None:
        p = StrategyPerformance(name="test")
        assert p.sharpe == 0.0
        assert p.max_drawdown == 0.0
        assert p.lookback_returns == []

    def test_update_with_positive_returns(self) -> None:
        p = StrategyPerformance(name="test")
        for i in range(20):
            p.update(0.001)  # 每天 +0.1%
        assert p.sharpe > 0
        assert p.max_drawdown == 0.0

    def test_update_with_drawdown(self) -> None:
        p = StrategyPerformance(name="test")
        for i in range(20):
            p.update(-0.01)  # 每天 -1%
        assert p.sharpe < 0
        assert p.max_drawdown > 0.1

    def test_lookback_capped_at_60(self) -> None:
        p = StrategyPerformance(name="test")
        for i in range(100):
            p.update(0.001)
        assert len(p.lookback_returns) == 60


class TestStrategyCombiner:
    def test_register(self) -> None:
        c = StrategyCombiner()
        c.register("strat_a", weight=0.5)
        c.register("strat_b", weight=0.5)
        assert "strat_a" in c._weights
        assert "strat_b" in c._weights
        assert c._weights["strat_a"].weight == 0.5

    def test_set_weights_normalized(self) -> None:
        c = StrategyCombiner()
        c.register("a", weight=0.1)
        c.register("b", weight=0.1)
        c.set_weights({"a": 1.0, "b": 3.0})  # 4 总和
        # 归一化后
        assert abs(c._weights["a"].weight - 0.25) < 1e-6
        assert abs(c._weights["b"].weight - 0.75) < 1e-6

    def test_combine_single_strat(self) -> None:
        c = StrategyCombiner()
        c.register("a", weight=1.0)
        sigs = c.combine({
            "a": [make_sig("X", Side.BUY, 0.8)],
        })
        assert len(sigs) == 1
        assert sigs[0].symbol == "X"
        assert sigs[0].side == Side.BUY
        assert abs(sigs[0].strength - 0.8) < 1e-6

    def test_combine_two_strats(self) -> None:
        c = StrategyCombiner()
        c.register("a", weight=0.5)
        c.register("b", weight=0.5)
        sigs = c.combine({
            "a": [make_sig("X", Side.BUY, 0.6, strategy_id="a")],
            "b": [make_sig("X", Side.BUY, 0.4, strategy_id="b")],
        })
        assert len(sigs) == 1
        # strength = 0.6*0.5 + 0.4*0.5 = 0.5
        assert abs(sigs[0].strength - 0.5) < 1e-6

    def test_combine_conflicting_signals(self) -> None:
        """A 看多, B 看空, 加权后中性 -> 不出信号 (abs < 0.05)."""
        c = StrategyCombiner()
        c.register("a", weight=0.5)
        c.register("b", weight=0.5)
        sigs = c.combine({
            "a": [make_sig("X", Side.BUY, 0.3, strategy_id="a")],
            "b": [make_sig("X", Side.SELL, -0.3, strategy_id="b")],
        })
        # strength = 0.3*0.5 + (-0.3)*0.5 = 0
        assert sigs == []  # 弱信号被过滤

    def test_combine_disjoint_symbols(self) -> None:
        c = StrategyCombiner()
        c.register("a", weight=1.0)
        sigs = c.combine({
            "a": [
                make_sig("X", Side.BUY, 0.8),
                make_sig("Y", Side.SELL, -0.6),
            ],
        })
        assert len(sigs) == 2
        syms = {s.symbol: s for s in sigs}
        assert syms["X"].side == Side.BUY
        assert syms["Y"].side == Side.SELL

    def test_filter_weak_signal(self) -> None:
        c = StrategyCombiner()
        c.register("a", weight=1.0)
        sigs = c.combine({"a": [make_sig("X", Side.BUY, 0.03)]})
        assert sigs == []  # 0.03 < 0.05 阈值

    def test_set_regime_weights(self) -> None:
        c = StrategyCombiner()
        c.register("a")
        c.register("b")
        c.set_regime_weights(MarketRegime.BULL, {"a": 1.0, "b": 0.0})
        c.set_regime_weights(MarketRegime.BEAR, {"a": 0.0, "b": 1.0})
        # 默认无 regime -> 全部启用
        c.set_current_regime(RegimeState(
            regime=MarketRegime.BULL, confidence=1.0,
            trend_strength=0, momentum_20d=0, volatility_20d=0,
            breadth=0, timestamp=datetime.now(),
        ))
        active = c.get_active_weights()
        assert active == {"a": 1.0}
        # 切换到 BEAR
        c.set_current_regime(RegimeState(
            regime=MarketRegime.BEAR, confidence=1.0,
            trend_strength=0, momentum_20d=0, volatility_20d=0,
            breadth=0, timestamp=datetime.now(),
        ))
        active = c.get_active_weights()
        assert active == {"b": 1.0}

    def test_report_performance(self) -> None:
        c = StrategyCombiner()
        c.register("a")
        c.report_performance("a", 0.01)
        c.report_performance("a", 0.02)
        c.report_performance("a", -0.01)
        perf = c._performances["a"]
        assert len(perf.lookback_returns) == 3

    def test_compute_risk_parity_weights(self) -> None:
        c = StrategyCombiner()
        c.register("low_vol")
        c.register("high_vol")
        # low_vol 收益 0.1%/天 (低波动)
        for _ in range(30):
            c.report_performance("low_vol", 0.001)
        # high_vol 收益波动大
        np.random.seed(0)
        for _ in range(30):
            c.report_performance("high_vol", float(np.random.normal(0, 0.03)))
        weights = c.compute_risk_parity_weights()
        # 低波动应该获得更高权重
        assert weights["low_vol"] > weights["high_vol"]

    def test_compute_adaptive_weights(self) -> None:
        c = StrategyCombiner()
        c.register("good")
        c.register("bad")
        # good 持续正收益
        for _ in range(30):
            c.report_performance("good", 0.01)
        # bad 持续负收益
        for _ in range(30):
            c.report_performance("bad", -0.01)
        weights = c.compute_adaptive_weights()
        assert weights["good"] > weights["bad"]

    def test_status(self) -> None:
        c = StrategyCombiner(method="equal_weight")
        c.register("a")
        c.register("b")
        c.set_weights({"a": 0.5, "b": 0.5})
        c.report_performance("a", 0.01)
        s = c.status()
        assert s["method"] == "equal_weight"
        assert "a" in s["registered_strategies"]
        assert "a" in s["performances"]
