"""Tests for the data layer."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from quant_fund.core.types import Bar
from quant_fund.data.calendar import TradingCalendar
from quant_fund.data.storage.parquet_store import ParquetStore


class TestParquetStore:
    def test_write_and_read_bars(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        bars = [
            Bar("600000.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 1000, 10000),
            Bar("600000.SH", datetime(2024, 1, 3), 10, 12, 10, 11, 1100, 11000),
            Bar("000001.SZ", datetime(2024, 1, 2), 20, 21, 19, 20, 500, 10000),
        ]
        n = store.write_bars(bars)
        assert n == 3

        df = store.read_bars("600000.SH")
        assert len(df) == 2
        assert df.iloc[0]["open"] == 10
        assert df.iloc[1]["close"] == 11

    def test_write_idempotent_no_overwrite(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        bars = [Bar("X.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100)]
        store.write_bars(bars)
        store.write_bars(bars)  # no overwrite
        df = store.read_bars("X.SH")
        assert len(df) == 1

    def test_write_overwrite(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        store.write_bars([Bar("X.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100)])
        store.write_bars([Bar("X.SH", datetime(2024, 1, 2), 20, 21, 19, 20, 200)],
                          overwrite=True)
        df = store.read_bars("X.SH")
        assert len(df) == 1
        assert df.iloc[0]["open"] == 20

    def test_read_with_date_range(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        bars = [
            Bar("X.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100),
            Bar("X.SH", datetime(2024, 6, 15), 11, 12, 10, 11, 100),
            Bar("X.SH", datetime(2024, 12, 31), 12, 13, 11, 12, 100),
        ]
        store.write_bars(bars)
        df = store.read_bars("X.SH", start=datetime(2024, 6, 1), end=datetime(2024, 6, 30))
        assert len(df) == 1
        assert df.iloc[0]["datetime"] == pd.Timestamp("2024-06-15")

    def test_read_empty(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        df = store.read_bars("NONEXISTENT.SH")
        assert df.empty

    def test_read_bars_multi(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        bars = [
            Bar("A.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100),
            Bar("B.SZ", datetime(2024, 1, 2), 20, 21, 19, 20, 200),
        ]
        store.write_bars(bars)
        df = store.read_bars_multi(["A.SH", "B.SZ"])
        assert len(df) == 2
        assert set(df["symbol"]) == {"A.SH", "B.SZ"}

    def test_has_data(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        assert not store.has_data("X.SH")
        store.write_bars([Bar("X.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100)])
        assert store.has_data("X.SH")

    def test_list_symbols(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        store.write_bars([
            Bar("A.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100),
            Bar("B.SZ", datetime(2024, 1, 2), 20, 21, 19, 20, 200),
        ])
        symbols = store.list_symbols()
        assert "A.SH" in symbols
        assert "B.SZ" in symbols

    def test_delete_symbol(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        store.write_bars([Bar("X.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100)])
        assert store.delete_symbol("X.SH")
        assert not store.has_data("X.SH")

    def test_universe(self, tmp_data_dir: Path) -> None:
        from quant_fund.core.types import Instrument
        from quant_fund.core.enums import AssetClass, Exchange
        store = ParquetStore(tmp_data_dir)
        instruments = [
            Instrument("600000.SH", "Pufa", AssetClass.STOCK, Exchange.SSE),
            Instrument("000001.SZ", "PingAn", AssetClass.STOCK, Exchange.SZSE),
        ]
        store.write_universe("test", instruments)
        df = store.read_universe("test")
        assert len(df) == 2
        assert "test" in store.list_universes()

    def test_fetch_log(self, tmp_data_dir: Path) -> None:
        store = ParquetStore(tmp_data_dir)
        store.log_fetch("akshare", "X.SH", 100, True)
        store.log_fetch("akshare", "Y.SH", 0, False, "timeout")
        df = store.read_fetch_log()
        assert len(df) == 2
        # ok is bool which becomes True/False; pandas may store as object or bool
        assert df["ok"].iloc[0] in (True, 1)
        assert df["ok"].iloc[1] in (False, 0)


class TestTradingCalendar:
    def test_weekday_is_trading(self) -> None:
        cal = TradingCalendar(holidays=set())  # no holidays to test weekday logic
        # 2024-01-02 is a Tuesday and not in our default holidays
        assert cal.is_trading_day(date(2024, 1, 2))
        # Saturday 2024-01-06
        assert not cal.is_trading_day(date(2024, 1, 6))
        # Sunday
        assert not cal.is_trading_day(date(2024, 1, 7))

    def test_spring_festival(self) -> None:
        cal = TradingCalendar()
        # 2024 Spring Festival holidays
        assert not cal.is_trading_day(date(2024, 2, 9))
        assert not cal.is_trading_day(date(2024, 2, 12))
        # Day right after festival should be trading
        assert cal.is_trading_day(date(2024, 2, 19))

    def test_national_day(self) -> None:
        cal = TradingCalendar()
        # 2024 National Day
        assert not cal.is_trading_day(date(2024, 10, 1))
        assert not cal.is_trading_day(date(2024, 10, 2))
        assert not cal.is_trading_day(date(2024, 10, 3))
        # Oct 8 is a normal trading day
        assert cal.is_trading_day(date(2024, 10, 8))

    def test_next_trading_day(self) -> None:
        cal = TradingCalendar(holidays=set())  # avoid chinese holidays
        # 2024-01-05 Fri -> next trading day is Mon 01-08
        d = cal.next_trading_day(date(2024, 1, 5))
        assert d == date(2024, 1, 8)

    def test_next_n_trading_days(self) -> None:
        cal = TradingCalendar(holidays=set())
        d = cal.next_trading_day(date(2024, 1, 2), n=5)
        # Jan 2 Tue, +5 trading days = Jan 9 Tue
        assert d == date(2024, 1, 9)

    def test_prev_trading_day(self) -> None:
        cal = TradingCalendar(holidays=set())
        d = cal.prev_trading_day(date(2024, 1, 8))
        assert d == date(2024, 1, 5)

    def test_n_trading_days(self) -> None:
        cal = TradingCalendar(holidays=set())
        n = cal.n_trading_days(date(2024, 1, 2), date(2024, 1, 12))
        # Jan 2-12 2024: weekdays are 2,3,4,5,8,9,10,11,12 = 9 days
        assert n == 9
