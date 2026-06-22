"""v7 testing factories(测试数据生成器)。"""

from __future__ import annotations

from v7_shared.ids import (
    AgentInstanceId,
    ConstraintId,
    GoalId,
    SessionId,
    generate_id,
)


def make_id(prefix: str = "test") -> str:
    """生成测试 ID。"""
    return generate_id(prefix)


def make_goal(
    *,
    description: str = "test goal",
    priority: float = 0.5,
    success_criteria_count: int = 1,
    goal_id: GoalId | None = None,
) -> dict[str, object]:
    """生成测试 Goal 数据字典。

    注意:实际 Goal BaseModel 在 v7-core,这里是通用 dict 工厂。
    """
    return {
        "id": goal_id if goal_id is not None else GoalId(generate_id("goal")),
        "description": description,
        "priority": priority,
        "success_criteria": [
            {"description": f"criterion {i}"} for i in range(success_criteria_count)
        ],
        "status": "pending",
    }


def make_constraint(
    *,
    description: str = "test constraint",
    kind: str = "non_functional",
    constraint_id: ConstraintId | None = None,
) -> dict[str, object]:
    """生成测试 Constraint 数据字典。"""
    return {
        "id": constraint_id if constraint_id is not None else ConstraintId(generate_id("constraint")),
        "description": description,
        "type": kind,
        "state": "active",
    }


def make_session(
    *,
    user: str = "test_user",
    session_id: SessionId | None = None,
) -> dict[str, object]:
    """生成测试 Session 数据字典。"""
    return {
        "id": session_id if session_id is not None else SessionId(generate_id("session")),
        "user": user,
        "started_at": "2026-06-23T10:00:00Z",
        "status": "active",
    }


def make_agent_instance(
    *,
    profile: str = "general-purpose",
    agent_id: AgentInstanceId | None = None,
) -> dict[str, object]:
    """生成测试 AgentInstance 数据字典。"""
    return {
        "id": agent_id if agent_id is not None else AgentInstanceId(generate_id("agent")),
        "profile": profile,
        "status": "running",
    }


__all__ = [
    "make_id",
    "make_goal",
    "make_constraint",
    "make_session",
    "make_agent_instance",
]