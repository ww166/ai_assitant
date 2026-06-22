"""Test 静态函数 + 内部 helper."""

import pytest
from quant_fund.data.sources.akshare_source import _akshare_prefix, _akshare_to_bars
from quant_fund.data.sources.baostock_source import (
    _baostock_symbol, _bs_code_to_internal,
)
from quant_fund.core.types import Bar
from datetime import datetime
import pandas as pd


class TestAkshareHelpers:
    def test_akshare_prefix_sh(self) -> None:
        assert _akshare_prefix("600519.SH") == "sh600519"

    def test_akshare_prefix_sz(self) -> None:
        assert _akshare_prefix("000001.SZ") == "sz000001"

    def test_akshare_to_bars_valid(self) -> None:
        df = pd.DataFrame({
            "date": pd.date_range("2024-01-01", periods=3, freq="D"),
            "open": [10.0, 10.5, 10.3],
            "high": [10.5, 10.8, 10.4],
            "low": [9.8, 10.2, 10.1],
            "close": [10.2, 10.5, 10.3],
            "volume": [1000, 1100, 1200],
        })
        bars = _akshare_to_bars(df, "600519.SH", "1D", "qfq")
        assert len(bars) == 3
        assert all(isinstance(b, Bar) for b in bars)
        assert bars[0].symbol == "600519.SH"
        assert bars[0].frequency == "1D"

    def test_akshare_to_bars_empty(self) -> None:
        bars = _akshare_to_bars(pd.DataFrame(), "X.SH", "1D", "qfq")
        assert bars == []


class TestBaostockHelpers:
    def test_baostock_symbol_sh(self) -> None:
        assert _baostock_symbol("600519.SH") == "sh.600519"

    def test_baostock_symbol_sz(self) -> None:
        assert _baostock_symbol("000001.SZ") == "sz.000001"

    def test_bs_code_to_internal_sh(self) -> None:
        from quant_fund.core.enums import Exchange
        code, ex = _bs_code_to_internal("sh.600519")
        assert code == "600519.SH"
        assert ex == Exchange.SSE

    def test_bs_code_to_internal_sz(self) -> None:
        from quant_fund.core.enums import Exchange
        code, ex = _bs_code_to_internal("sz.000001")
        assert code == "000001.SZ"
        assert ex == Exchange.SZSE
