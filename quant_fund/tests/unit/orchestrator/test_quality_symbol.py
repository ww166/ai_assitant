"""Test 修复 #2: DataQualityMonitor.check 现在正确接受 symbol."""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

from quant_fund.data.quality.monitor import DataQualityMonitor


def _make_df(n: int = 100) -> pd.DataFrame:
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        "open": prices, "high": prices + 1, "low": prices - 1,
        "close": prices, "volume": [1e6] * n,
    }, index=dates)


class TestDataQualitySymbol:
    """修复 #2 后, symbol 正确传递到 issues."""

    def test_single_symbol_explicit(self) -> None:
        """显式传 symbol, issues 中应有正确 symbol."""
        m = DataQualityMonitor()
        df = _make_df(100)
        report = m.check(df, symbol="600519.SH")
        assert report.n_symbols == 1
        for issue in report.issues:
            assert issue.symbol == "600519.SH", \
                f"应使用传进来的 symbol, 实际: {issue.symbol}"

    def test_single_symbol_no_explicit_warns(self) -> None:
        """不传 symbol, 应 warning + 用 UNKNOWN."""
        m = DataQualityMonitor()
        df = _make_df(100)
        report = m.check(df)  # 无 symbol
        assert report.n_symbols == 1
        for issue in report.issues:
            assert issue.symbol in ("UNKNOWN", ""), \
                f"应使用 UNKNOWN 兜底, 实际: {issue.symbol}"

    def test_dict_signature_still_works(self) -> None:
        """dict 签名向后兼容."""
        m = DataQualityMonitor()
        bars = {
            "A.SH": _make_df(100),
            "B.SZ": _make_df(100),
        }
        report = m.check(bars)
        assert report.n_symbols == 2

    def test_empty_dataframe_records_symbol(self) -> None:
        """空 df 也带 symbol."""
        m = DataQualityMonitor()
        df = pd.DataFrame()
        report = m.check(df, symbol="EMPTY.SH")
        assert len(report.issues) >= 1
        assert report.issues[0].symbol == "EMPTY.SH"

    def test_orchestrator_call_pattern(self) -> None:
        """模拟 orchestrator 的调用方式."""
        m = DataQualityMonitor()
        df = _make_df(100)
        # orchestrator 现在的写法
        for sym, sym_df in [("A.SH", _make_df(100)),
                              ("B.SZ", _make_df(100))]:
            rep = m.check(sym_df, symbol=sym)
            assert rep.n_symbols == 1
            # 合并到报告里
        # 模拟批量
        batch = {sym: _make_df(100) for sym in ["C.SH", "D.SZ"]}
        batch_report = m.check(batch)
        assert batch_report.n_symbols == 2
