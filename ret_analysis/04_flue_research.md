# 04 · Flue · GitHub 真实调研

> **数据采集时间**:2026-06-20
> **方法**:GitHub REST API + flueframework.com 主页解析
> **原始 JSON**:`ret_analysis/raw/flue_*.json`
> **关键发现路径**:flueframework.com 主页 → 找到 `withastro/flue` 官方仓库

---

## 一、关键身份背景(发现过程)

### 1.1 找官方仓库的曲折

GitHub 仓库搜索 "flue agent framework typescript" → 只返回 17 stars 的非官方。
GitHub 仓库搜索 "flueframework" → 返回 4 个,都是用户项目。

**解法**:直接 curl `https://flueframework.com/` HTML 主页,从 GitHub 链接里发现:**`https://github.com/withastro/flue`**。

### 1.2 Flue 是谁出品的(关键!)

| 信号 | 含义 |
|------|------|
| 仓库:`**withastro**/flue` | **Astro Web 框架团队**出品 |
| 主作者:**Fred K. Schott** | Astro 创始人,913 commits / 15 contributors |
| 描述:"The sandbox agent framework" | 强调 sandbox 是核心 |
| Slogan(主页):"The Open Agent Framework" | 定位是"开放框架"非"产品" |
| 主页副标题:"Build durable AI agents and workflows with Flue" | **agents + workflows**(印证 v6 §03) |
| 刚发:**1.0 Beta(2026-06-16)** | 仅 4 天前!**还未 1.0 GA** |

**重要洞察**:
- Astro 在 web 框架领域有顶级声誉(80k+ stars,极度成熟工程)
- 同一团队把 web 框架经验带到 AI agent 领域
- 这解释了为什么 Flue 的工程纪律(monorepo / Vite / structured errors / observable contracts / blueprint)如此"工程师味道"
- **Flue 还在 Beta**,不能视为完全成熟

---

## 二、仓库元数据(2026-06-20 13:00 UTC)

| 字段 | 值 |
|------|---|
| Full name | **withastro/flue** |
| Description | "The sandbox agent framework." |
| Stars | **5,855** |
| Forks | 324 |
| Open issues | **21** |
| Watchers | 5,855 |
| Subscribers | 18 |
| Language | TypeScript |
| License | Apache-2.0 |
| Created | **2026-02-07**(仅 4 个月) |
| Last push | **2026-06-19**(每天活跃) |
| 当前 release | **v1.0.0-beta.2**(2026-06-18) |

---

## 三、Hermes vs Flue 规模对比

| 指标 | Hermes | Flue |
|------|--------|------|
| Stars | **197,675** | **5,855**(33× 差距) |
| Open Issues | 22,354 | **21**(几乎都解决了) |
| Forks | 34,999 | 324 |
| Subscribers | 777 | 18 |
| Contributors | 数百 | 15 |
| 创建 | 2025-07 | 2026-02 |
| 成熟度 | 生产中、有规模商业用户 | **1.0 Beta**,刚起步 |
| Language | Python | TypeScript |

**反差极大**:
- Hermes 是已经走出"早期采用者"阶段的现象级项目
- Flue 是刚出 1.0 Beta 的早期框架,但有顶级创始人背书
- **两者读者群不同** —— Hermes 个人/终端用户,Flue 程序员/平台搭建者

---

## 四、Flue 用户在主动要的功能(Discussions + Issues)

### 4.1 Open Issues(21 条,全部列出)

| # | Comments | Title | 类别 |
|---|----------|-------|------|
| 326 | 0 | Dev watcher triggers rebuilds for .gitignore'd directories | Dev UX |
| 324 | 0 | Dev server crashes with EMFILE/ENOSPC | Dev UX |
| 322 | 0 | Agent response schemas missing submissionId | API |
| 316 | 0 | flue dev needs configurable watcher ignores | Dev UX |
| 314 | 1 | flue dev crashes with EMFILE | Dev UX |
| 310 | 0 | **Add a public API for programmatic workflow admission** | **Workflow** |
| 309 | 0 | submissionId missing in OpenAPI documentation | API |
| 307 | 0 | Cloudflare direct prompts persist user input but no user message events | Cloudflare |
| 302 | 0 | **Expose a remote abort endpoint for a running agent prompt** | 控制 |
| 301 | 0 | Forward per-call model / thinkingLevel through agents.send | API |
| 297 | 0 | **Feature request: pluggable skill loading hooks** | **Skills** |
| 295 | 1 | Sentry captureMessage lacks stack traces | Observability |
| 293 | 0 | **Make the React agent stream transport configurable** | UI |
| 292 | 0 | OpenAPI omits submissionId returned | API |
| 291 | 0 | **How do I get images from MCP?** | MCP |
| 289 | 1 | **SQLITE_TOOBIG persisting large text/tool-output session entries** | 存储 |
| 286 | 0 | Expose a terminal result/state observation path for dispatched runs | 观察 |
| 284 | 0 | Add React hook/client support for proxied Flue agent state | React |
| 280 | 0 | **Cloudflare sandbox shell calls throw DataCloneError** | Cloudflare bug |
| 266 | 0 | Public OpenAPI omits Durable Streams routes | API |
| 231 | 0 | **No way to rename or alias a skill at consumption** | Skills |

**类别归纳**:
- **Cloudflare 集成 bug**:多个(280/307/etc),CF sandbox 仍不稳
- **OpenAPI 完整性**:4 个(266/292/309/322),API 文档不完整
- **Dev UX**(EMFILE/watcher):4 个,开发体验问题
- **Skills**(297/231/57):skill 系统不灵活
- **Workflow public API**(310):**v6 §03 关心的**
- **MCP 图像支持**(291):MCP 集成不完整

### 4.2 高活跃 Discussions(68 条 total,top 40)

按"评论数 + 👍"综合排序:

| # | 💬/👍 | Title | v6 是否覆盖 |
|---|------|-------|------------|
| 57 | 9💬1👍 | Support skills and project context in zero-config virtual sandbox | v6 §05 |
| 86 | 6💬2👍 | **S3-compatible virtual sandbox alongside R2** | v6 §05 |
| 56 | 4💬 | Support a user-controlled app/server entrypoint | v6 §09 |
| **76** | **4💬** | **Dreaming / log analysis** | **v6 §07!** |
| 77 | 4💬 | Allow configuring store:true for OpenAI Responses API | API |
| 89 | 4💬 | Optional delta hook on SessionStore | v6 §04 |
| 100 | 4💬 | **Nested skills support** | **v6 §06!** |
| 91 | 3💬 | **Agent lifecycle control API** | **v6 §01** |
| 105 | 3💬 | Expose trusted-code filesystem API on FlueSession | 安全 |
| 162 | 3💬 | Support structured content results from custom tools | v6 §06 |
| **168** | **3💬** | **Support harness-scoped tool hooks for policy enforcement and auditing** | **v6 §10/§12** |
| **201** | **2💬** | **RFC: Built-in orchestration primitives (parallel, pipeline) and tool approval hooks** | **v6 §03!** |
| **218** | **0💬2👍** | feat: allow excluding built-in tools from agent sandbox | v6 §06 |
| 305 | 2💬 | Restore Superserve sandbox blueprint | v6 §05 |
| **312** | **2💬** | **RFC: Actions as reusable finite agent orchestration** | **v6 §03!** |
| 147 | 1💬 | **Task telemetry and usage rollups for parent-child agent delegation** | **v6 §10** |
| **148** | **1💬** | **Artifact channels and shared workspace protocol for multi-agent handoffs** | **v6 §08** |
| 172 | 1💬 | Transparent upgrade to sandbox when needed | v6 §05 |
| 181 | 1💬 | AI agent monitoring + structured logs to Sentry | v6 §10 |
| **207** | **1💬** | **RFC: git-worktree sandbox for branch-per-agent isolation** | **v6 §05/§08** |
| 224 | 1💬 | Migrate build toolchain to Vite+ | 工程 |
| 254 | 1💬 | Clarify Cloudflare model IDs, workflow patterns, asset routing | 文档 |
| 260 | 1💬 | Support built-in tool selection for agent profiles | v6 §08 |
| 288 | 1💬 | Add Blaxel sandbox blueprint | v6 §05 |

---

## 五、震撼性发现:Flue 用户也在主动要 v6 设计的核心能力!

### 5.1 #201(💬2)— Built-in orchestration primitives(parallel, pipeline) + tool approval hooks

> **v6 §03 Workflow 平行范式 + v6 §08 多 agent 编排,完全对应**。
> Flue 用户在 RFC,Flue 还没做。

### 5.2 #312(💬2)— Actions as reusable finite agent orchestration

> **v6 §03 Workflow 的 named workflow,正是这个**。
> RFC 状态,未实施。

### 5.3 #76(💬4)— Dreaming / log analysis

> **v6 §07 Reflection / Dreaming 完全对应**。
> **同样 Hermes #5533 也在要 Dreaming(👍14)**。
> **两个框架的用户都在要 v6 §07 的"反思学习"** —— 这是真实需求!

### 5.4 #147(💬1)— Task telemetry and usage rollups for parent-child agent delegation

> **v6 §10 Operation/Turn 级别成本追踪 + 父子继承**。
> Flue 用户主动在要,Flue 未做。

### 5.5 #148(💬1)— Artifact channels and shared workspace protocol for multi-agent handoffs

> **v6 §08 Kanban 工作队列的 workspace 隔离 + artifact 共享**。
> Flue 用户主动在要,Flue 未做。

### 5.6 #168(💬3)— Harness-scoped tool hooks for policy enforcement and auditing

> **v6 §10 §12 audit + Hermes plugin hooks 一样**。
> Flue 没有 plugin lifecycle hooks。

### 5.7 #207(💬1)— git-worktree sandbox for branch-per-agent isolation

> **v6 §05 §08 多 agent + 文件隔离**。

### 5.8 #91(💬3)— Agent lifecycle control API

> **v6 §01 5 级运行时**(Agent/Harness/Session/Operation/Turn) + 控制 API。
> Flue 用户在主动要,Flue 还没暴露完整 lifecycle API。

### 5.9 #100(💬4)— Nested skills support

> **v6 §06 Skill 三级加载 + composition**。

### 5.10 #105(💬3)— Trusted-code filesystem API

> v6 §12 安全(trusted handlers)。

---

## 六、Flue 当前的功能边界

### 6.1 Flue 已经做了

| 维度 | Flue 状态 |
|------|----------|
| TypeScript 类型化框架 | ✅ 完整 |
| Agent + Workflow 概念 | ✅(README 已强调) |
| 5 级运行时(Agent/Harness/Session/Operation/Turn) | ✅(AGENTS.md) |
| Compaction(prompt cache sacred) | ✅ |
| Sandbox 多 backend(local/CF/E2B/Modal/etc) | ✅ 12 种 blueprint |
| Persistence 多 backend(8 种 blueprint) | ✅ |
| Channel(17 种 package) | ✅ |
| MCP first-class | ✅ |
| OpenTelemetry | ✅ |
| Structured errors | ✅ |
| Blueprint 模式 | ✅(创新) |
| Subagent / delegate / Task tool | ✅ |
| Cloudflare Workers 一等部署 | ✅ |
| Skill on-demand 加载 | ⚠️ 三级加载用户在要(#231/#297) |

### 6.2 Flue 还没做(但用户在要)

| 缺失 | 用户 issue/discussion |
|------|----------|
| **Dreaming/log 反思** | #76 |
| **多 agent artifact 共享** | #148 |
| **父子 token rollup** | #147 |
| **Plugin lifecycle hooks** | #168 |
| **Built-in workflow primitives**(parallel/pipeline) | #201 |
| **Reusable Actions orchestration** | #312 |
| **完整 agent lifecycle API** | #91 |
| **Nested skills** | #100 |
| **Belief / 显式认知层** | ❌ 没有,**也没人在要**(0 issue/discussion) |
| **4 级任务认知层次**(Goal/Subgoal/Plan/Action) | ❌ 没有,也没人在要 |
| **Belief Bayesian 更新** | ❌ 没有,也没人在要 |
| **4 类学习信号显式区分** | ❌ 没有,也没人在要 |
| **Critic 与 Reflection 显式区分** | ❌ 没有,也没人在要 |

---

## 七、Flue 最近一周 commits(开发活跃度)

```
2026-06-19  docs: refine schedules guide
2026-06-19  docs: add installable Flue skill (#270)
2026-06-19  Revert: Separate addressable agents from workflow harness init
2026-06-19  Separate addressable agents from workflow harness init (#303)
2026-06-19  Keep Cloudflare Sandbox cancellation local (#279)
2026-06-19  docs: add schedules guide
2026-06-19  feat: add vitest evals integration
2026-06-18  chore: release v1.0.0-beta.2
2026-06-18  feat(runtime): delegate image attachments to tasks (#278)
2026-06-17  website: add X account to header
2026-06-16  Flue 1.0 Beta post
2026-06-16  chore: update model from sonnet-4-8 to sonnet-4-6
```

**结论**:
- 主要由 **Fred K. Schott 一个人推动**(913 / 总 950 commits)
- 最近主推:schedule(Cron 等价)/ vitest evals / 文档完善 / 1.0 Beta 发布
- Cloudflare 集成是反复迭代主线
- 项目处于"完善 1.0"阶段,**还没扩展能力面**

---

## 八、关键数据:Flue ≠ Astro 规模

| 项目 | stars |
|------|------|
| Astro web framework | 50,000+(知名) |
| Flue agent framework | **5,855**(同团队但小很多) |

意思:**Astro 团队的 brand 不会自动转化为 Flue 的成功**。Flue 1.0 Beta 才发,真正考验在未来 6-12 个月。

---

## 九、Hermes 与 Flue 的差异化(用户视角)

| 维度 | Hermes | Flue |
|------|--------|------|
| 目标用户 | **终端用户 + 个人** | **TypeScript 开发者 + 平台搭建** |
| 安装 | `curl install` 一行 | `pnpm create flue-app` 然后开发 |
| 哲学 | "agent grows with you" 自我改进 | "durable AI agents and workflows" |
| 跨平台 | 34 platforms | 17 channel packages |
| 部署 | local / Docker / 32 platforms 接入 | Node / **Cloudflare** / GitHub Actions / Modal / Daytona / Render |
| 语言 | Python | TypeScript |
| 学习闭环 | ✅(Curator + Honcho + FTS5) | ❌(用户在要 #76) |
| 文档站 | Docusaurus | 自建 web |
| 商业模式 | 暗示有 Nous Portal 订阅 | Astro 团队 |

**最大差异**:
- Hermes:**"AI agent 给个人用"**
- Flue:**"AI agent 给开发者构建产品用"**

---

## 十、Hermes vs Flue 关于 v6 设计的覆盖度对比

| v6 能力 | Hermes 状态 | Flue 状态 | 用户在要? |
|---------|------------|-----------|----------|
| Prompt cache sacred | ✅ | ✅ | 共识 |
| 7 不变量约束 | 部分 | 部分 | 不显式 |
| 5 原语(Goal/Plan/Action/Obs/Belief/Value) | ❌ | ❌ | ❌ 没人要 |
| 5 级运行时 | 不显式 | ✅ | Flue #91 在要更深 |
| Workflow ⊥ Agent 平行 | ⚠️ #5354 用户要(👍8) | ✅(有 Workflow)+ #201/#312 要更深 | **两者用户都在要** |
| Compaction 工程化 | ✅(context_compressor) | ✅(compaction.ts) | 共识 |
| Belief Store 显式 | ❌ | ❌ | ❌ **0 用户在要** |
| Critic 与 Reflection 显式 | ⚠️ Dreaming(#5533 👍14) | ⚠️ Dreaming(#76 💬4) | **两者都在要 Dreaming** |
| 4 级任务认知层次 | ❌ 平的 | ❌ 平的 | ❌ 没人要 |
| 4 类学习信号 | ✅ Curator + skill 自动提取 | ❌ | Flue #76 想要 |
| MemoryProvider ABC | ✅ 8 个 backend | 部分 | 共识 |
| Sandbox 多 backend | ✅ 6 backend | ✅ **12+ blueprint** | Flue 更强 |
| Channel 多 adapter | ✅ **34 platforms** | ✅ 17 packages | Hermes 更广 |
| Profile 多实例 | ✅ HERMES_HOME | 部分(profile 概念) | 共识 |
| Plugin lifecycle hooks | ✅ 6 hooks | ❌ #168 在要 | Flue 用户在要 |
| Footprint Ladder | ✅(AGENTS.md 核心) | ⚠️ 隐含 | 共识 |
| Blueprint 模式 | ❌ | ✅(创新) | Hermes 也可学 |
| Multi-agent 编排 | ✅ delegate+Kanban+Cron,#9459/#7517 要更深 | ⚠️ 部分,#201/#148/#147 要更深 | **两者用户都在要** |
| OpenTelemetry | 部分 | ✅(first-class) | Flue 更强 |
| Audit / Tool hooks | 部分 | ❌ #168 在要 | Flue 用户在要 |
| Cron / 定时 | ✅ 完整 | ⚠️ #158 在要 schedules | Flue 用户在要 |
| Cloudflare Workers 部署 | ❌ | ✅(主打) | Flue 独有 |

---

## 十一、震撼性结论(待最终报告再综合)

### 11.1 v6 设计的能力的"真实需求验证"

| v6 设计能力 | Hermes/Flue 用户主动在要? | Hermes/Flue 已做? |
|------------|-----------------------|------------------|
| 5 原语认知抽象 | ❌ 0 人 | ❌ 没做 |
| **Belief Store 显式** | ❌ **0 人** | ❌ 没做 |
| Critic + Reflection 显式 | ⚠️ Dreaming 在要 | ❌ 没做完整 |
| 4 级任务层次 | ❌ 0 人 | ❌ 没做 |
| 4 类学习信号 | ⚠️ Hermes 已做 Curator | ✅ 部分 |
| Compaction | ✅ 共识 | ✅ 共识 |
| Workflow ⊥ Agent | ✅ **两者都在要更深** | ⚠️ 部分 |
| 多 Adapter(Sandbox/DB/etc) | ✅ 共识 | ✅ 共识 |
| 5 级运行时 | ✅ Flue 用户在要更深 | ✅ Flue 已做 |
| Multi-agent 编排 | ✅ **两者都在要** | ⚠️ 部分 |
| Blueprint 模式 | ✅ Hermes 也可学 | ⚠️ Flue 独有 |

### 11.2 关键反观察

**v6 的"独立认知价值地带"中**:
- **5 项是 v6 自创**(Belief/4 级层次/4 类信号/可重建/root 编辑)
- **0 个用户在主动要**(检查了 7043+68 = 7111 个 Hermes/Flue 用户主动要的 feature/discussion)

这是个**强烈警告信号**:
- 也可能 v6 想的"独立价值"是**错位的**
- 也可能 v6 想到了用户**还没意识到自己想要的**(创新者陷阱)
- 但**应该谨慎对待"我比用户聪明"的判断**

### 11.3 v6 设计的工程改进部分

- **Workflow + 多 agent 深化**:Hermes 和 Flue **两者**用户都在要
- 这部分**真实有需求**

但反问:**这部分直接给 Hermes / Flue 提 PR 不就行了?**为什么需要 v6 单独存在?

---

## 十二、待最终分析回答的关键问题

1. v6 5 项"独立认知价值"是真创新还是错位?
2. v6 的"工程改进"是否值得新立项,而不是给 Hermes/Flue 贡献 PR?
3. 不同用户视角(终端用户/开发者/平台方/企业 CTO/研究者/MLOps)中,v6 是否有不可替代价值?
4. 假设 v6 真的发布,它的 brand/market 与 Hermes/Flue 比如何?

---

> 下一篇:`05_capability_matrix.md`(v6 vs Hermes vs Flue 能力矩阵)
> 然后:`06_multi_viewpoint.md`(多视角辩论)
> 然后:`07_innovation_audit.md`(v6 独立价值审计)
> 然后:`08_5_scenarios.md`(5 种处置方案)
> 最终:`09_FINAL_REPORT.md`
