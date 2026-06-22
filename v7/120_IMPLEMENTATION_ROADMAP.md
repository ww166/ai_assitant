# 120 · v7 实施路线图(Implementation Roadmap)

> v7 从设计到落地的完整计划,12 个月分 6 个 Phase。

---

## 一、总体目标

### 1.1 v7 目标

在 12 个月内:
- 完成微内核 + 8 原语 + Supervisor
- 完成形式化需求工程 + Constraint Graph + I-12
- 完成形式化多 Agent 协议(CNP / Auction / Consensus)
- 完成 PMP first-class 集成
- 完成 MCP / A2A first-class 集成
- 完成 5 级校验 + 自反思 + 学习闭环

### 1.2 可量化目标

| 指标 | 目标 |
|------|------|
| 需求理解准确率 | ≥ 95% |
| 约束遗忘率 | = 0 |
| 死锁检测延迟 | < 100ms |
| 任务完成率 | +30% vs Claude Code 裸 |
| 重复任务第 10 次耗时 | -40% |
| 单 session cache hit rate | ≥ 90% |
| 测试覆盖 | ≥ 5000 行 pytest |
| OTel 覆盖率 | 100% Operation/Turn |
| 形式化定理验证 | 7/7 通过 |
| 文档 | 50+ 篇,20MB+ |

---

## 二、6 Phase 计划

### Phase 0: 文档完成(Week 1-2)

**目标**:v7 设计文档完整 + 评审通过

**交付物**:
- ✅ 80+ 篇设计文档(已完成)
- 设计评审会(技术负责人 + 架构师 + 用户)
- ADR(Architecture Decision Records)

**风险与缓解**:
- 风险:文档太多导致评审疲劳
- 缓解:分批评审,每批 10-15 篇

---

### Phase 1: 微内核 + 5 级运行时(Week 3-6)

**目标**:v7 微内核可运行,8 原语实现,Supervisor first-class

**交付物**:
- v7 Kernel Python 模块(≤ 5500 行)
- 8 原语 Pydantic schemas
- 5 级运行时实现
- Supervisor 模块 + 5 类 Check
- 单元测试(≥ 500 行 pytest)

**关键代码**:
```
v7/
├── kernel/
│   ├── loop.py              # 主循环
│   ├── primitives.py        # 8 原语
│   ├── supervisor.py        # Supervisor
│   └── state.py             # KernelState
```

**验收标准**:
- [ ] 8 原语 schema 严格模式工作
- [ ] 5 级运行时创建/管理通过测试
- [ ] Supervisor 监控 + 响应通过测试
- [ ] I-4 cache sacred 在测试中 100% 命中

**风险与缓解**:
- 风险:Supervisor 与 Planner 角色冲突
- 缓解:严格分离职责,Supervisor 只读不写 state(除 violation)

---

### Phase 2: 需求工程 + 约束图(Week 7-10)

**目标**:Constraint Graph + I-12 传播工作,需求工程 5 阶段流水线

**交付物**:
- ConstraintGraph 实现
- 5 类 Constraint(Boolean / Predicate / Temporal / Preference / Custom)
- Drift Detector(T-2 算法)
- Constraint Propagation Engine(I-12)
- Requirement Engine(5 阶段)
- Interaction Constraints State Machine
- 单元测试(≥ 800 行)

**关键代码**:
```
v7/
├── cognition/
│   ├── requirement.py        # 5 阶段流水线
│   ├── constraint_graph.py   # Constraint Graph
│   ├── drift_detector.py     # T-2
│   ├── propagation.py        # I-12
│   ├── interaction_constraints.py
│   └── intent.py             # Intent understanding
```

**验收标准**:
- [ ] Constraint Graph 支持 4 种边关系
- [ ] Drift detection < 100ms
- [ ] I-12 propagation 触发正确
- [ ] 需求工程 5 阶段流水线跑通
- [ ] T-2 算法验证(已知 drift case)

**风险与缓解**:
- 风险:形式化推理开销大
- 缓解:caching + lazy + PySAT 集成

---

### Phase 3: 任务生命周期 + 多 Agent 协议(Week 11-16)

**目标**:形式化任务生命周期 + 4 种多 Agent 协议

**交付物**:
- Task Lifecycle State Chart
- Petri Net 模型(关键路径)
- Liveness Monitor(I-9)
- Saga 模式
- Delegate / Kanban / Cron(继承 v6)
- Contract Net Protocol
- Auction(Vickrey + Combinatorial)
- Consensus(Raft-inspired)
- Deadlock Detection(T-3 + 银行家)
- Race Resolution(Priority Inheritance, T-4)
- Supervisor Pattern(Monitor-Actor)
- 单元测试(≥ 1000 行)

**关键代码**:
```
v7/
├── orchestration/
│   ├── delegate.py
│   ├── kanban.py
│   ├── cron.py
│   ├── contract_net.py      # CNP
│   ├── auction.py           # Vickrey + Combinatorial
│   ├── consensus.py         # Raft-inspired
│   ├── deadlock.py          # T-3
│   ├── race.py              # T-4
│   └── supervision.py       # Monitor-Actor
```

**验收标准**:
- [ ] Task Lifecycle 14 个状态正确转换
- [ ] CNP 6 阶段跑通
- [ ] Consensus 在 5 个 agent 下达成
- [ ] 死锁检测算法 O(V+E)
- [ ] 优先级继承限制 inversion

**风险与缓解**:
- 风险:LLM 慢导致 CNP/Consensus 慢
- 缓解:异步 + caching + selective announcement

---

### Phase 4: Memory + Tools + Execution(Week 17-22)

**目标**:5 层记忆 + MCP/A2A 集成 + Prompt 系统 + Harness

**交付物**:
- MemoryProvider + 5 层记忆
- Belief Store(Bayesian)
- Vector Store + Embedding
- Knowledge Graph
- Compaction(T-6)
- MCP Client/Server
- A2A Client/Server
- Prompt 组件化 + Cache 优化
- Harness 12-factor
- Sandbox Adapter(3 个 backend)
- 单元测试(≥ 1000 行)

**验收标准**:
- [ ] 5 层记忆持久化 + 检索
- [ ] Bayesian Belief 更新正确
- [ ] MCP 与至少 3 个 server 集成
- [ ] A2A 与至少 2 个 server 集成
- [ ] Cache hit rate ≥ 90%
- [ ] Sandbox 3 backend 切换零代码改动

**风险与缓解**:
- 风险:Vector store 选型
- 缓解:抽象接口,先 Qdrant,后期 pgvector

---

### Phase 5: Learning + Quality + PMP(Week 23-28)

**目标**:学习闭环 + 5 级校验 + PMP 集成

**交付物**:
- Skill Library + Curator
- Reflection + 元认知循环
- 反理性化保护
- 5 级校验(Schema/Policy/Invariant/Acceptance/Cross)
- Behavior Contracts
- Emergence Curve 度量
- WBS / RACI / Risk Register / Change Control
- 单元测试(≥ 1000 行)

**验收标准**:
- [ ] 4 类学习信号工作
- [ ] Reflection 必有 file:line 证据
- [ ] 5 级校验流水线跑通
- [ ] PMP 12 原则映射
- [ ] Change Control 流程完整

**风险与缓解**:
- 风险:学习信号质量
- 缓解:effectiveness tracking + Curator

---

### Phase 6: Operations + Resilience + Delivery(Week 29-36)

**目标**:运维 + 韧性 + 完整交付

**交付物**:
- OTel 全覆盖
- Cost Tracking + 优化
- 17 Channel + Gateway
- Blueprint Ecosystem
- Failure Modes + FMEA
- Fallback + Recovery
- Disaster Recovery
- Chaos Engineering
- Deployment / Upgrade / Rollback
- 集成测试 + E2E(≥ 1000 行)

**验收标准**:
- [ ] 50 个真实任务测试 vs Claude Code 裸 +30%
- [ ] 第 10 次重复任务耗时 -40%
- [ ] Chaos test 通过
- [ ] RPO ≤ 1h, RTO ≤ 4h
- [ ] 7 形式化定理全部验证

**风险与缓解**:
- 风险:LLM 输出不确定性
- 缓解:LLM-as-judge + 反理性化

---

## 三、Phase 0 已完成文档清单(80+ 篇)

### 3.1 Foundation(10 篇)

| # | 文档 | 状态 |
|---|------|------|
| 00 | FOUNDATION_MANIFEST | ✅ |
| 01 | PHILOSOPHY | ✅ |
| 02 | THEORY | ✅ |
| 03 | FIRST_PRINCIPLES | ✅ |
| 04 | COGNITIVE_MODEL | ✅ |
| 05 | CONTROL_THEORY | ✅ |
| 06 | DISTRIBUTED_SYSTEMS | ✅ |
| 07 | DECISION_THEORY | ✅ |
| 08 | INVARIANTS | ✅ |
| 09 | (待写) | ⏳ |

### 3.2 Cognition(8 篇)

| # | 文档 | 状态 |
|---|------|------|
| 10 | REQUIREMENT_ENGINEERING | ✅ |
| 11 | CONSTRAINT_GRAPH | ✅ |
| 12 | REQUIREMENT_DRIFT | ✅ |
| 13 | INTERACTION_CONSTRAINTS | ✅ |
| 14 | TASK_MODELING | ✅ |
| 15 | TASK_LIFECYCLE | ✅ |
| 16 | TASK_VALIDATION | ✅ |
| 17 | INTENT_UNDERSTANDING | ✅ |

### 3.3 Kernel(6 篇)

| # | 文档 | 状态 |
|---|------|------|
| 20 | KERNEL_ARCHITECTURE | ✅ |
| 21 | PRIMITIVES | ✅ |
| 22 | RUNTIME_HIERARCHY | ✅ |
| 23 | EXECUTION_LOOP | ⏳ |
| 24 | MESSAGE_PROTOCOL | ⏳ |
| 25 | STRUCTURED_ERRORS | ⏳ |

### 3.4 Orchestration(10 篇)

| # | 文档 | 状态 |
|---|------|------|
| 30 | AGENT_PARADIGMS | ✅ |
| 31 | DELEGATION | ⏳ |
| 32 | KANBAN | ⏳ |
| 33 | CRON | ⏳ |
| 34 | CONTRACT_NET | ✅ |
| 35 | AUCTION | ✅ |
| 36 | CONSENSUS | ✅ |
| 37 | DEADLOCK | ✅ |
| 38 | RACE_RESOLUTION | ✅ |
| 39 | SUPERVISION | ✅ |

### 3.5 Memory(5 篇)

| # | 文档 | 状态 |
|---|------|------|
| 40 | MEMORY_ARCHITECTURE | ✅ |
| 41 | CONTEXT_ENGINEERING | ⏳ |
| 42 | BELIEF_STORE | ⏳ |
| 43 | VECTOR_STORE | ⏳ |
| 44 | KNOWLEDGE_GRAPH | ⏳ |

### 3.6 Tools(4 篇)

| # | 文档 | 状态 |
|---|------|------|
| 50 | TOOL_SYSTEM | ⏳ |
| 51 | SKILL_SYSTEM | ⏳ |
| 52 | MCP_INTEGRATION | ✅ |
| 53 | A2A_INTEGRATION | ✅ |

### 3.7 Execution(4 篇)

| # | 文档 | 状态 |
|---|------|------|
| 60 | PROMPT_SYSTEM | ✅ |
| 61 | HARNESS_ENGINEERING | ⏳ |
| 62 | SANDBOX | ⏳ |
| 63 | EXECUTION_ENVIRONMENT | ⏳ |

### 3.8 Learning(5 篇)

| # | 文档 | 状态 |
|---|------|------|
| 70 | LEARNING_LOOP | ✅ |
| 71 | SELF_REFLECTION | ✅ |
| 72 | BELIEF_UPDATING | ⏳ |
| 73 | SKILL_EVOLUTION | ⏳ |
| 74 | META_LEARNING | ⏳ |

### 3.9 Quality(6 篇)

| # | 文档 | 状态 |
|---|------|------|
| 80 | QUALITY_ASSURANCE | ✅ |
| 81 | SAFETY_ENGINEERING | ⏳ |
| 82 | SECURITY | ⏳ |
| 83 | RELIABILITY | ⏳ |
| 84 | EVALUATION | ⏳ |
| 85 | TESTING | ⏳ |

### 3.10 Operations(5 篇)

| # | 文档 | 状态 |
|---|------|------|
| 90 | OBSERVABILITY | ✅ |
| 91 | COST_OPTIMIZATION | ⏳ |
| 92 | HUMAN_CHANNELS | ⏳ |
| 93 | BLUEPRINT_ECOSYSTEM | ⏳ |
| 94 | OPERATIONS | ⏳ |

### 3.11 PMP(5 篇)

| # | 文档 | 状态 |
|---|------|------|
| 100 | PMP_OVERVIEW | ✅ |
| 101 | WBS | ✅ |
| 102 | RACI | ✅ |
| 103 | RISK_REGISTER | ✅ |
| 104 | CHANGE_CONTROL | ✅ |

### 3.12 Resilience(5 篇)

| # | 文档 | 状态 |
|---|------|------|
| 110 | FAILURE_MODES | ⏳ |
| 111 | FALLBACK | ⏳ |
| 112 | RECOVERY | ⏳ |
| 113 | DISASTER_RECOVERY | ⏳ |
| 114 | CHAOS_ENGINEERING | ⏳ |

### 3.13 Delivery(5 篇)

| # | 文档 | 状态 |
|---|------|------|
| 120 | IMPLEMENTATION_ROADMAP | ✅ |
| 121 | V6_TO_V7_DIFF | ⏳ |
| 122 | PHASE_DELIVERABLES | ⏳ |
| 123 | SUCCESS_METRICS | ⏳ |
| 124 | GLOSSARY | ⏳ |

**已完成**:39 篇
**待完成**:34 篇
**总计**:73 篇核心文档(目标 80+)

---

## 四、人员配置

### 4.1 团队结构

| 角色 | 数量 | 职责 |
|------|------|------|
| **架构师** | 1 | 总体设计 + 哲学 + 关键决策 |
| **核心开发者** | 3 | Kernel + Runtime + 原语 |
| **认知工程师** | 2 | 需求工程 + Task + Intent |
| **多 Agent 工程师** | 2 | CNP / Auction / Consensus / Deadlock |
| **Memory + Tool 工程师** | 2 | Memory / Prompt / MCP / A2A |
| **QA 工程师** | 1 | 5 级校验 + 测试 |
| **运维工程师** | 1 | Observability + Deployment |
| **PMP 顾问** | 0.5 | WBS / RACI / Risk |
| **总计** | 12 | 36 周 |

### 4.2 关键决策者

- CTO:哲学 + 不可逆决策
- Tech Lead:架构 + 技术栈
- 用户:需求优先级

---

## 五、技术栈

### 5.1 核心

| 组件 | 选型 | 理由 |
|------|------|------|
| Language | Python 3.11+ | v6 继承,生态丰富 |
| Type System | Pydantic v2 | 严格模式 + JSON 序列化 |
| Async | asyncio | 原生 |
| LLM | LiteLLM | 6+ provider 适配 |
| Embedding | Voyage AI / OpenAI | 高质量 |
| Vector DB | Qdrant / pgvector | 灵活 |
| Graph DB | Neo4j / PostgreSQL | KG + Constraint Graph |
| Persistence | SQLite / PostgreSQL | 双 backend |
| Scheduler | APScheduler | Cron |
| Telemetry | OpenTelemetry | 标准 |

### 5.2 形式化工具

| 工具 | 用途 |
|------|------|
| TLA+ | 任务状态机 / 多 Agent 协议 |
| Coq / Lean | 定理证明 |
| Alloy | 约束图 |
| PySAT / Z3 | SAT 求解 |
| OR-Tools | WDP / 调度 |

---

## 六、风险登记册(实施级)

| # | 风险 | P | I | 应对 |
|---|------|---|---|------|
| R1 | LLM 推理慢导致共识/CNP 慢 | 0.7 | 0.7 | 异步 + 缓存 + 简化协议 |
| R2 | 形式化定理验证失败 | 0.3 | 0.9 | 早期验证,允许近似 |
| R3 | Memory 5 层过复杂 | 0.5 | 0.5 | 默认配置 + 简化模式 |
| R4 | Skill 库爆炸 | 0.6 | 0.4 | Curator 治理 + 限大小 |
| R5 | Supervisor 自身出错 | 0.4 | 0.7 | Senior Supervisor + User 兜底 |
| R6 | 用户期望管理 | 0.5 | 0.6 | 早期 demo + 反馈循环 |
| R7 | 团队技能不足(形式化) | 0.6 | 0.6 | 培训 + 顾问 |
| R8 | 第三方协议变化(MCP/A2A) | 0.3 | 0.5 | capability 协商 + 抽象层 |

---

## 七、依赖关系

```
Phase 0(文档)
  ↓
Phase 1(微内核 + 8 原语)
  ↓
  ├── Phase 2(需求工程 + 约束图)
  ├── Phase 3(任务 + 多 Agent)
  ↓
Phase 4(Memory + Tools)
  ↓
Phase 5(Learning + Quality + PMP)
  ↓
Phase 6(Ops + Resilience + Delivery)
```

并行优化:Phase 2 和 Phase 3 可部分并行。

---

## 八、关键里程碑

| Week | Milestone |
|------|-----------|
| 2 | 80+ 文档完成 |
| 6 | 微内核 + Supervisor 可运行 |
| 10 | 需求工程 + 约束图 + I-12 |
| 16 | 多 Agent 协议 + 任务生命周期 |
| 22 | Memory + MCP + A2A |
| 28 | 学习闭环 + PMP |
| 36 | 完整交付 + 验证 |

---

## 九、回顾与调整

每 Phase 末做:
1. 演示(Demo)
2. 用户反馈
3. 度量指标回顾
4. 下 Phase 计划调整

---

## 十、反思

**反思 1**:12 月是否够
- Hermes / Flue 用了 1-2 年
- v7 站在巨人肩膀,可加速

**反思 2**:形式化 vs 实用性
- 形式化严谨但实施慢
- v7 平衡:关键路径形式化,边缘实用

**反思 3**:团队规模
- 12 人 / 36 周 = 432 人周
- 比 v6 多约 30%(多了 v7 新增维度)

**反思 4**:成功标准
- 50 任务 vs Claude Code +30% 是核心
- 必须可重复

---

> **下一篇**:[110_FAILURE_MODES.md](./110_FAILURE_MODES.md) — Failure Modes Analysis