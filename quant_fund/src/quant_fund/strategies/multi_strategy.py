"""多策略 + Regime 感知的回测 wrapper.

让 BacktestEngine 能跑多策略:
- on_bars() 调用所有 sub-strategy
- 用 regime-aware combiner 合并
- 返回合并后的 signals

让 backtest 一次跑完整个周期, 不需要每 5 天 rebalance.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.portfolio.multi.combiner import StrategyCombiner
from quant_fund.regime.detector import (
    MarketRegime, RegimeDetector, RegimeState,
)
from quant_fund.strategies.base import Strategy
from quant_fund.utils.logging import get_logger

logger = get_logger("multi_strategy")


class RegimeAwareMultiStrategy(Strategy):
    """Regime 感知的多策略组合.

    内部:
    - 维护一组 sub-strategies
    - 用 RegimeDetector 检测市场状态
    - 用 StrategyCombiner 合并 (regime-aware 权重)
    - 输出统一 signals
    """

    name = "regime_aware_multi"
    description = "多策略 + regime-aware 合并"

    def __init__(self, strategies: list[Strategy] | None = None,
                 regime_weights: dict[MarketRegime, dict[str, float]] | None = None,
                 index_symbol: str = "000300.SH",
                 warmup_bars: int = 60,
                 max_combined_weight: float = 0.10,
                 ) -> None:
        super().__init__()
        self.strategies = strategies or []
        self.index_symbol = index_symbol
        self.warmup_bars = warmup_bars
        self.max_combined_weight = max_combined_weight
        self.combiner = StrategyCombiner(method="equal_weight")
        if regime_weights:
            for regime, weights in regime_weights.items():
                self.combiner.set_regime_weights(regime, weights)
        # 默认注册所有策略
        for s in self.strategies:
            self.combiner.register(s.name or s.__class__.__name__)
        # 内部 state
        self._index_history: list[tuple[datetime, float]] = []
        self._last_regime: RegimeState | None = None

    def add_strategy(self, strategy: Strategy) -> None:
        self.strategies.append(strategy)
        self.combiner.register(strategy.name or strategy.__class__.__name__)

    def warmup_period(self) -> int:
        return max(self.warmup_bars,
                    max((s.warmup_period() for s in self.strategies), default=0))

    def on_bars(self, bars_by_symbol: dict[str, pd.DataFrame],
                current_time: datetime) -> list[Signal]:
        if not self.strategies:
            return []

        # 1. 检测市场 regime (从指数)
        regime = self._detect_regime(bars_by_symbol, current_time)
        if regime:
            self._last_regime = regime
            self.combiner.set_current_regime(regime)
            # 滚动记录
            idx_bar = bars_by_symbol.get(self.index_symbol)
            if idx_bar is not None and not idx_bar.empty:
                last_close = float(idx_bar["close"].iloc[-1])
                self._index_history.append((current_time, last_close))
                if len(self._index_history) > 250:
                    self._index_history = self._index_history[-250:]

        # 2. 调用所有 sub-strategies
        # 修复缺陷 #6: 过滤 index_symbol (如 000300.SH), 防止子策略
        # 对不可交易的指数 bar 产生 signal. backtest engine / orchestrator
        # 调用时通常会传入 index bar 作为 regime 检测依据, 但子策略
        # 只需要 tradeable_symbols.
        tradeable_bars = {
            sym: df for sym, df in bars_by_symbol.items()
            if sym != self.index_symbol
        }
        if len(tradeable_bars) < len(bars_by_symbol):
            logger.debug(
                f"过滤 index bar: {self.index_symbol} "
                f"({len(bars_by_symbol) - len(tradeable_bars)} bar(s) 排除)"
            )
        signals_by_strat: dict[str, list[Signal]] = {}
        for strat in self.strategies:
            try:
                sigs = strat.on_bars(tradeable_bars, current_time)
                name = strat.name or strat.__class__.__name__
                signals_by_strat[name] = sigs
            except Exception as e:
                logger.debug(f"strategy {strat.name} failed: {e}")
                continue
        if not signals_by_strat:
            return []

        # 3. 合并
        return self.combiner.combine(signals_by_strat)

    def _detect_regime(self, bars_by_symbol: dict[str, pd.DataFrame],
                        current_time: datetime) -> RegimeState | None:
        """从指数 bar 检测 regime."""
        df = bars_by_symbol.get(self.index_symbol)
        if df is None or df.empty or len(df) < 60:
            # fallback: SIDEWAYS
            return RegimeState(
                regime=MarketRegime.SIDEWAYS, confidence=0.5,
                trend_strength=0.0, momentum_20d=0.0,
                volatility_20d=0.0, breadth=0.0,
                timestamp=current_time,
            )
        try:
            detector = RegimeDetector()
            state = detector.detect(df.reset_index())
            # 强制 timestamp 为 current_time (用最新 bar 的)
            return RegimeState(
                regime=state.regime, confidence=state.confidence,
                trend_strength=state.trend_strength,
                momentum_20d=state.momentum_20d,
                volatility_20d=state.volatility_20d,
                breadth=state.breadth, timestamp=current_time,
            )
        except Exception as e:
            logger.debug(f"regime detect failed: {e}")
            return None
