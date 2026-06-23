"""v7 Plan 原语(DAG)。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import GoalId


class PlanStepStatus(str, Enum):
    """Plan 步骤状态。"""

    PENDING = "pending"
    AWAITING_DEPENDENCY = "awaiting_dependency"
    READY = "ready"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PlanStep(BaseModel):
    """Plan 步骤(节点)。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    plan_id: str
    name: str = Field(min_length=1)
    description: str = ""

    type: str = "agent"  # workflow | agent | hybrid

    # DAG 依赖
    depends_on: list[str] = Field(default_factory=list)

    # 估算
    estimated_duration_seconds: float = Field(default=60.0, ge=0.0)
    estimated_cost_usd: float = Field(default=0.1, ge=0.0)

    # 资源
    required_resources: list[str] = Field(default_factory=list)
    required_capabilities: list[str] = Field(default_factory=list)

    # 执行
    executor_profile: str | None = None
    workflow_id: str | None = None

    # 状态
    status: PlanStepStatus = PlanStepStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None

    # 失败处理
    on_failure: str = "retry"  # retry | replan | skip | abort
    max_retries: int = Field(default=3, ge=0)

    # 验证
    success_criteria: list[str] = Field(default_factory=list)  # 描述列表(简化为 str)

    def is_ready(self, completed_step_ids: set[str]) -> bool:
        """判断步骤是否 ready(所有依赖已完成)。"""
        return all(dep in completed_step_ids for dep in self.depends_on)


class Plan(BaseModel):
    """v7 Plan 原语(完整的步骤 DAG)。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    goal_id: GoalId
    steps: list[PlanStep]

    # 内容
    description: str
    rationale: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)

    # 估算
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    estimated_duration_seconds: float = Field(default=0.0, ge=0.0)
    critical_path: list[str] = Field(default_factory=list)  # step ids

    # 分解策略
    decomposition_strategy: str = "hybrid"  # htn | dag | linear | llm_free | hybrid

    # 状态
    status: str = "drafted"  # drafted | approved | executing | completed | replanning | failed

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    approved_at: datetime | None = None
    completed_at: datetime | None = None

    # 元数据
    created_by: str = "planner"
    pinned: bool = False

    def ready_steps(self) -> list[PlanStep]:
        """返回所有当前 ready 的步骤。"""
        completed = {s.id for s in self.steps if s.status == PlanStepStatus.COMPLETED}
        return [
            s for s in self.steps
            if s.status in (PlanStepStatus.PENDING, PlanStepStatus.AWAITING_DEPENDENCY)
            and s.is_ready(completed)
        ]


__all__ = ["Plan", "PlanStep", "PlanStepStatus"]