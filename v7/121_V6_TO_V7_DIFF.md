# 121 · v6 → v7 演进 Diff

> v7 是 v6 的形式化演进。详细列出每个维度的新增 / 改进 / 删除。

---

## 一、整体演进

| 维度 | v6 | v7 |
|------|----|----|
| 原语数 | 5 | **8**(+ Request / Constraint / Contract) |
| 运行时层 | 5 | **6**(+ Supervisor) |
| 不变量 | 7(I-1 ~ I-7) | **12**(+ I-8 ~ I-12) |
| 哲学 | 11 | **12**(+ 哲学 10/11/12) |
| 多 Agent 机制 | 3(Delegate / Kanban / Cron) | **6**(+ CNP / Auction / Consensus) |
| 文档 | 17 | **80+** |
| 总篇幅 | ~250KB | **20MB+** |

---

## 二、原语演进

### 2.1 继承的 5 原语(改进)

| 原语 | v6 | v7 改进 |
|------|----|----|
| Goal | 5 字段 | + cost_budget_usd, deadline, workflow_or_agent, supervisor_id, constraint_refs, contract_refs |
| Plan | 4 字段 | + decomposition_strategy, estimated_duration, critical_path |
| Action | 6 字段 | + parent_operation_id, supervisor_id, constraints_violated |
| Observation | 5 字段 | + belief_updates, affected_constraints |
| Belief | 8 字段 | + decay_rate, formal, triggers_propagation |
| Value | 6 字段 | + is_advisory 强化 + source 字段 |

### 2.2 v7 新增 3 原语

| 原语 | 字段 | 用途 |
|------|------|------|
| **Request** | description, requester, intent_parse, status, rejection_reason | 用户/系统请求(可拒绝) |
| **Constraint** | type, scope, formal, state, violations, depends_on, depended_by | first-class 约束 |
| **Contract** | parties, terms, status, fulfilled_by, breach_history | 多 Agent 承诺 |

---

## 三、运行时层演进

### 3.1 继承的 5 级(改进)

| 层级 | v6 | v7 改进 |
|------|----|----|
| Agent | name, model, tools, skills | + role, supervisor, constraints |
| AgentInstance | id, config | + routing_key |
| Harness | adapters | + policy_engine, constraint_store, supervisor_factory |
| Session | history, belief | + active_constraints, active_contracts, supervisor_session |
| Operation | turns | + constraints_violated |
| Turn | usage, cache_hit | + constraint_checks, invariant_checks |

### 3.2 v7 新增 Supervisor

```python
class Supervisor:
    """v7 新增 Supervisor 运行时层。"""
    
    id: SupervisorId
    supervised_agents: list[AgentInstanceId]
    monitoring_strategy: Literal['passive', 'active', 'invasive']
    checks: list[SupervisorCheck]            # 5 类标准 check
    on_violation: ViolationResponse
    escalation_chain: list[ComponentId]
```

---

## 四、不变量演进

### 4.1 继承 7 条 + 新增 5 条

| 编号 | v6 | v7 |
|------|----|----|
| I-1 | 全文本接口 | 同 |
| I-2 | 每步 Observation | 同 |
| I-3 | 可重放 | 同 |
| I-4 | Cache Sacred | 同 |
| I-5 | 全 Adapter | 同 |
| I-6 | OTel + Cost | 同 |
| I-7 | Structured Errors | 同 |
| **I-8** | - | **Requirement Consistency(NEW)** |
| **I-9** | - | **Task Liveness(NEW)** |
| **I-10** | - | **Deadlock-free(NEW)** |
| **I-11** | - | **Race-safe(NEW)** |
| **I-12** | - | **Constraint Propagation(NEW)** |

详见 [08_INVARIANTS.md](./08_INVARIANTS.md)。

---

## 五、哲学演进

### 5.1 继承 9 条 + 新增 3 条

| # | v6 哲学 | v7 |
|---|---------|-----|
| 1-9 | 继承 | 同 |
| **10** | - | **形式化优于经验式(NEW)** |
| **11** | - | **监督者不可缺(NEW)** |
| **12** | - | **元认知是涌现的前提(NEW)** |

---

## 六、多 Agent 机制演进

### 6.1 v6 的 3 种

| 机制 | 同步 | Durable |
|------|------|---------|
| Delegate | ✅ | ❌ |
| Kanban | ❌ | ✅ |
| Cron | ❌ | ✅ |

### 6.2 v7 新增 3 种

| 机制 | 同步 | Durable | 算法基础 |
|------|------|---------|---------|
| **Contract Net** | ❌ | ✅ | Smith 1980 CNP |
| **Auction** | ❌ | ✅ | Vickrey 1961 + Combinatorial |
| **Consensus** | ✅/❌ | ✅ | Raft-inspired(Lamport 1998) |

---

## 七、形式化定理(v7 全新)

| # | 定理 | 来源 |
|---|------|------|
| **T-1** | Cognitive Boundedness | Lost in the Middle (Liu 2023) |
| **T-2** | Requirement Drift Detection | 基于 Graph BFS |
| **T-3** | Deadlock Detection | Coffman 1971 |
| **T-4** | Priority Inheritance | Sha 1990 |
| **T-5** | Cache Sacred | Anthropic 官方 |
| **T-6** | Compaction Correctness | 经验 + LLM-as-judge |
| **T-7** | Consensus Liveness | DLS 1988 |

详见 [02_THEORY.md](./02_THEORY.md)。

---

## 八、关键新文档(独立价值)

### 8.1 Cognition(v7 核心创新)

- [10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md)
- [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md)
- [12_REQUIREMENT_DRIFT.md](./12_REQUIREMENT_DRIFT.md)
- [13_INTERACTION_CONSTRAINTS.md](./13_INTERACTION_CONSTRAINTS.md)
- [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md)
- [16_TASK_VALIDATION.md](./16_TASK_VALIDATION.md)
- [17_INTENT_UNDERSTANDING.md](./17_INTENT_UNDERSTANDING.md)

### 8.2 Orchestration 形式化协议

- [34_CONTRACT_NET.md](./34_CONTRACT_NET.md)
- [35_AUCTION.md](./35_AUCTION.md)
- [36_CONSENSUS.md](./36_CONSENSUS.md)
- [37_DEADLOCK.md](./37_DEADLOCK.md)
- [38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md)
- [39_SUPERVISION.md](./39_SUPERVISION.md)

### 8.3 PMP first-class

- [100_PMP_OVERVIEW.md](./100_PMP_OVERVIEW.md)
- [101_WBS.md](./101_WBS.md)
- [102_RACI.md](./102_RACI.md)
- [103_RISK_REGISTER.md](./103_RISK_REGISTER.md)
- [104_CHANGE_CONTROL.md](./104_CHANGE_CONTROL.md)

---

## 九、内核循环 v6 vs v7

### 9.1 v6 内核循环

```python
# v6 ~ 200 行
while not goal_achieved:
    value = await critic.evaluate(state)
    action = await planner.next_action(state, value)
    observation = await executor.execute(action)
    state.beliefs = await update_beliefs(observation)
    await save_checkpoint(state)
```

### 9.2 v7 内核循环(增强)

```python
# v7 ~ 250 行
while not goal_achieved:
    # v7: Supervisor 检查
    if supervisor:
        violation = await supervisor.monitor(state)
        if violation:
            await handle_violation(violation, state)
    
    # v7: Invariant checks
    assert_task_liveness(state)                # I-9
    
    # v6: Critic advisory
    value = await critic.evaluate(state)
    
    # v7: Policy check(执行前)
    policy_result = policy_engine.evaluate(state)
    
    # v6: Planner decision
    action = await planner.next_action(state, value, state.constraints)
    
    # v6: Execute
    observation = await executor.execute(action)
    state.beliefs = await update_beliefs(observation)
    
    # v7: Constraint Propagation (I-12)
    if observation.affects_constraints:
        await propagate_constraints(...)
    
    # v6: Checkpoint (I-3)
    await save_checkpoint(state)
```

---

## 十、删除 / 废弃

### 10.1 删除项

- ❌ v6 §01 Critic 强制 recommendation(改为 advisory)
- ❌ v6 §01 Belief 注入 system prompt(改为 user message)
- ❌ v6 §02 单一 Belief Store(改为 L3 + Knowledge Graph)
- ❌ v6 §05 单一 Persistence backend(增加 Adapter)

### 10.2 保留但改进

- ✅ 5 原语 + 4 级层次 → + 3 原语 + Supervisor
- ✅ Agent ⊥ Workflow → 同
- ✅ Footprint Ladder → 同
- ✅ Blueprint → 同

---

## 十一、命名空间变化

| v6 | v7 | 说明 |
|----|----|------|
| `v6_kernel.py` | `v7/kernel/loop.py` | 模块化 |
| `v6/agents/` | `v7/agents/` | 同 |
| `v6/sandbox/` | `v7/sandbox/` | 同 |
| `v6/primitives.py` | `v7/kernel/primitives.py` | 拆模块 |
| - | `v7/cognition/` | 新增 |
| - | `v7/orchestration/` | 新增 + 拆分 |
| - | `v7/pmp/` | 新增 |
| - | `v7/supervisor/` | 新增 |

---

## 十二、API 变化

### 12.1 新增 API

```python
# Supervisor
Supervisor(id, supervised_agents, monitoring_strategy, checks, ...)
SupervisorCheck(id, name, evaluate)

# Constraint
Constraint(id, type, scope, formal, state, ...)
ConstraintStore.add, .get_active, .propagate

# Contract
Contract(id, parties, terms, status, ...)
ContractNetManager.announce, .bid, .award
Auction.run_vickrey
Consensus.propose, .vote

# Requirement
Requirement(id, type, formal, verification_method, ...)
RequirementEngine.capture, .parse, .formalize, .validate

# PMP
ProjectCharter, WBS, RACI, RiskRegister, ChangeRequest
```

### 12.2 修改 API

```python
# Goal (v6 → v7)
# 新增:supervisor_id, constraint_refs, contract_refs, deadline

# Plan (v6 → v7)
# 新增:decomposition_strategy, critical_path

# Action (v6 → v7)
# 新增:parent_operation_id, supervisor_id

# Belief (v6 → v7)
# 新增:decay_rate, formal, triggers_propagation
```

---

## 十三、消息协议演进

### 13.1 V6MP → V7MP

```python
class V7MessageType(str, Enum):
    # v6 继承(部分改名)
    GOAL_CREATE = 'goal.create'
    PLAN_CREATE = 'plan.create'
    ACTION_REQUEST = 'action.request'
    OBSERVATION_REPORT = 'observation.report'
    BELIEF_ASSERT = 'belief.assert'
    # ...
    
    # v7 新增
    REQUEST_CREATE = 'request.create'
    CONSTRAINT_DECLARE = 'constraint.declare'
    CONSTRAINT_VIOLATED = 'constraint.violated'
    CONTRACT_PROPOSE = 'contract.propose'
    CONTRACT_AWARD = 'contract.award'
    CONTRACT_BREACH = 'contract.breach'
    CNP_ANNOUNCEMENT = 'cnp.announcement'
    CNP_BID = 'cnp.bid'
    CNP_AWARD = 'cnp.award'
    AUCTION_START = 'auction.start'
    AUCTION_BID = 'auction.bid'
    AUCTION_RESULT = 'auction.result'
    CONSENSUS_PROPOSE = 'consensus.propose'
    CONSENSUS_VOTE = 'consensus.vote'
    CONSENSUS_COMMIT = 'consensus.commit'
    DEADLOCK_DETECTED = 'deadlock.detected'
    RACE_DETECTED = 'race.detected'
    SUPERVISOR_VIOLATION = 'supervisor.violation'
```

---

## 十四、Adapter 演进

### 14.1 5 Adapter 继承

| Adapter | v6 | v7 增强 |
|---------|----|----|
| Persistence | SQLite/PG | + 实现 + abstraction |
| Sandbox | local/docker | + 6 backend |
| Memory | v6-local/Honcho/mem0 | + 7 backend |
| Model | 6 provider | + capability 协商 |
| Channel | 17 channel(计划) | 实施 |

### 14.2 新增 Adapter(可扩展)

- ConstraintStore(实现多种 backend)
- IntentParser(LLM-based / Rule-based)
- SkillLibrary
- ReflectionStore

---

## 十五、Telemetry 演进

| v6 | v7 |
|----|----|
| OTel + Cost | + Constraint metrics |
|  | + Supervisor metrics |
|  | + Consensus metrics |
|  | + Deadlock metrics |
|  | + Race metrics |

新增 OTel spans:
- `v7.constraint.propagate`
- `v7.supervisor.check.{name}`
- `v7.deadlock.detect`
- `v7.race.detect`
- `v7.consensus.{op}`
- `v7.cnp.{op}`

---

## 十六、Plugin 系统

### 16.1 v6 Plugin

- 6 lifecycle hook
- MUST NOT modify core
- 自动发现

### 16.2 v7 Plugin

- 同 v6
- + Plugin 可订阅 Supervisor 事件
- + Plugin 可注册 Constraint 监控
- + Plugin 可注册新的 Goal 类型

---

## 十七、性能预期

| 指标 | v6 | v7 |
|------|----|----|
| Cache hit rate | ≥ 90% | ≥ 90%(同) |
| Cost per task | baseline | -5%(形式化开销) |
| Task completion rate | baseline | +30%(vs Claude Code 裸) |
| Constraint propagation | 不支持 | < 5ms / 节点 |
| Deadlock detection | 不支持 | < 100ms |
| Supervisor overhead | 不支持 | < 5%(active mode) |
| Consensus latency | 不支持 | < 10s |
| Doc size | 250KB | 20MB+ |

---

## 十八、迁移指南

### 18.1 v6 → v7 代码迁移

```python
# v6 Goal
goal = Goal(description='...', priority=0.8)

# v7 Goal
goal = Goal(
    description='...',
    priority=0.8,
    cost_budget_usd=50.0,
    supervisor_id='sup_001',
    constraint_refs=['c_001', 'c_002'],
)
```

### 18.2 关键迁移点

1. **Supervisor 配置**:每个 Agent 必须挂 Supervisor
2. **Constraint**:从 Belief 拆出 first-class
3. **Contract**:多 Agent 场景必加
4. **不变量**:代码需过 I-8 ~ I-12 校验

---

## 十九、向后兼容

### 19.1 v7 不向后兼容 v6

v6 → v7 是演进,不是兼容:
- ✅ 概念保留(5 原语 / Agent ⊥ Workflow / Adapter)
- ❌ API 改名(`v6_kernel.py` → `v7/kernel/loop.py`)
- ❌ 行为变化(Critic 强制 → advisory)
- ❌ 新增必填字段(Goal.supervisor_id)

### 19.2 迁移策略

1. **并行运行**:v6 + v7 同时跑
2. **逐步迁移**:新功能用 v7,旧功能保留 v6
3. **完全切换**:Phase 6 切到 v7

---

## 二十、总结

v7 = v6 + 形式化 + 工业化 + 涌现承诺

| 维度 | 提升 |
|------|------|
| 需求理解 | Constraint Graph + Drift Detection |
| 约束保留 | I-12 + Interaction Constraints State Machine |
| 多 Agent 协作 | CNP / Auction / Consensus 形式化协议 |
| 死锁/竞争 | T-3 / T-4 算法保证 |
| 监督 | Monitor-Actor + 5 类 Check |
| 自反思 | 元认知循环 + 反理性化 |
| PMP | WBS / RACI / Risk / Change first-class |
| 理论 | 7 形式化定理 |

---

> **下一篇**:[124_GLOSSARY.md](./124_GLOSSARY.md) — 术语表