"""Monte Carlo 模拟验证 (借鉴 BigQuant / 量化私募风控标配).

目的:
- 对回测 PnL 路径做扰动, 评估分布 (mean / std / VaR / CVaR)
- 检测策略是否依赖单一路径 (过拟合风险)
- 给出最大可承受损失的置信区间

References:
- BigQuant 文档: 蒙特卡洛模拟
- 私募合规要求: 最大回撤 > 历史 1.5x 必须告警
- 米筐 RQAlpha: monte_carlo 模块
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from quant_fund.utils.logging import get_logger

logger = get_logger("sim.monte_carlo")


@dataclass(slots=True)
class MonteCarloResult:
    """Monte Carlo 模拟结果."""

    n_sims: int
    n_periods: int
    mean_final_return: float
    std_final_return: float
    percentile_5: float  # 5% 分位数 (worst 5%)
    percentile_25: float
    percentile_50: float  # median
    percentile_75: float
    percentile_95: float
    prob_positive: float  # 正收益概率
    prob_drawdown_20: float  # 20% 回撤概率
    var_95: float  # 95% VaR (负数)
    cvar_95: float  # 95% CVaR (负数)
    mean_max_dd: float  # 平均最大回撤

    def to_dict(self) -> dict[str, Any]:
        return asdict_d(self)


def asdict_d(obj: Any) -> dict[str, Any]:
    """asdict 但跳过 slot-only dataclass 的问题."""
    from dataclasses import asdict
    try:
        return asdict(obj)
    except Exception:
        return obj.__dict__


def monte_carlo_paths(daily_returns: pd.Series | np.ndarray,
                       n_sims: int = 1000,
                       n_periods: int = 252,
                       seed: int | None = 42,
                       method: str = "bootstrap",
                       ) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """生成 n_sims 条 PnL 路径.

    method:
    - "bootstrap": 从历史日收益有放回抽样 (保留分布特征)
    - "parametric": 假设正态分布, 用 mean/std 生成 (保守)
    - "block": 块抽样, 保留自相关 (更真实)

    返回: (paths[n_sims, n_periods], stats)
    """
    if seed is not None:
        np.random.seed(seed)
    rets = np.asarray(daily_returns, dtype=float)
    rets = rets[~np.isnan(rets)]
    if len(rets) < 5:
        raise ValueError(f"insufficient returns: {len(rets)}")
    n_sims = int(n_sims)
    n_periods = int(n_periods)
    paths = np.zeros((n_sims, n_periods))
    for i in range(n_sims):
        if method == "bootstrap":
            idx = np.random.randint(0, len(rets), size=n_periods)
            paths[i] = rets[idx]
        elif method == "parametric":
            mu, sigma = float(rets.mean()), float(rets.std())
            paths[i] = np.random.normal(mu, sigma, n_periods)
        elif method == "block":
            # 块大小 = 5 (1 周)
            block_size = 5
            n_blocks = (n_periods + block_size - 1) // block_size
            start_idx = np.random.randint(
                0, max(1, len(rets) - block_size), size=n_blocks)
            sampled = np.concatenate(
                [rets[s:s + block_size] for s in start_idx]
            )[:n_periods]
            paths[i] = sampled
        else:
            raise ValueError(f"unknown method: {method}")
    return paths, {
        "mean": paths.mean(axis=0),
        "std": paths.std(axis=0),
        "p5": np.percentile(paths, 5, axis=0),
        "p95": np.percentile(paths, 95, axis=0),
    }


def summarize_paths(paths: np.ndarray) -> MonteCarloResult:
    """从 PnL 路径计算汇总指标."""
    n_sims, n_periods = paths.shape
    # 累计收益 = cumprod(1+r) - 1
    cum = np.cumprod(1 + paths, axis=1) - 1
    final_returns = cum[:, -1]
    # 最大回撤
    cum_equity = np.cumprod(1 + paths, axis=1)
    running_max = np.maximum.accumulate(cum_equity, axis=1)
    drawdown = (cum_equity - running_max) / running_max
    max_dd_per_path = drawdown.min(axis=1)
    # 20% 回撤概率
    prob_dd_20 = float(np.mean(max_dd_per_path <= -0.20))
    # VaR / CVaR
    var_95 = float(np.percentile(final_returns, 5))
    cvar_95 = float(final_returns[final_returns <= var_95].mean())
    return MonteCarloResult(
        n_sims=n_sims, n_periods=n_periods,
        mean_final_return=float(final_returns.mean()),
        std_final_return=float(final_returns.std()),
        percentile_5=float(np.percentile(final_returns, 5)),
        percentile_25=float(np.percentile(final_returns, 25)),
        percentile_50=float(np.percentile(final_returns, 50)),
        percentile_75=float(np.percentile(final_returns, 75)),
        percentile_95=float(np.percentile(final_returns, 95)),
        prob_positive=float((final_returns > 0).mean()),
        prob_drawdown_20=prob_dd_20,
        var_95=var_95,
        cvar_95=cvar_95,
        mean_max_dd=float(max_dd_per_path.mean()),
    )


def monte_carlo_validate(daily_returns: pd.Series,
                          n_sims: int = 1000,
                          n_periods: int = 252,
                          method: str = "bootstrap",
                          seed: int = 42) -> MonteCarloResult:
    """一键验证: 跑 MC + 汇总.

    工业级用法:
        result = monte_carlo_validate(rets)
        if result.prob_drawdown_20 > 0.1:  # 10% 概率 20% 回撤
            策略不可接受
        if result.prob_positive < 0.55:  # 胜率 < 55%
            策略需改进
    """
    paths, _ = monte_carlo_paths(daily_returns, n_sims, n_periods, seed, method)
    return summarize_paths(paths)


def strategy_robustness_check(result: MonteCarloResult) -> dict[str, Any]:
    """策略鲁棒性评估.

    工业级标准 (BigQuant 文档):
    - prob_positive > 55% (胜率)
    - percentile_5 > -20% (95% 置信最差不超过 -20%)
    - prob_drawdown_20 < 10%
    - mean_final_return > 0
    """
    checks: dict[str, Any] = {}
    checks["pass_overall"] = True
    # 1. 胜率
    if result.prob_positive >= 0.55:
        checks["prob_positive"] = "PASS"
    else:
        checks["prob_positive"] = "FAIL"
        checks["pass_overall"] = False
    # 2. 5% 分位数
    if result.percentile_5 >= -0.20:
        checks["p5_not_too_bad"] = "PASS"
    else:
        checks["p5_not_too_bad"] = "FAIL"
        checks["pass_overall"] = False
    # 3. 20% 回撤概率
    if result.prob_drawdown_20 <= 0.10:
        checks["dd_20_prob"] = "PASS"
    else:
        checks["dd_20_prob"] = "FAIL"
        checks["pass_overall"] = False
    # 4. 平均收益
    if result.mean_final_return > 0:
        checks["mean_positive"] = "PASS"
    else:
        checks["mean_positive"] = "FAIL"
        checks["pass_overall"] = False
    return checks
