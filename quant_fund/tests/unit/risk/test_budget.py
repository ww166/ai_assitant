"""Risk budget 单元测试."""

from __future__ import annotations

import math
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from quant_fund.risk.budget import (
    DrawdownConfig, DrawdownReducer, DrawdownState,
    KellyConfig, KellyVolPositionSizer, VolTargetConfig,
    adaptive_weights_by_recent_performance, kelly_weight,
    risk_parity_weights, vol_target_weight,
)


class TestKellyWeight:
    def test_zero_winrate(self) -> None:
        assert kelly_weight(0, 0.05, 0.02) == 0.0

    def test_low_winrate(self) -> None:
        # win_rate=0.3 < 0.4 minimum
        assert kelly_weight(0.3, 0.05, 0.02) == 0.0

    def test_good_kelly(self) -> None:
        # win_rate=0.6, b=0.05/0.02=2.5
        # f* = (0.6*2.5 - 0.4) / 2.5 = (1.5-0.4)/2.5 = 0.44
        # 1/4 Kelly = 0.11
        w = kelly_weight(0.6, 0.05, 0.02)
        assert 0.05 < w < 0.20

    def test_high_kelly_capped(self) -> None:
        # win_rate=0.9, b=5 -> f*=0.88, 1/4=0.22, 但 cap=0.20
        w = kelly_weight(0.9, 0.05, 0.01)
        assert w <= 0.20

    def test_negative_edge_returns_zero(self) -> None:
        # 胜率高于 b 但期望负
        w = kelly_weight(0.4, 0.01, 0.05)  # b=0.2, f*=(0.4*0.2-0.6)/0.2=-2
        assert w == 0.0


class TestVolTargetWeight:
    def test_short_returns_min(self) -> None:
        s = pd.Series([1.0, 1.1, 1.05])
        w = vol_target_weight(s, min_weight=0.01)
        assert w == 0.01

    def test_low_vol_high_weight(self) -> None:
        np.random.seed(42)
        # 极低波动率
        rets = pd.Series(100 + np.cumsum(np.random.randn(60) * 0.01))
        w = vol_target_weight(rets, target_vol=0.10, lookback=60,
                                max_weight=0.20)
        # 低 vol -> 高 weight (cap 0.20)
        assert w >= 0.10
        assert w <= 0.20

    def test_high_vol_low_weight(self) -> None:
        np.random.seed(42)
        # 高波动 (104% 年化)
        rets_high = pd.Series(100 + np.cumsum(np.random.randn(60) * 5))
        w_high = vol_target_weight(rets_high, target_vol=0.10, lookback=60,
                                     min_weight=0.01, max_weight=0.20)
        # 低波动 (~7% 年化)
        np.random.seed(43)
        rets_low = pd.Series(100 + np.cumsum(np.random.randn(60) * 0.05))
        w_low = vol_target_weight(rets_low, target_vol=0.10, lookback=60,
                                    min_weight=0.01, max_weight=0.20)
        # 高 vol 的权重应该明显低于低 vol
        assert w_high < w_low
        # 高 vol 应该是 cap 的低值
        assert w_high < 0.15


class TestRiskParity:
    def test_empty(self) -> None:
        assert risk_parity_weights(pd.DataFrame()) == {}

    def test_basic(self) -> None:
        np.random.seed(42)
        df = pd.DataFrame({
            "A": np.random.randn(60) * 0.01,
            "B": np.random.randn(60) * 0.05,  # 高 vol
        })
        w = risk_parity_weights(df)
        assert abs(sum(w.values()) - 1.0) < 0.01
        # 高 vol 的 B 权重应该更小
        assert w["A"] > w["B"]

    def test_zero_vol_handled(self) -> None:
        df = pd.DataFrame({
            "A": np.zeros(60),  # 零波动
            "B": np.random.randn(60) * 0.01,
        })
        w = risk_parity_weights(df)
        # A 应该被过滤
        assert "B" in w


class TestAdaptiveWeights:
    def test_empty(self) -> None:
        assert adaptive_weights_by_recent_performance({}) == {}

    def test_high_sharpe_gets_more(self) -> None:
        # good: 强正收益, 低 vol -> 高 sharpe
        s_good = pd.Series([0.01, 0.02, 0.015, 0.01, 0.018, 0.02, 0.015] * 5)
        # bad: 强负收益, 高 vol -> 低 sharpe
        s_bad = pd.Series([-0.02, 0.01, -0.03, 0.02, -0.025, 0.01, -0.03] * 5)
        w = adaptive_weights_by_recent_performance({"good": s_good, "bad": s_bad})
        assert w["good"] > w["bad"]
        assert abs(sum(w.values()) - 1.0) < 0.01

    def test_min_weight_floor(self) -> None:
        s = pd.Series(np.random.randn(30) * 0.01)
        w = adaptive_weights_by_recent_performance({"x": s})
        assert w["x"] >= 0.05


class TestDrawdownReducer:
    def test_initial(self) -> None:
        r = DrawdownReducer()
        st = r.update(1_000_000)
        assert st.current_dd == 0.0
        assert st.position_scale == 1.0
        assert st.level == "NORMAL"

    def test_soft_dd(self) -> None:
        r = DrawdownReducer(DrawdownConfig(soft_dd=0.05, hard_dd=0.10,
                                              kill_dd=0.20))
        r.update(1_000_000)
        st = r.update(940_000)  # -6%
        assert st.level == "SOFT"
        assert st.position_scale == 0.7

    def test_hard_dd(self) -> None:
        r = DrawdownReducer(DrawdownConfig(soft_dd=0.05, hard_dd=0.10,
                                              kill_dd=0.20))
        r.update(1_000_000)
        st = r.update(890_000)  # -11%
        assert st.level == "HARD"
        assert st.position_scale == 0.4

    def test_kill_dd(self) -> None:
        cb_called = []
        r = DrawdownReducer(DrawdownConfig(soft_dd=0.05, hard_dd=0.10,
                                              kill_dd=0.20),
                              kill_callback=lambda dd: cb_called.append(dd))
        r.update(1_000_000)
        st = r.update(790_000)  # -21%
        assert st.level == "KILLED"
        assert st.position_scale == 0.0
        assert len(cb_called) == 1

    def test_recovery(self) -> None:
        r = DrawdownReducer(DrawdownConfig(soft_dd=0.05, hard_dd=0.10,
                                              kill_dd=0.20,
                                              recovery_dd=0.02))
        r.update(1_000_000)
        r.update(940_000)  # SOFT
        st = r.update(990_000)  # -1% (恢复)
        assert st.level == "NORMAL"
        assert st.position_scale == 1.0

    def test_history_recorded(self) -> None:
        r = DrawdownReducer()
        r.update(1_000_000)
        r.update(900_000)
        r.update(990_000)
        assert len(r._history) >= 1
        d = r.to_dict()
        assert "current_dd" in d
        assert "level" in d


class TestKellyVolPositionSizer:
    def test_basic(self) -> None:
        sizer = KellyVolPositionSizer()
        np.random.seed(42)
        rets = pd.Series(100 + np.cumsum(np.random.randn(60) * 0.5))
        out = sizer.compute(rets)
        assert "vol_target_weight" in out
        assert "kelly_weight" in out
        assert "combined_weight" in out

    def test_with_kelly_data(self) -> None:
        sizer = KellyVolPositionSizer()
        np.random.seed(42)
        rets = pd.Series(100 + np.cumsum(np.random.randn(60) * 0.5))
        out = sizer.compute(rets, win_rate=0.6, avg_win=0.05, avg_loss=0.02)
        assert out["kelly_weight"] > 0
        # combined 应该在 vol 和 kelly 之间
        assert (min(out["vol_target_weight"], out["kelly_weight"])
                <= out["combined_weight"]
                <= max(out["vol_target_weight"], out["kelly_weight"]))
