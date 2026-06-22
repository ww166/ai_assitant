"""北向资金跟随策略测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.strategies.china_specific.northbound_follow import (
    NorthboundFlowStrategyLITE,
)


def make_bar(symbol: str = "510300.SH", date: str = "2024-12-04"):
    return {symbol: pd.DataFrame(
        {"close": [4.0]},
        index=pd.to_datetime([date]),
    )}


class TestNorthboundFlowLITE:
    def test_no_data(self) -> None:
        s = NorthboundFlowStrategyLITE(target_symbol="510300.SH")
        sigs = s.on_bars(make_bar(), datetime(2024, 12, 4))
        assert sigs == []

    def test_strong_inflow_buy(self) -> None:
        s = NorthboundFlowStrategyLITE(target_symbol="510300.SH",
                                        strong_inflow=50.0)
        # 5 天累计 60 亿 (12-04 + 前 4 天)
        s.set_daily_totals({
            "2024-11-30": 10.0, "2024-12-01": 10.0,
            "2024-12-02": 15.0, "2024-12-03": 15.0,
            "2024-12-04": 10.0,  # current day
        })
        sigs = s.on_bars(make_bar(), datetime(2024, 12, 4))
        assert len(sigs) == 1
        assert sigs[0].side.value == "BUY"
        assert sigs[0].strength == 1.0

    def test_strong_outflow_sell(self) -> None:
        s = NorthboundFlowStrategyLITE(target_symbol="510300.SH",
                                        strong_outflow=-50.0)
        s.set_daily_totals({
            "2024-11-30": -10.0, "2024-12-01": -15.0,
            "2024-12-02": -15.0, "2024-12-03": -10.0,
            "2024-12-04": -20.0,  # current day
        })
        sigs = s.on_bars(make_bar(), datetime(2024, 12, 4))
        assert len(sigs) == 1
        assert sigs[0].side.value == "SELL"

    def test_hold_when_neutral(self) -> None:
        s = NorthboundFlowStrategyLITE(target_symbol="510300.SH")
        s.set_daily_totals({"2024-12-04": 10.0})
        sigs = s.on_bars(make_bar(), datetime(2024, 12, 4))
        assert sigs == []

    def test_wrong_symbol_no_signal(self) -> None:
        s = NorthboundFlowStrategyLITE(target_symbol="510300.SH")
        s.set_daily_totals({"2024-12-04": 100.0})
        sigs = s.on_bars({"OTHER.SH": pd.DataFrame(
            {"close": [4.0]}, index=pd.to_datetime(["2024-12-04"])
        )}, datetime(2024, 12, 4))
        assert sigs == []
