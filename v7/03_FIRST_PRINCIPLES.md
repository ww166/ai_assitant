# 03 · 第一性原则(First Principles)

> v7 的 5 条第一性原则是哲学与定理之间的桥梁。
> 每条原则含:**陈述**、**数学化**、**工程映射**、**反例**、**v7 应用**。

---

## 原则 1 · 智能 = 完成有价值的目标

### 陈述

智能可定义为"在复杂环境中持续完成有价值目标的能力"。不是单纯的认知能力。

### 数学化

设:
- E = 环境(Environment)
- G = 目标集合(Goals)
- V(g) = 目标 g 的价值函数
- S(a) = 行为 a 的成功概率
- π: 状态 → 行为 策略(Policy)

则智能 I 定义为:

```
I = max_π  E[Σ_t γ^t · V(g_t) · S(π(s_t))]
```

其中 γ 是折扣因子(0 < γ < 1),t 是时间步。

**含义**:
- 智能是策略 π 的优化问题
- 价值 V 是用户定义的(主观)
- 成功 S 是可度量的(客观)
- 折扣 γ 体现"远期 vs 近期"的权衡

### 工程映射

| 抽象 | v7 工程组件 |
|------|-------------|
| E(环境) | Sandbox + Tool + Channel |
| G(目标) | Goal primitive(继承 v5/v6) |
| V(价值) | Value primitive + Reward model |
| S(成功) | success_criteria in Goal + Validation Pipeline |
| π(策略) | Agent Profile + Planner |
| 优化 | Learning Loop + Reflection |

### 反例(为什么反方错)

- ✋ "LLM benchmark(MMLU/HumanEval)高分 = 智能"
- ✊ v7 反驳:benchmark 是 V 的 proxy,但真正智能是 max V · S,benchmark 可能 V 错配(如追求格式而非价值)

### v7 应用

- 每个 Goal 必须有 success_criteria(机器可验证)
- Value 评估不仅是 LLM 自评,必须有外部 ground truth
- Learning Loop 用 I = ΣV · S 评估策略价值

---

## 原则 2 · 信息衰减必然(Information Decay is Inevitable)

### 陈述

任何有限 context window 下,信息随时间/距离衰减。这是 LLM 的根本约束。

### 数学化

由 T-1(Cognitive Boundedness):
```
R(t) = R₀ · exp(-λ · (t/C))
```

设信息 token 位置 x ∈ [0, C],位置越靠中间,recall 越低:
```
A(x) = α · (1 - |x/C - 0.5| · β)
```
其中 α, β 是模型常数。

### 工程映射

| 抽象 | v7 工程组件 |
|------|-------------|
| 衰减函数 | T-1 |
| 触发 Compaction | I-4 例外 + T-6 |
| 长期记忆 | MemoryProvider + Belief Store |
| 信息检索 | Vector Store + FTS |

### 反例

- ✋ "用 1M context window 解决"
- ✊ v7 反驳:即使 1M context,衰减仍然存在(Lost in the Middle);且成本线性增长,token 1M × N 次调用 = 巨大成本

### v7 应用

- 强制 Compaction 触发机制
- 重要信息(系统约束)放 system prompt(L0),而非 L1
- Belief 持久化到 Belief Store + Vector Store
- 关键决策 commit 到 append-only log(不可衰减)

---

## 原则 3 · 组合产生涌现(Composition Yields Emergence)

### 陈述

复杂系统的涌现来源于简单组件的组合,而非单一复杂组件。

### 数学化

设系统由 N 个组件构成,每个组件有 M 种状态:
- 不涌现:系统复杂度 = O(N · M)
- 涌现:系统复杂度 = O(M^N)

涌现 = 状态空间指数增长,产生新性质。

### 工程映射

| 抽象 | v7 工程组件 |
|------|-------------|
| 简单组件 | 5 原语 + 5 Adapter |
| 组合规则 | 6 条 Footprint Ladder |
| 涌现 | 多 Agent 协作 + Learning |

### 反例

- ✋ "一个超大 LLM 解决一切"
- ✊ v7 反驳:可验证性差,成本高,无组合灵活性;v7 微内核 + Adapter 才是涌现基础

### v7 应用

- 微内核 ≤ 5000 行(继承 v5)
- Adapter 化保证组件可替换
- Plugin 系统鼓励组合扩展
- 学习闭环将"涌现"转化为可度量指标

---

## 原则 4 · 监督是可靠性的前提(Supervision is Prerequisite for Reliability)

### 陈述

任何 agent 在没有独立监督者的情况下,都无法保证可靠性。

### 数学化

设:
- A = Agent(被监督)
- S = Supervisor(监督者)
- E_A = Agent 错误率(如 0.05)
- E_S = Supervisor 漏检率(如 0.10)
- P_S = Supervisor 监督率(如 1.00,即 100% 监督)

则系统失败率:
```
P_fail = E_A · (1 - P_S · (1 - E_S))
       = 0.05 · (1 - 1.0 · (1 - 0.10))
       = 0.05 · 0.10
       = 0.005
```

无监督时:P_fail = E_A = 0.05(失败率高 10 倍)

### 工程映射

| 抽象 | v7 工程组件 |
|------|-------------|
| Agent | v7 Kernel + Profile |
| Supervisor | [39_SUPERVISION.md](./39_SUPERVISION.md) |
| 监督协议 | Monitor-Actor Pattern |
| 漏检率 | 监督者能力(用 LLM-as-judge 量化) |

### 反例

- ✋ "agent 自评 = 监督"
- ✊ v7 反驳:同源错误(self-bias),agent 自评无法检测自己的盲点;必须独立实例

### v7 应用

- 每个 Agent 必须挂 Supervisor
- Supervisor 与 Agent 是不同 LLM instance(防同源)
- Supervisor 决策可被 override(by user)但不可被 Agent override
- 详见 [39_SUPERVISION.md](./39_SUPERVISION.md)

---

## 原则 5 · 形式化是可验证的前提(Formalization Enables Verification)

### 陈述

只有形式化设计才能被验证;非形式化设计只能被"经验"。

### 数学化

设设计 D 的可验证度 V(D):
- 完全形式化:V = 1.0(可用 model checker / theorem prover)
- 半形式化:V = 0.5(可代码 review)
- 非形式化:V = 0.0(只能靠跑测试)

经验测试覆盖率 C(execution paths),V(D) 与 C 关系:
```
Coverage_of_behavior = C · V(D)
```
即:即使 100% 测试覆盖,若 V(D)=0,实际行为覆盖仍可能是 0(因为设计本身未定义)

### 工程映射

| 抽象 | v7 工程组件 |
|------|-------------|
| 形式化方法 | 7 定理 + 12 不变量 |
| 形式化验证工具 | TLA+/Coq/Alloy(v7 选型) |
| 半形式化 | OpenAPI schema + State Machine 描述 |
| 非形式化 | LLM 决策(开放推理) |

### 反例

- ✋ "形式化太复杂,实际项目不需要"
- ✊ v7 反驳:关键路径(任务生命周期 / 死锁 / 需求一致)必须形式化;非关键路径(文案生成)用 LLM

### v7 应用

- 关键路径 5 个:任务 / 死锁 / 需求 / 竞争 / 共识 → 形式化
- 监督模式 → 形式化
- 内容生成 → LLM(非形式化)
- 详见 [10_REQUIREMENT_ENGINEERING](./10_REQUIREMENT_ENGINEERING.md) / [15_TASK_LIFECYCLE](./15_TASK_LIFECYCLE.md) / [37_DEADLOCK](./37_DEADLOCK.md) / [38_RACE_RESOLUTION](./38_RACE_RESOLUTION.md) / [36_CONSENSUS](./36_CONSENSUS.md)

---

## 5 条原则的关系

```
原则 1(智能定义) ──────┐
                        ├──→ 哲学 + 工程组件
原则 2(信息衰减) ──────┤
                        │
原则 3(组合涌现) ──────┤
                        │
原则 4(监督前提) ──────┤
                        │
原则 5(形式化前提) ────┘
```

原则 4 与原则 5 是 v7 相对 v6 的核心新增。

---

## 反思:本原则体系的遗漏

**反思 1**:是否遗漏?
- ✅ 涵盖:智能本质 / 信息约束 / 涌现机制 / 可靠性 / 可验证性
- ❓ 可能遗漏:能效(Energy Efficiency,大模型能耗)、可解释性(XAI)

**反思 2**:原则之间是否矛盾?
- 原则 3(组合涌现) vs 原则 5(形式化) → 不矛盾,组合涌现需要形式化定义组件接口
- 原则 4(监督) vs 原则 3(涌现) → 不矛盾,监督保证涌现的稳定性

**反思 3**:数学化是否过强?
- 原则 1 用 E[Σ γ^t V · S] 是简化模型,实际 V, S 复杂得多
- 但作为"原则"(principle)而非"定理"(theorem),简化是可接受的

---

> **下一篇**:[04_COGNITIVE_MODEL.md](./04_COGNITIVE_MODEL.md) — 双过程理论 + ACT-R + 认知架构