"""风险预算管理 (借鉴 JoinQuant / 米筐 / BigQuant 工业级方案).

核心功能:
1. **Kelly 公式** - 凯利最优仓位 (基于胜率 + 盈亏比)
2. **Volatility Targeting** - 波动率目标约束 (使组合波动稳定)
3. **Risk Parity** - 风险平价 (每只股票贡献等量风险)
4. **Drawdown-based Reduction** - 回撤触发式降仓 (核心防爆仓机制)

为什么需要:
- 固定 10% 单只仓位忽略了波动率差异 (茅台 vs ST)
- Kelly 公式让数学最优仓位, 但要 cap 在合理范围
- 回撤降仓是工业级标配 (JoinQuant/米筐都有)
- Risk Parity 是机构主流方案 (桥水等)

References:
- Kelly, J. L. (1956). A new interpretation of information rate.
- 桥水全天候: risk parity 基础
- JoinQuant 文档: 仓位控制 (动态调仓)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from quant_fund.utils.logging import get_logger

logger = get_logger("risk.budget")


@dataclass(slots=True)
class KellyConfig:
    """Kelly 公式参数."""

    min_win_rate: float = 0.40  # 低于此胜率不开仓
    min_edge: float = 0.02  # 最小 edge (期望收益 - 1)
    kelly_fraction: float = 0.25  # Kelly 系数 (1/4 Kelly, 工业级保守)
    max_kelly_weight: float = 0.20  # 单只最大 Kelly 权重


@dataclass(slots=True)
class VolTargetConfig:
    """波动率目标参数."""

    target_vol: float = 0.10  # 年化目标波动率 10%
    lookback: int = 60  # 波动率回看期
    max_weight: float = 0.20  # 单只最大权重 (即使 vol 很低)
    min_weight: float = 0.01  # 最小权重 (避免过小)
    floor_vol: float = 0.05  # 波动率地板 (避免除零)


@dataclass(slots=True)
class DrawdownConfig:
    """回撤降仓参数 (JoinQuant / 米筐标准)."""

    soft_dd: float = 0.05  # 5% 回撤 -> 减仓到 70%
    hard_dd: float = 0.10  # 10% 回撤 -> 减仓到 40%
    kill_dd: float = 0.20  # 20% 回撤 -> 触发 kill switch
    recovery_dd: float = 0.02  # 回撤恢复到 2% 以内, 恢复正常仓位


def kelly_weight(win_rate: float, avg_win: float, avg_loss: float,
                  config: KellyConfig | None = None) -> float:
    """凯利公式计算最优单次下注比例.

    f* = (p * b - q) / b
    其中:
    - p = 胜率
    - b = 盈亏比 (avg_win / avg_loss)
    - q = 1 - p

    返回: 0..max_kelly_weight 的权重
    """
    cfg = config or KellyConfig()
    if win_rate < cfg.min_win_rate or avg_loss <= 0 or avg_win <= 0:
        return 0.0
    b = avg_win / avg_loss
    q = 1 - win_rate
    # 经典 Kelly: f* = (p*b - q) / b
    f_star = (win_rate * b - q) / b
    # edge: 期望单期收益 (p * win - q * loss > min_edge?)
    edge = win_rate * avg_win - q * avg_loss
    if f_star <= 0 or edge < cfg.min_edge:
        return 0.0
    # 1/4 Kelly (保守)
    f = f_star * cfg.kelly_fraction
    return min(f, cfg.max_kelly_weight)


def vol_target_weight(price_returns: pd.Series,
                        target_vol: float = 0.10,
                        lookback: int = 60,
                        max_weight: float = 0.20,
                        min_weight: float = 0.01,
                        floor_vol: float = 0.05) -> float:
    """波动率目标: 反波动率加权.

    公式: weight = target_vol / realized_vol
    如果 realized_vol 太高, 减仓; 太低, 加仓.
    """
    if price_returns is None or len(price_returns) < 5:
        return min_weight
    rets = price_returns.pct_change().dropna().tail(lookback)
    if rets.empty or rets.std() <= 0:
        return min_weight
    realized_vol = float(rets.std() * (252 ** 0.5))
    # 地板, 防止过小波动率导致权重爆炸
    realized_vol = max(realized_vol, floor_vol)
    weight = target_vol / realized_vol
    return max(min_weight, min(weight, max_weight))


def risk_parity_weights(returns: pd.DataFrame) -> dict[str, float]:
    """风险平价权重: 每只股票风险贡献相等.

    输入: returns 是 columns=symbols 的 DataFrame
    返回: {symbol: weight} (权重和 = 1)
    """
    if returns is None or returns.empty or returns.shape[1] == 0:
        return {}
    vols = returns.std() * (252 ** 0.5)
    vols = vols.replace(0, np.nan).dropna()
    if vols.empty:
        n = returns.shape[1]
        return {c: 1.0 / n for c in returns.columns}
    # 反波动率加权
    inv_vol = 1.0 / vols
    total = inv_vol.sum()
    return {sym: float(inv_vol[sym] / total) for sym in inv_vol.index}


def adaptive_weights_by_recent_performance(
    strategy_returns: dict[str, pd.Series],
    lookback: int = 30,
    min_weight: float = 0.05,
    max_weight: float = 0.40,
) -> dict[str, float]:
    """根据近期 Sharpe 自适应权重 (动态权重)."""
    if not strategy_returns:
        return {}
    scores: dict[str, float] = {}
    for name, rets in strategy_returns.items():
        if rets is None or len(rets) < 5:
            scores[name] = min_weight
            continue
        r = rets.tail(lookback)
        std = r.std()
        if std <= 0:
            scores[name] = min_weight
            continue
        sharpe = float(r.mean() / std)
        # map sharpe -> weight (capped)
        w = max(min_weight, min(max_weight, sharpe / 2.5))
        scores[name] = w
    total = sum(scores.values())
    if total <= 0:
        n = len(scores)
        return {k: 1.0 / n for k in scores}
    return {k: v / total for k, v in scores.items()}


@dataclass(slots=True)
class DrawdownState:
    """回撤状态 (实时跟踪)."""

    current_dd: float = 0.0  # 当前回撤 (负数)
    peak_equity: float = 0.0
    last_equity: float = 0.0
    position_scale: float = 1.0  # 当前仓位缩放 (1.0 = 满仓, 0.4 = 减到 40%)
    level: str = "NORMAL"  # NORMAL / SOFT / HARD / KILLED


class DrawdownReducer:
    """回撤触发式降仓 (JoinQuant / 米筐标配).

    规则 (configurable):
    - soft_dd (5%): position_scale = 0.7
    - hard_dd (10%): position_scale = 0.4
    - kill_dd (20%): 触发 kill switch
    - recovery_dd (2%): 恢复到满仓
    """

    def __init__(self, config: DrawdownConfig | None = None,
                 kill_callback: Any | None = None) -> None:
        self.config = config or DrawdownConfig()
        self.state = DrawdownState()
        self.kill_callback = kill_callback
        self._history: list[dict[str, Any]] = []

    def update(self, current_equity: float) -> DrawdownState:
        """更新回撤状态. 返回新 state."""
        cfg = self.config
        st = self.state
        st.last_equity = current_equity
        if st.peak_equity <= 0:
            st.peak_equity = current_equity
        st.peak_equity = max(st.peak_equity, current_equity)
        # 当前回撤
        if st.peak_equity > 0:
            st.current_dd = (current_equity / st.peak_equity) - 1.0
        # 触发规则
        prev_scale = st.position_scale
        prev_level = st.level
        if st.current_dd <= -cfg.kill_dd:
            st.position_scale = 0.0
            st.level = "KILLED"
            if self.kill_callback:
                try:
                    self.kill_callback(st.current_dd)
                except Exception as e:
                    logger.error(f"kill callback failed: {e}")
        elif st.current_dd <= -cfg.hard_dd:
            st.position_scale = 0.4
            st.level = "HARD"
        elif st.current_dd <= -cfg.soft_dd:
            st.position_scale = 0.7
            st.level = "SOFT"
        elif st.current_dd >= -cfg.recovery_dd and prev_level != "NORMAL":
            # 恢复
            st.position_scale = 1.0
            st.level = "NORMAL"
        # 记录
        if prev_scale != st.position_scale or prev_level != st.level:
            logger.info(
                f"DD transition: {prev_level} ({prev_scale:.0%}) -> "
                f"{st.level} ({st.position_scale:.0%}), dd={st.current_dd:.2%}"
            )
            self._history.append({
                "at": datetime.now().isoformat(),
                "equity": current_equity,
                "peak": st.peak_equity,
                "dd": st.current_dd,
                "from_level": prev_level,
                "to_level": st.level,
                "from_scale": prev_scale,
                "to_scale": st.position_scale,
            })
            if len(self._history) > 100:
                self._history = self._history[-100:]
        return st

    def to_dict(self) -> dict[str, Any]:
        return {
            "current_dd": self.state.current_dd,
            "peak_equity": self.state.peak_equity,
            "last_equity": self.state.last_equity,
            "position_scale": self.state.position_scale,
            "level": self.state.level,
            "n_transitions": len(self._history),
            "history": self._history[-10:],
        }


class KellyVolPositionSizer:
    """Kelly + Vol Targeting 综合仓位决策.

    工业级做法 (米筐/JoinQuant):
    1. 先用 vol targeting 决定基准仓位
    2. 再用 Kelly 调整 (基于历史胜率)
    3. cap 在 max_weight 内
    4. 与 drawdown reducer 联动
    """

    def __init__(self, kelly_cfg: KellyConfig | None = None,
                 vol_cfg: VolTargetConfig | None = None) -> None:
        self.kelly_cfg = kelly_cfg or KellyConfig()
        self.vol_cfg = vol_cfg or VolTargetConfig()

    def compute(self, price_returns: pd.Series,
                  win_rate: float | None = None,
                  avg_win: float | None = None,
                  avg_loss: float | None = None,
                  ) -> dict[str, float]:
        """计算建议权重.

        price_returns: 某只股票的日收益序列 (或价格序列)
        win_rate / avg_win / avg_loss: 历史统计 (用于 Kelly)
        """
        # 1. Vol targeting
        vol_w = vol_target_weight(
            price_returns,
            target_vol=self.vol_cfg.target_vol,
            lookback=self.vol_cfg.lookback,
            max_weight=self.vol_cfg.max_weight,
            min_weight=self.vol_cfg.min_weight,
            floor_vol=self.vol_cfg.floor_vol,
        )
        # 2. Kelly (如果有历史数据)
        kelly_w = 0.0
        if (win_rate is not None and avg_win is not None
                and avg_loss is not None):
            kelly_w = kelly_weight(win_rate, avg_win, avg_loss,
                                     self.kelly_cfg)
        # 3. 综合: 用 vol 为主, Kelly 调节
        if kelly_w > 0:
            # 0.5 vol + 0.5 kelly
            combined = 0.5 * vol_w + 0.5 * kelly_w
        else:
            combined = vol_w
        return {
            "vol_target_weight": vol_w,
            "kelly_weight": kelly_w,
            "combined_weight": combined,
        }
