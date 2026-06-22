"""Test SuspensionCalendar."""

from datetime import datetime, date
import pandas as pd

from quant_fund.backtest.microstructure.suspension import (
    SuspensionEvent, SuspensionCalendar,
)


class TestSuspensionEvent:
    def test_construction(self) -> None:
        e = SuspensionEvent(
            symbol="000001.SZ",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5),
            reason="停牌",
        )
        assert e.symbol == "000001.SZ"
        assert e.reason == "停牌"
        assert e.source == ""

    def test_open_ended(self) -> None:
        e = SuspensionEvent(
            symbol="000001.SZ",
            start_date=date(2024, 1, 1),
            end_date=None,
        )
        assert e.end_date is None



class TestSuspensionCalendar:
    def test_construction_empty(self) -> None:
        cal = SuspensionCalendar()
        assert isinstance(cal.events, list)
        assert len(cal.events) == 0

    def test_add_event(self) -> None:
        cal = SuspensionCalendar()
        e = SuspensionEvent("X", date(2024, 1, 1), date(2024, 1, 5))
        cal.add(e)
        assert len(cal.events) == 1

    def test_add_batch(self) -> None:
        cal = SuspensionCalendar()
        events = [
            SuspensionEvent("X", date(2024, 1, 1), date(2024, 1, 5)),
            SuspensionEvent("Y", date(2024, 1, 2), date(2024, 1, 4)),
        ]
        cal.add_batch(events)
        assert len(cal.events) == 2

    def test_is_suspended_in_range(self) -> None:
        cal = SuspensionCalendar()
        cal.add(SuspensionEvent("X", date(2024, 1, 1),
                                  date(2024, 1, 5)))
        assert cal.is_suspended("X", date(2024, 1, 3))

    def test_is_suspended_outside(self) -> None:
        cal = SuspensionCalendar()
        cal.add(SuspensionEvent("X", date(2024, 1, 1),
                                  date(2024, 1, 5)))
        assert not cal.is_suspended("X", date(2023, 12, 31))
        assert not cal.is_suspended("X", date(2024, 1, 6))

    def test_is_suspended_other_symbol(self) -> None:
        cal = SuspensionCalendar()
        cal.add(SuspensionEvent("X", date(2024, 1, 1),
                                  date(2024, 1, 5)))
        assert not cal.is_suspended("Y", date(2024, 1, 3))

    def test_is_suspended_open_ended(self) -> None:
        cal = SuspensionCalendar()
        cal.add(SuspensionEvent("X", date(2024, 1, 1), None))
        # open-ended: 之后都算停牌
        assert cal.is_suspended("X", date(2024, 6, 15))

    def test_fill_missing_dates_no_gap(self) -> None:
        cal = SuspensionCalendar()
        all_dates = pd.date_range("2024-01-01", periods=10, freq="D")
        bars_x = pd.DataFrame({"datetime": all_dates})
        all_dates = pd.date_range("2024-01-01", periods=10, freq="D").date
        events = cal.fill_missing_dates(
            ["X"], all_dates,
            {"X": bars_x},
        )
        # 无 gap, 不应推断
        assert events == []
