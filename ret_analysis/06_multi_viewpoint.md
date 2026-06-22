# 06 · 6 种用户视角辩论 · v6 vs Hermes vs Flue

> 一个产品/框架的真实价值,必须从**用户视角**评判,不从设计者视角。
> 本章从 6 种典型用户出发,问每种用户:**v6 / Hermes / Flue 哪个更适合我?为什么?**

---

## 视角 A:终端用户(个人想用 AI agent 跟自己跨平台)

### 画像

- 不是程序员,但会用 CLI
- 想要一个 AI 在 Telegram / 微信 / Slack 等多地方陪自己
- 关心:安装方便、聊得动、跨平台同步、隐私
- 案例:Hermes README 第一句"runs on a $5 VPS"瞄准的就是这群人

### 选择分析

| 选项 | 适配度 | 理由 |
|------|------|------|
| **Hermes** | ⭐⭐⭐⭐⭐ | `curl install` 一行;34 平台直接接;TUI 优秀;`hermes setup`;Curator 越用越聪明 |
| **Flue** | ⭐⭐ | TypeScript 框架,要写代码;面向开发者不是终端用户 |
| **v6** | ⭐ | 0 行代码,无法用;即使做出来也无 brand 信任 |

### 这类用户的真实反馈(基于 Hermes issues)

- **真在用**:Hermes 19.7 万 stars 主要来源
- **痛点**:Desktop 闪烁、Docker 镜像 2.4GB(#12572)、安装卡 Playwright(#35166)
- **想要**:Cloud sync(#20510)、自动备份(#12238)、更多 IM(XMPP/RocketChat/TrueConf)

### 结论

> **终端用户应该用 Hermes。v6 在这个市场完全没机会。**

---

## 视角 B:应用开发者(我在做一个 AI 产品,要嵌入 agent 能力)

### 画像

- 熟 TypeScript / Python
- 在做 SaaS / 内部工具,要把 agent 嵌入产品
- 关心:API 清晰、类型安全、可部署、可扩展、不锁定供应商
- 案例:做个 customer support agent 嵌入到自家 web app

### 选择分析

| 选项 | 适配度 | 理由 |
|------|------|------|
| **Flue** | ⭐⭐⭐⭐⭐ | TS 类型安全;Agent + Workflow 范式;部署到 Cloudflare Workers / GitHub Actions;Blueprint 自定义扩展;Astro 团队工程纪律 |
| **Hermes** | ⭐⭐⭐ | Python,适合个人 agent 不太适合嵌入产品;34 platforms 主要是入站不是出站;Plugin 主要是定制 agent 行为不是嵌入产品 |
| **v6** | ⭐ | 0 行代码;即使做出来,Python 没 TS 类型安全;无 Cloudflare 等 edge 部署 |

### Flue 用户真实声音(基于 Flue discussions)

- 用户在主动深化 Flue:#147 task telemetry、#168 hooks、#201 workflow primitives
- Flue 在快速迭代填这些
- 1.0 Beta 已发,GA 在路上

### Hermes 在这个市场的弱点

- Hermes #18715 用户要"远程 Hermes + 本地工具"—— 说明 Hermes 不适合嵌入第三方产品
- Hermes Plugin 是改 Hermes 自己的行为,不是把 Hermes 嵌入别人

### 结论

> **应用开发者应该用 Flue。如果是 Python 必需,等 Flue 出 Python adapter 或用 Hermes Plugin。**
> **v6 在这个市场也没机会**(已经被 Flue 占住,而且 Flue 在快速迭代)。

---

## 视角 C:平台方 / SaaS 创业者(我要做 AI Agent 平台,多租户,有商业模式)

### 画像

- 想做"AI agent as a service"
- 关心:多租户隔离、计费、可观察、SLA、合规、可换 backend
- 案例:做个"AI agent for healthcare provider",需要 HIPAA 合规

### 选择分析

| 选项 | 适配度 | 理由 |
|------|------|------|
| **Flue** | ⭐⭐⭐⭐ | Cloudflare DO 多租户 + 11 种 sandbox + OpenTelemetry first-class + Apache 2.0 商业友好;Blueprint 让企业自管 |
| **Hermes** | ⭐⭐⭐ | MIT 商业友好;Profile 多实例;Curator/Reflection 强;但 Python 嵌入复杂;无 edge 部署 |
| **v6** | ⭐ | 同前 |
| **自建(基于 Anthropic SDK)** | ⭐⭐⭐⭐ | 控制力最强,但工程量大 |

### 关键差异

| 维度 | Flue | Hermes |
|------|------|--------|
| 多租户 | Cloudflare DO + Postgres 多 schema | Profile + HERMES_HOME 但是单进程 |
| 计费 | 部分 cost tracking | 完整 AccountUsage + CreditsTracker |
| 合规 | Apache 2.0 友好 + 完整 audit 在做(#168) | MIT + audit 部分 |
| 横向扩展 | Workers 天然 | 需要自建 |
| 锁定 | Cloudflare 倾向(可换) | Hermes 完整生态较 lock-in |

### Hermes / Flue 的"用户在要"信号

- Flue #310:public API for programmatic workflow admission(平台方在要)
- Flue #218:exclude built-in tools(企业要细粒度控制)
- Flue #168:tool hooks for policy enforcement(企业 audit)
- Hermes 没有直接平台方需求,因为 Hermes 是个人 agent

### v6 在这个市场?

v6 §08 Kanban 多租户 + v6 §10 OTel + v6 §12 IAM,设计上覆盖。但:
- v6 没实施
- 没有 brand 让企业信任
- Flue 由 Astro 团队推,有信任背书

### 结论

> **平台方应该用 Flue + 自建增强,或直接用 Anthropic SDK 自建。**
> **v6 在这个市场也输 brand 和实施完整度。**

---

## 视角 D:研究者 / ML 团队(我在研究 AI agent 学习 / 涌现)

### 画像

- 大学 / 研究院 / 大厂 ML 团队
- 关心:实验可复现、trajectory 数据可获取、学习闭环可干预、Belief 可编辑、不黑盒
- 案例:研究"agent 怎么学习",需要细粒度状态访问

### 选择分析

| 选项 | 适配度 | 理由 |
|------|------|------|
| **Hermes** | ⭐⭐⭐⭐ | Curator 完整;trajectory_compressor.py 专为研究;agent-curated skill;Honcho dialectic user modeling;Nous Research 是研究组织 |
| **Flue** | ⭐⭐ | 工程框架,无学习闭环;不为研究设计 |
| **v6** | ⭐⭐⭐(理论)/ ⭐(实际)| **设计上**有 Belief Store / 4 类信号 / Reflection / 涌现曲线;**实际上**没实施,无法用 |
| **自建** | ⭐⭐⭐⭐⭐ | 研究者最常见路径 |

### v6 设计的"独立认知价值"在研究者视角有意义吗?

- **Belief Store 显式**:在认知建模领域有学术价值(对应 BDI/PRS 等)。但 Hermes/Flue 用户没在要,说明工业界 ML 团队不在意这个抽象。研究者可能在意。
- **Critic + Reflection 区分**:对 self-improvement 研究有价值。Hermes #5533 + Flue #76 在要 Dreaming = 这是真实研究方向。
- **4 类学习信号**:Hermes 已经做了 skill auto-extraction + curator,部分对应。剩下的(belief 更新 + 反馈 → 策略)v6 是独立。
- **涌现曲线评估**:Hermes 暗含但不显式。v6 §13 显式提出。研究价值高。

### 但是

研究者**自己实施**比依赖 v6 更可靠:
- 研究通常需要 fork + 改
- v6 没实施,等于研究者要先实施 v6 自己 = 工作量爆炸
- Hermes 已经实施,fork + 加 trajectory 输出更快

### 结论

> **研究者最该看 Hermes 的代码学经验,自己基于 Anthropic SDK + Hermes ideas 改 fork。**
> **v6 在这个市场有"理论价值",但没"实施价值",不实用。**
> ⚠️ **但是,v6 设计中的"显式 Belief Store + Bayesian"可以作为学术论文素材**,这是一种独立价值。

---

## 视角 E:企业 CTO(我要给团队选一个 AI agent 框架)

### 画像

- 大企业 / 上市公司 CTO 或 platform engineer
- 关心:商业 SLA、安全 / 合规、可维护、不锁定供应商、退出策略、社区健康
- 案例:为 5000 人开发团队选一个 agent 框架做内部工具

### CTO 决策检查清单

| 维度 | Hermes | Flue | v6 |
|------|--------|------|----|
| 公司背书 | Nous Research(独立研究) | **Astro 团队**(已经成功过) | 无 |
| License | MIT(最友好) | Apache 2.0(最友好) | 待定 |
| 用户基数 | 19.7 万 stars(社群强) | 5.8 万 stars + Beta | 0 |
| Issues 响应 | 22k 但每天 push | 21 个几乎都处理 | N/A |
| 安全文档 | SECURITY.md 15KB | 部分 | 无 |
| 商业支持 | 暗示 Nous Portal SaaS | Astro 可能有 | 无 |
| 锁定风险 | 中(可 fork)| 低(Apache + 可自管) | 高(只有 v6 团队) |
| 多平台部署 | 强 | 强(edge 独占) | 弱 |
| 升级稳定 | ⚠️ #39549 等显示升级脆 | ⚠️ 1.0 Beta 尚未稳 | N/A |
| 文档完整 | AGENTS.md 70KB + Docusaurus | 自建 docs | 16 篇设计 |
| 商业支持渠道 | Discord | GitHub Discussions | 无 |

### CTO 的真实顾虑

| 顾虑 | 哪个项目存在? |
|------|--------------|
| "如果项目放弃了怎么办?" | Hermes 19k stars 不太可能死;Flue Astro 团队不会轻易放弃 |
| "我能 fork 维护吗?" | 两者都开源可 fork |
| "成本可控吗?" | 两者都支持本地 model + 多 provider |
| "合规审计需要 audit log,有吗?" | Flue 在做(#168);Hermes 部分 |
| "如果 vendor 改了 license?" | 两者都不太可能(Apache/MIT) |
| "如果我要 1000 个 agent 实例?" | Flue Cloudflare DO 直接撑;Hermes 需要自建分布式 |

### CTO 会问 v6 团队的问题(假设 v6 立项)

1. 你们多少人?
2. 多少年经验?
3. 谁背书?
4. 有多少 production 用户?
5. 1 年 / 3 年路线图?
6. 退出策略?

**v6 现在的回答**:6 phase / 180 天达 v1.0、0 用户、0 团队、无背书 → **CTO 直接 PASS**。

### 结论

> **企业 CTO 应该选 Flue(企业友好 + 工程纪律 + Astro 背书)或 Anthropic 官方 Agent SDK(最稳)。**
> **v6 完全没希望进入企业采购视野。**

---

## 视角 F:MLOps / DevOps 团队(我负责运维 agent)

### 画像

- DevOps / SRE / Platform engineer
- 关心:部署一键、监控完整、告警可设、回滚可控、成本可观察
- 案例:维护 100+ agent 实例,给业务团队用

### 选择分析

| 维度 | Hermes | Flue | v6 |
|------|--------|------|----|
| Docker 镜像 | ✅ `nousresearch/hermes-agent`(但 2.4GB) | ⚠️ | ❌ |
| Helm chart | 部分 | ⚠️ | ❌ |
| OTel | 部分(plugin) | ✅ first-class | ❌ |
| Prometheus | 部分 | ⚠️ | ❌ |
| Cost tracking | ✅ 完整 | ⚠️ | ❌ |
| Live log | ✅ 3 个 log file 分类 | ⚠️ | ❌ |
| 告警 | ⚠️ 需自建 | ⚠️ | ❌ |
| Cron 硬中断 | ✅ 3 分钟 | ❌ | ❌ |
| Backup / restore | ✅ Curator + skill backup | ❌ | ❌ |
| Cloudflare 自动横扩 | ❌ | ✅ DO | ❌ |

### MLOps 的痛点信号

- Hermes #16640:Docker stable releases(👍11)—— 镜像变太快不能信
- Hermes #12572:轻量级 Docker 镜像不带 Playwright(👍9)
- Hermes #14448:Docker UX 烂(👍5)
- Flue #181:agent monitoring to Sentry(💬1)
- Flue #168:harness-scoped tool hooks for auditing(💬3)

### 结论

> **MLOps 团队选 Hermes(运维更成熟)或 Flue(edge 自动扩展)。**
> **v6 在 MLOps 视角下完全空白。**

---

## 跨视角综合表

| 视角 | 首选 | 次选 | v6 排名 |
|------|------|------|--------|
| A. 终端用户 | Hermes | (无) | 第 3(无法用) |
| B. 应用开发者 | Flue | Hermes Plugin | 第 3 |
| C. 平台/SaaS | Flue | 自建 | 第 4 |
| D. 研究者 | Hermes(实操)/ v6(理论)| 自建 fork | 第 2(理论)/ 第 3(实操) |
| E. 企业 CTO | Flue | Anthropic SDK | **不入采购视野** |
| F. MLOps | Hermes / Flue | 自建 | **空白** |

**6 个视角中,v6 在 0 个视角下是"首选"。** v6 仅在"研究者(理论)"视角下有提及。

---

## 关键问题:有没有视角下 v6 是最佳选择?

我重新审视了 6 个视角,**没有**发现 v6 是首选的视角。

但是,我想到了**第 7 个视角**(被遗漏的):

### 视角 G(增补):工程师/教师/学生(我在学 agent framework 设计学)

| 关注 | v6 优势 |
|------|--------|
| 设计学清晰 | ✅ v6 16 篇文档**显式**写了所有决策辩论 |
| 概念抽象完整 | ✅ 5 原语 + 5 级运行时正交 |
| 横向多对比 | ✅ 在 4 份对比文档基础上构建 |
| 适合教学 | ✅ 可以作为"如何设计 agent 框架"的教材 |

**这是 v6 唯一可能不可替代的地方** —— **作为教学 / 设计学手稿**。

但是,**作为教学手稿,16 篇文档已经完成,不需要实施 Phase 1-5**。

---

## 本章关键结论

1. **6 + 1 个用户视角中,v6 在 0 个视角下是首选**
2. **6 + 1 个用户视角中,v6 在 1 个视角下有独立价值**:**教学 / 设计学手稿**
3. **v6 的"独立认知价值"(Belief / 4 级层次)在所有用户视角下都没有强需求信号**
4. **v6 的"工程改进"(Workflow / Multi-agent / Reflection)在多个视角下有需求,但都应贡献到 Hermes/Flue**
5. **企业 CTO / MLOps / 应用开发者 / 平台方等"出钱"角色,无法选择 v6**

---

> 下一篇:[07_innovation_audit.md](./07_innovation_audit.md) —— v6 自称的"独立价值"逐项审计
