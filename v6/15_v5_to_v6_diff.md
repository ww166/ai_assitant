# 15 · v5 → v6 演进 Diff

> 本章 **每章对应 v5 一篇文档**,说明:**保留什么** / **改了什么** / **新增什么** / **删除什么** / **为什么**。
> 用于 v5 → v6 迁移决策评审 + 历史追溯。

---

## 一、整体演进矩阵

| v5 文档 | v6 对应章节 | 改动幅度 | 关键变化 |
|---------|------------|---------|---------|
| `00_v5_manifest.md` | `00_v6_manifest.md` | **大** | 加 7 不变量 + 11 哲学 + 全 Adapter 化 |
| `01_microkernel.md` | `01_microkernel.md` | **大** | 加 5 级运行时(正交 4 级)+ run/dispatch 区分 |
| `02_io_abstractions.md` | `02_protocol_io.md` | **大** | 加 I-4 cache sacred + structured errors + alternation |
| `03_task_planning.md` | `03_agent_workflow.md` | **大** | 加 Workflow 范式平行 + 5 种 pattern |
| `04_memory_world.md` | `04_context_memory.md` | **大** | Compaction + MemoryProvider ABC + Belief 不进 system prompt |
| `05_agent_composition.md` | `06_tools_skills.md` + `08_multi_agent.md` | **大** | Profile + 3 机制(delegate/Kanban/Cron)+ 反递归 + Footprint Ladder |
| `06_learning_emergence.md` | `07_learning_loop.md` | 中 | 加 Curator(Hermes)+ pinned + provenance |
| `07_human_loop.md` | `09_human_channels.md` | **大** | 加 Channel 模式 + Gateway + Profile 隔离 + 17 channel 计划 |
| `08_evaluation.md` | `13_evaluation_quality.md` | 中 | 加 5 级评估 + Observable contracts + Cost-aware |
| `09_implementation_path.md` | `14_implementation_roadmap.md` | **大** | 90 天 → 6 个月 / 3 phase → 6 phase |

**v6 新增章节(v5 无)**:
- `05_sandbox_runtime.md` —— Sandbox 抽象 + 多 deploy target
- `10_observability.md` —— OTel + Cost + Audit
- `11_blueprints_ecosystem.md` —— Blueprint 模式
- `12_security_reliability.md` —— IAM + Secret + Budgets

---

## 二、`00_v5_manifest.md` → `00_v6_manifest.md`

### 2.1 保留

✅ **v5 的 5 条第一性原则**:
1. 第一性原则(智能 = 完成有价值目标)
2. Unix 哲学(less is more)
3. 层次涌现
4. 自我反思循环
5. 组合即涌现

✅ **v5 硬约束 7 条**(微内核 / 纯文本 / 可重建 / 无 LLM 锁定 / 离线学习 / 可中断 / 可读)

✅ **v5 不做的事**(不追求 100% 自主 / 不追求多模态融合 / 不追求 SOTA / 不追求统一)

### 2.2 改

🔄 **5 条第一性原则 → 11 条设计哲学** —— 哲学保留 + 加:
- 哲学 2:Cache sacred(新)
- 哲学 3:Agent ⊥ Workflow(新)
- 哲学 4:5 级运行时(新)
- 哲学 5:全 Adapter 化(新)
- 哲学 6:Footprint Ladder(新)
- 哲学 7:Blueprint 模式(新)
- 哲学 9:Review-as-input(新)
- 哲学 10:OTel + Cost-aware(新)
- 哲学 11:Structured errors(新)

### 2.3 新增

➕ **7 条不变量 I-1~I-7**(集中表述,可机检)
➕ **多 backend 可换** 作为硬约束
➕ **Cache 友好** 作为硬约束
➕ **可观察 / 可计费** 作为硬约束
➕ **结构化错误** 作为硬约束
➕ **多用户隔离** 作为硬约束(Profile)
➕ **生态兼容** 作为硬约束

### 2.4 删

❌ 无(v5 manifest 内容全部保留或精炼)

### 2.5 为什么

v5 manifest 已经写得很好,**问题不在"想得不对",在"想得不全"**。v6 manifest 在 v5 基础上**补全工程纪律**。

---

## 三、`01_microkernel.md` → `01_microkernel.md`

### 3.1 保留

✅ **5 原语**(Goal / Plan / Action / Observation / Belief / Value)
✅ **3 不变量**(全文本 / 每步必产生 / 可重建)
✅ **4 级层次**(Goal → Subgoal → Plan → Action)—— **在 Agent 范式内**
✅ **内核循环 100 行内**

### 3.2 改

🔄 **5 原语字段调整**(详见 [01/§2](./01_microkernel.md)):
- Goal:加 `workflow_or_agent` / `cost_budget_usd` / `iteration_budget` / `context_snapshot_id` 引用化
- Plan:`alternatives` 由内嵌改为 ID 列表 + 加 `created_by`
- Action:加 `parent_operation_id` / `cost_usd` / `tokens_*` / `span_id`
- Observation:`raw` 大对象引用化(`persisted_attachments`)
- **Belief:加 `pinned` / `provenance` / `embedded_vector_id` 引用化**
- **Value:`is_advisory=True` 默认 + 必需 file_line_evidence**

🔄 **v5 Critic recommendation 强制 → v6 advisory**(借 Flue [F-ENG-5](../v5/compired_0619_4.md))

🔄 **内核循环**:加 budget enforcement + I-6 自动追踪

### 3.3 新增

➕ **5 级运行时**(Agent / AgentInstance / Harness / Session / Operation / Turn)—— 借 Flue
➕ **Run/Operation/Dispatch 类型级区分** —— 借 Flue F-ABS-4
➕ **Iteration budget 父子共享** —— 借 Hermes

### 3.4 删

❌ **Critic 的 4 种强制 recommendation** 改为建议

### 3.5 为什么

v5 缺**运行时粒度**,导致计费 / 限流 / 追踪没有合适层次。v5 的 Critic 设计被 Flue 生产经验证伪("Treat review as input, not requirements")。

---

## 四、`02_io_abstractions.md` → `02_protocol_io.md`

### 4.1 保留

✅ **消息总线 + V5MP 协议**(改名 V6MP)
✅ **单向数据流**
✅ **组件契约**(planner / executor / critic / learner 各自接口)
✅ **可重放性**
✅ **人类是 root**

### 4.2 改

🔄 **V5MP → V6MP**:
- 加 `schema_version` envelope
- 加运行时层消息(session.open / operation.start / turn.start)
- 加 workflow 消息(run.start / dispatch.received)
- 加 Compaction 消息
- 加 Cost/budget 消息

🔄 **消息总线**:必须支持双后端(in-memory + Redis)—— 借 Harness OSS

🔄 **可重放**:加 what-if(假设分析,v5 §02 设计目标)

### 4.3 新增

➕ **I-4 cache sacred 完整实施**:
   - System prompt byte-stable
   - Compaction 是唯一例外
   - Skill 三级加载
   - Belief 不进 system prompt

➕ **Compaction 设计**(双触发 + auto-retry,借 Flue [F-CTX-1](../v5/compired_0619_4.md))

➕ **Structured errors**(借 Flue [F-ENG-1](../v5/compired_0619_4.md))

➕ **OTel + Cost tracking 不变量**(借 Flue F-TOOLING-1)

### 4.4 删

❌ Belief 注入 system prompt 的部分(I-4 不允许)

### 4.5 为什么

v5 §02 的"消息总线 + 单向流"思路正确,但缺**cache 工程纪律** + **结构化错误**。v6 补全。

---

## 五、`03_task_planning.md` → `03_agent_workflow.md`

### 5.1 保留

✅ **4 级层次**(Goal/Subgoal/Plan/Action)—— 在 Agent 范式内
✅ **HTN 方法库 + LLM fallback**
✅ **迭代自验证**(3 层验证)
✅ **Replan 策略**(保留成功 + 规避失败)
✅ **借 Reflexion 反思机制**
✅ **借 Self-Refine 迭代精化**
✅ **Critic 持续评估**(但改为 advisory)

### 5.2 改

🔄 **Replan 上限**:v5 max 5 次 → v6 budget 驱动(cost / iteration / wall-clock)

🔄 **Critic recommendation**:强制 → advisory

🔄 **Plan 持久化**:permanent → TTL 30 天(借 Flue plans/gitignored 哲学的精神)

### 5.3 新增

➕ **Workflow 范式**(5 种 pattern):
   - Prompt Chaining
   - Routing
   - Parallelization
   - Orchestrator-Workers
   - Evaluator-Optimizer

➕ **Run vs Dispatch vs Operation 类型级区分**

➕ **Durability settings**(max_attempts / timeout / retry_backoff)

➕ **Workflow ↔ Agent 互相嵌套规则**(反递归 / max_workflow_depth)

➕ **何时选 Workflow / Agent 决策表**

### 5.4 删

❌ v5 的"任务管控 = Critic 强制 recommendation"模式

### 5.5 为什么

v5 §03 只有 Agent 范式,缺 Workflow。这是与 Anthropic 哲学 + Flue/Hermes 一致的关键补全。

---

## 六、`04_memory_world.md` → `04_context_memory.md`

### 6.1 保留

✅ **3 层记忆架构**(Working / Episodic / World Model)—— 改名,落到 MemoryProvider
✅ **Belief Bayesian 更新**
✅ **Source 优先级**(user_stated > observed > inferred)
✅ **Belief 冲突解决**
✅ **Skill Library 概念**
✅ **Reflection 结构化记录**

### 6.2 改

🔄 **L1/L2/L3 → 落到 MemoryProvider 之下**:
- L1 → Session 内 attention_focus(Miller 7±2 保留为软建议)
- L2 → MemoryProvider 的 episode store
- L3 → Belief Store(独立)

🔄 **Belief 注入方式**:system prompt → **user message** 或 Compaction summary(I-4)

🔄 **Skill 格式**:自创 → 兼容 agentskills.io + Flue + Hermes

🔄 **Belief schema**:加 `pinned` / `provenance` / `embedded_vector_id`

### 6.3 新增

➕ **Compaction 完整设计**(双触发 + auto-retry + structured summary schema)

➕ **MemoryProvider ABC**(借 Hermes [H-LEARN-6](../v5/compired_0619_3.md)):
   - sync_turn / prefetch / shutdown / post_setup
   - 多 backend(v6-local / honcho / mem0)

➕ **FTS5 全文搜索**(借 Hermes H-LEARN-5)

➕ **Curator**(借 Hermes,详见 §07)

➕ **Sidecar telemetry**(.usage.json)

➕ **CLAUDE.md / V6.md 等价物**(借 Hermes [H-HE-2])

➕ **Context Engine**(借 Flue context.ts)

➕ **3 种 Belief 注入模式**(profile-static / operation-dynamic / compaction-merge)

### 6.4 删

❌ Belief 进 system prompt 的设计(I-4 不允许)

### 6.5 为什么

v5 §04 概念框架正确,但**没考虑 cache 影响** + 缺**多 backend** + 缺**FTS5 等工业实现**。v6 全部补齐。

---

## 七、`05_agent_composition.md` → `06_tools_skills.md` + `08_multi_agent.md`

### 7.1 保留

✅ **5 原生角色概念**(planner / executor / critic / learner / human)
✅ **组合模式**(pipeline / parallel / recursive / feedback / voting)
✅ **组合规则 R1-R6**(单一职责 / 无状态 / 显式接口 / 可替换 / 学习异步 / 人类非默认)
✅ **智能体 vs 工具区分**
✅ **完整消息流**

### 7.2 改

🔄 **5 原生角色 → Agent Profile 模式**(借 Flue [F-ABS-1](../v5/compired_0619_4.md))
   - profile 可命名、可复用、可作为 subagent 注入

🔄 **组合模式**:
- pipeline / parallel / feedback / voting → 在 Workflow 范式(§03)
- recursive → 反递归限制(借 Flue/Hermes)

🔄 **5 角色**:**保留概念**,但**作为 profile 实例**,不硬编码

### 7.3 新增

➕ **Footprint Ladder 6 阶**(借 Hermes H-PHIL-2)

➕ **7 个 core tool**(对齐 Claude Code / Flue):
   - Read / Write / Edit / Bash / Grep / Glob / Task
   - 边界值借 Flue F-TOOL-2

➕ **Service-gated tools**(借 Hermes H-CFG-3)

➕ **Plugin 系统**(借 Hermes H-LEARN-6):
   - 6 lifecycle hook
   - plugin MUST NOT modify core

➕ **MCP first-class**(借 Flue F-TOOL-4)

➕ **3 种多 agent 机制**:
   - Delegate(同步 in-turn)
   - Kanban(异步 durable,借 Hermes)
   - Cron(scheduled,借 Hermes)

➕ **反递归 + leaf/orchestrator 角色**(借 Flue/Hermes)

➕ **Adversarial verification**(借 Hermes)

### 7.4 删

❌ Recursive Planner 允许无限递归(改为反递归限制)

### 7.5 为什么

v5 §05 概念清晰但缺**工程实施细节**(具体工具集、Footprint Ladder、3 种多 agent 机制)。v6 大幅补全。

---

## 八、`06_learning_emergence.md` → `07_learning_loop.md`

### 8.1 保留

✅ **4 类学习信号**(成功→Skill / 失败→Reflection / 异常→Belief / 反馈→策略)
✅ **Skill 组织**(primitives / compositions / meta)
✅ **Skill 生命周期**(experimental → stable → deprecated)
✅ **Reflection 结构化**
✅ **Meta-Skill 模式识别**
✅ **避免学习陷阱**(错误信念固化 / Skill 爆炸 / 反思不操作 / 过拟合)
✅ **5 个涌现指标**

### 8.2 改

🔄 **Skill 生命周期 → Curator 工业化**(借 Hermes [H-LEARN-1](../v5/compired_0619_3.md)):
- 永不删除,只 archive
- pinned 免疫
- agent-only provenance(用户写的不动)
- 备份 + rollback

🔄 **Reflection 强化字段**:加 `file_line_evidence` / `concrete_failure_mode`(借 Flue F-ENG-5)

### 8.3 新增

➕ **Sidecar telemetry**(.usage.json)
➕ **agent-only provenance 治理**
➕ **Pinned 免疫**
➕ **Reflection effectiveness OTel 追踪**
➕ **学习预算**(防失控,占总成本 5%)

### 8.4 删

❌ 无(v5 §06 内容全部保留或工业化)

### 8.5 为什么

v5 §06 设计是**v6 独立价值地带**,但缺**Hermes 已经做对的工程**。v6 全部吸收。

---

## 九、`07_human_loop.md` → `09_human_channels.md`

### 9.1 保留

✅ **人类是 root**(v5 独立价值)
✅ **4 种介入方式**(旁路 / 暂停编辑 / 提示引导 / 接管)
✅ **3 种交互模式**(supervised / collaborative / autonomous)
✅ **人类与 Belief 的特殊关系**(优先级最高)
✅ **Audit log**

### 9.2 改

🔄 **TUI-only → Channel 抽象 + Gateway 模式**
   - CLI / HTTP / WebSocket(P0)+ Slack / Discord / Telegram 等

🔄 **Audit log → 工业实施**(借 Harness)

🔄 **Undo 时长**:v5 5 分钟 → v6 5 分钟(保留)

### 9.3 新增

➕ **17 channel 计划**(借 Flue + Hermes)
➕ **ChannelAdapter ABC**
➕ **Gateway 进程模型**(借 Hermes)
➕ **SessionRouter**
➕ **HTTP API + SSE**(借 Flue)
➕ **Route Handler**(借 Flue F-ECO-3)
➕ **Profile 多实例隔离**(借 Hermes H-CFG-2)
➕ **配置纪律**(.env=secret only,借 Hermes H-CFG-1)
➕ **Setup wizard**(借 Hermes H-ENG-5)
➕ **Cross-channel continuity**
➕ **Steering / 中断协议**(借 Claude Code)
➕ **平台特定礼仪**(Slack 礼仪 / Email 礼仪)

### 9.4 删

❌ v5 仅 TUI 单一通道(改为多 channel)

### 9.5 为什么

v5 §07 把"人类 = root"哲学做得好,但**接入面狭窄**。v6 大幅扩展 channel + Gateway,继承哲学。

---

## 十、`08_evaluation.md` → `13_evaluation_quality.md`

### 10.1 保留

✅ **4 类评估指标**(任务完成 / 效率 / 鲁棒性 / 涌现)
✅ **离线评估**(每周固定测试集)
✅ **在线评估**(每个 goal 完成后)
✅ **A/B 对比**(同 LLM / 同硬件 / 同任务 / 同评估者)
✅ **涌现曲线**
✅ **LLM-as-judge 局限**
✅ **6 维度人工评分**
✅ **元失败检测**

### 10.2 改

🔄 **A/B 基线**:v5 vs v3 → v6 vs **Claude Code 裸**(更严格基线)

🔄 **LLM-as-judge**:多 prompt → **单 prompt 0.0-1.0**(借 Anthropic 最佳实践)

### 10.3 新增

➕ **5 级评估架构**(observable / behavior / E2E / cost-aware / emergence)

➕ **Behavior contracts over snapshots**(借 Flue F-ENG-2)

➕ **No regression test for every change**(借 Flue F-ENG-3)

➕ **Real-path E2E**(借 Flue F-PHIL-6)

➕ **Structured error assertion**(I-7)

➕ **test/ vs test-legacy/ 分层**(借 Flue F-ENG-4)

➕ **Cost-aware 评估维度**(借 Hermes/Anthropic)

➕ **Cache hit ratio 作为 I-4 健康度**

➕ **Emergence Curve 里程碑**(Week 4 / 8 / 12)

### 10.4 删

❌ 无

### 10.5 为什么

v5 §08 评估方法学已经很好,v6 在测试**纪律**和**工业可量化指标**上补全。

---

## 十一、`09_implementation_path.md` → `14_implementation_roadmap.md`

### 11.1 保留

✅ **Phase 化思路**
✅ **关键技术决策**(Python / SQLite + LanceDB / LiteLLM / Ollama / Textual / YAML / JSONL / Pydantic v2 / Docker)
✅ **风险与缓解**

### 11.2 改

🔄 **3 phase / 90 天 → 6 phase / 180 天**(更现实)

🔄 **CLI**:Textual → Textual + 加 HTTP + WebSocket + Channel adapters

🔄 **沙箱**:Docker → SandboxAdapter ABC + 多 backend

### 11.3 新增

➕ **Phase 0**:文档评审 + ADR
➕ **Phase 4**:Blueprint + Profile + Footprint enforce
➕ **Phase 5**:Emergence 验证 + A/B
➕ **每 Phase 的成功标准量化**
➕ **每 Phase 的风险与缓解清单**
➕ **人员配置建议**
➕ **备选方案辩论(A-D)**

### 11.4 删

❌ 无

### 11.5 为什么

v5 §09 90 天太乐观(对比 Hermes/Flue 实际多年才到当前),v6 改为 6 月达到 v1.0,更工业级。

---

## 十二、v6 新增章节(v5 完全没有)

### 12.1 `05_sandbox_runtime.md` — Sandbox 抽象

**为什么 v5 没有**:v5 §09 提及"Docker 沙箱"但未抽象。

**为什么 v6 需要**:
- 借 Flue 12 种 sandbox + Hermes 6 种 + Harness OSS Gitspace 综合
- Phase 1 起步 3 backend(local + docker + cloudflare 或 modal)
- 后续通过 Blueprint 扩展

### 12.2 `10_observability.md` — OTel + Cost + LiveLog + Audit + Metric

**为什么 v5 没有**:v5 §08 评估章节有指标概念但没工业实施。

**为什么 v6 需要**:
- I-6 不变量
- 借 Flue OTel first-class + Harness livelog/sse/audit/metric
- 工业生产必备

### 12.3 `11_blueprints_ecosystem.md` — Blueprint 模式

**为什么 v5 没有**:Blueprint 是 Flue 创新。

**为什么 v6 需要**:
- agent-native package manager,可能是 2026 年最重要的设计创新
- 与 Flue 兼容立即获取生态
- 解决 v5 §06 §09 没有的"生态扩展"问题

### 12.4 `12_security_reliability.md` — IAM + Secret + Budgets + Footprint

**为什么 v5 没有**:v5 §07 提及"风险等级"但缺 IAM / Secret 完整工程。

**为什么 v6 需要**:
- 借 Harness 工业级安全模型 + Hermes reliability + Anthropic permission
- 生产必备

---

## 十三、v6 vs v5 总体改动量评估

| 维度 | v5 | v6 |
|------|----|----|
| 文档数 | 10 | 16 |
| 总篇幅 | ~100KB | ~250KB(estimate) |
| 不变量 | 3 | 7(显式) |
| 哲学条 | 5 | 11 |
| 内核约束 | 7 | 13 |
| Channel | 1(TUI) | 17(计划) |
| Sandbox | 1(Docker) | 12(计划) |
| Database backend | 1(SQLite) | 8(计划) |
| 学习信号 | 4(设计) | 4 + Curator(实施) |
| Adapter 抽象 | 0 | 5(Persistence/Sandbox/Memory/Model/Channel) |
| Phase 数 | 3 | 6 |
| 实施时间 | 90 天 | 180 天 |

**保留率**:v5 的核心认知抽象(5 原语 / 4 级层次 / 4 类学习信号 / Belief Store / Critic + Reflection / 人类 root) **100% 保留**。

**新增工业能力**:全 Adapter / Cache sacred / Workflow 范式 / Compaction / Blueprint / OTel / Profile / Footprint Ladder / Multi-channel / Multi-sandbox。

---

## 十四、迁移指南(若有 v5 实施)

**注意**:v5 是设计阶段(0 代码),严格意义上无需迁移。但若 v5 已有原型代码:

### 14.1 高优先级迁移

1. **Belief 不进 system prompt** —— 改造 Mode A/B/C(详见 [04/§2](./04_context_memory.md))
2. **Critic advisory** —— 改造 Value schema + Planner 自主决定
3. **5 级运行时引入** —— 加 Operation/Turn 模型,Action 关联 Operation
4. **Compaction 实施** —— 新增模块
5. **结构化错误** —— 全 codebase 改 raise Error → raise V6Error

### 14.2 中优先级迁移

6. **PersistenceAdapter** —— 抽象现有 SQLite 调用
7. **SandboxAdapter** —— 抽象现有 Docker 调用
8. **MemoryProvider** —— 抽象现有 belief store
9. **OTel** —— 加 instrumentation

### 14.3 低优先级(Phase 4+)

10. **Blueprint** —— 新功能,无需迁移
11. **Profile** —— 全 codebase grep `Path.home()` 替换

---

## 十五、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| v5 → v6 是渐进升级还是重做 | 渐进 / 重做 | **重做**(不向后兼容) | v5 是设计;v6 是重做 |
| v5 概念保留率 | 50% / 80% / 100% | **100% 保留认知抽象** | v5 独立价值 |
| 新增文档数 | 2 / 6 / 10 | **6**(Sandbox/Observability/Blueprint/Security 等) | 工业级必备 |
| 命名重做 | 全改 / 保留 / 选择性 | **选择性**(便于 v5 → v6 对照) | 历史可溯 |

---

## 附录:v6 完整文档清单

| 编号 | 文件 | 章节数 | 行数估计 |
|------|------|--------|---------|
| - | `README.md` | 5 | ~250 |
| 00 | `00_v6_manifest.md` | 9 | ~400 |
| 01 | `01_microkernel.md` | 8 | ~600 |
| 02 | `02_protocol_io.md` | 9 | ~700 |
| 03 | `03_agent_workflow.md` | 8 | ~500 |
| 04 | `04_context_memory.md` | 9 | ~700 |
| 05 | `05_sandbox_runtime.md` | 11 | ~500 |
| 06 | `06_tools_skills.md` | 10 | ~500 |
| 07 | `07_learning_loop.md` | 11 | ~500 |
| 08 | `08_multi_agent.md` | 8 | ~600 |
| 09 | `09_human_channels.md` | 10 | ~600 |
| 10 | `10_observability.md` | 12 | ~500 |
| 11 | `11_blueprints_ecosystem.md` | 11 | ~500 |
| 12 | `12_security_reliability.md` | 14 | ~500 |
| 13 | `13_evaluation_quality.md` | 10 | ~600 |
| 14 | `14_implementation_roadmap.md` | 12 | ~500 |
| 15 | `15_v5_to_v6_diff.md`(本文) | 15 | ~600 |

**总计**:~16 篇 / ~150-250 KB / ~9000 行(预计)

---

> **v6 文档体系完成**。
>
> 返回 [README.md](./README.md) 看阅读建议。
> 看 [00_v6_manifest.md](./00_v6_manifest.md) 重温哲学。
> 看 [14_implementation_roadmap.md](./14_implementation_roadmap.md) 进入实施。
