"""HarnessConfig 测试。"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from v7_shared.config import HarnessConfig


class TestHarnessConfigDefaults:
    """默认配置。"""

    def test_default_values(self) -> None:
        """默认值符合预期。"""
        config = HarnessConfig()
        assert config.primary_model == "anthropic/claude-sonnet-4-6"
        assert config.persistence_backend == "sqlite"
        assert config.cost_budget_per_session_usd == 10.0
        assert config.cache_hit_rate_target == 0.9

    def test_default_iteration_budget(self) -> None:
        """默认迭代预算合理。"""
        config = HarnessConfig()
        assert config.default_iteration_budget == 50


class TestHarnessConfigValidation:
    """字段验证。"""

    def test_temperature_bounds(self) -> None:
        """temperature 必须在 [0, 2]。"""
        with pytest.raises(ValidationError):
            HarnessConfig(model_temperature=-0.1)
        with pytest.raises(ValidationError):
            HarnessConfig(model_temperature=2.5)

    def test_cost_budget_non_negative(self) -> None:
        """成本预算 ≥ 0。"""
        with pytest.raises(ValidationError):
            HarnessConfig(cost_budget_per_session_usd=-1.0)

    def test_cache_hit_rate_range(self) -> None:
        """cache_hit_rate ∈ [0, 1]。"""
        with pytest.raises(ValidationError):
            HarnessConfig(cache_hit_rate_target=1.5)

    def test_persistence_backend_literal(self) -> None:
        """persistence_backend 必须是 enum 字面值。"""
        with pytest.raises(ValidationError):
            HarnessConfig(persistence_backend="mongodb")  # type: ignore[arg-type]


class TestHarnessConfigEnvLoading:
    """环境变量加载。"""

    def test_env_var_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """V7_ 前缀环境变量覆盖默认值。"""
        monkeypatch.setenv("V7_PRIMARY_MODEL", "openai/gpt-4o")
        monkeypatch.setenv("V7_COST_BUDGET_PER_SESSION_USD", "100.0")

        config = HarnessConfig()
        assert config.primary_model == "openai/gpt-4o"
        assert config.cost_budget_per_session_usd == 100.0

    def test_env_var_lowercase(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """case_sensitive=False,小写也可。"""
        monkeypatch.setenv("v7_primary_model", "custom/model")
        config = HarnessConfig()
        assert config.primary_model == "custom/model"


class TestHarnessConfigEnabledChannels:
    """enabled_channels 列表字段。"""

    def test_default_channels(self) -> None:
        """默认启用 cli + http。"""
        config = HarnessConfig()
        assert "cli" in config.enabled_channels
        assert "http" in config.enabled_channels

    def test_custom_channels(self) -> None:
        """可自定义通道列表。"""
        config = HarnessConfig(
            enabled_channels=["cli", "http", "slack", "telegram"],
        )
        assert len(config.enabled_channels) == 4
        assert "slack" in config.enabled_channels


class TestHarnessConfigSupervisorChecks:
    """supervisor_checks 默认值。"""

    def test_default_checks(self) -> None:
        """默认 5 类 Check 全部启用。"""
        config = HarnessConfig()
        expected = {"invariant", "cost", "progress", "quality", "safety"}
        assert set(config.supervisor_checks) == expected

    def test_custom_checks(self) -> None:
        """可自定义 Check 子集。"""
        config = HarnessConfig(supervisor_checks=["invariant", "cost"])
        assert config.supervisor_checks == ["invariant", "cost"]