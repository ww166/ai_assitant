"""Monte Carlo 模拟测试."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quant_fund.sim.monte_carlo import (
    MonteCarloResult, monte_carlo_paths, monte_carlo_validate,
    strategy_robustness_check, summarize_paths,
)


class TestMonteCarloPaths:
    def test_bootstrap(self) -> None:
        np.random.seed(42)
        rets = pd.Series(np.random.randn(252) * 0.01 + 0.001)
        paths, stats = monte_carlo_paths(rets, n_sims=100, n_periods=50,
                                          seed=42, method="bootstrap")
        assert paths.shape == (100, 50)
        assert "mean" in stats

    def test_parametric(self) -> None:
        np.random.seed(42)
        rets = pd.Series(np.random.randn(252) * 0.01)
        paths, _ = monte_carlo_paths(rets, n_sims=50, n_periods=30,
                                       method="parametric", seed=42)
        assert paths.shape == (50, 30)

    def test_block(self) -> None:
        np.random.seed(42)
        rets = pd.Series(np.random.randn(252) * 0.01)
        paths, _ = monte_carlo_paths(rets, n_sims=50, n_periods=30,
                                       method="block", seed=42)
        assert paths.shape == (50, 30)

    def test_unknown_method(self) -> None:
        rets = pd.Series(np.random.randn(100))
        with pytest.raises(ValueError, match="unknown method"):
            monte_carlo_paths(rets, method="invalid")

    def test_insufficient_returns(self) -> None:
        rets = pd.Series([0.01, 0.02])
        with pytest.raises(ValueError, match="insufficient"):
            monte_carlo_paths(rets)


class TestSummarizePaths:
    def test_basic(self) -> None:
        np.random.seed(42)
        paths = np.random.randn(100, 50) * 0.01 + 0.005
        result = summarize_paths(paths)
        assert isinstance(result, MonteCarloResult)
        assert result.n_sims == 100
        assert result.n_periods == 50
        assert result.mean_final_return > 0
        assert result.prob_positive > 0.5

    def test_negative_returns(self) -> None:
        np.random.seed(42)
        paths = np.random.randn(100, 50) * 0.01 - 0.005
        result = summarize_paths(paths)
        assert result.mean_final_return < 0

    def test_drawdown_probability(self) -> None:
        np.random.seed(42)
        paths = np.random.randn(100, 60) * 0.05
        result = summarize_paths(paths)
        assert result.mean_max_dd < 0


class TestMonteCarloValidate:
    def test_one_shot(self) -> None:
        np.random.seed(42)
        rets = pd.Series(np.random.randn(252) * 0.01 + 0.001)
        result = monte_carlo_validate(rets, n_sims=100, n_periods=60)
        assert result.n_sims == 100
        assert result.n_periods == 60


class TestRobustnessCheck:
    def test_pass_good_strategy(self) -> None:
        np.random.seed(42)
        paths = np.random.randn(200, 100) * 0.005 + 0.003
        result = summarize_paths(paths)
        checks = strategy_robustness_check(result)
        assert checks["pass_overall"] is True

    def test_fail_bad_strategy(self) -> None:
        np.random.seed(42)
        paths = np.random.randn(100, 60) * 0.02 - 0.005
        result = summarize_paths(paths)
        checks = strategy_robustness_check(result)
        assert checks["pass_overall"] is False
        assert checks["mean_positive"] == "FAIL"

    def test_high_drawdown_fails(self) -> None:
        np.random.seed(42)
        paths = np.random.randn(100, 60) * 0.10
        result = summarize_paths(paths)
        checks = strategy_robustness_check(result)
        assert checks["dd_20_prob"] == "FAIL"
