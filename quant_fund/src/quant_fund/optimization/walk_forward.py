"""Walk-forward 参数寻优.

核心思想: 永远在历史数据上寻参, 在未来数据上验证.
- 训练期: 例如 2 年
- 测试期: 例如 6 月
- 滚动: 每次向前 6 月, 重新训练和测试

好处:
- 真实反映样本外表现
- 避免过拟合
- 模拟实盘 (训练在历史, 部署在未来)

输出:
- 每轮的参数 + IS (训练) 指标 + OOS (测试) 指标
- 合并后的 OOS 净值曲线
- 平均 OOS 指标 (Sharpe, Max DD, etc.)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any, Callable

from loguru import logger

from quant_fund.backtest.engine import BacktestConfig, BacktestEngine
from quant_fund.backtest.metrics import (
    annualized_return, max_drawdown, sharpe_ratio, total_return,
)
from quant_fund.core.types import Bar
from quant_fund.strategies.base import Strategy


class OptimizeMetric(StrEnum):
    """优化目标指标."""

    SHARPE = "SHARPE"           # 夏普比率
    SORTINO = "SORTINO"
    CALMAR = "CALMAR"           # 收益/MaxDD
    TOTAL_RETURN = "TOTAL_RETURN"
    OOS_SHARPE = "OOS_SHARPE"   # 样本外夏普 (推荐)


@dataclass(slots=True)
class FoldResult:
    """Walk-forward 单轮结果."""

    fold: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    best_params: dict[str, Any]
    in_sample_metrics: dict[str, float]
    out_of_sample_metrics: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "fold": self.fold,
            "train_period": [self.train_start.isoformat(),
                              self.train_end.isoformat()],
            "test_period": [self.test_start.isoformat(),
                             self.test_end.isoformat()],
            "best_params": self.best_params,
            "in_sample": self.in_sample_metrics,
            "out_of_sample": self.out_of_sample_metrics,
        }


@dataclass(slots=True)
class WalkForwardResult:
    """Walk-forward 完整结果."""

    strategy_name: str
    param_grid: dict[str, list]
    folds: list[FoldResult] = field(default_factory=list)
    aggregated_metrics: dict[str, float] = field(default_factory=dict)
    oos_equity_curve: list[float] = field(default_factory=list)
    oos_returns: list[float] = field(default_factory=list)
    is_overfit: bool = False
    overfit_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy_name,
            "param_grid": self.param_grid,
            "n_folds": len(self.folds),
            "aggregated_metrics": self.aggregated_metrics,
            "is_overfit": self.is_overfit,
            "overfit_reason": self.overfit_reason,
            "folds": [f.to_dict() for f in self.folds],
        }


def generate_param_combinations(grid) -> list[dict[str, Any]]:
    """生成参数网格的所有组合.

    支持两种输入:
    1. dict[str, list]: e.g. {"fast": [5, 10], "slow": [60, 120]}
       -> 笛卡尔积所有组合
    2. list[dict]: 已生成的组合列表, 直接返回 (用于手工指定)
    3. None/empty: 返回 [{}] (空组合, 用默认参数)
    """
    if not grid:
        return [{}]
    if isinstance(grid, list):
        # 已生成的 list, 直接返回
        return list(grid) if grid else [{}]
    if not isinstance(grid, dict):
        return [{}]
    keys = list(grid.keys())
    values = [grid[k] for k in keys]

    def _gen(idx: int, current: dict) -> list[dict]:
        if idx == len(keys):
            return [dict(current)]
        results = []
        for v in values[idx]:
            current[keys[idx]] = v
            results.extend(_gen(idx + 1, current))
        return results
    return _gen(0, {})


def compute_metrics(equity_curve: list[float],
                    period_days: int = 252) -> dict[str, float]:
    """从权益曲线计算指标."""
    if not equity_curve or len(equity_curve) < 2:
        return {"total_return": 0.0, "sharpe": 0.0, "max_dd": 0.0,
                "annualized": 0.0, "n_periods": 0}
    eq = equity_curve
    total = (eq[-1] / eq[0] - 1) if eq[0] > 0 else 0.0
    rets = [(eq[i] / eq[i - 1] - 1) for i in range(1, len(eq))
            if eq[i - 1] > 0]
    n = len(rets)
    if n < 2:
        return {"total_return": total, "sharpe": 0.0, "max_dd": 0.0,
                "annualized": 0.0, "n_periods": n}
    mean = sum(rets) / n
    var = sum((r - mean) ** 2 for r in rets) / n
    std = var ** 0.5
    sharpe = mean / std * (period_days ** 0.5) if std > 0 else 0.0
    # Max DD
    peak = eq[0]
    max_dd = 0.0
    for v in eq:
        if v > peak:
            peak = v
        dd = (peak - v) / peak if peak > 0 else 0
        max_dd = max(max_dd, dd)
    annualized = (eq[-1] / eq[0]) ** (period_days / max(n, 1)) - 1 if eq[0] > 0 else 0.0
    return {
        "total_return": total,
        "sharpe": sharpe,
        "max_dd": max_dd,
        "annualized": annualized,
        "n_periods": n,
    }


class WalkForwardOptimizer:
    """Walk-forward 参数寻优器."""

    def __init__(self, strategy_class: type[Strategy],
                 param_grid: dict[str, list],
                 bars: list[Bar],
                 train_period_days: int = 504,  # 2 年
                 test_period_days: int = 126,   # 6 月
                 step_days: int = 63,           # 3 月向前
                 optimize_metric: OptimizeMetric = OptimizeMetric.SHARPE,
                 backtest_config: BacktestConfig | None = None,
                 ) -> None:
        self.strategy_class = strategy_class
        self.param_grid = param_grid
        self.bars = sorted(bars, key=lambda b: b.datetime)
        self.train_period_days = train_period_days
        self.test_period_days = test_period_days
        self.step_days = step_days
        self.optimize_metric = optimize_metric
        self.backtest_config = backtest_config or BacktestConfig()
        self.logger = logger

    def _filter_bars(self, start: datetime, end: datetime) -> list[Bar]:
        return [b for b in self.bars
                if start <= b.datetime <= end]

    def _evaluate_params(self, params: dict, bars: list[Bar]
                         ) -> dict[str, float]:
        """跑一个参数组合的 backtest, 返回指标."""
        try:
            strategy = self.strategy_class(**params)
            engine = BacktestEngine(config=self.backtest_config)
            result = engine.run(strategy, bars)
            eq = result.equity_curve["equity"].tolist()
            if not eq or len(eq) < 2:
                return {"total_return": 0.0, "sharpe": 0.0, "max_dd": 1.0,
                        "annualized": 0.0, "n_periods": 0}
            return compute_metrics(eq)
        except Exception as e:
            self.logger.debug(f"params {params} failed: {e}")
            return {"total_return": 0.0, "sharpe": -10.0, "max_dd": 1.0,
                    "annualized": -1.0, "n_periods": 0}

    def _select_best(self, results: list[tuple[dict, dict]]) -> tuple[dict, dict]:
        """从多个 (params, metrics) 中选最佳 (按 optimize_metric)."""
        if not results:
            return {}, {}
        metric_key = self.optimize_metric.value.lower()
        # Calmar 用 ratio, 越大越好
        # Sharpe/Sortino/Total_Return/Annualized 越大越好
        if self.optimize_metric == OptimizeMetric.OOS_SHARPE:
            metric_key = "sharpe"
        def _score(m: dict) -> float:
            v = m.get(metric_key, 0.0)
            if not (v == v):  # NaN
                return -1e9
            if v == float("-inf") or v == float("inf"):
                return -1e9
            # MaxDD 越小越好 (与其他方向相反)
            if metric_key == "max_dd":
                return -v
            return v
        best = max(results, key=lambda x: _score(x[1]))
        return best

    def run(self) -> WalkForwardResult:
        """执行 walk-forward 优化."""
        if not self.bars:
            return WalkForwardResult(
                strategy_name=self.strategy_class.__name__,
                param_grid=self.param_grid,
            )
        start = self.bars[0].datetime
        end = self.bars[-1].datetime
        # 计算 folds
        folds: list[FoldResult] = []
        cur_train_start = start
        fold = 0
        while True:
            train_end = cur_train_start + timedelta(days=self.train_period_days)
            test_start = train_end
            test_end = test_start + timedelta(days=self.test_period_days)
            if test_end > end:
                break
            # 准备数据
            train_bars = self._filter_bars(cur_train_start, train_end)
            test_bars = self._filter_bars(test_start, test_end)
            if len(train_bars) < 100 or len(test_bars) < 10:
                cur_train_start += timedelta(days=self.step_days)
                continue
            # 寻参
            combos = generate_param_combinations(self.param_grid)
            self.logger.info(
                f"fold {fold}: train {cur_train_start.date()}-{train_end.date()} "
                f"({len(train_bars)}), test {test_start.date()}-{test_end.date()} "
                f"({len(test_bars)}), grid {len(combos)}"
            )
            train_results = []
            for params in combos:
                metrics = self._evaluate_params(params, train_bars)
                train_results.append((params, metrics))
            best_params, is_metrics = self._select_best(train_results)
            # 在测试集上评估 (OOS)
            oos_metrics = self._evaluate_params(best_params, test_bars)
            fold_result = FoldResult(
                fold=fold,
                train_start=cur_train_start, train_end=train_end,
                test_start=test_start, test_end=test_end,
                best_params=best_params,
                in_sample_metrics=is_metrics,
                out_of_sample_metrics=oos_metrics,
            )
            folds.append(fold_result)
            self.logger.info(
                f"  fold {fold} best params: {best_params}, "
                f"IS sharpe={is_metrics['sharpe']:.2f}, "
                f"OOS sharpe={oos_metrics['sharpe']:.2f}"
            )
            cur_train_start += timedelta(days=self.step_days)
            fold += 1

        # 合并 OOS equity
        oos_equity: list[float] = []
        for f in folds:
            # 用 OOS 评估的 equity 拼接
            try:
                strategy = self.strategy_class(**f.best_params)
                engine = BacktestEngine(config=self.backtest_config)
                result = engine.run(strategy, self._filter_bars(
                    f.test_start, f.test_end))
                eq = result.equity_curve["equity"].tolist()
                if oos_equity and eq:
                    # 归一化: 当前 equity = 上一个 equity * (本段 / 段首)
                    factor = oos_equity[-1] / eq[0] if eq[0] > 0 else 1.0
                    oos_equity.extend(v * factor for v in eq[1:])
                else:
                    oos_equity.extend(eq)
            except Exception:
                pass

        # 汇总
        if folds:
            oos_sharpes = [f.out_of_sample_metrics.get("sharpe", 0.0)
                            for f in folds]
            oos_returns = [f.out_of_sample_metrics.get("total_return", 0.0)
                            for f in folds]
            oos_dds = [f.out_of_sample_metrics.get("max_dd", 0.0)
                       for f in folds]
            is_sharpes = [f.in_sample_metrics.get("sharpe", 0.0)
                          for f in folds]
            avg_oos_sharpe = sum(oos_sharpes) / len(oos_sharpes)
            avg_oos_return = sum(oos_returns) / len(oos_returns)
            worst_dd = max(oos_dds) if oos_dds else 0.0
            avg_is_sharpe = sum(is_sharpes) / len(is_sharpes)
            # OOS 累计收益
            cumulative_return = 1.0
            for r in oos_returns:
                cumulative_return *= (1 + r)
            cumulative_return -= 1
            aggregated = {
                "avg_oos_sharpe": avg_oos_sharpe,
                "avg_oos_return": avg_oos_return,
                "worst_oos_dd": worst_dd,
                "avg_is_sharpe": avg_is_sharpe,
                "oos_sharpe_degradation": avg_is_sharpe - avg_oos_sharpe,
                "cumulative_oos_return": cumulative_return,
                "n_folds": len(folds),
            }
        else:
            aggregated = {"n_folds": 0}
            avg_oos_sharpe = 0.0
            avg_is_sharpe = 0.0

        # 过拟合检测
        is_overfit, reason = detect_overfit(folds, avg_is_sharpe, avg_oos_sharpe)

        return WalkForwardResult(
            strategy_name=self.strategy_class.__name__,
            param_grid=self.param_grid,
            folds=folds,
            aggregated_metrics=aggregated,
            oos_equity_curve=oos_equity,
            oos_returns=[],
            is_overfit=is_overfit,
            overfit_reason=reason,
        )


def detect_overfit(folds: list[FoldResult], avg_is: float, avg_oos: float
                    ) -> tuple[bool, str]:
    """过拟合检测.

    经验规则:
    1. IS >> OOS (Sharpe 衰减 > 50%) -> 过拟合
    2. OOS Sharpe < 0 -> 策略失效
    3. OOS 收益方差大 -> 不稳健
    """
    if not folds:
        return False, "no folds"
    if avg_is > 0 and avg_oos > 0:
        degradation = (avg_is - avg_oos) / avg_is
        if degradation > 0.5:
            return True, f"Sharpe 衰减 {degradation*100:.0f}% (>50%), IS={avg_is:.2f}, OOS={avg_oos:.2f}"
    if avg_oos < 0.3:
        return True, f"OOS Sharpe {avg_oos:.2f} 偏低 (<0.3)"
    oos_sharpes = [f.out_of_sample_metrics.get("sharpe", 0.0)
                    for f in folds]
    if oos_sharpes:
        mean = sum(oos_sharpes) / len(oos_sharpes)
        var = sum((s - mean) ** 2 for s in oos_sharpes) / len(oos_sharpes)
        std = var ** 0.5
        if mean > 0 and std / mean > 1.0:  # 变异系数 > 1
            return True, f"OOS Sharpe 波动大 (CV={(std/mean if mean else 0):.2f})"
    return False, "OK"
