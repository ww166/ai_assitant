# 05 · v6 vs Hermes vs Flue · 工业级能力矩阵

> **数据来源**:Hermes 调研(`03_hermes_research.md`)+ Flue 调研(`04_flue_research.md`)+ v6 设计文档(16 篇)
> **评分方法**:
> - ✅ = 完整实施(生产可用)
> - ⚠️ = 部分 / 设计 / Beta
> - ❌ = 没有
> **"用户在要" 数据**:基于 GitHub Issues + Discussions reactions

---

## 一、总览矩阵(35 维度)

| 维度 | v6(设计) | Hermes | Flue 1.0 Beta | 用户主动在要? |
|------|----------|--------|---------------|--------------|
| **认知抽象层** | | | | |
| 5 原语(Goal/Plan/Action/Observation/Belief/Value) | ⚠️ 设计 | ❌ | ❌ | **0 用户** |
| Belief Store 显式 | ⚠️ 设计 | ❌ | ❌ | **0 用户** |
| Critic 与 Reflection 显式区分 | ⚠️ 设计 | ❌ Dreaming 在要 | ❌ Dreaming 在要 | 中等(2 处) |
| 4 级任务认知层次 | ⚠️ 设计 | ❌ 平的 | ❌ 平的 | **0 用户** |
| 4 类学习信号 | ⚠️ 设计 | ⚠️ Curator+skill 提炼 | ❌ | 中等 |
| append-only 可重建 | ⚠️ 设计 | ⚠️ session 持久 | ⚠️ session 持久 | 低 |
| 人类 root 编辑 belief | ⚠️ 设计 | ❌ | ❌ | **0 用户** |
| **运行时层** | | | | |
| Agent class | ⚠️ 设计 | ✅ AIAgent | ✅ createAgent | 共识 |
| 5 级运行时(Agent/Harness/Session/Operation/Turn) | ⚠️ 设计 | 3 级隐含 | ✅ 显式 | Flue #91 |
| Workflow 范式 | ⚠️ 设计 | ⚠️ #5354 在要(👍8) | ✅ 已有 | **两者都在要更深** |
| Run vs Dispatch vs Operation 类型区分 | ⚠️ 设计 | ❌ | ✅ | Flue |
| Profile 多实例 | ⚠️ 设计 | ✅ HERMES_HOME | 部分 | 共识 |
| **Context & 内存** | | | | |
| Compaction 双触发 | ⚠️ 设计 | ✅ context_compressor | ✅ compaction.ts | 共识 |
| Cache hit ratio 监控 | ⚠️ 设计 | 部分 | 部分 | 低 |
| MemoryProvider ABC | ⚠️ 设计 | ✅ **8 provider**(honcho/mem0/...) | 部分 | 共识 |
| Session FTS5 search | ⚠️ 设计 | ✅ hermes_state.py | ⚠️ 部分 | 共识 |
| CLAUDE.md / V6.md 静态指令 | ⚠️ 设计 | ✅ | ⚠️ | 共识 |
| **工具与 Skill** | | | | |
| Claude Code 对齐 7 工具 | ⚠️ 设计 | ⚠️ 兼容 | ✅ | 共识 |
| Footprint Ladder | ⚠️ 设计 | ✅ **AGENTS.md 核心** | ⚠️ 隐含 | Hermes 强 |
| Service-gated tool(check_fn) | ⚠️ 设计 | ✅ | 部分 | 共识 |
| Plugin lifecycle hooks(6 种) | ⚠️ 设计 | ✅ | ❌ #168 在要 | Flue 用户在要 |
| Skill three-level loading | ⚠️ 设计 | ✅ skills/optional-skills | ⚠️ #297/#231 在要 | Flue 用户在要 |
| agentskills.io 兼容 | ⚠️ 设计 | ✅ 兼容标准 | 部分 | 共识 |
| MCP first-class | ⚠️ 设计 | ✅ | ✅ #291 在要图像 | 共识 |
| Skill Curator 生命周期 | ⚠️ 设计 | ✅ **完整 11 verb CLI** | ❌ | Flue 用户可学 |
| **多 agent 编排** | | | | |
| Delegate(in-turn,leaf/orchestrator) | ⚠️ 设计 | ✅ delegate_task | ✅ Task tool | 共识 |
| Kanban(durable workqueue) | ⚠️ 设计 | ✅ | ❌ #148 在要 artifacts | Hermes 强 |
| Cron(scheduled) | ⚠️ 设计 | ✅ 3 分钟硬中断 | ⚠️ schedules 刚出 | Hermes 更成熟 |
| Agent Profile 模式 | ⚠️ 设计 | ⚠️ #9459 在要(👍16) | ✅ define_agent_profile | Hermes 用户在要 |
| Native multi-agent(一 gateway 多 agent) | ⚠️ 设计 | ⚠️ #7517 在要(👍12) | ⚠️ 部分 | **两者都在要** |
| 反递归 + 共享 iter budget | ⚠️ 设计 | ✅ | ✅ | 共识 |
| 父子 token rollup | ⚠️ 设计 | 部分 | ❌ #147 在要 | Flue 用户在要 |
| Artifact 共享 / workspace 隔离 | ⚠️ 设计 | ✅ Kanban tenant | ❌ #148 在要 | Flue 用户在要 |
| **执行环境** | | | | |
| Sandbox local + docker | ⚠️ 设计 | ✅ | ✅ | 共识 |
| Sandbox SSH | ⚠️ 设计 | ✅ | ⚠️ | 共识 |
| Sandbox Cloudflare | ⚠️ 设计 | ❌ | ✅ **主打** | Flue 独 |
| Sandbox Modal / Daytona / E2B | ⚠️ 设计 | ✅ Modal/Daytona | ✅ 12 blueprint | Flue 更广 |
| Hibernate / wake-on-demand | ⚠️ 设计 | ✅(Modal/Daytona) | ✅ CF DO | 共识 |
| Network mode RESTRICTED | ⚠️ 设计 | 部分 | 部分 | 共识 |
| File sync(远端) | ⚠️ 设计 | ✅ | ✅ | 共识 |
| **部署目标** | | | | |
| Node 服务器 | ⚠️ 设计 | ✅ | ✅ | 共识 |
| Docker / Helm | ⚠️ 设计 | ✅(2.4GB 镜像被吐槽) | 部分 | 共识 |
| Cloudflare Workers | ⚠️ 设计 | ❌ | ✅ **主打** | Flue 独 |
| GitHub Actions / GitLab CI | ⚠️ 设计 | 部分 | ✅ | Flue 强 |
| Termux / Windows native | ⚠️ 设计 | ✅ | ⚠️ | Hermes 强 |
| **用户接入面** | | | | |
| CLI / TUI | ⚠️ 设计 | ✅ 高质量 | ⚠️ flue dev | Hermes 强 |
| HTTP API | ⚠️ 设计 | ✅ | ✅ | 共识 |
| Websocket | ⚠️ 设计 | ✅ | ✅(SSE) | 共识 |
| Electron Desktop | ⚠️ 设计 | ✅ + bug 多 | ❌ | Hermes 独 |
| ACP(Zed/JetBrains/Neovim/Toad) | ⚠️ 设计 | ✅ #569 还要扩 | ❌ | Hermes 强 |
| 17 channel adapters(Slack/Discord/...) | ⚠️ 设计 | ✅ **34 platforms** | ✅ 17 packages | 共识 |
| 中国 IM(Feishu/Weixin/钉钉/QQ) | ⚠️ 设计 | ✅ | ❌ | Hermes 独 |
| 中东 / 区域 IM(XMPP/Matrix/Mattermost/Signal) | ⚠️ 设计 | ✅ | ⚠️ Matrix 部分 | Hermes 强 |
| React UI hook | ⚠️ 设计 | ❌ | ✅ @flue/react | Flue 独 |
| 跨 channel session continuity | ⚠️ 设计 | ✅ | ⚠️ | Hermes 强 |
| **持久化** | | | | |
| SQLite | ⚠️ 设计 | ✅ + FTS5 | ✅ | 共识 |
| Postgres | ⚠️ 设计 | ⚠️ | ✅ @flue/postgres | Flue 强 |
| MySQL | ⚠️ 设计 | ⚠️ | ✅ blueprint | Flue 独 |
| Redis | ⚠️ 设计 | ✅(pubsub) | ✅ blueprint | 共识 |
| MongoDB | ⚠️ 设计 | ❌ | ✅ blueprint | Flue 独 |
| LibSQL / Turso / Supabase / Valkey | ⚠️ 设计 | ❌ | ✅ 4 blueprints | Flue 独 |
| DB migration 机制 | ⚠️ 设计 | ✅ | ✅ | 共识 |
| **可观察性** | | | | |
| OpenTelemetry first-class | ⚠️ 设计 | 部分(plugin) | ✅ @flue/opentelemetry | Flue 更强 |
| Cost / token tracking | ⚠️ 设计 | ✅ AccountUsage/CreditsTracker | ⚠️ | Hermes 更成熟 |
| Audit log(human + AI 操作) | ⚠️ 设计 | 部分 | ❌ #168 在要 | Flue 用户在要 |
| LiveLog 流式 | ⚠️ 设计 | ✅ agent.log/errors.log/gateway.log | ⚠️ | Hermes 强 |
| SSE 事件流 | ⚠️ 设计 | ✅ | ✅ | 共识 |
| Prometheus exporter | ⚠️ 设计 | 部分 | ⚠️ | 中 |
| Sentry / Braintrust 集成 | ⚠️ 设计 | ✅(plugin) | ✅(blueprint) + #295 stacktrace 在修 | 共识 |
| Cache hit ratio 健康监控 | ⚠️ 设计 | 隐含 | ⚠️ | 低 |
| Profiler | ⚠️ 设计 | 部分 | ⚠️ | 低 |
| **安全与可靠性** | | | | |
| Permission 4 模式(default/auto-accept/plan/auto) | ⚠️ 设计 | ✅ Claude Code 对齐 | ✅ | 共识 |
| Secret store 抽象 | ⚠️ 设计 | ✅ secret_scope/sources | 部分 | Hermes 强 |
| External vault(Bitwarden/Infisical/Proton) | ⚠️ 设计 | ✅ BWS,#22791/#30649 在加 | ❌ | Hermes 强 |
| Token-level redact | ⚠️ 设计 | ✅ redact.py | ⚠️ | Hermes 强 |
| IAM / RBAC / Token PAT | ⚠️ 设计 | ⚠️ | ⚠️ | 弱 |
| Sandbox network RESTRICTED + 白名单 | ⚠️ 设计 | 部分 | 部分 | 共识 |
| Iteration / Cost / Wall-clock 3 budget | ⚠️ 设计 | ✅ iteration_budget | ⚠️ | Hermes 强 |
| Cron 3 分钟硬中断 | ⚠️ 设计 | ✅(实战验证) | ❌ | Hermes 独 |
| Backup / Rollback(skill/belief) | ⚠️ 设计 | ✅ Curator backup/rollback | ❌ | Hermes 独 |
| **生态与扩展** | | | | |
| Plugin 系统(用户 plugin) | ⚠️ 设计 | ✅ ~/.hermes/plugins/ | ⚠️ skill 是用户提示 | Hermes 强 |
| Skill 系统(用户提示) | ⚠️ 设计 | ✅ skills/ + optional-skills/ | ✅ SKILL.md | 共识 |
| Blueprint 模式(coding agent 生成) | ⚠️ 设计 | ❌ | ✅ **创新** | Flue 独 |
| MCP server catalog | ⚠️ 设计 | ✅ | ✅ | 共识 |
| Marketplace / Ecosystem catalog | ⚠️ 设计 | 暗示 Nous Portal | ⚠️ ecosystem-catalog.ts | Flue 在做 |
| **配置与开发** | | | | |
| Setup wizard | ⚠️ 设计 | ✅ `hermes setup` | ⚠️ `pnpm create flue-app` | Hermes 强 |
| Doctor 诊断 | ⚠️ 设计 | ✅ `hermes doctor` | ❌ | Hermes 独 |
| 配置纪律(.env=secret only) | ⚠️ 设计 | ✅ AGENTS.md 硬规则 | ✅ | 共识 |
| Hot reload / dev watcher | ⚠️ 设计 | ⚠️ | ✅ `flue dev` + #314/#316/#324/#326 bug | Flue 在做 |
| Hot config update | ⚠️ 设计 | ⚠️ | ⚠️ | 弱 |
| Migrate from previous(`hermes claw migrate`) | ⚠️ 设计 | ✅ | ⚠️ | Hermes 强 |
| **学习与自我改进** | | | | |
| Skill auto-extraction(成功 → skill) | ⚠️ 设计 | ✅ created_by:agent | ❌ | Hermes 独 |
| Reflection(失败 → 反思) | ⚠️ 设计 | ⚠️ Dreaming 在要 #5533 | ⚠️ Dreaming 在要 #76 | **两者用户在要** |
| Belief Bayesian 更新 | ⚠️ 设计 | ❌ | ❌ | **0 用户** |
| Honcho user modeling | ⚠️ 设计 | ✅ | ❌ | Hermes 独 |
| Skill telemetry sidecar(.usage.json) | ⚠️ 设计 | ✅ | ❌ | Hermes 独 |
| Skill pin / unpin / archive / restore | ⚠️ 设计 | ✅ | ❌ | Hermes 独 |
| 涌现曲线评估 | ⚠️ 设计 | ⚠️ 暗示 | ❌ | 弱(研究方向) |
| Model task router(自动模型路由) | ⚠️ 设计 | ⚠️ #43534 在要(👍12) | ❌ | Hermes 用户在要 |
| **集成 LLM Provider** | | | | |
| Anthropic / Claude | ⚠️ 设计 | ✅ + OAuth #25267 在加 | ✅ 默认 | 共识 |
| OpenAI / Codex | ⚠️ 设计 | ✅ | ✅ | 共识 |
| Gemini / Vertex | ⚠️ 设计 | ⚠️ #13484/#12639 在加 | ⚠️ | 共识弱 |
| Mistral / Cohere | ⚠️ 设计 | ⚠️ #20859/#7856 在加 | ⚠️ | 共识弱 |
| Ollama 本地 | ⚠️ 设计 | ✅ + 25629 bug | ✅ | 共识 |
| OpenRouter(200+ models) | ⚠️ 设计 | ✅ | ⚠️ | Hermes 强 |
| z.ai / Moonshot / xAI / Hugging Face | ⚠️ 设计 | ✅ | ⚠️ | Hermes 强 |
| Cloudflare Workers AI | ⚠️ 设计 | ❌ | ✅ | Flue 独 |

---

## 二、关键评分(把 ✅ ⚠️ ❌ 量化)

| 大类 | v6(设计中) | Hermes 实施 | Flue 1.0 Beta | 用户主动在要的 |
|------|-------------|-------------|---------------|------------|
| 认知抽象层(7 维) | 0 实 | 0.5(Curator 算 0.5) | 0(完全没有) | 7042 feature requests 里**没**主动要 |
| 运行时层(6 维) | 0 实 | 4 实 | 5 实 | Workflow、Profile、Multi-agent 在要 |
| Context & 内存(5 维) | 0 实 | 5 实 | 4 实 | 共识 |
| 工具与 Skill(8 维) | 0 实 | 7 实 | 5 实 | nested skill / hooks 在要 |
| 多 agent 编排(7 维) | 0 实 | 5 实 | 3 实 | Native multi-agent 强需求 |
| 执行环境(7 维) | 0 实 | 6 实 | 6 实 | 共识(CF 是 Flue 独) |
| 部署目标(5 维) | 0 实 | 3 实 | 5 实 | Cloudflare 是 Flue 独 |
| 用户接入面(11 维) | 0 实 | 10 实(34 platforms!) | 6 实(17 packages) | Hermes 接入更广 |
| 持久化(7 维) | 0 实 | 3 实 | 7 实 | Flue 持久化更全 |
| 可观察性(9 维) | 0 实 | 6 实 | 5 实 | Audit 在要 |
| 安全可靠性(10 维) | 0 实 | 8 实 | 4 实 | Hermes 显著领先 |
| 生态扩展(5 维) | 0 实 | 4 实(plugin/skill 双系统) | 3.5 实(blueprint 创新) | Flue 创新 |
| 配置开发(6 维) | 0 实 | 5 实 | 3 实 | Hermes 强 |
| 学习改进(8 维) | 0 实 | **7 实**(独有!) | 0 实 | Dreaming 在要 |
| LLM provider(8 维) | 0 实 | 8(覆盖最广) | 5(CF 是优势) | Hermes 强 |

**总分(满分 109)**:
- v6:**0 实**(全部是设计)
- Hermes:**82.5 实**(75.7% 覆盖)
- Flue 1.0 Beta:**63 实**(57.8% 覆盖)

---

## 三、Hermes vs Flue · 不同维度上的"赢家"

| 维度家族 | 谁更强 | 差距 |
|---------|--------|------|
| 用户基数 / 规模 | **Hermes**(197k vs 5.8k stars) | 33× |
| 用户接入面广度(34 vs 17 channel) | **Hermes** | 2× |
| 持久化 backend 多样性 | **Flue**(7 vs 3) | 2× |
| 部署目标广度(Cloudflare 等 edge) | **Flue** | Flue 独占 edge |
| 工程纪律(TypeScript / structured errors) | **Flue** | Flue 更工程师味 |
| 学习闭环成熟度(Curator / 反思 / 用户建模) | **Hermes** | **Hermes 独有** |
| 安全 / Vault / Secret | **Hermes** | Hermes 显著强 |
| Cron 工程化(3 分钟硬中断) | **Hermes** | Hermes 独 |
| Plugin lifecycle | **Hermes** | Hermes 6 个 hook |
| Blueprint 模式 | **Flue** | Flue 独 |
| TypeScript 类型化 | **Flue** | Flue 独 |
| 中国 / 区域 IM | **Hermes** | Hermes 独 |
| Electron Desktop App | **Hermes** | Hermes 独 |
| React UI | **Flue** | Flue 独 |
| **Workflow ⊥ Agent first-class** | **Flue** | Flue 已有,Hermes 用户在要 |
| **5 级运行时显式** | **Flue** | Flue 已实施 |
| Multi-agent 编排深度 | **Hermes**(Kanban+delegate+Cron 三套) | Hermes 实操更完整 |
| MCP first-class | 平 | 共识 |
| 文档质量 | Hermes(AGENTS.md 1369 行) | 都好 |
| 创始人 brand 背书 | Flue(Astro 创始人)+ Hermes(Nous Research) | 都强 |

---

## 四、v6 设计中"vs Hermes 强,vs Flue 强"的能力

### 4.1 v6 强过 Hermes 的(理论上)

| v6 能力 | 为什么强 | 但 Hermes 用户在要这个吗? |
|---------|---------|--------------------------|
| Workflow first-class | Hermes 没有 | ⚠️ #5354 在要(👍8,温度中) |
| 5 级运行时显式 | Hermes 隐含 | 没有强需求信号 |
| Blueprint 模式 | Hermes 没有 | 没人在要(但用户没意识到) |
| Cloudflare Workers 部署 | Hermes 没有 | 没人在要 |
| Belief 显式认知 | Hermes 无 | **0 用户在要** |
| 4 级任务认知层次 | Hermes 平 | **0 用户在要** |

### 4.2 v6 强过 Flue 的(理论上)

| v6 能力 | 为什么强 | 但 Flue 用户在要这个吗? |
|---------|---------|------------------------|
| 学习闭环(Curator + Belief + Reflection) | Flue 无 | ⚠️ Dreaming #76 中 |
| Multi-agent 三机制(delegate + Kanban + Cron) | Flue 部分 | ✅ #201/#148/#147/#312 多个在要 |
| Profile 多实例 | Flue 部分 | 没强信号 |
| Plugin lifecycle hooks | Flue 无 | ✅ #168 在要 |
| Skill 三级加载 | Flue 部分 | ✅ #297/#100/#231 在要 |
| Cron 3 分钟硬中断 | Flue 无 | ⚠️ #158 在要 |
| 中国 / 区域 IM | Flue 无 | 不在 Flue 用户群中 |

### 4.3 v6 不如 Hermes / Flue 的(残酷事实)

| v6 弱项 | 输给谁 | 差距 |
|---------|--------|------|
| 实施完整度 | 输给两者 | v6 是 0 行代码;Hermes 75.7%;Flue 57.8% |
| 用户基数 | 输给两者(0 vs 197k vs 5.8k) | 巨大 |
| 工程团队 | 输给 Astro / Nous Research(都是顶级团队) | 巨大 |
| brand / 信任 | 输给 Astro brand + Nous Research brand | 巨大 |

---

## 五、关键"用户主动在要"的需求清单(7111 个真实需求中)

按"v6 覆盖的 + 用户真实在要的"过滤出来:

### 5.1 强信号需求(👍/💬 ≥ 10 或多重独立请求)

| 需求 | 来源 | 与 v6 关系 |
|------|------|----------|
| Multi-agent 编排深化(Profile / 一 gateway 多 agent) | Hermes #9459(👍16)、#7517(👍12)、#5143(👍14)、Flue #201/#312 | **v6 §08 完全对应** |
| Cloud sync(跨设备同步)| Hermes #20510(👍12) | v6 没专门提 |
| 自动备份 + 版本控制 | Hermes #12238(👍16) | v6 §12 提到但弱 |
| Dreaming / 反思 | Hermes #5533(👍14)、Flue #76 | **v6 §07 完全对应** |
| Multi-role auto-routing | Hermes #5143(👍14) | v6 §08 部分 |
| LLM model switch by skill | Hermes #5997(👍14) | v6 §06 隐含 |
| ACP Server Mode (Zed/JetBrains/Toad) | Hermes #569(👍9) | v6 §09 没强调 |
| A2A Agent-to-Agent Protocol | Hermes #514(👍18) | v6 §02 精神类似但未对齐协议 |
| Deterministic Workflow Engine | Hermes #5354(👍8) | **v6 §03 Workflow 完全对应** |
| Cron live chat injection(自治) | Hermes #5712(👍11) | v6 §08 部分 |
| Multi-account skill(google-workspace) | Hermes #15602(👍12) | v6 §06 部分 |
| External vault(Infisical/Proton) | Hermes #22791(👍13)、#30649(👍8) | v6 §12 部分 |
| Mistral / Vertex AI native | Hermes #20859(👍14)、#13484(👍12) 等 | LLM provider 扩展 |
| OAuth subscription provider(Codex 风格) | Hermes #25267(👍34) | LLM auth |
| Improved themes(UX) | Hermes #18080(👍43) | 仅 UX |
| Plugin lifecycle hooks for policy / audit | Flue #168 | **v6 §06/§10/§12 对应** |
| Built-in workflow orchestration(parallel/pipeline) | Flue #201 | **v6 §03 对应** |
| Reusable Actions orchestration | Flue #312 | **v6 §03 Workflow named** |
| Artifact channels / shared workspace | Flue #148 | **v6 §08 部分** |
| Task telemetry & usage rollup | Flue #147 | **v6 §10 对应** |
| Agent lifecycle control API | Flue #91 | **v6 §01 5 级运行时** |
| Nested skills | Flue #100 | **v6 §06** |
| git-worktree sandbox | Flue #207 | v6 §05 没强调 |

### 5.2 弱信号 / 零信号

**v6 设计但 0 用户主动在要**:
- 5 原语认知抽象
- Belief Store 显式
- 4 级任务认知层次
- append-only 完全可重建
- Bayesian-like belief 更新
- 人类 root 编辑 belief
- "涌现曲线"作为评估指标

---

## 六、能力矩阵的 6 个洞察

### 6.1 v6 = (Hermes 工程 + Flue 工程 + v5 认知概念)

**v6 设计的能力,80% 是 Hermes 和 Flue 已有的并集** —— 这是"集大成"或"重复发明"的分界线。

### 6.2 v6 的 20% 独立部分(认知抽象)= 0 用户主动在要

**最严重的发现**:Belief Store、5 原语、4 级层次、Bayesian、root 编辑 belief —— 这些 v6 自称"独立价值"的概念,在 **7111 个真实用户需求**中**0 个**对应。

### 6.3 v6 部分"工程改进"是真实需求

Workflow / Multi-agent / Profile / Dreaming —— **这些 Hermes 和 Flue 用户都在主动要**。但这是 Hermes 和 Flue **本身**需要补的功能,不是 v6 应该新立项做的。

### 6.4 Hermes 和 Flue 互补,共同覆盖了 v6 设计的 ~90%

- Hermes 强:用户基数、学习闭环、安全、Cron、Plugin、中国 IM
- Flue 强:TypeScript 工程、Blueprint、Cloudflare、Workflow first-class、5 级运行时
- v6 试图同时具备两者 → **这种"全栈"野心很危险**

### 6.5 v6 缺乏 brand 与团队

Hermes 有 **Nous Research** brand(顶级独立 AI 研究);Flue 有 **Astro** brand + Fred K. Schott 创始人 reputation。**v6 没有 brand,没有团队,没有 commit 历史**。

### 6.6 "用户基数"差距决定"赢家通吃"

| 项目 | stars | 月活假设 | 反馈量 |
|------|-------|---------|--------|
| Hermes | 197k | 万级 | 22k issues |
| Flue | 5.8k | 千级 | 21 issues |
| v6 | 0 | 0 | 0 |

agent 框架是"赢家通吃"市场。**没有用户 = 没有数据 = 没法学习闭环涌现 = v6 §07 学习曲线无从验证**。

---

## 七、本章结论

1. **v6 设计的 80% 能力,Hermes / Flue 已经具备或即将具备**(它们 5-7 天就 push)
2. **v6 真正"独立"的 20%(认知抽象)在 7111 个真实需求中 0 投票** —— 这是关键警告
3. **v6 的"工程改进"(Workflow / Multi-agent / Profile / Reflection)恰好是 Hermes 和 Flue 用户在主动要的** —— 但应该贡献到那两个项目,而不是自立
4. **v6 没有 brand / 团队 / 用户基数** —— 在赢家通吃市场是死局

下一篇:[06_multi_viewpoint.md](./06_multi_viewpoint.md) —— 6 种用户视角辩论
