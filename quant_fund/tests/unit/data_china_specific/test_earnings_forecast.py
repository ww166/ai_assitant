"""业绩预告/快报数据源测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.china_specific.earnings_forecast import (
    EarningsForecast, EarningsSource,
)


@pytest.fixture
def mock_yjbb_df() -> pd.DataFrame:
    return pd.DataFrame({
        "序号": [1, 2],
        "股票代码": ["600000", "300750"],
        "股票简称": ["浦发", "宁德"],
        "每股收益": [0.5, 5.2],
        "营业总收入-营业总收入": [1.7e11, 4.0e11],
        "营业总收入-同比增长": [3.5, 25.0],
        "营业总收入-季度环比增长": [1.2, 8.0],
        "净利润-净利润": [5.0e9, 5.0e10],
        "净利润-同比增长": [10.0, 30.0],
        "所处行业": ["银行", "电池"],
        "最新公告日期": ["2024-01-30", "2024-01-30"],
    })


class TestEarningsForecast:
    def test_symbol_normalized(self) -> None:
        e = EarningsForecast(
            date=datetime(2024, 1, 1), symbol="600000", name="X",
            eps=0.5, revenue=0, revenue_yoy=0, net_profit=0, net_profit_yoy=0,
        )
        assert e.symbol_normalized == "600000.SH"

    def test_symbol_normalized_300(self) -> None:
        e = EarningsForecast(
            date=datetime(2024, 1, 1), symbol="300750", name="X",
            eps=0, revenue=0, revenue_yoy=0, net_profit=0, net_profit_yoy=0,
        )
        assert e.symbol_normalized == "300750.SZ"


class TestEarningsSource:
    def test_fetch_yjbb(self, mock_yjbb_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_yjbb_em.return_value = mock_yjbb_df
        src = EarningsSource(ak_module=mock_ak)
        records = src.fetch_yjbb("20241231")
        assert len(records) == 2
        assert records[0].eps == 0.5
        assert records[1].revenue_yoy == 25.0
        assert records[0].industry == "银行"

    def test_fetch_yjkb(self, mock_yjbb_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        # 业绩快报字段不同
        mock_yjkb_df = pd.DataFrame({
            "股票代码": ["600000"],
            "股票简称": ["浦发"],
            "每股收益": [0.5],
            "营业收入-营业收入": [1e11],
            "营业收入-同比增长": [5.0],
            "净利润-净利润": [5e9],
            "净利润-同比增长": [10.0],
            "所处行业": ["银行"],
            "公告日期": ["2024-01-30"],
        })
        mock_ak.stock_yjkb_em.return_value = mock_yjkb_df
        src = EarningsSource(ak_module=mock_ak)
        records = src.fetch_yjkb("20241231")
        assert len(records) == 1

    def test_period_to_type(self) -> None:
        assert EarningsSource._period_to_type("20241231") == "年报"
        assert EarningsSource._period_to_type("20240630") == "半年报"
        assert EarningsSource._period_to_type("20240331") == "一季报"
        assert EarningsSource._period_to_type("20240930") == "三季报"
        assert EarningsSource._period_to_type("20240501") == "其他"

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_yjbb_em.side_effect = Exception("net err")
        src = EarningsSource(ak_module=mock_ak)
        assert src.fetch_yjbb("20241231") == []
