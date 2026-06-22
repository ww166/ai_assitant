# 01 · 微内核(Microkernel)— 5 原语 + 5 级运行时

> v6 内核同时具备**认知抽象**(v5 5 原语)和**运行时粒度**(Flue 5 级)。两者正交,各自简单。
> 内核代码 ≤ 5000 行(继承 v5 硬约束)。

---

## 一、为什么需要"双层抽象"

### 1.1 v5 的不足

v5 §01 设计了 5 原语:Goal / Plan / Action / Observation / Belief / Value。

这是**认知层**的抽象 —— 它回答"任务怎么分解、世界模型怎么演化"。

但 v5 缺**运行时层** —— 它不回答:
- 一个 agent 在 HTTP 请求中的生命周期是什么?
- 多个 session 怎么共享一个 agent 配置?
- 一次 LLM round-trip 怎么计费?
- 同一 agent instance 怎么 stick 到同一个 worker?

### 1.2 Flue 的 5 级运行时(`compired_0619_4.md` §1.2)

来自 Flue AGENTS.md(`[官方·Flue]`):

```
Agent profile        — 可复用的 defineAgentProfile(...) 值
Created agent        — createAgent(...) 返回的 runtime initializer
Agent module         — agents/<name>.ts;default-exports 一个 created agent
└─ AgentInstance     — URL <id>
   └─ Harness        — runtime-initialized agent environment
      └─ Session     — 一个 harness.session(name?)
         └─ Operation — 一次 session.prompt / skill / task / shell 调用
            └─ Turn  — 内部一次 LLM round-trip
```

### 1.3 v6 决策:**两层正交**

```
认知层次(继承 v5)            运行时层次(借鉴 Flue)
────────────                  ────────────────
Goal(小时-天)               Agent(代码模块,有 name)
  └ Subgoal(分钟-小时)        └ AgentInstance(URL id)
       └ Plan(秒-分钟)             └ Harness(运行时环境)
            └ Action(毫秒-秒)         └ Session(会话,有 name)
                                          └ Operation(prompt/skill/task/shell 调用)
                                              └ Turn(LLM 一轮)
```

**两层关系**:
- 认知层描述"系统**在想什么**"
- 运行时层描述"系统**在哪运行、被谁调用、花了多少钱**"
- 一个 Operation 内部可能产生多个 Action,一个 Action 内部可能产生多个 Turn

**辩论**:

| 视角 | 主张 | 评估 |
|------|------|------|
| 简化派 | 只要一层(任选其一) | ❌ 失去 v5 认知价值 或 失去 Flue 工程粒度 |
| 折中派 | 把两层合并(如 Goal=Agent、Plan=Session) | ❌ 概念错位 —— Goal 是任务,Agent 是配置;不同生命周期 |
| 正交派(v6 选) | **两层正交,各自独立简单** | ✅ 各自语义清晰,组合时灵活 |

---

## 二、认知层 5 原语(继承 v5,有 3 处精炼)

### 2.1 Goal(目标)

```python
@dataclass(frozen=True)
class Goal:
    id: GoalId                              # 唯一 ID(ULID)
    description: str                        # 人类语言描述
    success_criteria: list[Criterion]       # 必须可机器验证
    priority: float                         # 0.0-1.0
    parent_goal_id: GoalId | None           # 嵌套
    status: GoalStatus                      # pending|active|achieved|failed|abandoned
    created_at: datetime                    # ISO 8601
    deadline: datetime | None
    # v6 新增
    workflow_or_agent: Literal['workflow', 'agent']  # 显式范式选择(详见 §03)
    cost_budget_usd: float | None           # 显式成本预算(I-6)
    iteration_budget: int | None            # 共享 budget(借 Flue/Hermes)
    context_snapshot_id: BeliefSnapshotId   # 创建时世界模型快照
```

**v5 精炼**:
- ✅ 加入 `workflow_or_agent` 显式范式字段(§03)
- ✅ 加入 `cost_budget_usd` 与 `iteration_budget` —— 实施 I-6 不变量
- ❌ **移除** `context: BeliefSnapshot` 内嵌字段(用 ID 引用,降低 schema 大小)

### 2.2 Plan(计划)

```python
@dataclass
class Plan:
    id: PlanId
    goal_id: GoalId
    steps: list[PlanStep]                   # DAG,不强制线性
    graph: PlanGraph
    estimated_cost: CostEstimate
    rationale: str                          # "为什么这样规划"
    confidence: float                       # 0.0-1.0
    status: PlanStatus                      # drafted|executing|completed|replanning
    alternatives: list[PlanId]              # 备选方案 ID(不内嵌)
    # v6 新增
    created_by: AgentProfileId              # 由哪个 profile 创建
```

**v5 精炼**:
- ✅ `alternatives` 由"内嵌 Plan"改为 ID 列表(降低 schema 大小,避免循环)
- ✅ 加 `created_by` —— 多 profile 场景下追溯
- 🤔 **重大反思**(来自 `compired_0619_4.md` F-ENG-6):**Plan 是 first-class 持久实体合适吗?**

  Flue 把 `plans/` 放在 gitignored,认为 plan 是过程不是契约。

  **v6 决策**:**Plan 是 first-class,但默认 TTL 30 天**。原因:
  - v5 的可重建性(I-3)要求 plan 可重放
  - v5 的 emergence 学习需要历史 plan 作为反思素材
  - Flue 没有学习闭环,所以不需持久 plan
  - 但**不强制永久持久** —— 用户可配置 TTL

### 2.3 Action(动作)

```python
@dataclass
class Action:
    id: ActionId
    plan_id: PlanId
    type: ActionType                        # tool_call|ask_user|subgoal|observe_only
    specification: dict                     # 工具调用参数 / 用户问题 / 子目标描述
    risk_level: RiskLevel                   # read|local_write|remote|irreversible
    depends_on: list[ActionId]
    status: ActionStatus                    # pending|awaiting_permission|running|succeeded|failed|denied
    started_at: datetime | None
    finished_at: datetime | None
    retry_count: int
    max_retries: int
    # v6 新增
    parent_operation_id: OperationId        # 关联运行时层
    cost_usd: float | None                  # 本次 action 实际成本
    tokens_in: int | None
    tokens_out: int | None
    span_id: str | None                     # OTel span 关联(I-6)
```

**v5 精炼**:
- ✅ 加 `parent_operation_id` —— 链接到运行时层
- ✅ 加 cost / tokens / span_id —— 实施 I-6

### 2.4 Observation(观察)

```python
@dataclass(frozen=True)
class Observation:
    id: ObservationId
    action_id: ActionId
    raw: bytes | str | dict                 # 原始数据(可能含图片)
    interpretation: str                     # LLM 生成的解读
    matched_expectation: bool
    discrepancy: str | None
    side_effects: list[SideEffect]
    timestamp: datetime
    # v6 新增
    persisted_attachments: list[AttachmentRef]  # 大对象走 PersistedImage 等(借 Flue)
```

**v5 精炼**:
- ✅ 大对象不内嵌,通过 `AttachmentRef` 引用(借鉴 Flue `persisted-images.ts` / `sql-persisted-chunk-store.ts`)
- ✅ `interpretation` 必须独立于 `raw` —— 事实与解读分离

### 2.5 Belief(信念)

```python
@dataclass
class Belief:
    id: BeliefId
    claim: str                              # 事实陈述
    confidence: float                       # 0.0-1.0(永不用布尔)
    source: BeliefSource                    # user_stated|observed|inferred|external_doc|project_file
    evidence_refs: list[ObservationId]      # 支撑这个信念的 observation
    created_at: datetime
    last_confirmed_at: datetime
    expires_at: datetime | None
    supersedes: list[BeliefId]
    contradicts: list[BeliefId]
    importance: float                       # 0.0-1.0
    access_count: int                       # 多少 goal 引用过
    # v6 新增
    pinned: bool                            # 借 Hermes,用户 pin 后免疫自动衰减
    provenance: Literal['user', 'agent', 'system']  # 借 Hermes,治理依据
    embedded_vector_id: str | None          # 向量索引引用,不内嵌向量
```

**v5 精炼**:
- ✅ 加 `pinned`(借 Hermes H-LEARN-4)—— 用户保护
- ✅ 加 `provenance`(借 Hermes H-LEARN-3)—— 治理只动 agent 来源
- ✅ 加 `embedded_vector_id` —— 向量与本表解耦,可换 vector store

**关键设计:Belief 不直接进 system prompt**

来自不变量 I-4(cache sacred):
- ❌ **错误**:每次 plan 之前把 top-k belief 注入 system prompt(v5 设计)
- ✅ **正确**:Belief 通过 **user message 前缀** 注入,或在 **Compaction** 时合并到 summary

详见 [04_context_memory.md](./04_context_memory.md) §2.

### 2.6 Value(价值)

```python
@dataclass(frozen=True)
class Value:
    id: ValueId
    goal_id: GoalId
    dimensions: ValueDimensions             # progress/confidence/cost/risk/alignment
    utility: float                          # 加权后总效用
    recommendation: ValueRecommendation     # continue|replan|escalate|abandon
    reason: str
    # v6 重要重做
    is_advisory: bool = True                # 默认 advisory(借 Flue review-as-input)
    file_line_evidence: list[FileLineRef]   # 必须给出文件:行 证据(借 Flue)
    concrete_risk: str | None               # 必须给出 concrete correctness 或 durability risk
    invariant_violated: str | None          # 或 violated invariant
```

**v5 精炼(重大)**:
- ✅ `is_advisory=True` 默认 —— Critic 输出是建议,Planner 自主决定
- ✅ `file_line_evidence` / `concrete_risk` / `invariant_violated` 必须三选一 —— Critic 不能凭空 recommendation
- 🎯 来源:`compired_0619_4.md` F-ENG-5 + Flue AGENTS.md "Treat review task feedback as input, not requirements"

**辩论**:

| 视角 | 主张 | 评估 |
|------|------|------|
| v5 派 | Critic 应该有权强制 replan / abandon | ⚠️ Flue 生产经验:被无效 review 推着改是真实问题 |
| Advisory 派(v6 选) | Critic 是 input,Planner 决定;但需要 evidence | ✅ 工程纪律 |
| 中间派 | 高 confidence(>0.9)+ irreversible risk 时强制 | 🤔 折中,v6 §13 评估可作为 future work |

**v6 选择**:**Advisory 默认,但允许显式配置 `force_at_high_confidence: bool`**

---

## 三、运行时层 5 级(借鉴 Flue)

### 3.1 Agent(代码模块)

```python
# v6/agents/triage.py
@agent_module
def triage() -> CreatedAgent:
    return create_agent(
        name="triage",                      # 名字,被 URL 引用
        model="anthropic/claude-sonnet-4-6",
        tools=[github_tools, file_tools],
        skills=[load_skill("triage"), load_skill("verify")],
        sandbox=local_sandbox(),
        instructions=TRIAGE_INSTRUCTIONS,
        thinking_level="medium",            # off|minimal|low|medium|high|xhigh
        compaction=CompactionSettings(
            enabled=True,
            reserve_tokens=20000,
            keep_recent_tokens=8000,
        ),
        durability=DurabilitySettings(max_attempts=3, timeout_ms=60_000),
    )
```

**关键**:Agent 是**代码 + 配置**,**不是运行时状态**。每个 `agents/<name>.py` 文件默认导出一个 `CreatedAgent`。

### 3.2 AgentInstance(URL id)

当 v6 deployed,每个 agent 通过 URL 访问:
```
POST /agents/triage/v_01h2x3y4/sessions/default/prompt
                  ↑ instance id (ULID)
```

instance id 用于:
- 路由 sticky(同一 instance 到同一 worker)
- 分组监控 / 计费
- 数据库 partition key

### 3.3 Harness(运行时环境)

```python
class Harness:
    """运行时环境:一个 AgentInstance 的具体运行实例。
    
    一个 instance 可能有多个 harness(每个 worker / 每个区域一个)。
    harness 是状态容器:sessions / fs / 缓存。
    """
    name: str = "default"
    instance: AgentInstance
    config: AgentConfig
    env: SessionEnv
    store: PersistenceAdapter               # 不变量 I-5
    sandbox: SandboxAdapter
    memory: MemoryProvider
    tracer: OTelTracer                      # 不变量 I-6
    
    sessions: SessionsAPI                   # .get(name) / .create(name) / .delete(name)
    fs: FlueFs                              # 文件系统 abstraction(借 Flue)
```

### 3.4 Session(会话)

```python
class Session:
    """一个对话单元,持久。同一 session 多个 operation 之间共享 context cache。"""
    name: str = "default"                   # session 名,人可读
    storage_key: str                        # 内部存储 key
    history: SessionHistory                 # 持久 message history
    belief_snapshot_id: BeliefSnapshotId    # 当前 belief 状态指针
    
    # 4 个 Operation API
    async def prompt(self, text: str | UserMessage, ...) -> Operation: ...
    async def skill(self, skill_name: str, params: dict, ...) -> Operation: ...
    async def task(self, params: TaskParams, ...) -> Operation: ...
    async def shell(self, cmd: str, ...) -> Operation: ...
```

**Session 名字 vs Instance id**:
- Instance id:**URL 主键**(系统生成 ULID)
- Session name:**用户命名**(`default`、`triage-bug-1234`、`review-pr-567`)

### 3.5 Operation(调用)

```python
@dataclass
class Operation:
    id: OperationId                         # 生成的 id
    session_id: SessionId
    type: OperationType                     # prompt|skill|task|shell
    input: OperationInput
    output: OperationOutput | None
    status: OperationStatus
    turns: list[Turn]                       # 内部 LLM round-trip
    cost_usd: float                         # 累计成本
    started_at: datetime
    finished_at: datetime | None
    parent_op_id: OperationId | None        # 父 op(嵌套场景)
```

### 3.6 Turn(LLM 一轮)

```python
@dataclass(frozen=True)
class Turn:
    id: TurnId
    operation_id: OperationId
    request_messages: list[Message]         # 发给 LLM 的
    response: AssistantMessage              # LLM 返回
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]
    usage: PromptUsage                      # tokens in/out
    cost_usd: float
    cache_hit: bool                         # cache 命中?(用于 I-4 验证)
    model: str
    started_at: datetime
    finished_at: datetime
    span_id: str                            # OTel
```

**关键**:Turn **是不可变的**(frozen)。每次 LLM 调用产生一个新 Turn,append-only。

---

## 四、Run vs Dispatch(借鉴 Flue 类型级区分)

来自 `compired_0619_4.md` F-ABS-4:

| 概念 | 适用于 | 标识 |
|------|--------|------|
| **Run** | Workflow(只用于 workflow) | `runId` |
| **Operation** | Agent session 内调用 | `operationId` |
| **Dispatch** | Agent inbound 事件(如 webhook、定时触发) | `dispatchId` |

**类型级区分**:Run、Operation、Dispatch 是不同类型,**不能混用**。

```python
# v6/protocol/identifiers.py
class RunId(NewType('RunId', str)): ...
class OperationId(NewType('OperationId', str)): ...
class DispatchId(NewType('DispatchId', str)): ...

# 编译期防止混淆
def get_run(run_id: RunId) -> Run: ...      # 只接受 RunId
```

---

## 五、不变量(I-1 ~ I-3 在内核层)

### I-1:全文本 / JSON 接口

```python
# 所有原语必须 model_dump_json() 可序列化
# 所有原语必须 model_validate_json() 可反序列化
# 内核**不**包含任何 pickle / 二进制 / proto

import pydantic
class Goal(pydantic.BaseModel, frozen=True):
    ...
```

### I-2:每步必产生 Observation + 更新 Belief

```python
def kernel_loop_step(state: KernelState) -> KernelState:
    action = state.plan.next_pending()
    if action is None:
        return state
    
    observation = state.executor.execute(action)   # I-2 强制
    state.history.append(observation)              # append-only
    
    state.beliefs = update_beliefs(                # I-2 强制
        state.beliefs, observation
    )
    
    return state
```

**禁止**:执行 action 但不产生 observation;更新状态但不通过 belief 路径。

### I-3:可重放 / 可重建

```python
def rebuild_state(checkpoint_id: str) -> KernelState:
    """从 checkpoint + 后续 message log 重建任意时刻的 KernelState。"""
    cp = persistence.load_checkpoint(checkpoint_id)
    state = cp.state
    for msg in bus.log_after(cp.last_msg_id):
        state = apply_message(state, msg)          # 纯函数
    return state
```

---

## 六、内核循环(目标 < 200 行实现)

```python
# v6_kernel.py
async def kernel_loop(
    state: KernelState,
    planner: Planner,
    executor: Executor,
    critic: Critic,
    learner: Learner | None = None,
) -> KernelState:
    """v6 微内核主循环。每一步循环 = 1 次 plan-act-observe-(advise).
    
    Learner 是异步后台,不阻塞主循环(借 v5 §05 R5)。
    """
    iter_budget = state.goal.iteration_budget or DEFAULT_ITERATION_BUDGET
    
    while not goal_achieved(state.goal, state.beliefs):
        if iter_budget <= 0:
            return await escalate_to_human(state, reason="iteration budget exhausted")
        
        if state.cost_so_far >= state.goal.cost_budget_usd:
            return await escalate_to_human(state, reason="cost budget exhausted")
        
        # 1. Critic 提供 advisory(不强制)
        value = await critic.evaluate(state)
        # Planner 自主决定是否采纳
        
        # 2. Planner 规划(可参考 value 但不强制)
        next_action = await planner.next_action(
            goal=state.goal,
            plan=state.plan,
            beliefs=state.beliefs,
            history=state.history,
            advisory=value,                         # 可拒绝
        )
        if next_action is None:
            new_plan = await planner.replan(state.goal, state.beliefs, value)
            state.plan = new_plan
            iter_budget -= 1
            continue
        
        # 3. 执行
        observation = await executor.execute(next_action)
        state.history.append(observation)
        
        # 4. 更新 belief(I-2)
        state.beliefs = await update_beliefs_from_observation(
            state.beliefs, observation
        )
        
        # 5. checkpoint(I-3)
        state.checkpoint_id = await persistence.save_checkpoint(state)
        
        iter_budget -= 1
    
    # 异步通知 Learner(不阻塞)
    if learner is not None:
        await learner.notify_goal_done(state)
    
    return state
```

**关键设计**:
- 内核**只协调** 4 个角色(planner / executor / critic / learner)
- 内核**不**知道任何具体 LLM / 工具 / persistence / sandbox 实现
- 内核**强制** I-1/I-2/I-3
- 内核**自动**管控 iteration budget + cost budget(I-6)
- **不超过 200 行**实施

---

## 七、与 v5 对比(精炼总结)

| 维度 | v5 | v6 |
|------|----|----|
| 抽象层数 | 1 层(5 原语) | 2 层(5 原语 + 5 级运行时)正交 |
| Goal | 不含 budget | 含 cost_budget / iteration_budget |
| Plan | alternatives 内嵌 Plan | alternatives 是 ID 列表 |
| Action | 不含 cost / span | 含 cost / span_id(I-6) |
| Belief | 进 system prompt | 进 user message 或 Compaction |
| Value | 强制 recommendation | advisory + 必需 evidence |
| 运行时 | 无 Operation / Turn | 5 级运行时 |
| Run/Dispatch | 不区分 | 类型级区分 |

---

## 八、内核**不做**的事(继承 v5)

- ❌ **不实现**具体 LLM 接入 → ModelAdapter(§04)
- ❌ **不实现**具体工具 → Tools(§06)
- ❌ **不实现**记忆后端 → MemoryProvider(§04)
- ❌ **不实现**学习算法 → Learner(§07)
- ❌ **不实现** sandbox → SandboxAdapter(§05)
- ❌ **不实现** persistence → PersistenceAdapter(§04)
- ❌ **不实现** channel → ChannelAdapter(§09)

**内核只做 1 件事**:把 Goal 变成 Value。中间 4 步循环由 4 个角色完成,他们的具体实现是可替换的 Adapter。

---

> 下一篇:[02_protocol_io.md](./02_protocol_io.md) — 协议、消息、cache-safe、structured errors
