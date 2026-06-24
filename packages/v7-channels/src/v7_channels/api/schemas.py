"""v7 API Pydantic schemas(请求/响应模型)。

字段名与 ``v7_shared.terminology.ApiField`` 完全一致,确保 wire format
与前端 TS 类型一一对应。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.terminology import (
    ApiField,
    GoalStatus,
    HookEventId,
    HookTypeId,
    InvariantId,
    KernelPhase,
    MemoryLayerId,
    MultiAgentProtocolId,
    Role,
    SSEEventType,
)


# ---------------------------------------------------------------------------
# 通用包装
# ---------------------------------------------------------------------------

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一 API 响应包装。"""

    model_config = ConfigDict(extra="forbid")

    ok: bool = True
    data: T | None = None
    error: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应。"""

    model_config = ConfigDict(extra="forbid")

    items: list[T]
    total: int
    limit: int
    offset: int
    has_more: bool


# ---------------------------------------------------------------------------
# Goal
# ---------------------------------------------------------------------------

class GoalSubmitRequest(BaseModel):
    """POST /v1/goal — 提交新 Goal。"""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1, max_length=10_000)
    success_criteria: list[str] = Field(default_factory=list)
    cost_budget_usd: float | None = Field(default=None, ge=0.0)
    priority: float = Field(default=0.5, ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list)


class GoalResponse(BaseModel):
    """Goal 详情。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    description: str
    status: GoalStatus
    priority: float
    cost_budget_usd: float | None
    cost_used_usd: float = 0.0
    tags: list[str]
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    created_by: str
    current_phase: str | None = None  # KernelPhase name (or "pending")
    observation_count: int = 0


class GoalEventResponse(BaseModel):
    """SSE 事件 payload。"""

    model_config = ConfigDict(extra="forbid")

    type: SSEEventType
    timestamp: datetime
    sequence: int
    goal_id: str | None
    payload: dict[str, Any]


# ---------------------------------------------------------------------------
# Belief
# ---------------------------------------------------------------------------

class BeliefResponse(BaseModel):
    """Belief 详情。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    claim: str
    confidence: float
    source_kind: str
    created_at: datetime
    last_confirmed_at: datetime
    contradicted_by: list[str]


class BeliefOverrideRequest(BaseModel):
    """POST /v1/belief/{id}/override — 强制 set confidence(高级用户)。"""

    model_config = ConfigDict(extra="forbid")

    confidence: float = Field(ge=0.001, le=0.999)
    reason: str = Field(min_length=1, max_length=1000)


# ---------------------------------------------------------------------------
# Constraint
# ---------------------------------------------------------------------------

class ConstraintResponse(BaseModel):
    """Constraint 节点。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    predicate: str
    scope: str
    state: str


class ConstraintEdgeResponse(BaseModel):
    """Constraint 图边。"""

    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    relation: str


class ConstraintGraphResponse(BaseModel):
    """GET /v1/constraint/graph — 整张图。"""

    model_config = ConfigDict(extra="forbid")

    nodes: list[ConstraintResponse]
    edges: list[ConstraintEdgeResponse]


# ---------------------------------------------------------------------------
# Memory
# ---------------------------------------------------------------------------

class MemoryItemResponse(BaseModel):
    """Memory item。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    layer: str
    content: str
    summary: str
    importance: float
    created_at: datetime
    tags: list[str]


class MemoryAddRequest(BaseModel):
    """POST /v1/memory/{layer} — 添加记忆。"""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list)
    ttl_hours: int | None = Field(default=None, ge=1)


# ---------------------------------------------------------------------------
# Hook
# ---------------------------------------------------------------------------

class HookEventInfo(BaseModel):
    """Hook 事件元信息。"""

    model_config = ConfigDict(extra="forbid")

    id: HookEventId
    name: str
    category: str


class HookSubscribeRequest(BaseModel):
    """POST /v1/hook/subscribe — 订阅。"""

    model_config = ConfigDict(extra="forbid")

    event: HookEventId
    matcher: str = "*"
    type: HookTypeId
    command: str | None = None
    url: str | None = None
    code: str | None = None
    prompt: str | None = None
    webhook_url: str | None = None
    agent_id: str | None = None
    timeout_seconds: int = 30


class HookResponse(BaseModel):
    """Hook 订阅详情。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    event: str
    matcher: str
    type: HookTypeId
    enabled: bool = True
    fire_count: int = 0
    last_fired_at: datetime | None


# ---------------------------------------------------------------------------
# Skill
# ---------------------------------------------------------------------------

class SkillResponse(BaseModel):
    """Skill 详情。"""

    model_config = ConfigDict(extra="forbid")

    name: str
    description: str
    version: str
    when_to_use: list[str]
    tags: list[str]
    dependencies: list[str]


class SkillRegisterRequest(BaseModel):
    """POST /v1/skill — 注册新 skill。"""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    instructions: str = Field(min_length=1)
    when_to_use: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Multi-Agent
# ---------------------------------------------------------------------------

class MultiAgentProtocolInfo(BaseModel):
    """协议元信息。"""

    model_config = ConfigDict(extra="forbid")

    id: MultiAgentProtocolId
    name: str
    implemented: bool


# ---------------------------------------------------------------------------
# Cost
# ---------------------------------------------------------------------------

class CostResponse(BaseModel):
    """实时成本。"""

    model_config = ConfigDict(extra="forbid")

    today_usd: float
    budget_usd: float
    consumed_percent: float
    by_model: dict[str, float]


class CostRecordRequest(BaseModel):
    """POST /v1/cost — 记录成本(由 LLM 调用方调用)。"""

    model_config = ConfigDict(extra="forbid")

    model: str = Field(min_length=1)
    usd: float = Field(ge=0.0)


# ---------------------------------------------------------------------------
# Safety
# ---------------------------------------------------------------------------

class SafetyCheckRequest(BaseModel):
    """POST /v1/safety/check — 检查内容。"""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)


class SafetyCheckResponse(BaseModel):
    """Safety 检查结果。"""

    model_config = ConfigDict(extra="forbid")

    pii_detected: bool
    pii_patterns: list[str] = Field(default_factory=list)
    injection_detected: bool
    injection_patterns: list[str] = Field(default_factory=list)
    decision: str  # allow | redact | block


# ---------------------------------------------------------------------------
# SLI / SLO
# ---------------------------------------------------------------------------

class SLOSummaryResponse(BaseModel):
    """SLO 摘要。"""

    model_config = ConfigDict(extra="forbid")

    availability_30d_ratio: float
    error_budget_consumed_percent: float
    burn_rate_1h: float
    burn_rate_6h: float
    burn_rate_24h: float
    burn_rate_3d: float
    deadlock_free_1h: float
    cache_hit_rate: float
    cost_today_usd: float
    cost_budget_consumed_percent: float
    p99_latency_seconds: float


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    """POST /v1/auth/login — 登录(开发模式:明文用户名 + role 切换)。"""

    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1)
    role: Role = Role.VIEWER


class UserInfo(BaseModel):
    """当前用户信息。"""

    model_config = ConfigDict(extra="forbid")

    user_id: str
    role: Role
    permissions: list[str]


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    """GET /health/ready。"""

    model_config = ConfigDict(extra="forbid")

    status: str
    checks: dict[str, bool]
    snapshot: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Terminology
# ---------------------------------------------------------------------------

class TerminologyResponse(BaseModel):
    """GET /v1/terminology — 返回统一术语表(前端用于初始化)。"""

    model_config = ConfigDict(extra="forbid")

    domains: list[dict[str, str]]
    invariants: list[dict[str, str]]
    hook_events: list[dict[str, str]]
    hook_types: list[str]
    multiagent_protocols: list[dict[str, str]]
    memory_layers: list[dict[str, Any]]
    constraint_edges: list[dict[str, str]]
    roles: list[str]
    kernel_phases: list[dict[str, Any]]
    sse_events: list[str]


# ---------------------------------------------------------------------------
# (Task schemas 移除 — 一句话视频生成功能已回撤)
# ---------------------------------------------------------------------------


__all__ = [
    "ApiResponse",
    "PaginatedResponse",
    "GoalSubmitRequest",
    "GoalResponse",
    "GoalEventResponse",
    "BeliefResponse",
    "BeliefOverrideRequest",
    "ConstraintResponse",
    "ConstraintEdgeResponse",
    "ConstraintGraphResponse",
    "MemoryItemResponse",
    "MemoryAddRequest",
    "HookEventInfo",
    "HookSubscribeRequest",
    "HookResponse",
    "SkillResponse",
    "SkillRegisterRequest",
    "MultiAgentProtocolInfo",
    "CostResponse",
    "CostRecordRequest",
    "SafetyCheckRequest",
    "SafetyCheckResponse",
    "SLOSummaryResponse",
    "LoginRequest",
    "UserInfo",
    "HealthResponse",
    "TerminologyResponse",
]
