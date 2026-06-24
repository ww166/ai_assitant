"""v7 统一术语表。

**这是 v7 整个系统(后端 API / TUI / Web UI / 文档 / 提示词)的单一真相。**

任何其他文件出现 v7 域、事件、协议、不变量、原语、错误码的概念,必须
复用本模块的常量,而不是重复定义。

- 后端 (FastAPI): ``from v7_shared.terminology import *``
- TUI (Textual):  ``from v7_channels.terminology import *``(re-export)
- Web UI (TS):   ``web/src/lib/terminology.ts``(TS 镜像,通过 CI 校验一致)
- 文档:           ``learn_book/`` 引用本模块的章节与值
- 提示词:         ``v7/`` 设计文档必须使用本模块的名称

约束:
- 新增术语必须改本文件 + TS 镜像,CI 检查两边的值集合相等
- 重命名术语必须经过 v7 团队 review,旧名保留 1 个 minor 版本
- 任何 backend/TUI/web 文件出现"硬编码的字符串"违反本约束,code review 拒绝
"""

from __future__ import annotations

from enum import Enum
from typing import Final


# =============================================================================
# 1. 七大核心域(Core Domains)
# =============================================================================
# 整个 v7 系统按这 7 个域组织:每个域对应一个 router,一个 Web 页面,一个
# TUI pane。任何新功能先看属于哪个域,跨域的功能放编排域(orchestration)。

class CoreDomain(str, Enum):
    """v7 七大核心域。"""

    GOAL = "goal"             # Goal / Plan / PlanStep 执行与控制
    BELIEF = "belief"         # Bayesian Belief Store
    CONSTRAINT = "constraint" # Constraint Graph + I-12
    MEMORY = "memory"         # L0~L5 六层记忆
    HOOK = "hook"             # 38 Hook 事件 + 6 executor
    MULTIAGENT = "multiagent" # CNP / Raft / Auction / Kanban / Cron / Delegate
    ORCHESTRATION = "orchestration"  # Cost / Safety / Security / PMP / Learning / Tool / Skill

    @property
    def display_name(self) -> str:
        """显示名(用于 UI 标签)。"""
        return {
            CoreDomain.GOAL: "Goals",
            CoreDomain.BELIEF: "Beliefs",
            CoreDomain.CONSTRAINT: "Constraints",
            CoreDomain.MEMORY: "Memory",
            CoreDomain.HOOK: "Hooks",
            CoreDomain.MULTIAGENT: "Multi-Agent",
            CoreDomain.ORCHESTRATION: "Orchestration",
        }[self]

    @property
    def icon(self) -> str:
        """UI 图标(Emoji)。"""
        return {
            CoreDomain.GOAL: "🎯",
            CoreDomain.BELIEF: "💡",
            CoreDomain.CONSTRAINT: "🕸",
            CoreDomain.MEMORY: "🧠",
            CoreDomain.HOOK: "🪝",
            CoreDomain.MULTIAGENT: "🤝",
            CoreDomain.ORCHESTRATION: "⚙",
        }[self]

    @property
    def route_prefix(self) -> str:
        """HTTP 路径前缀。"""
        return f"/v1/{self.value}"


ALL_DOMAINS: Final[tuple[CoreDomain, ...]] = tuple(CoreDomain)


# =============================================================================
# 2. 八大原语(Primitives)
# =============================================================================
# v7-core.primitives 真实存在的类名。Web UI 显示"Goal / Plan / Action / ...",
# 永远用这些名字,不用 "task" / "step" / "operation" 之类的别名。

PRIMITIVE_NAMES: Final[tuple[str, ...]] = (
    "goal",
    "plan",
    "plan_step",
    "action",
    "observation",
    "belief",
    "value",
    "request",
)


# =============================================================================
# 3. 十二条不变量(Invariants)
# =============================================================================
# v7-core.kernel.invariants 真实存在。I-1 ~ I-12,后端、TUI、Web 都用这些 ID
# 来表示不变量违规计数、Drift 报告、Audit log 字段。

class InvariantId(str, Enum):
    """v7 12 条不变量(I-1 ~ I-12)。"""

    I1_TEXT_ONLY = "I-1"     # 全文本接口
    I2_OBSERVATION = "I-2"   # 必有 Observation
    I3_REPLAYABLE = "I-3"    # 可重放
    I4_CACHE_SACRED = "I-4"  # Cache Sacred
    I5_ADAPTER = "I-5"       # 全 Adapter 化
    I6_OTEL = "I-6"          # OTel 自动追踪
    I7_STRUCTURED_ERROR = "I-7"  # 结构化错误
    I8_REQ_CONSISTENCY = "I-8"   # Requirement Consistency
    I9_TASK_LIVENESS = "I-9"     # Task Liveness
    I10_DEADLOCK_FREE = "I-10"   # Deadlock-free
    I11_RACE_SAFE = "I-11"       # Race-safe
    I12_CONSTRAINT_PROPAGATION = "I-12"  # Constraint Propagation

    @property
    def short_name(self) -> str:
        return {
            InvariantId.I1_TEXT_ONLY: "Text-Only",
            InvariantId.I2_OBSERVATION: "Has-Observation",
            InvariantId.I3_REPLAYABLE: "Replayable",
            InvariantId.I4_CACHE_SACRED: "Cache-Sacred",
            InvariantId.I5_ADAPTER: "Adapter-Only",
            InvariantId.I6_OTEL: "OTel-Traced",
            InvariantId.I7_STRUCTURED_ERROR: "Structured-Error",
            InvariantId.I8_REQ_CONSISTENCY: "Req-Consistency",
            InvariantId.I9_TASK_LIVENESS: "Task-Liveness",
            InvariantId.I10_DEADLOCK_FREE: "Deadlock-Free",
            InvariantId.I11_RACE_SAFE: "Race-Safe",
            InvariantId.I12_CONSTRAINT_PROPAGATION: "Constraint-Propagation",
        }[self]


ALL_INVARIANTS: Final[tuple[InvariantId, ...]] = tuple(InvariantId)


# =============================================================================
# 4. 38 Hook 事件(Hook Events)
# =============================================================================
# v7-services.hooks.events.HookEvent 真实存在的枚举值。CI 检查这里的值与
# HookEvent 枚举值集合相等。

class HookEventId(str, Enum):
    """v7 38 Hook 事件(镜像 v7_services.hooks.events.HookEvent)。"""

    # Session(3)
    SESSION_START = "SessionStart"
    SESSION_END = "SessionEnd"
    SETUP = "Setup"

    # User prompts(3)
    USER_PROMPT_SUBMIT = "UserPromptSubmit"
    USER_PROMPT_EXPANSION = "UserPromptExpansion"
    ELICITATION = "Elicitation"
    ELICITATION_RESULT = "ElicitationResult"

    # Tools(5)
    PRE_TOOL_USE = "PreToolUse"
    PERMISSION_REQUEST = "PermissionRequest"
    PERMISSION_DENIED = "PermissionDenied"
    POST_TOOL_USE = "PostToolUse"
    POST_TOOL_USE_FAILURE = "PostToolUseFailure"
    POST_TOOL_BATCH = "PostToolBatch"

    # Notifications(2)
    NOTIFICATION = "Notification"
    MESSAGE_DISPLAY = "MessageDisplay"

    # Subagents(2)
    SUBAGENT_START = "SubagentStart"
    SUBAGENT_STOP = "SubagentStop"

    # Tasks(2)
    TASK_CREATED = "TaskCreated"
    TASK_COMPLETED = "TaskCompleted"

    # Lifecycle(2)
    STOP = "Stop"
    STOP_FAILURE = "StopFailure"

    # Multi-agent(2)
    TEAMMATE_IDLE = "TeammateIdle"
    PRE_COMPACT = "PreCompact"
    POST_COMPACT = "PostCompact"

    # Config(3)
    INSTRUCTIONS_LOADED = "InstructionsLoaded"
    CONFIG_CHANGE = "ConfigChange"
    CWD_CHANGED = "CwdChanged"

    # Files(2)
    FILE_CHANGED = "FileChanged"
    WORKTREE_CREATE = "WorktreeCreate"
    WORKTREE_REMOVE = "WorktreeRemove"

    # v7 扩展(6)
    BELIEF_UPDATED = "BeliefUpdated"
    CONSTRAINT_VIOLATED = "ConstraintViolated"
    GOAL_ACHIEVED = "GoalAchieved"
    DEADLOCK_DETECTED = "DeadlockDetected"
    SUPERVISOR_INTERVENTION = "SupervisorIntervention"
    HOOK_TEST_RUN = "HookTestRun"

    # Errors(2)
    ERROR_OCCURRED = "ErrorOccurred"
    ERROR_RESOLVED = "ErrorResolved"


class HookEventCategory(str, Enum):
    """Hook 事件分类(用于 UI 分组与颜色)。"""

    SESSION = "session"
    USER_PROMPT = "user_prompt"
    TOOL = "tool"
    NOTIFICATION = "notification"
    SUBAGENT = "subagent"
    TASK = "task"
    LIFECYCLE = "lifecycle"
    MULTI_AGENT = "multi_agent"
    CONFIG = "config"
    FILES = "files"
    V7_EXTENSION = "v7_extension"
    ERROR = "error"


HOOK_EVENT_CATEGORY: Final[dict[HookEventId, HookEventCategory]] = {
    HookEventId.SESSION_START: HookEventCategory.SESSION,
    HookEventId.SESSION_END: HookEventCategory.SESSION,
    HookEventId.SETUP: HookEventCategory.SESSION,
    HookEventId.USER_PROMPT_SUBMIT: HookEventCategory.USER_PROMPT,
    HookEventId.USER_PROMPT_EXPANSION: HookEventCategory.USER_PROMPT,
    HookEventId.ELICITATION: HookEventCategory.USER_PROMPT,
    HookEventId.ELICITATION_RESULT: HookEventCategory.USER_PROMPT,
    HookEventId.PRE_TOOL_USE: HookEventCategory.TOOL,
    HookEventId.PERMISSION_REQUEST: HookEventCategory.TOOL,
    HookEventId.PERMISSION_DENIED: HookEventCategory.TOOL,
    HookEventId.POST_TOOL_USE: HookEventCategory.TOOL,
    HookEventId.POST_TOOL_USE_FAILURE: HookEventCategory.TOOL,
    HookEventId.POST_TOOL_BATCH: HookEventCategory.TOOL,
    HookEventId.NOTIFICATION: HookEventCategory.NOTIFICATION,
    HookEventId.MESSAGE_DISPLAY: HookEventCategory.NOTIFICATION,
    HookEventId.SUBAGENT_START: HookEventCategory.SUBAGENT,
    HookEventId.SUBAGENT_STOP: HookEventCategory.SUBAGENT,
    HookEventId.TASK_CREATED: HookEventCategory.TASK,
    HookEventId.TASK_COMPLETED: HookEventCategory.TASK,
    HookEventId.STOP: HookEventCategory.LIFECYCLE,
    HookEventId.STOP_FAILURE: HookEventCategory.LIFECYCLE,
    HookEventId.TEAMMATE_IDLE: HookEventCategory.MULTI_AGENT,
    HookEventId.PRE_COMPACT: HookEventCategory.MULTI_AGENT,
    HookEventId.POST_COMPACT: HookEventCategory.MULTI_AGENT,
    HookEventId.INSTRUCTIONS_LOADED: HookEventCategory.CONFIG,
    HookEventId.CONFIG_CHANGE: HookEventCategory.CONFIG,
    HookEventId.CWD_CHANGED: HookEventCategory.CONFIG,
    HookEventId.FILE_CHANGED: HookEventCategory.FILES,
    HookEventId.WORKTREE_CREATE: HookEventCategory.FILES,
    HookEventId.WORKTREE_REMOVE: HookEventCategory.FILES,
    HookEventId.BELIEF_UPDATED: HookEventCategory.V7_EXTENSION,
    HookEventId.CONSTRAINT_VIOLATED: HookEventCategory.V7_EXTENSION,
    HookEventId.GOAL_ACHIEVED: HookEventCategory.V7_EXTENSION,
    HookEventId.DEADLOCK_DETECTED: HookEventCategory.V7_EXTENSION,
    HookEventId.SUPERVISOR_INTERVENTION: HookEventCategory.V7_EXTENSION,
    HookEventId.HOOK_TEST_RUN: HookEventCategory.V7_EXTENSION,
    HookEventId.ERROR_OCCURRED: HookEventCategory.ERROR,
    HookEventId.ERROR_RESOLVED: HookEventCategory.ERROR,
}

ALL_HOOK_EVENTS: Final[tuple[HookEventId, ...]] = tuple(HookEventId)


class HookTypeId(str, Enum):
    """v7 Hook 6 种 executor(镜像 v7_services.hooks.events.HookType)。"""

    COMMAND = "command"
    HTTP = "http"
    PROMPT = "prompt"
    PYTHON = "python"
    WEBHOOK = "webhook"
    AGENT = "agent"


ALL_HOOK_TYPES: Final[tuple[HookTypeId, ...]] = tuple(HookTypeId)


# =============================================================================
# 5. 六大多 Agent 协议(Multi-Agent Protocols)
# =============================================================================

class MultiAgentProtocolId(str, Enum):
    """v7 7 个多 Agent 协议/能力(镜像 v7_services.multiagent)。

    注:deadlock 是 v7-services.multiagent.deadlock.DeadlockDetector 的暴露,
    区别于"协议",但也通过这个枚举统一管理以便 UI 端用一个列表渲染。
    """

    DELEGATE = "delegate"
    KANBAN = "kanban"
    CRON = "cron"
    CONTRACT_NET = "contract_net"
    AUCTION = "auction"
    CONSENSUS = "consensus"
    DEADLOCK = "deadlock"

    @property
    def display_name(self) -> str:
        return {
            MultiAgentProtocolId.DELEGATE: "Delegate",
            MultiAgentProtocolId.KANBAN: "Kanban",
            MultiAgentProtocolId.CRON: "Cron",
            MultiAgentProtocolId.CONTRACT_NET: "Contract Net",
            MultiAgentProtocolId.AUCTION: "Auction",
            MultiAgentProtocolId.CONSENSUS: "Raft Consensus",
            MultiAgentProtocolId.DEADLOCK: "Deadlock Detection",
        }[self]


ALL_MULTIAGENT_PROTOCOLS: Final[tuple[MultiAgentProtocolId, ...]] = tuple(MultiAgentProtocolId)


# 注:DEADLOCK 是 deadlock 检测能力,不是协议本身。CI 校验它独立存在,
# 但不在协议计数里 — 6 个协议 + 1 个 deadlock 能力 = 7 个多 Agent 元素。


# =============================================================================
# 6. 六层记忆(Memory Layers)
# =============================================================================

class MemoryLayerId(str, Enum):
    """v7 6 层记忆 ID(镜像 v7_cognition.memory.layer.MemoryLayerId)。"""

    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"

    @property
    def display_name(self) -> str:
        return {
            MemoryLayerId.L0: "L0 Conversation",
            MemoryLayerId.L1: "L1 Session",
            MemoryLayerId.L2: "L2 Project",
            MemoryLayerId.L3: "L3 Individual",
            MemoryLayerId.L4: "L4 Company",
            MemoryLayerId.L5: "L5 Domain",
        }[self]

    @property
    def default_ttl_hours(self) -> int:
        return {
            MemoryLayerId.L0: 1,
            MemoryLayerId.L1: 24,
            MemoryLayerId.L2: 24 * 30,
            MemoryLayerId.L3: 24 * 365 * 10,
            MemoryLayerId.L4: 24 * 365 * 10,
            MemoryLayerId.L5: 24 * 365 * 100,
        }[self]


ALL_MEMORY_LAYERS: Final[tuple[MemoryLayerId, ...]] = tuple(MemoryLayerId)


# =============================================================================
# 7. 约束图 5 种边(Constraint Edge Relations)
# =============================================================================

class ConstraintEdgeRelation(str, Enum):
    """v7 约束图 5 种边(镜像 v7_cognition.constraint.graph.EdgeRelation)。"""

    DEPENDS_ON = "depends_on"
    IMPLIES = "implies"
    CONFLICTS_WITH = "conflicts_with"
    REFINES = "refines"
    SUPERSEDES = "supersedes"

    @property
    def display_name(self) -> str:
        return self.value.replace("_", " ").title()

    @property
    def color(self) -> str:
        """UI 渲染颜色(用于前端图可视化)。"""
        return {
            ConstraintEdgeRelation.DEPENDS_ON: "#3b82f6",     # 蓝
            ConstraintEdgeRelation.IMPLIES: "#10b981",         # 绿
            ConstraintEdgeRelation.CONFLICTS_WITH: "#ef4444",  # 红
            ConstraintEdgeRelation.REFINES: "#a855f7",         # 紫
            ConstraintEdgeRelation.SUPERSEDES: "#f59e0b",      # 橙
        }[self]


ALL_CONSTRAINT_EDGES: Final[tuple[ConstraintEdgeRelation, ...]] = tuple(ConstraintEdgeRelation)


# =============================================================================
# 8. 角色与权限(RBAC)
# =============================================================================

class Role(str, Enum):
    """v7 RBAC 3 角色(对齐 v7-services.security.iam 设计)。"""

    VIEWER = "viewer"
    EDITOR = "editor"
    ADMIN = "admin"


# =============================================================================
# (旧 Role 类 — 移到 #9 上方后保持原顺序)
# =============================================================================


# 每个角色允许的 action 集合(必须与 v7-services.security.iam 一致)
ROLE_PERMISSIONS: Final[dict[Role, frozenset[str]]] = {
    Role.VIEWER: frozenset({"read:*"}),
    Role.EDITOR: frozenset({
        "read:*",
        "write:goal", "write:plan", "write:belief", "write:constraint",
        "write:memory", "write:hook", "write:multiagent",
        "write:skill", "write:tool", "write:cost", "write:safety",
    }),
    Role.ADMIN: frozenset({"read:*", "write:*", "admin:*"}),
}


def has_permission(role: Role, action: str) -> bool:
    """检查角色是否有指定权限。"""
    perms = ROLE_PERMISSIONS[role]
    if action in perms:
        return True
    # 通配符匹配
    for perm in perms:
        if perm.endswith(":*"):
            prefix = perm[:-2]
            if action.startswith(f"{prefix}:"):
                return True
    return False


# =============================================================================
# 9. Goal 状态(Goal Status)
# =============================================================================
# 镜像 v7-core.primitives.goal.GoalStatus。

class GoalStatus(str, Enum):
    """v7 Goal 生命周期。"""

    PENDING = "pending"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"


# =============================================================================
# 10. KernelLoop 11 阶段(Kernel Phases)
# =============================================================================

class KernelPhase(str, Enum):
    """v7 KernelLoop 11 阶段。"""

    SUPERVISOR = "supervisor"
    INVARIANT = "invariant"
    CRITIC = "critic"
    PLANNER = "planner"
    POLICY = "policy"
    EXECUTE = "execute"
    BELIEF = "belief"
    CONSTRAINT = "constraint"
    CHECKPOINT = "checkpoint"
    BOOKKEEPING = "bookkeeping"
    DONE = "done"

    @property
    def display_name(self) -> str:
        return self.value.title()

    @property
    def order(self) -> int:
        return list(KernelPhase).index(self) + 1


ALL_KERNEL_PHASES: Final[tuple[KernelPhase, ...]] = tuple(KernelPhase)


# =============================================================================
# 11. 错误码前缀(Error Code Prefixes)
# =============================================================================
# 镜像 v7-shared.errors_catalog。每个错误类的 code 字段必须以这些前缀之一
# 开头,前端才能按 category 路由到正确的告警/通知面板。

ERROR_CODE_PREFIXES: Final[tuple[str, ...]] = (
    "GOAL_", "TASK_", "PLAN_",
    "BUDGET_",
    "INVARIANT_",
    "CACHE_",
    "LLM_",
    "RESOURCE_",
    "PERMISSION_",
    "SCHEMA_",
    "MULTI_AGENT_",
    "SUPERVISOR_",
    "SAFETY_",
    "TOOL_",
    "CHANNEL_",
)


# =============================================================================
# 12. SSE 事件类型(Server-Sent Event Types)
# =============================================================================
# 实时推送统一事件名,前端按 type 路由。

class SSEEventType(str, Enum):
    """SSE 实时事件类型。"""

    GOAL_CREATED = "goal.created"
    GOAL_UPDATED = "goal.updated"
    GOAL_PHASE_CHANGED = "goal.phase_changed"
    GOAL_OBSERVATION = "goal.observation"
    GOAL_COMPLETED = "goal.completed"
    GOAL_FAILED = "goal.failed"
    GOAL_PAUSED = "goal.paused"
    GOAL_RESUMED = "goal.resumed"
    GOAL_CANCELLED = "goal.cancelled"
    GOAL_CHECKPOINT = "goal.checkpoint"

    BELIEF_UPDATED = "belief.updated"
    BELIEF_CONTRADICTION = "belief.contradiction"

    CONSTRAINT_VIOLATED = "constraint.violated"
    CONSTRAINT_DRIFT = "constraint.drift"

    MEMORY_ADDED = "memory.added"
    MEMORY_DECAYED = "memory.decayed"
    MEMORY_ARCHIVED = "memory.archived"

    HOOK_FIRED = "hook.fired"
    HOOK_FAILED = "hook.failed"

    MULTIAGENT_PHASE = "multiagent.phase"
    MULTIAGENT_DEADLOCK = "multiagent.deadlock"

    COST_THRESHOLD = "cost.threshold"
    SAFETY_VIOLATION = "safety.violation"

    INVARIANT_VIOLATED = "invariant.violated"

    # Admin/audit
    USER_LOGIN = "user.login"
    USER_LOGOUT = "user.logout"
    AUDIT_EVENT = "audit.event"


ALL_SSE_EVENTS: Final[tuple[SSEEventType, ...]] = tuple(SSEEventType)


# =============================================================================
# 13. 公共字段(Common API Fields)
# =============================================================================
# 所有 Pydantic 模型与 TS 类型共享的字段名。后端 `model_dump()` 必须用
# 这里定义的别名,前端 TS 类型也用同名,保证 wire format 一致。

class ApiField:
    """统一 API 字段名常量(后端 Pydantic alias + 前端 TS key)。"""

    ID = "id"
    NAME = "name"
    DESCRIPTION = "description"
    STATUS = "status"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    METADATA = "metadata"
    TAGS = "tags"
    CONFIDENCE = "confidence"
    PRIORITY = "priority"
    COST = "cost"
    COST_BUDGET = "cost_budget_usd"
    ITERATION_BUDGET = "iteration_budget"
    WALL_CLOCK_BUDGET = "wall_clock_budget_seconds"
    TOKEN_BUDGET = "token_budget"


# =============================================================================
# 14. 前端路由(Frontend Routes)
# =============================================================================
# 前后端路由名一致(避免"前端用 /goals 后端用 /v1/goal"的对齐灾难)。

class FrontendRoute(str, Enum):
    """Web UI 路由(与 FastAPI router 名字一致)。"""

    HOME = "/"
    GOALS = "/goals"
    GOAL_DETAIL = "/goals/:id"
    BELIEFS = "/beliefs"
    CONSTRAINTS = "/constraints"
    MEMORY = "/memory"
    HOOKS = "/hooks"
    MULTIAGENT = "/multiagent"
    SKILLS = "/skills"
    TOOLS = "/tools"
    COST = "/cost"
    SAFETY = "/safety"
    PMP = "/pmp"
    LEARNING = "/learning"
    SLI = "/sli"
    TRACES = "/traces"
    ADMIN = "/admin"
    SETTINGS = "/settings"


# =============================================================================
# 15. TUI 快捷键(TUI Key Bindings)
# =============================================================================
# TUI 与 Web UI 的快捷键保持一致(高级用户体验一致)。

class TUIKeyBinding(str, Enum):
    """TUI 快捷键(同 Web UI 保持一致)。"""

    GOAL_VIEW = "g"
    BELIEF_VIEW = "b"
    CONSTRAINT_VIEW = "c"
    MEMORY_VIEW = "m"
    HOOK_VIEW = "h"
    MULTIAGENT_VIEW = "a"
    SKILL_VIEW = "s"
    COMMAND_PALETTE = "ctrl+k"
    COMMAND_MODE = ":"  # vim-style
    SEARCH = "/"
    RELOAD = "ctrl+r"
    QUIT = "ctrl+c"
    EDIT_YAML = "e"


# =============================================================================
# 16. 一致性校验(Consistency Checks)
# =============================================================================

def consistency_check() -> list[str]:
    """运行时一致性校验:返回不匹配项列表(空表示 OK)。"""
    issues: list[str] = []

    # HookEventId 数量应为 38
    if len(ALL_HOOK_EVENTS) != 38:
        issues.append(f"HookEventId count = {len(ALL_HOOK_EVENTS)}, expected 38")

    # InvariantId 数量应为 12
    if len(ALL_INVARIANTS) != 12:
        issues.append(f"InvariantId count = {len(ALL_INVARIANTS)}, expected 12")

    # 多 Agent 协议数量应为 7(6 协议 + 1 deadlock 检测能力)
    if len(ALL_MULTIAGENT_PROTOCOLS) != 7:
        issues.append(f"MultiAgentProtocolId count = {len(ALL_MULTIAGENT_PROTOCOLS)}, expected 7")

    # 记忆层数量应为 6
    if len(ALL_MEMORY_LAYERS) != 6:
        issues.append(f"MemoryLayerId count = {len(ALL_MEMORY_LAYERS)}, expected 6")

    # 7 大核心域
    if len(ALL_DOMAINS) != 7:
        issues.append(f"CoreDomain count = {len(ALL_DOMAINS)}, expected 7")

    # KernelLoop 11 阶段
    if len(ALL_KERNEL_PHASES) != 11:
        issues.append(f"KernelPhase count = {len(ALL_KERNEL_PHASES)}, expected 11")

    return issues


__all__ = [
    "CoreDomain", "ALL_DOMAINS",
    "PRIMITIVE_NAMES",
    "InvariantId", "ALL_INVARIANTS",
    "HookEventId", "HookEventCategory", "HOOK_EVENT_CATEGORY",
    "HookTypeId", "ALL_HOOK_EVENTS", "ALL_HOOK_TYPES",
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
