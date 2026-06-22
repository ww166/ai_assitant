"""北向资金数据源测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.china_specific.northbound import NorthboundSource


@pytest.fixture
def mock_hsgt_df() -> pd.DataFrame:
    return pd.DataFrame({
        "日期": ["2024-12-10", "2024-12-11", "2024-12-12"],
        "当日成交净买额": [100.0, -50.0, 200.0],
        "买入成交额": [1000.0, 500.0, 1500.0],
        "卖出成交额": [900.0, 550.0, 1300.0],
        "历史累计净买额": [10000.0, 9950.0, 10150.0],
        "当日资金流入": [100.0, -50.0, 200.0],
        "当日余额": [500.0, 600.0, 400.0],
        "持股市值": [25000.0, 24900.0, 25100.0],
        "领涨股": ["浦发银行", "中国平安", "宁德时代"],
        "领涨股-涨跌幅": [3.0, 2.0, 5.0],
        "上证指数": [3000.0, 2990.0, 3020.0],
        "上证指数-涨跌幅": [0.5, -0.3, 1.0],
    })


class TestNorthboundSource:
    def test_fetch_history(self, mock_hsgt_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_hsgt_hist_em.return_value = mock_hsgt_df
        src = NorthboundSource(ak_module=mock_ak)
        records = src.fetch_history("沪股通")
        assert len(records) == 3
        r0 = records[0]
        assert r0.net_buy == 100.0
        assert r0.cumulative_net == 10000.0
        assert r0.direction == "北向"
        assert r0.leading_stock == "浦发银行"

    def test_strong_inflow_threshold(self, mock_hsgt_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_hsgt_hist_em.return_value = mock_hsgt_df
        src = NorthboundSource(ak_module=mock_ak)
        records = src.fetch_history("沪股通")
        r_strong = records[2]  # 净买 200
        r_weak = records[1]    # 净买 -50
        assert r_strong.is_strong_inflow(threshold=50) is True
        assert r_weak.is_strong_inflow(threshold=50) is False
        assert r_weak.is_outflow(threshold=-30) is True

    def test_fetch_all_north(self, mock_hsgt_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_hsgt_hist_em.return_value = mock_hsgt_df
        src = NorthboundSource(ak_module=mock_ak)
        records = src.fetch_all_north()
        assert len(records) == 6  # 沪股通 + 深股通

    def test_latest_north_net(self, mock_hsgt_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_hsgt_hist_em.return_value = mock_hsgt_df
        src = NorthboundSource(ak_module=mock_ak)
        net = src.latest_north_net(days=3)
        # 沪股通 3 天: 100 + (-50) + 200 = 250
        assert net["沪股通"] == 250
        assert net["深股通"] == 250
        assert net["total"] == 500

    def test_south_direction(self, mock_hsgt_df: pd.DataFrame) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_hsgt_hist_em.return_value = mock_hsgt_df
        src = NorthboundSource(ak_module=mock_ak)
        records = src.fetch_history("港股通(沪)")
        assert all(r.direction == "南向" for r in records)

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.stock_hsgt_hist_em.side_effect = Exception("net err")
        src = NorthboundSource(ak_module=mock_ak)
        assert src.fetch_history("沪股通") == []
