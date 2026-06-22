# v7 · AI系统设计 · 基础宣言(Foundation Manifest)

> **生成时间**:2026-06-21
> **作者视角**:基于 v1(32 篇) / v2(44 篇) / v3(10 篇) / v5(10 篇) / v6(17 篇) 综合演进,加上对 Claude Code / Codex / Anthropic / Google A2A / MCP / PMBOK 7 / Hermes / Flue / Harness OSS 的深度调研
> **核心命题**:用形式化方法解决需求理解偏差与约束遗忘问题,用 PMP 工业化框架保障大规模任务交付,用形式化多 Agent 协议解决死锁/竞争/监督问题
> **目标规模**:约 80 篇核心文档,目标 20MB+(约 30,000-50,000 行 Markdown)

---

## 〇、为什么需要 v7(根本命题)

### 0.1 Claude Code / Codex 的核心痛点(用户原始问题)

用户明确指出的痛点:
- **需求理解经常出现偏差**(requirements drift)
- **遗忘很多交互约束**(constraint forgetting)

这两个痛点的本质:
1. **需求理解偏差** → 系统在多轮对话中逐步偏离用户的真实意图,产生"对话越久越错"
2. **约束遗忘** → 用户早期声明的约束(风格/边界/格式/伦理)在长 context 中衰减

### 0.2 v6 在这些问题上的不足

v6 的微内核 + Belief Store 设计**部分**解决问题,但有根本不足:

| v6 不足 | 原因 |
|---------|------|
| **Belief 是 evidence 集合,不是约束图** | Belief 没有"如果 A 则必须 B"的形式语义 |
| **没有 drift 检测** | Belief 变化无传播链,无法检测不一致 |
| **5 级运行时不含 supervisor** | 5 级只覆盖"运行"维度,不覆盖"监管"维度 |
| **无形式化死锁/竞争处理** | 仅靠 Agent Profile + 反递归,缺算法保证 |
| **PMP 是第 19 章轻量提及** | 未 first-class,无法支撑复杂项目 |
| **自反思是单一结构(Reflection)** | 缺元认知循环 + 反理性化保护 |
| **任务管控是 Critic advisory** | 缺 Monitor-Actor 形式化监督 |

### 0.3 v7 的根本差异:**形式化 + 工业化 + 自反思**

```
v7 = v6(继承) + 形式化需求工程 + 形式化任务生命周期 + 形式化多 Agent 协议
    + PMP 项目管理(first-class) + 元认知自反思 + 监督模式 + 5 级校验

形式化 ≠ 死板。形式化 = 可验证、可推理、可证明。
```

### 0.4 v7 不重做 v6

v7 是 **v6 的演进**,不是重做:
- ✅ v6 的 5 原语 + 5 级运行时 + Agent⊥Workflow + 7 不变量 全部保留
- ✅ v6 的 16 篇文档作为前置基础
- ➕ v7 在 v6 之上叠加 5 个新维度:形式化需求/形式化任务/形式化协议/PMP/自反思
- ➕ v7 新增 5 条不变量(I-8 ~ I-12)+ 7 个形式化定理

---

## 一、v7 是什么(一句话)

> **v7 是一个用形式化方法、工业级项目管理、形式化多 Agent 协议构建的 AI 任务执行系统,旨在根本性解决需求理解偏差、约束遗忘、死锁、竞争、监督不足等结构性问题,具有可验证、可推理、可证明的特性。**

---

## 二、v7 的 12 条设计哲学

### 哲学 1(继承 v5):智能 = 完成有价值的目标

第一性原则,不讨论。

### 哲学 2(继承 v6):Prompt Cache Sacred

system prompt 字节稳定。来源:Anthropic 官方 / Hermes / Flue 三方共识。详见 [08_INVARIANTS](./08_INVARIANTS.md) I-4。

### 哲学 3(继承 v6):Agent ⊥ Workflow 平行

来源:Anthropic Building Effective Agents(2024-12 官方)。

### 哲学 4(继承 v6):5 级运行时

Agent/Harness/Session/Operation/Turn。来源:Flue。

### 哲学 5(继承 v6):全 Adapter 化

5 个 Adapter: Persistence / Sandbox / Memory / Model / Channel。

### 哲学 6(继承 v6):Footprint Ladder 6 阶

约束内核增长。来源:Hermes。

### 哲学 7(继承 v6):Blueprint 生态模式

agent-native package manager。来源:Flue。

### 哲学 8(继承 v6):OpenTelemetry + Cost-aware

每次 Operation/Turn 自动追踪 + 计费。

### 哲学 9(继承 v6):Structured Errors

错误是 class,message 不是 API。

### 哲学 10(**v7 新增**):**形式化优于经验式**

能用形式化方法(状态机/图论/算法)验证的设计,优先于靠经验/LLM 直觉的设计。
- 例:任务死锁 → 用 Wait-For Graph 检测,而非"agent 之间互相等就死锁"
- 例:需求一致性 → 用 Constraint Graph 推理,而非"让 LLM 自我审视"

### 哲学 11(**v7 新增**):**监督者不可缺**

任何 agent 都不能完全自主。必须有独立于 agent 的监督者(supervisor)。
- 来源:控制论(任何控制系统都需要 feedback controller);工业实践(Erlang supervisor tree, Kubernetes controller)
- v7 实现:Monitor-Actor Pattern([39_SUPERVISION.md](./39_SUPERVISION.md))

### 哲学 12(**v7 新增**):**元认知是涌现的前提**

自我反思不是被动记录,而是主动元认知循环:
- 监控自己的推理过程(monitoring)
- 评估推理质量(evaluation)
- 调整推理策略(control)
- 反理性化保护:识别并拒绝"听起来对但实际错"的论证

---

## 三、v7 的 12 条不变量(I-1 ~ I-12)

### 继承 v6 的 7 条(I-1 ~ I-7)

| 编号 | 名称 | 一句话 |
|------|------|--------|
| I-1 | 全文本/JSON 接口 | 所有 I/O 是 JSON/Markdown |
| I-2 | 每步必产生 Observation + 更新 Belief | 不可跳过观察 |
| I-3 | 可重放/可重建 | append-only log + checkpoint |
| I-4 | Prompt Cache Sacred | system prompt 字节稳定 |
| I-5 | 全 Adapter 化 | Persistence/Sandbox/Memory/Model/Channel |
| I-6 | OpenTelemetry + Cost-aware | 每个 Operation/Turn 自动追踪 |
| I-7 | Structured Errors | 错误是 class,message 不是 API |

### v7 新增的 5 条(I-8 ~ I-12)

| 编号 | 名称 | 形式化 | 文档 |
|------|------|--------|------|
| **I-8** | **Requirement Consistency** | ∀ req ∈ Requirements: (satisfiable ∧ ¬contradicts(OtherReqs)) | [10_REQUIREMENT_ENGINEERING](./10_REQUIREMENT_ENGINEERING.md) |
| **I-9** | **Task Liveness** | ∀ task: (progressed(Δt) ∨ abandoned(Δt)) where Δt < T_stale | [15_TASK_LIFECYCLE](./15_TASK_LIFECYCLE.md) |
| **I-10** | **Deadlock-free** | ∀ system_state: (¬has_circular_wait(state) ∨ recovery_initiated(state, T_deadlock)) | [37_DEADLOCK](./37_DEADLOCK.md) |
| **I-11** | **Race-safe** | ∀ shared_resource: (access_serialized(r) ∨ causally_ordered(r)) | [38_RACE_RESOLUTION](./38_RACE_RESOLUTION.md) |
| **I-12** | **Constraint Propagation** | ∀ belief_update: ∀ constraint ∈ dependent(belief): re_evaluate(constraint) | [10_REQUIREMENT_ENGINEERING](./10_REQUIREMENT_ENGINEERING.md) §5 |

每条不变量的"为什么"和"如何验证"在 [08_INVARIANTS](./08_INVARIANTS.md) 详细说明。

---

## 四、v7 的 7 个形式化定理(T-1 ~ T-7)

### T-1 Cognitive Boundedness(认知有界性)

**陈述**:在任何固定 context window C 下,LLM 的有效信息保留率 R 满足:
```
R(t) = R₀ · exp(-λ · (t/C))
```
其中 t 是已用 tokens,λ 是衰减常数(经验值 0.01-0.05)。

**意义**:长对话必然信息衰减 → 必须有 Compaction 或 Memory 机制。

### T-2 Requirement Drift Detection(需求漂移检测)

**陈述**:给定 Constraint Graph G = (V, E),若引入新约束 c,漂移检测时间复杂度 O(|V| + |E|)。

**意义**:v7 必须在毫秒级检测需求变化,否则多轮对话会快速偏离。

### T-3 Deadlock Detection(死锁检测)

**陈述**:在 Wait-For Graph WFG 中,死锁(环)检测时间复杂度 O(V + E)。

**意义**:v7 用 WFG 算法保证不变量 I-10。

### T-4 Priority Inheritance(优先级继承)

**陈述**:Priority Inheritance Protocol 保证 bounded priority inversion,具体 inversion bound = critical section duration。

**意义**:v7 用此协议解决不变量 I-11(资源竞争)。

### T-5 Cache Sacred(缓存神圣)

**陈述**:若 system prompt 在 session 期间字节稳定,且严格遵守 user/assistant role alternation,则 prompt cache 命中率 ≥ 95%。

**意义**:这是不变量 I-4 的可量化形式。

### T-6 Compaction Correctness(压缩正确性)

**陈述**:Compaction 后的语义保留率 R_summary ≥ 1 - ε,ε < 0.05(经验值)。

**意义**:这是不变量 I-4 例外的合法性基础。

### T-7 Consensus Liveness(共识活性)

**陈述**:在 partial synchrony 模型下,多 Agent 共识在 O(message_delay × N) 时间内达成。

**来源**:DLS 算法(Dwork, Lynch, Stockmeyer 1988)。

**意义**:v7 用此保证多 Agent 决策不变量。

每个定理的证明/推导在 [02_THEORY](./02_THEORY.md) 详细说明。

---

## 五、v7 的硬约束(继承 + 扩展 v6)

继承 v6 的 13 条 + 新增 5 条 = 18 条硬约束:

| 约束 | 含义 | 来源 |
|------|------|------|
| 微内核 | 核心代码 ≤ 5000 行 | v5 |
| 纯文本接口 | 所有 I/O JSON/Markdown | v5 |
| 可重建 | 可从 trace + checkpoint 重建 | v5 |
| 多模型可换 | Claude/GPT/Gemini/本地 | v5 |
| 多 backend 可换 | 5 个 Adapter | v6 |
| 离线可学习 | 学习循环不依赖云端 | v5 |
| 可中断 | 任意时刻可暂停/检查/接管 | v5 |
| 可读 | 所有状态对人类可读 | v5 |
| Cache 友好 | I-4 | v6 |
| 可观察/可计费 | I-6 | v6 |
| 结构化错误 | I-7 | v6 |
| 多用户隔离 | Profile 模式 | v6 |
| 生态兼容 | Blueprint/MCP/OTel | v6 |
| **需求一致** | I-8(∀ req 满足/不矛盾) | **v7 新增** |
| **任务活性** | I-9(进度或放弃) | **v7 新增** |
| **无死锁** | I-10(算法保证) | **v7 新增** |
| **无竞争** | I-11(算法保证) | **v7 新增** |
| **约束传播** | I-12(依赖必重评) | **v7 新增** |

---

## 六、v7 不做什么(继承 + 扩展 v5/v6)

- ❌ 不追求 100% LLM 自主(人类在最高层有 veto + supervisor 监督)
- ❌ 不追求多模态统一融合(多模态是工程问题)
- ❌ 不追求 SOTA 基准分数(追求任务完成 + 学习能力)
- ❌ 不追求所有能力统一(不同任务需要不同 agent profile)
- ❌ 不重新发明 Hermes/Flue 已做对的(直接借鉴架构)
- ❌ 不假设单机/单用户/单 channel(Profile + Adapter + Gateway)
- ❌ **不追求 v6 之前的任何接口兼容**(v7 是 v6 的形式化演进)
- ❌ **不省略监督者**(哲学 11)
- ❌ **不做无形式化验证的关键决策**(哲学 10)

---

## 七、与前作的关系

```
v1 → v2 → v3 → v5 → v6 → v7
 |    |    |    |    |    |
 |    |    |    |    |    └── 形式化 + PMP + 自反思(80+ 篇)
 |    |    |    |    └── 工业级 + 多对比(16 篇)
 |    |    |    └── 涌现式设计(9 篇,未实施)
 |    |    └── 工业精炼(10 篇)
 |    └── 能力组织(44 篇)
 └── 全维度覆盖(32 篇)
```

---

## 八、文档地图(80+ 篇)

详见 [00_PLAN.md §2](./00_PLAN.md)。

---

## 九、一句话目标

> **让 AI 系统在形式化保证、工业级纪律、主动自反思下,可靠地完成复杂任务,且具备自我监督、自我修正、自我进化的能力。**

具体可量化目标(Phase 5 末):
1. 需求理解准确率 ≥ 95%
2. 约束遗忘率 = 0(完全传播)
3. 死锁检测延迟 < 100ms
4. 50 任务 vs 纯 Claude Code 完成率 +30%
5. 重复任务第 10 次耗时 -40%
6. 单 session cache hit rate ≥ 90%
7. 跨 model/persistence/sandbox 切换零代码改动
8. 测试覆盖 ≥ 5000 行 pytest
9. OTel 全覆盖
10. **新增:形式化定理全部成立,可机器验证**

---

## 十、本文档承诺

- ✅ 不重做 v6 内容(继承 + 引用)
- ✅ 每个新决策给 2-3 备选 + 推荐 + 理由
- ✅ 每个借鉴追溯到权威源
- ✅ 形式化定理有证明/推导
- ✅ 不变量可机器验证
- ✅ 反思:每章末尾有"反思本设计可能的遗漏"

---

> **开始阅读**:[01_PHILOSOPHY.md](./01_PHILOSOPHY.md) — 12 条设计哲学详解
> **或直接深入**:[10_REQUIREMENT_ENGINEERING.md](./10_REQUIREMENT_ENGINEERING.md) — 形式化需求工程(v7 核心创新)