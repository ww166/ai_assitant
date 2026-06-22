"""ETF / 可转债 / 期货数据源测试."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.t0.convertible import (
    ConvertibleDataSource, ConvertibleProfile, ConvertibleValuation,
)
from quant_fund.data.t0.etf import (
    ETFDataSource, ETFProfile, T0_ETFS, _infer_category, _infer_exchange,
    normalize_etf_symbol,
)
from quant_fund.data.t0.futures import (
    FuturesDataSource, FuturesSymbol, _build_main_contract_code,
)


class TestETFNomalize:
    def test_normalize_with_suffix(self) -> None:
        code, original = normalize_etf_symbol("510300.SH")
        assert code == "sh510300"
        assert original == "510300"

    def test_normalize_sina_format(self) -> None:
        code, _ = normalize_etf_symbol("sh510300")
        assert code == "sh510300"

    def test_infer_exchange(self) -> None:
        assert _infer_exchange("510300") == "sh"
        assert _infer_exchange("159915") == "sz"
        assert _infer_exchange("511260") == "sh"

    def test_infer_category(self) -> None:
        assert _infer_category("沪深300ETF") == "large_cap"
        assert _infer_category("中证500ETF") == "mid_cap"
        assert _infer_category("创业板ETF") == "growth"
        assert _infer_category("黄金ETF") == "commodity"
        assert _infer_category("国债ETF") == "bond"
        assert _infer_category("恒生ETF") == "overseas"
        assert _infer_category("其他ETF") == "other"


class TestETFDataSource:
    def test_list_etfs_preset(self) -> None:
        mock_ak = MagicMock()
        src = ETFDataSource(ak_module=mock_ak)
        profiles = src.list_etfs()
        assert len(profiles) >= 10  # 至少 10 个预置
        assert any(p.code == "sh510300" for p in profiles)
        # 全部 T+0
        assert all(p.is_t0 for p in profiles)

    def test_get_profile(self) -> None:
        mock_ak = MagicMock()
        src = ETFDataSource(ak_module=mock_ak)
        src.list_etfs()
        p = src.get_profile("sh510300")
        assert p is not None
        assert p.category == "large_cap"

    def test_fetch_with_mock(self) -> None:
        mock_ak = MagicMock()
        mock_ak.fund_etf_hist_sina.return_value = pd.DataFrame({
            "date": pd.date_range("2024-01-01", periods=20, freq="D"),
            "open": [3.5] * 20, "high": [3.6] * 20, "low": [3.4] * 20,
            "close": [3.55] * 20, "volume": [1000000] * 20,
            "amount": [3500000] * 20,
        })
        src = ETFDataSource(ak_module=mock_ak)
        bars = src.fetch("sh510300", datetime(2024, 1, 1), datetime(2024, 2, 1))
        assert len(bars) == 20
        assert bars[0].symbol == "sh510300"

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.fund_etf_hist_sina.side_effect = Exception("net err")
        src = ETFDataSource(ak_module=mock_ak)
        bars = src.fetch("sh510300", datetime(2024, 1, 1), datetime(2024, 2, 1))
        assert bars == []


class TestConvertibleDataSource:
    def test_list_convertibles_with_mock(self) -> None:
        mock_ak = MagicMock()
        mock_ak.bond_zh_hs_cov_spot.return_value = pd.DataFrame({
            "symbol": ["113021", "127012", "123456"],
            "name": ["中信转债", "招金转债", "测试转债"],
            "trade": [110.0, 115.0, 120.0],
            "code": ["113021", "127012", "123456"],
        })
        src = ConvertibleDataSource(ak_module=mock_ak)
        profiles = src.list_convertibles()
        assert len(profiles) == 3
        # 113021 (11 开头) 应该是 sh
        sh_profile = next(p for p in profiles if p.symbol == "sh113021")
        # 127012 (12 开头) 应该是 sz
        sz_profile = next(p for p in profiles if p.symbol == "sz127012")
        assert sh_profile.name == "中信转债"
        assert sz_profile.is_t0

    def test_fetch_daily_with_mock(self) -> None:
        mock_ak = MagicMock()
        mock_ak.bond_zh_hs_cov_daily.return_value = pd.DataFrame({
            "date": pd.date_range("2024-01-01", periods=20, freq="D"),
            "open": [110.0] * 20, "high": [112.0] * 20, "low": [109.0] * 20,
            "close": [111.0] * 20, "volume": [500000] * 20,
        })
        src = ConvertibleDataSource(ak_module=mock_ak)
        bars = src.fetch_daily("113021.SH",
                               datetime(2024, 1, 1), datetime(2024, 2, 1))
        assert len(bars) == 20

    def test_fetch_valuation_with_mock(self) -> None:
        mock_ak = MagicMock()
        # 强赎: 价格 135, 转股溢价率 5%
        mock_ak.bond_zh_cov_value_analysis.return_value = pd.DataFrame({
            "日期": pd.date_range("2024-01-01", periods=10, freq="D"),
            "收盘价": [100 + i for i in range(10)],  # 100, 101, ..., 109
            "纯债价值": [95.0] * 10,
            "转股价值": [100.0] * 10,
            "纯债溢价率": [5.0] * 10,
            "转股溢价率": [10 - i for i in range(10)],  # 10, 9, ..., 1
        })
        src = ConvertibleDataSource(ak_module=mock_ak)
        vals = src.fetch_valuation("113021.SH", days=5)
        assert len(vals) == 5
        # 最后一个 (价格 109, 转股溢价率 1) 不会触发 is_call (需要 > 130)
        # 触发条件: close > 130 AND conv_prem < 10
        last = vals[-1]
        assert last.close == 109
        # close=109 < 130, 不触发强赎
        assert last.is_call_risk is False
        # 第一个: 135 close, -3.6 conv_prem, < 10 -> 触发 (负溢价)

    def test_fetch_valuation_call_risk(self) -> None:
        mock_ak = MagicMock()
        mock_ak.bond_zh_cov_value_analysis.return_value = pd.DataFrame({
            "日期": pd.date_range("2024-06-01", periods=5, freq="D"),
            "收盘价": [135.0, 138.0, 140.0, 142.0, 145.0],
            "纯债价值": [100.0] * 5,
            "转股价值": [140.0] * 5,
            "纯债溢价率": [35.0] * 5,
            "转股溢价率": [5.0, 5.0, 5.0, 5.0, 5.0],  # 都 < 10
        })
        src = ConvertibleDataSource(ak_module=mock_ak)
        vals = src.fetch_valuation("113021.SH", days=5)
        # 全部 close > 130 AND conv_prem < 10 -> 全部触发
        assert all(v.is_call_risk is True for v in vals)

    def test_fetch_valuation_not_call(self) -> None:
        """价格 < 130 或 转股溢价率 >= 10 -> 不触发 call_risk."""
        mock_ak = MagicMock()
        mock_ak.bond_zh_cov_value_analysis.return_value = pd.DataFrame({
            "日期": pd.date_range("2024-01-01", periods=3, freq="D"),
            "收盘价": [100.0, 110.0, 120.0],  # 都 < 130
            "纯债价值": [95.0] * 3,
            "转股价值": [100.0] * 3,
            "纯债溢价率": [5.0] * 3,
            "转股溢价率": [5.0, 5.0, 5.0],
        })
        src = ConvertibleDataSource(ak_module=mock_ak)
        vals = src.fetch_valuation("113021.SH", days=3)
        # 全部 < 130, 不触发
        assert all(v.is_call_risk is False for v in vals)

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.bond_zh_hs_cov_spot.side_effect = Exception("net err")
        src = ConvertibleDataSource(ak_module=mock_ak)
        assert src.list_convertibles() == []


class TestFuturesDataSource:
    def test_build_main_contract_code(self) -> None:
        from datetime import date
        code = _build_main_contract_code(FuturesSymbol.IF)
        # 应该是 IF + 年份 + 月份
        assert code.startswith("IF")
        assert len(code) == 6

    def test_underlying_index(self) -> None:
        assert FuturesSymbol.IF.underlying_index == "000300.SH"
        assert FuturesSymbol.IH.underlying_index == "000016.SH"
        assert FuturesSymbol.IC.underlying_index == "000905.SH"
        assert FuturesSymbol.IM.underlying_index == "000852.SH"

    def test_multiplier(self) -> None:
        assert FuturesDataSource.MULTIPLIERS[FuturesSymbol.IF] == 300
        assert FuturesDataSource.MULTIPLIERS[FuturesSymbol.IC] == 200
        assert FuturesDataSource.MARGIN_RATIOS[FuturesSymbol.IM] == 0.15

    def test_fetch_with_mock(self) -> None:
        mock_ak = MagicMock()
        mock_ak.futures_main_sina.return_value = pd.DataFrame({
            "日期": pd.date_range("2024-01-01", periods=20, freq="D"),
            "开盘价": [3700.0 + i for i in range(20)],
            "最高价": [3720.0 + i for i in range(20)],
            "最低价": [3690.0 + i for i in range(20)],
            "收盘价": [3710.0 + i for i in range(20)],
            "成交量": [50000] * 20,
        })
        src = FuturesDataSource(ak_module=mock_ak)
        bars = src.fetch_main(FuturesSymbol.IF,
                              datetime(2024, 1, 1), datetime(2024, 2, 1))
        assert len(bars) == 20
        assert bars[0].symbol == "IF_MAIN"

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.futures_main_sina.side_effect = Exception("net err")
        src = FuturesDataSource(ak_module=mock_ak)
        assert src.fetch_main(FuturesSymbol.IF) == []


@pytest.mark.integration
class TestT0Integration:
    """真实网络拉取."""

    def test_etf_real(self) -> None:
        from quant_fund.data.t0.etf import ETFDataSource
        src = ETFDataSource()
        bars = src.fetch("sh510300", datetime(2024, 1, 1), datetime(2024, 6, 1))
        assert len(bars) > 0
        assert all(b.close > 0 for b in bars)

    def test_convertible_real(self) -> None:
        from quant_fund.data.t0.convertible import ConvertibleDataSource
        src = ConvertibleDataSource()
        profiles = src.list_convertibles()
        # 至少有 100 个可转债
        assert len(profiles) > 100
