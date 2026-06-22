"""Integration tests for data sources (real network).

These tests require network access. They are marked as integration
and can be skipped via -m "not integration".
"""

from __future__ import annotations

from datetime import datetime

import pytest

from quant_fund.core.exceptions import DataSourceError
from quant_fund.data.sources.akshare_source import AkshareDataSource
from quant_fund.data.sources.baostock_source import BaostockDataSource


pytestmark = pytest.mark.integration


class TestAkshareIntegration:
    """Live tests for akshare.  Skip if network is down."""

    @pytest.fixture
    def source(self) -> AkshareDataSource:
        src = AkshareDataSource(rate_limit_per_second=2.0)
        if not src.health_check():
            pytest.skip("akshare not available")
        return src

    def test_fetch_bars_sz(self, source: AkshareDataSource) -> None:
        bars = source.fetch_bars(
            "000001.SZ", datetime(2024, 1, 2), datetime(2024, 1, 31),
        )
        assert len(bars) > 15
        # First and last bars
        assert bars[0].open > 0
        assert bars[0].high >= bars[0].low
        assert bars[0].close > 0
        # Sorted by datetime
        for i in range(1, len(bars)):
            assert bars[i].datetime >= bars[i - 1].datetime

    def test_fetch_bars_sh(self, source: AkshareDataSource) -> None:
        bars = source.fetch_bars(
            "600000.SH", datetime(2024, 1, 2), datetime(2024, 1, 31),
        )
        assert len(bars) > 15

    def test_unsupported_frequency(self, source: AkshareDataSource) -> None:
        with pytest.raises(NotImplementedError):
            source.fetch_bars(
                "000001.SZ", datetime(2024, 1, 2), datetime(2024, 1, 31),
                frequency="1H",
            )

    def test_invalid_symbol(self, source: AkshareDataSource) -> None:
        with pytest.raises(DataSourceError):
            source.fetch_bars(
                "INVALID.SYMBOL", datetime(2024, 1, 2), datetime(2024, 1, 31),
            )


class TestBaostockIntegration:
    """Live tests for baostock."""

    @pytest.fixture
    def source(self) -> BaostockDataSource:
        src = BaostockDataSource()
        if not src.health_check():
            pytest.skip("baostock not available")
        return src

    def test_fetch_bars(self, source: BaostockDataSource) -> None:
        bars = source.fetch_bars(
            "600000.SH", datetime(2024, 1, 2), datetime(2024, 1, 31),
        )
        assert len(bars) > 15
        for b in bars:
            assert b.high >= b.low
            assert b.open > 0

    def test_qfq_vs_hfq_differ(self, source: BaostockDataSource) -> None:
        qfq = source.fetch_bars(
            "600000.SH", datetime(2024, 6, 1), datetime(2024, 6, 30), adjust="qfq",
        )
        hfq = source.fetch_bars(
            "600000.SH", datetime(2024, 6, 1), datetime(2024, 6, 30), adjust="hfq",
        )
        assert len(qfq) == len(hfq) == len(qfq)
        # QFQ and HFQ should differ (unless no adjustment events)
        prices_qfq = [b.close for b in qfq]
        prices_hfq = [b.close for b in hfq]
        assert prices_qfq != prices_hfq or any(
            abs(q - h) > 0.001 for q, h in zip(prices_qfq, prices_hfq)
        )

    def test_list_hs300(self, source: BaostockDataSource) -> None:
        instruments = source.list_symbols("hs300")
        assert len(instruments) == 300
        assert all(i.symbol.endswith((".SH", ".SZ", ".BJ")) for i in instruments)
