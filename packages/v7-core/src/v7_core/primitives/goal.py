"""v7 Goal 原语。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import GoalId, RequestId


class GoalStatus(str, Enum):
    """Goal 生命周期状态。"""

    PENDING = "pending"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"


class Criterion(BaseModel):
    """成功标准(必须可机器验证)。"""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1, max_length=10_000)
    threshold: float = Field(default=1.0, ge=0.0, le=1.0)
    # 注:实际 verification callable 通过额外方法注入(非序列化字段)


class Goal(BaseModel):
    """v7 Goal 原语。

    表示 Agent 需要完成的任务目标。
    """

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    id: GoalId
    description: str = Field(min_length=1, max_length=10_000)
    success_criteria: list[Criterion] = Field(min_length=1)

    # 范围
    scope: str = Field(default="operation")
    paradigm: str = Field(default="agent")  # workflow | agent | hybrid

    # 优先级 + 预算
    priority: float = Field(default=0.5, ge=0.0, le=1.0)
    cost_budget_usd: float | None = Field(default=None, ge=0.0)
    iteration_budget: int | None = Field(default=None, ge=1)
    wall_clock_budget_seconds: int | None = Field(default=None, ge=1)
    token_budget: int | None = Field(default=None, ge=1)

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    deadline: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    # 关联
    parent_goal_id: GoalId | None = None
    root_request_id: RequestId | None = None
    constraint_refs: list[Any] = Field(default_factory=list)  # ConstraintId but avoiding circular
    contract_refs: list[Any] = Field(default_factory=list)

    # 状态
    status: GoalStatus = GoalStatus.PENDING

    # 元数据
    created_by: str = "user"
    tags: list[str] = Field(default_factory=list)
    pinned: bool = False

    def is_budget_exhausted(self, used_cost: float, used_iterations: int) -> bool:
        """检查预算是否耗尽。"""
        if self.cost_budget_usd is not None and used_cost >= self.cost_budget_usd:
            return True
        if self.iteration_budget is not None and used_iterations >= self.iteration_budget:
            return True
        return False


__all__ = ["Goal", "GoalStatus", "Criterion"]