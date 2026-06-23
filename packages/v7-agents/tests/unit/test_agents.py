"""v7-agents 测试(Profile + Workflow + Prompt)。"""

from __future__ import annotations

from pathlib import Path

import pytest

from v7_agents.profile import (
    AgentProfile,
    CODE_REVIEWER,
    DEBUGGER,
    EXPLORE,
    GENERAL_PURPOSE,
    PLAN,
    SECURITY_AUDITOR,
)
from v7_agents.workflow import Workflow, WorkflowType


class TestAgentProfile:
    def test_minimal_profile(self) -> None:
        p = AgentProfile(name="test")
        assert p.model == "anthropic/claude-sonnet-4-6"
        assert p.temperature == 0.0

    def test_builtin_general_purpose(self) -> None:
        assert GENERAL_PURPOSE.name == "general-purpose"
        assert "Read" in GENERAL_PURPOSE.tools

    def test_all_5_builtin_profiles(self) -> None:
        """5 个内置 profile 全部存在。"""
        assert GENERAL_PURPOSE.name
        assert EXPLORE.name
        assert PLAN.name
        assert CODE_REVIEWER.name
        assert DEBUGGER.name
        assert SECURITY_AUDITOR.name

    def test_temperature_bounds(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            AgentProfile(name="x", temperature=-0.1)
        with pytest.raises(ValidationError):
            AgentProfile(name="x", temperature=2.5)

    def test_yaml_round_trip(self, tmp_path: Path) -> None:
        """YAML 序列化/反序列化。"""
        path = tmp_path / "profile.yaml"
        original = AgentProfile(
            name="yaml_test",
            description="x",
            tools=["Read", "Write"],
            temperature=0.5,
        )
        original.to_yaml(path)
        loaded = AgentProfile.from_yaml(path)
        assert loaded.name == "yaml_test"
        assert loaded.tools == ["Read", "Write"]


class TestWorkflow:
    def test_5_workflow_types(self) -> None:
        """5 种 Workflow 范式。"""
        types = list(WorkflowType)
        assert len(types) == 5
        assert WorkflowType.PROMPT_CHAIN in types
        assert WorkflowType.ROUTING in types
        assert WorkflowType.PARALLEL in types
        assert WorkflowType.ORCHESTRATOR_WORKERS in types
        assert WorkflowType.EVALUATOR_OPTIMIZER in types

    def test_workflow_creation(self) -> None:
        w = Workflow(name="chain", type=WorkflowType.PROMPT_CHAIN)
        assert w.max_iterations == 10