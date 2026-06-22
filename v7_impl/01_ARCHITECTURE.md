# v7 架构设计

> 基于 v7 设计文档 80+ 篇,定义 v7 系统的完整架构。

---

## 一、架构原则

### 1.1 核心原则(工业级)

| 原则 | 描述 | 来源 |
|------|------|------|
| **微内核** | 核心代码 ≤ 5500 行,kernel ≤ 250 行 | v5/v6 继承 |
| **分层架构** | 6 层清晰分离,每层只依赖下层 | 经典 |
| **Adapter 模式** | 5 个 Adapter 接口(Persistence/Sandbox/Memory/Model/Channel) | v6 继承 |
| **依赖倒置** | 上层依赖抽象接口,不依赖具体实现 | SOLID |
| **接口隔离** | 多个专用接口,非通用 | SOLID |
| **事件驱动** | 35 Hook 事件,Observer 模式 | Claude Code |
| **不变量优先** | 12 条不变量是设计宪法 | v7 核心 |
| **形式化** | 7 个定理,数学证明 | v7 核心 |

### 1.2 反原则(禁止)

| 反原则 | 后果 |
|--------|------|
| ❌ 大泥球(Big Ball of Mud) | 不可维护 |
| ❌ 紧耦合(Tight Coupling) | 不可扩展 |
| ❌ 隐式依赖(Implicit Dependencies) | 不可调试 |
| ❌ 魔术数字(Magic Numbers) | 不可理解 |
| ❌ 复制粘贴(Copy-Paste) | 不可维护 |

---

## 二、6 层架构

### 2.1 L0: Infrastructure Layer

**职责**: 提供基础设施抽象

**模块**:
```
v7.infrastructure
├── persistence/          # 数据库适配
│   ├── adapter.py        # PersistenceAdapter 接口
│   ├── sqlite.py         # SQLite 实现
│   ├── postgres.py       # PostgreSQL 实现
│   └── redis.py          # Redis 实现
├── sandbox/              # 执行沙箱
│   ├── adapter.py        # SandboxAdapter 接口
│   ├── docker.py         # Docker 实现
│   ├── firecracker.py    # Firecracker microVM
│   └── local.py          # 本地进程
├── vector/               # 向量数据库
│   ├── adapter.py
│   ├── qdrant.py
│   └── pgvector.py
├── graph/                # 图数据库
│   ├── adapter.py
│   ├── neo4j.py
│   └── memory.py         # 内存图(测试用)
├── observability/        # OTel + 日志
│   ├── tracer.py
│   ├── metrics.py
│   └── logger.py
└── secrets/             # Secret 管理
    └── manager.py
```

**关键设计**:
- ✅ 所有 Adapter 实现 `Protocol` 接口
- ✅ 单 Adapter 单一职责
- ✅ 通过 DI 注入,不硬编码

### 2.2 L1: Kernel Layer

**职责**: 微内核 + 8 原语 + Runtime

**模块**:
```
v7.kernel
├── loop.py              # 主循环(250 行)
├── primitives/          # 8 原语
│   ├── goal.py
│   ├── plan.py
│   ├── action.py
│   ├── observation.py
│   ├── belief.py
│   ├── value.py
│   ├── request.py
│   ├── constraint.py
│   └── contract.py
├── runtime/             # 5 级运行时 + Supervisor
│   ├── agent.py
│   ├── instance.py
│   ├── harness.py
│   ├── session.py
│   ├── operation.py
│   ├── turn.py
│   └── supervisor.py
├── protocol/            # 消息协议
│   ├── messages.py
│   ├── v7mp.py
│   └── errors.py
└── state.py            # KernelState
```

**关键不变量**:
- ✅ I-1: 所有消息全文本(JSON)
- ✅ I-2: 每步必产生 Observation
- ✅ I-3: append-only log,可重放
- ✅ I-4: System prompt 字节稳定
- ✅ I-7: 错误是 V7Error 类

### 2.3 L2: Agent Layer

**职责**: Agent Profile + Subagent + Workflow

**模块**:
```
v7.agents
├── profile.py           # AgentProfile 配置
├── executor.py          # Agent 执行器
├── workflow.py          # Workflow 范式
├── prompts/             # Prompt 模板
│   ├── system_prompts.py
│   └── task_prompts.py
└── subagents/           # Subagent 管理
    └── manager.py
```

### 2.4 L3: Cognition Layer

**职责**: 记忆 + Context + Constraint + Belief

**模块**:
```
v7.cognition
├── memory/              # 6 层记忆
│   ├── layer.py
│   ├── l0_conversation.py
│   ├── l1_session.py
│   ├── l2_project.py
│   ├── l3_individual.py
│   ├── l4_company.py
│   ├── l5_domain.py
│   ├── extractor.py
│   └── archiver.py
├── context/             # Context Engineering
│   ├── engineer.py
│   ├── compressor.py
│   ├── reference.py
│   └── loader.py
├── constraint/          # 约束
│   ├── graph.py
│   ├── drift_detector.py
│   ├── propagator.py
│   └── state_machine.py
├── belief/              # Belief
│   ├── store.py
│   ├── bayesian.py
│   └── decay.py
└── intent/              # 意图理解
    ├── parser.py
    ├── analyzer.py
    └── reasoner.py
```

**关键不变量**:
- ✅ I-8: Requirement Consistency
- ✅ I-9: Task Liveness
- ✅ I-10: Deadlock-free
- ✅ I-11: Race-safe
- ✅ I-12: Constraint Propagation

### 2.5 L4: Service Layer

**职责**: 多 Agent 协议 + 任务编排 + Hooks + PMP

**模块**:
```
v7.services
├── orchestration/       # 任务编排
│   ├── scheduler.py
│   ├── executor.py
│   ├── conditions.py
│   └── history.py
├── multiagent/          # 多 Agent
│   ├── delegate.py       # Delegate
│   ├── kanban.py         # Kanban
│   ├── cron.py           # Cron
│   ├── contract_net.py   # CNP
│   ├── auction.py        # Vickrey + Combinatorial
│   ├── consensus.py      # Raft-inspired
│   ├── deadlock.py       # WFG + Banker's
│   ├── race.py           # Priority Inheritance
│   └── supervisor.py     # Monitor-Actor
├── hooks/               # 35 事件 Hook
│   ├── registry.py
│   ├── executor.py
│   └── events.py
├── pmp/                 # PMP
│   ├── wbs.py
│   ├── raci.py
│   ├── risk_register.py
│   └── change_control.py
├── safety/              # 安全
│   ├── policy.py
│   ├── moderator.py
│   └── pii_filter.py
├── security/            # 安全
│   ├── iam.py
│   ├── secret_manager.py
│   └── audit.py
└── quality/             # 质量
    ├── five_level_check.py
    └── chaos.py
```

### 2.6 L5: Application Layer

**职责**: 用户接口 + 集成

**模块**:
```
v7.app
├── cli/                 # CLI
│   ├── main.py
│   └── commands.py
├── tui/                 # TUI
│   ├── app.py
│   └── screens.py
├── http/                # HTTP API
│   ├── server.py
│   └── routes.py
├── websocket/           # WebSocket
│   └── server.py
├── channels/            # 17 channels
│   ├── adapter.py
│   ├── gateway.py
│   ├── session_router.py
│   ├── cli_channel.py
│   ├── http_channel.py
│   ├── websocket_channel.py
│   ├── slack_channel.py
│   ├── telegram_channel.py
│   └── ...
├── dashboard/           # Web Dashboard
│   ├── server.py
│   └── ui/
└── mcp_server/          # MCP Server
    └── server.py
```

### 2.7 横向关注点(Cross-Cutting)

```
v7.shared                  # 横切关注点
├── config.py             # 配置
├── logging.py            # 日志
├── errors.py             # 错误基类
├── types.py              # 公共类型
├── constants.py          # 常量
├── i18n.py               # 国际化
└── utils/                # 工具
```

---

## 三、模块间依赖

### 3.1 严格分层依赖

```
L5 Application
    ↓ 依赖
L4 Service
    ↓ 依赖
L3 Cognition  ──┐
    ↓ 依赖      │
L2 Agent       │ 允许 L3 直接被 L4 使用
    ↓ 依赖      │(Memory/Constraint 是横切关注点)
L1 Kernel     ─┘
    ↓ 依赖
L0 Infrastructure
```

**禁止**:
- ❌ 上层反向依赖下层接口实现(只依赖抽象)
- ❌ 同层跨模块循环依赖
- ❌ L5 直接访问 L0(必须经过中间层)

### 3.2 接口(Protocol)定义

每个 Adapter 用 `typing.Protocol` 定义接口:

```python
from typing import Protocol

class PersistenceAdapter(Protocol):
    """v7 Persistence Adapter 接口。"""
    
    async def setup(self) -> None: ...
    async def save(self, key: str, value: Any) -> None: ...
    async def load(self, key: str) -> Any | None: ...
    async def delete(self, key: str) -> None: ...
    async def query(self, sql: str, params: dict) -> list[dict]: ...
```

### 3.3 依赖注入

```python
class Kernel:
    """v7 微内核。"""
    
    def __init__(
        self,
        persistence: PersistenceAdapter,
        sandbox: SandboxAdapter,
        memory: MemoryProvider,
        model: ModelAdapter,
        supervisor: Supervisor | None = None,
    ) -> None:
        self._persistence = persistence
        self._sandbox = sandbox
        # ...
```

---

## 四、数据流

### 4.1 正常流程

```
[User] → [Channel] → [Session]
    ↓
[Kernel Loop]
    ↓
[Supervisor.monitor()] → 异常?
    ↓ 是
    ↓  ViolationResponse(pause/replan/rollback/abort)
    ↓
[Planner.next_action(goal, plan, beliefs, value, constraints)]
    ↓
[Policy Engine.evaluate(action)]
    ↓ 拒绝?
    ↓ Escalate
[Executor.execute(action)]
    ↓
[Observation]
    ↓
[update_beliefs(belief, observation)]  ← Bayesian
[propagate_constraints(belief_change)]  ← I-12
[save_checkpoint(state)]  ← I-3
    ↓
[Output] → [Channel] → [User]
```

### 4.2 异常流程

```
[Error in any step]
    ↓
[Classify Error]  ← ErrorCategory
    ↓
[Recovery Engine]
    ├─ TRANSIENT → retry
    ├─ BUDGET → escalate
    ├─ INVARIANT → log + abort
    ├─ SAFETY → emergency stop
    └─ PERMANENT → abort

[Recovery Action]
    ↓
[Hook.PostToolUseFailure]
    ↓
[Supervisor notification]
```

### 4.3 多 Agent 流程

```
[Orchestrator Agent]
    ↓
[CNP.announce(task_spec)] → 多个 Contractor Agent
    ↓
[CNP.collect_bids(timeout)]
    ↓
[CNP.select_winner()]
    ↓
[Contract Net Award]
    ↓
[Contractor Agent.execute()]
    ↓
[Contractor reports result]
    ↓
[Orchestrator receives, verifies]
    ↓
[Contract fulfilled]
```

---

## 五、并发模型

### 5.1 asyncio 单线程

```python
async def kernel_loop(state):
    while True:
        # 异步 I/O(LLM call, DB query)
        await async_op()
        # 计算
        # 异步 I/O
```

**优势**:
- 单线程,无锁
- 高并发(数千 I/O 并发)
- 简单

**限制**:
- CPU-bound 任务需 `loop.run_in_executor`

### 5.2 多进程(必要时)

```python
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor() as pool:
    # CPU-bound 计算(如 Belief 推理)
    result = await loop.run_in_executor(pool, heavy_compute, data)
```

### 5.3 分布式(可选)

- 使用 Redis 作为消息总线
- 使用 Celery 作为任务队列(可选)

---

## 六、错误处理

### 6.1 错误分类

```python
class ErrorCategory(str, Enum):
    TRANSIENT = 'transient'              # 网络抖动 → 重试
    PERMANENT = 'permanent'              # 不可恢复 → 中止
    RATE_LIMIT = 'rate_limit'            # 限流 → backoff
    BUDGET = 'budget'                    # 预算 → 升级
    INVARIANT = 'invariant'              # 违反 → panic + log
    USER = 'user'                        # 用户输入错 → 返回
    SAFETY = 'safety'                    # 安全 → 紧急停止
```

### 6.2 错误处理流程

```python
async def handle_error(error: V7Error, context: ErrorContext):
    category = classify(error)
    
    match category:
        case ErrorCategory.TRANSIENT:
            return await retry_with_backoff(context)
        case ErrorCategory.RATE_LIMIT:
            await asyncio.sleep(rate_limit_delay)
            return await retry(context)
        case ErrorCategory.BUDGET:
            return await escalate_to_human(context)
        case ErrorCategory.INVARIANT:
            log.critical(f"invariant violated: {error}")
            return await abort(context)
        case ErrorCategory.SAFETY:
            return await emergency_stop(context)
        case ErrorCategory.PERMANENT:
            return await abort(context)
        case ErrorCategory.USER:
            return await return_to_user(error)
```

---

## 七、可观测性设计

### 7.1 三大支柱

| 支柱 | 工具 | 用途 |
|------|------|------|
| **Metrics** | Prometheus + OTel | 数值指标 |
| **Logs** | 结构化 JSON + OTel | 离散事件 |
| **Traces** | OTel + Jaeger | 分布式追踪 |

### 7.2 关键指标

```python
# Counter
v7_llm_tokens_total{model="claude-sonnet-4-6"}
v7_tool_invocations_total{tool="Bash", status="success"}

# Histogram
v7_operation_duration_seconds{operation_type="prompt"}
v7_llm_latency_seconds{model="claude-sonnet-4-6"}

# Gauge
v7_active_sessions
v7_cache_hit_rate
v7_cost_today_usd
```

---

## 八、扩展性设计

### 8.1 水平扩展

```
单实例 → 多实例(共享存储)

Harness Instance 1 ─┐
Harness Instance 2 ─┼─→ Shared PostgreSQL
Harness Instance 3 ─┘   Shared Redis
                       Shared Qdrant
```

### 8.2 垂直扩展

```
Plugin 系统:
  - Agent Profile
  - Tool
  - Skill
  - Hook
  - Blueprint
```

### 8.3 协议扩展

- MCP: 添加新的 MCP Server
- A2A: 添加新的 Agent Card

---

## 九、安全架构

### 9.1 防御层

```
L4: Governance(治理)
L3: Runtime Detection(运行时检测)
L2: Static Analysis(静态分析)
L1: Input/Output Filtering(输入输出过滤)
```

### 9.2 认证授权

```
User → AuthN(JWT/API Key) → AuthZ(RBAC/ABAC) → Action
```

### 9.3 Secret 管理

```
Secret Manager:
  - 加密存储
  - 定期轮换
  - 访问审计
```

---

## 十、可用性设计

### 10.1 高可用目标

| 指标 | 目标 |
|------|------|
| 可用性 | ≥ 99.9% |
| RPO | ≤ 1 小时 |
| RTO | ≤ 4 小时 |

### 10.2 实现机制

- 多副本部署
- 自动 failover
- 异地备份
- 健康检查 + 自动恢复

---

> **下一步**: [02_DIRECTORY_STRUCTURE.md](./02_DIRECTORY_STRUCTURE.md)