"""v7 Belief 原语。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import BeliefId, ObservationId


class BeliefSource(BaseModel):
    """Belief 来源(溯源)。"""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["user_stated", "observed", "inferred", "external_doc", "project_file"]
    reference: str | None = None  # 文件路径 / 文档 ID / URL
    speaker: Literal["user", "agent", "system"] | None = None
    quote: str | None = None  # 原始引用
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class Belief(BaseModel):
    """v7 Belief 原语(世界模型的事实声明,带 Bayesian confidence)。"""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    id: BeliefId

    # 内容
    claim: str = Field(min_length=1, max_length=10_000)
    formal: Any | None = None  # 形式化 spec(可选)

    # 不确定性(Bayesian)
    confidence: float = Field(ge=0.0, le=1.0)
    covariance: float = Field(default=0.1, ge=0.0, le=1.0)

    # 来源
    source: BeliefSource
    provenance: Literal["user", "agent", "system"]

    # 证据
    evidence_refs: list[ObservationId] = Field(default_factory=list)
    evidence_strength: float = Field(default=0.5, ge=0.0, le=1.0)

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    last_confirmed_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    last_evaluated_at: datetime | None = None
    expires_at: datetime | None = None

    # 关系
    supersedes: list[BeliefId] = Field(default_factory=list)
    contradicted_by: list[BeliefId] = Field(default_factory=list)
    supports: list[BeliefId] = Field(default_factory=list)
    derived_from: list[BeliefId] = Field(default_factory=list)

    # 重要性
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    access_count: int = Field(default=0, ge=0)
    last_access_at: datetime | None = None

    # 保护
    pinned: bool = False

    # 向量引用
    embedded_vector_id: str | None = None

    # 衰减
    decay_rate: float = Field(default=0.01, ge=0.0, le=1.0)

    # 传播触发(I-12)
    triggers_propagation: bool = True


__all__ = ["Belief", "BeliefSource"]