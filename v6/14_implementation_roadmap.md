# 14 · 实施路线图(Implementation Roadmap)

> v6 落地分 6 个 Phase(Phase 0-5)。每个 Phase 有明确交付、可量化成功标准、风险与缓解。
> 综合 v5 §09 90 天路径 + Hermes/Flue 实际工程经验 + 借鉴清单优先级。

---

## 一、Phase 全景表

| Phase | 时间 | 焦点 | 风险 |
|-------|------|------|------|
| **Phase 0** | Week 0 | v6 文档完成 + 评审通过 | 设计错位 |
| **Phase 1** | Day 1-30 | 微内核 + Cache-safe + 5 级运行时 + 2 个 adapter | 工程基础不稳 |
| **Phase 2** | Day 31-60 | Agent + Workflow + Compaction + Belief + Curator | 学习闭环不见效 |
| **Phase 3** | Day 61-90 | Multi-agent + Sandbox 3 backend + 1 channel + Plan mode | 多 agent 失控 |
| **Phase 4** | Day 91-120 | OTel + Blueprint + Profile + 多 channel + Footprint enforce | 生态接入慢 |
| **Phase 5** | Day 121-180 | 学习曲线验证 + Emergence eval + A/B 对照 | 涌现不达预期 |

总周期:**~6 个月达到 v1.0**。

---

## 二、Phase 0:文档完成 + 评审(Week 0)

### 2.1 交付物

- ✅ 16 篇 v6 文档(本文档集)
- ⏳ v6 文档评审(2-3 名工程师)
- ⏳ 关键决策 ADR(Architecture Decision Records)

### 2.2 ADR 列表(待 Phase 0 末完成)

| ADR | 决策 | 状态 |
|-----|------|------|
| ADR-001 | 5 原语 + 5 级运行时正交 | 待评审 |
| ADR-002 | Cache sacred 作为头号不变量 | 待评审 |
| ADR-003 | Workflow vs Agent 平行 first-class | 待评审 |
| ADR-004 | 全 Adapter 化(Persistence/Sandbox/Memory/Model/Channel) | 待评审 |
| ADR-005 | Blueprint 模式取代 npm-style 扩展 | 待评审 |
| ADR-006 | Critic 是 advisory(借 Flue review-as-input) | 待评审 |
| ADR-007 | Plan 持久但 TTL 30 天 | 待评审 |
| ADR-008 | Belief 不进 system prompt | 待评审 |

### 2.3 成功标准

- 评审无重大反对意见
- 所有 ADR 决定
- Phase 1 任务清单进入 issue tracker

### 2.4 风险

| 风险 | 影响 | 缓解 |
|------|------|------|
| 评审分歧无法收敛 | 推迟 Phase 1 | 留出 Week -1(Phase -1)预评审 |
| ADR-006(Critic advisory)被推翻 | §05 重设计 | 准备 fallback 方案(force at high confidence) |

---

## 三、Phase 1:工程基础(Day 1-30)

### 3.1 交付物

**核心**:
- ✅ `v6/microkernel/`:5 原语 + 5 级运行时 + 内核循环
- ✅ `v6/protocol/`:V6Message + 消息总线(inmem + redis 双后端)+ structured errors
- ✅ `v6/persistence/`:PersistenceAdapter ABC + SQLite 实现 + migration 框架
- ✅ `v6/sandbox/`:SandboxAdapter ABC + local + docker 实现
- ✅ `v6/observability/`:OTel + 基础 cost tracking

**辅助**:
- ✅ `v6/cli/`:`v6 doctor` / `v6 setup` / `v6 log` / `v6 audit`
- ✅ `tests/`:目标 500+ unit tests
- ✅ `pytest`:I-4 / I-5 / I-7 验证套件

### 3.2 关键工程纪律(从 day 1 强制)

- ✅ Structured errors(I-7)
- ✅ Pydantic strict mode(Valibot 等价)
- ✅ OTel span 自动(I-6)
- ✅ `.env` = secret only,`config.yaml` = behavior
- ✅ 7 条不变量 PR 评审 checklist

### 3.3 成功标准

- 跑通 5 个 hello-world goal
- pytest 全过
- `v6 doctor` 不报错
- 内核 ≤ 1500 行(目标 ≤ 5000 行)

### 3.4 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| Pydantic strict mode 学习成本 | 进度慢 | 早期教学 + 示例库 |
| Docker socket 兼容(Desktop/Rancher/Colima) | sandbox 不工作 | 借 Harness OSS 协商代码 |
| OTel exporter 配置复杂 | observability 没起来 | 用 collector,避免直接对接 backend |

---

## 四、Phase 2:Agent + Workflow + 学习闭环骨架(Day 31-60)

### 4.1 交付物

**Agent 范式**:
- ✅ `v6/agent/`:Planner / Executor / Critic / Learner
- ✅ HTN 方法库 + LLM fallback
- ✅ 3 层验证 + replan(budget driven)
- ✅ Critic advisory + file:line evidence

**Workflow 范式**:
- ✅ `v6/workflow/`:5 种 pattern(chain / routing / parallel / orchestrator-workers / evaluator-optimizer)
- ✅ Durable workflow + run/dispatch 类型级区分

**Context & Memory**:
- ✅ Compaction(threshold + overflow + auto-retry)
- ✅ MemoryProvider ABC + v6-local backend(SQLite + FTS5)
- ✅ Belief Store(完整 schema + Bayesian 更新)
- ✅ Skill Library + SKILL.md 解析(agentskills.io 兼容)

**学习闭环骨架**:
- ✅ Curator 后台维护(借 Hermes)
- ✅ Skill telemetry sidecar(.usage.json)
- ✅ Reflection extractor

### 4.2 成功标准

- 跑通 20 个真实任务
- 重复任务完成时间下降 10%(初步涌现)
- Cache hit ratio ≥ 0.8
- 内核 ≤ 3000 行

### 4.3 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| Compaction 算法影响质量 | 长会话质量降 | LLM-judge 评估 + tuning |
| Belief 注入 user message 影响 prompt | 模型行为偏差 | A/B 对照 + 优化模板 |
| Workflow 5 模式实施量大 | 进度慢 | Phase 2 先实现 chain + parallel + orchestrator-workers,其余 Phase 3 |
| FTS5 性能 | 检索慢 | benchmark + 索引优化 |

---

## 五、Phase 3:Multi-agent + 多 Sandbox + Channel(Day 61-90)

### 5.1 交付物

**Multi-agent**:
- ✅ Agent Profile 模式(define_agent_profile + Valibot)
- ✅ Delegate(in-turn)+ leaf/orchestrator + 反递归 + 共享 budget
- ✅ Task 工具
- ✅ Kanban 骨架(SQLite + 简单 dispatcher)
- ✅ Cron 调度器(3 分钟硬中断)

**Sandbox**:
- ✅ Cloudflare 或 Modal adapter
- ✅ Network mode 完整实施(RESTRICTED/PROXIED)
- ✅ Hibernate/wake 接口

**Channel**:
- ✅ CLI/HTTP/WebSocket(P0)
- ✅ Slack 或 Telegram(P1,看团队)
- ✅ Gateway 进程

**Security**:
- ✅ Plan mode + Auto-accept edits 模式
- ✅ Secret detector + redact hook
- ✅ Permission allowlist

### 5.2 成功标准

- 多 agent 并行任务可跑
- 至少 1 个外部 channel 上线
- Slack/Telegram 等真实用户测试
- 内核 ≤ 4000 行

### 5.3 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| Kanban 复杂度高 | 进度慢 | 起步先 SQLite + 单 dispatcher,Phase 4 加分布式 |
| Cloudflare DO 限制 | adapter 难做 | 可暂时用 Modal 替代(P1 即可) |
| Channel auth 复杂(Slack OAuth 等) | 上线慢 | 用 Blueprint 模式,让 AI coding agent 写 |
| Plan mode 影响 UX | 用户反弹 | 默认 Default,Plan mode 是 opt-in |

---

## 六、Phase 4:OTel 完善 + Blueprint + Profile + 多 channel(Day 91-120)

### 6.1 交付物

**Blueprint**:
- ✅ Blueprint registry + CLI(`v6 add` / `v6 update` / `v6 list`)
- ✅ ~15 起步 blueprints(sandbox/channel/persistence/tooling)
- ✅ Frontmatter JSON 标准 + 兼容 Flue
- ✅ `v6framework.com/blueprints/` 站点

**Profile**:
- ✅ Multi-instance(`_apply_profile_override`)
- ✅ Profile-safe code rules 全 codebase 应用
- ✅ `v6 profile create/list/delete`

**Channels**:
- ✅ Discord / Teams / Email / Webhook 4 个新 channel
- ✅ Cross-channel session routing

**Observability**:
- ✅ Prometheus exporter
- ✅ Sentry / Braintrust integration(blueprint)
- ✅ Cost dashboard
- ✅ Cache hit ratio 告警

**Memory providers**:
- ✅ Honcho / mem0 集成

### 6.2 成功标准

- 5+ channel 在线
- Blueprint 模式让用户在 30 秒内集成新 sandbox/channel
- Profile 隔离测试通过
- Cost dashboard 在生产中可用
- 内核 ≤ 5000 行(硬约束)

### 6.3 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| 内核超 5000 行 | 违反硬约束 | Footprint Ladder 严格执行;重 PR review |
| Blueprint 标准与 Flue 不兼容 | 生态割裂 | 早期 frozen JSON schema + 与 Flue 团队 sync |
| Profile 多实例引入 bug | 数据隔离失败 | 全 codebase grep `Path.home()` 替换 |
| 多 channel auth 失败 | 上线慢 | 每个 channel 独立 PR,可并行开发 |

---

## 七、Phase 5:学习曲线验证 + Emergence(Day 121-180)

### 7.1 交付物

**学习深化**:
- ✅ Meta-Skill(模式识别 + 升级)
- ✅ Reflection effectiveness tracking
- ✅ Belief 冲突解决工作流

**Emergence 评估**:
- ✅ 50 任务测试集(weekly)
- ✅ A/B 对照(v6 vs Claude Code 裸)
- ✅ Cost-aware metrics 月度报告
- ✅ Emergence Curve 公开

**生态**:
- ✅ 更多 channel(全 17 个 P1)
- ✅ 更多 sandbox(全 6+ backend)
- ✅ 更多 memory backend(全 8 个)
- ✅ MCP catalog 集成
- ✅ agentskills.io 双向同步

**Polish**:
- ✅ Doctor 命令完善
- ✅ Migrate 命令(从其他 agent 迁移)
- ✅ 文档站(`v6framework.com/docs/`)
- ✅ CONTRIBUTING.md / SECURITY.md

### 7.2 成功标准(v1.0 发布)

```
✅ 50 任务上,v6 vs Claude Code 完成率 +30%
✅ 重复任务第 10 次比第 1 次完成时间下降 40%(学习曲线)
✅ Cache hit ratio ≥ 0.9
✅ 跨 3 种 model adapter 切换零代码改动
✅ 跨 3 种 persistence backend 切换零代码改动
✅ Phase 5 末 ≥ 5000 行 pytest 测试
✅ OTel 全覆盖
✅ 至少 5 个 channel + 3 个 sandbox + 3 个 database 在生产中
```

### 7.3 风险与缓解(最关键)

| 风险 | 影响 | 缓解 |
|------|------|------|
| **Emergence 曲线平**(学习闭环没工作) | v6 独立价值落空 | (a) tuning reflection 提炼 prompt(b) 加 meta-skill(c) 考虑 RLHF(超出范围,推 v7) |
| **Cost 远超基线** | 不实用 | (a) cache hit 优化(b) 多模型路由(haiku 用于简单)(c) 降低 reflection 频率 |
| **复杂度大于 Hermes/Flue** | 学习曲线陡 | 简化 v5 §06 学习信号(从 4 类减为 2 类?) |
| **Emergence 评估方法不可靠** | 结论不可信 | 多评估者 + 人工 spot check + 公开 dataset |

---

## 八、关键里程碑

```
Day 0     Phase 0 启动
Day 30    Phase 1 完成    ← 内核可跑
Day 60    Phase 2 完成    ← 学习闭环骨架就绪
Day 90    Phase 3 完成    ← 多 agent + 第 1 个 channel
Day 120   Phase 4 完成    ← Blueprint + Profile + 完整 observability
Day 180   v1.0 发布       ← Emergence 验证 + 生态完整
```

---

## 九、人员配置建议

| Phase | 推荐人手 | 角色 |
|-------|---------|------|
| Phase 0 | 1-2 senior | 设计评审 |
| Phase 1 | 2-3 senior | 内核 + protocol + sandbox + observability |
| Phase 2 | 3-4 senior + 1 ML | Agent/workflow + 学习闭环 + context |
| Phase 3 | 4-5 senior | Multi-agent + channel + security |
| Phase 4 | 5-6 senior + 1 SRE | Blueprint + observability + ops |
| Phase 5 | 5-6 senior + 1 ML eval | Emergence 评估 + polish |

**6 个月总投入**:~30-40 工程师月。

---

## 十、备选方案辩论

### 10.1 备选 A:跳过 Workflow(只做 Agent)

**主张**:Workflow 是 Anthropic 哲学,v6 可不实施。

**反驳**:
- Workflow 适配更多场景(predictability)
- 无 Workflow → v6 不能与 Anthropic 生态对齐
- Cost-aware 评估难做(workflow 更可预测成本)

**v6 选**:**做** Workflow,见 [03_agent_workflow.md](./03_agent_workflow.md)。

### 10.2 备选 B:跳过 Blueprint(用传统 npm 风格)

**主张**:Blueprint 是 Flue 创新,有风险。

**反驳**:
- 传统 npm 模式锁死适配器维护成本
- AI coding agent 已普及,Blueprint 自然
- 与 Flue 兼容直接获生态

**v6 选**:**做** Blueprint。

### 10.3 备选 C:跳过 v5 学习闭环(只做 Hermes 风格 Curator)

**主张**:v5 4 类学习信号过设计,简化为 Hermes 风格。

**反驳**:
- v5 4 类信号是独立价值,失去 = v6 无差异
- 实施 Curator 不冲突,4 类信号是上层

**v6 选**:**保留** v5 4 类信号(§07),**实施** Hermes Curator(§07/§六)。

### 10.4 备选 D:把 v6 做成 TypeScript

**主张**:与 Flue 同语言,性能 + 生态 + 部署都好。

**反驳**:
- Python LLM/ML 生态更广(Honcho/Langchain/datasets/etc)
- 重写工作量巨大,且 v5 设计文档是 Python 思维
- 可在 v7 考虑 TS port

**v6 选**:**Python**,但保持接口可移植。

---

## 十一、Phase 之间的依赖

```
Phase 0 ──┐
          ↓
       Phase 1 ──┐(内核就绪)
                  ↓
              Phase 2 ──┐(Agent/Workflow 就绪)
                         ↓
                     Phase 3 ──┐(Multi-agent 就绪)
                                ↓
                            Phase 4 ──┐(生态就绪)
                                       ↓
                                   Phase 5
```

可并行的(Phase 3-5):
- Channel 适配
- Sandbox 适配
- Memory backend 适配

---

## 十二、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| 总 Phase 数 | 3 / 6 / 9 | **6**(0-5) | 平衡 |
| 时间预算 | 3 月 / 6 月 / 12 月 | **6 月** | 工业级合理 |
| Phase 5 必含 Emergence 验证 | 是 / 否 | **是** | v5 独立价值的检验 |
| 备选语言 | Python / TS / Rust | **Python** | 生态 + 简单 |
| 备选学习闭环 | v5 全套 / Hermes 简版 | **v5 全套 + Hermes 实现** | 保留独立价值 |

---

> 下一篇:[15_v5_to_v6_diff.md](./15_v5_to_v6_diff.md) — v5 → v6 演进 diff
