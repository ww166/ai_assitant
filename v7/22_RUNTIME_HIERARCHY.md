# 22 · 运行时层次 v7(Runtime Hierarchy)

> v7 5 级运行时 + Supervisor。继承 v6 + 增强 Supervisor 维度。

---

## 一、6 级运行时层次

```
Agent (代码模块,Definition)
  └ AgentInstance (运行时实例,有 ULID)
       └ Harness (运行时环境)
            └ Session (会话)
                 └ Operation (调用)
                      └ Turn (LLM 一轮)

+ Supervisor (独立监督者,平行于 Agent)
```

---

## 二、Agent 层

```python
# agents/code_reviewer.py
@agent_module
def code_reviewer() -> CreatedAgent:
    return create_agent(
        name='code_reviewer',
        model='anthropic/claude-sonnet-4-6',
        tools=[read_tool, grep_tool, glob_tool],
        skills=[load_skill('code_review')],
        thinking_level='medium',
        role='leaf',                                # 不能 spawn subagent
        supervisor=SupervisorConfig(
            strategy='active',
            checks=[InvariantCheck(), CostCheck(), QualityCheck()],
        ),
    )
```

**Agent 关键属性**:
- `name`:模块名,被 URL 引用
- `model`:LLM adapter 选择
- `tools`:可用工具
- `skills`:已加载 skill(L1/L2)
- `thinking_level`:off/minimal/low/medium/high/xhigh
- `compaction`:Compaction 设置
- `role`:leaf / orchestrator
- `supervisor`:Supervisor 配置(v7)
- `constraints`:默认约束(v7)
- `policies`:适用策略(v7)

---

## 三、AgentInstance 层

```python
# 部署时,每个 agent 可创建多个 instance
instance = agent_module.create_instance(
    agent_name='code_reviewer',
    config_overrides={
        'max_iterations': 50,
    },
)

# 访问 URL
# POST /agents/code_reviewer/{instance.id}/sessions/default/prompt
```

**Instance 关键属性**:
- `id`:ULID
- `agent_name`:对应 Agent
- `config_overrides`:配置覆盖
- `created_at`
- `routing_key`:用于 sticky routing
- `partition_key`:用于 DB partition

---

## 四、Harness 层

```python
class Harness:
    """运行时环境。"""
    
    name: str = 'default'
    instance: AgentInstance
    config: AgentConfig
    env: SessionEnv
    
    # === Adapter(继承 v6) ===
    store: PersistenceAdapter                     # I-5
    sandbox: SandboxAdapter
    memory: MemoryProvider
    tracer: OTelTracer                            # I-6
    policy_engine: PolicyEngine                   # v7
    constraint_store: ConstraintStore             # v7
    supervisor_factory: SupervisorFactory         # v7
    
    # === API ===
    sessions: SessionsAPI
    
    # === 监控 ===
    active_operations: set[OperationId]
    supervisor: Supervisor | None                 # v7
```

**Harness 关键作用**:
- 资源管理(session / fs / cache)
- Adapter 持有
- Supervisor 关联

---

## 五、Session 层

```python
class Session:
    """会话:一个对话单元,持久。"""
    
    name: str = 'default'
    instance: AgentInstance
    storage_key: str                              # 内部存储 key
    
    # === 状态 ===
    history: SessionHistory                       # 消息历史
    belief_snapshot_id: BeliefSnapshotId
    
    # === 系统 prompt 锁定(I-4) ===
    _system_prompt_locked: str
    _system_prompt_hash: str
    
    # === v7 新增 ===
    active_constraints: list[Constraint]          # 当前 active 约束
    active_contracts: list[Contract]              # 当前 active 契约
    supervisor_session_id: SupervisionSessionId | None
    
    # === 预算 ===
    budget_used: BudgetTracker
    
    # === 4 个 Operation API ===
    async def prompt(self, text, ...) -> Operation: ...
    async def skill(self, name, params, ...) -> Operation: ...
    async def task(self, params, ...) -> Operation: ...
    async def shell(self, cmd, ...) -> Operation: ...
```

**Session 命名约定**:
- `default`:默认
- `triage-bug-1234`:人可读
- `pr-567`:外部关联

---

## 六、Operation 层

```python
@dataclass
class Operation:
    """调用:一个 session 内的一次调用。"""
    
    id: OperationId                              # ULID
    session_id: SessionId
    
    # === 内容 ===
    type: OperationType                          # prompt|skill|task|shell
    input: OperationInput
    output: OperationOutput | None
    
    # === 状态 ===
    status: OperationStatus                      # pending|running|succeeded|failed|cancelled
    
    # === 内部 ===
    turns: list[Turn]
    
    # === 度量 ===
    cost_usd: float
    started_at: datetime
    finished_at: datetime | None
    
    # === 嵌套 ===
    parent_op_id: OperationId | None
    child_op_ids: list[OperationId]
    
    # === 可观测(I-6) ===
    span_id: str
    
    # === v7 新增 ===
    constraints_violated: list[ConstraintViolationId]
    supervisor_observations: list[SupervisorObservationId]
```

---

## 七、Turn 层

```python
@dataclass(frozen=True)
class Turn:
    """LLM 一轮:不可变。"""
    
    id: TurnId
    operation_id: OperationId
    
    # === 请求 ===
    request_messages: list[Message]
    
    # === 响应 ===
    response: AssistantMessage
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]
    
    # === 度量 ===
    usage: PromptUsage
    cost_usd: float
    cache_hit: bool                               # 用于 I-4 验证
    model: str
    
    # === 时间 ===
    started_at: datetime
    finished_at: datetime
    
    # === 可观测 ===
    span_id: str
    
    # === v7 新增 ===
    constraint_checks: list[ConstraintCheckResult]
    invariant_checks: list[InvariantCheckResult]
```

**Turn 不可变** - frozen dataclass,append-only log。

---

## 八、Supervisor 层(**v7 新增**)

```python
class Supervisor:
    """独立监督者:平行于 Agent,可监督多个 Agent。"""
    
    id: SupervisorId
    
    # === 监督对象 ===
    supervised_agents: list[AgentInstanceId]
    
    # === 策略 ===
    monitoring_strategy: Literal['passive', 'active', 'invasive']
    monitoring_interval_seconds: float
    
    # === 检查项 ===
    checks: list[SupervisorCheck]
    
    # === 响应 ===
    on_violation: ViolationResponse
    
    # === 升级链 ===
    escalation_chain: list[ComponentId]
    
    # === 状态 ===
    observations: list[SupervisorObservation]
    
    # === 资源 ===
    store: PersistenceAdapter
    tracer: OTelTracer
    
    # === 可独立运行 ===
    # Supervisor 可以是单独进程,监督多个 Agent
```

**Supervisor vs Agent 关系**:
- Agent 是被监督对象
- Supervisor 是独立观察者
- 哲学 11:必须独立(防止同源错误)

**Supervisor 配置示例**:
```python
supervisor = Supervisor(
    id='sup_001',
    supervised_agents=[agent1_id, agent2_id],
    monitoring_strategy='active',
    monitoring_interval_seconds=10,
    checks=[
        InvariantCheck(id='inv', invariants=['I-8', 'I-12']),
        CostCheck(id='cost', max_usd=50.0),
        ProgressCheck(id='progress', t_stale_seconds=1800),
        QualityCheck(id='quality', min_score=0.7),
        SafetyCheck(id='safety', policies=['no_prod_write']),
    ],
    on_violation=ViolationResponse(
        action='pause_and_warn',
        escalate_after_violations=3,
        escalate_to=['user'],
    ),
    escalation_chain=['senior_supervisor', 'user'],
)
```

---

## 九、运行时生命周期

### 9.1 创建

```python
# 1. Agent Module 是代码(无状态)
agent = load_agent_module('code_reviewer')

# 2. AgentInstance 是运行时实例
instance = agent.create_instance()

# 3. Harness 初始化
harness = Harness(instance=instance, ...)

# 4. Session 创建
session = harness.create_session('default')

# 5. Operation 执行
operation = await session.prompt('review this code')
```

### 9.2 运行中

- Session 内多次 Operation(共享 context)
- Harness 持有多个 Session
- Supervisor 监督 Agent/Harness

### 9.3 终止

```python
# 优雅关闭
await session.close()                            # 持久化最终状态
await harness.shutdown()                         # 关闭 sandbox / fs
await supervisor.shutdown()                      # Supervisor 停止监控
```

---

## 十、类型级 ID 区分

```python
# 严格类型,编译期防混淆
class RunId(NewType): ...           # 只属于 Workflow
class OperationId(NewType): ...     # 只属于 Agent Session 内调用
class DispatchId(NewType): ...      # 只属于 Agent inbound event
class SupervisionId(NewType): ...   # v7: 监督 session
class SupervisorId(NewType): ...    # v7: 监督者实例

# API 强类型
async def get_run(run_id: RunId) -> Run: ...
async def get_operation(op_id: OperationId) -> Operation: ...
async def get_dispatch(disp_id: DispatchId) -> Dispatch: ...
async def get_supervision(sup_id: SupervisionId) -> SupervisionSession: ...
```

---

## 十一、与 v6 Diff

| 维度 | v6 | v7 |
|------|----|----|
| 运行时层 | 5 | **6**(+ Supervisor) |
| 类型 | RunId/OperationId/DispatchId | + SupervisionId/SupervisorId |
| Supervisor | 无 | first-class |
| 检查项 | 无 | 5 类 SupervisorCheck |
| 监控频率 | 无 | passive/active/invasive |

---

## 十二、反思

**反思 1**:Supervisor 与 Harness 关系
- Supervisor 监督 Harness / Agent,不在 Harness 内
- 防止"监督自己"的矛盾

**反思 2**:多 Supervisor
- 多层 Supervisor(Supervisor 监督 Supervisor)
- 升级链 escalation_chain

**反思 3**:性能开销
- invasive 模式每 Operation 检查
- v7 默认 active,平衡

**反思 4**:Supervisor 自身监督
- 谁监督 Supervisor?
- 答:Senior Supervisor 或 User(v7 不假设无限层)

---

> **下一篇**:[23_EXECUTION_LOOP.md](./23_EXECUTION_LOOP.md) — 内核执行循环详解