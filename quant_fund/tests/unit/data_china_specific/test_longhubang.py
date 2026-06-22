"""龙虎榜数据源测试 (用 mock 数据, 避免依赖网络)."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.china_specific.longhubang import (
    LonghubangRecord, LonghubangSource,
)


@pytest.fixture
def mock_lhb_df() -> pd.DataFrame:
    return pd.DataFrame({
        "序号": [1, 2, 3],
        "代码": ["600000", "000001", "300750"],
        "名称": ["浦发银行", "平安银行", "宁德时代"],
        "上榜日": ["2024-12-04", "2024-12-04", "2024-12-04"],
        "收盘价": [10.0, 12.0, 250.0],
        "涨跌幅": [9.95, 5.5, 19.95],
        "龙虎榜净买额": [100.0, -50.0, 200.0],  # 万元
        "龙虎榜买入额": [1000.0, 200.0, 1000.0],
        "龙虎榜卖出额": [900.0, 250.0, 800.0],
        "龙虎榜成交额": [1900.0, 450.0, 1800.0],
        "市场总成交额": [5000.0, 3000.0, 8000.0],
        "换手率": [5.0, 3.0, 8.0],
        "流通市值": [3.0e8, 2.0e8, 1.0e9],
        "上榜原因": ["涨幅偏离值达7%", "换手率达20%", "涨幅达15%"],
        "上榜后1日": [3.0, -1.0, 5.0],
        "上榜后5日": [5.0, -3.0, 10.0],
    })


class TestLonghubangRecord:
    def test_basic(self) -> None:
        rec = LonghubangRecord(
            date=datetime(2024, 1, 1), symbol="600000.SH",
            name="浦发", close=10.0, change_pct=10.0,
            net_buy_amount=100_000, buy_amount=1_000_000,
            sell_amount=900_000, turnover=1_900_000,
            market_turnover=5_000_000, turnover_rate=5.0,
            free_market_cap=3e8, reason="涨幅偏离",
        )
        assert rec.net_buy_ratio() == pytest.approx(0.02, abs=1e-4)
        assert rec.is_strong_buy(threshold=0.015) is True
        assert rec.is_strong_buy(threshold=0.05) is False

    def test_zero_market_turnover(self) -> None:
        rec = LonghubangRecord(
            date=datetime(2024, 1, 1), symbol="X", name="X",
            close=1, change_pct=0, net_buy_amount=0,
            buy_amount=0, sell_amount=0, turnover=0,
            market_turnover=0, turnover_rate=0,
            free_market_cap=0, reason="",
        )
        assert rec.net_buy_ratio() == 0


class TestLonghubangSource:
    def test_fetch(self, mock_lhb_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_lhb_detail_em.return_value = mock_lhb_df
        src = LonghubangSource(ak_module=mock_ak)
        records = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 10))
        assert len(records) == 3
        # 检查第一个
        r0 = records[0]
        assert r0.symbol == "600000.SH"
        assert r0.close == 10.0
        assert r0.net_buy_amount == 100.0  # akshare 直接给出元
        assert r0.buy_amount == 1000.0
        # 涨幅 9.95%, 主板 ±10%, 应该视为强买入
        assert r0.change_pct == 9.95

    def test_fetch_with_symbol_filter(self, mock_lhb_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_lhb_detail_em.return_value = mock_lhb_df
        src = LonghubangSource(ak_module=mock_ak)
        records = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 10),
                             symbol="000001")
        assert len(records) == 1
        assert records[0].symbol == "000001.SZ"

    def test_fetch_failure_returns_empty(self) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_lhb_detail_em.side_effect = Exception("timeout")
        src = LonghubangSource(ak_module=mock_ak)
        records = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 10))
        assert records == []

    def test_fetch_empty_df(self) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_lhb_detail_em.return_value = pd.DataFrame()
        src = LonghubangSource(ak_module=mock_ak)
        records = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 10))
        assert records == []
