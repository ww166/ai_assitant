"""v7 横切关注点包。

包含所有 v7 子包共享的基础设施:
- 强类型 IDs
- 结构化错误(V7Error)
- 配置加载(HarnessConfig)
- 结构化日志(structlog)
- 时间工具
- 公共 Pydantic 验证类型
- 统一术语表(terminology) — 单一真相源
- 应用运行时状态(app_state) — 进程级单例
"""

from v7_shared._version import __version__
from v7_shared.app_state import AppState, get_app_state
from v7_shared.config import HarnessConfig
from v7_shared.errors import V7Error
from v7_shared.ids import (
    KNOWN_PREFIXES,
    ActionId,
    AgentInstanceId,
    BeliefId,
    ChannelId,
    ComponentId,
    ConstraintId,
    ContractId,
    GoalId,
    ObservationId,
    OperationId,
    PlanId,
    RequestId,
    SandboxId,
    SessionId,
    TaskId,
    TurnId,
    ValueId,
    extract_prefix,
    generate_id,
)
from v7_shared.logging import configure_logging, get_logger
from v7_shared.terminology import (
    ALL_CONSTRAINT_EDGES,
    ALL_DOMAINS,
    ALL_HOOK_EVENTS,
    ALL_HOOK_TYPES,
    ALL_INVARIANTS,
    ALL_KERNEL_PHASES,
    ALL_MEMORY_LAYERS,
    ALL_MULTIAGENT_PROTOCOLS,
    ALL_SSE_EVENTS,
    ApiField,
    ConstraintEdgeRelation,
    CoreDomain,
    ERROR_CODE_PREFIXES,
    FrontendRoute,
    GoalStatus,
    HookEventCategory,
    HookEventId,
    HookTypeId,
    InvariantId,
    KernelPhase,
    MemoryLayerId,
    MultiAgentProtocolId,
    PRIMITIVE_NAMES,
    ROLE_PERMISSIONS,
    Role,
    SSEEventType,
    TUIKeyBinding,
    consistency_check,
    has_permission,
)
from v7_shared.time import elapsed_seconds, format_iso, parse_iso, utcnow
from v7_shared.validation import (
    EmailStr,
    LongStr,
    NonEmptyStr,
    Probability,
    ShortStr,
    ULIDStr,
    USDSafe,
    is_valid_v7_id,
)

__all__ = [
    # Version
    "__version__",
    # App state
    "AppState",
    "get_app_state",
    # IDs
    "GoalId",
    "PlanId",
    "ActionId",
    "ObservationId",
    "BeliefId",
    "ValueId",
    "RequestId",
    "ConstraintId",
    "ContractId",
    "SessionId",
    "AgentInstanceId",
    "OperationId",
    "TurnId",
    "TaskId",
    "ComponentId",
    "ChannelId",
    "SandboxId",
    "KNOWN_PREFIXES",
    "generate_id",
    "extract_prefix",
    # Errors
    "V7Error",
    # Config
    "HarnessConfig",
    # Logging
    "configure_logging",
    "get_logger",
    # Time
    "utcnow",
    "parse_iso",
    "format_iso",
    "elapsed_seconds",
    # Validation
    "NonEmptyStr",
    "ShortStr",
    "LongStr",
    "ULIDStr",
    "EmailStr",
    "USDSafe",
    "Probability",
    "is_valid_v7_id",
    # Terminology
    "CoreDomain", "ALL_DOMAINS",
    "PRIMITIVE_NAMES",
    "InvariantId", "ALL_INVARIANTS",
    "HookEventId", "HookEventCategory", "HookTypeId",
    "ALL_HOOK_EVENTS", "ALL_HOOK_TYPES",
    "MultiAgentProtocolId", "ALL_MULTIAGENT_PROTOCOLS",
    "MemoryLayerId", "ALL_MEMORY_LAYERS",
    "ConstraintEdgeRelation", "ALL_CONSTRAINT_EDGES",
    "Role", "ROLE_PERMISSIONS", "has_permission",
    "GoalStatus",
    "KernelPhase", "ALL_KERNEL_PHASES",
    "ERROR_CODE_PREFIXES",
    "SSEEventType", "ALL_SSE_EVENTS",
    "ApiField",
    "FrontendRoute",
    "TUIKeyBinding",
    "consistency_check",
]