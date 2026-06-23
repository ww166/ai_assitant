"""v7 Observation 原语。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import ActionId, BeliefId, ConstraintId, ObservationId


class Observation(BaseModel):
    """v7 Observation 原语(Action 的结果,严格 I-2 不变量要求每 Action 必有 Observation)。"""

    model_config = ConfigDict(extra="forbid")

    id: ObservationId
    action_id: ActionId
    plan_step_id: str

    # 内容
    raw: str | dict[str, Any] | bytes = ""
    interpretation: str = ""

    # 元数据
    matched_expectation: bool = True
    discrepancy: str | None = None

    # 副作用
    side_effects: list[dict[str, Any]] = Field(default_factory=list)

    # 时间
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())

    # 大对象引用
    persisted_attachments: list[str] = Field(default_factory=list)

    # 信念更新(I-12 触发)
    belief_updates: list[BeliefId] = Field(default_factory=list)

    # 约束影响(I-12)
    affected_constraints: list[ConstraintId] = Field(default_factory=list)

    # 可信度
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source_reliability: str = "high"  # high | medium | low

    # 可观测
    span_id: str | None = None


__all__ = ["Observation"]