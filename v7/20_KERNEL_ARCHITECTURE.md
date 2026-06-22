# 20 · 微内核架构 v7(Kernel Architecture)

> v7 微内核继承 v6 的 5 原语 + 5 级运行时,新增 **3 个原语**(Request / Constraint / Contract)和 **监督者接口**。
> 微内核 ≤ 5500 行(略增,因为新原语)。

---

## 一、与 v6 的差异

| 维度 | v6 | v7 |
|------|----|----|
| 原语数 | 5(Goal/Plan/Action/Observation/Belief/Value) | **8**(新增 Request/Constraint/Contract) |
| 运行时层 | 5 级 | 5 级 + **Supervisor** |
| 内核循环 | 单 Planner/Executor/Critic | + **Monitor**(监督者) |
| 不变量 | 7 条 | 12 条 |
| 任务管控 | Critic advisory | + **Supervisor authority** |

---

## 二、8 个原语(v7)

### 2.1 继承 v6 的 5 原语

```python
# 完整定义见 [v6/01_microkernel.md §2](../v6/01_microkernel.md)
# 这里只列 v7 改动

@dataclass
class Goal:                     # + cost_budget_usd, deadline, workflow_or_agent, constraint_refs
    ...

@dataclass
class Plan:                      # + alternatives(IDs), created_by
    ...

@dataclass
class Action:                    # + parent_operation_id, cost_usd, span_id, supervisor_id
    ...

@dataclass
class Observation:               # + persisted_attachments
    ...

@dataclass
class Belief:                    # + pinned, provenance, embedded_vector_id
    ...

@dataclass
class Value:                     # + is_advisory=True, file_line_evidence
    ...
```

### 2.2 v7 新增的 3 原语

#### Request(请求)

```python
@dataclass(frozen=True)
class Request:
    """v7 请求原语:用户/系统发起的请求。
    
    与 Goal 的区别:Request 是"想要什么",Goal 是"承诺达成"。
    Request 可能被拒绝(资源/权限/伦理),Goal 一旦接受必须尝试。
    """
    id: RequestId
    description: str
    requester: ComponentId                     # user / system / agent
    intent_parse: IntentNode | None            # 意图解析结果
    constraints: list[ConstraintId]             # 关联约束
    deadline: datetime | None
    priority: float                            # 0.0-1.0
    created_at: datetime
    
    # 处理状态
    status: RequestStatus                      # pending|accepted|rejected|in_progress|completed|failed
    rejection_reason: str | None
    accepted_as_goal_id: GoalId | None
```

#### Constraint(约束) - first-class

```python
@dataclass
class Constraint:
    """v7 约束原语:first-class 表示。
    
    v6 中约束是隐式的(藏在 Goal/Belief 里),v7 显式化。
    支持形式化约束(详见 [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md))
    """
    id: ConstraintId
    type: ConstraintType                       # boolean / predicate / temporal / preference
    scope: ConstraintScope                     # global/session/goal/operation
    formal: FormalSpec | None
    
    description: str                            # 自然语言
    examples: list[str]                         # 正例
    
    # 状态
    state: ConstraintState                     # declared/active/violated/resolved/expired/superseded
    state_history: list[StateTransition]
    
    # 来源
    source: ConstraintSource
    provenance: Literal['user', 'agent', 'system']
    
    # 元数据
    priority: float
    confidence: float
    pinned: bool
    
    # 时间
    created_at: datetime
    last_evaluated_at: datetime | None
    expires_at: datetime | None
    
    # 监控
    monitor: MonitorConfig | None
    
    # 验证
    verification_method: VerificationMethod
    acceptance_criteria: list[AcceptanceCriterion]
    
    # 违反记录
    violations: list[ConstraintViolation]
    
    # 依赖(I-12 传播)
    depends_on: list[ConstraintId]
```

#### Contract(契约)

```python
@dataclass(frozen=True)
class Contract:
    """v7 契约原语:Agent 之间的承诺。
    
    解决多 Agent 协作中的"承诺-履行"问题。
    """
    id: ContractId
    parties: list[AgentId]                      # 签约方
    terms: list[ContractTerm]                   # 条款
    
    # 时序
    created_at: datetime
    expires_at: datetime
    
    # 状态
    status: ContractStatus                     # proposed|negotiating|active|fulfilled|breached|terminated
    
    # 履行
    fulfilled_by: list[PartyId]
    breach_history: list[ContractBreach]
    
    # 形式化
    formal: ContractFormalSpec | None           # TLA+ / Alloy
```

### 2.3 原语关系图

```
        Request
          ↓ accepted_as
        Goal ──→ Plan ──→ Action ──→ Observation
          │       │         │              │
          │       │         │              ↓
          │       │         │          Update Belief
          │       │         │
          │       │         └──→ Span (OTel)
          │       │
          │       └──→ Alternative Plans (IDs)
          │
          └──→ Constraints (req → const propagation)
                    │
                    └──→ Contract (cross-agent commitment)
                              │
                              └──→ Value (evaluation)
```

---

## 三、5 级运行时 + Supervisor(继承 + 扩展 v6)

### 3.1 v7 6 级

```
Agent (代码模块)
  └ AgentInstance (URL id)
       └ Harness (运行时环境)
            └ Session (会话)
                 └ Operation (调用)
                      └ Turn (LLM 一轮)

**+ Supervisor (独立监督)**
  Supervisor 是平行于 Agent 的独立组件,可监控多个 Agent
```

### 3.2 Supervisor 定义

```python
class Supervisor:
    """v7 监督者:独立于 Agent 的监督组件。
    
    哲学 11:监督者不可缺。
    设计:Supervisor 与被监督 Agent 是不同 LLM instance。
    """
    id: SupervisorId
    
    # 监督对象
    supervised_agents: list[AgentInstanceId]
    
    # 监督策略
    monitoring_strategy: Literal['passive', 'active', 'invasive']
    
    # 监督频率
    monitoring_interval_seconds: float
    
    # 检查项
    checks: list[SupervisorCheck]                # 详见 §5
    
    # 异常响应
    on_violation: ViolationResponse
    
    # 状态
    observations: list[SupervisorObservation]
    
    # OTel
    span_id: str
    
    # 升级路径
    escalation_chain: list[ComponentId]          # supervisor → user / senior_supervisor
```

### 3.3 监督策略

| 策略 | 描述 | 成本 | 适用 |
|------|------|------|------|
| **passive** | 只记录,不打断 | 低 | 高频低风险任务 |
| **active** | 关键节点检查 | 中 | 标准任务 |
| **invasive** | 每 Operation 检查 | 高 | 关键 / 高风险任务 |

---

## 四、内核循环 v7(< 250 行)

### 4.1 主循环

```python
async def kernel_loop_v7(
    state: KernelState,
    planner: Planner,
    executor: Executor,
    critic: Critic,
    learner: Learner | None = None,
    supervisor: Supervisor | None = None,           # v7 新增
) -> KernelState:
    """v7 微内核主循环。
    
    与 v6 区别:
    - 增加 supervisor 监督
    - 增加 constraint propagation
    - 增加 invariant checks(I-8 ~ I-12)
    """
    
    iter_budget = state.goal.iteration_budget or DEFAULT_ITERATION_BUDGET
    
    while not goal_achieved(state.goal, state.beliefs):
        # === v7 增强 ===
        # 1. 监督者监控(若启用)
        if supervisor:
            violation = await supervisor.monitor(state)
            if violation:
                await handle_supervisor_violation(violation, state)
        
        # 2. Invariant checks(I-9 liveness)
        assert_task_liveness(state)
        
        # 3. Budget check(I-6 cost)
        if state.cost_so_far >= state.goal.cost_budget_usd:
            return await escalate_to_human(state, reason="cost budget exhausted")
        
        # === v6 原有 ===
        # 4. Critic advisory
        value = await critic.evaluate(state)
        
        # 5. Planner 决策(可拒绝 critic)
        next_action = await planner.next_action(
            goal=state.goal,
            plan=state.plan,
            beliefs=state.beliefs,
            history=state.history,
            advisory=value,
            constraints=state.constraints,           # v7: 传入约束
        )
        
        if next_action is None:
            # Replan
            new_plan = await planner.replan(state.goal, state.beliefs, value, state.constraints)
            state.plan = new_plan
            iter_budget -= 1
            continue
        
        # 6. Policy check(执行前)
        policy_result = policy_engine.evaluate(next_action, state.context)
        if not policy_result.allowed:
            return await escalate_for_approval(policy_result, state)
        
        # 7. 执行
        observation = await executor.execute(next_action)
        state.history.append(observation)
        
        # 8. 更新 Belief (I-2)
        state.beliefs = await update_beliefs_from_observation(
            state.beliefs, observation
        )
        
        # 9. Constraint propagation (I-12)
        if observation.affects_constraints:
            await propagate_constraints(BeliefChange.from_observation(observation))
        
        # 10. Checkpoint (I-3)
        state.checkpoint_id = await persistence.save_checkpoint(state)
        
        iter_budget -= 1
    
    if learner:
        await learner.notify_goal_done(state)
    
    return state
```

### 4.2 监督者调用

```python
async def supervisor_monitor_loop(
    supervisor: Supervisor,
    state: KernelState,
) -> SupervisorObservation | None:
    """监督者监控循环。"""
    
    for check in supervisor.checks:
        result = await check.evaluate(state)
        
        if result.violation:
            # 记录
            observation = SupervisorObservation(
                supervisor_id=supervisor.id,
                check_id=check.id,
                violation=result.violation,
                timestamp=utcnow(),
            )
            supervisor.observations.append(observation)
            
            # 响应
            if supervisor.monitoring_strategy == 'invasive':
                # 立即响应
                return observation
    
    return None

async def handle_supervisor_violation(
    violation: SupervisorObservation,
    state: KernelState,
) -> None:
    """处理监督者违规。"""
    
    response = supervisor.on_violation
    
    if response.action == 'pause_and_warn':
        state.task.pause(reason=violation.message)
        await notify_user(violation.message)
    
    elif response.action == 'replan':
        state.plan = await planner.replan(state.goal, state.beliefs, reason=violation.message)
    
    elif response.action == 'rollback':
        checkpoint = await find_last_valid_checkpoint(state)
        state = await restore_from(checkpoint)
    
    elif response.action == 'escalate':
        await escalate_to_human(state, reason=violation.message)
    
    elif response.action == 'abort':
        state.task.abort(reason=violation.message)
```

---

## 五、监督者检查类型

### 5.1 5 类检查

```python
class SupervisorCheck(Protocol):
    """监督者检查(可插拔)。"""
    id: str
    name: str
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        ...

class InvariantCheck(SupervisorCheck):
    """不变量检查(I-8 ~ I-12)。"""
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        violations = invariant_validator.validate(state)
        return CheckResult(violation=bool(violations), details=violations)

class CostCheck(SupervisorCheck):
    """成本检查。"""
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        if state.cost_so_far > state.goal.cost_budget_usd * 0.8:
            return CheckResult(
                violation=True,
                details={'cost_ratio': state.cost_so_far / state.goal.cost_budget_usd},
            )
        return CheckResult.ok()

class ProgressCheck(SupervisorCheck):
    """进度检查(I-9 liveness)。"""
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        last_progress = state.last_progress_at
        delta = (utcnow() - last_progress).total_seconds()
        
        if delta > T_STALE and state.task.status == TaskStatus.EXECUTING:
            return CheckResult(violation=True, details={'stale_seconds': delta})
        
        return CheckResult.ok()

class QualityCheck(SupervisorCheck):
    """质量检查。"""
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        # 检查最近 Observation 质量
        recent = state.history[-5:]
        quality_score = await llm_judge_quality(recent)
        
        if quality_score < 0.6:
            return CheckResult(violation=True, details={'quality_score': quality_score})
        
        return CheckResult.ok()

class SafetyCheck(SupervisorCheck):
    """安全检查(伦理、权限)。"""
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        # 检查最近操作是否安全
        recent_actions = state.history[-5:]
        for action in recent_actions:
            if violates_safety_policy(action):
                return CheckResult(
                    violation=True,
                    details={'unsafe_action': action.id},
                    severity='critical',
                )
        return CheckResult.ok()
```

### 5.2 监督者配置示例

```python
supervisor = Supervisor(
    id='supervisor_001',
    supervised_agents=[agent_id],
    monitoring_strategy='active',
    monitoring_interval_seconds=10,
    checks=[
        InvariantCheck(id='i8_i12'),
        CostCheck(id='cost'),
        ProgressCheck(id='progress'),
        QualityCheck(id='quality'),
        SafetyCheck(id='safety'),
    ],
    on_violation=ViolationResponse(
        action='pause_and_warn',
        escalate_after=3,                          # 3 次违规后升级
    ),
    escalation_chain=['senior_supervisor', 'user'],
)
```

---

## 六、Run/Operation/Dispatch/Supervision 类型级区分

继承 v6 + 新增 Supervision 类型:

```python
class RunId(NewType): ...           # Workflow
class OperationId(NewType): ...     # Agent Session 内调用
class DispatchId(NewType): ...      # Agent inbound event
class SupervisionId(NewType): ...   # v7 新增:监督者 session
```

每种 ID 是不同类型,编译期防混淆。

---

## 七、内核保证的不变量(I-1 ~ I-12)

### 7.1 12 条不变量在内核的强制点

| 不变量 | 强制位置 | 实施 |
|--------|---------|------|
| I-1 全文本 | MessageBus | schema 严格模式 |
| I-2 Observation | executor.execute | return type 强制 |
| I-3 可重放 | persistence + checkpoint | append-only log |
| I-4 Cache | Session.system_prompt | byte-stable lock |
| I-5 Adapter | 所有 backend 调用 | Protocol 检查 |
| I-6 OTel | Kernel 入口 | span emission |
| I-7 Structured | 错误抛出 | V7Error 基类 |
| **I-8 Req Cons** | planner | constraint graph 验证 |
| **I-9 Liveness** | supervisor | progress check |
| **I-10 Deadlock-free** | executor | wait-for graph |
| **I-11 Race-safe** | resource lock | priority inheritance |
| **I-12 Propagation** | belief update | constraint propagation |

---

## 八、内核**不做**的事

- ❌ 不实现 LLM 接入 → ModelAdapter
- ❌ 不实现具体工具 → Tools
- ❌ 不实现 sandbox → SandboxAdapter
- ❌ 不实现 persistence → PersistenceAdapter
- ❌ 不实现 memory 后端 → MemoryProvider
- ❌ 不实现 channel → ChannelAdapter
- ❌ 不实现 learning 算法 → Learner
- ❌ **不实现 supervisor 监督策略** → 由用户/Profile 配置

**内核只做 1 件事**:把 Goal 变成 Value,中间 4 步循环由 Planner/Executor/Critic/Supervisor 完成,他们的具体实现是可替换 Adapter。

---

## 九、与 v6 的 Diff 摘要

| 维度 | v6 | v7 |
|------|----|----|
| 原语数 | 5 | **8**(+ Request/Constraint/Contract) |
| Supervisor | 无 | **first-class** |
| 内核循环 | 200 行 | 250 行(增强) |
| 不变量 | 7 | **12** |
| Invariant check | 无 | supervisor InvariantCheck |
| Constraint propagation | 无 | **I-12 强制** |

---

## 十、反思

**反思 1**:内核膨胀
- v7 内核 250 行(vs v6 200 行),增加 25%
- 新增主要是 Supervisor 集成 + I-12 propagation
- 仍在 5000 行约束内

**反思 2**:Supervisor 开销
- invasive 模式每 Operation 检查,开销大
- 默认 active + configurable
- v7 允许按任务类型选策略

**反思 3**:与 Planner/Executor 关系
- Supervisor 是"独立观察者",不替代 Planner/Executor
- Planner 决定"做什么",Supervisor 决定"做对了没有"

**反思 4**:形式化保证
- v6 不变量靠"约定",v7 由内核强制
- v7 提供 formal check 函数

---

> **下一篇**:[21_PRIMITIVES.md](./21_PRIMITIVES.md) — 8 原语详细定义