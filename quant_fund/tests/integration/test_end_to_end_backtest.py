"""端到端回测测试, 用真实 A 股数据."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from quant_fund.backtest.engine import BacktestConfig, BacktestEngine
from quant_fund.data.pipeline import DataPipeline
from quant_fund.data.sources.baostock_source import BaostockDataSource
from quant_fund.data.storage.parquet_store import ParquetStore
from quant_fund.risk.limits import RiskLimits
from quant_fund.strategies.mean_reversion import MeanReversionStrategy
from quant_fund.strategies.momentum import CrossSectionalMomentumStrategy
from quant_fund.strategies.trend_following import TrendFollowingStrategy


pytestmark = pytest.mark.integration


TEST_SYMBOLS = [
    "600000.SH", "600519.SH", "000001.SZ", "000002.SZ", "600036.SH",
]


class TestEndToEndBacktest:
    """拉取真实 A 股数据并端到端回测."""

    @pytest.fixture
    def data(self, tmp_path: Path) -> list:
        store = ParquetStore(tmp_path / "data")
        bs = BaostockDataSource()
        try:
            pipeline = DataPipeline(store=store, sources=[bs])
            bars = pipeline.get_bars(
                TEST_SYMBOLS,
                datetime(2023, 1, 1), datetime(2023, 12, 31),
                frequency="1D", adjust="qfq", from_cache=False,
            )
        finally:
            bs.close()
        if not bars:
            pytest.skip("no data fetched")
        return bars

    def test_data_pipeline_returns_data(self, tmp_path: Path) -> None:
        store = ParquetStore(tmp_path / "data")
        bs = BaostockDataSource()
        try:
            pipeline = DataPipeline(store=store, sources=[bs])
            bars = pipeline.get_bars(
                TEST_SYMBOLS[:2], datetime(2023, 6, 1), datetime(2023, 12, 31),
                from_cache=False,
            )
        finally:
            bs.close()
        assert len(bars) > 50
        assert "600000.SH" in {b.symbol for b in bars}

    def test_trend_following_on_real_data(self, data: list) -> None:
        strategy = TrendFollowingStrategy(fast=5, slow=20, donchian=30)
        engine = BacktestEngine(
            config=BacktestConfig(
                initial_capital=1_000_000, slippage_alpha=0.6,
                slippage_spread_bps=5.0, target_vol=0.15, max_position_pct=0.10,
            ),
            risk_limits=RiskLimits(max_order_value_cny=200_000),
        )
        result = engine.run(strategy, data)
        assert len(result.equity_curve) > 0
        assert "sharpe" in result.metrics
        assert "max_drawdown" in result.metrics
        assert result.metrics["max_drawdown"] <= 0
        assert len(result.fills) > 0

    def test_mean_reversion_on_real_data(self, data: list) -> None:
        strategy = MeanReversionStrategy()
        engine = BacktestEngine(
            config=BacktestConfig(
                initial_capital=1_000_000, slippage_alpha=0.6,
                slippage_spread_bps=5.0, target_vol=0.15, max_position_pct=0.10,
            ),
        )
        result = engine.run(strategy, data)
        assert len(result.equity_curve) > 0
        assert result.metrics["n_periods"] > 100

    def test_momentum_on_real_data(self, data: list) -> None:
        strategy = CrossSectionalMomentumStrategy(lookback=120, skip=5)
        engine = BacktestEngine(
            config=BacktestConfig(
                initial_capital=1_000_000, slippage_alpha=0.6,
                slippage_spread_bps=5.0, max_position_pct=0.10,
            ),
        )
        result = engine.run(strategy, data)
        assert len(result.equity_curve) > 0
        assert len(result.fills) > 0

    def test_backtest_with_caching(self, tmp_path: Path) -> None:
        store = ParquetStore(tmp_path / "data")
        bs = BaostockDataSource()
        try:
            pipeline = DataPipeline(store=store, sources=[bs])
            symbols = TEST_SYMBOLS[:1]
            bars1 = pipeline.get_bars(
                symbols, datetime(2023, 6, 1), datetime(2023, 12, 31),
                from_cache=False,
            )
            bars2 = pipeline.get_bars(
                symbols, datetime(2023, 6, 1), datetime(2023, 12, 31),
                from_cache=True,
            )
        finally:
            bs.close()
        assert len(bars1) == len(bars2)
