# 02 · 协议与 IO 抽象(Protocol & IO)

> v6 的协议层强制 **不变量 I-1 / I-4 / I-7**:全文本 + cache sacred + structured errors。
> 消息总线、严格 role alternation、结构化错误层、可重放 trace —— 都在这一章定义。

---

## 一、不变量 I-4 的展开:Prompt Cache Sacred

### 1.1 来源与依据

来自 3 个独立官方源的一致共识(横向佐证):

- **Anthropic 官方**:Anthropic Cookbook prompt caching 节省 90% token([CMP-1/§2.4](../v5/compired_0619.md) + 官方 best practices)
- **Hermes 官方**:AGENTS.md "**Per-conversation prompt caching is sacred**"([CMP-3/§1.8.1](../v5/compired_0619_3.md))
- **Flue 官方**:Compaction 是"唯一允许的 context mutation"([CMP-4/§1.7](../v5/compired_0619_4.md))

### 1.2 v6 的 4 条具体约束

| 编号 | 约束 | 唯一例外 |
|------|------|---------|
| **C4-1** | System prompt 在 session 生命周期内 **byte-stable** | Session 创建时一次性确定 |
| **C4-2** | 不在 mid-conversation 修改过去 context | **Compaction**(详见 §3) |
| **C4-3** | 不在 mid-conversation 切换 toolset | Skill on-demand(详见 §5) |
| **C4-4** | 不在 mid-conversation 重载 memory | MemoryProvider.prefetch 之外 |

加一条 message 层不变量:

| 编号 | 约束 | 来源 |
|------|------|------|
| **C4-5** | 严格 user/assistant role alternation;不能两条同 role 连续;不能中途注入合成 user | Hermes AGENTS.md |

### 1.3 v6 怎么实施

**(a) System prompt builder 锁定在 Session 创建时**

```python
class Session:
    def __init__(self, name: str, env: SessionEnv, harness: Harness):
        # ⚠️ system_prompt 必须在这里一次性构造好
        # ⚠️ 之后**绝不**重新构造
        self._system_prompt_locked: str = build_system_prompt(
            instructions=harness.config.instructions,
            tools=harness.config.tools,            # toolset 在此一次性绑定
            base_skills=harness.config.skills,     # base skills 一次性绑定
            agent_profile=harness.config.profile,
        )
        self._system_prompt_hash: str = sha256(self._system_prompt_locked)
    
    @property
    def system_prompt(self) -> str:
        return self._system_prompt_locked  # 只读
```

**(b) Belief 注入走 user message 前缀,不进 system prompt**

```python
def build_user_message_with_belief_prefix(
    user_text: str,
    relevant_beliefs: list[Belief],
) -> UserMessage:
    """v6 关键设计:Belief 注入 user message,不污染 system prompt。"""
    if not relevant_beliefs:
        return UserMessage(content=user_text)
    
    belief_prefix = "<context>\n"
    for b in relevant_beliefs:
        belief_prefix += f"  <belief confidence={b.confidence}>{b.claim}</belief>\n"
    belief_prefix += "</context>\n\n"
    
    return UserMessage(content=belief_prefix + user_text)
```

**(c) 校验:每条出站 LLM 请求都要 cache-safe check**

```python
def assert_cache_safe(messages: list[Message], session: Session) -> None:
    # C4-1: system prompt 字节稳定
    assert messages[0].role == 'system'
    assert sha256(messages[0].content) == session._system_prompt_hash, \
        "C4-1 violated: system prompt changed mid-conversation"
    
    # C4-5: 严格 alternation
    prev_role = None
    for m in messages[1:]:
        assert m.role in ('user', 'assistant', 'tool')
        if m.role == 'user' and prev_role == 'user':
            raise CacheInvariantViolation("two consecutive user messages")
        if m.role == 'assistant' and prev_role == 'assistant':
            raise CacheInvariantViolation("two consecutive assistant messages")
        prev_role = m.role
```

### 1.4 唯一例外:Compaction

详见 §3。Compaction 是**唯一被允许**修改过去 context 的操作,**且必须 atomic + observable**。

---

## 二、不变量 I-1 的展开:全文本 / JSON 接口

### 2.1 schema 强制(Pydantic strict mode)

```python
import pydantic
from pydantic import ConfigDict

class V6Message(pydantic.BaseModel):
    model_config = ConfigDict(
        strict=True,                # 严格类型
        extra='forbid',             # 未知字段直接报错(借 Flue Valibot)
        frozen=True,                # 不可变
        ser_json_bytes='base64',
    )
    
    id: str                         # ULID
    from_: ComponentId
    to: ComponentId | Literal['bus']
    timestamp: datetime
    type: MessageType
    payload: dict
    parent_id: str | None = None
    thread_id: str | None = None
    goal_id: GoalId | None = None
    trace_id: str                   # I-6: OTel trace ID
    span_id: str                    # I-6: OTel span ID
```

### 2.2 协议版本化

```python
class V6MessageEnvelope(pydantic.BaseModel):
    """所有出入消息总线的消息必须带 envelope。"""
    schema_version: Literal['v6.0', 'v6.1', ...]    # 与 sql migration 一致
    message: V6Message
```

**为什么版本化**:Flue/Hermes 的 schema 都有迁移机制(`compired_0619_2.md` Harness OSS 已到 0151+)。v6 不能假设 schema 永不变。

---

## 三、Compaction(I-4 唯一例外)

### 3.1 设计(借 Flue `compired_0619_4.md` F-CTX-1)

```python
@dataclass(frozen=True)
class CompactionSettings:
    enabled: bool = True
    reserve_tokens: int = 20_000            # context window 留 reserve
    keep_recent_tokens: int = 8_000         # 保留最近 N tokens
    summarizer_model: str | None = None     # 用哪个模型摘要,None=用 session 自己的

def derive_compaction_defaults(model: str) -> CompactionSettings:
    """根据 active model 元数据动态调整 headroom(借 Flue)。
    
    例如:Claude Sonnet 200k → reserve 20k,keep 8k。
          Claude Haiku 100k → reserve 10k,keep 4k。
    """
    meta = MODEL_METADATA[model]
    return CompactionSettings(
        reserve_tokens=int(meta.context_window * 0.10),
        keep_recent_tokens=int(meta.context_window * 0.04),
    )
```

### 3.2 双触发模式

| 触发 | 何时 | 处理 |
|------|------|------|
| **Threshold** | `tokens_used > (context_window - reserve_tokens)` | Compact 后继续,不 retry 上次 |
| **Overflow** | LLM 返回 `context_overflow` error | Compact + auto-retry 上次 turn |

### 3.3 Compact 算法

```python
async def compact(
    session: Session,
    messages: list[Message],
    settings: CompactionSettings,
) -> list[Message]:
    """
    1. 保留 system prompt(C4-1 不变)
    2. 保留最近 N tokens 的 messages
    3. 把中间老 messages 用 LLM 摘要,替换为单条 structured summary
    4. 输出新 messages 列表,保持 role alternation 不变
    """
    # 1. 不动 system
    new_messages = [messages[0]]
    
    # 2. 算出 cutoff 点
    cutoff_idx = compute_cutoff_for_keep_recent(messages, settings)
    
    # 3. 摘要老段
    old_segment = messages[1:cutoff_idx]
    summary = await summarize_segment(old_segment, settings.summarizer_model)
    
    # 4. 用 structured summary 替代,但保持 role alternation
    new_messages.append(UserMessage(
        content=f"<conversation_summary>\n{summary}\n</conversation_summary>"
    ))
    
    # 5. 追加最近段
    recent = messages[cutoff_idx:]
    # ⚠️ 若 recent 第一条是 user,可能与上面 summary 的 user 连续 → 跳过 alternation check 重写
    new_messages.extend(recent)
    
    # 6. 严格校验
    assert_cache_safe(new_messages, session)
    
    return new_messages
```

### 3.4 Compaction Observability

每次 Compaction 必须 emit:
- `compaction.triggered` event(threshold / overflow)
- `compaction.tokens_before` / `tokens_after`
- `compaction.duration_ms`
- `compaction.summary_quality_score`(LLM-judge)

---

## 四、消息总线协议(继承 v5 §02 + 精炼)

### 4.1 V6 Message 类型(扩展 v5)

```python
class MessageType(str, Enum):
    # Goal / Plan / Action(v5)
    GOAL_CREATE = 'goal.create'
    GOAL_UPDATE = 'goal.update'
    GOAL_ACHIEVE = 'goal.achieve'
    GOAL_FAIL = 'goal.fail'
    PLAN_CREATE = 'plan.create'
    PLAN_UPDATE = 'plan.update'
    PLAN_REPLAN = 'plan.replan'
    ACTION_REQUEST = 'action.request'
    ACTION_GRANT = 'action.grant'
    ACTION_DENY = 'action.deny'
    ACTION_EXECUTE = 'action.execute'
    ACTION_COMPLETE = 'action.complete'
    # Observation / Belief(v5)
    OBSERVATION_REPORT = 'observation.report'
    BELIEF_ASSERT = 'belief.assert'
    BELIEF_UPDATE = 'belief.update'
    BELIEF_RETRACT = 'belief.retract'
    # Value(v5)
    VALUE_EVALUATE = 'value.evaluate'
    VALUE_RECOMMEND = 'value.recommend'
    # Human(v5)
    HUMAN_REQUEST = 'human.request'
    HUMAN_RESPOND = 'human.respond'
    HUMAN_INTERRUPT = 'human.interrupt'
    HUMAN_HINT = 'human.hint'
    # Learner(v5)
    LEARNER_SKILL_EXTRACT = 'learner.skill_extract'
    LEARNER_BELIEF_UPDATE = 'learner.belief_update'
    LEARNER_REFLECTION = 'learner.reflection'
    # Checkpoint(v5)
    CHECKPOINT_SAVE = 'checkpoint.save'
    CHECKPOINT_LOAD = 'checkpoint.load'
    # v6 新增 —— 运行时层
    SESSION_OPEN = 'session.open'
    SESSION_CLOSE = 'session.close'
    OPERATION_START = 'operation.start'
    OPERATION_END = 'operation.end'
    TURN_START = 'turn.start'
    TURN_END = 'turn.end'
    # v6 新增 —— Workflow
    RUN_START = 'run.start'
    RUN_END = 'run.end'
    DISPATCH_RECEIVED = 'dispatch.received'
    # v6 新增 —— Compaction
    COMPACTION_TRIGGERED = 'compaction.triggered'
    COMPACTION_COMPLETED = 'compaction.completed'
    # v6 新增 —— Cost / OTel
    COST_USAGE = 'cost.usage'
    BUDGET_EXHAUSTED = 'budget.exhausted'
```

### 4.2 总线实现(继承 v5 + 双后端)

```python
class MessageBus(Protocol):
    async def publish(self, msg: V6Message) -> None: ...
    async def subscribe(self, component: ComponentId, handler: Callable) -> None: ...
    async def replay_from(self, msg_id: str) -> AsyncIterator[V6Message]: ...

class InMemoryBus(MessageBus): ...      # 单机
class RedisBus(MessageBus): ...         # 多机(借 Harness OSS 模式)

# 配置切换:
# .env 不放 BUS_BACKEND(这是行为配置,不是 secret)
# config.yaml:
#   bus:
#     backend: redis
#     redis_url: redis://...
```

### 4.3 单向数据流(继承 v5)

```
[Human/Channel] ──goal.create──> [Planner] ──plan.create──> [Executor] ──action.execute──> [Tools]
                                      ▲                                                          │
                                      │ value.evaluate(advisory)                                 │
                                      └────────────── [Critic] <─── observation.report ─────────┘
```

---

## 五、Skill on-demand(I-4 关键设计)

### 5.1 问题

v5 §06 设计的 Skill Library 假设"所有 skill 在 session 启动时全部可见"。

但 [CMP-3 H-HE-3] / [CMP-4 SKILL.md import] 指出:**所有 skill description 进 system prompt = system prompt 膨胀 + cache 失效风险**。

### 5.2 v6 方案:三级加载

| 级别 | 何时加载 | 进 cache? |
|------|---------|----------|
| **L1 always-on**(用户在 profile 配置) | Session 启动 | ✅ 进 system prompt(对话期不变) |
| **L2 model-invocable**(skill description 进 system prompt) | Session 启动 | ✅ 进 system prompt |
| **L3 manual-only**(用户 `/skill name` 触发) | 触发时,作为 user message | ❌ 不在 system prompt |

**关键**:加 / 减 skill 的命令(`/skill install foo` 等)默认 **deferred invalidation** —— 改在**下一 session** 生效,不破当前 cache。`--now` 选项立即生效(承担 cache 失效成本)。

---

## 六、不变量 I-7 的展开:Structured Errors

### 6.1 设计(借 Flue `compired_0619_4.md` F-ENG-1)

```python
# v6/protocol/errors.py
class V6Error(Exception):
    """所有 v6 错误的基类。"""
    code: str                           # 机器可读 ID
    details: dict                       # machine-readable structured
    dev: str | None = None              # 开发者指导,filesystem paths 等
    
    def __init__(self, message: str, *, details: dict | None = None, dev: str | None = None):
        super().__init__(message)
        self.details = details or {}
        self.dev = dev
    
    def to_dict(self) -> dict:
        # ⚠️ message 不进序列化 API,只有 code + details
        # message 给人看,details 给程序看
        return {
            'code': self.code,
            'details': self.details,
        }


# 具体错误
class GoalAlreadyAchievedError(V6Error):
    code = 'GOAL_ALREADY_ACHIEVED'

class IterationBudgetExhaustedError(V6Error):
    code = 'BUDGET_ITERATION_EXHAUSTED'

class CostBudgetExhaustedError(V6Error):
    code = 'BUDGET_COST_EXHAUSTED'

class CacheInvariantViolation(V6Error):
    code = 'CACHE_INVARIANT'

class ContextOverflowError(V6Error):
    code = 'CONTEXT_OVERFLOW'

class SandboxUnreachableError(V6Error):
    code = 'SANDBOX_UNREACHABLE'

# ... 等等,所有 errors 集中在一个文件
```

### 6.2 测试纪律

```python
# ✅ 正确:断言 class + details
def test_iteration_budget():
    with pytest.raises(IterationBudgetExhaustedError) as exc:
        kernel_loop(state_with_low_budget, ...)
    assert exc.value.details['budget_remaining'] == 0

# ❌ 错误:断言 message string
def test_iteration_budget_bad():
    with pytest.raises(Exception) as exc:
        kernel_loop(state_with_low_budget, ...)
    assert "iteration budget" in str(exc.value)  # ❌ message 不是 API!
```

### 6.3 错误分类器(借 Hermes `agent/error_classifier.py`)

```python
class ErrorCategory(str, Enum):
    TRANSIENT = 'transient'              # 网络抖动等,可 retry
    PERMANENT = 'permanent'              # auth 失败等,不可 retry
    RATE_LIMIT = 'rate_limit'            # 限流,backoff retry
    BUDGET = 'budget'                    # 预算耗尽,escalate
    INVARIANT = 'invariant'              # 违反不变量,panic + log
    USER = 'user'                        # 用户输入错,return to user

def classify(err: V6Error) -> ErrorCategory:
    if isinstance(err, (CacheInvariantViolation,)):
        return ErrorCategory.INVARIANT
    if isinstance(err, (IterationBudgetExhaustedError, CostBudgetExhaustedError)):
        return ErrorCategory.BUDGET
    if isinstance(err, RateLimitError):
        return ErrorCategory.RATE_LIMIT
    # ...
```

---

## 七、不变量 I-3 的展开:可重放

### 7.1 Append-only message log

```python
class AppendOnlyLog(Protocol):
    async def append(self, msg: V6Message) -> None: ...
    async def read_from(self, msg_id: str, limit: int = 100) -> list[V6Message]: ...
    async def read_thread(self, thread_id: str) -> AsyncIterator[V6Message]: ...

# 实现:JSONL 文件 + SQL index
# 配置切换 backend 通过 PersistenceAdapter(I-5)
```

### 7.2 Checkpoint 模式

```python
class Checkpoint(pydantic.BaseModel, frozen=True):
    id: str
    thread_id: str
    msg_id_at: str                       # 这个 checkpoint 在 msg_id 时刻
    state_snapshot: bytes                # gzip(json) 完整状态
    created_at: datetime
    schema_version: str

async def save_checkpoint(state: KernelState) -> Checkpoint:
    cp = Checkpoint(
        id=ulid(),
        thread_id=state.thread_id,
        msg_id_at=state.last_msg_id,
        state_snapshot=gzip_json(state.model_dump()),
        created_at=datetime.utcnow(),
        schema_version=CURRENT_SCHEMA_VERSION,
    )
    await persistence.save_checkpoint(cp)
    return cp

async def rebuild(checkpoint_id: str) -> KernelState:
    cp = await persistence.load_checkpoint(checkpoint_id)
    state = KernelState.model_validate(json.loads(gunzip(cp.state_snapshot)))
    
    # 重放从 checkpoint 之后的所有 message
    async for msg in bus.read_from(cp.msg_id_at):
        state = apply_message(state, msg)            # 纯函数
    
    return state
```

### 7.3 假设分析("如果当时选了 B 不是 A")

```python
async def what_if(
    checkpoint_id: str,
    counterfactual_action: Action,
) -> KernelState:
    """假设分析:从 checkpoint 出发,如果选了不同 action 会怎样。
    
    v5 设计目标 §02。v6 实施。
    """
    state = await rebuild(checkpoint_id)
    state = override_next_action(state, counterfactual_action)
    return await kernel_loop(state, ...)
```

---

## 八、不变量 I-6 的展开:OTel + Cost

### 8.1 OTel 自动 span(每个 Operation/Turn)

```python
from opentelemetry import trace
tracer = trace.get_tracer('v6')

async def execute_operation(op: Operation) -> Operation:
    with tracer.start_as_current_span(
        'v6.operation',
        attributes={
            'v6.operation.id': op.id,
            'v6.operation.type': op.type,
            'v6.session.name': op.session_name,
            'v6.agent.name': op.agent_name,
        },
    ) as span:
        op.span_id = span.get_span_context().span_id
        # ... 执行 ...
        span.set_attribute('v6.operation.cost_usd', op.cost_usd)
        span.set_attribute('v6.operation.tokens_in', sum(t.usage.tokens_in for t in op.turns))
        span.set_attribute('v6.operation.tokens_out', sum(t.usage.tokens_out for t in op.turns))
```

### 8.2 Cost 累积

```python
@dataclass
class CostTracker:
    """每个 Session / Goal / Operation 累积 cost。"""
    session_cost: float = 0.0
    goal_cost: float = 0.0
    operation_cost: float = 0.0
    
    def add_turn(self, turn: Turn) -> None:
        self.session_cost += turn.cost_usd
        self.goal_cost += turn.cost_usd
        self.operation_cost += turn.cost_usd
```

### 8.3 Budget exhausted 触发

```python
async def check_budget(state: KernelState) -> None:
    if state.goal.cost_budget_usd is not None:
        if state.cost_tracker.goal_cost >= state.goal.cost_budget_usd:
            await bus.publish(V6Message(
                type=MessageType.BUDGET_EXHAUSTED,
                payload={'budget_type': 'cost', 'limit': state.goal.cost_budget_usd},
            ))
            raise CostBudgetExhaustedError(
                f"goal cost budget {state.goal.cost_budget_usd} exhausted",
                details={'goal_id': state.goal.id, 'cost_so_far': state.cost_tracker.goal_cost},
            )
```

---

## 九、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Belief 注入 | system prompt / user message / Compaction summary | **user message + Compaction summary** | I-4 cache sacred |
| Skill 加载 | 全 loaded / on-demand / 混合三级 | **混合三级** | I-4 + 用户灵活性 |
| Compaction summarizer | session model / 专用小模型 / 配置 | **配置(默认 session model)** | 灵活;某些场景 Haiku 摘要省钱 |
| Bus backend | 只 in-mem / 只 redis / 双后端 | **双后端 + adapter** | I-5 全 adapter 化 |
| Error message | 是 API / 不是 API | **不是 API**(只 code+details) | F-ENG-1 |
| Checkpoint format | json / gzip-json / proto | **gzip-json** | I-1 全文本兼容,size 合理 |
| What-if 假设分析 | 实现 / 不实现 | **实现**(借 v5 §02) | v5 独立价值 |

---

> 下一篇:[03_agent_workflow.md](./03_agent_workflow.md) — Agent ⊥ Workflow 平行范式
