"""Test Sizing functions."""

import math
import pandas as pd
import numpy as np

from quant_fund.portfolio.sizing import (
    annual_vol, vol_target_size, kelly_fraction, fractional_kelly,
    equal_weight_size, fixed_fraction_size, clip_lot_size, Sizer,
)


class TestSizing:
    def test_annual_vol(self) -> None:
        np.random.seed(42)
        rets = pd.Series(np.random.randn(252) * 0.01)
        v = annual_vol(rets)
        assert 0.05 < v < 0.30

    def test_vol_target_size(self) -> None:
        # 0.10/0.20 = 0.5, * 100000 / 10 = 5000 股
        w = vol_target_size(
            target_vol=0.10, realized_vol=0.20,
            capital=100000, price=10.0,
        )
        assert w == 1000  # cap by max_position_pct=0.10

    def test_vol_target_size_low_vol(self) -> None:
        # 低 vol -> 高 weight, 但 cap by max_position_pct=0.10
        # 0.10/0.05=2.0, cap 到 0.10 -> 10000/10=1000 股
        w = vol_target_size(
            target_vol=0.10, realized_vol=0.05,
            capital=100000, price=10.0,
        )
        assert w == 1000

    def test_kelly_fraction(self) -> None:
        # f* = 0.6 - 0.4/2 = 0.4
        f = kelly_fraction(win_rate=0.6, win_loss_ratio=2.0)
        assert 0.3 < f < 0.5

    def test_fractional_kelly(self) -> None:
        # 0.4 * 0.25 = 0.1
        f = fractional_kelly(win_rate=0.6, win_loss_ratio=2.0, fraction=0.25)
        assert 0.05 < f < 0.15

    def test_equal_weight(self) -> None:
        # 1000000/10/10 = 10000 股
        w = equal_weight_size(n_symbols=10, capital=1_000_000, price=10.0)
        assert w == 10000

    def test_fixed_fraction(self) -> None:
        w = fixed_fraction_size(capital=100_000, fraction=0.05, price=10.0)
        # 5000 / 10 = 500
        assert w == 500

    def test_clip_lot_size(self) -> None:
        assert clip_lot_size(150) == 100
        assert clip_lot_size(250) == 200
        assert clip_lot_size(50) == 0
        assert clip_lot_size(100) == 100


class TestSizer:
    def test_construction(self) -> None:
        s = Sizer(method="vol_target", target_vol=0.10)
        assert s.method == "vol_target"
        assert s.target_vol == 0.10

    def test_repr(self) -> None:
        s = Sizer(method="vol_target")
        r = repr(s)
        assert "Sizer" in r
        assert "vol_target" in r
