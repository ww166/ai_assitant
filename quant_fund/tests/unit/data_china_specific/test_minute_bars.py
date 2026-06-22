"""分钟 K 线数据源测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.china_specific.minute_bars import MinuteBarSource


@pytest.fixture
def mock_minute_df() -> pd.DataFrame:
    return pd.DataFrame({
        "day": pd.to_datetime([
            "2024-12-10 09:35:00", "2024-12-10 09:40:00",
            "2024-12-10 09:45:00", "2024-12-10 09:50:00",
        ]),
        "open": [10.0, 10.1, 10.2, 10.15],
        "high": [10.05, 10.15, 10.25, 10.20],
        "low": [9.99, 10.05, 10.15, 10.10],
        "close": [10.05, 10.15, 10.20, 10.15],
        "volume": [1000, 1500, 2000, 1800],
        "amount": [10050, 15225, 20400, 18270],
    })


class TestMinuteBarSource:
    def test_to_ak_symbol(self) -> None:
        assert MinuteBarSource._to_ak_symbol("600000.SH") == "sh600000"
        assert MinuteBarSource._to_ak_symbol("000001.SZ") == "sz000001"
        assert MinuteBarSource._to_ak_symbol("688981.SH") == "sh688981"
        assert MinuteBarSource._to_ak_symbol("830799.BJ") == "bj830799"

    def test_fetch_5m(self, mock_minute_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_zh_a_minute.return_value = mock_minute_df
        src = MinuteBarSource(ak_module=mock_ak)
        bars = src.fetch("600000.SH", "5M")
        assert len(bars) == 4
        assert bars[0].symbol == "600000.SH"
        assert bars[0].frequency == "5M"
        assert bars[0].open == 10.0
        assert bars[0].close == 10.05

    def test_fetch_1m(self, mock_minute_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_zh_a_minute.return_value = mock_minute_df
        src = MinuteBarSource(ak_module=mock_ak)
        bars = src.fetch("000001.SZ", "1M")
        assert len(bars) == 4
        # 验证传参
        call_args = mock_ak.stock_zh_a_minute.call_args
        assert call_args.kwargs["symbol"] == "sz000001"
        assert call_args.kwargs["period"] == "1M"

    def test_unsupported_frequency(self) -> None:
        src = MinuteBarSource(ak_module=MagicMock())
        with pytest.raises(ValueError, match="unsupported frequency"):
            src.fetch("X.SH", "2M")

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_zh_a_minute.side_effect = Exception("net err")
        src = MinuteBarSource(ak_module=mock_ak)
        assert src.fetch("X.SH", "5M") == []
