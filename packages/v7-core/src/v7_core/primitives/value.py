"""v7 Value 原语(Critic 评估结果)。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import ValueId


class ValueRecommendation(str, Enum):
    """Value 评估后的推荐动作。"""

    CONTINUE = "continue"
    REPLAN = "replan"
    ABORT = "abort"
    ROLLBACK = "rollback"


class Value(BaseModel):
    """v7 Value 原语(Critic 对当前状态的评估)。"""

    model_config = ConfigDict(extra="forbid")

    id: ValueId

    # 评估
    metric: str  # 如 "progress", "alignment", "cost_efficiency"
    score: float = Field(ge=-1.0, le=1.0)  # -1 ~ 1(0 = 中性)
    confidence: float = Field(ge=0.0, le=1.0)

    # 推荐
    recommendation: ValueRecommendation = ValueRecommendation.CONTINUE
    rationale: str = ""

    # 引用
    evidence_refs: list[str] = Field(default_factory=list)

    # 时间
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())

    # 附加数据
    metadata: dict[str, Any] = Field(default_factory=dict)


__all__ = ["Value", "ValueRecommendation"]