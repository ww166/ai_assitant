# 00 · v6 宣言(Manifest)

> **v6 是 v5 的工业化重做** —— 保留 v5 的 6 项独立认知价值,修复 13 项工程缺口,综合 Anthropic 三范式 + Hermes 产品经验 + Flue 框架工程 + Harness OSS 基础设施。

---

## 一、v6 是什么

### 1.1 一句话

**v6 = v5(认知抽象) + Flue(harness 工程) + Hermes(学习闭环) + Anthropic(工程纪律) + Harness OSS(基础设施)。**

### 1.2 与 v5 的根本差异

v5 的核心问题:**设计精,工程缺**。

v5 写得很美的 9 篇设计文档,在 4 份对比文档检验下暴露了 13 项工程级缺口(见 README §0)。其中最致命的 3 项:
1. **Prompt cache 反复 invalidate** → 生产成本高 5-10×
2. **单机 Python 假设,无 backend 抽象** → 不能部署到 edge/serverless,不能换 database
3. **无 Workflow 区分** → 违反 Anthropic 哲学,丢失 5 种标准 workflow 模式

**v6 的修复策略**:
- **不丢弃** v5 的认知抽象(Belief / Critic / 4 级层次 / 学习闭环)
- **不重新发明** Hermes/Flue 已经做对的工程(cache / compaction / sandbox / persistence)
- **强制** Anthropic 工程纪律(cache sacred / role alternation / footprint ladder)
- **生态化** 全 adapter + Blueprint 模式

### 1.3 v6 不是什么

| 不是 | 因为 |
|------|------|
| ❌ v5 的渐进升级 | v5 设计在多处需要重做,不是 patch |
| ❌ Flue/Hermes 的 Python 翻译 | v6 仍有 v5 独立价值地带 |
| ❌ 通用 agent 框架 | v6 是"涌现智能 + 工业级"的组合,有具体目标 |
| ❌ 立即可用的产品 | v6 是设计,Phase 1-5 仍需 6-12 月落地 |
| ❌ AGI / 通用智能 | v6 是 v5 §00 §六的延续,不追求 AGI |

---

## 二、v6 的设计哲学(11 条)

### 哲学 1:认知抽象是 v6 独立价值(继承 v5)

v6 保留 v5 的 5 原语:**Goal / Plan / Action / Observation / Belief / Value**。

这是 v6 与 Hermes / Flue 的**根本区别**:Hermes 把 belief 隐含在 memory provider 中,Flue 把 belief 隐含在 session history 中,**只有 v5/v6 把 Belief 作为 first-class 概念**(带 confidence / evidence / source / supersede / contradict)。

**辩论**:
- ✋ 反方:Belief 抽象增加复杂度,Hermes/Flue 不要 belief 也能跑
- ✊ 正方:认知层 first-class 是 v6 不被 Hermes/Flue 替代的理由
- 🎯 v6 选择:**保留**,但**Belief 不是"信仰",而是带 confidence 的 evidence 集合**(降低神秘色彩)

### 哲学 2:Prompt cache 是头号工程不变量

来自 `compired_0619.md` Anthropic 官方 + `compired_0619_3.md` Hermes "sacred" + `compired_0619_4.md` Flue Compaction 三方共识。

**v6 不变量**:
- 对话生命周期内,**system prompt 字节稳定**
- **不修改**过去 context(唯一例外:Compaction)
- **不切换** toolsets mid-conversation
- **不重载** memory mid-conversation
- 严格 **user/assistant role alternation**

**辩论**:
- ✋ 反方:这限制了 belief-driven re-planning 的设计
- ✊ 正方:成本下降 5-10×,与所有主流 provider 兼容
- 🎯 v6 选择:**Belief 不再直接注入 system prompt,而是通过 user message 注入,或在 Compaction 时合并**

### 哲学 3:Agent ⊥ Workflow 平行 first-class

来自 Anthropic `Building Effective Agents`(2024-12 官方):
- **Workflow**:LLMs and tools are orchestrated through **predefined code paths**(代码主导)
- **Agent**:LLMs dynamically direct their own processes and tool usage(模型主导)

v6 把两者作为**两种范式**,用户按任务特征选:
- 任务可清晰拆为固定步骤 → Workflow
- 任务步骤数不可预测、需开放推理 → Agent

**辩论**:
- ✋ 反方:v5 4 级层次模型(Goal→Subgoal→Plan→Action)已经够用
- ✊ 正方:v5 模型其实是 agent 一种,workflow 是另一种,缺一不可
- 🎯 v6 选择:**Agent 用 v5 4 级层次,Workflow 用 Anthropic 5 种 pattern(prompt chaining / routing / parallelization / orchestrator-workers / evaluator-optimizer)**

### 哲学 4:5 级运行时粒度

来自 Flue AGENTS.md Terminology:`Agent / Harness / Session / Operation / Turn`。

v6 把它和 v5 4 级认知层次**正交**:

```
认知层次(v5)                运行时层次(Flue 启发)
─────────────                ────────────────────
Goal(小时-天)              Agent(代码文件,有 id)
  └ Subgoal(分钟-小时)       └ Harness(运行时环境,有 name)
       └ Plan(秒-分钟)            └ Session(会话,有 name)
            └ Action(毫秒-秒)         └ Operation(调用,有 id)
                                          └ Turn(LLM 一轮)
```

**辩论**:
- ✋ 反方:5 + 4 = 9 层概念,认知负担重
- ✊ 正方:两者正交,各自简单;计费/限流/追踪需要 5 级,任务拆分需要 4 级
- 🎯 v6 选择:**两者都要,文档清楚区分**

### 哲学 5:全 Adapter 化(可换 backend)

来自 Flue 8 database + 12 sandbox + Hermes 8 memory provider + 6 backend。

v6 强制以下都是 **Adapter** 接口:
- **PersistenceAdapter**(数据库:SQLite / Postgres / Redis / MongoDB / 等)
- **SandboxAdapter**(执行环境:local / docker / ssh / modal / daytona / cloudflare / e2b / 等)
- **MemoryProvider**(认知后端:本地 Belief Store / Honcho / mem0 / supermemory / 等)
- **ModelAdapter**(LLM:Anthropic / OpenAI / Bedrock / Azure / Gemini / OpenRouter / 本地)
- **ChannelAdapter**(消息平台:CLI / TUI / Slack / Discord / Telegram / 等)

**辩论**:
- ✋ 反方:抽象层多,实施成本高
- ✊ 正方:不抽象,v6 锁死单机 + 单 LLM + 单 channel,与 Hermes/Flue 差距巨大
- 🎯 v6 选择:**抽象 + 每个 adapter 至少 1 个生产实现,其他实现作为 P1/P2**

### 哲学 6:Footprint Ladder 约束内核增长

来自 Hermes AGENTS.md。

v6 加新能力必须按 6 级阶梯选择最高级(最小 footprint):

```
1. 扩展现有代码        (0 新 surface)
2. CLI 命令 + skill    (0 model-tool footprint)
3. Service-gated tool  (前置配置才出现)
4. Plugin              (用户态发现)
5. MCP server          (catalog)
6. New core tool       (最后手段)
```

**辩论**:
- ✋ 反方:这是约束,会拖慢产品迭代
- ✊ 正方:每个 core tool 出现在所有 API call 上;Hermes 1369 行 AGENTS.md 都在防 core 膨胀
- 🎯 v6 选择:**采纳,且作为 PR 评审硬规则**

### 哲学 7:Blueprint 模式做生态扩展

来自 Flue 独有创新。

v6 引入 `flue add <kind> <name>` 等价物:返回 **markdown 实现指南**给用户的 AI coding agent(Claude Code 等),让它**编辑用户项目**,而非 `npm install`。

**v6 选择**:
- 4 个 kind:**sandbox / channel / persistence / tooling**(与 Flue 完全对齐,便于互操作)
- Frontmatter JSON
- 命名 `<kind>--<name>.md`

**辩论**:
- ✋ 反方:这是激进创新,与传统 package manager 冲突
- ✊ 正方:agent-native package manager 是行业方向,Flue 已经实证;v6 兼容 Flue blueprint 格式可立即共享生态
- 🎯 v6 选择:**采纳 + 与 Flue 兼容**

### 哲学 8:学习闭环是 v6 独立价值(继承 v5)

v5 §06 4 类学习信号(Skill / Reflection / Belief / Strategy)是 v6 与 Flue 的核心区别 —— **Flue 没有学习闭环**。

v6 借鉴 Hermes Curator 工程实现(`compired_0619_3.md` H-LEARN-1~7),但保留 v5 的:
- Belief Bayesian-like 更新
- Reflection 独立结构(what_happened / expected / discrepancy / root_cause / lesson / generalization)
- 4 类信号的显式分离

**辩论**:
- ✋ 反方:Hermes 已经做了,v6 重做是浪费
- ✊ 正方:Hermes 没有 Belief / 没有 Reflection / 没有 4 类信号区分
- 🎯 v6 选择:**保留 v5 概念框架,采用 Hermes 工程实现**(Curator / sidecar telemetry / agent-only provenance / pinned 免疫)

### 哲学 9:Review 是 input,不是 requirement

来自 Flue AGENTS.md。

v6 重新设计 v5 §05 Critic:**Critic 输出是建议(input),Planner 自主决定**。要求:
- file:line 级证据
- concrete correctness 或 durability risk
- 失败场景说明 或 不变量违反说明

**辩论**:
- ✋ 反方:v5 设计 critic.recommendation 是强制路径(continue/replan/escalate/abandon)
- ✊ 正方:Flue 生产经验显示"被无效 review 推着改"是真实问题
- 🎯 v6 选择:**Critic 改为 advisory,recommendation 是建议;Planner 可拒绝并 log 拒绝理由**

### 哲学 10:OpenTelemetry first-class + Cost-aware

来自 Flue `@flue/opentelemetry` package + Hermes 多种 cost tracking + Harness AIUsageMetric。

v6 强制:
- 所有 Operation/Turn 自动产生 OTel span
- 所有 LLM call 自动记 `TotalCostUSD / DurationMs / TotalInputTokens / TotalOutputTokens / LLMModels[]`
- 所有 Session 有 token/cost budget
- 每个 Channel adapter 自动 traceparent 传递

**辩论**:
- ✋ 反方:OTel 增加依赖
- ✊ 正方:行业标准,生态最大,接入零成本
- 🎯 v6 选择:**采纳 + Cost-aware 是不变量**

### 哲学 11:Structured errors over string matching

来自 Flue `errors.ts`。

v6 强制:
- 所有错误是 class,不是 `new Error('...')`
- `instanceof` + structured `details`(machine-readable)+ `dev`(开发者指导,filesystem paths)
- **错误 message 不是 API**,不能 string match
- 测试断言 class + structured fields,不断言 message

**辩论**:
- ✋ 反方:Python 不像 TS 有内置 instanceof discriminated union
- ✊ 正方:Python 有 isinstance + pydantic structured error,完全可以
- 🎯 v6 选择:**采纳**

---

## 三、v6 的 7 条不变量(I-1 ~ I-7)

| 编号 | 不变量 | 来源 |
|------|--------|------|
| **I-1** | **全文本 / JSON 接口** | v5 §01 不变量 1 |
| **I-2** | **每步必产生 Observation + 更新 Belief** | v5 §01 不变量 2 |
| **I-3** | **可重放 / 可重建**(append-only log + checkpoint) | v5 §01 不变量 3 |
| **I-4** | **Prompt cache sacred** —— system prompt 字节稳定,严格 role alternation,不切换 toolset,Compaction 是唯一例外 | Anthropic + Hermes + Flue |
| **I-5** | **全 Adapter 化** —— Persistence / Sandbox / Memory / Model / Channel | Flue + Hermes |
| **I-6** | **OpenTelemetry + Cost-aware** —— 每个 Operation/Turn 自动追踪 + 计费 | Flue + Hermes + Harness |
| **I-7** | **Structured errors** —— 错误是 class,message 不是 API | Flue |

任何破坏 I-1 ~ I-7 的 PR 都不能合并。

---

## 四、v6 的硬约束(继承 + 扩展 v5)

| 约束 | 含义 | 来源 |
|------|------|------|
| **微内核** | 核心代码 ≤ 5000 行,Footprint Ladder 6 级 | v5 + Hermes |
| **纯文本接口** | 所有 I/O 100% JSON / Markdown,无私有二进制 | v5 |
| **可重建** | 任意时刻可从 trace + checkpoint 重建 | v5 |
| **多模型可换** | Claude / GPT / Gemini / 本地 都可换,内核不变 | v5 |
| **多 backend 可换** | Persistence / Sandbox / Memory / Channel 都是 Adapter | v6 新增 |
| **离线可学习** | 学习循环不依赖云端 | v5 |
| **可中断** | 任意时刻可暂停 / 检查 / 修改 / 接管 | v5 |
| **可读** | 所有状态(belief / plan / skill)对人类可读 | v5 |
| **Cache 友好** | 不变量 I-4 | v6 新增 |
| **可观察 / 可计费** | 不变量 I-6 | v6 新增 |
| **结构化错误** | 不变量 I-7 | v6 新增 |
| **多用户隔离** | Profile 模式,多 HERMES_HOME 等价物 | v6 新增(借 Hermes) |
| **生态兼容** | 兼容 Flue blueprint / agentskills.io / MCP / OTel | v6 新增 |

---

## 五、v6 不做什么

继承 v5 §00 §六,扩展:

- **不追求 100% LLM 自主** —— 人类在最高层有 veto(v6 §09)
- **不追求多模态统一融合** —— 多模态是工程问题(v6 §06)
- **不追求 SOTA 基准分数** —— v6 追求任务完成 + 学习能力
- **不追求所有能力统一** —— 不同任务需要不同 agent profile(v6 §08)
- **不重新发明 Hermes/Flue 已做对的** —— 直接借鉴架构(v6 §15 列清单)
- **不假设单机 / 单用户 / 单 channel** —— Profile + Adapter + Gateway 解耦
- **不追求向后兼容 v5 任何接口** —— v6 是 v5 的工程化重做

---

## 六、v6 与四份对比文档的引用约定

v6 文档中引用形式:
- `[v5/§XX]` —— v5 设计文档某章
- `[CMP-1/§X]` —— `compired_0619.md` Anthropic 三范式
- `[CMP-2/§X]` —— `compired_0619_2.md` Harness OSS
- `[CMP-3/§X]` —— `compired_0619_3.md` Hermes Agent
- `[CMP-4/§X]` —— `compired_0619_4.md` Flue
- `[官方·Anthropic]` `[官方·Hermes]` `[官方·Flue]` `[官方·Harness]` —— 直接源
- `[v6 决策]` —— v6 综合决策,辩论详见对应章节

---

## 七、v6 文档之间的依赖关系

```
                          README.md
                              ↓
                          00_manifest(本文)
                              ↓
                ┌─────────────┴─────────────┐
                ↓                            ↓
            01_microkernel              15_v5_to_v6_diff
                ↓                            ↑
            02_protocol_io ────────→ 所有架构章节作 diff 输入
                ↓
       ┌────────┴────────┐
       ↓                  ↓
  03_agent_workflow   04_context_memory
       ↓                  ↓
       └──────┬────────┬──┘
              ↓        ↓
      05_sandbox    06_tools_skills
              ↓        ↓
              └────┬───┘
                   ↓
              07_learning_loop
                   ↓
              08_multi_agent
                   ↓
              09_human_channels
                   ↓
              10_observability
                   ↓
              11_blueprints_ecosystem
                   ↓
              12_security_reliability
                   ↓
              13_evaluation_quality
                   ↓
              14_implementation_roadmap
```

---

## 八、v6 实施 Phase(简表,详见 14)

| Phase | 时间 | 关键交付 |
|-------|------|---------|
| **Phase 0** | Week 0(已开始) | v6 16 篇文档 + 评审通过 |
| **Phase 1** | Day 1-30 | 微内核 + 5 级运行时 + Cache-safe protocol + 2 个 adapter |
| **Phase 2** | Day 31-60 | Agent + Workflow + Compaction + Belief Store + Curator |
| **Phase 3** | Day 61-90 | Multi-agent + Subagent + Sandbox(3 backend) + 1 channel |
| **Phase 4** | Day 91-120 | OTel + Blueprint + Profile + 多 channel |
| **Phase 5** | Day 121-180 | 学习曲线验证 + emergence 评估 |

---

## 九、v6 的"一句话目标"

> **让 AI 在工业级工程纪律下涌现独立任务完成能力,且不被 Hermes/Flue 等同类替代。**

具体可量化目标(Phase 5 末):
1. ✅ 在 50 个真实任务上,v6 vs 纯 Claude Code 完成率 +30%
2. ✅ 重复任务第 10 次比第 1 次完成时间下降 40%(学习曲线证据)
3. ✅ 单次会话 prompt cache hit rate ≥ 90%(I-4 验证)
4. ✅ 跨 3 种 model adapter(Claude/GPT/Gemini)切换零代码改动
5. ✅ 跨 3 种 persistence backend(SQLite/Postgres/Redis)切换零代码改动
6. ✅ Phase 5 末 ≥ 5000 行 pytest 测试 + OTel 全覆盖

---

> 下一篇:[01_microkernel.md](./01_microkernel.md) — 微内核 5 原语 + 5 级运行时
