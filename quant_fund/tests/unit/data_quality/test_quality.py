"""数据质量监控与修复测试."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from quant_fund.data.quality.fixer import (
    DataFixer, FixAction, FixResult,
)
from quant_fund.data.quality.monitor import (
    DataQualityMonitor, IssueSeverity, IssueType, QualityReport,
)


def make_clean_df(n: int = 100, start: datetime = datetime(2024, 1, 1)
                  ) -> pd.DataFrame:
    """生成 clean OHLCV 数据."""
    np.random.seed(0)
    dates = pd.date_range(start, periods=n, freq="D")
    close = 10 * np.exp(np.cumsum(np.random.normal(0, 0.01, n)))
    return pd.DataFrame({
        "datetime": dates, "open": close, "high": close * 1.005,
        "low": close * 0.995, "close": close,
        "volume": np.random.uniform(1e6, 5e6, n),
    })


class TestDataQualityMonitor:
    def test_clean_data(self) -> None:
        df = make_clean_df()
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        # 应该有少量跳空 (10% 阈值)
        assert r.n_issues >= 0
        # 跳空 INFO 级别, 不算 critical
        assert not r.has_critical()

    def test_missing_value(self) -> None:
        df = make_clean_df()
        df.loc[5, "close"] = np.nan
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        miss = [i for i in r.issues if i.type == IssueType.MISSING_VALUE]
        assert len(miss) >= 1
        assert miss[0].severity == IssueSeverity.ERROR

    def test_negative_price(self) -> None:
        df = make_clean_df()
        df.loc[3, "close"] = -10
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        neg = [i for i in r.issues if i.type == IssueType.NEGATIVE_PRICE]
        assert len(neg) >= 1

    def test_zero_price(self) -> None:
        df = make_clean_df()
        df.loc[2, "close"] = 0
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        neg = [i for i in r.issues if i.type == IssueType.NEGATIVE_PRICE]
        assert len(neg) >= 1

    def test_invalid_ohlc(self) -> None:
        df = make_clean_df()
        # high < open (违反约束)
        df.loc[5, "high"] = df.loc[5, "open"] * 0.9
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        invalid = [i for i in r.issues if i.type == IssueType.OHLC_INVALID]
        assert len(invalid) >= 1

    def test_zero_volume(self) -> None:
        df = make_clean_df()
        df.loc[5, "volume"] = 0
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        zv = [i for i in r.issues if i.type == IssueType.ZERO_VOLUME]
        assert len(zv) >= 1

    def test_outlier_price(self) -> None:
        df = make_clean_df()
        # 制造一个大幅偏离的收益
        df.loc[10, "close"] = df.loc[9, "close"] * 1.50  # 50% 涨幅
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        out = [i for i in r.issues if i.type == IssueType.OUTLIER_PRICE]
        assert len(out) >= 1

    def test_price_discontinuity(self) -> None:
        df = make_clean_df()
        df.loc[10, "open"] = df.loc[9, "close"] * 0.85  # 15% 跳空
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        dis = [i for i in r.issues if i.type == IssueType.PRICE_DISCONTINUITY]
        assert len(dis) >= 1

    def test_duplicate_date(self) -> None:
        df = make_clean_df()
        # 复制一行
        df = pd.concat([df, df.iloc[[5]]], ignore_index=True)
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        dup = [i for i in r.issues if i.type == IssueType.DUPLICATE_DATE]
        assert len(dup) >= 1

    def test_out_of_order(self) -> None:
        df = make_clean_df()
        # 乱序
        df = df.iloc[::-1].reset_index(drop=True)
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        oo = [i for i in r.issues if i.type == IssueType.OUT_OF_ORDER]
        assert len(oo) >= 1

    def test_empty_dataframe(self) -> None:
        m = DataQualityMonitor()
        r = m.check({"X.SH": pd.DataFrame()})
        assert not r.is_healthy()
        assert r.has_critical()

    def test_missing_columns(self) -> None:
        m = DataQualityMonitor()
        df = pd.DataFrame({"foo": [1, 2, 3], "bar": [4, 5, 6]})
        r = m.check({"X.SH": df})
        assert not r.is_healthy()

    def test_summary_by_type_and_severity(self) -> None:
        df = make_clean_df()
        df.loc[3, "close"] = np.nan
        df.loc[5, "volume"] = 0
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        assert r.summary_by_type.get("MISSING_VALUE", 0) >= 1
        assert r.summary_by_type.get("ZERO_VOLUME", 0) >= 1
        assert r.summary_by_severity.get("ERROR", 0) >= 1
        assert r.summary_by_severity.get("WARNING", 0) >= 1

    def test_to_dict(self) -> None:
        df = make_clean_df()
        m = DataQualityMonitor()
        r = m.check({"X.SH": df})
        d = r.to_dict()
        assert "issues" in d
        assert "is_healthy" in d


class TestDataFixer:
    def test_clean_data_no_changes(self) -> None:
        df = make_clean_df()
        f = DataFixer()
        r = f.fix({"X.SH": df})
        assert r.final_n_bars == r.original_n_bars

    def test_remove_duplicates(self) -> None:
        df = make_clean_df()
        df = pd.concat([df, df.iloc[[5]]], ignore_index=True)
        f = DataFixer()
        r = f.fix({"X.SH": df})
        assert r.final_n_bars == r.original_n_bars - 1
        rec = next(rec for rec in r.records
                   if rec.action == FixAction.DROP_DUPLICATES)
        assert rec.before == rec.after + 1

    def test_remove_nonpositive(self) -> None:
        df = make_clean_df()
        df.loc[3, "close"] = -10
        df.loc[5, "close"] = 0
        f = DataFixer()
        r = f.fix({"X.SH": df})
        assert r.final_n_bars == r.original_n_bars - 2

    def test_remove_invalid_ohlc(self) -> None:
        df = make_clean_df()
        df.loc[3, "high"] = df.loc[3, "open"] * 0.5  # high < open
        f = DataFixer()
        r = f.fix({"X.SH": df})
        assert r.final_n_bars == r.original_n_bars - 1

    def test_sort(self) -> None:
        df = make_clean_df()
        df = df.iloc[::-1].reset_index(drop=True)
        f = DataFixer()
        r = f.fix({"X.SH": df})
        # 排序后 datetime 应该升序
        assert r.data["X.SH"]["datetime"].is_monotonic_increasing

    def test_fill_missing_days(self) -> None:
        df = make_clean_df(n=10)
        # 删除几个日期
        df = df.iloc[[0, 1, 3, 5, 7]].reset_index(drop=True)
        f = DataFixer(fill_missing_days=True)
        r = f.fix({"X.SH": df})
        # 应该补充缺失的日期
        assert r.final_n_bars > r.original_n_bars
        rec = next((rec for rec in r.records
                    if rec.action == FixAction.FILL_MISSING_DAYS), None)
        assert rec is not None

    def test_combined_fixes(self) -> None:
        df = make_clean_df()
        df.loc[3, "close"] = -10  # 删除
        df = pd.concat([df, df.iloc[[5]]], ignore_index=True)  # 重复
        df = df.iloc[::-1].reset_index(drop=True)  # 乱序
        f = DataFixer()
        r = f.fix({"X.SH": df})
        # 应有多个修复记录
        assert len(r.records) >= 2

    def test_empty_dataframe(self) -> None:
        f = DataFixer()
        r = f.fix({"X.SH": pd.DataFrame()})
        assert r.final_n_bars == 0

    def test_to_dict(self) -> None:
        df = make_clean_df()
        f = DataFixer()
        r = f.fix({"X.SH": df})
        d = r.to_dict()
        assert "records" in d
        assert "original_n_bars" in d
        assert "final_n_bars" in d


class TestIntegration:
    """集成: monitor + fixer 联动."""

    def test_monitor_then_fix(self) -> None:
        # 制造问题数据
        df = make_clean_df()
        df.loc[3, "close"] = -10
        df.loc[5, "high"] = 0
        df = pd.concat([df, df.iloc[[10]]], ignore_index=True)

        m = DataQualityMonitor()
        report = m.check({"X.SH": df})
        # 至少 2 个问题
        assert report.n_issues >= 2

        # 修复
        f = DataFixer()
        result = f.fix({"X.SH": df})
        # 修复后, 重新检查
        report2 = m.check(result.data)
        # 问题应减少
        assert report2.n_issues < report.n_issues or report2.n_issues == 0
