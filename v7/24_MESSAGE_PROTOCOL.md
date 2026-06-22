# 24 · V7MP 消息协议(Message Protocol)

> v7 消息协议 = V6MP 扩展 + 50+ 消息类型 + I-6 OTel + 结构化错误。

---

## 一、V7MP 概览

### 1.1 设计原则

- **I-1 全文本**:所有消息 JSON
- **类型化**:每种消息 type
- **Schema 严格**:Pydantic strict
- **可版本化**:schema_version envelope
- **可追踪**:OTel trace ID 内嵌

### 1.2 与 V6MP 差异

| 维度 | V6MP | V7MP |
|------|------|------|
| 消息类型数 | 25 | **50+** |
| Schema 版本 | v6.0 | v7.0+ |
| OTel trace | 内嵌 | 强制 |
| Constraint messages | 无 | 7 种 |
| Contract messages | 无 | 5 种 |
| Multi-agent messages | 无 | 10 种 |

---

## 二、消息 Envelope

```python
class V7Message(BaseModel):
    """v7 消息。"""
    
    model_config = ConfigDict(
        strict=True,
        extra='forbid',
        frozen=True,                      # 不可变(append-only)
    )
    
    id: str                             # ULID
    timestamp: datetime
    from_: ComponentId
    to: ComponentId | Literal['bus']
    type: MessageType
    payload: dict                       # 类型特定
    
    # 关联
    thread_id: str | None
    parent_id: str | None
    goal_id: GoalId | None
    
    # 可观测(I-6)
    trace_id: str                       # OTel trace
    span_id: str                        # OTel span
    
    # 版本
    schema_version: str = 'v7.0'

class V7Envelope(BaseModel):
    """v7 消息信封。"""
    schema_version: Literal['v7.0', 'v7.1', ...]
    message: V7Message
```

---

## 三、50+ 消息类型

### 3.1 Goal / Plan / Action 类(继承 v6)

```python
class MessageType(str, Enum):
    # Goal
    GOAL_CREATE = 'goal.create'
    GOAL_UPDATE = 'goal.update'
    GOAL_ACHIEVE = 'goal.achieve'
    GOAL_FAIL = 'goal.fail'
    GOAL_ABANDON = 'goal.abandon'
    
    # Plan
    PLAN_CREATE = 'plan.create'
    PLAN_REPLAN = 'plan.replan'
    PLAN_APPROVE = 'plan.approve'
    
    # Action
    ACTION_REQUEST = 'action.request'
    ACTION_GRANT = 'action.grant'
    ACTION_DENY = 'action.deny'
    ACTION_EXECUTE = 'action.execute'
    ACTION_COMPLETE = 'action.complete'
    ACTION_FAIL = 'action.fail'
    
    # Observation
    OBSERVATION_REPORT = 'observation.report'
```

### 3.2 Belief / Value 类(继承 v6)

```python
    # Belief
    BELIEF_ASSERT = 'belief.assert'
    BELIEF_UPDATE = 'belief.update'
    BELIEF_RETRACT = 'belief.retract'
    BELIEF_DECAY = 'belief.decay'                  # v7 新增
    
    # Value
    VALUE_EVALUATE = 'value.evaluate'
    VALUE_RECOMMEND = 'value.recommend'
```

### 3.3 Runtime 类(继承 v6 + 增强)

```python
    # Runtime
    SESSION_OPEN = 'session.open'
    SESSION_CLOSE = 'session.close'
    OPERATION_START = 'operation.start'
    OPERATION_END = 'operation.end'
    TURN_START = 'turn.start'
    TURN_END = 'turn.end'
    
    # Workflow
    RUN_START = 'run.start'
    RUN_END = 'run.end'
    DISPATCH_RECEIVED = 'dispatch.received'
    
    # Supervisor (v7 新增)
    SUPERVISOR_REGISTER = 'supervisor.register'
    SUPERVISOR_OBSERVATION = 'supervisor.observation'
    SUPERVISOR_VIOLATION = 'supervisor.violation'
    SUPERVISOR_ESCALATION = 'supervisor.escalation'
    
    # Compaction
    COMPACTION_TRIGGERED = 'compaction.triggered'
    COMPACTION_COMPLETED = 'compaction.completed'
```

### 3.4 v7 新增:Request / Constraint / Contract

```python
    # Request (v7)
    REQUEST_CREATE = 'request.create'
    REQUEST_ACCEPT = 'request.accept'
    REQUEST_REJECT = 'request.reject'
    
    # Constraint (v7)
    CONSTRAINT_DECLARE = 'constraint.declare'
    CONSTRAINT_ACTIVATE = 'constraint.activate'
    CONSTRAINT_VIOLATED = 'constraint.violated'
    CONSTRAINT_RESOLVED = 'constraint.resolved'
    CONSTRAINT_EXPIRED = 'constraint.expired'
    CONSTRAINT_SUPERSEDED = 'constraint.superseded'
    CONSTRAINT_PROPAGATION = 'constraint.propagation'  # I-12
    
    # Contract (v7)
    CONTRACT_PROPOSE = 'contract.propose'
    CONTRACT_NEGOTIATE = 'contract.negotiate'
    CONTRACT_ACCEPT = 'contract.accept'
    CONTRACT_BREACH = 'contract.breach'
    CONTRACT_FULFILLED = 'contract.fulfilled'
    CONTRACT_TERMINATED = 'contract.terminated'
```

### 3.5 v7 新增:Multi-Agent 协议

```python
    # Contract Net
    CNP_ANNOUNCEMENT = 'cnp.announcement'
    CNP_BID = 'cnp.bid'
    CNP_AWARD = 'cnp.award'
    CNP_REJECT = 'cnp.reject'
    
    # Auction
    AUCTION_START = 'auction.start'
    AUCTION_BID = 'auction.bid'
    AUCTION_END = 'auction.end'
    AUCTION_RESULT = 'auction.result'
    
    # Consensus
    CONSENSUS_PROPOSE = 'consensus.propose'
    CONSENSUS_VOTE = 'consensus.vote'
    CONSENSUS_COMMIT = 'consensus.commit'
    CONSENSUS_ABORT = 'consensus.abort'
    
    # Deadlock / Race (v7)
    DEADLOCK_DETECTED = 'deadlock.detected'
    DEADLOCK_RECOVERY = 'deadlock.recovery'
    RACE_DETECTED = 'race.detected'
    RACE_RESOLVED = 'race.resolved'
```

### 3.6 v7 新增:Task Lifecycle

```python
    # Task lifecycle
    TASK_DECLARE = 'task.declare'
    TASK_PLAN = 'task.plan'
    TASK_READY = 'task.ready'
    TASK_START = 'task.start'
    TASK_PAUSE = 'task.pause'
    TASK_RESUME = 'task.resume'
    TASK_VERIFY = 'task.verify'
    TASK_REPLAN = 'task.replan'
    TASK_COMPLETE = 'task.complete'
    TASK_FAIL = 'task.fail'
    TASK_ABANDON = 'task.abandon'
```

### 3.7 通用类

```python
    # Cost / Budget
    COST_USAGE = 'cost.usage'
    BUDGET_EXHAUSTED = 'budget.exhausted'
    BUDGET_WARNING = 'budget.warning'
    
    # Learning
    LEARNER_SKILL_EXTRACT = 'learner.skill_extract'
    LEARNER_REFLECTION = 'learner.reflection'
    LEARNER_BELIEF_UPDATE = 'learner.belief_update'
    
    # Checkpoint
    CHECKPOINT_SAVE = 'checkpoint.save'
    CHECKPOINT_LOAD = 'checkpoint.load'
    
    # Human
    HUMAN_REQUEST = 'human.request'
    HUMAN_RESPOND = 'human.respond'
    HUMAN_INTERRUPT = 'human.interrupt'
    HUMAN_HINT = 'human.hint'
```

---

## 四、消息 Payload Schema

### 4.1 Goal.Create

```python
class GoalCreatePayload(BaseModel):
    """goal.create payload。"""
    
    goal: Goal                          # 完整 Goal 对象
    request_id: RequestId | None        # 若来自 Request
    initial_beliefs: list[BeliefId]     # 初始 belief 集合
    constraints: list[ConstraintId]     # 关联约束
```

### 4.2 Constraint.Violated

```python
class ConstraintViolatedPayload(BaseModel):
    """constraint.violated payload。"""
    
    constraint_id: ConstraintId
    belief_change_id: BeliefChangeId    # 触发的 belief change
    violation_reason: str
    severity: Literal['low', 'medium', 'high', 'critical']
    file_line_evidence: list[FileLineEvidence]
    
    # 响应选项
    resolution_options: list[ResolutionOption]
```

### 4.3 Supervisor.Observation

```python
class SupervisorObservationPayload(BaseModel):
    """supervisor.observation payload。"""
    
    supervisor_id: SupervisorId
    check_id: str
    
    violation: SupervisorViolation | None
    
    # 时间
    timestamp: datetime
    
    # 元数据
    monitoring_strategy: Literal['passive', 'active', 'invasive']
    action_taken: ViolationResponseAction | None
```

### 4.4 Consensus.Commit

```python
class ConsensusCommitPayload(BaseModel):
    """consensus.commit payload。"""
    
    consensus_id: ConsensusId
    decision_record: DecisionRecord
    
    # 共识元数据
    term: int                          # Raft term
    log_index: int                     # Log index
    leader_id: AgentId
    
    # 投票统计
    votes_for: int
    votes_against: int
    votes_abstain: int
    total_voters: int
```

---

## 五、消息总线

### 5.1 双 Backend

```python
class MessageBus(Protocol):
    """v7 消息总线抽象。"""
    
    async def publish(self, msg: V7Message) -> None: ...
    async def subscribe(self, component: ComponentId, handler: Callable) -> None: ...
    async def replay_from(self, msg_id: str) -> AsyncIterator[V7Message]: ...

class InMemoryBus(MessageBus):
    """单机 in-memory 实现。"""
    ...

class RedisBus(MessageBus):
    """多机 Redis 实现(借 Harness OSS)。"""
    ...
```

### 5.2 顺序保证

| 顺序 | 实施 |
|------|------|
| FIFO | 同一 sender 内消息顺序 |
| Causal | 矢量时钟 |
| Total | Raft seq |

### 5.3 持久化

```python
class MessageStore:
    """v7 消息存储(append-only)。"""
    
    async def append(self, msg: V7Message) -> None:
        """追加消息。"""
        # 1. 签名
        msg.signature = sign(msg.model_dump_json())
        
        # 2. Append
        await self.write(msg)
        
        # 3. 索引
        await self.index(msg)
```

---

## 六、消息可靠性

### 6.1 至少一次 + 幂等性

v7 用"至少一次"语义 + receiver 幂等:

```python
async def publish_with_retry(
    self,
    msg: V7Message,
    max_retries: int = 3,
) -> None:
    """至少一次发布。"""
    
    for attempt in range(max_retries):
        try:
            await self.publish(msg)
            return
        except Exception:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)
```

### 6.2 消息去重

```python
def is_duplicate(self, msg_id: str) -> bool:
    """检查消息是否重复。"""
    return msg_id in self.processed_message_ids
```

---

## 七、Schema 迁移

### 7.1 版本兼容性

```python
class V7MessageMigrator:
    """v7 消息 schema 迁移。"""
    
    MIGRATIONS = {
        ('v7.0', 'v7.1'): migrate_v70_to_v71,
        ('v7.1', 'v7.2'): migrate_v71_to_v72,
    }
    
    async def migrate(self, msg: dict, target_version: str) -> dict:
        """迁移消息 schema。"""
        
        current_version = msg['schema_version']
        
        while current_version != target_version:
            key = (current_version, next_version(current_version))
            if key not in self.MIGRATIONS:
                raise MigrationError(f'no migration from {current_version}')
            msg = self.MIGRATIONS[key](msg)
            current_version = next_version(current_version)
        
        return msg
```

---

## 八、安全

### 8.1 消息加密

```python
class SecureMessageBus(MessageBus):
    """加密消息总线。"""
    
    async def publish(self, msg: V7Message) -> None:
        # 1. 加密 payload
        encrypted_payload = encrypt(msg.payload, key=session_key)
        
        # 2. 创建 envelope
        envelope = SecureEnvelope(
            message_id=msg.id,
            encrypted_payload=encrypted_payload,
            iv=generate_iv(),
            signature=sign(encrypted_payload),
        )
        
        await self.bus.publish(envelope)
    
    async def subscribe(self, component: ComponentId, handler: Callable) -> None:
        async def decrypted_handler(envelope: SecureEnvelope):
            payload = decrypt(envelope.encrypted_payload, key=session_key)
            await handler(payload)
        
        await self.bus.subscribe(component, decrypted_handler)
```

### 8.2 认证

```python
class AuthenticatedMessage(BaseModel):
    """认证消息。"""
    
    message: V7Message
    sender_signature: str
    sender_public_key: str
    timestamp: datetime
    
    def verify(self) -> bool:
        """验证发送者。"""
        return verify_signature(
            self.message.model_dump_json(),
            self.sender_signature,
            self.sender_public_key,
        )
```

---

## 九、与其他组件集成

| 组件 | 集成 |
|------|------|
| Kernel | 主消息发布者 |
| Planner / Executor / Critic | 订阅相关消息 |
| Supervisor | 订阅 + publish observation |
| Persistence | append 到 message log |
| OTel | 每个消息带 trace_id |

---

## 十、案例

```python
# Goal 完成
await bus.publish(V7Message(
    id=ulid(),
    type=MessageType.GOAL_ACHIEVE,
    from_=kernel_id,
    to='bus',
    payload=GoalAchievePayload(
        goal_id='g_001',
        success=True,
        final_cost_usd=8.5,
        duration_seconds=1800,
    ),
    trace_id=current_trace_id,
    span_id=current_span_id,
))

# Constraint Violation
await bus.publish(V7Message(
    id=ulid(),
    type=MessageType.CONSTRAINT_VIOLATED,
    from_=supervisor_id,
    to='bus',
    payload=ConstraintViolatedPayload(
        constraint_id='c_001',
        belief_change_id='bc_001',
        violation_reason='response length exceeded',
        severity='medium',
        file_line_evidence=[
            FileLineEvidence(
                file='output.json',
                line=42,
                snippet='...',
                interpretation='response too long',
            ),
        ],
    ),
    trace_id=trace_id,
    span_id=span_id,
))
```

---

## 十一、反思

**反思 1**:消息数量
- 50+ 类型可能过多
- v7 允许子类化定制

**反思 2**:性能
- 每个消息序列化有开销
- v7 用 binary 序列化(可选)

**反思 3**:一致性
- 跨进程消息可能乱序
- v7 用矢量时钟 + Raft seq

**反思 4**:历史兼容
- Schema 演进需谨慎
- v7 用 migration tool

---

> **下一篇**:[25_STRUCTURED_ERRORS.md](./25_STRUCTURED_ERRORS.md) — 结构化错误