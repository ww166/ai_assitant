"""v7 Constraint 原语。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import ConstraintId


class ConstraintType(str, Enum):
    """约束类型。"""

    FUNCTIONAL = "functional"
    NON_FUNCTIONAL = "non_functional"
    PREFERENCE = "preference"
    SAFETY = "safety"


class ConstraintState(str, Enum):
    """约束生命周期状态。"""

    DECLARED = "declared"
    ACTIVE = "active"
    INACTIVE = "inactive"
    VIOLATED = "violated"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class ConstraintScope(str, Enum):
    """约束作用范围。"""

    GLOBAL = "global"
    PROJECT = "project"
    SESSION = "session"
    GOAL = "goal"
    OPERATION = "operation"
    TURN = "turn"


class Constraint(BaseModel):
    """v7 Constraint 原语(first-class 约束条件,I-12 强制传播)。"""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    id: ConstraintId

    # 类型
    type: ConstraintType = ConstraintType.NON_FUNCTIONAL
    scope: ConstraintScope = ConstraintScope.OPERATION

    # 形式化(可选)
    formal: Any | None = None

    # 自然语言
    description: str = Field(min_length=1)
    examples: list[str] = Field(default_factory=list)

    # 状态
    state: ConstraintState = ConstraintState.DECLARED
    state_history: list[dict[str, Any]] = Field(default_factory=list)

    # 元数据
    priority: float = Field(default=0.5, ge=0.0, le=1.0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    pinned: bool = False

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    last_evaluated_at: datetime | None = None
    expires_at: datetime | None = None

    # 验证
    verification_method: str = "unverified"
    acceptance_criteria: list[str] = Field(default_factory=list)  # 简化为 str

    # 违反记录
    violations: list[dict[str, Any]] = Field(default_factory=list)

    # 依赖(I-12 传播)
    depends_on: list[ConstraintId] = Field(default_factory=list)
    depended_by: list[ConstraintId] = Field(default_factory=list)


__all__ = ["Constraint", "ConstraintType", "ConstraintState", "ConstraintScope"]