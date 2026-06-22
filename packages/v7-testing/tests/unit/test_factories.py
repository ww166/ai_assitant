"""factories + assertions 测试。"""

from __future__ import annotations

import pytest

from v7_testing.assertions import (
    assert_belief_valid,
    assert_kernel_state_consistent,
    assert_valid_v7_id,
)
from v7_testing.factories import (
    make_agent_instance,
    make_constraint,
    make_goal,
    make_id,
    make_session,
)


class TestMakeId:
    """make_id 测试。"""

    def test_default_prefix(self) -> None:
        """默认 test 前缀。"""
        assert make_id().startswith("test_")

    def test_custom_prefix(self) -> None:
        """自定义前缀。"""
        assert make_id("custom").startswith("custom_")

    def test_unique(self) -> None:
        """每次生成不同 ID。"""
        ids = {make_id() for _ in range(50)}
        assert len(ids) == 50


class TestMakeGoal:
    """make_goal 测试。"""

    def test_default(self) -> None:
        """默认 Goal。"""
        g = make_goal()
        assert g["description"] == "test goal"
        assert g["priority"] == 0.5
        assert g["status"] == "pending"
        assert len(g["success_criteria"]) == 1

    def test_custom_criteria_count(self) -> None:
        """自定义成功标准数量。"""
        g = make_goal(success_criteria_count=3)
        assert len(g["success_criteria"]) == 3

    def test_id_prefix(self) -> None:
        """goal ID 以 goal_ 开头。"""
        g = make_goal()
        assert g["id"].startswith("goal_")  # type: ignore[attr-defined]


class TestMakeConstraint:
    """make_constraint 测试。"""

    def test_default(self) -> None:
        """默认 Constraint。"""
        c = make_constraint()
        assert c["description"] == "test constraint"
        assert c["type"] == "non_functional"


class TestMakeSession:
    """make_session 测试。"""

    def test_default_user(self) -> None:
        """默认 user。"""
        s = make_session()
        assert s["user"] == "test_user"

    def test_custom_user(self) -> None:
        """自定义 user。"""
        s = make_session(user="alice")
        assert s["user"] == "alice"


class TestMakeAgentInstance:
    """make_agent_instance 测试。"""

    def test_default_profile(self) -> None:
        """默认 profile。"""
        a = make_agent_instance()
        assert a["profile"] == "general-purpose"


class TestAssertions:
    """assertions 测试。"""

    def test_assert_valid_v7_id_pass(self) -> None:
        """合法 ID 通过。"""
        assert_valid_v7_id(make_id())

    def test_assert_valid_v7_id_fail(self) -> None:
        """非法 ID 报错。"""
        with pytest.raises(AssertionError):
            assert_valid_v7_id("not-an-id")

    def test_assert_belief_valid_pass(self) -> None:
        """合法 belief 通过。"""
        assert_belief_valid(
            {
                "id": make_id("belief"),
                "claim": "test",
                "confidence": 0.8,
                "source": {"kind": "user_stated"},
            }
        )

    def test_assert_belief_valid_missing_fields(self) -> None:
        """缺字段报错。"""
        with pytest.raises(AssertionError, match="missing"):
            assert_belief_valid({"id": make_id("belief"), "claim": "x"})

    def test_assert_belief_valid_bad_confidence(self) -> None:
        """confidence 越界报错。"""
        with pytest.raises(AssertionError, match="confidence"):
            assert_belief_valid(
                {
                    "id": make_id("belief"),
                    "claim": "x",
                    "confidence": 1.5,
                    "source": {"kind": "user_stated"},
                }
            )

    def test_assert_kernel_state_consistent_pass(self) -> None:
        """合法 state 通过。"""
        assert_kernel_state_consistent(
            {
                "goal": {"id": "goal_123", "status": "active"},
                "observations": [],
            }
        )

    def test_assert_kernel_state_consistent_invalid_status(self) -> None:
        """非法 status 报错。"""
        with pytest.raises(AssertionError, match="invalid goal status"):
            assert_kernel_state_consistent(
                {
                    "goal": {"id": "goal_123", "status": "running"},
                }
            )