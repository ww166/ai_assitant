# v7 模块详细设计

> 基于 v7 设计文档,定义每个核心模块的精确接口、类型签名、行为契约。

---

## 一、v7-shared(横切基础)

### 1.1 IDs (ids.py)

```python
from typing import NewType
from ulid import ULID

# 类型别名(零运行时开销)
GoalId = NewType("GoalId", str)
PlanId = NewType("PlanId", str)
ActionId = NewType("ActionId", str)
ObservationId = NewType("ObservationId", str)
BeliefId = NewType("BeliefId", str)
ValueId = NewType("ValueId", str)
RequestId = NewType("RequestId", str)
ConstraintId = NewType("ConstraintId", str)
ContractId = NewType("ContractId", str)
SessionId = NewType("SessionId", str)
AgentInstanceId = NewType("AgentInstanceId", str)
OperationId = NewType("OperationId", str)
TurnId = NewType("TurnId", str)
# ... 其他

def generate_id(prefix: str = "") -> str:
    """生成 ULID(可选 prefix)。"""
    return f"{prefix}_{ULID()}" if prefix else str(ULID())
```

### 1.2 Errors (errors.py)

```python
from abc import ABC
from datetime import datetime

class V7Error(ABC, Exception):
    """v7 错误基类(所有 v7 错误必须继承)。"""
    
    code: str = "V7_ERROR"
    severity: Literal["info", "warning", "error", "critical"] = "error"
    retryable: bool = False
    
    def __init__(
        self,
        message: str,
        *,
        details: dict | None = None,
        dev: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}
        self.dev = dev
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> dict:
        """序列化(不含 message)。"""
        return {
            "code": self.code,
            "severity": self.severity,
            "retryable": self.retryable,
            "details": self.details,
            "dev": self.dev,
            "timestamp": self.timestamp.isoformat(),
        }


# 50+ 具体错误(每个 code 唯一)
class GoalNotFoundError(V7Error):
    code = "GOAL_NOT_FOUND"

class IterationBudgetExhaustedError(V7Error):
    code = "BUDGET_ITERATION_EXHAUSTED"
    retryable = False

class InvariantViolationError(V7Error):
    code = "INVARIANT_VIOLATION"
    severity = "critical"
    retryable = False

class CacheInvariantViolation(InvariantViolationError):
    code = "I4_CACHE_VIOLATION"

class DeadlockDetectedError(InvariantViolationError):
    code = "I10_DEADLOCK_DETECTED"

class RaceConditionError(InvariantViolationError):
    code = "I11_RACE_CONDITION"

# ... 完整 50+ 错误
```

### 1.3 Config (config.py)

```python
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class HarnessConfig(BaseSettings):
    """v7 Harness 配置。"""
    
    model_config = SettingsConfigDict(
        env_prefix="V7_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Model
    primary_model: str = "anthropic/claude-sonnet-4-6"
    fallback_model: str = "anthropic/claude-haiku-4-5"
    model_temperature: float = 0.0
    max_tokens: int = 8192
    
    # Persistence
    persistence_backend: Literal["sqlite", "postgres", "redis"] = "sqlite"
    database_url: str = "sqlite:///./v7.db"
    
    # Memory
    memory_backend: Literal["v7-local", "qdrant", "mem0"] = "v7-local"
    vector_url: str = "http://localhost:6333"
    embedding_model: str = "voyage-large-2"
    
    # Sandbox
    sandbox_backend: Literal["local", "docker", "firecracker"] = "docker"
    sandbox_image: str = "v7/sandbox:latest"
    
    # Channels
    enabled_channels: list[str] = Field(default_factory=lambda: ["cli", "http"])
    
    # Supervisor
    supervisor_strategy: Literal["passive", "active", "invasive"] = "active"
    supervisor_checks: list[str] = Field(
        default_factory=lambda: ["invariant", "cost", "progress"]
    )
    
    # Cost
    cost_budget_per_session_usd: float = 10.0
    cost_budget_per_goal_usd: float = 50.0
    cache_hit_rate_target: float = 0.9
    
    # Security
    secret_management: Literal["env", "kms"] = "env"
    require_auth: bool = True
    
    # Observability
    otel_endpoint: str = "http://localhost:4317"
    prometheus_port: int = 9090
    log_level: str = "INFO"
```

### 1.4 Logging (logging.py)

```python
import logging
import structlog

def configure_logging(level: str = "INFO") -> None:
    """配置结构化日志。"""
    
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(level)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
    )

def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """获取 logger。"""
    return structlog.get_logger(name)
```

---

## 二、v7-core Kernel 与原语

### 2.1 Goal 原语

```python
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from typing import Literal

class GoalStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"

class Criterion(BaseModel):
    """成功标准(必须可机器验证)。"""
    description: str
    verification: Callable | None = Field(default=None, exclude=True)
    threshold: float = 1.0

class Goal(BaseModel):
    """v7 Goal 原语。"""
    
    model_config = ConfigDict(frozen=False, validate_assignment=True)
    
    id: GoalId
    description: str = Field(min_length=1, max_length=10_000)
    success_criteria: list[Criterion] = Field(min_length=1)
    priority: float = Field(ge=0.0, le=1.0, default=0.5)
    parent_goal_id: GoalId | None = None
    status: GoalStatus = GoalStatus.PENDING
    
    # 范围
    scope: Literal["global", "project", "session", "operation"] = "operation"
    
    # 范式(v6 继承)
    workflow_or_agent: Literal["workflow", "agent"] = "agent"
    
    # 预算(I-6)
    cost_budget_usd: float | None = Field(default=None, ge=0.0)
    iteration_budget: int | None = Field(default=None, ge=1)
    wall_clock_budget_seconds: int | None = Field(default=None, ge=1)
    token_budget: int | None = Field(default=None, ge=1)
    
    # 时间
    created_at: datetime = Field(default_factory=datetime.utcnow)
    deadline: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    
    # 引用(v7 新增)
    context_snapshot_id: str | None = None
    root_request_id: RequestId | None = None
    constraint_refs: list[ConstraintId] = Field(default_factory=list)
    contract_refs: list[ContractId] = Field(default_factory=list)
    supervisor_id: str | None = None
    
    # 元数据
    created_by: str  # ComponentId
    pinned: bool = False
    tags: list[str] = Field(default_factory=list)
```

### 2.2 Plan 原语

```python
class PlanStepStatus(str, Enum):
    PENDING = "pending"
    AWAITING_DEPENDENCY = "awaiting_dependency"
    READY = "ready"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

class PlanStep(BaseModel):
    """v7 Plan 步骤。"""
    
    id: str
    plan_id: str
    name: str
    description: str
    
    # 类型
    type: Literal["workflow", "agent", "hybrid"]
    
    # 依赖(DAG)
    depends_on: list[str] = Field(default_factory=list)
    
    # 估算
    estimated_duration_seconds: float = Field(ge=0.0, default=60.0)
    estimated_cost_usd: float = Field(ge=0.0, default=0.1)
    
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
    
    # 验证
    success_criteria: list[Criterion] = Field(default_factory=list)
    
    # 失败处理
    on_failure: Literal["retry", "replan", "skip", "abort"] = "retry"
    max_retries: int = Field(default=3, ge=0)

class Plan(BaseModel):
    """v7 Plan 原语。"""
    
    id: str
    goal_id: GoalId
    
    # 步骤
    steps: list[PlanStep]
    
    # 关系
    supersedes: str | None = None
    
    # 内容
    description: str
    rationale: str = ""
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    
    # 估算
    estimated_cost_usd: float = Field(ge=0.0)
    estimated_duration_seconds: float = Field(ge=0.0)
    critical_path: list[str] = Field(default_factory=list)  # Step IDs
    
    # 分解
    decomposition_strategy: Literal["htn", "dag", "linear", "llm_free", "hybrid"] = "hybrid"
    
    # 状态
    status: Literal["drafted", "approved", "executing", "completed", "replanning", "failed"] = "drafted"
    
    # 时间
    created_at: datetime = Field(default_factory=datetime.utcnow)
    approved_at: datetime | None = None
    completed_at: datetime | None = None
    
    # 元数据
    created_by: str  # ComponentId
    pinned: bool = False
```

### 2.3 Action 原语

```python
class ActionType(str, Enum):
    TOOL_CALL = "tool_call"
    ASK_USER = "ask_user"
    SUBGOAL = "subgoal"
    OBSERVE_ONLY = "observe_only"

class RiskLevel(str, Enum):
    READ = "read"
    LOCAL_WRITE = "local_write"
    REMOTE_WRITE = "remote_write"
    IRREVERSIBLE = "irreversible"

class ActionStatus(str, Enum):
    PENDING = "pending"
    AWAITING_PERMISSION = "awaiting_permission"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    DENIED = "denied"
    CANCELLED = "cancelled"

class Action(BaseModel):
    """v7 Action 原语。"""
    
    id: ActionId
    plan_step_id: str
    goal_id: GoalId
    
    # 类型
    type: ActionType
    specification: dict  # 工具调用参数 / 用户问题 / 子目标
    
    # 风险
    risk_level: RiskLevel
    risk_assessment: dict | None = None
    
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
    
    # 运行时关联
    parent_operation_id: OperationId | None = None
    parent_turn_id: TurnId | None = None
    
    # 成本
    cost_usd: float | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    
    # 可观测
    span_id: str | None = None
```

### 2.4 Observation 原语

```python
class Observation(BaseModel):
    """v7 Observation 原语。"""
    
    id: ObservationId
    action_id: ActionId
    plan_step_id: str
    
    # 内容
    raw: str | dict | bytes  # 原始数据
    interpretation: str     # LLM 解读
    
    # 元数据
    matched_expectation: bool = True
    discrepancy: str | None = None
    
    # 副作用
    side_effects: list[dict] = Field(default_factory=list)
    
    # 时间
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # 大对象引用
    persisted_attachments: list[str] = Field(default_factory=list)
    
    # 信念更新
    belief_updates: list[str] = Field(default_factory=list)  # BeliefIds
    
    # 约束影响(I-12)
    affected_constraints: list[ConstraintId] = Field(default_factory=list)
    
    # 可信度
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    source_reliability: Literal["high", "medium", "low"] = "high"
    
    # 可观测
    span_id: str | None = None
```

### 2.5 Belief 原语

```python
class BeliefSource(BaseModel):
    """Belief 来源。"""
    
    kind: Literal[
        "user_stated", "observed", "inferred", "external_doc", "project_file"
    ]
    reference: str | None = None  # 文件路径 / 文档 ID / URL
    speaker: Literal["user", "agent", "system"] | None = None
    quote: str | None = None  # 原始引用
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)

class Belief(BaseModel):
    """v7 Belief 原语(Bayesian + Provenance)。"""
    
    id: BeliefId
    
    # 内容
    claim: str = Field(min_length=1, max_length=10_000)
    formal: Any | None = None  # FormalSpec 可选
    
    # 不确定性(Bayesian)
    confidence: float = Field(ge=0.0, le=1.0)
    covariance: float = Field(ge=0.0, le=1.0, default=0.1)
    
    # 来源
    source: BeliefSource
    provenance: Literal["user", "agent", "system"]
    
    # 证据
    evidence_refs: list[ObservationId] = Field(default_factory=list)
    evidence_strength: float = Field(ge=0.0, le=1.0, default=0.5)
    
    # 时间
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_confirmed_at: datetime = Field(default_factory=datetime.utcnow)
    last_evaluated_at: datetime | None = None
    expires_at: datetime | None = None
    
    # 关系
    supersedes: list[BeliefId] = Field(default_factory=list)
    contradicted_by: list[BeliefId] = Field(default_factory=list)
    supports: list[BeliefId] = Field(default_factory=list)
    derived_from: list[BeliefId] = Field(default_factory=list)
    
    # 重要性
    importance: float = Field(ge=0.0, le=1.0, default=0.5)
    access_count: int = Field(default=0, ge=0)
    last_access_at: datetime | None = None
    
    # 用户保护
    pinned: bool = False
        
    # 向量引用
    embedded_vector_id: str | None = None
        
    # 衰减
    decay_rate: float = Field(ge=0.0, le=1.0, default=0.01)
    
    # 传播触发(I-12)
    triggers_propagation: bool = True
```

### 2.6 Constraint 原语

```python
class ConstraintType(str, Enum):
    FUNCTIONAL = "functional"
    NON_FUNCTIONAL = "non_functional"
    PREFERENCE = "preference"
    SAFETY = "safety"

class ConstraintState(str, Enum):
    DECLARED = "declared"
    ACTIVE = "active"
    INACTIVE = "inactive"
    VIOLATED = "violated"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"

class ConstraintScope(str, Enum):
    GLOBAL = "global"
    PROJECT = "project"
    SESSION = "session"
    GOAL = "goal"
    OPERATION = "operation"
    TURN = "turn"

class Constraint(BaseModel):
    """v7 Constraint 原语(first-class)。"""
    
    id: ConstraintId
    
    # 类型
    type: ConstraintType
    scope: ConstraintScope
    
    # 形式化(可选)
    formal: Any | None = None  # BooleanConstraint / PredicateConstraint / TemporalConstraint
    
    # 自然语言
    description: str
    examples: list[str] = Field(default_factory=list)
    
    # 状态
    state: ConstraintState = ConstraintState.DECLARED
    state_history: list[dict] = Field(default_factory=list)
    
    # 来源
    source: BeliefSource
    provenance: Literal["user", "agent", "system"]
    
    # 元数据
    priority: float = Field(ge=0.0, le=1.0, default=0.5)
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    pinned: bool = False
    
    # 时间
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_evaluated_at: datetime | None = None
    expires_at: datetime | None = None
    
    # 监控
    monitor: dict | None = None
    
    # 验证
    verification_method: str = "unverified"
    acceptance_criteria: list[Criterion] = Field(default_factory=list)
    
    # 违反记录
    violations: list[dict] = Field(default_factory=list)
    
    # 依赖(I-12)
    depends_on: list[ConstraintId] = Field(default_factory=list)
    depended_by: list[ConstraintId] = Field(default_factory=list)
```

### 2.7 Kernel Loop (核心)

```python
class KernelState(BaseModel):
    """v7 Kernel 状态(单一 source of truth)。"""
    
    # Goal & Plan
    goal: Goal
    plan: Plan | None = None
    
    # Actions
    pending_actions: list[Action] = Field(default_factory=list)
    completed_actions: list[Action] = Field(default_factory=list)
    
    # History
    observations: list[Observation] = Field(default_factory=list)
    
    # Beliefs
    beliefs: list[Belief] = Field(default_factory=list)
    
    # Constraints (active)
    active_constraints: list[Constraint] = Field(default_factory=list)
    
    # Supervisor
    supervisor_observations: list[dict] = Field(default_factory=list)
    
    # Resources
    cost_so_far_usd: float = Field(default=0.0, ge=0.0)
    tokens_used: int = Field(default=0, ge=0)
    iterations_used: int = Field(default=0, ge=0)
    
    # Checkpoints (I-3)
    last_checkpoint_id: str | None = None
    
    # Status
    status: Literal["running", "completed", "failed", "abandoned"] = "running"
    error: V7Error | None = None
    
    # Metadata
    started_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class KernelLoop:
    """v7 微内核主循环(250 行)。
    
    主循环 = 1 次 plan-act-observe-supervise(可选)-reflect。
    """
    
    def __init__(
        self,
        planner: Planner,
        executor: Executor,
        critic: Critic,
        supervisor: Supervisor | None = None,
        policy_engine: PolicyEngine,
        belief_store: BeliefStore,
        constraint_store: ConstraintStore,
        checkpoint_store: CheckpointStore,
        learner: Learner | None = None,
        config: HarnessConfig,
    ) -> None:
        self._planner = planner
        self._executor = executor
        self._critic = critic
        self._supervisor = supervisor
        self._policy_engine = policy_engine
        self._belief_store = belief_store
        self._constraint_store = constraint_store
        self._checkpoint_store = checkpoint_store
        self._learner = learner
        self._config = config
    
    async def run(self, state: KernelState) -> KernelState:
        """主循环。"""
        
        iter_budget = state.goal.iteration_budget or self._config.default_iteration_budget
        
        while not self._goal_achieved(state):
            # Phase 1: Supervisor 监控(v7 哲学 11)
            if self._supervisor:
                violation = await self._supervisor.monitor(state)
                if violation:
                    state = await self._handle_violation(state, violation)
                    if state.status != "running":
                        break
            
            # Phase 2: Invariant 检查(I-9 等)
            self._check_invariants(state)
            
            # Phase 3: Critic 评估(advisory)
            value = await self._critic.evaluate(state)
            
            # Phase 4: Planner 决策
            action = await self._planner.next_action(
                state.goal,
                state.plan,
                state.beliefs,
                state.active_constraints,
                value,
            )
            
            if action is None:
                # 重新规划
                if iter_budget <= 0:
                    state.status = "failed"
                    break
                state.plan = await self._planner.replan(
                    state.goal,
                    state.beliefs,
                    state.active_constraints,
                    value,
                )
                iter_budget -= 1
                continue
            
            # Phase 5: Policy 检查
            if not self._policy_engine.allow(action, state):
                await self._escalate_to_human(state, action)
                continue
            
            # Phase 6: 执行
            observation = await self._executor.execute(action)
            state.observations.append(observation)
            
            # Phase 7: 更新 Belief (I-2 + Bayesian)
            state.beliefs = await self._update_beliefs(state.beliefs, observation)
            
            # Phase 8: Constraint 传播(I-12)
            if observation.affected_constraints:
                await self._propagate_constraints(state, observation)
            
            # Phase 9: Checkpoint (I-3)
            state.last_checkpoint_id = await self._checkpoint_store.save(state)
            
            # Phase 10: 异步 Learner 通知
            if self._learner:
                asyncio.create_task(self._learner.notify_step(state))
            
            iter_budget -= 1
        
        # Phase 11: 完成
        if self._learner and state.status == "completed":
            await self._learner.notify_goal_done(state)
        
        return state
    
    # ... 私有方法
```

### 2.8 Invariants 检查

```python
# kernel/invariants.py

def assert_i1_text_only(obj: Any) -> None:
    """I-1: 全文本接口。"""
    if isinstance(obj, bytes):
        raise CacheInvariantViolation(
            f"I-1 violated: bytes not allowed, use base64 string",
            details={"type": type(obj).__name__},
        )

def assert_i2_observation_exists(action: Action, observation: Observation | None) -> None:
    """I-2: 每步必产生 Observation。"""
    if observation is None:
        raise InvariantViolationError(
            "I-2 violated: no observation after action",
            details={"action_id": action.id},
        )

def assert_i3_replayable(state: KernelState) -> None:
    """I-3: 可重放。"""
    if state.last_checkpoint_id is None:
        raise InvariantViolationError(
            "I-3 violated: no checkpoint for replay",
        )

def assert_i4_cache_safe(messages: list[Message], session: Session) -> None:
    """I-4: Cache Sacred。"""
    if not messages:
        return
    
    # 系统 prompt 字节稳定
    if messages[0].role != "system":
        raise CacheInvariantViolation("I-4 violated: first message must be system")
    
    expected_hash = session.system_prompt_hash
    actual_hash = sha256(messages[0].content.encode())
    if expected_hash and actual_hash != expected_hash:
        raise CacheInvariantViolation(
            "I-4 violated: system prompt changed mid-session",
        )
    
    # 严格 alternation
    prev_role = None
    for msg in messages[1:]:
        if msg.role == prev_role:
            raise CacheInvariantViolation(
                f"I-4 violated: consecutive {msg.role} messages",
            )
        prev_role = msg.role

# ... I-5 ~ I-12
```

---

## 三、v7-infra Adapters

### 3.1 Persistence Adapter

```python
from typing import Protocol, Any

class PersistenceAdapter(Protocol):
    """v7 Persistence Adapter 接口。"""
    
    async def setup(self) -> None:
        """初始化(创建表、索引等)。"""
        ...
    
    async def save(self, key: str, value: Any) -> None:
        """保存键值对。"""
        ...
    
    async def load(self, key: str) -> Any | None:
        """加载键值对。"""
        ...
    
    async def delete(self, key: str) -> None:
        """删除键值对。"""
        ...
    
    async def query(self, sql: str, params: dict | None = None) -> list[dict]:
        """执行查询。"""
        ...
    
    async def transaction(self) -> "Transaction":
        """开启事务。"""
        ...
    
    async def health_check(self) -> bool:
        """健康检查。"""
        ...
```

### 3.2 Sandbox Adapter

```python
class SandboxConfig(BaseModel):
    """v7 Sandbox 配置。"""
    
    image: str | None = None
    resources: ResourceSpec = Field(default_factory=ResourceSpec)
    isolate_network: bool = True
    read_only_filesystem: bool = True
    no_new_privileges: bool = True
    drop_all_capabilities: bool = True
    run_as_user: str = "nobody"
    env_vars: dict = Field(default_factory=dict)
    working_directory: str = "/tmp"

class SandboxAdapter(Protocol):
    """v7 Sandbox Adapter 接口。"""
    
    async def create(self, config: SandboxConfig) -> "SandboxInstance":
        """创建 sandbox。"""
        ...
    
    async def execute(
        self,
        sandbox_id: SandboxId,
        command: str,
        timeout_seconds: int = 30,
    ) -> "CommandResult":
        """执行命令。"""
        ...
    
    async def upload_file(
        self,
        sandbox_id: SandboxId,
        local_path: str,
        remote_path: str,
    ) -> None:
        """上传文件。"""
        ...
    
    async def download_file(
        self,
        sandbox_id: SandboxId,
        remote_path: str,
        local_path: str,
    ) -> None:
        """下载文件。"""
        ...
    
    async def snapshot(self, sandbox_id: SandboxId) -> str:
        """快照。"""
        ...
    
    async def destroy(self, sandbox_id: SandboxId) -> None:
        """销毁 sandbox。"""
        ...
```

### 3.3 VectorStore Adapter

```python
class VectorHit(BaseModel):
    id: str
    score: float
    metadata: dict

class VectorStore(Protocol):
    """v7 VectorStore 接口。"""
    
    async def add(
        self,
        id: str,
        embedding: list[float],
        metadata: dict | None = None,
    ) -> None: ...
    
    async def search(
        self,
        query_embedding: list[float],
        k: int = 10,
        filter: dict | None = None,
    ) -> list[VectorHit]: ...
    
    async def delete(self, id: str) -> None: ...
    
    async def update(
        self,
        id: str,
        embedding: list[float],
        metadata: dict | None = None,
    ) -> None: ...
```

---

## 四、v7-cognition Memory

### 4.1 MemoryLayer 抽象

```python
class MemoryLayer(BaseModel, ABC):
    """v7 记忆层抽象。"""
    
    layer_id: Literal["L0", "L1", "L2", "L3", "L4", "L5"]
    layer_name: str
    
    # 存储
    items: list[MemoryItem] = Field(default_factory=list)
    
    # 索引
    by_type: dict[str, set[str]] = Field(default_factory=dict)
    by_recency: list[str] = Field(default_factory=list)
    
    # 衰减
    decay_rate: timedelta
    decay_strategy: Literal["exponential", "linear", "none"] = "exponential"
    
    @abstractmethod
    async def add(self, item: MemoryItem) -> None:
        """添加 memory item。"""
        ...
    
    @abstractmethod
    async def search(
        self,
        query: str,
        max_results: int = 10,
    ) -> list[MemoryItem]:
        """检索 memory items。"""
        ...
    
    @abstractmethod
    async def archive_expired(self) -> list[MemoryItem]:
        """归档过期 items。"""
        ...


class MemoryItem(BaseModel):
    """v7 记忆条目。"""
    
    id: str
    content: str
    layer: str  # L0/L1/L2/L3/L4/L5
    
    # 元数据
    source: BeliefSource
    entities: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    
    # 重要性
    importance: float = Field(ge=0.0, le=1.0, default=0.5)
    
    # 时间
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_access_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    
    # 链接
    related_items: list[str] = Field(default_factory=list)
    cross_layer_refs: dict[str, str] = Field(default_factory=dict)  # layer -> item_id
```

### 4.2 Bayesian BeliefStore

```python
class BeliefStore:
    """v7 BeliefStore(Bayesian + Decay + Conflict)。"""
    
    def __init__(
        self,
        persistence: PersistenceAdapter,
        vector_store: VectorStore,
        config: BeliefStoreConfig,
    ):
        self._persistence = persistence
        self._vector = vector_store
        self._config = config
    
    async def add(self, belief: Belief) -> None:
        """添加 belief。"""
        
        # 1. 检查矛盾
        existing = await self._find_similar(belief, threshold=0.85)
        for existing_belief in existing:
            if await self._contradicts(belief, existing_belief):
                # 标记矛盾
                belief.contradicted_by.append(existing_belief.id)
                existing_belief.contradicted_by.append(belief.id)
        
        # 2. 持久化
        await self._persistence.save(f"belief:{belief.id}", belief.model_dump_json())
        
        # 3. 向量索引
        embedding = await self._embed(belief.claim)
        await self._vector.add(
            belief.id,
            embedding,
            metadata={"provenance": belief.provenance, "confidence": belief.confidence},
        )
    
    async def update(self, belief_id: str, observation: Observation) -> Belief:
        """Bayesian 更新 belief。"""
        
        belief = await self.get(belief_id)
        
        # Bayesian 更新
        likelihood_ratio = await self._compute_likelihood_ratio(belief, observation)
        prior_odds = belief.confidence / (1 - belief.confidence)
        posterior_odds = prior_odds * likelihood_ratio
        new_confidence = posterior_odds / (1 + posterior_odds)
        
        # 更新
        belief.confidence = new_confidence
        belief.evidence_refs.append(observation.id)
        belief.last_confirmed_at = datetime.utcnow()
        
        await self._persistence.save(f"belief:{belief.id}", belief.model_dump_json())
        
        return belief
    
    async def decay(self, belief: Belief) -> Belief:
        """衰减 belief。"""
        
        if belief.pinned:
            return belief
        
        elapsed = (datetime.utcnow() - belief.last_confirmed_at).total_seconds()
        decay_factor = math.exp(-belief.decay_rate * elapsed / 86400)
        belief.confidence = max(0.0, belief.confidence * decay_factor)
        
        return belief
```

### 4.3 Constraint Graph & Propagation

```python
class ConstraintGraph:
    """v7 Constraint Graph(I-8 + I-12)。"""
    
    def __init__(self, persistence: PersistenceAdapter):
        self._persistence = persistence
    
    async def add_node(self, constraint: Constraint) -> None:
        await self._persistence.save(f"constraint:{constraint.id}", constraint.model_dump_json())
    
    async def add_edge(
        self,
        source_id: ConstraintId,
        target_id: ConstraintId,
        relation: Literal["depends_on", "implies", "conflicts_with", "refines", "supersedes"],
    ) -> None:
        edge = {
            "source": source_id,
            "target": target_id,
            "relation": relation,
        }
        await self._persistence.save(
            f"edge:{source_id}:{target_id}",
            json.dumps(edge),
        )
    
    async def detect_drift(
        self,
        new_constraint: Constraint,
    ) -> list[ConstraintViolation]:
        """T-2 漂移检测。"""
        
        violations = []
        
        # 找相关 constraint
        related = await self._find_dependent(new_constraint.id)
        
        for related_constraint in related:
            # 形式化矛盾
            if new_constraint.formal and related_constraint.formal:
                if self._formal_contradicts(
                    new_constraint.formal,
                    related_constraint.formal,
                ):
                    violations.append(ConstraintViolation(
                        constraint_a=new_constraint.id,
                        constraint_b=related_constraint.id,
                        severity=related_constraint.priority,
                    ))
        
        return violations
    
    async def propagate(
        self,
        change: BeliefChange | ConstraintChange,
    ) -> list[PropagationEvent]:
        """I-12 约束传播。"""
        
        events = []
        
        # 找依赖此 change 的 constraints
        dependent = await self._find_dependent(change.target_id)
        
        for constraint in dependent:
            # 重评
            new_status = await self._evaluate_constraint(constraint)
            
            old_status = constraint.last_status
            constraint.last_status = new_status
            
            if new_status == "violated":
                events.append(PropagationEvent(
                    kind="violated",
                    constraint_id=constraint.id,
                    trigger=change,
                ))
            elif old_status != new_status:
                events.append(PropagationEvent(
                    kind="status_changed",
                    constraint_id=constraint.id,
                    old_status=old_status,
                    new_status=new_status,
                ))
        
        return events
```

---

## 五、v7-services Multi-Agent

### 5.1 Contract Net Protocol

```python
@dataclass
class TaskAnnouncement:
    id: str
    task_spec: TaskSpec
    required_capabilities: list[str]
    bid_deadline: datetime
    completion_deadline: datetime
    issuer: AgentId
    selection_criteria: list[SelectionCriterion]

@dataclass
class Bid:
    id: str
    announcement_id: str
    contractor_id: AgentId
    estimated_cost_usd: float
    estimated_duration_seconds: int
    confidence: float
    approach_summary: str
    timestamp: datetime

class ContractNetManager:
    """v7 Contract Net Protocol 完整实现(Smith 1980)。"""
    
    async def announce(
        self,
        task_spec: TaskSpec,
        required_capabilities: list[str],
        target_contractors: list[AgentId] | None = None,
    ) -> TaskAnnouncement:
        """发布任务公告。"""
        
        announcement = TaskAnnouncement(
            id=generate_id("ann"),
            task_spec=task_spec,
            required_capabilities=required_capabilities,
            bid_deadline=datetime.utcnow() + timedelta(seconds=300),
            completion_deadline=datetime.utcnow() + timedelta(hours=1),
            issuer=self._agent_id,
            selection_criteria=[
                SelectionCriterion(name="cost", weight=0.3),
                SelectionCriterion(name="speed", weight=0.3),
                SelectionCriterion(name="quality", weight=0.4),
            ],
        )
        
        # 广播
        recipients = target_contractors or await self._registry.all_agents()
        for agent_id in recipients:
            await self._bus.send(agent_id, MessageType.CNP_ANNOUNCEMENT, announcement)
        
        return announcement
    
    async def collect_bids(
        self,
        announcement: TaskAnnouncement,
        timeout_seconds: int = 60,
    ) -> list[Bid]:
        """收集投标。"""
        
        bids = []
        deadline = datetime.utcnow() + timedelta(seconds=timeout_seconds)
        
        while datetime.utcnow() < deadline:
            try:
                msg = await asyncio.wait_for(
                    self._bus.receive(),
                    timeout=1.0,
                )
                if msg.type == MessageType.CNP_BID and msg.payload["announcement_id"] == announcement.id:
                    bids.append(Bid(**msg.payload))
            except asyncio.TimeoutError:
                continue
        
        return bids
    
    async def select_winner(
        self,
        announcement: TaskAnnouncement,
        bids: list[Bid],
    ) -> Bid | None:
        """选最优投标。"""
        
        if not bids:
            return None
        
        # 按 selection_criteria 评分
        scored_bids = []
        for bid in bids:
            score = self._compute_score(bid, announcement.selection_criteria)
            scored_bids.append((score, bid))
        
        scored_bids.sort(reverse=True)
        return scored_bids[0][1]
    
    def _compute_score(self, bid: Bid, criteria: list[SelectionCriterion]) -> float:
        """计算综合分。"""
        
        total = 0.0
        total_weight = 0.0
        
        for criterion in criteria:
            if criterion.name == "cost":
                # 越低越好(归一化)
                score = 1.0 - min(bid.estimated_cost_usd / 10.0, 1.0)
            elif criterion.name == "speed":
                score = 1.0 - min(bid.estimated_duration_seconds / 3600.0, 1.0)
            elif criterion.name == "quality":
                score = bid.confidence
            else:
                score = 0.5
            
            total += criterion.weight * score
            total_weight += criterion.weight
        
        return total / total_weight if total_weight > 0 else 0.0
```

### 5.2 Consensus (Raft-inspired)

```python
class ConsensusManager:
    """v7 多 Agent 共识(Raft-inspired,T-7)。"""
    
    def __init__(self, agent_id: AgentId, peers: list[AgentId]):
        self._agent_id = agent_id
        self._peers = peers
        self._current_term = 0
        self._voted_for: AgentId | None = None
        self._log: list[LogEntry] = []
        self._commit_index = 0
    
    async def propose(
        self,
        decision: DecisionRecord,
        timeout_seconds: int = 10,
    ) -> ConsensusResult:
        """提议决策,等待共识。"""
        
        # 1. 成为 leader(简化 Raft)
        if not await self._is_leader():
            leader = await self._elect_leader()
            if leader != self._agent_id:
                return await self._forward_to_leader(decision)
        
        # 2. 提议 log entry
        entry = LogEntry(
            index=len(self._log),
            term=self._current_term,
            data=decision,
        )
        self._log.append(entry)
        
        # 3. 收集 votes
        votes = await self._collect_votes(entry, timeout_seconds)
        
        # 4. 检查 majority
        if self._has_majority(votes):
            self._commit_index = entry.index
            return ConsensusResult(
                success=True,
                decision=decision,
                committed=True,
            )
        
        return ConsensusResult(success=False, reason="no_majority")
```

---

## 六、v7 Hooks(35 事件)

```python
class HookEvent(str, Enum):
    """v7 Hook 事件(对齐 Claude Code + Codex + v7 扩展)。"""
    
    # 35 事件
    SESSION_START = "SessionStart"
    SETUP = "Setup"
    USER_PROMPT_SUBMIT = "UserPromptSubmit"
    USER_PROMPT_EXPANSION = "UserPromptExpansion"
    PRE_TOOL_USE = "PreToolUse"
    PERMISSION_REQUEST = "PermissionRequest"
    PERMISSION_DENIED = "PermissionDenied"
    POST_TOOL_USE = "PostToolUse"
    POST_TOOL_USE_FAILURE = "PostToolUseFailure"
    POST_TOOL_BATCH = "PostToolBatch"
    NOTIFICATION = "Notification"
    MESSAGE_DISPLAY = "MessageDisplay"
    SUBAGENT_START = "SubagentStart"
    SUBAGENT_STOP = "SubagentStop"
    TASK_CREATED = "TaskCreated"
    TASK_COMPLETED = "TaskCompleted"
    STOP = "Stop"
    STOP_FAILURE = "StopFailure"
    TEAMMATE_IDLE = "TeammateIdle"
    INSTRUCTIONS_LOADED = "InstructionsLoaded"
    CONFIG_CHANGE = "ConfigChange"
    CWD_CHANGED = "CwdChanged"
    FILE_CHANGED = "FileChanged"
    WORKTREE_CREATE = "WorktreeCreate"
    WORKTREE_REMOVE = "WorktreeRemove"
    PRE_COMPACT = "PreCompact"
    POST_COMPACT = "PostCompact"
    ELICITATION = "Elicitation"
    ELICITATION_RESULT = "ElicitationResult"
    SESSION_END = "SessionEnd"
    # v7 扩展
    BELIEF_UPDATED = "BeliefUpdated"
    CONSTRAINT_VIOLATED = "ConstraintViolated"
    GOAL_ACHIEVED = "GoalAchieved"
    DEADLOCK_DETECTED = "DeadlockDetected"
    SUPERVISOR_INTERVENTION = "SupervisorIntervention"


class HookExecutor:
    """v7 Hook 执行器(支持 6 种类型)。"""
    
    HOOK_TYPES = ["command", "http", "prompt", "python", "webhook", "agent"]
    
    async def execute(
        self,
        hook: HookConfig,
        event: HookEvent,
        input_data: dict,
    ) -> HookOutput:
        """执行 hook。"""
        
        if hook.type == "command":
            return await self._execute_command(hook, input_data)
        elif hook.type == "http":
            return await self._execute_http(hook, input_data)
        elif hook.type == "prompt":
            return await self._execute_prompt(hook, input_data)
        elif hook.type == "python":
            return await self._execute_python(hook, input_data)
        elif hook.type == "webhook":
            return await self._execute_webhook(hook, input_data)
        elif hook.type == "agent":
            return await self._execute_agent(hook, input_data)
```

---

## 七、v7-channels 通道

```python
class ChannelAdapter(Protocol):
    """v7 Channel Adapter 接口。"""
    
    async def connect(self) -> None: ...
    async def disconnect(self) -> None: ...
    async def send(self, message: ChannelMessage) -> None: ...
    async def receive(self) -> AsyncIterator[ChannelMessage]: ...
    async def subscribe(self, event_type: str, handler: Callable) -> None: ...
    async def health_check(self) -> bool: ...


class ChannelMessage(BaseModel):
    """v7 Channel Message。"""
    
    id: str
    channel: str
    sender: str
    recipient: str
    content: str | dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    thread_id: str | None = None
    reply_to: str | None = None
    attachments: list[dict] = Field(default_factory=list)
    interactive: bool = False
```

---

## 八、错误码完整清单(50+)

详见 v7 设计文档 [25_STRUCTURED_ERRORS.md](../v7/25_STRUCTURED_ERRORS.md)。

主要类别:
- **Goal/Task**: 5 个
- **Budget**: 4 个
- **Invariant**: 8 个(I-1 ~ I-12 违反)
- **Cache**: 2 个
- **LLM**: 5 个
- **Resource**: 3 个
- **Permission**: 2 个
- **Schema**: 1 个
- **Multi-Agent**: 3 个
- **Supervisor**: 1 个
- **Safety**: 2 个
- **Tool**: 4 个
- **Channel**: 3 个
- **其他**: 7 个

---

## 九、配置完整结构

### 9.1 .v7/settings.yaml 顶层

```yaml
# v7 顶层配置
version: "7.0"

# 全局配置
global:
  model:
    primary: anthropic/claude-sonnet-4-6
    fallback: anthropic/claude-haiku-4-5
    temperature: 0.0
  memory:
    backend: v7-local
  persistence:
    backend: sqlite
  cost:
    budget_per_session_usd: 10.0
    budget_per_goal_usd: 50.0

# Profiles(每个 profile 可覆盖全局)
profiles:
  default: {}
  claude-sonnet: {}
  gpt-4o: {}
  local-qwen: {}

# Hooks(35 事件)
hooks:
  PreToolUse:
    - matcher: "Bash"
      if: "Bash(rm *)"
      hooks:
        - type: command
          command: "${CLAUDE_PROJECT_DIR}/.v7/hooks/block-rm.sh"

# Channels
channels:
  enabled: [cli, http, websocket, slack]
  
# Multi-Agent 配置
multiagent:
  cnp:
    bid_timeout_seconds: 60
    consensus_threshold: 0.66

# Supervisor
supervisor:
  monitoring_strategy: active
  checks: [invariant, cost, progress, quality, safety]

# Tasks(详见 v7/162_TASK_ORCHESTRATION.md)
tasks: []
```

---

## 十、API 公开接口

### 10.1 Kernel API

```python
# v7_kernel/__init__.py
from v7_kernel import (
    Kernel,
    KernelState,
    KernelLoop,
    Goal,
    Plan,
    Action,
    Observation,
    Belief,
    Value,
    Request,
    Constraint,
    Contract,
)

# 主入口
async def run(
    goal: Goal,
    config: HarnessConfig | None = None,
) -> KernelState:
    """运行 Goal 到完成。"""
    ...
```

### 10.2 Memory API

```python
# v7_cognition/__init__.py
from v7_cognition import (
    MemoryLayer,
    MemoryItem,
    Belief,
    BeliefStore,
    Constraint,
    ConstraintGraph,
    ContextEngineer,
)

# 主入口
async def remember(content: str, scope: MemoryScope = MemoryScope.L0) -> str:
    """记住(对齐 Cognee)。"""
    ...

async def recall(query: str, max_results: int = 10) -> list[MemoryItem]:
    """回忆(对齐 Cognee)。"""
    ...

async def forget(memory_id: str, confirm: bool = False) -> bool:
    """忘记(对齐 Cognee)。"""
    ...
```

---

> **下一步**: [04_DEPENDENCIES.md](./04_DEPENDENCIES.md)