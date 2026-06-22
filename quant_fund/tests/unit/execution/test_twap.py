"""TWAP / 新股提醒测试."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from quant_fund.core.enums import OrderType, Side
from quant_fund.execution.twap import (
    AlgoType, OrderSlice, TWAPConfig, TWAPExecutor,
    fetch_ipo_calendar,
)


class TestTWAPExecutor:
    def test_basic_split(self) -> None:
        exec = TWAPExecutor(TWAPConfig(n_slices=5))
        start = datetime(2024, 6, 1, 10, 0)
        end = datetime(2024, 6, 1, 11, 0)
        slices = exec.split(
            symbol="600519.SH", side=Side.BUY,
            total_qty=1000, total_notional=100_000,
            start_time=start, end_time=end,
            current_price=100.0,
        )
        assert len(slices) == 5
        assert all(s.symbol == "600519.SH" for s in slices)
        assert all(s.side == Side.BUY for s in slices)
        # 每笔 200 股
        assert all(s.quantity == 200 for s in slices)
        # 限价
        assert all(s.price is not None and s.price > 100 for s in slices)

    def test_min_notional(self) -> None:
        """总金额 < 5 * min_slice_notional -> 不拆."""
        exec = TWAPExecutor(TWAPConfig(n_slices=5, min_slice_notional=10_000))
        start = datetime(2024, 6, 1, 10, 0)
        end = datetime(2024, 6, 1, 11, 0)
        slices = exec.split(
            symbol="X", side=Side.BUY,
            total_qty=100, total_notional=3_000,  # 太小
            start_time=start, end_time=end,
            current_price=100.0,
        )
        # 1 笔
        assert len(slices) == 1
        assert slices[0].quantity == 100

    def test_invalid_time(self) -> None:
        exec = TWAPExecutor()
        start = datetime(2024, 6, 1, 11, 0)
        end = datetime(2024, 6, 1, 10, 0)  # 早于 start
        slices = exec.split("X", Side.BUY, 100, 10_000, start, end, 100.0)
        assert slices == []

    def test_avoid_open_close(self) -> None:
        """9:30 开盘 + 15:00 收盘 跳过."""
        exec = TWAPExecutor(TWAPConfig(
            n_slices=3, interval_minutes=5,
            open_buffer_minutes=15, close_buffer_minutes=15,
        ))
        start = datetime(2024, 6, 1, 9, 30)  # 开盘
        end = datetime(2024, 6, 1, 10, 30)
        slices = exec.split("X", Side.BUY, 300, 30_000, start, end, 100.0)
        # 第一笔应该在 9:45 之后
        if slices:
            assert slices[0].scheduled_at >= datetime(2024, 6, 1, 9, 45)

    def test_sell_side_lower_price(self) -> None:
        exec = TWAPExecutor(TWAPConfig(use_limit=True, limit_offset_bps=5.0))
        slices = exec.split(
            "X", Side.SELL, 100, 10_000,
            datetime(2024, 6, 1, 10, 0), datetime(2024, 6, 1, 11, 0),
            current_price=100.0,
        )
        # 卖单限价 = 100 - 100*0.0005 = 99.95
        assert slices[0].price == pytest.approx(99.95, rel=0.01)

    def test_market_orders(self) -> None:
        exec = TWAPExecutor(TWAPConfig(use_limit=False, n_slices=3))
        slices = exec.split("X", Side.BUY, 300, 30_000,
                              datetime(2024, 6, 1, 10, 0),
                              datetime(2024, 6, 1, 11, 0), 100.0)
        assert all(s.order_type == OrderType.MARKET for s in slices)
        assert all(s.price is None for s in slices)

    def test_split_simple(self) -> None:
        exec = TWAPExecutor(TWAPConfig(n_slices=5, min_slice_notional=1000))
        n = exec.split_simple(50_000)
        assert 1 <= n <= 5

    def test_split_simple_zero(self) -> None:
        exec = TWAPExecutor()
        assert exec.split_simple(0) == 0


@pytest.mark.integration
class TestIPOCalendar:
    """真实网络拉取新股数据 (需网络)."""

    def test_fetch_ipo_calendar(self) -> None:
        ipo = fetch_ipo_calendar(days_ahead=30)
        # 网络 OK 的话应该有数据
        assert isinstance(ipo, list)
