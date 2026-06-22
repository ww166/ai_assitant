# 08 · 不变量详解(Invariants, I-1 ~ I-12)

> v7 的 12 条不变量是设计决策的"宪法"。
> 每条不变量含:**陈述**、**为什么**、**如何验证**、**违反后果**、**修复策略**。

---

## I-1 · 全文本/JSON 接口(继承 v6)

### 陈述

所有 I/O 必须 100% 是 JSON / Markdown / 纯文本;不允许任何私有二进制格式。

### 为什么

- **可读性**:人类可直接检查
- **可调试**:无二进制解码障碍
- **可重放**:append-only log + checkpoint 重建
- **跨语言**:任何语言可序列化/反序列化

### 如何验证

```python
def assert_text_only(value: Any) -> None:
    """断言 value 是 JSON/Markdown/str/dict/list 类型。"""
    if isinstance(value, bytes):
        raise InvariantViolation("I-1: bytes not allowed; use base64 string")
    if isinstance(value, (set, frozenset)):
        raise InvariantViolation("I-1: set not JSON-serializable")
    # 递归检查
    if isinstance(value, dict):
        for k, v in value.items():
            assert isinstance(k, (str, int, float, bool, type(None)))
            assert_text_only(v)
    elif isinstance(value, list):
        for item in value:
            assert_text_only(item)
```

### 违反后果

PR 不可合并;已有代码需要重构。

### 修复策略

- bytes → base64 string
- datetime → ISO 8601 string
- set/frozenset → sorted list
- 自定义类 → pydantic model

---

## I-2 · 每步必产生 Observation + 更新 Belief(继承 v6)

### 陈述

每个 Action 执行后必须:
1. 产生至少一个 Observation
2. 更新 Belief Store(可能新增/修改/删除 Belief)

### 为什么

- 避免"黑盒执行":LLM 决策无记录
- 支持 I-3(可重放)
- 支持 Learning Loop(基于 Observation 提取模式)

### 如何验证

```python
def assert_observation_recorded(action: Action, observation: Observation | None) -> None:
    if observation is None:
        raise InvariantViolation("I-2: no observation for action", action_id=action.id)

def assert_belief_updated(observation: Observation, beliefs_before: list[Belief], beliefs_after: list[Belief]) -> None:
    if beliefs_before == beliefs_after:
        # 例外:observation 不影响任何 belief
        if observation.expected_belief_impact:
            raise InvariantViolation("I-2: no belief update despite expected impact")
```

### 违反后果

Action 无效,rollback。

### 修复策略

- 强制 Action.execute() 返回 Observation
- 强制 Observer 调用 Belief Updater

---

## I-3 · 可重放/可重建(继承 v6)

### 陈述

任何时刻的 KernelState 可从 checkpoint + 后续 message log 重建。

### 为什么

- 调试:回放历史
- 假设分析:what_if
- 灾备:恢复

### 如何验证

```python
async def test_rebuildable():
    """测试可重建性。"""
    state1 = run_kernel(...)
    
    # 序列化
    cp = await save_checkpoint(state1)
    msgs = await bus.read_all()
    
    # 重建
    state2 = await rebuild(cp.id)
    
    # 断言:state1 == state2
    assert state1.model_dump() == state2.model_dump()
```

### 违反后果

数据丢失风险,不可重放,不可调试。

### 修复策略

- 所有 mutation 走 message bus
- 不允许 in-place 修改
- 定期 checkpoint

---

## I-4 · Prompt Cache Sacred(继承 v6)

### 陈述

System prompt 在 Session 生命周期内字节稳定。

### 为什么

- 成本下降 5-10×
- 延迟下降 50-90%
- 来源:Anthropic 官方 / Hermes / Flue 三方共识

### 如何验证

```python
def assert_cache_safe(messages: list[Message], session: Session) -> None:
    # C4-1: system prompt 字节稳定
    assert messages[0].role == 'system'
    actual_hash = sha256(messages[0].content)
    expected_hash = session._system_prompt_hash
    assert actual_hash == expected_hash, "I-4: system prompt changed mid-conversation"
    
    # C4-5: 严格 alternation
    prev_role = None
    for m in messages[1:]:
        assert m.role in ('user', 'assistant', 'tool')
        if m.role == prev_role:
            raise InvariantViolation("I-4: consecutive same-role messages")
        prev_role = m.role
```

### 违反后果

cache 失效,成本激增。

### 修复策略

- Belief 注入走 user message 前缀
- Skill 加载三级(L1/L2/L3)
- Compaction 是唯一例外

---

## I-5 · 全 Adapter 化(继承 v6)

### 陈述

5 个 Adapter: Persistence / Sandbox / Memory / Model / Channel。

### 为什么

- 可换 backend(8 database + 12 sandbox + 6 model)
- 可部署到不同环境(local / cloud / edge)
- 不锁死单一 vendor

### 如何验证

```python
def assert_adapter_used(backend: Any, expected_adapter: type) -> None:
    """断言 backend 是 expected_adapter 的实例。"""
    if not isinstance(backend, expected_adapter):
        raise InvariantViolation("I-5: backend not implementing adapter", expected=expected_adapter, got=type(backend))
```

### 违反后果

锁死单一实现,无法迁移。

### 修复策略

- 所有 backend 调用必须通过 Adapter 接口
- Adapter 接口用 Protocol(PEP 544)
- 每个 Adapter 至少 1 个生产实现

---

## I-6 · OpenTelemetry + Cost-aware(继承 v6)

### 陈述

每个 Operation / Turn 自动产生 OTel span + Cost 记录。

### 为什么

- 可观测性:debug / monitor
- 可计费:用户看到真实成本
- 性能优化:识别瓶颈

### 如何验证

```python
def assert_otel_span(operation: Operation) -> None:
    if operation.span_id is None:
        raise InvariantViolation("I-6: operation has no OTel span")

def assert_cost_tracked(operation: Operation) -> None:
    if operation.cost_usd is None:
        raise InvariantViolation("I-6: operation has no cost tracking")
```

### 违反后果

不可观测,不可计费。

### 修复策略

- 全局 OTel Tracer wrapper
- 每次 Operation/Turn 自动 emit span
- Cost Tracker 强制累积

---

## I-7 · Structured Errors(继承 v6)

### 陈述

所有错误是 class,message 不是 API。

### 为什么

- 可编程处理(`isinstance` check)
- 不可 string matching(message 可能改)
- 可国际化(细节分离)

### 如何验证

```python
# 测试必须断言 class + structured details
def test_iteration_budget_exhausted():
    with pytest.raises(IterationBudgetExhaustedError) as exc:
        kernel_loop(state_with_low_budget)
    assert exc.value.code == 'BUDGET_ITERATION_EXHAUSTED'
    assert exc.value.details['budget_remaining'] == 0
    # ❌ 不要: assert "iteration budget" in str(exc.value)
```

### 违反后果

message-based 测试脆弱,易因文案变更失败。

### 修复策略

- 所有错误继承 `V7Error`
- `code`(机器可读) + `details`(结构化) + `dev`(开发者指导)
- 测试断言 class + details

---

## I-8 · Requirement Consistency(**v7 新增**)

### 陈述

∀ requirement ∈ Requirements: (satisfiable ∧ ¬contradicts(OtherReqs))

### 为什么

- 解决 Claude Code / Codex 的"需求理解偏差"痛点
- 形式化保证需求一致
- 早期发现冲突,避免后期返工

### 如何验证

```python
async def assert_requirement_consistent(requirements: list[Requirement]) -> None:
    """I-8 验证:所有需求 satisfiable 且不矛盾。"""
    graph = build_constraint_graph(requirements)
    
    # 1. Satisfiability 检查
    for req in requirements:
        if not is_satisfiable(req, graph):
            raise InvariantViolation("I-8: unsatisfiable requirement", req_id=req.id)
    
    # 2. 矛盾检查
    for r1, r2 in combinations(requirements, 2):
        if contradicts(r1, r2):
            raise InvariantViolation("I-8: contradictory requirements", r1_id=r1.id, r2_id=r2.id)
```

### 违反后果

需求冲突导致任务失败,需用户澄清或 designer 重新设计。

### 修复策略

- 引入 Constraint Graph(详见 [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md))
- 每次需求变化触发一致性检查
- 冲突时提示用户 + 给出 candidate fix

---

## I-9 · Task Liveness(**v7 新增**)

### 陈述

∀ task: (progressed(Δt) ∨ abandoned(Δt)) where Δt < T_stale

### 为什么

- 防止"幽灵任务"(long-running 但无进度)
- 确保 task 有明确结局(success / fail / abandon)
- 资源回收

### 如何验证

```python
async def assert_task_live(task: Task, last_progress_at: datetime) -> None:
    """I-9 验证:task 在 T_stale 内必须有进度或被放弃。"""
    now = utcnow()
    delta = (now - last_progress_at).total_seconds()
    if delta > T_stale and task.status not in (TaskStatus.COMPLETED, TaskStatus.ABANDONED):
        raise InvariantViolation(
            "I-9: task stalled",
            task_id=task.id,
            last_progress_at=last_progress_at,
            delta_seconds=delta,
        )
```

### 违反后果

僵尸任务占用资源,用户得不到反馈。

### 修复策略

- Supervisor 监控 task progress
- T_stale 默认 1 小时(可配置)
- Stalled task 触发 warning + 选项:continue / abandon

---

## I-10 · Deadlock-free(**v7 新增**)

### 陈述

∀ system_state: (¬has_circular_wait(state) ∨ recovery_initiated(state, T_deadlock))

### 为什么

- 多 Agent 共享资源时,死锁导致全局停滞
- 形式化保证(基于 T-3 死锁检测定理)
- bounded recovery time

### 如何验证

```python
async def assert_deadlock_free(state: SystemState) -> None:
    """I-10 验证:无死锁,或死锁恢复已启动。"""
    wfg = build_wait_for_graph(state)
    cycles = detect_cycles(wfg)  # O(V+E) by T-3
    
    if cycles:
        # 检查是否已启动恢复
        for cycle in cycles:
            agents_in_cycle = [state.get_agent(n) for n in cycle]
            if not any(a.recovery_initiated_at for a in agents_in_cycle):
                # 启动恢复
                await initiate_recovery(cycle, state)
                raise InvariantViolation(
                    "I-10: deadlock detected, recovery initiated",
                    cycle=cycle,
                )
```

### 违反后果

Agent 互相等待,系统停滞。

### 修复策略

- 实时监控 Wait-For Graph
- 检测到环 → 启动 recovery(银行家算法 / Wound-Wait)
- T_deadlock = 100ms(发现死锁到启动恢复)

详见 [37_DEADLOCK.md](./37_DEADLOCK.md)。

---

## I-11 · Race-safe(**v7 新增**)

### 陈述

∀ shared_resource: (access_serialized(r) ∨ causally_ordered(r))

### 为什么

- 多 Agent 并发访问同一资源,可能 race condition
- 形式化保证(基于 T-4 Priority Inheritance)
- 数据一致性

### 如何验证

```python
async def assert_race_safe(resource: Resource, accessors: list[Agent]) -> None:
    """I-11 验证:共享资源访问序列化或因果排序。"""
    
    # 1. 检查是否有 mutex/锁
    if resource.lock is None:
        # 2. 检查是否有因果排序(矢量时钟)
        for a1, a2 in combinations(accessors, 2):
            if not is_causally_ordered(a1.access_at, a2.access_at):
                raise InvariantViolation(
                    "I-11: race condition on shared resource",
                    resource_id=resource.id,
                    a1=a1.id, a2=a2.id,
                )
```

### 违反后果

数据竞争,状态不一致。

### 修复策略

- 显式锁(mutex / semaphore)
- 因果排序(矢量时钟)
- Priority Inheritance Protocol
- 详见 [38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md)

---

## I-12 · Constraint Propagation(**v7 新增**)

### 陈述

∀ belief_update: ∀ constraint ∈ dependent(belief): re_evaluate(constraint)

### 为什么

- 解决 Claude Code / Codex 的"约束遗忘"痛点
- 一处 belief 变化,所有依赖必重评
- 形式化保证(基于 T-2 需求漂移检测)

### 如何验证

```python
async def assert_constraint_propagated(belief_update: BeliefUpdate) -> None:
    """I-12 验证:依赖约束已重评。"""
    affected_constraints = find_dependent_constraints(belief_update.belief_id)
    
    for constraint in affected_constraints:
        if constraint.last_evaluated_at < belief_update.timestamp:
            raise InvariantViolation(
                "I-12: constraint not re-evaluated after dependent belief update",
                belief_id=belief_update.belief_id,
                constraint_id=constraint.id,
            )
```

### 违反后果

约束未传播,违反约束无人察觉,任务失败。

### 修复策略

- Belief update 触发 constraint propagation
- 用 Constraint Graph + 依赖追踪
- Lazy evaluation:变更时重评

详见 [10_REQUIREMENT_ENGINEERING.md §5](./10_REQUIREMENT_ENGINEERING.md)。

---

## 不变量之间的关系

```
I-1(全文本) ─→ I-3(可重建) ─→ I-2(每步观察) ─→ Belief 更新
I-4(Cache) ─→ I-6(OTel) ─→ I-7(Structured)
I-5(Adapter) ─→ 5 大 Adapter ─→ I-3
                              ↓
I-8(需求一致) ─→ I-12(约束传播) ─→ Belief/Decision
I-9(任务活性) ─→ Supervisor 监控
I-10(无死锁) ─→ I-11(无竞争) ─→ T-3 + T-4
```

---

## 反思:不变量体系的遗漏

**反思 1**:是否遗漏?
- ✅ 涵盖:接口/观察/重放/缓存/适配/可观测/错误/需求/任务/死锁/竞争/传播
- ❓ 可能遗漏:Termination(任务终止)、Idempotency(幂等性)、Atomicity(原子性)

**反思 2**:如何机器验证?
- 每条不变量有 `assert_*` 函数
- CI 中强制运行
- 详见 [13_TASK_VALIDATION.md](./13_TASK_VALIDATION.md) 5 级校验

**反思 3**:不变量冲突时如何仲裁?
- I-4(Cache) vs I-12(约束传播) → 约束传播走 user message,不破 Cache
- I-5(Adapter) vs 性能 → 抽象层有成本,但值得

---

> **下一篇**:[09_DESIGN_PRINCIPLES.md](./09_DESIGN_PRINCIPLES.md) — 设计原则 vs 模式 vs 反模式