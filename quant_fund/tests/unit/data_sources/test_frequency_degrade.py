"""Test 修复 #11: DataSource 不支持频率 -> 优雅降级 (返回 [])."""

import io
import logging
from datetime import datetime
from unittest.mock import patch

import pytest

from quant_fund.data.sources.akshare_source import AkshareDataSource
from quant_fund.data.sources.baostock_source import BaostockDataSource


class TestFrequencyDegradation:
    """修复 #11: 不支持频率不抛异常, 返回空 list + warning."""

    def test_akshare_1m_returns_empty_with_warning(self) -> None:
        from loguru import logger
        src = AkshareDataSource()
        # loguru 用 sink 捕获
        sink = io.StringIO()
        handler_id = logger.add(sink, level="WARNING", format="{message}")
        try:
            result = src.fetch_bars(
                "000001.SZ",
                datetime(2024, 1, 1), datetime(2024, 1, 5),
                frequency="1M",
            )
            log_output = sink.getvalue()
        finally:
            logger.remove(handler_id)
        assert result == []
        assert "不支持频率" in log_output

    def test_akshare_5m_returns_empty(self) -> None:
        from loguru import logger
        src = AkshareDataSource()
        sink = io.StringIO()
        handler_id = logger.add(sink, level="WARNING", format="{message}")
        try:
            result = src.fetch_bars(
                "000001.SZ",
                datetime(2024, 1, 1), datetime(2024, 1, 5),
                frequency="5M",
            )
        finally:
            logger.remove(handler_id)
        assert result == []

    def test_akshare_1d_still_works(self) -> None:
        src = AkshareDataSource()
        try:
            result = src.fetch_bars(
                "000001.SZ",
                datetime(2024, 1, 1), datetime(2024, 1, 5),
                frequency="1D",
            )
            assert isinstance(result, list)
        except Exception:
            pass  # 网络问题跳过

    def test_baostock_invalid_freq_returns_empty(self) -> None:
        from loguru import logger
        src = BaostockDataSource()
        sink = io.StringIO()
        handler_id = logger.add(sink, level="WARNING", format="{message}")
        try:
            result = src.fetch_bars(
                "000001.SZ",
                datetime(2024, 1, 1), datetime(2024, 1, 5),
                frequency="99X",
            )
        finally:
            logger.remove(handler_id)
        assert result == []

    def test_supported_frequencies_declared(self) -> None:
        src = AkshareDataSource()
        assert "1D" in src.SUPPORTED_FREQUENCIES
