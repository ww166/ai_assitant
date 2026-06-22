# 23 · 内核执行循环 v7(Execution Loop)

> v7 内核循环详细实现:Supervisor 监控 + Invariant 强制 + I-12 传播。

---

## 一、循环结构

```
┌────────────────────────────────────────────────────────┐
│           Kernel Loop v7 (250 行)                       │
│                                                         │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Supervisor.monitor()                            │  │
│   │  ↓ if violation → handle + maybe pause           │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Invariant checks(I-9 Liveness + others)         │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Critic.evaluate() → advisory                    │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Planner.next_action(state, advisory, consts)    │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Policy check(action, context)                   │  │
│   │  ↓ if denied → escalate                          │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Executor.execute(action) → observation          │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Belief update (Bayesian)                        │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Constraint propagation (I-12)                   │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Checkpoint save (I-3)                           │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Learner.notify() (async)                        │  │
│   └─────────────────────────────────────────────────┘  │
│   ┌─────────────────────────────────────────────────┐  │
│   │  Goal achieved?                                  │  │
│   │  ↓ no → loop back                                │  │
│   └─────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

---

## 二、循环实现(伪代码)

```python
async def kernel_loop_v7(
    state: KernelState,
    planner: Planner,
    executor: Executor,
    critic: Critic,
    learner: Learner | None = None,
    supervisor: Supervisor | None = None,
) -> KernelState:
    """v7 微内核主循环。"""
    
    iter_budget = state.goal.iteration_budget or DEFAULT_ITER_BUDGET
    cost_budget = state.goal.cost_budget_usd or DEFAULT_COST_BUDGET
    
    while not goal_achieved(state.goal, state.beliefs):
        
        # === Phase 1: Supervisor 监控(v7 新增) ===
        if supervisor:
            observation = await supervisor.monitor(state)
            if observation:
                violation_response = await handle_supervisor_violation(
                    observation, state, supervisor
                )
                if violation_response == 'abort':
                    break
        
        # === Phase 2: Invariant 检查(v7 新增) ===
        try:
            assert_task_liveness(state, iter_budget)        # I-9
            assert_cost_within_budget(state, cost_budget)   # I-6
        except InvariantViolation as e:
            await escalate_to_human(state, reason=str(e))
            break
        
        # === Phase 3: Critic advisory(v6 继承) ===
        value = await critic.evaluate(state)
        # 注意:Planner 可拒绝 critic(哲学 9)
        
        # === Phase 4: Planner 决策(v6 继承 + v7 约束) ===
        next_action = await planner.next_action(
            goal=state.goal,
            plan=state.plan,
            beliefs=state.beliefs,
            history=state.history,
            advisory=value,                          # 可拒绝
            constraints=state.constraints,           # v7: 传入约束
        )
        
        if next_action is None:
            # 重新规划
            if iter_budget <= 0:
                await escalate_to_human(state, reason='replan budget exhausted')
                break
            state.plan = await planner.replan(
                state.goal,
                state.beliefs,
                value,
                state.constraints,
            )
            iter_budget -= 1
            continue
        
        # === Phase 5: Policy 检查(v7 新增) ===
        policy_result = policy_engine.evaluate(next_action, state.context)
        if not policy_result.allowed:
            await escalate_to_human(state, reason=policy_result.reason)
            break
        
        # === Phase 6: 执行(v6 继承) ===
        with tracer.start_as_current_span('v7.execute') as span:
            try:
                observation = await executor.execute(next_action)
            except Exception as e:
                state = await handle_execution_error(e, state, next_action)
                continue
        
        # === Phase 7: 更新 Belief(I-2) ===
        state.history.append(observation)
        state.beliefs = await update_beliefs_from_observation(
            state.beliefs, observation
        )
        
        # === Phase 8: Constraint 传播(I-12,v7 核心) ===
        if observation.affects_constraints or any(c.triggers_propagation for c in state.constraints):
            await propagate_constraints(BeliefChange.from_observation(observation))
        
        # === Phase 9: Checkpoint(I-3) ===
        state.checkpoint_id = await persistence.save_checkpoint(state)
        
        # === Phase 10: 异步通知 Learner ===
        if learner:
            asyncio.create_task(learner.notify_step(state))
        
        iter_budget -= 1
    
    # === Phase 11: 完成 ===
    if state.task.status in TERMINAL_STATES:
        if learner:
            await learner.notify_goal_done(state)
        
        # 提取 lessons learned
        await extract_lessons_learned(state)
    
    return state
```

---

## 三、关键不变量强制点

| 不变量 | 强制位置 | 实施 |
|--------|---------|------|
| I-1 全文本 | MessageBus schema | Pydantic strict mode |
| I-2 Observation | Phase 6 | return type 强制 |
| I-3 可重放 | Phase 9 | append-only log |
| I-4 Cache Sacred | Session.system_prompt | byte-stable lock |
| I-5 Adapter | 所有 backend 调用 | Protocol 检查 |
| I-6 OTel | Phase 5/9 | span emission |
| I-7 Structured Errors | 全代码 | V7Error 基类 |
| **I-8 需求一致** | Phase 4 | constraint graph 验证 |
| **I-9 任务活性** | Phase 2 | supervisor progress check |
| **I-10 无死锁** | Phase 6(executor) | WFG 检测 |
| **I-11 无竞争** | Phase 6 | priority inheritance |
| **I-12 传播** | Phase 8 | belief update 触发 |

---

## 四、子流程详解

### 4.1 Supervisor.monitor

```python
async def monitor(state: KernelState) -> SupervisorObservation | None:
    """v7 Supervisor 监控循环。"""
    
    for check in self.checks:
        result = await check.evaluate(state)
        if result.violation:
            obs = SupervisorObservation(
                supervisor_id=self.id,
                check_id=check.id,
                violation=result.violation,
                timestamp=utcnow(),
            )
            self.observation_history.append(obs)
            return obs
    
    return None
```

### 4.2 handle_supervisor_violation

```python
async def handle_supervisor_violation(
    obs: SupervisorObservation,
    state: KernelState,
    supervisor: Supervisor,
) -> Literal['continue', 'pause', 'replan', 'rollback', 'abort', 'escalate']:
    """v7 Supervisor violation 响应。"""
    
    response = supervisor.on_violation
    
    if response.action == 'log':
        log.info(f'supervisor: {obs.violation.message}')
        return 'continue'
    
    elif response.action == 'warn':
        log.warn(f'supervisor: {obs.violation.message}')
        return 'continue'
    
    elif response.action == 'pause_and_warn':
        state.task.pause(reason=obs.violation.message)
        await notify_user(obs.violation.message)
        return 'pause'
    
    elif response.action == 'replan':
        state.plan = await planner.replan(
            state.goal,
            state.beliefs,
            reason=obs.violation.message,
        )
        return 'replan'
    
    elif response.action == 'rollback':
        checkpoint = await find_last_checkpoint(state)
        state = await restore_from_checkpoint(checkpoint)
        return 'rollback'
    
    elif response.action == 'abort':
        state.task.abort(reason=obs.violation.message)
        return 'abort'
    
    elif response.action == 'escalate':
        await escalate_to_human(state, reason=obs.violation.message)
        return 'escalate'
    
    # 计数 + 升级判断
    state.violation_count += 1
    if state.violation_count >= response.escalate_after_violations:
        await escalate_to_human(state, reason='too many violations')
        return 'escalate'
    
    return 'continue'
```

### 4.3 update_beliefs_from_observation

```python
async def update_beliefs_from_observation(
    beliefs: list[Belief],
    observation: Observation,
) -> list[Belief]:
    """v7 Belief Bayesian 更新 + I-12 触发。"""
    
    updated = []
    
    for belief in beliefs:
        if belief.id in observation.affects_belief_ids:
            # Bayesian 更新
            new_belief = await bayesian_update(belief, observation)
            updated.append(new_belief)
        else:
            # 时间衰减
            decayed = decay_belief(belief, utcnow())
            updated.append(decayed)
    
    # 添加新 Belief(若有)
    for new_claim in observation.new_belief_claims:
        new_belief = Belief(
            id=BeliefId(ulid()),
            claim=new_claim,
            confidence=observation.confidence,
            source=observation.source,
            evidence_refs=[observation.id],
            ...
        )
        updated.append(new_belief)
    
    return updated
```

### 4.4 propagate_constraints

```python
async def propagate_constraints(
    change: BeliefChange,
) -> list[ConstraintViolation]:
    """v7 I-12 约束传播。"""
    
    # 1. 找依赖此 belief 的所有 constraint
    dependent = constraint_store.find_dependent(change.belief_id)
    
    violations = []
    for constraint in dependent:
        # 2. 重评
        new_status = await evaluate_constraint(constraint, current_world_state())
        constraint.last_evaluated_at = utcnow()
        constraint.last_status = new_status
        
        # 3. 通知若违反
        if new_status == 'violated':
            violation = ConstraintViolation(
                constraint_id=constraint.id,
                change_id=change.id,
                severity=constraint.severity,
            )
            violations.append(violation)
            
            # 4. 触发 constraint violation 处理
            await constraint_violated_handler(violation)
    
    return violations
```

---

## 五、错误处理

### 5.1 错误分类与恢复

```python
async def handle_execution_error(
    error: Exception,
    state: KernelState,
    action: Action,
) -> KernelState:
    """v7 错误处理。"""
    
    # 1. 分类
    category = classify_error(error)
    
    # 2. 决策
    if category == ErrorCategory.TRANSIENT:
        # 重试
        if action.retry_count < action.max_retries:
            action.retry_count += 1
            state.history.append(action)  # 标记重试
            return state
    
    elif category == ErrorCategory.RATE_LIMIT:
        # Backoff retry
        await asyncio.sleep(calculate_backoff(action.retry_count))
        if action.retry_count < action.max_retries:
            action.retry_count += 1
            return state
    
    elif category == ErrorCategory.BUDGET:
        # 升级
        await escalate_to_human(state, reason=str(error))
    
    elif category == ErrorCategory.INVARIANT:
        # Panic + log
        log.critical(f'invariant violation: {error}')
        raise
    
    elif category == ErrorCategory.PERMANENT:
        # 不重试
        pass
    
    elif category == ErrorCategory.USER:
        # 返回给用户
        await return_to_user(state, error)
    
    # 3. 标记 action 失败
    action.status = ActionStatus.FAILED
    action.error = error
    
    return state
```

---

## 六、退出条件

```python
def should_exit_loop(
    state: KernelState,
    iter_budget: int,
    cost_budget: float,
) -> ExitReason | None:
    """v7 退出条件判断。"""
    
    # 1. Goal 达成
    if goal_achieved(state.goal, state.beliefs):
        return ExitReason.GOAL_ACHIEVED
    
    # 2. Goal 失败
    if goal_failed(state):
        return ExitReason.GOAL_FAILED
    
    # 3. 用户取消
    if state.task.status == TaskStatus.ABANDONED:
        return ExitReason.USER_ABANDONED
    
    # 4. Iteration 预算耗尽
    if iter_budget <= 0:
        return ExitReason.ITERATION_BUDGET_EXHAUSTED
    
    # 5. Cost 预算耗尽
    if state.cost_so_far >= cost_budget:
        return ExitReason.COST_BUDGET_EXHAUSTED
    
    # 6. Wall-clock 超时
    if state.task.deadline and utcnow() > state.task.deadline:
        return ExitReason.DEADLINE_EXCEEDED
    
    # 7. Supervisor 强制退出
    if state.task.status == TaskStatus.ABORTED:
        return ExitReason.SUPERVISOR_ABORT
    
    # 8. Stalled(I-9)
    if is_task_stalled(state, T_stale=3600):
        return ExitReason.STALLED
    
    return None  # 继续循环
```

---

## 七、性能优化

### 7.1 并行优化

```python
async def kernel_loop_parallel(
    state: KernelState,
    ...
) -> KernelState:
    """v7 并行版本(部分步骤并行)。"""
    
    while not goal_achieved(state):
        # 并行:supervisor + invariant check
        sup_task = asyncio.create_task(supervisor.monitor(state))
        inv_task = asyncio.create_task(invariant_check(state))
        sup_obs, inv_v = await asyncio.gather(sup_task, inv_task)
        
        # ... 后续步骤
```

### 7.2 Caching

```python
class KernelStateCache:
    """v7 Kernel 状态缓存。"""
    
    def __init__(self):
        self.cache = {}
    
    @lru_cache(maxsize=100)
    def get_relevant_beliefs(self, query: str) -> list[Belief]:
        return self.state.beliefs
        
    @lru_cache(maxsize=50)
    def get_active_constraints(self) -> list[Constraint]:
        return [c for c in self.state.constraints if c.state == ConstraintState.ACTIVE]
```

---

## 八、与其他文档关系

| 文档 | 关系 |
|------|------|
| [20_KERNEL_ARCHITECTURE.md](./20_KERNEL_ARCHITECTURE.md) | 总体架构 |
| [21_PRIMITIVES.md](./21_PRIMITIVES.md) | 8 原语定义 |
| [39_SUPERVISION.md](./39_SUPERVISION.md) | Supervisor 详细 |
| [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md) | Learner 详细 |
| [10-13 系列](./10_REQUIREMENT_ENGINEERING.md) | Constraint 详细 |

---

## 九、反思

**反思 1**:循环复杂度
- 250 行实现
- 每个阶段相对独立,可单独优化

**反思 2**:Supervisor 开销
- 默认 active
- 可配置 passive(降低)

**反思 3**:异常处理
- v7 必须优雅失败
- Saga + Fallback 配合

**反思 4**:测试覆盖
- 每个 Phase 单独测试
- E2E 覆盖整个循环

---

> **下一篇**:[24_MESSAGE_PROTOCOL.md](./24_MESSAGE_PROTOCOL.md) — V7MP 消息协议