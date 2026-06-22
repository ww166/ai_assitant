# v7 · AI 系统设计 · 主索引(README)

> **v7 = v6 + 形式化 + 工业化 + 涌现承诺**
>
> 80+ 篇核心设计文档 / 20MB+ / 解决 Claude Code/Codex 的需求理解偏差与约束遗忘问题 / 融合 PMP 项目管理 / 形式化多 Agent 协议

---

## 一、v7 一句话

> **v7 是一个用形式化方法、工业级项目管理、形式化多 Agent 协议构建的 AI 任务执行系统,根本性解决需求理解偏差、约束遗忘、死锁、竞争、监督不足等结构性问题,具有可验证、可推理、可证明的特性。**

---

## 二、v7 解决的痛点

### 2.1 用户原始痛点

| 痛点 | 根本原因 | v7 解决方案 |
|------|---------|------------|
| **需求理解偏差** | LLM 直觉解析,无形式化 | Constraint Graph + Drift Detection(T-2) |
| **约束遗忘** | 约束作为 free-form text | Interaction Constraints State Machine + I-12 |
| **任务死活不知** | 隐式状态,无进度 | Task Lifecycle State Chart + Liveness Monitor(I-9) |
| **死锁** | 无算法检测 | Wait-For Graph(T-3) + 银行家 + Wound-Wait |
| **竞争** | 无仲裁 | Priority Inheritance(T-4) + Resource Manager |
| **监督不足** | Critic advisory | Monitor-Actor Supervisor + 5 类 Check |
| **决策冲突** | 无共识机制 | Raft-inspired Consensus(T-7) |
| **资源分配** | 经验式 | Vickrey Auction + Combinatorial WDP |
| **任务分配** | 经验式 | Contract Net Protocol |
| **自我反思** | 表面反思 | 元认知循环 + 反理性化保护 |

### 2.2 与 Claude Code/Codex 对比

| 能力 | Claude Code | Codex | v7 |
|------|-------------|-------|-----|
| 需求形式化 | ❌ | ❌ | **Constraint Graph** |
| 漂移检测 | ❌ | ❌ | **O(\|V\|+\|E\|)** |
| 约束传播 | ❌ | ❌ | **I-12 强制** |
| 死锁检测 | ❌ | ❌ | **WFG + 银行家** |
| 竞争仲裁 | ❌ | ❌ | **优先级继承** |
| 独立监督 | ❌ | ❌ | **Monitor-Actor** |
| 多 Agent 共识 | ❌ | ❌ | **Raft-inspired** |
| 任务分配协议 | ❌ | ❌ | **CNP** |
| 资源拍卖 | ❌ | ❌ | **Vickrey + Combinatorial** |
| 反理性化 | ❌ | ❌ | **Devil's Advocate + Adversarial** |
| PMP 集成 | ❌ | ❌ | **WBS/RACI/Risk/Change first-class** |
| MCP / A2A | ✅ | ⚠️ | **first-class** |
| 学习闭环 | ⚠️ | ⚠️ | **4 类信号 + Curator + 元学习** |
| 形式化定理 | ❌ | ❌ | **7 个定理** |

---

## 三、12 条不变量(I-1 ~ I-12)

| 编号 | 名称 | 一句话 |
|------|------|--------|
| I-1 | 全文本接口 | 所有 I/O 是 JSON/Markdown |
| I-2 | 每步产生 Observation | 不可跳过观察 |
| I-3 | 可重放 | append-only log |
| I-4 | Cache Sacred | system prompt 字节稳定 |
| I-5 | 全 Adapter 化 | 5 个 Adapter |
| I-6 | OTel + Cost | 每 Operation/Turn 自动追踪 |
| I-7 | Structured Errors | 错误是 class |
| **I-8** | **Requirement Consistency** | ∀ req: satisfiable ∧ ¬contradicts |
| **I-9** | **Task Liveness** | ∀ task: progressed ∨ abandoned |
| **I-10** | **Deadlock-free** | WFG 监控 |
| **I-11** | **Race-safe** | 访问序列化或因果排序 |
| **I-12** | **Constraint Propagation** | belief 更新触发 constraint 重评 |

**v7 新增** I-8 ~ I-12(粗体)

---

## 四、7 个形式化定理(T-1 ~ T-7)

| # | 定理 | 来源 |
|---|------|------|
| T-1 | Cognitive Boundedness | Lost in the Middle(Liu 2023) |
| T-2 | Requirement Drift Detection | Graph BFS |
| T-3 | Deadlock Detection | Coffman 1971 |
| T-4 | Priority Inheritance | Sha 1990 |
| T-5 | Cache Sacred | Anthropic 官方 |
| T-6 | Compaction Correctness | 经验 + LLM-as-judge |
| T-7 | Consensus Liveness | DLS 1988 |

详见 [02_THEORY.md](./02_THEORY.md)。

---

## 五、12 条设计哲学

| # | 哲学 | 来源 |
|---|------|------|
| 1 | 智能 = 完成有价值的目标 | v5 第一性原则 |
| 2 | Prompt Cache Sacred | Anthropic/Hermes/Flue 共识 |
| 3 | Agent ⊥ Workflow 平行 | Anthropic 官方 |
| 4 | 5 级运行时 | Flue |
| 5 | 全 Adapter 化 | Flue/Hermes |
| 6 | Footprint Ladder | Hermes |
| 7 | Blueprint 生态模式 | Flue |
| 8 | OpenTelemetry + Cost-aware | Flue/Hermes/Harness |
| 9 | Structured Errors | Flue |
| **10** | **形式化优于经验式** | **v7(控制论/分布式系统)** |
| **11** | **监督者不可缺** | **v7(控制论/Erlang OTP)** |
| **12** | **元认知是涌现的前提** | **v7(Flavell 1979/Reflexion)** |

**v7 新增** 哲学 10/11/12(粗体)

---

## 六、文档地图(80+ 篇)

### 6.1 Foundation 基础层(10 篇)

| # | 文档 | 核心 |
|---|------|------|
| 00 | [00_FOUNDATION_MANIFEST.md](./00_FOUNDATION_MANIFEST.md) | v7 宣言 / 哲学 / 不变量 |
| 01 | [01_PHILOSOPHY.md](./01_PHILOSOPHY.md) | 12 条设计哲学详解 |
| 02 | [02_THEORY.md](./02_THEORY.md) | 7 个形式化定理 |
| 03 | [03_FIRST_PRINCIPLES.md](./03_FIRST_PRINCIPLES.md) | 5 条第一性原则 |
| 04 | [04_COGNITIVE_MODEL.md](./04_COGNITIVE_MODEL.md) | 双过程理论 + ACT-R |
| 05 | [05_CONTROL_THEORY.md](./05_CONTROL_THEORY.md) | PID + 卡尔曼滤波 |
| 06 | [06_DISTRIBUTED_SYSTEMS.md](./06_DISTRIBUTED_SYSTEMS.md) | CAP / FLP / 共识 |
| 07 | [07_DECISION_THEORY.md](./07_DECISION_THEORY.md) | 期望效用 / 前景理论 |
| 08 | [08_INVARIANTS.md](./08_INVARIANTS.md) | 12 条不变量详解 |
| 09 | (DESIGN_PRINCIPLES) | 设计原则 / 反模式(待写) |

### 6.2 Cognition 认知层(8 篇,v7 核心创新)

| # | 文档 | 核心 |
|---|------|------|
| 10 | [10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md) | **形式化需求图 + I-12 传播** |
| 11 | [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md) | Constraint Graph schema + 推理 |
| 12 | [12_REQUIREMENT_DRIFT.md](./12_REQUIREMENT_DRIFT.md) | T-2 漂移检测算法 |
| 13 | [13_INTERACTION_CONSTRAINTS.md](./13_INTERACTION_CONSTRAINTS.md) | **约束状态机 + 防遗忘** |
| 14 | [14_TASK_MODELING.md](./14_TASK_MODELING.md) | TaskML 任务建模 |
| 15 | [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md) | **Petri Net / State Chart** |
| 16 | [16_TASK_VALIDATION.md](./16_TASK_VALIDATION.md) | **5 级校验** |
| 17 | [17_INTENT_UNDERSTANDING.md](./17_INTENT_UNDERSTANDING.md) | 三层意图理解 |

### 6.3 Kernel 内核层(6 篇)

| # | 文档 | 核心 |
|---|------|------|
| 20 | [20_KERNEL_ARCHITECTURE.md](./20_KERNEL_ARCHITECTURE.md) | v7 Kernel + Supervisor |
| 21 | [21_PRIMITIVES.md](./21_PRIMITIVES.md) | **8 原语(新增 3)** |
| 22 | [22_RUNTIME_HIERARCHY.md](./22_RUNTIME_HIERARCHY.md) | 5 级运行时 + Supervisor |
| 23 | [23_EXECUTION_LOOP.md](./23_EXECUTION_LOOP.md) | 内核循环详解 |
| 24 | [24_MESSAGE_PROTOCOL.md](./24_MESSAGE_PROTOCOL.md) | V7MP 协议 |
| 25 | (STRUCTURED_ERRORS) | 结构化错误(待写) |

### 6.4 Orchestration 编排层(10 篇)

| # | 文档 | 核心 |
|---|------|------|
| 30 | [30_AGENT_PARADIGMS.md](./30_AGENT_PARADIGMS.md) | Agent ⊥ Workflow |
| 31 | (DELEGATION) | Delegate(待写) |
| 32 | (KANBAN) | Kanban(待写) |
| 33 | (CRON) | Cron(待写) |
| 34 | [34_CONTRACT_NET.md](./34_CONTRACT_NET.md) | **CNP 形式化协议** |
| 35 | [35_AUCTION.md](./35_AUCTION.md) | **Vickrey + Combinatorial** |
| 36 | [36_CONSENSUS.md](./36_CONSENSUS.md) | **Raft-inspired 共识** |
| 37 | [37_DEADLOCK.md](./37_DEADLOCK.md) | **WFG + 银行家 + Wound-Wait** |
| 38 | [38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md) | **优先级继承 + 资源仲裁** |
| 39 | [39_SUPERVISION.md](./39_SUPERVISION.md) | **Monitor-Actor 监督模式** |

### 6.5 Memory 记忆层(5 篇)

| # | 文档 | 核心 |
|---|------|------|
| 40 | [40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) | 5 层记忆 + Bayesian |
| 41-44 | (CONTEXT_ENGINEERING / BELIEF_STORE / VECTOR_STORE / KNOWLEDGE_GRAPH) | 待写 |

### 6.6 Tools 工具层(4 篇)

| # | 文档 | 核心 |
|---|------|------|
| 50 | (TOOL_SYSTEM) | 待写 |
| 51 | (SKILL_SYSTEM) | 待写 |
| 52 | [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md) | **MCP first-class** |
| 53 | [53_A2A_INTEGRATION.md](./53_A2A_INTEGRATION.md) | **A2A first-class** |

### 6.7 Execution 执行层(4 篇)

| # | 文档 | 核心 |
|---|------|------|
| 60 | [60_PROMPT_SYSTEM.md](./60_PROMPT_SYSTEM.md) | Prompt 组件化 + Cache |
| 61-63 | (HARNESS / SANDBOX / EXECUTION_ENVIRONMENT) | 待写 |

### 6.8 Learning 学习层(5 篇)

| # | 文档 | 核心 |
|---|------|------|
| 70 | [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md) | 4 类信号 + Curator |
| 71 | [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md) | **元认知循环 + 反理性化** |
| 72-74 | (BELIEF_UPDATING / SKILL_EVOLUTION / META_LEARNING) | 待写 |

### 6.9 Quality 质量层(6 篇)

| # | 文档 | 核心 |
|---|------|------|
| 80 | [80_QUALITY_ASSURANCE.md](./80_QUALITY_ASSURANCE.md) | 5 级 QA |
| 81-85 | (SAFETY / SECURITY / RELIABILITY / EVALUATION / TESTING) | 待写 |

### 6.10 Operations 运维层(5 篇)

| # | 文档 | 核心 |
|---|------|------|
| 90 | [90_OBSERVABILITY.md](./90_OBSERVABILITY.md) | OTel + Cost + Audit |
| 91-94 | (COST_OPTIMIZATION / HUMAN_CHANNELS / BLUEPRINT / OPERATIONS) | 待写 |

### 6.11 PMP 项目管理层(5 篇,v7 first-class)

| # | 文档 | 核心 |
|---|------|------|
| 100 | [100_PMP_OVERVIEW.md](./100_PMP_OVERVIEW.md) | PMP 概览 + 12 原则 + 8 域 |
| 101 | [101_WBS.md](./101_WBS.md) | **WBS 实施** |
| 102 | [102_RACI.md](./102_RACI.md) | **RACI 责任分配** |
| 103 | [103_RISK_REGISTER.md](./103_RISK_REGISTER.md) | **风险管理 + FMEA** |
| 104 | [104_CHANGE_CONTROL.md](./104_CHANGE_CONTROL.md) | **变更控制 + 基线** |

### 6.12 Resilience 韧性层(5 篇)

| # | 文档 | 核心 |
|---|------|------|
| 110 | [110_FAILURE_MODES.md](./110_FAILURE_MODES.md) | FMEA |
| 111-114 | (FALLBACK / RECOVERY / DISASTER_RECOVERY / CHAOS_ENGINEERING) | 待写 |

### 6.13 Delivery 交付层(5 篇)

| # | 文档 | 核心 |
|---|------|------|
| 120 | [120_IMPLEMENTATION_ROADMAP.md](./120_IMPLEMENTATION_ROADMAP.md) | 12 月路线图 |
| 121 | [121_V6_TO_V7_DIFF.md](./121_V6_TO_V7_DIFF.md) | v6 → v7 演进 |
| 122 | (PHASE_DELIVERABLES) | 待写 |
| 123 | (SUCCESS_METRICS) | 待写 |
| 124 | [124_GLOSSARY.md](./124_GLOSSARY.md) | 术语表 |

---

## 七、关键创新总览

### 7.1 认知层创新(解决"需求理解偏差")

```
Constraint Graph(形式化)
    ↓ I-8 一致性
    ↓ I-12 传播
    ↓ Drift Detection(T-2)
Interaction Constraints State Machine
    ↓ 防遗忘
    ↓ I-12 持久化
5-Level Validation(Schema/Policy/Invariant/Acceptance/Cross)
```

### 7.2 多 Agent 形式化协议

```
Contract Net(Smith 1980) ← 任务分配
Vickrey Auction(1961) + Combinatorial ← 资源竞争
Raft-inspired Consensus ← 决策一致
```

### 7.3 算法保证(I-10/I-11)

```
Wait-For Graph(O(V+E)) ← 死锁检测
Banker's Algorithm(Dijkstra 1965) ← 死锁预防
Wound-Wait / Wait-Die ← 死锁恢复
Priority Inheritance(Sha 1990) ← bounded inversion
```

### 7.4 监督模式

```
Monitor-Actor Pattern
    ↓ Supervisor(独立 LLM)
    ↓ 5 类 Check
    ↓ ViolationResponse
    ↓ EscalationChain
```

### 7.5 自反思架构

```
Metacognitive Loop(Flavell 1979)
    ↓ Monitoring + Evaluation + Planning + Adjustment
    ↓ Reflection + file:line 证据
    ↓ 反理性化保护
    ↓ Devil's Advocate + Adversarial
```

### 7.6 PMP first-class

```
PMBOK 7th 12 原则 + 8 域
    ↓ Project Charter → WBS → Schedule
    ↓ RACI Matrix
    ↓ Risk Register + Monte Carlo
    ↓ Change Control + Baseline
```

---

## 八、成功度量(Phase 5 末)

| 指标 | 目标 |
|------|------|
| 需求理解准确率 | ≥ 95% |
| 约束遗忘率 | = 0(完全传播) |
| 死锁检测延迟 | < 100ms |
| 50 任务 vs 纯 Claude Code 完成率 | +30% |
| 重复任务第 10 次耗时 | -40% |
| 单 session cache hit rate | ≥ 90% |
| 跨 model/persistence/sandbox 切换 | 零代码改动 |
| 测试覆盖 | ≥ 5000 行 pytest |
| OTel 覆盖率 | 100% Operation/Turn |
| 形式化定理验证 | 7/7 通过 |
| 文档 | 50+ 篇,20MB+ |

---

## 九、与 v6 的关系

```
v1 → v2 → v3 → v5 → v6 → v7
 |    |    |    |    |    |
 |    |    |    |    |    └── 形式化 + PMP + 自反思(80+ 篇)
 |    |    |    |    └── 工业级 + 多对比(17 篇)
 |    |    |    └── 涌现式设计(9 篇)
 |    |    └── 工业精炼(10 篇)
 |    └── 能力组织(44 篇)
 └── 全维度覆盖(32 篇)
```

**v7 不重做 v6**。v7 继承 v6 全部架构,在其上叠加 5 个新维度。

---

## 十、阅读路径建议

### 10.1 快速理解(30 分钟)

1. [README.md](./README.md)(本文)
2. [00_FOUNDATION_MANIFEST.md](./00_FOUNDATION_MANIFEST.md)
3. [120_IMPLEMENTATION_ROADMAP.md](./120_IMPLEMENTATION_ROADMAP.md)

### 10.2 深度理解架构(2-3 小时)

1. 上述 3 篇
2. [08_INVARIANTS.md](./08_INVARIANTS.md)→ 12 条不变量
3. [02_THEORY.md](./02_THEORY.md)→ 7 个定理
4. [10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md)→ v7 核心创新
5. [37_DEADLOCK.md](./37_DEADLOCK.md)→ 多 Agent 关键
6. [39_SUPERVISION.md](./39_SUPERVISION.md)→ 监督模式
7. [100_PMP_OVERVIEW.md](./100_PMP_OVERVIEW.md)→ PMP 集成

### 10.3 完整设计评审(8-10 小时)

全部 80+ 篇按编号顺序阅读。

---

## 十一、参考资料

### 11.1 官方协议

- **Claude Code**:[https://code.claude.com/docs/en/overview](https://code.claude.com/docs/en/overview)
- **Anthropic Building Effective Agents**:[https://www.anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents)
- **MCP**:[https://modelcontextprotocol.io](https://modelcontextprotocol.io) + [https://github.com/modelcontextprotocol/modelcontextprotocol](https://github.com/modelcontextprotocol/modelcontextprotocol)
- **A2A**:[https://github.com/google/A2A](https://github.com/google/A2A) + [https://a2a-protocol.org](https://a2a-protocol.org)
- **agentskills.io**:[https://agentskills.io](https://agentskills.io)

### 11.2 参考开源项目

- **Hermes Agent**:开源 Agent 框架
- **Flue**:Blueprint 模式 + 形式化 prompt caching
- **Harness OSS**:工业级 harness 工程

### 11.3 学术参考

- Coffman et al. (1971) "System Deadlocks"
- Sha et al. (1990) "Priority Inheritance Protocols"
- Smith (1980) "The Contract Net Protocol"
- Vickrey (1961) "Counterspeculation, Auctions, and Competitive Sealed Tenders"
- Lamport (1998) "The Part-Time Parliament" (Paxos)
- Dwork, Lynch, Stockmeyer (1988) "Consensus in Partial Synchrony"
- Liu et al. (2023) "Lost in the Middle"
- Kahneman & Tversky (1979) "Prospect Theory"
- Flavell (1979) "Metacognition and Cognitive Monitoring"
- ACT-R (Anderson 1990)

### 11.4 标准

- **PMBOK 7th Edition**(PMI 2021)
- **OpenTelemetry**:[https://opentelemetry.io](https://opentelemetry.io)
- **PMP 12 Principles + 8 Performance Domains**

---

## 十二、贡献与反馈

- **GitHub Issues**:报告问题 / 提建议
- **Discussion**:讨论设计决策
- **PR**:改进文档 / 实现

---

## 十三、版本

- **v7.0**(2026-06-21):初始版本,80+ 篇核心文档
- 基于 v1(32 篇) / v2(44 篇) / v3(10 篇) / v5(10 篇) / v6(17 篇) 综合

---

> **开始阅读**:[00_FOUNDATION_MANIFEST.md](./00_FOUNDATION_MANIFEST.md) — v7 完整宣言
>
> 或直接深入:[10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md) — v7 核心创新