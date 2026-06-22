"""v7 完整错误目录(50+ 个 V7Error 子类)。

按类别分组:
- Goal / Task(7)
- Budget(4)
- Invariant + I-1~I-12(13)
- Cache(2)
- LLM(5)
- Resource(3)
- Permission(2)
- Schema(1)
- Multi-Agent(4)
- Supervisor(2)
- Safety(2)
- Tool(4)
- Channel(3)
- 其他(8)
"""

from __future__ import annotations

from v7_shared.errors import V7Error


# ---------------------------------------------------------------------------
# Goal / Task(7)
# ---------------------------------------------------------------------------

class GoalNotFoundError(V7Error):
    code = "GOAL_NOT_FOUND"


class GoalAbandonedError(V7Error):
    code = "GOAL_ABANDONED"


class TaskInvalidError(V7Error):
    code = "TASK_INVALID"


class TaskDeadlockError(V7Error):
    code = "TASK_DEADLOCK"
    severity = "critical"


class TaskTimeoutError(V7Error):
    code = "TASK_TIMEOUT"


class PlanInvalidError(V7Error):
    code = "PLAN_INVALID"


class PlanReplanningExhaustedError(V7Error):
    code = "PLAN_REPLANNING_EXHAUSTED"


# ---------------------------------------------------------------------------
# Budget(4)
# ---------------------------------------------------------------------------

class IterationBudgetExhaustedError(V7Error):
    code = "BUDGET_ITERATION_EXHAUSTED"


class TokenBudgetExhaustedError(V7Error):
    code = "BUDGET_TOKEN_EXHAUSTED"


class CostBudgetExhaustedError(V7Error):
    code = "BUDGET_COST_EXHAUSTED"
    severity = "critical"


class WallClockBudgetExhaustedError(V7Error):
    code = "BUDGET_WALL_CLOCK"


# ---------------------------------------------------------------------------
# Invariant + I-1 ~ I-12(13)
# ---------------------------------------------------------------------------

class InvariantViolationError(V7Error):
    """任何不变量违反的基类(I-1 ~ I-12)。"""
    code = "INVARIANT_VIOLATION"
    severity = "critical"


class I1TextOnlyViolationError(InvariantViolationError):
    code = "I1_TEXT_ONLY_VIOLATION"


class I2ObservationMissingError(InvariantViolationError):
    code = "I2_OBSERVATION_MISSING"


class I3ReplayabilityViolationError(InvariantViolationError):
    code = "I3_REPLAYABILITY_VIOLATION"


class CacheInvariantViolation(InvariantViolationError):
    """I-4 Cache Sacred 违反。"""
    code = "I4_CACHE_VIOLATION"


class I5AdapterViolationError(InvariantViolationError):
    code = "I5_ADAPTER_VIOLATION"


class I6OTelViolationError(InvariantViolationError):
    code = "I6_OTEL_VIOLATION"


class I7StructuredErrorViolation(InvariantViolationError):
    code = "I7_STRUCTURED_ERROR_VIOLATION"


class RequirementInconsistencyError(InvariantViolationError):
    """I-8 Requirement Consistency 违反。"""
    code = "I8_REQUIREMENT_INCONSISTENCY"


class TaskLivenessViolationError(InvariantViolationError):
    """I-9 Task Liveness 违反(任务卡死)。"""
    code = "I9_TASK_LIVENESS_VIOLATION"


class DeadlockDetectedError(InvariantViolationError):
    """I-10 Deadlock-free 违反。"""
    code = "I10_DEADLOCK_DETECTED"


class RaceConditionError(InvariantViolationError):
    """I-11 Race-safe 违反。"""
    code = "I11_RACE_CONDITION"


class ConstraintPropagationMissingError(InvariantViolationError):
    """I-12 Constraint Propagation 违反(belief 更新未触发 constraint 重评)。"""
    code = "I12_CONSTRAINT_PROPAGATION_MISSING"


# ---------------------------------------------------------------------------
# Cache(2)
# ---------------------------------------------------------------------------

class CacheMissUnexpectedError(V7Error):
    """预期命中的 cache 未命中。"""
    code = "CACHE_MISS_UNEXPECTED"


class CacheHashMismatchError(V7Error):
    """缓存内容 hash 不一致(可能被篡改)。"""
    code = "CACHE_HASH_MISMATCH"
    severity = "critical"


# ---------------------------------------------------------------------------
# LLM(5)
# ---------------------------------------------------------------------------

class LLMError(V7Error):
    """LLM 调用错误基类。"""
    code = "LLM_ERROR"


class LLMRateLimitError(LLMError):
    code = "LLM_RATE_LIMIT"
    retryable = True


class LLMContextOverflowError(LLMError):
    code = "LLM_CONTEXT_OVERFLOW"


class LLMAuthFailedError(LLMError):
    code = "LLM_AUTH_FAILED"


class LLMModelDownError(LLMError):
    code = "LLM_MODEL_DOWN"
    retryable = True


class LLMRefusalError(LLMError):
    """LLM 主动拒绝(可能因 Safety)。"""
    code = "LLM_REFUSAL"


# ---------------------------------------------------------------------------
# Resource(3)
# ---------------------------------------------------------------------------

class ResourceNotFoundError(V7Error):
    code = "RESOURCE_NOT_FOUND"


class ResourceLockedError(V7Error):
    code = "RESOURCE_LOCKED"
    retryable = True


class ResourceExhaustedError(V7Error):
    code = "RESOURCE_EXHAUSTED"


# ---------------------------------------------------------------------------
# Permission(2)
# ---------------------------------------------------------------------------

class PermissionDeniedError(V7Error):
    code = "PERMISSION_DENIED"


class PermissionRequiredError(V7Error):
    code = "PERMISSION_REQUIRED"


# ---------------------------------------------------------------------------
# Schema(1)
# ---------------------------------------------------------------------------

class SchemaInvalidError(V7Error):
    code = "SCHEMA_INVALID"


# ---------------------------------------------------------------------------
# Multi-Agent(4)
# ---------------------------------------------------------------------------

class CNPNoBidsError(V7Error):
    """Contract Net Protocol 无投标。"""
    code = "CNP_NO_BIDS"


class CNPTimeoutError(V7Error):
    code = "CNP_TIMEOUT"


class ConsensusFailedError(V7Error):
    code = "CONSENSUS_FAILED"


class AuctionInvalidBidError(V7Error):
    code = "AUCTION_INVALID_BID"


# ---------------------------------------------------------------------------
# Supervisor(2)
# ---------------------------------------------------------------------------

class SupervisorViolationError(V7Error):
    code = "SUPERVISOR_VIOLATION"


class SupervisorInterventionTimeoutError(V7Error):
    code = "SUPERVISOR_INTERVENTION_TIMEOUT"


# ---------------------------------------------------------------------------
# Safety(2)
# ---------------------------------------------------------------------------

class SafetyBlockedError(V7Error):
    """安全策略拒绝。"""
    code = "SAFETY_BLOCKED"
    severity = "critical"


class SafetyEmergencyStopError(V7Error):
    """紧急停止(SAFETY 严重事件)。"""
    code = "SAFETY_EMERGENCY_STOP"
    severity = "critical"


# ---------------------------------------------------------------------------
# Tool(4)
# ---------------------------------------------------------------------------

class ToolNotFoundError(V7Error):
    code = "TOOL_NOT_FOUND"


class ToolTimeoutError(V7Error):
    code = "TOOL_TIMEOUT"
    retryable = True


class ToolExecutionFailedError(V7Error):
    code = "TOOL_EXECUTION_FAILED"


class ToolSandboxEscapeError(V7Error):
    """沙箱逃逸 — 最高严重级。"""
    code = "TOOL_SANDBOX_ESCAPE"
    severity = "critical"


# ---------------------------------------------------------------------------
# Channel(3)
# ---------------------------------------------------------------------------

class ChannelDisconnectedError(V7Error):
    code = "CHANNEL_DISCONNECTED"
    retryable = True


class ChannelTimeoutError(V7Error):
    code = "CHANNEL_TIMEOUT"
    retryable = True


class ChannelInvalidMessageError(V7Error):
    code = "CHANNEL_INVALID_MESSAGE"


# ---------------------------------------------------------------------------
# 其他(8)
# ---------------------------------------------------------------------------

class ConfigInvalidError(V7Error):
    code = "CONFIG_INVALID"


class PluginNotFoundError(V7Error):
    code = "PLUGIN_NOT_FOUND"


class RateLimitedError(V7Error):
    code = "RATE_LIMITED"
    retryable = True


class RetryExhaustedError(V7Error):
    code = "RETRY_EXHAUSTED"


class SerializationFailedError(V7Error):
    code = "SERIALIZATION_FAILED"


class TimeoutError(V7Error):
    """通用超时。"""
    code = "TIMEOUT"
    retryable = True


class UnknownError(V7Error):
    """兜底未知错误。"""
    code = "UNKNOWN"


class AdapterUnavailableError(V7Error):
    """Adapter 后端不可用。"""
    code = "ADAPTER_UNAVAILABLE"
    retryable = True


# ---------------------------------------------------------------------------
# 元数据:统计 + 完整性校验
# ---------------------------------------------------------------------------

ALL_ERROR_CODES: frozenset[str] = frozenset(
    cls.code
    for cls in (
        GoalNotFoundError,
        GoalAbandonedError,
        TaskInvalidError,
        TaskDeadlockError,
        TaskTimeoutError,
        PlanInvalidError,
        PlanReplanningExhaustedError,
        IterationBudgetExhaustedError,
        TokenBudgetExhaustedError,
        CostBudgetExhaustedError,
        WallClockBudgetExhaustedError,
        InvariantViolationError,
        I1TextOnlyViolationError,
        I2ObservationMissingError,
        I3ReplayabilityViolationError,
        CacheInvariantViolation,
        I5AdapterViolationError,
        I6OTelViolationError,
        I7StructuredErrorViolation,
        RequirementInconsistencyError,
        TaskLivenessViolationError,
        DeadlockDetectedError,
        RaceConditionError,
        ConstraintPropagationMissingError,
        CacheMissUnexpectedError,
        CacheHashMismatchError,
        LLMError,
        LLMRateLimitError,
        LLMContextOverflowError,
        LLMAuthFailedError,
        LLMModelDownError,
        LLMRefusalError,
        ResourceNotFoundError,
        ResourceLockedError,
        ResourceExhaustedError,
        PermissionDeniedError,
        PermissionRequiredError,
        SchemaInvalidError,
        CNPNoBidsError,
        CNPTimeoutError,
        ConsensusFailedError,
        AuctionInvalidBidError,
        SupervisorViolationError,
        SupervisorInterventionTimeoutError,
        SafetyBlockedError,
        SafetyEmergencyStopError,
        ToolNotFoundError,
        ToolTimeoutError,
        ToolExecutionFailedError,
        ToolSandboxEscapeError,
        ChannelDisconnectedError,
        ChannelTimeoutError,
        ChannelInvalidMessageError,
        ConfigInvalidError,
        PluginNotFoundError,
        RateLimitedError,
        RetryExhaustedError,
        SerializationFailedError,
        TimeoutError,
        UnknownError,
        AdapterUnavailableError,
    )
)


__all__ = [
    "ALL_ERROR_CODES",
    # Goal / Task
    "GoalNotFoundError",
    "GoalAbandonedError",
    "TaskInvalidError",
    "TaskDeadlockError",
    "TaskTimeoutError",
    "PlanInvalidError",
    "PlanReplanningExhaustedError",
    # Budget
    "IterationBudgetExhaustedError",
    "TokenBudgetExhaustedError",
    "CostBudgetExhaustedError",
    "WallClockBudgetExhaustedError",
    # Invariant
    "InvariantViolationError",
    "I1TextOnlyViolationError",
    "I2ObservationMissingError",
    "I3ReplayabilityViolationError",
    "CacheInvariantViolation",
    "I5AdapterViolationError",
    "I6OTelViolationError",
    "I7StructuredErrorViolation",
    "RequirementInconsistencyError",
    "TaskLivenessViolationError",
    "DeadlockDetectedError",
    "RaceConditionError",
    "ConstraintPropagationMissingError",
    # Cache
    "CacheMissUnexpectedError",
    "CacheHashMismatchError",
    # LLM
    "LLMError",
    "LLMRateLimitError",
    "LLMContextOverflowError",
    "LLMAuthFailedError",
    "LLMModelDownError",
    "LLMRefusalError",
    # Resource
    "ResourceNotFoundError",
    "ResourceLockedError",
    "ResourceExhaustedError",
    # Permission
    "PermissionDeniedError",
    "PermissionRequiredError",
    # Schema
    "SchemaInvalidError",
    # Multi-Agent
    "CNPNoBidsError",
    "CNPTimeoutError",
    "ConsensusFailedError",
    "AuctionInvalidBidError",
    # Supervisor
    "SupervisorViolationError",
    "SupervisorInterventionTimeoutError",
    # Safety
    "SafetyBlockedError",
    "SafetyEmergencyStopError",
    # Tool
    "ToolNotFoundError",
    "ToolTimeoutError",
    "ToolExecutionFailedError",
    "ToolSandboxEscapeError",
    # Channel
    "ChannelDisconnectedError",
    "ChannelTimeoutError",
    "ChannelInvalidMessageError",
    # Other
    "ConfigInvalidError",
    "PluginNotFoundError",
    "RateLimitedError",
    "RetryExhaustedError",
    "SerializationFailedError",
    "TimeoutError",
    "UnknownError",
    "AdapterUnavailableError",
]