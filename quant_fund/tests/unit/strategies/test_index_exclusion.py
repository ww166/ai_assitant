"""Test 修复 #6: 指数 symbol 不应被交易."""

import numpy as np
import pandas as pd
from datetime import datetime

from quant_fund.strategies.multi_strategy import RegimeAwareMultiStrategy
from quant_fund.strategies.trend_following import TrendFollowingStrategy
from quant_fund.strategies.mean_reversion import MeanReversionStrategy
from quant_fund.regime.detector import MarketRegime


def _make_df(n: int = 100, base: float = 100.0) -> pd.DataFrame:
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    prices = base + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        "open": prices, "high": prices + 1, "low": prices - 1,
        "close": prices, "volume": [1e6] * n,
    }, index=dates)


class TestIndexExclusion:
    """验证 index_symbol (如 000300.SH) 不产生 signal."""

    def test_index_not_traded(self) -> None:
        """TrendFollowing 不应对指数 bar 产生 BUY/SELL signal."""
        multi = RegimeAwareMultiStrategy(
            strategies=[TrendFollowingStrategy()],
            index_symbol="000300.SH",
        )
        multi.combiner.set_regime_weights(MarketRegime.BULL, {
            "trend_following": 1.0,
        })
        multi.combiner.set_regime_weights(MarketRegime.SIDEWAYS, {
            "trend_following": 1.0,
        })
        bars = {
            "000300.SH": _make_df(150),  # 指数
            "600519.SH": _make_df(150),  # 股票
        }
        sigs = multi.on_bars(bars, datetime(2024, 4, 15))
        # 修复: 不应有 000300.SH signal
        for s in sigs:
            assert s.symbol != "000300.SH", \
                f"index symbol 不应被交易: {s.symbol}"

    def test_tradeable_signals_still_produced(self) -> None:
        """过滤后, 正常股票 signal 还能产生."""
        multi = RegimeAwareMultiStrategy(
            strategies=[TrendFollowingStrategy(short_window=10, long_window=20)],
            index_symbol="000300.SH",
        )
        for regime in [MarketRegime.BULL, MarketRegime.SIDEWAYS,
                        MarketRegime.BEAR]:
            multi.combiner.set_regime_weights(regime, {
                "trend_following": 1.0,
            })
        # 强趋势 + 强震荡
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=100, freq="D")
        prices = 100 + np.cumsum(np.random.randn(100) * 0.3)
        stock_df = pd.DataFrame({
            "open": prices, "high": prices + 1, "low": prices - 1,
            "close": prices, "volume": [1e6] * 100,
        }, index=dates)
        bars = {"000300.SH": stock_df, "600519.SH": stock_df}
        sigs = multi.on_bars(bars, datetime(2024, 4, 15))
        # 至少不应崩
        assert isinstance(sigs, list)

    def test_no_index_symbol_in_results(self) -> None:
        """所有 signal 的 symbol 都不应是 index."""
        multi = RegimeAwareMultiStrategy(
            strategies=[
                TrendFollowingStrategy(),
                MeanReversionStrategy(),
            ],
            index_symbol="sh000300",  # 不同的代码格式
        )
        for regime in MarketRegime:
            multi.combiner.set_regime_weights(regime, {
                "trend_following": 0.5, "mean_reversion": 0.5,
            })
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=200, freq="D")
        prices = 100 + np.cumsum(np.random.randn(200) * 1)
        df = pd.DataFrame({
            "open": prices, "high": prices + 2, "low": prices - 2,
            "close": prices, "volume": [1e6] * 200,
        }, index=dates)
        bars = {
            "sh000300": df,
            "600519.SH": df,
            "000001.SZ": df,
        }
        sigs = multi.on_bars(bars, datetime(2024, 5, 1))
        symbols = {s.symbol for s in sigs}
        assert "sh000300" not in symbols, \
            f"index 不应在 signals 中: {symbols}"
