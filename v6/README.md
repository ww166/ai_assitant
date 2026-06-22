# v6 · 工业级涌现式智能体平台(综合 v5 + Hermes + Flue + Harness OSS + Anthropic 经验)

> **生成时间**:2026-06-20
> **作者视角**:基于 v5 设计 + 4 份对比文档(`compired_0619.md` / `_2.md` / `_3.md` / `_4.md`)综合制定
> **总规模**:16 篇核心文档,目标"**工业级、可落地、有独立价值、不重蹈 v5 设计错误**"

---

## 〇、为什么需要 v6

v5 是一份**优秀但未经实战检验**的认知系统设计。在 4 份对比文档生成过程中,识别出 v5 的**严重工程缺口**:

| 缺口 | 影响 | 来源对比 |
|------|------|---------|
| Prompt cache 反复 invalidate | 生产成本高 5-10× | compired_0619_3.md §4.2.2 |
| 单机 Python 假设,无多 backend | 不能部署到 edge/Cloudflare | compired_0619_4.md §7.2 |
| 无 Workflow 区分 | 违反 Anthropic 哲学 | compired_0619.md §3 |
| 无 Compaction 工程 | 长会话失控 | compired_0619_4.md F-CTX-1 |
| Critic 强势决策 | 被无效 review 推着改 | compired_0619_4.md F-ENG-5 |
| Plan 持久化是 first-class | 与 Flue 实践冲突 | compired_0619_4.md F-ENG-6 |
| 无 Footprint Ladder | 内核会膨胀 | compired_0619_3.md H-PHIL-2 |
| 无生态接入(skill/blueprint 标准) | 注定孤岛 | compired_0619_3.md H-LEARN-7 |
| 无多 sandbox/database adapter | 持久化锁死 | compired_0619_4.md F-PERSIST |
| 无 OpenTelemetry | 不可运维 | compired_0619_4.md F-TOOLING-1 |
| 无多用户/Profile | 不可 SaaS | compired_0619_3.md H-CFG-2 |
| 无 durable vs in-turn 区分 | 长任务体验破碎 | compired_0619_3.md H-ORCH-3 |

同时,v5 仍有 **6 项独立价值**(无人能替代):
1. Belief Store 显式认知层
2. Critic 与 Reflection 区分
3. 4 级任务认知层次
4. 4 类学习信号
5. append-only 可重建
6. 人类 root 编辑

**v6 的目标**:**保留** v5 独立价值,**修复** 13 项工程缺口,达到 **Hermes + Flue 级别的工业成熟度**,同时具备 **v5 涌现承诺的可能性**。

---

## 一、文档地图

### 1.1 必读核心(5 篇)

| 编号 | 文档 | 核心问题 |
|------|------|---------|
| **00** | `00_v6_manifest.md` | v6 是什么?与 v5 / Hermes / Flue 区别? |
| **01** | `01_microkernel.md` | 5 原语 + 5 级运行时 |
| **02** | `02_protocol_io.md` | 协议、消息、cache-safe、错误 |
| **14** | `14_implementation_roadmap.md` | 怎么落地?分几阶段?风险? |
| **15** | `15_v5_to_v6_diff.md` | v5 → v6 每章具体改了什么 |

### 1.2 架构层(7 篇)

| 编号 | 文档 | 核心问题 |
|------|------|---------|
| **03** | `03_agent_workflow.md` | Agent vs Workflow 范式;何时用哪个 |
| **04** | `04_context_memory.md` | Compaction + Belief + Memory Provider |
| **05** | `05_sandbox_runtime.md` | Sandbox 抽象 + 多 deploy target |
| **06** | `06_tools_skills.md` | 工具 + Skill 生命周期 + Curator |
| **07** | `07_learning_loop.md` | 4 类学习信号 + 自动改进 |
| **08** | `08_multi_agent.md` | Profile / Delegation / Kanban / Cron |
| **09** | `09_human_channels.md` | Gateway / 多 channel / Profile 隔离 |

### 1.3 工程层(4 篇)

| 编号 | 文档 | 核心问题 |
|------|------|---------|
| **10** | `10_observability.md` | OpenTelemetry + LiveLog + Cost |
| **11** | `11_blueprints_ecosystem.md` | Blueprint 模式 + 生态扩展 |
| **12** | `12_security_reliability.md` | IAM + Secret + Footprint Ladder |
| **13** | `13_evaluation_quality.md` | Observable contracts + 涌现曲线 |

### 1.4 阅读顺序建议

**快速理解 v6**(30 分钟):
1. `README.md`(本文)
2. `00_v6_manifest.md`(哲学)
3. `14_implementation_roadmap.md`(怎么做)

**深度理解架构**(2-3 小时):
1. 上述 3 篇
2. `01_microkernel.md` → `03_agent_workflow.md` → `04_context_memory.md`
3. `15_v5_to_v6_diff.md`

**完整设计评审**(8-10 小时):全部 16 篇按编号顺序

---

## 二、v6 的 7 大设计支柱

每个支柱都综合考量了横向(广度)与纵向(深度)的对比,经过多角度辩论:

### 支柱 1:微内核 + 5 级运行时

**横向**:对比 v5(5 原语)/ Hermes(narrow waist)/ Flue(5 级)/ Harness(微服务)
**纵向**:从认知层(Goal-Action)到运行时层(Agent-Turn)
**v6 选择**:**两者都要** —— 5 原语保留认知抽象,5 级运行时补全工程粒度

### 支柱 2:Prompt cache sacred

**横向**:Anthropic 官方 / Hermes / Flue 一致约束;v5 违反
**纵向**:对成本影响 5-10×,对延迟影响 50-90%
**v6 选择**:**绝对不变量**,与 5 原语并列写入 §02

### 支柱 3:Agent ⊥ Workflow 平行范式

**横向**:Anthropic Building Effective Agents / Flue / Hermes 一致;v5 缺失
**纵向**:autonomous(模型决策)vs orchestrated(代码决策)
**v6 选择**:**两种范式平行 first-class**,用户按任务特征选

### 支柱 4:Adapter 模式(可换 backend)

**横向**:Flue 8 database + 12 sandbox / Hermes 8 memory + 6 backend
**纵向**:从单机 SQLite/Docker 到 Cloudflare DO/Modal serverless
**v6 选择**:**全 adapter 化**:Persistence / Sandbox / Memory / Model / Channel

### 支柱 5:Footprint Ladder + Blueprint

**横向**:Hermes 6 级 ladder + Flue 4-kind blueprint
**纵向**:从"extend existing" 到 "new core"
**v6 选择**:**两者结合** —— Footprint Ladder 约束内核增长,Blueprint 解决生态扩展

### 支柱 6:学习闭环(v5 独有 + Hermes 工业实现)

**横向**:v5 4 类信号(设计) + Hermes Curator(生产)
**纵向**:即时学习(Belief 更新) → 短期(Skill 提炼) → 长期(Reflection)
**v6 选择**:**v5 设计 + Hermes 实现** —— 借 Hermes 的 Curator/agent-created skill,保留 v5 的 Belief/Reflection 区分

### 支柱 7:可观察 + 可运维 + 可信任

**横向**:OpenTelemetry / structured errors / audit log / cost tracking
**纵向**:从开发期(profiler)到生产期(OTel / Prometheus / Sentry)
**v6 选择**:**OpenTelemetry first-class + structured errors + cost-aware**

---

## 三、v6 与前作的关系

```
v1 → v2 → v3 → v5 → v6
 |    |    |    |    |
 |    |    |    |    └── 综合 v5 + 4 份对比报告
 |    |    |    └── 涌现式设计(9 篇,未实施)
 |    |    └── 工业精炼(10 篇,可执行但被动)
 |    └── 能力组织(44 篇,功能清单)
 └── 全维度覆盖(32 篇,抽象)
```

| 对比 | v5 | v6 |
|------|----|----|
| 文档数 | 10 篇 | 16 篇 |
| 哲学 | 涌现式 | 涌现式 + 工业级 + 多对比综合 |
| 实施可行性 | 中(设计精,工程缺) | **高**(设计精 + 工程齐) |
| 独立价值 | Belief / Critic / 学习闭环 | **保留**,加上工程铠甲 |
| 工程纪律 | 5 条不变量 | **5 条不变量 + 7 条工程纪律**(cache/alternation/etc) |
| 多 backend | 无 | **全 adapter 化** |
| Workflow | 无 | **first-class** |
| Cache 友好 | 否 | **不变量** |

---

## 四、关键决策摘要(为决策者准备)

如果你只能记住 7 件事:

1. **保留 v5 6 项独立价值**(Belief / Critic / 学习闭环 / 4 级层次 / 可重建 / root 编辑)
2. **Prompt cache 是头号不变量**,与"全文本"等同地位
3. **Agent + Workflow 平行 first-class**,不只有 4 级层次任务
4. **5 级运行时**:Agent / Harness / Session / Operation / Turn,提供精确粒度
5. **所有 backend 是 adapter**:Persistence / Sandbox / Memory / Model / Channel
6. **Blueprint 模式做生态扩展**,Footprint Ladder 约束内核
7. **OpenTelemetry first-class**,structured errors,cost-aware tracking

如果只能选 1 个最关键的工程改动:**让所有"修改 system prompt / context"的操作走 Compaction 这一个唯一通道**。这一个改动直接带来 5-10× 成本下降,以及与 Anthropic / Hermes / Flue 全生态兼容。

---

## 五、本文档承诺

**v6 文档承诺**:
- ✅ **完全不修改 v5 任何文件** —— v5 作为历史快照保留
- ✅ **每个章节多角度辩论** —— 至少给出 2-3 个备选方案 + 推荐选择 + 理由
- ✅ **每个借鉴决策追溯到具体对比文档** —— 不凭空
- ✅ **保留 v5 独立价值** —— 不一刀切重做
- ✅ **工业级标准** —— 每个模块有 schema / API / 错误处理 / 可测性 / 可观察性
- ✅ **横纵评估** —— 横向广度(多对比对象)+ 纵向深度(每个维度的取舍)

**v6 不承诺**:
- ❌ 不承诺"涌现"一定实现(同 v5,这仍是研究问题)
- ❌ 不承诺 Phase 1-5 时间精确(Hermes/Flue 用了 1-2 年达到现在水平)
- ❌ 不承诺向后兼容 v5 任何接口(v6 是 v5 的工程化重做,不是渐进升级)

---

> 开始阅读:[00_v6_manifest.md](./00_v6_manifest.md)
