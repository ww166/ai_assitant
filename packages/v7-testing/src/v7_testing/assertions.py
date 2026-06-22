"""v7 testing 自定义断言。"""

from __future__ import annotations

from typing import Any

from v7_shared.validation import V7_ID_RE, is_valid_v7_id


def assert_valid_v7_id(value: str) -> None:
    """断言字符串是合法 v7 ID。"""
    assert isinstance(value, str), f"expected str, got {type(value).__name__}"
    assert is_valid_v7_id(value), f"invalid v7 ID: {value!r}"


def assert_belief_valid(belief: dict[str, Any]) -> None:
    """断言字典是合法 Belief(简化字段集合)。"""
    required = {"id", "claim", "confidence", "source"}
    missing = required - set(belief.keys())
    assert not missing, f"belief missing fields: {missing}"

    assert 0.0 <= belief["confidence"] <= 1.0, f"confidence out of range: {belief['confidence']}"
    assert isinstance(belief["claim"], str) and belief["claim"], "claim must be non-empty str"
    assert_valid_v7_id(str(belief["id"]))


def assert_kernel_state_consistent(state: dict[str, Any]) -> None:
    """断言字典是合法 KernelState(简化字段集合)。"""
    required = {"goal"}
    missing = required - set(state.keys())
    assert not missing, f"kernel state missing fields: {missing}"

    goal = state["goal"]
    assert "id" in goal, "goal missing id"
    assert "status" in goal, "goal missing status"
    assert goal["status"] in {"pending", "active", "achieved", "failed", "abandoned"}, (
        f"invalid goal status: {goal['status']}"
    )


__all__ = [
    "assert_valid_v7_id",
    "assert_belief_valid",
    "assert_kernel_state_consistent",
    "V7_ID_RE",
]