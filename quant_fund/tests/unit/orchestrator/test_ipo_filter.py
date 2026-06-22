"""Test 修复 #10: IPO 过滤独立函数."""

from datetime import date, datetime
import pytest

from quant_fund.orchestrator.daily import DailyCycle


class TestFilterUpcomingIPO:
    """DailyCycle._filter_upcoming_ipo 独立测试."""

    def test_filter_past_and_future(self) -> None:
        ipo = [
            {"申购日期": date(2099, 1, 1), "证劵代码": "FUT",
             "证券简称": "FUTURE", "发行价": 10.0, "网上申购上限": 50.0},
            {"申购日期": date(2020, 1, 1), "证劵代码": "PAST",
             "证券简称": "PAST", "发行价": 5.0, "网上申购上限": 100.0},
        ]
        asof = date(2024, 6, 1)
        result = DailyCycle._filter_upcoming_ipo(ipo, asof)
        assert len(result) == 1
        assert result[0]["code"] == "FUT"
        assert result[0]["apply_date"] == "2099-01-01"

    def test_filter_datetime_type(self) -> None:
        """datetime 类型也能处理."""
        ipo = [
            {"申购日期": datetime(2099, 1, 2, 9, 30),
             "证劵代码": "DT", "证券简称": "DATETIME",
             "发行价": 10.0, "网上申购上限": 50.0},
        ]
        result = DailyCycle._filter_upcoming_ipo(ipo, date(2024, 6, 1))
        assert len(result) == 1
        assert result[0]["apply_date"] == "2099-01-02"

    def test_filter_iso_string(self) -> None:
        """ISO 字符串格式."""
        ipo = [
            {"申购日期": "2099-01-03", "证劵代码": "S",
             "证券简称": "STRING", "发行价": 5.0, "网上申购上限": 30.0},
        ]
        result = DailyCycle._filter_upcoming_ipo(ipo, date(2024, 6, 1))
        assert len(result) == 1
        assert result[0]["apply_date"] == "2099-01-03"

    def test_filter_invalid_date_skipped(self) -> None:
        """无效日期不崩, 跳过."""
        ipo = [
            {"申购日期": "not a date", "证劵代码": "X",
             "证券简称": "BAD", "发行价": 1.0, "网上申购上限": 1.0},
            {"申购日期": None, "证劵代码": "N",
             "证券简称": "NULL", "发行价": 1.0, "网上申购上限": 1.0},
        ]
        result = DailyCycle._filter_upcoming_ipo(ipo, date(2024, 6, 1))
        assert result == []

    def test_filter_empty_calendar(self) -> None:
        assert DailyCycle._filter_upcoming_ipo([], date(2024, 6, 1)) == []

    def test_filter_same_day_included(self) -> None:
        """asof 当天的 IPO 算可申购."""
        ipo = [{"申购日期": date(2024, 6, 1), "证劵代码": "TODAY",
                "证券简称": "TODAY", "发行价": 5.0, "网上申购上限": 10.0}]
        result = DailyCycle._filter_upcoming_ipo(ipo, date(2024, 6, 1))
        assert len(result) == 1
