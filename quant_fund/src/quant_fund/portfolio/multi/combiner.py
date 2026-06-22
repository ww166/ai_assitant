"""多策略组合.

每个 strategy 输出自己的目标权重, combiner 按规则汇总:
- 等权: 简单均分
- 风险平价: 按波动率倒数加权
- 动态权重: 基于近期表现
- Regime 自适应: 不同 regime 用不同策略组合

Combiner 输出组合目标权重 -> 风控 -> BacktestEngine
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from quant_fund.core.types import Signal
from quant_fund.regime.detector import MarketRegime, RegimeState
from quant_fund.utils.logging import get_logger

logger = get_logger("combiner")


@dataclass(slots=True)
class StrategyWeight:
    """策略权重配置."""

    name: str
    weight: float
    risk_budget: float = 0.30  # 该策略最大可承受风险
    enabled: bool = True
    notes: str = ""


@dataclass(slots=True)
class StrategyPerformance:
    """策略近期表现 (用于动态权重)."""

    name: str
    lookback_returns: list[float] = field(default_factory=list)  # 最近 N 个日收益
    sharpe: float = 0.0
    max_drawdown: float = 0.0
    last_update: datetime = field(default_factory=datetime.now)

    def update(self, daily_return: float) -> None:
        self.lookback_returns.append(daily_return)
        if len(self.lookback_returns) > 60:  # 保留 60 天
            self.lookback_returns = self.lookback_returns[-60:]
        if len(self.lookback_returns) >= 5:
            arr = np.array(self.lookback_returns)
            if arr.std() > 0:
                self.sharpe = float(arr.mean() / arr.std() * np.sqrt(252))
            cum = np.cumprod(1 + arr)
            peak = np.maximum.accumulate(cum)
            dd = (peak - cum) / peak
            self.max_drawdown = float(dd.max()) if len(dd) > 0 else 0.0
        self.last_update = datetime.now()


class StrategyCombiner:
    """策略组合器.

    收集多个 strategy 的 signals, 按权重合并为最终目标权重.
    """

    def __init__(self, method: str = "equal_weight",
                 risk_parity_lookback: int = 60,
                 adaptive_lookback: int = 30) -> None:
        self.method = method
        self.risk_parity_lookback = risk_parity_lookback
        self.adaptive_lookback = adaptive_lookback
        self._weights: dict[str, StrategyWeight] = {}
        self._performances: dict[str, StrategyPerformance] = {}
        self._regime_weights: dict[MarketRegime, dict[str, float]] = {}
        self._current_regime: RegimeState | None = None

    def register(self, name: str, weight: float = 1.0,
                 risk_budget: float = 0.30) -> None:
        """注册一个策略."""
        self._weights[name] = StrategyWeight(
            name=name, weight=weight, risk_budget=risk_budget,
        )
        self._performances[name] = StrategyPerformance(name=name)

    def set_weights(self, weights: dict[str, float]) -> None:
        """批量设置权重."""
        total = sum(weights.values())
        if total > 0:
            for name, w in weights.items():
                if name in self._weights:
                    self._weights[name].weight = w / total
                else:
                    self.register(name, w)

    def set_regime_weights(self, regime: MarketRegime,
                            weights: dict[str, float]) -> None:
        """设置某 regime 下的策略权重."""
        self._regime_weights[regime] = weights

    def set_current_regime(self, regime: RegimeState) -> None:
        self._current_regime = regime

    def get_active_weights(self) -> dict[str, float]:
        """根据当前 regime 返回激活的策略权重."""
        if (self._current_regime
                and self._current_regime.regime in self._regime_weights):
            rw = self._regime_weights[self._current_regime.regime]
            # 只用当前 regime 配置的策略
            return {n: w for n, w in rw.items() if w > 0}
        # 默认: 用全部启用的策略
        return {n: w.weight for n, w in self._weights.items() if w.enabled}

    def combine(self, signals_by_strategy: dict[str, list[Signal]]
                ) -> list[Signal]:
        """合并多个 strategy 的 signals.

        signals_by_strategy: {strategy_name: [Signal, ...]}

        返回: 合并后的 signals (每个 symbol 一条)
        """
        # 自动注册未注册的策略 (用等权, 适用于动态策略集)
        for strat_name in signals_by_strategy:
            if strat_name not in self._weights:
                self.register(strat_name, weight=1.0)
        # 优先用 regime 权重; 对于 regime 没有的, 补一个等权 fallback
        regime_weights = self.get_active_weights()
        if not regime_weights:
            return []
        weights = dict(regime_weights)
        # 给未在 regime 权重里的策略补等权 fallback
        # 修复 #3: 严格归一化. 任何情况下, 最终 weights 和必须 = 1.0
        # (之前逻辑: 已知缩放到 50%, 已知和 > 1 时会破坏)
        known = set(weights)
        unknown_strats = [n for n in signals_by_strategy if n not in known]
        if not weights and not unknown_strats:
            return []
        # 构造合并的 raw weights
        merged: dict[str, float] = dict(weights)
        if unknown_strats:
            # 未知策略: 已知总和的 50%, 等分
            known_total = sum(merged.values())
            unknown_budget = (
                0.5 * known_total if known_total > 0
                else 1.0 / max(1, len(unknown_strats))
            )
            per_unknown = unknown_budget / len(unknown_strats)
            for u in unknown_strats:
                merged[u] = per_unknown
        # 严格归一化 (兜底, 处理所有边界)
        total = sum(merged.values())
        if total > 0:
            for k in merged:
                merged[k] = merged[k] / total
        else:
            # 极端: 全部为 0 (不应该发生, 但防御)
            n = max(1, len(merged))
            for k in merged:
                merged[k] = 1.0 / n
        weights = merged

        # 按 symbol 汇总
        symbol_signals: dict[str, dict[str, Any]] = {}
        for strat_name, sigs in signals_by_strategy.items():
            if strat_name not in weights:
                continue
            w = weights[strat_name]
            for sig in sigs:
                if sig.symbol not in symbol_signals:
                    symbol_signals[sig.symbol] = {
                        "weighted_strength": 0.0,
                        "side": sig.side,
                        "strategies": [],
                        "datetime": sig.datetime,
                    }
                # 加权: 累加 strength * weight
                current = symbol_signals[sig.symbol]
                current["weighted_strength"] += sig.strength * w
                current["strategies"].append(strat_name)
                # 多数决确定方向
                if sig.strength > 0:
                    current["side"] = sig.side
                elif sig.strength < 0 and current["weighted_strength"] < 0:
                    current["side"] = sig.side

        # 归一化
        out: list[Signal] = []
        for sym, info in symbol_signals.items():
            strength = max(-1.0, min(1.0, info["weighted_strength"]))
            if abs(strength) < 0.05:  # 过滤弱信号
                continue
            out.append(Signal(
                symbol=sym, datetime=info["datetime"],
                side=info["side"], strength=strength,
                strategy_id="combiner",
                metadata={"strategies": info["strategies"]},
            ))
        return out

    def report_performance(self, strategy_name: str, daily_return: float
                            ) -> None:
        """记录策略日收益 (用于动态权重)."""
        if strategy_name not in self._performances:
            self._performances[strategy_name] = StrategyPerformance(name=strategy_name)
        self._performances[strategy_name].update(daily_return)

    def compute_risk_parity_weights(self) -> dict[str, float]:
        """计算风险平价权重 (波动率倒数加权)."""
        weights = self.get_active_weights()
        if not weights:
            return {}
        # 估计每个策略的波动率
        vols: dict[str, float] = {}
        for name in weights:
            perf = self._performances.get(name)
            if perf and len(perf.lookback_returns) >= 5:
                vol = float(np.std(perf.lookback_returns) * np.sqrt(252))
                vols[name] = max(vol, 0.01)
            else:
                vols[name] = 0.15  # 默认 15%
        inv_vols = {n: 1.0 / v for n, v in vols.items()}
        total = sum(inv_vols.values())
        return {n: w / total for n, w in inv_vols.items()}

    def compute_adaptive_weights(self) -> dict[str, float]:
        """根据近期 Sharpe 动态调整权重 (Sharpe 越高, 权重越大)."""
        weights = self.get_active_weights()
        if not weights:
            return {}
        scores: dict[str, float] = {}
        for name in weights:
            perf = self._performances.get(name)
            if perf and perf.sharpe > -0.5:  # 允许略负
                # 最大权重 0.4, 最小 0.05
                scores[name] = max(0.05, min(0.4, perf.sharpe / 2.5))
            else:
                scores[name] = 0.05
        total = sum(scores.values())
        return {n: w / total for n, w in scores.items()}

    def status(self) -> dict[str, Any]:
        """返回组合器状态 (用于监控)."""
        return {
            "method": self.method,
            "registered_strategies": list(self._weights.keys()),
            "active_weights": self.get_active_weights(),
            "current_regime": (
                self._current_regime.regime.value
                if self._current_regime else None
            ),
            "performances": {
                name: {"sharpe": p.sharpe, "max_dd": p.max_drawdown,
                       "n_samples": len(p.lookback_returns)}
                for name, p in self._performances.items()
            },
        }
