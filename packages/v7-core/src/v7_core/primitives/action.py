"""v7 Action 原语。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import ActionId, GoalId


class ActionType(str, Enum):
    """Action 类型。"""

    TOOL_CALL = "tool_call"
    ASK_USER = "ask_user"
    SUBGOAL = "subgoal"
    OBSERVE_ONLY = "observe_only"


class RiskLevel(str, Enum):
    """Action 风险等级。"""

    READ = "read"
    LOCAL_WRITE = "local_write"
    REMOTE_WRITE = "remote_write"
    IRREVERSIBLE = "irreversible"


class ActionStatus(str, Enum):
    """Action 状态。"""

    PENDING = "pending"
    AWAITING_PERMISSION = "awaiting_permission"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    DENIED = "denied"
    CANCELLED = "cancelled"


class Action(BaseModel):
    """v7 Action 原语(单步执行动作)。"""

    model_config = ConfigDict(extra="forbid")

    id: ActionId
    plan_step_id: str
    goal_id: GoalId

    # 类型
    type: ActionType
    specification: dict[str, Any] = Field(default_factory=dict)

    # 风险
    risk_level: RiskLevel = RiskLevel.READ
    risk_assessment: dict[str, Any] | None = None

    # 依赖
    depends_on: list[ActionId] = Field(default_factory=list)

    # 状态
    status: ActionStatus = ActionStatus.PENDING

    # 时间
    started_at: datetime | None = None
    finished_at: datetime | None = None

    # 重试
    retry_count: int = Field(default=0, ge=0)
    max_retries: int = Field(default=3, ge=0)

    # 成本
    cost_usd: float | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None

    # 可观测
    span_id: str | None = None


__all__ = ["Action", "ActionType", "RiskLevel", "ActionStatus"]