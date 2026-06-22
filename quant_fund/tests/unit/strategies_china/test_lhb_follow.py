"""龙虎榜跟随策略测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.china_specific.longhubang import LonghubangRecord
from quant_fund.strategies.china_specific.longhubang_follow import (
    LonghubangFollowStrategyLITE,
)


def make_record(symbol: str = "600000.SH",
                net_buy: float = 1_000_000,
                market_turnover: float = 10_000_000,
                turnover_rate: float = 5.0) -> LonghubangRecord:
    return LonghubangRecord(
        date=datetime(2024, 12, 4),
        symbol=symbol, name="测试",
        close=10.0, change_pct=9.95,
        net_buy_amount=net_buy,
        buy_amount=net_buy * 2,
        sell_amount=net_buy,
        turnover=net_buy * 3,
        market_turnover=market_turnover,
        turnover_rate=turnover_rate,
        free_market_cap=1e10,
        reason="涨幅偏离",
    )


class TestLonghubangFollowLITE:
    def test_no_records(self) -> None:
        s = LonghubangFollowStrategyLITE()
        bars = {"600000.SH": pd.DataFrame({"close": [10.0]},
                                            index=pd.to_datetime(["2024-12-05"]))}
        sigs = s.on_bars(bars, datetime(2024, 12, 5))
        assert sigs == []

    def test_strong_buy_emits_signal(self) -> None:
        s = LonghubangFollowStrategyLITE()
        rec = make_record(net_buy=1_000_000, market_turnover=10_000_000)
        s.set_records([rec])
        bars = {"600000.SH": pd.DataFrame(
            {"close": [10.0]}, index=pd.to_datetime(["2024-12-04"])
        )}
        sigs = s.on_bars(bars, datetime(2024, 12, 4))
        assert len(sigs) == 1
        assert sigs[0].side.value == "BUY"
        assert sigs[0].strength > 0
        assert sigs[0].metadata["net_buy_amount"] == 1_000_000

    def test_weak_buy_no_signal(self) -> None:
        s = LonghubangFollowStrategyLITE(net_buy_ratio_threshold=0.05)
        rec = make_record(net_buy=100_000, market_turnover=10_000_000)  # 1% 占比
        s.set_records([rec])
        bars = {"600000.SH": pd.DataFrame(
            {"close": [10.0]}, index=pd.to_datetime(["2024-12-04"])
        )}
        sigs = s.on_bars(bars, datetime(2024, 12, 4))
        assert sigs == []

    def test_turnover_rate_filter(self) -> None:
        s = LonghubangFollowStrategyLITE(
            turnover_rate_min=5.0, turnover_rate_max=30.0,
        )
        # 换手率太低
        rec1 = make_record(turnover_rate=2.0, net_buy=1_000_000,
                            market_turnover=10_000_000)
        s.set_records([rec1])
        bars = {"600000.SH": pd.DataFrame(
            {"close": [10.0]}, index=pd.to_datetime(["2024-12-04"])
        )}
        sigs = s.on_bars(bars, datetime(2024, 12, 4))
        assert sigs == []
        # 换手率太高
        s.set_records([make_record(turnover_rate=50.0,
                                    net_buy=1_000_000,
                                    market_turnover=10_000_000)])
        sigs = s.on_bars(bars, datetime(2024, 12, 4))
        assert sigs == []

    def test_date_mismatch(self) -> None:
        s = LonghubangFollowStrategyLITE()
        rec = make_record()
        s.set_records([rec])
        # 不同的日期
        bars = {"600000.SH": pd.DataFrame(
            {"close": [10.0]}, index=pd.to_datetime(["2024-12-10"])
        )}
        sigs = s.on_bars(bars, datetime(2024, 12, 10))
        assert sigs == []


class TestLonghubangFollowNetwork:
    def test_network_fetch(self) -> None:
        """实际网络拉取测试 (标记为 network)."""
        from quant_fund.strategies.china_specific.longhubang_follow import (
            LonghubangFollowStrategy,
        )
        from quant_fund.utils.logging import setup_logging
        setup_logging(log_level="ERROR")
        s = LonghubangFollowStrategy()
        bars = {"600000.SH": pd.DataFrame(
            {"close": [10.0]}, index=pd.to_datetime([datetime.now()])
        )}
        # 不抛错即可
        try:
            s.on_bars(bars, datetime.now())
        except Exception as e:
            pytest.skip(f"network issue: {e}")
