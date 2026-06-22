"""限售解禁数据源测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.china_specific.restricted_release import (
    ReleaseEvent, RestrictedReleaseSource,
)


@pytest.fixture
def mock_release_df() -> pd.DataFrame:
    return pd.DataFrame({
        "序号": [1, 2],
        "股票代码": ["600000", "300750"],
        "股票简称": ["浦发银行", "宁德时代"],
        "解禁时间": ["2024-12-15", "2024-12-20"],
        "限售股类型": ["定向增发", "首发原股东限售"],
        "解禁数量": [1e8, 5e7],
        "实际解禁数量": [1e8, 5e7],
        "实际解禁市值": [10.0, 50.0],  # 亿元
        "占解禁前流通市值比例": [0.10, 0.05],
        "解禁前一交易日收盘价": [10.0, 250.0],
        "解禁前20日涨跌幅": [3.0, 10.0],
        "解禁后20日涨跌幅": [-5.0, 8.0],
    })


class TestReleaseEvent:
    def test_high_pressure(self) -> None:
        e = ReleaseEvent(
            date=datetime(2024, 1, 1), symbol="X", name="X",
            release_type="X", release_shares=0, actual_release_shares=0,
            actual_release_value=0, pct_of_market_cap=0.10,
            close_before=10, pct_before_20d=0, pct_after_20d=0,
        )
        assert e.is_high_pressure(0.05) is True
        assert e.is_high_pressure(0.20) is False


class TestRestrictedReleaseSource:
    def test_normalize_symbol(self) -> None:
        assert RestrictedReleaseSource._normalize_symbol("600000") == "600000.SH"
        assert RestrictedReleaseSource._normalize_symbol("000001") == "000001.SZ"
        assert RestrictedReleaseSource._normalize_symbol("300750") == "300750.SZ"
        assert RestrictedReleaseSource._normalize_symbol("688981") == "688981.SH"
        assert RestrictedReleaseSource._normalize_symbol("830799") == "830799.BJ"
        assert RestrictedReleaseSource._normalize_symbol("INVALID") == "INVALID"

    def test_fetch(self, mock_release_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_restricted_release_detail_em.return_value = mock_release_df
        src = RestrictedReleaseSource(ak_module=mock_ak)
        events = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 31))
        assert len(events) == 2
        e0 = events[0]
        assert e0.symbol == "600000.SH"
        assert e0.pct_of_market_cap == 0.10
        assert e0.is_high_pressure()

    def test_fetch_with_symbol_filter(self, mock_release_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_restricted_release_detail_em.return_value = mock_release_df
        src = RestrictedReleaseSource(ak_module=mock_ak)
        events = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 31),
                            symbol="300750")
        assert len(events) == 1
        assert events[0].symbol == "300750.SZ"

    def test_actual_release_value_unit(self, mock_release_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_restricted_release_detail_em.return_value = mock_release_df
        src = RestrictedReleaseSource(ak_module=mock_ak)
        events = src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 31))
        # 实际解禁市值 (akshare 直接给出元)
        assert events[0].actual_release_value == 10.0

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_restricted_release_detail_em.side_effect = Exception("net err")
        src = RestrictedReleaseSource(ak_module=mock_ak)
        assert src.fetch(datetime(2024, 12, 1), datetime(2024, 12, 31)) == []
