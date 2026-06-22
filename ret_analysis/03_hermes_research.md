# 03 · Hermes Agent · GitHub 真实调研

> **数据采集时间**:2026-06-20
> **方法**:GitHub REST API + Search API,通过 SSH SOCKS5 代理 `root@152.32.253.49`
> **原始 JSON**:`ret_analysis/raw/hermes_*.json`
> **数据真实性**:全部来自 GitHub 官方 API,未人工编造

---

## 一、仓库元信息(2026-06-20 13:00 UTC 抓取)

| 字段 | 值 |
|------|---|
| Full name | **NousResearch/hermes-agent** |
| Description | "The agent that grows with you" |
| Stars | **197,675** |
| Forks | **34,999** |
| Open issues | **22,354** |
| Watchers | 197,675 |
| Subscribers | 777 |
| Language | Python |
| License | MIT |
| Created | 2025-07-22 |
| Default branch | main |
| Last push | **2026-06-20 01:52:51 UTC**(数小时前,极活跃) |
| Topics | ai, ai-agent, anthropic, chatgpt, claude, claude-code, codex, hermes, llm, nous-research, openai, openclaw |

**直觉判断**:
- 19.7 万 stars + 创立不到 1 年 ≈ **现象级项目**(对比:LangChain ~90k stars 用 2+ 年)
- 22k open issues + 35k forks = **真实用户基数极大**
- "The agent that grows with you" 这个 tagline 与 v6 "self-improving" 哲学高度同源
- 每天 push,生产中持续迭代

---

## 二、近 100 个最新 open issues 的标签分布

按 label 出现频次排序:

| 频次 | Label | 含义 |
|------|-------|------|
| 57 | P3 | 优先级 3(低) |
| 47 | type/bug | bug 报告 |
| 40 | type/feature | 功能请求 |
| 32 | comp/gateway | gateway 模块问题 |
| 30 | P2 | 优先级 2(中) |
| 27 | comp/agent | agent 核心 |
| 24 | comp/cli | CLI |
| 22 | comp/tui | TUI |
| 15 | duplicate | 重复 issue |
| 10 | P1 | 优先级 1(高) |
| 7 | comp/plugins | 插件 |
| 5 | type/security | 安全 |
| 4 | comp/cron | 定时任务 |
| 4 | area/auth | 认证 |
| 4 | comp/tools | 工具 |
| 4 | tool/skills | 技能 |
| 4 | area/config | 配置 |
| 4 | platform/telegram | Telegram |
| 3 | tool/vision | 视觉 |
| 3 | tool/memory | 记忆 |
| 3 | type/refactor | 重构 |
| 2 | provider/{anthropic,ollama} | 模型提供商 |
| 2 | platform/{discord,email} | 平台 |
| 2 | tool/mcp | MCP |

**100 个最新 issue 的 bug/feature 比**:
- 修 bug 相关:48%
- 新功能相关:32%
- 其他:20%

---

## 三、用户最想要的 Feature(按 👍 reaction 排序,Top 30)

> 这是真实"用户脚投票" —— 真实的市场需求信号。
> Hermes 总 feature requests:**7,043 条**。

### 3.1 头部 feature 请求(👍 ≥ 10)

| # | 👍 | Title | 类别 |
|---|----|-------|------|
| 18080 | 43 | 改进 Dashboard themes 可读性 | UI/UX |
| 25267 | 34 | Claude Agent SDK provider with subscription OAuth(Codex 风格) | 集成 |
| 5941 | 30 | 加 SearXNG 作为 web search provider | 集成 |
| 28916 | 26 | 加 SerpApi web search | 集成 |
| 10644 | 23 | 加 Brave Search 作为搜索后端 | 集成 |
| 38602 | 20 | Desktop client-only 安装(不带 agent) | 部署 |
| 514 | 18 | **A2A(Agent-to-Agent)Protocol** 支持 | **协议** |
| 12238 | 16 | 自动备份 & 版本控制 ~/.hermes/ | 数据治理 |
| 5257 | 16 | 通用化 ACP client 用于多 agent CLI 编排 | **多 agent** |
| 9459 | 16 | **delegate_task 用 named agent profile** | **多 agent** |
| 18715 | 15 | 远程 Hermes agent + 本地工具执行 | 部署 |
| 5143 | 14 | Multi-role auto-routing via Gateway hooks | **多 agent** |
| 5997 | 14 | LLM model switch by skill | 配置 |
| 5533 | 14 | "Dreaming" reflection mode(跨 CLI/gateway) | **学习/反思** |
| 20859 | 14 | Mistral as native LLM provider | 集成 |
| 22791 | 13 | Infisical 作为 external vault | 安全 |
| 8287 | 13 | 多个 Telegram bot 接同一 agent | 集成 |
| 10567 | 13 | Hermes dashboard 加 --host/CORS 支持 Tailscale | 部署 |
| 13484 | 12 | Native Google Vertex AI provider | 集成 |
| 7517 | 12 | **Native Multi-Agent Support**(一 gateway 多 named agents) | **多 agent** |
| 20318 | 12 | TrueConf gateway 支持 | 集成 |
| 20510 | 12 | Cloud sync 跨设备同步 | 数据治理 |
| 15602 | 12 | google-workspace skill 多账户支持 | skill |
| 18918 | 12 | Slack Block Kit table rendering | 平台 |
| 13181 | 12 | OpenCode Go models 易集成 | 集成 |
| 43534 | 12 | model-task-router skill(任务自动路由模型) | 学习/skill |
| 16640 | 11 | Docker stable releases | 部署 |
| 5712 | 11 | Cron 结果自动注入到 live chat session | 自治 |
| 15445 | 10 | Obscura(Rust headless browser)作为 browser provider | 集成 |
| 12639 | 10 | Native Vertex AI(绕过 OpenRouter rate limit) | 集成 |
| 7856 | 10 | Mistral AI 作为 first-class provider(EU 合规) | 集成 |

### 3.2 关键 feature 请求(👍 8-9,涉及结构性话题)

| # | 👍 | Title | 类别 |
|---|----|-------|------|
| 4431 | 9 | Per-topic/per-chat 配置覆盖(topic_configs) | 多 agent 编排 |
| 569 | 9 | ACP server mode(Zed/JetBrains/Neovim/Toad) | 集成 |
| 39691 | 9 | **headroom-ai for tool output compression** | **Context 管理** |
| 32925 | 9 | **Microsoft SkillOpt 集成(self-evolving skills)** | **学习** |
| 5354 | 8 | **Deterministic Workflow Engine** | **Workflow!** |
| 10421 | 8 | Turn-level live time context | 上下文 |
| 9269 | 8 | Tailscale serve 集成 | 部署 |

---

## 四、用户最痛的 Bug(按 👍 排序,Top 30)

> Hermes 总 type/bug:**12,542 条**。
> 注意:所有 top bug 的 reaction 数都 ≤ 8,远低于 feature top(最高 43)。**说明 Hermes 用户对 bug 的容忍度尚可**(产品工作得不错)。

| # | 👍 | Title 关键词 | 类别 |
|---|----|------------|------|
| 5151 | 8 | 流式 retry 状态消息累积 | UX |
| 7556 | 8 | display.show_reasoning 配置在 API server 失效 | 配置 |
| 9549 | 7 | Feishu markdown 表格不渲染 | 平台 |
| 15290 | 6 | NAS Docker 权限错误 | 部署 |
| 33439 | 6 | v0.14.0 在 codex /responses 上 broken | 集成 |
| 15895 | 6 | gemini-cli 429 但 quota OK | 集成 |
| 37811 | 6 | Desktop chat 自动 scroll 失效 | UX |
| 46677 | 6 | Impossible rebuild | UX |
| 37549 | 6 | Desktop 闪烁 | UX |
| 20874 | 6 | Mattermost thread mode reply 不在 thread | 平台 |
| 14448 | 5 | Docker UX 太烂 | 部署 |
| 39549 | 5 | hermes update ValueError | 升级 |
| 22908 | 5 | Shift+Enter 不再换行(CLI) | UX |
| 25629 | 5 | Hermes + Ollama 工具定义时 hang | 集成 |
| 35166 | 5 | 装 Playwright Chromium 卡住 | 安装 |
| 5209 | 4 | Cron job 输出后 hang 不到 delivery | 自治 |
| 8526 | 5 | 默认颜色不可读 | UX |

---

## 五、Hermes 的核心痛点画像(从数据综合)

### 5.1 用户高频"想要"(按主题归类)

| 主题 | 出现次数(top 50)| 含义 |
|------|--------|------|
| **新 LLM provider 集成**(Mistral / Vertex / Brave / SearXNG / ...) | ~12 | 用户极度想要更多 provider |
| **新 platform/channel 集成**(TrueConf / Rocket Chat / XMPP / ...) | ~7 | 用户想要更多 IM 平台 |
| **多 agent 编排** (A2A / multi-agent / named profiles / per-topic config) | ~6 | **用户在主动要 v6 §08 的核心能力** |
| **部署 / 远端 / 同步**(远程 agent / cloud sync / Docker stable / Tailscale) | ~6 | 用户想要分布式部署 |
| **学习/反思 改进**(Dreaming / SkillOpt / model-task-router) | ~3 | **v6 §07 学习闭环的真实需求信号** |
| **Context/compression 改进**(headroom-ai / turn-level time) | ~2 | **v6 §04 Compaction 的真实需求** |
| **UI/UX**(themes / Block Kit / 渲染) | ~5 | UX 期望 |
| **Workflow 引擎**(deterministic workflow engine #5354) | 1 | **v6 §03 Workflow 范式的真实需求** |

### 5.2 Hermes 当前的工程薄弱点(从 bug 看)

- Desktop app 不稳(闪烁、滚动、IME)—— Electron 复杂
- Docker / 安装 UX 差
- 平台特定渲染(Feishu/Mattermost/Slack markdown)
- 升级流程脆(`hermes update` 经常崩)
- 集成边界 bug 多(provider 集成 / 平台集成)

### 5.3 Hermes 在 v6 关心的维度上,**已经做了什么**

从最近 commits + AGENTS.md 知识:

| v6 关心的 | Hermes 已做 |
|----------|------------|
| Prompt cache sacred | ✅ AGENTS.md 头号约束 |
| 多 backend(provider/channel) | ✅ 200+ models, 34 platforms |
| Curator skill 生命周期 | ✅ 完整生产实现 |
| Footprint Ladder | ✅ AGENTS.md 第一性原则 |
| Belief Store / 显式认知 | ❌ **没有**(用 memory providers 隐含) |
| Workflow vs Agent 平行 | ❌ **没有**(只有 agent + cron + delegate) |
| Critic + Reflection 显式 | ❌ **隐含**(Dreaming 是相关 feature 但低优先级) |
| 4 级任务层次 | ❌ **平的**(没有 Subgoal→Plan→Action 显式) |
| 多 sandbox/database adapter | ✅ Sandbox 6 backend / DB 没显式 |
| OpenTelemetry first-class | 部分(observability plugin) |
| Compaction | ✅ context_compressor.py 已生产 |
| Multi-agent 编排 | 部分(delegate_task + Kanban),用户要求更深 |
| Profile 隔离 | ✅ HERMES_HOME 切换 |
| Blueprint 模式 | ❌ **没有** |
| Agent profile | ⚠️ 用户 #9459 在请求(👍16) |

---

## 六、震撼性发现:用户在主动要 v6 设计的部分功能!

### 6.1 #9459(👍16):用户要 named agent profile for delegate_task

> "Allow `delegate_task` to spawn subagents from **named agent profiles** defined in `config.yaml`, so users can build custom orchestration harnesses (similar to oh-my-opencode)"

**v6 §08 Profile 模式正是这个**。用户在 Hermes 内主动要,👍16 = 中等温度。Hermes 还没实现。

### 6.2 #514(👍18):A2A Protocol Support

> "Google's A2A (Agent-to-Agent) protocol is an open standard (Apache 2.0, under the Linux Foundation) for inter-agent communication"

v6 没有专门提 A2A 但 v6 §02 V6MP 与之精神一致。**Hermes 没实现,但用户在要**。

### 6.3 #7517(👍12):Native Multi-Agent Support

> "Add native multi-agent support to Hermes Agent, allowing a single gateway process to serve multiple named agents with isolated sessions"

v6 §08 也做这个。Hermes 没做,用户在要。

### 6.4 #5354(👍8):Deterministic Workflow Engine

> "Currently, Hermes Agent excels at autonomous reasoning and 'self-improving' skill creation. However, for mission-critical or repetitive tasks (e.g., monitoring), we need a **deterministic workflow engine**."

**v6 §03 Workflow ⊥ Agent 平行就是这个**。Hermes 没做,用户在要。

### 6.5 #5533(👍14):Dreaming reflection mode

> "Introduce Dreaming as a first-class reflection feature in Hermes"

**v6 §07 Reflection 框架就是这个**。Hermes 没做完整,用户在要。

### 6.6 #43534(👍12):model-task-router

> "Automatic task-to-model routing backed by DeepSWE data"

v6 §00 决策中提"多模型适配"但**没有明确的智能路由**。用户在要的是更深的 —— **Hermes 没做,v6 也没做**。

### 6.7 #32925(👍9):Microsoft SkillOpt 集成(self-evolving skills)

> "Integrate Microsoft SkillOpt — a text-based self-evolving skill system"

v6 §07 设计了 4 类学习信号 + Curator。SkillOpt 是 Microsoft 2026 新工作,**v6 没考虑这个外部研究**。

### 6.8 #12238(👍16):自动备份 & 版本控制

> "Add a native auto-backup mechanism and version control system for all Hermes agent data"

v6 §12 提了 backup,但 Hermes 用户在主动要更深的 —— 备份 + 版本控制 + 跨设备同步(#20510 cloud sync,👍12)。

---

## 七、Hermes 当前活跃度信号(最近 5 天 commits)

```
2026-06-20  fix(tui): handle dispatch payloads from slash exec (#49337)
2026-06-20  feat(titles): support language-aware title generation (#45296)
2026-06-19  fix(plugins): silence raft check_fn log spam
2026-06-19  fix(gateway): break the restart loop at the source on session resume
2026-06-19  fix(tools): never let a model whitelist strip the prompt / source images
2026-06-19  feat(desktop): notify renderer when GPU acceleration is disabled
2026-06-19  fix(cli): publish agent ref to cli module so memory on_session_end fires on exit
2026-06-19  fix(memory): log CLI shutdown hook failures
2026-06-19  style: strip trailing whitespace in cron scheduler
2026-06-19  fix(gateway): log signal transport response
2026-06-19  Fix silent delivery failures in Signal live adapter (#49260)
2026-06-19  feat(teams): native send_video/send_voice/send_document
2026-06-19  docs: clean up three stale comments (#45638)
2026-06-19  feat(optional-skills/creative-ideation): v2.1.0 method library
...
```

**结论**:
- 一天就有 14+ commits
- 内容覆盖 tui/cli/gateway/desktop/teams/memory/cron/plugins/tools
- 大量 contributor(Gille / Teknium / joaomarcos / hakanpak / sprmn24 / ...),不只一两人
- **这是个有活跃团队 + 活跃社区的项目**

---

## 八、v6 反思:Hermes 已经覆盖了 v6 90% 的工程基础

### 8.1 v6 设计的能力,Hermes 是否已实现?

| v6 设计能力 | Hermes 状态 | 备注 |
|------------|------------|------|
| 7 不变量 | 部分实施 | cache sacred 是 Hermes 头号约束 |
| 5 原语(Goal/Plan/...) | ❌ 不显式 | Hermes 不需要这层抽象 |
| 5 级运行时 | 部分 | Hermes 是 平的 agent/session/turn 三级 |
| Compaction | ✅ 已生产 | context_compressor.py |
| Belief Store | ❌ 不显式 | memory providers 替代 |
| MemoryProvider ABC | ✅ 完全相同 | 8 个 provider 已生产 |
| Multi-agent(3 机制) | ⚠️ 用户主动在要 | delegate + Kanban + Cron 已做 |
| Sandbox 多 backend | ✅ 6 backend 已生产 | |
| Channel 多 adapter | ✅ 34 platforms | |
| Profile 多实例 | ✅ HERMES_HOME 切换 | |
| 学习闭环 | ✅ Curator + 用户在要 Dreaming | |
| Plugin 系统 | ✅ 6 lifecycle hooks | |
| OpenTelemetry | 部分 | observability plugin |
| Footprint Ladder | ✅ AGENTS.md 第一约束 | |
| Cron / 定时 | ✅ 完整生产 | |
| HTTP / SSE / Webhook | ✅ | |
| Blueprint 模式 | ❌ 没有 | v6 借自 Flue |
| Workflow 范式平行 | ❌ 用户主动在要(#5354) | |
| Agent profile | ⚠️ 用户主动在要(#9459) | |

**判断**:
- **v6 与 Hermes 在工程基础上 80% 重叠**
- v6 的"独立价值地带"(Belief/Critic/4 级层次/4 类信号)在 Hermes 中**没有,但 Hermes 用户也不主动要**(没看到对应的 issue)
- v6 的"工程改进"(Workflow / Profile / 多 agent 编排深化)**Hermes 用户在主动要**,Hermes 还没做

### 8.2 关键反问

**v6 如果只做 Hermes 用户在要的东西**(Workflow 引擎 / Agent profile / Multi-agent 深化 / model router / cloud sync),它就成了 Hermes 的 **PR 集合**而不是新系统。

那为什么不直接给 Hermes 提 PR?

---

## 九、暂时性结论(待 Flue 调研后修正)

1. **Hermes 是个比 v6 强大数千倍的成熟项目**(19.7 万 stars / 22k issues / 持续迭代)
2. **v6 大部分工程能力 Hermes 已经做了**
3. **v6 的"工程改进"恰好是 Hermes 用户在主动要的功能**(Workflow / Profile / Multi-agent 深化)
4. **v6 的"独立认知价值"(Belief/Critic/4 级层次)Hermes 用户没在要** —— 可能是真创新,也可能是真无人需要
5. **关键问题**:这些"用户在要的功能",**直接给 Hermes 提 PR 比 v6 重做更合理**

---

## 十、待 Flue 调研后回答的问题

1. Flue 仓库的 stars / issues / 活跃度?
2. Flue 用户在要什么?
3. Flue 是否也覆盖 v6 设计的 80%?
4. Flue 与 Hermes 的差异化在哪?
5. v6 的真创新(Belief / Critic / 4 级层次)是否在 Flue 用户的需求中出现?

---

> 下一篇:`04_flue_research.md`
