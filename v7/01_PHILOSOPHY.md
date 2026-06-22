# 01 · 设计哲学(12 条)

> v7 在 v6 的 11 条哲学基础上,新增 **哲学 10(形式化)**、**哲学 11(监督者)**、**哲学 12(元认知)**。
> 每条哲学含:**陈述**、**依据**、**反方辩论**、**v7 决策**、**度量**。

---

## 哲学 1 · 智能 = 完成有价值的目标(继承 v5)

**陈述**:智能不是答题能力,而是"在复杂环境中持续完成有价值目标的能力"。

**依据**:v5 第一性原则。Wikipedia "Intelligence" 定义:"the ability to perceive or infer information, and retain it as knowledge to be applied towards adaptive behaviors within an environment or context"。

**反方辩论**:
- ✋ 反方:LLM benchmark(MMLU/HumanEval)考的是能力,不是任务完成,不能用"任务完成"定义智能
- ✊ 正方:benchmark 是能力 proxy,但最终价值是任务完成;v7 不反对 benchmark,但追求任务级可度量

**v7 决策**:采纳。可量化目标:50 任务 +30% 完成率。

**度量**:
- 任务完成率(success / total)
- 任务完成时间
- 任务完成成本
- 用户满意度

---

## 哲学 2 · Prompt Cache Sacred(继承 v6)

**陈述**:system prompt 在 session 生命周期内字节稳定。

**依据**:
- Anthropic 官方:"Prompt caching can reduce latency by >70% and cost by up to 90%"(来源:docs.anthropic.com/en/docs/build-with-claude/prompt-caching)
- Hermes AGENTS.md "Per-conversation prompt caching is sacred"
- Flue Compaction 是唯一允许的 context mutation

**反方辩论**:
- ✋ 反方:动态更新 system prompt 让 agent 更灵活
- ✊ 正方:成本 5-10× 上升,延迟 50-90% 上升,得不偿失

**v7 决策**:绝对不变量 I-4。

**度量**:
- Cache hit rate ≥ 90%(单 session)
- Cache invalidation rate < 5%(除 Compaction 外)

---

## 哲学 3 · Agent ⊥ Workflow 平行范式(继承 v6)

**陈述**:Workflow(代码主导)和 Agent(LLM 主导)是两种独立范式,用户按任务特征选。

**依据**:Anthropic Building Effective Agents(Erik S. & Barry Zhang, 2024-12):
> "Workflows are systems where LLMs and tools are orchestrated through predefined code paths. Agents are systems where LLMs dynamically direct their own processes and tool usage, maintaining control over how they accomplish tasks."

**反方辩论**:
- ✋ 反方:只需一种范式,避免概念复杂度
- ✊ 正方:实际场景中两种都不可缺;Anthropic 官方明确区分

**v7 决策**:平行 first-class,默认推 Workflow。

**度量**:
- Workflow 任务占比(目标 ≥ 60%)
- Agent 任务占比(目标 ≤ 40%,但保证灵活)

---

## 哲学 4 · 5 级运行时(继承 v6)

**陈述**:Agent/Harness/Session/Operation/Turn 是 5 个正交层次,提供精确粒度。

**依据**:Flue AGENTS.md([https://github.com/your-org/flue](https://github.com)) Terminology:
```
Agent profile → Created agent → AgentInstance → Harness → Session → Operation → Turn
```

**反方辩论**:
- ✋ 反方:5 + 4 = 9 层概念,认知负担
- ✊ 正方:正交,各自简单;计费/限流/追踪需要

**v7 决策**:保留。

**度量**:
- OTel Span 命名与 5 级对齐率 = 100%

---

## 哲学 5 · 全 Adapter 化(继承 v6)

**陈述**:5 个 Adapter: Persistence/Sandbox/Memory/Model/Channel。

**依据**:Flue 8 database + 12 sandbox / Hermes 8 memory + 6 backend。

**反方辩论**:
- ✋ 反方:抽象层多,实施成本高
- ✊ 正方:不抽象,v7 锁死单机 + 单 LLM + 单 channel

**v7 决策**:全 adapter,每个 adapter 至少 1 个生产实现。

**度量**:
- Adapter 接口实现数 ≥ 3(P0)/ 6(P1)/ 12(P2)
- Adapter 切换零代码改动

---

## 哲学 6 · Footprint Ladder 6 阶(继承 v6)

**陈述**:扩展 v7 能力必须按 6 级阶梯:
```
1. 扩展现有代码(0 新 surface)
2. CLI 命令 + skill(0 model-tool footprint)
3. Service-gated tool(前置配置才出现)
4. Plugin(用户态发现)
5. MCP server(catalog)
6. New core tool(最后手段)
```

**依据**:Hermes AGENTS.md。

**反方辩论**:
- ✋ 反方:约束拖慢产品迭代
- ✊ 正方:每个 core tool 出现在所有 API call 上

**v7 决策**:采纳,作为 PR 评审硬规则。

**度量**:
- 每 PR 检查:是否走最高阶 ladder
- Core tool 总数 ≤ 7

---

## 哲学 7 · Blueprint 生态模式(继承 v6)

**陈述**:Blueprint 是 markdown 实现指南,返回给用户的 AI coding agent 编辑用户项目,非 `npm install`。

**依据**:Flue 独有创新:
- 4 kind:sandbox/channel/persistence/tooling
- Frontmatter JSON + Markdown body
- 命名 `<kind>--<name>.md`

**反方辩论**:
- ✋ 反方:激进创新,冲突传统 package manager
- ✊ 正方:agent-native package manager 是行业方向

**v7 决策**:采纳 + 兼容 Flue blueprint 格式。

**度量**:
- Blueprint 数 ≥ 50(v7 Phase 3 末)

---

## 哲学 8 · OpenTelemetry + Cost-aware(继承 v6)

**陈述**:所有 Operation/Turn 自动产生 OTel span + 成本记录。

**依据**:Flue `@flue/opentelemetry` + Hermes 多种 cost tracking + Harness AIUsageMetric。

**反方辩论**:
- ✋ 反方:OTel 增加依赖
- ✊ 正方:行业标准,生态最大

**v7 决策**:OTel first-class。

**度量**:
- OTel 覆盖率 = 100% Operation/Turn
- Cost prediction accuracy ≥ 80%

---

## 哲学 9 · Structured Errors(继承 v6)

**陈述**:所有错误是 class,message 不是 API。

**依据**:Flue `errors.ts`:
- `instanceof` + structured `details`(machine-readable)
- 测试断言 class + structured fields

**反方辩论**:
- ✋ 反方:Python 不像 TS 有内置 instanceof discriminated union
- ✊ 正方:Python 有 isinstance + pydantic structured error

**v7 决策**:采纳。

**度量**:
- Error class 数 ≥ 30
- 测试中 string match 数 = 0

---

## 哲学 10 · 形式化优于经验式(**v7 新增**)

**陈述**:能用形式化方法(状态机/图论/算法)验证的设计,优先于靠经验/LLM 直觉的设计。

**依据**:
- 工业实践:Erlang supervisor tree 用状态机保证可靠性;Kubernetes controller 用 reconciliation loop;数据库用 ACID 形式化
- 计算机科学:Petri Net(任务生命周期)、Wait-For Graph(死锁检测)、Paxos(共识)、CAP 定理(分布式)
- LLM 局限:LLM 推理不可形式化验证,经验式设计不可证伪

**反方辩论**:
- ✋ 反方:形式化复杂,实施成本高;LLM 模糊推理更适合开放任务
- ✊ 正方:形式化 + LLM 混合优于任何单一方法;v7 在关键路径用形式化,开放推理用 LLM

**v7 决策**:
- 任务生命周期 → Petri Net(形式化)
- 死锁检测 → Wait-For Graph(形式化)
- 需求一致性 → Constraint Graph(形式化)
- 资源竞争 → 优先级继承(形式化)
- 共识 → Paxos/Raft 改造(形式化)
- 监督 → Monitor-Actor 模式(形式化)
- 内容生成 → LLM(开放推理)

**度量**:
- 形式化覆盖路径数 ≥ 5(任务/死锁/需求/竞争/共识/监督)
- 形式化定理可机器验证数 = 7

---

## 哲学 11 · 监督者不可缺(**v7 新增**)

**陈述**:任何 agent 都不能完全自主。必须有独立于 agent 的监督者(supervisor)。

**依据**:
- **控制论**(Wiener 1948):任何控制系统都需要 feedback controller;agent 必须有独立监督者做 feedback
- **工业实践**:
  - Erlang OTP supervisor tree:每个 process 有 supervisor,失败时按策略重启
  - Kubernetes controller:每个 Deployment 有独立 controller 做 reconciliation
  - Borg/Omega:master + slave 模式,master 监督 slave
- **航空业**: autopilot + pilot(autopilot 不能完全自主)
- **医学**: AI 诊断 + 医生签字(AI 不能完全自主)

**反方辩论**:
- ✋ 反方:加 supervisor 增加复杂度,可能成为瓶颈
- ✊ 正方:不加 supervisor,LLM 错误无法发现/纠正,后果更严重;supervisor 可以是另一个 LLM(成本可控)

**v7 决策**:
- 强制 Monitor-Actor 模式(详见 [39_SUPERVISION.md](./39_SUPERVISION.md))
- 每个 agent 必须挂 supervisor
- Supervisor 与 agent 是不同 LLM instance(防止同源错误)

**度量**:
- Agent-Supervisor 配对率 = 100%
- Supervisor 异常捕获率 ≥ 95%

---

## 哲学 12 · 元认知是涌现的前提(**v7 新增**)

**陈述**:自我反思不是被动记录,而是主动元认知循环。

**元认知的 4 个组件**(Flavell 1979):
1. **元认知知识**(Metacognitive Knowledge):对自己认知能力的认知
2. **元认知体验**(Metacognitive Experience):对当前认知状态的感受
3. **元认知监控**(Metacognitive Monitoring):监控自己的推理过程
4. **元认知控制**(Metacognitive Control):调整推理策略

**依据**:
- 认知科学:Flavell 1979 元认知理论
- 人类专家:顶尖医生/律师/工程师的差别在于元认知能力,而非基础知识
- AI 研究:Reflexion(Shinn et al. 2023)、Self-Refine(Press et al. 2023)、Constitutional AI(Bai et al. 2022)
- 反例:无元认知的 LLM 会出现"幻觉坚持"(明知错还坚持)、"过度自信"、"任务漂移"

**反方辩论**:
- ✋ 反方:元认知增加 token 消耗(每次反思多调用 LLM)
- ✊ 正方:无元认知的错误成本远高于元认知 token;元认知是涌现的关键

**v7 决策**:
- 元认知循环作为 first-class 架构(详见 [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md))
- 4 类元认知信号:Monitoring / Evaluation / Planning / Adjustment
- **反理性化保护**:识别并拒绝"听起来对但实际错"的论证(详见 [71_SELF_REFLECTION.md §6](./71_SELF_REFLECTION.md))

**度量**:
- 元认知循环触发率 ≥ 1 次/任务
- 反理性化识别率 ≥ 80%
- 元认知后任务成功率提升 ≥ 15%

---

## 哲学之间的关系

```
哲学 1(智能 = 完成目标)
  ├── 哲学 2(cache sacred) → 经济可行性
  ├── 哲学 3(范式平行) → 任务多样性
  ├── 哲学 4(5 级运行时) → 工程粒度
  ├── 哲学 5(全 adapter) → 可部署性
  ├── 哲学 6(footprint ladder) → 内核纯净
  ├── 哲学 7(blueprint) → 生态扩展
  ├── 哲学 8(OTel + cost) → 可观测性
  ├── 哲学 9(structured errors) → 可调试性
  ├── 哲学 10(形式化) → 可验证性 [v7]
  ├── 哲学 11(监督者) → 可靠性 [v7]
  └── 哲学 12(元认知) → 涌现性 [v7]
```

哲学 10/11/12 是 v7 独立价值,对应不变量 I-8 ~ I-12。

---

## 反思:本哲学体系的遗漏

**反思 1**:是否遗漏了重要哲学?
- ✅ 涵盖:效率/可验证/可监督/自反思
- ❓ 可能遗漏:可解释性(XAI)、公平性(bias)、隐私(privacy)、可持续性(sustainability)

**反思 2**:哲学之间是否有矛盾?
- 哲学 5(全 adapter)vs 哲学 6(footprint ladder)→ 不矛盾,adapter 是接口,ladder 是扩展方式
- 哲学 11(监督者)vs 哲学 1(智能 = 完成任务)→ 不矛盾,监督者提升完成率
- 哲学 12(元认知)vs 哲学 4(5 级运行时)→ 不矛盾,元认知是运行时的特殊 Operation

**反思 3**:元认知是否会被 LLM 模拟但无实质?
- ⚠️ 这是关键风险。v7 必须有"硬指标"验证元认知非空喊
- 方案:每次元认知 Operation 必须产出可机器验证的"自评报告"(self-evaluation report)

---

> **下一篇**:[02_THEORY.md](./02_THEORY.md) — 7 个形式化定理的证明与推导