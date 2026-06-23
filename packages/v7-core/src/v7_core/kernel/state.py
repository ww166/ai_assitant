"""v7 KernelState — 主循环的 aggregate root。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_core.primitives import (
    Action,
    Belief,
    Constraint,
    Goal,
    Observation,
)


class KernelState(BaseModel):
    """v7 KernelState(单一 source of truth)。

    主循环每步修改此对象,然后原子提交 checkpoint(I-3)。
    """

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    # 当前 Goal + Plan
    goal: Goal
    plan_id: str | None = None

    # Action 队列与历史
    pending_actions: list[Action] = Field(default_factory=list)
    completed_actions: list[Action] = Field(default_factory=list)

    # Observation 历史
    observations: list[Observation] = Field(default_factory=list)

    # Beliefs
    beliefs: list[Belief] = Field(default_factory=list)

    # Constraints(active only)
    active_constraints: list[Constraint] = Field(default_factory=list)

    # Supervisor 历史
    supervisor_observations: list[dict[str, Any]] = Field(default_factory=list)

    # 资源使用
    cost_so_far_usd: float = Field(default=0.0, ge=0.0)
    tokens_used: int = Field(default=0, ge=0)
    iterations_used: int = Field(default=0, ge=0)

    # Checkpoints(I-3)
    last_checkpoint_id: str | None = None

    # 状态
    status: str = "running"  # running | completed | failed | abandoned
    error: Any | None = None  # V7Error 子类(运行时对象,非序列化)

    # 时间
    started_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    updated_at: datetime = Field(default_factory=lambda: datetime.utcnow())


__all__ = ["KernelState"]