"""业绩驱动策略测试."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from quant_fund.strategies.china_specific.earnings_drive import (
    EarningsDriveStrategy,
)


class TestEarningsDrive:
    def test_no_picks(self) -> None:
        s = EarningsDriveStrategy()
        bars = {"A.SH": pd.DataFrame({"close": [10]},
                                       index=pd.to_datetime(["2024-12-31"]))}
        sigs = s.on_bars(bars, datetime(2024, 12, 31))
        assert sigs == []

    def test_top_bottom(self) -> None:
        s = EarningsDriveStrategy()
        s.set_quarter_picks(
            quarter="2024Q4",
            top=["A.SH", "B.SH"],
            bottom=["C.SH"],
        )
        bars = {
            "A.SH": pd.DataFrame({"close": [10]},
                                   index=pd.to_datetime(["2024-12-31"])),
            "B.SH": pd.DataFrame({"close": [10]},
                                   index=pd.to_datetime(["2024-12-31"])),
            "C.SH": pd.DataFrame({"close": [10]},
                                   index=pd.to_datetime(["2024-12-31"])),
            "D.SH": pd.DataFrame({"close": [10]},
                                   index=pd.to_datetime(["2024-12-31"])),
        }
        sigs = s.on_bars(bars, datetime(2024, 12, 31))
        # A.SH BUY, B.SH BUY, C.SH SELL, D.SH no signal
        assert len(sigs) == 3
        long_syms = {s.symbol for s in sigs if s.side.value == "BUY"}
        short_syms = {s.symbol for s in sigs if s.side.value == "SELL"}
        assert long_syms == {"A.SH", "B.SH"}
        assert short_syms == {"C.SH"}

    def test_quarter_doesnt_match(self) -> None:
        s = EarningsDriveStrategy()
        s.set_quarter_picks(quarter="2024Q4", top=["A.SH"], bottom=[])
        bars = {"A.SH": pd.DataFrame({"close": [10]},
                                       index=pd.to_datetime(["2025-01-15"]))}
        sigs = s.on_bars(bars, datetime(2025, 1, 15))  # 2025Q1
        assert sigs == []  # 没有匹配季度

    def test_current_quarter(self) -> None:
        s = EarningsDriveStrategy()
        assert s._current_quarter(datetime(2024, 1, 15)) == "2024Q1"
        assert s._current_quarter(datetime(2024, 3, 31)) == "2024Q1"
        assert s._current_quarter(datetime(2024, 4, 1)) == "2024Q2"
        assert s._current_quarter(datetime(2024, 7, 15)) == "2024Q3"
        assert s._current_quarter(datetime(2024, 10, 15)) == "2024Q4"
        assert s._current_quarter(datetime(2024, 12, 31)) == "2024Q4"
