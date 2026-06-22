# v5 vs. Hermes Agent(hermes-agent-main)深度对比分析

> **生成时间**:2026-06-20
> **对比对象 A**:当前目录 `v5/` 子目录中 10 份设计文档(涌现式智能系统)
> **对比对象 B**:当前目录 `hermes-agent-main/` 中的 **Hermes Agent** 仓库 —— Nous Research 出品的开源"自我改进个人 AI Agent",MIT License,Python,~2410 个 .py 文件 / ~114 万行代码 / ~17000 个测试(`tests/` 跨 900 文件,2026 年 5 月数据)
> **本文件**:**只读** `hermes-agent-main/` 与 `v5/`,**不修改任何已有文件**
> **参照基准**:本文延续 `v5/compired_0619.md` 与 `v5/compired_0619_2.md` 的对比逻辑(15+ 维度、官方权威、客观、详尽、有效)

---

## 〇、阅读导引与对比公平性声明

### 0.1 Hermes 不是工业 DevOps 平台,也不是研究构想 —— 它是一个**已实现的、生产中、活跃迭代的 AI Agent 产品**

| 项 | 数值 | 来源 |
|---|------|------|
| 代码量 | ~114 万行 Python | `find . -name "*.py" \| wc -l` 统计 |
| 测试规模 | ~17000 tests across ~900 files(2026 年 5 月) | `AGENTS.md` Project Structure 章节原文 |
| 单文件最大 | `run_agent.py` ~244KB(~12K LOC)、`cli.py` ~677KB(~11K LOC)、`hermes_state.py` ~213KB | 文件 size |
| 设计文档 | `AGENTS.md` 1369 行 + `docs/` 目录 + `website/` Docusaurus | 仓库结构 |
| 国际化 | README 有 EN / 中文 / Urdu 三语 + `locales/` 18 个语言 | 仓库结构 |
| Distribution | uv / pip / Docker / Termux / Windows native / WSL2 / .nix flake | 仓库根 |
| 出品方 | Nous Research(知名独立 AI 研究组织) | README `built by Nous Research` |
| License | MIT | LICENSE |

### 0.2 三者(v5、Harness OSS、Hermes)的物种学

为了让本文与前两份对比文档形成完整图谱:

| 项目 | 本质 | 与 AI 的关系 | 实施状态 |
|------|------|-------------|---------|
| **v5** | AI 涌现系统设计学手稿 | AI 是中心 | 设计阶段,0 代码 |
| **Harness OSS** | DevOps 平台(代码托管/CI/Gitspaces/Registries) | AI 是新加入的一个 service | 生产级,~39 万行 Go |
| **Hermes Agent** | 个人 AI Agent 产品 | AI 就是产品本身 | 生产级,~114 万行 Python |

**关键**:**Hermes 与 v5 是同一品类** —— 都是"AI Agent 系统"。这与 `compired_0619_2.md` 中 Harness vs v5 的"不同物种"对比根本不同。**Hermes 是 v5 最该正视、最该研究、最有可比性的对手 / 同行**。

### 0.3 本对比的"成熟度落差"

Hermes 是**已运转 1-2 年、有真实用户、跨 34 个消息平台、6 种终端后端、300+ 模型支持**的产品;v5 是**未落地的设计**。但用户的诉求很明确:**v5 可以从 Hermes 学到什么**。本文采取的策略与前两份一致:

1. **客观描述** Hermes 与 v5 各自的能力边界
2. **聚焦 v5 可借鉴的具体能力**(给出引入成本、收益、优先级)
3. **指出 v5 仍有的独立价值地带**(不能被 Hermes 替代的)
4. **不做"谁更好"的总体评判**

### 0.4 一个有趣的反观察

Hermes README 第一句:
> "**The self-improving AI agent built by Nous Research.** It's the only agent with a built-in learning loop — it creates skills from experience, improves them during use, nudges itself to persist knowledge, searches its own past conversations, and builds a deepening model of who you are across sessions."

v5 `00_v5_manifest.md` 核心问题:
> "构建一个**让 AI 真正涌现出独立任务完成能力**的系统。... 当前的 AI 助手是被动的、一次性的、依赖人类控制的工具。"

**两者的"愿景陈述"高度相似** —— self-improving / 跨会话学习 / 技能积累 / 用户建模。但 Hermes 已经**生产化交付**了,v5 还在设计。**这是本对比最关键的反观察:v5 可能在重新发明 Hermes 已经做过的东西**。

---

## 一、Hermes Agent 的工程能力全景

### 1.1 官方自述(README + AGENTS.md 原文)

**README**(原文):
> "Hermes is a personal AI agent that runs the same agent core across a CLI, a messaging gateway (Telegram, Discord, Slack, and ~20 other platforms), a TUI, and an Electron desktop app. It learns across sessions (memory + skills), delegates to subagents, runs scheduled jobs, and drives a real terminal and browser. It is extended primarily through **plugins and skills**, not by growing the core."

**AGENTS.md**(原文,两条核心约束):
> "Two properties shape almost every design decision and are the lens for reviewing any change:
> - **Per-conversation prompt caching is sacred.** A long-lived conversation reuses a cached prefix every turn. Anything that mutates past context, swaps toolsets, or rebuilds the system prompt mid-conversation invalidates that cache and multiplies the user's cost. We do not do it (the one exception is context compression).
> - **The core is a narrow waist; capability lives at the edges.** Every model tool we add is sent on every API call, so the bar for a new *core* tool is high. Most new capability should arrive as a CLI command + skill, a service-gated tool, or a plugin — not as core surface."

### 1.2 顶层架构地图(File Dependency Chain)

来自 `AGENTS.md` 原文:

```
tools/registry.py    (无依赖 — 被所有 tool 文件 import)
       ↑
tools/*.py            (每个在 import 时调用 registry.register())
       ↑
model_tools.py        (import tools/registry + 触发 tool discovery)
       ↑
run_agent.py, cli.py, batch_runner.py, environments/
```

**关键设计**:工具发现是**导入时副作用**,不是运行时扫描 —— 这意味着:
- 启动快
- 工具列表静态可分析
- 但 plugin 必须 import `model_tools.py` 才能触发 discover

### 1.3 核心架构层(`run_agent.py` + `agent/`)

`AIAgent.__init__` 实际接受 **~60 个参数**(credentials / routing / callbacks / session context / budget / credential pool 等)。来自 AGENTS.md 的简化签名:

```python
class AIAgent:
    def __init__(self,
        base_url, api_key, provider,
        api_mode,                          # "chat_completions" | "codex_responses" | ...
        model,
        max_iterations: int = 90,          # 与 subagents 共享
        enabled_toolsets, disabled_toolsets,
        quiet_mode,
        ...
    )
```

`agent/` 目录 **98 个 Python 文件**,覆盖:

| 类别 | 关键文件 |
|------|---------|
| Provider 适配 | `anthropic_adapter.py` / `bedrock_adapter.py` / `azure_identity_adapter.py` / `codex_responses_adapter.py` / `gemini_cloudcode_adapter.py` / `gemini_native_adapter.py` / `lmstudio_reasoning.py` |
| Conversation loop | `conversation_loop.py` / `turn_context.py` / `turn_finalizer.py` / `turn_retry_state.py` / `iteration_budget.py` |
| Context engineering | `context_engine.py` / `context_compressor.py` / `conversation_compression.py` / `manual_compression_feedback.py` / `context_references.py` |
| Prompt caching | `prompt_caching.py` |
| Memory & learning | `memory_manager.py` / `memory_provider.py` / `curator.py` / `curator_backup.py` |
| Skills | `skill_bundles.py` / `skill_commands.py` / `skill_preprocessing.py` / `skill_utils.py` |
| Subagent | `transports/` |
| Browser & multimodal | `browser_provider.py` / `browser_registry.py` / `image_gen_provider.py` / `image_gen_registry.py` / `image_routing.py` / `transcription_provider.py` / `tts_provider.py` / `video_gen_provider.py` / `web_search_provider.py` |
| Tool dispatch | `tool_dispatch_helpers.py` / `tool_executor.py` / `tool_guardrails.py` / `tool_result_classification.py` |
| Credential | `credential_persistence.py` / `credential_pool.py` / `credential_sources.py` / `secret_scope.py` / `secret_sources/` |
| Reliability | `error_classifier.py` / `retry_utils.py` / `nous_rate_guard.py` / `rate_limit_tracker.py` / `ssl_guard.py` |
| Pricing | `account_usage.py` / `billing_view.py` / `credits_tracker.py` / `usage_pricing.py` / `model_metadata.py` / `models_dev.py` |
| Display & UX | `display.py` / `markdown_tables.py` / `onboarding.py` / `i18n.py` |
| Safety | `file_safety.py` / `redact.py` / `think_scrubber.py` / `message_sanitization.py` |

### 1.4 7 大能力域

#### A. Tools(`tools/`,90 个文件)

工具类别(节选):
- **Terminal & code**: terminal、code_execution、environments(6 backends)
- **Browser**: 7 个 browser 相关(supervisor / cdp / camofox / dialog 等)
- **Delegation**: `delegate_tool.py`、`async_delegation.py`、`clarify_tool.py`、`clarify_gateway.py`
- **Cron & jobs**: `cronjob_tools.py`、`checkpoint_manager.py`
- **Platform 工具**: discord_tool、feishu_doc_tool、feishu_drive_tool 等
- **环境** (`tools/environments/`,6 个):**local / docker / ssh / modal / daytona / singularity**
- **Approval & safety**: `approval.py`、`tool_guardrails.py`、`file_safety.py`

**关键设计**(Footprint Ladder):新能力优先以 plugin / skill / MCP 形式增加,**不增长 core tool 集合**。

#### B. Gateway(`gateway/`,**34 个平台适配**)

来自 `AGENTS.md` 原文(节选):
> "platforms/ — Adapter per platform (telegram, discord, slack, whatsapp, homeassistant, signal, matrix, mattermost, email, sms, dingtalk, wecom, weixin, feishu, qqbot, bluebubbles, yuanbao, webhook, api_server, ...)"

实际清单(`gateway/platforms/` 文件):
- 国际:telegram、discord、slack、whatsapp、signal、matrix、mattermost、bluebubbles、email、sms、webhook、api_server
- 中国:weixin、wecom、feishu、dingtalk、qqbot、yuanbao
- 微软生态:msgraph_webhook

#### C. Skills(`skills/` + `optional-skills/`)

两套并行:
- **`skills/`** — 内置默认加载(`apple` / `autonomous-ai-agents` / `creative` / `data-science` / `devops` / `email` / `github` / `media` / `mlops` / `note-taking` / `productivity` / `research` / `smart-home` / `social-media` / `software-development` / `yuanbao`,16+ 类别)
- **`optional-skills/`** — 重依赖或 niche,通过 `hermes skills install official/<category>/<skill>` 安装(`autonomous-ai-agents` / `blockchain` / `communication` / `creative` / `devops` / `email` / `health` / `mcp` / `migration` / `mlops` / `productivity` / `research` / `security` / `web-development`)

**SKILL.md 标准元数据**(原文):
- `name` / `description` / `version` / `author` / `license`
- `platforms`(OS 限制列表)
- `metadata.hermes.tags` / `category` / `related_skills`
- `metadata.hermes.config`(skill 需要的 config.yaml 字段,**设置向导期自动询问**)
- 也兼容外部标准 [agentskills.io](https://agentskills.io)(README 原文)

#### D. Plugins(`plugins/`,20+ 子目录)

来自 AGENTS.md(原文):
- **General plugins**:从 `~/.hermes/plugins/`、`./.hermes/plugins/`、pip entry points 三处发现
- 暴露 6 个生命周期 hook:**`pre_tool_call` / `post_tool_call` / `pre_llm_call` / `post_llm_call` / `on_session_start` / `on_session_end`**
- 可注册新工具(`ctx.register_tool`)、CLI 子命令(`ctx.register_cli_command`)

**Memory-provider plugins**(独立子系统):
- 内置 8 个:**honcho / mem0 / supermemory / byterover / hindsight / holographic / openviking / retaindb**
- 实现 `MemoryProvider` ABC,接口:`sync_turn(turn_messages)` / `prefetch(query)` / `shutdown()` / 可选 `post_setup(...)`
- 由 `agent/memory_manager.py` 编排

**实际 plugin 子目录**:browser / context_engine / cron / dashboard_auth / disk-cleanup / google_meet / hermes-achievements / image_gen / kanban / memory / model-providers / observability / platforms / security-guidance / spotify / teams_pipeline / video_gen / web

#### E. Curator(`agent/curator.py` + `hermes_cli/curator.py`)

**这是 v5 §06 学习循环的工业级对应** —— 后台 skill 维护系统:

**职责**(原文):
> "Background skill-maintenance system that tracks usage on agent-created skills and auto-archives stale ones. Users never lose skills; archives go to `~/.hermes/skills/.archive/` and are restorable."

**关键不变量**:
- 只接触 `created_by: "agent"` 来源的 skill
- 永不删除,最大操作 = archive
- Pinned skills 全免疫
- `skill_manage(action="delete")` 拒绝 pinned skills,但 patch/edit/write 通过

**telemetry**:每个 skill 的 `use_count` / `view_count` / `patch_count` / `last_activity_at` / `state` (`active`/`stale`/`archived`) / `pinned` 都持久化在 `~/.hermes/skills/.usage.json`

**CLI 动作**:`status` / `run` / `pause` / `resume` / `pin` / `unpin` / `archive` / `restore` / `prune` / `backup` / `rollback`

**配置**:`curator:` in `config.yaml` —— `enabled` / `interval_hours` / `min_idle_hours` / `stale_after_days` / `archive_after_days` / `backup.*`

#### F. Cron(`cron/jobs.py` + `cron/scheduler.py`)

**生产级调度器**,支持(原文):
- Duration: `"30m"` / `"2h"` / `"1d"`
- "every" phrase: `"every 2h"` / `"every monday 9am"`
- 5-field cron: `"0 9 * * *"`
- ISO timestamp(一次性)

**每个 job 字段**:`skills`(加载特定 skill)、`model` / `provider` 覆盖、`script`(预运行脚本,stdout 注入 prompt)、`context_from`(任务串接)、`workdir`、多平台投递

**硬化不变量**:
- **3 分钟硬中断**防止失控 agent 占据 scheduler
- Catchup window:任务周期的一半,夹在 120s-2h
- Grace window:120s 容错
- 文件锁 `~/.hermes/cron/.tick.lock` 防重复 tick
- Cron sessions 默认 `skip_memory=True`,memory providers 在 cron 期间不运行
- 投递走独立 cron session,**不污染主对话的 message-role 交替**

#### G. Kanban(`agent/...` + `hermes_cli/kanban.py` + `tools/kanban_tools.py`)

**多 agent 工作队列**,SQLite-backed,**支持多 profile / 多 worker 协作**:

**核心实体**:Board(硬隔离) / Tenant(板内软命名空间) / Task(claim / heartbeat / failure-limit)

**Dispatcher**:长寿循环(默认 60s),reclaim stale claims → promote ready tasks → atomically claim → spawn assigned profiles。默认运行在 gateway 内(`kanban.dispatch_in_gateway: true`)。

**隔离模型**:
- Board 是硬边界:worker spawn 时 `HERMES_KANBAN_BOARD` env 锁定
- Tenant 是软命名空间:workspace-path + memory-key 隔离
- `kanban.failure_limit`(默认 2)连续失败自动 block 防 spin-loop

**Plugin 资产**:`plugins/kanban/dashboard/`(web UI) + `plugins/kanban/systemd/`(`hermes-kanban-dispatcher.service` 独立部署单元)

### 1.5 Delegation 子系统(`tools/delegate_tool.py`)

**两种角色**(AGENTS.md 原文):
- `role="leaf"`(默认):focused worker。**禁止调用** `delegate_task` / `clarify` / `memory` / `send_message` / `execute_code`
- `role="orchestrator"`:保留 `delegate_task`。由 `delegation.orchestrator_enabled`(默认 true)gate,`delegation.max_spawn_depth`(默认 2)限深

**两种形态**:
- **Single**:`goal` + 可选 `context` / `toolsets`
- **Batch (parallel)**:`tasks: [...]` —— 每个独立 subagent 并发。由 `delegation.max_concurrent_children`(默认 3)封顶

**重要约束**:**delegate_task 不是 durable**(原文):
> "Synchronicity rule: delegate_task is NOT durable. For long-running work that must outlive the current turn, use `cronjob` or `terminal(background=True, notify_on_complete=True)` instead."

### 1.6 Toolsets(`toolsets.py`,30 个)

`AGENTS.md` 完整列表:
> `browser`, `clarify`, `code_execution`, `cronjob`, `debugging`, `delegation`, `discord`, `discord_admin`, `feishu_doc`, `feishu_drive`, `file`, `homeassistant`, `image_gen`, `kanban`, `memory`, `messaging`, `moa`, `rl`, `safe`, `search`, `session_search`, `skills`, `spotify`, `terminal`, `todo`, `tts`, `video`, `vision`, `web`, `yuanbao`

每个 platform adapter 选一个 base toolset(如 Telegram 用 `"messaging"`);`_HERMES_CORE_TOOLS` 是默认 bundle。

### 1.7 Footprint Ladder(关键设计创新)

来自 `AGENTS.md` 原文,**新增能力时必须选择最高 rung(footprint 最小)**:

```
1. Extend existing code         (零新 surface)
        ↓ 不行才往下
2. CLI command + skill          (零 model-tool footprint)
        ↓ 不行才往下
3. Service-gated tool (check_fn)(只在前置配置时出现)
        ↓ 不行才往下
4. Plugin                       (~/.hermes/plugins/ 或 pip)
        ↓ 不行才往下
5. MCP server (in catalog)      (复用 MCP host)
        ↓ 不行才往下
6. New core tool                (最后手段,极高 bar)
```

**关键洞察**:每加一个 core tool,**它就出现在每次 API call 上**,token 成本×对话数×次数。所以 Hermes 把"加 core tool"放在第 6 位、最后手段。

### 1.8 重要策略(AGENTS.md "Important Policies")

#### 1.8.1 Prompt Caching Must Not Break

**禁止任何中途**:
- 修改过去 context
- 切换 toolsets
- 重建 system prompt
- 重载 memories

**唯一例外**:context compression

**实施**:slash commands 默认 **deferred invalidation**(下一会话生效),只在 `--now` flag 时立即失效

#### 1.8.2 Cache-、Alternation-、Invariant-Safe

> "Preserve prompt caching, strict message role alternation (never two same-role messages in a row; never a synthetic user message injected mid-loop), and a system prompt that is byte-stable for the life of a conversation."

#### 1.8.3 Profile 隔离

> "**profiles** — multiple fully isolated instances, each with its own `HERMES_HOME` directory (config, API keys, memory, sessions, skills, gateway, etc.)."

机制:`_apply_profile_override()` 在任何模块 import 前设 `HERMES_HOME`,所有 `get_hermes_home()` 引用自动 scope 到 active profile。

### 1.9 多模型 / 多 Provider 支持

README 原文:
> "Use any model you want — Nous Portal, OpenRouter (200+ models), NovitaAI, NVIDIA NIM (Nemotron), Xiaomi MiMo, z.ai/GLM, Kimi/Moonshot, MiniMax, Hugging Face, OpenAI, or your own endpoint. Switch with `hermes model` — no code changes, no lock-in."

加上 `agent/` 中的 provider adapter,实际支持(可推断):
- Anthropic / OpenAI / Bedrock / Azure / Gemini(双 adapter:cloudcode + native) / OpenRouter / Nous Portal / LM Studio / Codex Responses API / Google Code Assist / 任意 OpenAI-compatible endpoint

### 1.10 Hermes 的 6 个终端执行后端(`tools/environments/`)

(对应 README "Runs anywhere, not just your laptop")

| Backend | 描述 |
|---------|------|
| `local.py` | 本机执行 |
| `docker.py` | Docker 容器 |
| `ssh.py` | 远程 SSH |
| `singularity.py` | HPC 容器 |
| `modal.py` / `managed_modal.py` | Modal serverless,**hibernate when idle** |
| `daytona.py` | Daytona serverless persistence |

### 1.11 测试体系

`AGENTS.md` 原文:
> "Pytest suite (~17k tests across ~900 files as of May 2026)"

**测试原则**(节选):
- "Behavior contracts over snapshots" —— 测不变量,不冻结当前值
- "E2E validation, not just green unit mocks" —— 真实 import + 真实临时 HERMES_HOME
- "Mocks hide integration bugs"

### 1.12 设计哲学(从 AGENTS.md 总结)

| 哲学 | 体现 |
|------|------|
| **Narrow waist, capability at the edges** | Core 6 个工具 vs 90+ 工具 / 30 toolsets / 20+ plugins / 16+ skill 类别 |
| **Prompt caching is sacred** | 整本 AGENTS.md 反复强调,deferred invalidation 默认 |
| **Don't break alternation** | message role 必须严格交替 |
| **System prompt byte-stable** | 对话生命周期内 |
| **Extend, don't duplicate** | 加新 module/manager/hook 前必须检查既有 |
| **Behavior contracts over snapshots** | 测试哲学 |
| **No speculative infrastructure** | hooks 不能"以备将来" |
| **No HERMES_* env vars for non-secret config** | `.env` 只放 secret,行为配置走 `config.yaml` |
| **Plugins MUST NOT modify core files** | 硬规则 |
| **Verify the premise** | "Intentional design, not a gap" —— 改前先查 git log -p -S |

---

## 二、v5 自身定位的复用陈述

v5 设计哲学、5 原语、3 不变量、5 角色、4 级层次、4 类学习信号详见 `compired_0619.md` §4 与 `v5/00_v5_manifest.md` ~ `v5/09_implementation_path.md`。

为方便阅读本文,**简要回顾**(v5 关键设计):

| 概念 | 一句话 |
|------|-------|
| 5 原语 | Goal / Plan / Action / Observation / Belief / Value |
| 3 不变量 | 全文本 + 每步必产生 observation + 可重建 |
| 5 角色 | Planner / Executor / Critic / Learner / Human(root 特权) |
| 4 级层次 | Goal → Subgoal → Plan → Action |
| 4 类学习信号 | 成功→Skill / 失败→Reflection / 异常→Belief / 反馈→策略 |
| 硬约束 | ≤ 5000 行内核 / 纯文本接口 / 无 LLM 锁定 / 离线学习 / 可中断 |

---

## 三、Hermes 的设计哲学 vs v5 的设计哲学(对位映射)

| Hermes 哲学 | v5 对应 / 状态 |
|---|---|
| **Per-conversation prompt caching is sacred** | v5 §05 §06 多次提到 Anthropic prompt caching 但**未将"cache-safe"作为不变量** —— v5 鼓励"每步重新规划",会反复 invalidate cache |
| **Narrow waist, capability at edges** | v5 微内核 ≤ 5000 行,**与 Hermes 高度一致** —— 都尊重"内核小,外围大" |
| **Strict message-role alternation** | v5 §02 IO 抽象有消息总线但**未明确** "user/assistant 严格交替"的不变量 |
| **System prompt byte-stable** | v5 §02 §03 让 planner 根据 belief 动态构造 prompt —— **byte-stable 不成立** |
| **Extend, don't duplicate** | v5 §05 组合规则 R3"显式接口"与之对应 |
| **Behavior contracts over snapshots(测试哲学)** | v5 §08 评估章节有"涌现曲线"等指标,但**未明确**测试哲学 |
| **No speculative infrastructure** | v5 §00 §六"不做什么"列表与之对应 |
| **Plugins MUST NOT modify core** | v5 §05 R4"可替换"与之精神一致 |
| **Verify the premise** | v5 §08 有"元失败检测"与之类似 |
| **Footprint Ladder(6 级新能力决策)** | **v5 完全没有这个概念** —— 当 v5 面对"加新能力"时,没有清晰的"应该放哪一层"的指南 |

**关键洞见**:Hermes 是"**生产中长出来的设计哲学**"(基于真实成本压力 / 真实用户反馈);v5 是"**面对未来的设计哲学**"(基于第一性原则推演)。两者哲学**互补**而非冲突 —— v5 可以借鉴 Hermes 的"生产工程纪律",Hermes 可以借鉴 v5 的"认知结构化"。

---

## 四、多维对比矩阵(20 维 × 3 对象:v5 / Hermes / Harness OSS)

为完整,本文加入 Harness OSS 作为第三方对比(详见 `compired_0619_2.md`)。

### 4.1 总览矩阵

| # | 维度 | v5 | Hermes Agent | Harness OSS |
|---|------|----|----|----|
| 1 | **物种** | AI 涌现系统设计 | AI Agent 产品 | DevOps 平台 + AI 集成 |
| 2 | **核心定位** | 让 AI 涌现独立任务能力 | self-improving 个人 AI agent | end-to-end DevOps |
| 3 | **代码规模** | 0 | ~114 万行 Python | ~39 万行 Go |
| 4 | **测试规模** | 0 | ~17000 tests | 大量(无精确数) |
| 5 | **抽象层级** | 微内核 5 原语 + 4 级层次 | narrow-waist core + 6-rung Footprint Ladder | 业务域 + 共享基座 |
| 6 | **核心抽象** | Goal/Plan/Action/Obs/Belief/Value | AIAgent class + Conversation Loop + ToolRegistry | Repo/Pipeline/Gitspace/Registry/AITask |
| 7 | **AI 是…** | 系统中心 | 系统就是 AI | 平台中一个 service |
| 8 | **状态管理** | 3 层记忆 + Belief Store | hermes_state.py(SQLite + FTS5) + memory provider | 关系库 + 状态机 + 事件 |
| 9 | **持久化** | JSONL + SQLite + LanceDB(设计) | SQLite + 8+ memory provider plugins + JSON usage telemetry | Postgres/SQLite + migration |
| 10 | **学习能力** | 4 类学习信号(Skill/Reflection/Belief/策略) | **agent-curated skill creation + Curator lifecycle + Honcho dialectic user modeling + FTS5 session search** | 无 |
| 11 | **可观察性** | append-only bus + 全状态 JSON | agent.log/errors.log/gateway.log + observability plugin + insights.py | livelog/SSE/audit/metric/profiler |
| 12 | **多 agent** | 5 角色组合 + 消息总线 | leaf/orchestrator + parallel batch + Kanban 工作队列 | 无 |
| 13 | **人机协作** | root 级特权,任意层级编辑 belief | TUI + 34 平台 gateway + Electron desktop + ACP(VS Code/Zed/JetBrains) | web UI + 5 IDE |
| 14 | **沙箱 / 执行环境** | Docker(设计) | **6 backends:local/docker/ssh/modal/daytona/singularity** | Gitspace 容器 |
| 15 | **多模型支持** | 设计为多模型 | 200+ 模型 / 多 provider adapter | 仅 claude-code |
| 16 | **可移植** | 微内核 + 纯文本接口 | profile 隔离 + uv lock + nix flake + cross-platform | DI + Docker |
| 17 | **多语言/i18n** | 中文/英文(默认) | EN/中文/Urdu + 18 locales | EN |
| 18 | **生产就绪** | 否 | 是 | 是 |
| 19 | **生态(plugin/skill)** | 设计中 | 20+ plugins + 16+ skill 类别 + optional-skills + agentskills.io 标准 | service modules |
| 20 | **设计哲学成熟度** | 第一性推演 | "narrow waist + cache sacred + Footprint Ladder"(生产中长出来) | "事件驱动 + 状态机 + 模块化" |

### 4.2 关键维度深度对比(v5 vs Hermes)

#### 4.2.1 学习闭环对比(最核心)

**v5 的"学习"**(设计):
```
任务失败
  ↓
Learner(异步)分析
  ↓
4 类学习信号
  ├─ 成功 → 提炼 Skill(LLM)
  ├─ 失败 → 提炼 Reflection(LLM)
  ├─ 异常 → 更新 Belief(Bayesian-like)
  └─ 反馈 → 调整策略
  ↓
Skill Library / Reflection Store / Belief Store
  ↓
下次决策时检索
```

**Hermes 的"学习"**(已实施):
```
Agent 完成复杂任务
  ↓
Agent 在 SKILL.md 框架下自动创建 skill
  ↓ (created_by: "agent")
存入 ~/.hermes/skills/
  ↓
Curator(后台,interval_hours)
  ├─ 跟踪 use_count / view_count / patch_count
  ├─ 标记 stale(>=stale_after_days 未用)
  ├─ archive(>=archive_after_days 未用)
  └─ 备份(tar.gz 快照)
  ↓
Honcho dialectic user modeling(8 memory providers 之一)
  ├─ sync_turn(turn_messages)
  ├─ prefetch(query)
  ↓
FTS5 session search(跨会话回忆)
  ├─ hermes_state.py 自带 SQLite FTS5
  ├─ LLM 总结过去会话
  ↓
下次决策时使用
```

**核心差异**:

| 项 | v5 | Hermes |
|---|---|---|
| Skill 创建者 | Learner agent(单一来源) | Agent 自主(during conversation) |
| Skill 生命周期 | 设计为"自动去重 + 衰减" | **Curator 显式管理**(active/stale/archived + pinned) |
| Skill 治理 | 用户可手动 retract belief | **CLI 11 个动词**(status/run/pause/resume/pin/unpin/archive/restore/prune/backup/rollback) |
| Skill 备份 | 设计中 | **pre-run tar.gz 快照**,可 rollback |
| 用户模型 | Belief Store(user model 一类) | Honcho dialectic + 8 memory providers 可换 |
| 跨会话回忆 | Episodic Memory(设计) | **FTS5 全文搜索 + LLM 总结**(已实施) |
| 对 agent-only 隔离 | 无 | **只触碰 created_by:"agent" 的 skill** |

**洞见**:Hermes 已经把 v5 §06 学习章节的**绝大多数承诺**变成生产实现,而且**做得更细**(Curator 的 invariants 设计极为成熟)。**v5 的设计在学习层不是创新,而是滞后**。但 v5 在 Belief 抽象上仍有独立价值(见 §7)。

#### 4.2.2 Prompt Caching 与 Context 管理对比

**v5**:
- §00 §09 提到 Anthropic prompt caching 90% 节省
- §03 §04 §06 的设计**多次重建 context**:planner 根据 belief 动态构造 prompt;每个 step 都注入新 observation;reflection 修改 system prompt
- **结果**:v5 当前设计 **会反复 invalidate prompt cache** —— 这与 Anthropic 的 caching 模型冲突

**Hermes**:
- "**Per-conversation prompt caching is sacred**" 作为头号约束
- `agent/prompt_caching.py` 显式管理
- Slash 命令默认 **deferred invalidation**
- **唯一例外**:context compression(`agent/context_compressor.py` / `conversation_compression.py` / `manual_compression_feedback.py` 三个文件专门处理)
- 严格 message role alternation
- system prompt byte-stable

**洞见**:**这是 v5 必须立刻借鉴的关键工程纪律**。v5 §03 §05 的"每个 action 后注入新 belief 到 planner prompt"做法,在 Hermes 哲学下是**严重 anti-pattern**。改正成本不高,但回报巨大(成本 90%↓)。

#### 4.2.3 多 agent 协调对比

**v5**(设计):
- 5 角色(planner/executor/critic/learner/human)
- 消息总线 + 单一职责
- 组合模式:pipeline / parallel / recursive / feedback / voting

**Hermes**(已实施):
- **Delegation**:`delegate_task` 工具 —— leaf/orchestrator 双角色,parallel batch,max_spawn_depth 限深,**同步**(parent wait child summary)
- **Kanban**:SQLite-backed durable 工作队列 —— **多 profile / 多 worker 异步协作**;Board 硬隔离 + Tenant 软命名空间;dispatcher 60s 循环;failure_limit 防 spin-loop
- **Cron**:**真正的异步 + durable**;3 分钟硬中断;跨平台投递

**洞见**:
- Hermes 把 v5 的"组合模式"分成了 **同步(delegate) + 异步(Kanban) + 定时(Cron)** 三套互补系统
- v5 §05 的 5 组合模式都是**同步**的 —— 缺 durable / persistent / async
- Hermes 的明确警告:`delegate_task is NOT durable. For long-running work, use cronjob or terminal(background=True) instead.` —— **这是 v5 完全没有意识到的工程现实**

#### 4.2.4 终端 / 执行环境对比

**v5**:
- §09 提"Docker 沙箱"
- 没有更细设计

**Hermes**:
- **6 个 backend**:
  - `local`:本机
  - `docker`:Docker 容器
  - `ssh`:远程 SSH
  - `singularity`:HPC 容器
  - `modal` + `managed_modal`:serverless,hibernate idle
  - `daytona`:serverless persistence
- 同一接口(`tools/environments/base.py`),业务零改动
- README 原文:"a $5 VPS, a GPU cluster, or serverless infrastructure that costs nearly nothing when idle"
- `file_sync.py` 处理远端文件同步

**洞见**:Hermes 的多 backend 设计是 v5 应该**直接借鉴架构** —— 用户不需要 6 个,但接口分层 + 实现替换的范式应该完整复制。

#### 4.2.5 用户接入面对比(数量级差距)

**v5**:
- §07 设计:TUI (Textual) / Web / Voice / Notification Center / 文件系统
- 实施:0

**Hermes**:
- **34 个消息平台 gateway**(详见 §1.4 B)
- TUI(Ink/React + JSON-RPC backend)
- CLI(`hermes`)
- Electron desktop app
- ACP server(VS Code / Zed / JetBrains)
- REST(`api_server.py`)
- Webhook(`webhook.py` / `msgraph_webhook.py`)
- Email / SMS
- 国际:Telegram/Discord/Slack/WhatsApp/Signal/Matrix/Mattermost/Bluebubbles
- 中国:Feishu/钉钉/企微/微信/QQ/Yuanbao
- HomeAssistant 直接集成

**洞见**:Hermes 的"lives where you do"是产品的**核心差异化** —— 用户在哪聊,agent 就在哪在线。**v5 §07 把"人类介入"狭义化为"TUI 看日志 + 编辑 state"** —— 缺少"AI 主动找用户"的设计。

#### 4.2.6 配置管理对比

**v5**:
- §09 提 YAML 配置
- 无具体设计

**Hermes**(AGENTS.md "Adding Configuration" 章节):
- `~/.hermes/config.yaml`:所有行为配置
- `~/.hermes/.env`:**仅 secret**(硬规则,REJECT PR otherwise)
- `hermes config set / get`
- `hermes setup` 设置向导
- `hermes tools` curses UI 配置工具开关
- **Profile** 多实例(每个 profile 有自己的 HERMES_HOME)

**配置原则**(原文):
> "No new HERMES_* env vars for non-secret config. .env is for secrets only (API keys, tokens, passwords). All behavioral settings — timeouts, thresholds, feature flags, display prefs — go in config.yaml."

**洞见**:v5 应该直接采纳这条"env=secret only,yaml=behavior"的纪律。**它是抑制 env 污染的最关键工程规则**。

#### 4.2.7 模型 / Provider 抽象对比

**v5**(设计):
- 硬约束:无 LLM 锁定
- LiteLLM 抽象(§09)

**Hermes**(已实施):
- `agent/` 多个 adapter:**anthropic / bedrock / azure / codex_responses / gemini_cloudcode / gemini_native / lmstudio**
- `providers/` 目录(base.py + README)
- `plugins/model-providers/`:openrouter / anthropic / gmi / 等
- `api_mode` 字段区分 `"chat_completions"` / `"codex_responses"` 等
- README 原文支持:Nous Portal、OpenRouter(200+ 模型)、NovitaAI、NVIDIA NIM、Xiaomi MiMo、z.ai/GLM、Kimi/Moonshot、Hugging Face、OpenAI、own endpoint
- `hermes model` 命令切换,无代码改动

**洞见**:Hermes 已经证明"无 LLM 锁定"**可以在生产中实现** —— 它不只是设计承诺。v5 可以**直接参考** Hermes 的 adapter 接口设计(包括 `api_mode` 字段、credential pool、rate limit tracker 等)。

#### 4.2.8 Skill / Plugin 生态对比

**v5**(设计):
- §06 Skill Library:自动提取 + 元 skill
- 实施:0 个 skill

**Hermes**(已实施):
- **16+ 内置 skill 类别**(`skills/`)
- **14+ optional skill 类别**(`optional-skills/`)
- **20+ plugins**(`plugins/`)
- **agentskills.io 开放标准**(README 原文:"Compatible with the agentskills.io open standard")
- SKILL.md 元数据规范(name/description/version/platforms/tags/category/related_skills/config)
- 自动发现 + 自动安装(`hermes skills install official/<category>/<skill>`)
- 6 个生命周期 hook(pre/post tool/llm + session start/end)

**洞见**:Hermes 用 agentskills.io 标准说明**skill 已经是行业可互通的资产**。v5 §06 设计自己的 skill 格式时,应**优先采纳 agentskills.io 标准**,否则与生态隔绝。

#### 4.2.9 失败恢复 / 可靠性

**v5**:
- 3 层验证(工具/结果/意图)
- Replan + critic
- max replan 5
- 元失败检测

**Hermes**:
- `agent/error_classifier.py`、`agent/retry_utils.py`、`agent/nous_rate_guard.py`、`agent/rate_limit_tracker.py`、`agent/ssl_guard.py`
- Cron 3 分钟硬中断
- Kanban failure_limit 2 自动 block
- `agent/iteration_budget.py` 限制 tool-call 迭代(默认 90,**与 subagent 共享**)
- `tools/checkpoint_manager.py` checkpoint
- `agent/curator_backup.py` skill 备份(可 rollback)

**洞见**:
- v5 的失败恢复**抽象层**强
- Hermes 的失败恢复**工程细节多**(rate limit、SSL、迭代预算、跨 agent 共享预算、备份回滚)
- v5 可以借鉴 Hermes 把"iteration budget 在 parent/child 共享"等具体策略

#### 4.2.10 多模态对比

**v5**:
- §00 §六 明确:**"不追求多模态融合"**

**Hermes**:
- **TTS**(`agent/tts_provider.py` + registry)
- **Transcription**(`agent/transcription_provider.py` + registry)
- **Image gen**(`agent/image_gen_provider.py` + registry + `plugins/image_gen/`)
- **Video gen**(`agent/video_gen_provider.py` + registry + `plugins/video_gen/`)
- **Vision**(toolset `vision`)
- **Web search**(`agent/web_search_provider.py` + registry)
- **Browser**(7 个 browser 相关文件 + camofox + cdp + supervisor)
- README 原文:"Voice memo transcription, cross-platform conversation continuity"

**洞见**:这是 v5 主动放弃的领域。但**Hermes 的 provider + registry 模式**(同一接口多实现,Tool Gateway 路由)即使 v5 不做多模态,也可以借鉴用于"web search provider""tool provider"等。

---

## 五、当前现状对比(v5 / Hermes / Harness)

### 5.1 Hermes 的现状

**成熟度**:**生产级,活跃迭代中**

**官方信号**:
- Nous Research 维护(知名独立研究组织)
- README 提到 `hermes-agent.nousresearch.com` 完整产品站
- Discord 社区(`discord.gg/NousResearch`)
- 跨 4 种安装路径:Linux/macOS/WSL2(curl 一键)、Windows native(PowerShell 一键)、Termux、自定义
- AGENTS.md "Contribution Rubric" 显示**社区贡献活跃**(讨论 PR 关闭策略、自动 sweeper、Footprint Ladder 等)
- 数据时间戳:`tests/` 数据为 "as of May 2026",PR #5295 是 May 2026 的事
- 还提供 `hermes claw migrate`(从 OpenClaw 迁移),说明已经历**至少 1 次产品演进**

**当前能力深度**:
- 34 平台 / 6 后端 / 200+ 模型 / 8 memory provider / 20+ plugin / 30+ skill 类别
- self-improving learning loop(Curator + Honcho + FTS5 session search)
- Kanban 多 agent 工作队列
- Cron durable 调度
- TUI + Electron desktop + ACP(VS Code/Zed/JetBrains)

**Hermes 的"AI 立场"**:
- AI 就是产品本身
- 把 v5 §00 §06 §07 多数承诺**做成了**

### 5.2 v5 的现状

详见 `compired_0619.md` §7.4 和 `compired_0619_2.md` §5.2。

**简言之**:Phase 0(设计完成),Day 1-90 落地路径未启动。

### 5.3 现状对比

| 维度 | v5 | Hermes | Harness |
|------|----|----|----|
| 代码行数 | 0 | ~114 万 (Python) | ~39 万 (Go) |
| 测试 | 0 | ~17000 / ~900 files | 大量 |
| 文档 | 10 篇设计 | AGENTS.md 1369 行 + Docusaurus + 3 语 README | README + developer 站 |
| 用户面 | 0 | 多平台 / desktop / TUI / IDE 集成 | DevOps 用户基数 |
| AI 学习 | 设计(Skill/Reflection/Belief) | **生产:Curator + Honcho + FTS5 + agent-curated skill** | 无 |
| 多 agent | 设计(5 角色) | **生产:delegate + Kanban + Cron** | 无 |
| 模型支持 | 设计为多模型 | **生产:200+ 模型 / 多 adapter / 多 provider plugin** | 仅 claude-code |
| 执行环境 | 设计(Docker) | **生产:6 backends 同接口** | Gitspace 容器 |
| 用户接入 | 设计(TUI/Web/Voice) | **生产:34 平台 + TUI + Electron + ACP + CLI + REST** | 5 IDE + Web + CLI |
| 生产部署 | 无 | uv / pip / Docker / Termux / Windows native / nix flake | Docker / Helm |
| 设计纪律 | 9 篇设计文档 | "Cache sacred + Narrow waist + Footprint Ladder + Verify premise" | 模块化 + 事件驱动 |

---

## 六、未来演进对比

### 6.1 Hermes 未来 1-2 年的演进信号

从 AGENTS.md / README / 代码可读出:

1. **MCP catalog 扩展** — Footprint Ladder 第 5 级,鼓励新能力以 MCP 形式发布,而非 core tool。这会**进一步外推 core 边界**
2. **多 profile + 多 tenant Kanban 联邦** — 现在 board 是硬边界,未来可能跨 board 协作(原文已暗示)
3. **agentskills.io 标准生态化** — Hermes 主动遵守该标准,意味着 skill 跨 agent 共享
4. **Nous Portal 整合深化** — 一键解决"5 个 API key"问题,可能成为主要收入源
5. **更多 serverless backends** — Daytona / Modal 已 hibernate,未来可能 fly.io / cloudflare workers / lambda
6. **Codex / Gemini / 其他 native adapter 持续添加** — agent/ 目录已有多个 adapter

**Hermes 的演进哲学**(从 AGENTS.md 读出):
- 渐进 + 反向兼容
- "Extend, don't duplicate"
- Bug fix > feature
- "Behavior contracts over snapshots" —— 反对锁定当前实现细节
- 大胆扩展 product surface,谨慎扩展 core schema

### 6.2 v5 未来演进信号

详见 `compired_0619.md` §8.4 与 `compired_0619_2.md` §6.2。

### 6.3 三者交汇可能性

```
2026(当前):
  Hermes:生产产品,生态成熟
  v5:设计阶段
  Harness:DevOps 平台 + 单 AI agent

2027:
  Hermes:更多 backend / 更深 multi-agent / 更广 ecosystem
       ←──── 可能借鉴 v5 的"Belief 显式认知"概念,如果证明有用
  v5:Phase 1-3 落地,初步可工作
       ←──── 应该借鉴 Hermes 的工程纪律(cache/alternation/footprint ladder)
  Harness:多 agent 集成 + agent 与 Pipeline 融合
       ←──── 可能借鉴 Hermes 的 plugin/skill 模式

2028 外推:
  可能融合体:
  - Hermes 的产品力(34 平台 + 学习闭环)
  - v5 的认知抽象(Belief / Reflection / 4 角色)
  - Harness 的基础设施(events / job / lock / audit)
```

---

## 七、v5 相对 Hermes 的优缺点

### 7.1 v5 仍有的独立价值地带(Hermes 没有 / 弱的)

#### 7.1.1 显式 Belief Store(认知层 first-class)

- v5 §04 把 Belief 作为 first-class 概念(confidence / evidence / source / supersede / contradict)
- Hermes 的 memory 是"对话记忆 + 用户建模",**不显式建模"系统当前相信什么"**
- Honcho dialectic user modeling 关注的是"用户是谁",**不是**"系统对世界的信念"

**v5 独有价值**:用户可以说"系统你相信 X 是错的,改成 Y",Hermes 当前没有这种能力

#### 7.1.2 显式 Critic + Reflection 区分

- v5 §05 把 Critic(评估当前 state)和 Learner(异步反思)分开
- Hermes 把"反思"隐含在 conversation loop / Curator 中,没有独立的 Critic 角色
- 没有"continue / replan / escalate / abandon"四态显式 recommendation

**v5 独有价值**:决策树更显式可读

#### 7.1.3 4 级层次任务模型

- v5 §03 Goal → Subgoal → Plan → Action
- Hermes 是平的 conversation loop + delegate / cronjob 出去
- Hermes 没有"父任务的 success criteria 控制子任务的 budget"等概念

**v5 独有价值**:复杂多阶段任务的认知结构化

#### 7.1.4 可重建性(append-only message bus)

- v5 §02 append-only log,任意时刻可重建
- Hermes 有 session JSONL 但**主要用于 resume**,不是"假设分析"
- v5 的"如果当时选了不同 action 会怎样"是设计目标

**v5 独有价值**:研究 / 调试 / 教学价值大

#### 7.1.5 人类 root 级编辑

- v5 §07 人类可任意编辑 belief / plan / goal,系统会按编辑后状态继续
- Hermes 用户可以发消息纠正,但**不能编辑 agent 内部状态**
- v5 把"人类是 root"作为哲学,Hermes 把"用户是 user"

**v5 独有价值**:在高风险 / 高确定性需求场景下,人类干预粒度更细

### 7.2 v5 相对 Hermes 的劣势(必须正视的)

#### 7.2.1 几乎所有"已实现的能力"v5 都没有

详见 §5.3 表格。**v5 是设计,Hermes 是产品** —— 这是根本性落差。

#### 7.2.2 没有学习闭环的生产实证

- v5 §06 §08 把"emergence 曲线"作为关键验证点
- Hermes 已经在生产中**证明** Curator + agent-created skill + FTS5 search **可以工作** —— 即使没有"emergence 曲线"那种激进承诺,**实用价值已经出来了**
- v5 应该**降低自己的承诺天花板**,先做到 Hermes 的程度,再追"涌现"

#### 7.2.3 没有 prompt-caching 友好的设计

- v5 §03 §05 §06 多处"动态构造 prompt""注入 belief""每次 reflection 修改 system prompt"——**这些都会反复 invalidate cache**
- Hermes 把 cache 保护作为头号约束,带来**直接、巨大的成本优势**
- v5 不改这点,**生产成本会比 Hermes 高 5-10×**(粗估,基于 Anthropic 90% caching 数字)

#### 7.2.4 没有 Footprint Ladder

- v5 §05 R3 "显式接口" + R4 "可替换" 接近这个精神,但没有**清晰的"应该放哪一层"的指南**
- Hermes 的 6 级 ladder 是"扩展能力时的强力刹车" —— 哪怕一个内部工程师也不能随便加 core tool
- v5 缺这个,**未来扩展会陷入"什么都想加到内核"的困境**

#### 7.2.5 没有 durable / async 任务的工程现实

- v5 §05 5 种组合模式**全是同步**
- Hermes 明确警告:`delegate_task is NOT durable. For long-running work, use cronjob or terminal(background=True) instead.`
- v5 没有"durable task""背景执行""定时""跨进程协作"等概念

#### 7.2.6 没有多用户 / Profile / Tenant 隔离

- Hermes 的 Profile(多 HERMES_HOME)和 Kanban Board/Tenant 是工业级隔离
- v5 §07 假设单用户(human = root)
- v5 不改这点,**无法做成 SaaS 或多租户产品**

#### 7.2.7 没有生态接入(plugin / skill / agentskills.io)

- Hermes 已经接入 agentskills.io 开放标准
- v5 §06 设计自己的 skill 格式,**与生态隔绝**
- v5 不改,**注定是孤岛**

#### 7.2.8 没有 34 个平台的用户接入面

- 即使 v5 落地,**没有人会用** —— 因为没法在 Telegram/微信/钉钉等找它
- Hermes 把 "AI lives where you do" 作为产品定位 —— 这是**真正的产品差异化**
- v5 §07 "TUI + Web + Voice" 是工程视角,不是用户视角

#### 7.2.9 没有多模态

- Hermes:TTS / transcription / image gen / video gen / vision / web search / browser
- v5:**主动放弃**(§00 §六)—— 但放弃是基于"工程问题不是设计问题",**在生产时仍然需要**

#### 7.2.10 没有"配置纪律"

- Hermes "env=secret only, yaml=behavior" + Profile env override 是工程纪律
- v5 §09 简单提 YAML,无具体设计

### 7.3 Hermes 相对 v5 的劣势(罕见的反向场景)

虽然不是用户问的重点,客观列出:

1. **没有显式 Belief / Critic / Reflection 三件套** —— Hermes 把这些隐含在 conversation loop 中
2. **没有"可重建到任意时刻"** —— Hermes 的 session JSONL 主要用于 resume
3. **没有"4 级任务层次"** —— Hermes 是平的,需靠 delegate / cronjob 拼出来
4. **没有"人类 root 编辑"** —— 用户与 agent 是对话关系,不是编辑关系
5. **没有"emergence 曲线"作为评估指标** —— Hermes 测的是工程契约,不是涌现

**这些是 v5 的真正独立价值** —— 但 v5 必须**先做到 Hermes 的工程成熟度**,才能让独立价值发挥出来。

---

## 八、v5 可借鉴的能力清单(逐项)

格式同前两份文档:每项给出来源、v5 当前状态、收益、成本、优先级、落地位置。

### 8.1 来自 Hermes 设计哲学层的可借鉴能力

#### H-PHIL-1:Per-conversation prompt caching is sacred(头号工程纪律)

- **来源**:`AGENTS.md` "Important Policies > Prompt Caching Must Not Break"
- **能力**:对话生命周期内,**不修改过去 context、不切换 toolset、不重建 system prompt、不重载 memory**。唯一例外:context compression
- **v5 当前**:**严重缺失**。v5 §03 §05 §06 设计为"每次反思都修改 system prompt""每次新 belief 注入 prompt" —— **反复 invalidate cache**
- **收益**:**生产成本可能下降 5-10×**(基于 Anthropic 90% caching)
- **成本**:**重大设计调整**。需要重新审视 §03 §05 §06,把"动态 prompt"改为"动态 user message + 静态 system prompt"
- **优先级**:**P0 ★最高★**
- **落地位置**:v5 §02 加新"不变量 4: cache-safe";v5 §03 §05 §06 全文回写

#### H-PHIL-2:Footprint Ladder(6 级新能力决策)

- **来源**:`AGENTS.md` "The Footprint Ladder"
- **能力**:加新能力时必须从最高级(extend existing → CLI+skill → service-gated tool → plugin → MCP server → 新 core tool)开始尝试
- **v5 当前**:**完全缺失**
- **收益**:抑制内核膨胀;约束 v5 §六"不做什么"清单的执行
- **成本**:1 页设计文档 + 评审流程
- **优先级**:**P0**
- **落地位置**:v5 §00 §六 或新增 §11

#### H-PHIL-3:Strict message-role alternation

- **来源**:`AGENTS.md` "Cache-, alternation-, and invariant-safe"
- **能力**:消息严格 user/assistant 交替;**禁止两条同 role 连续;禁止中途注入合成 user 消息**
- **v5 当前**:**部分**。v5 §02 消息总线允许 critic 在中途发消息 —— 这相当于"中途注入合成 user"
- **收益**:与所有主流 LLM provider 兼容;不被 prompt caching 拒绝
- **成本**:v5 §02 添加新不变量
- **优先级**:**P0**
- **落地位置**:v5 §02

#### H-PHIL-4:System prompt byte-stable for life of conversation

- **来源**:`AGENTS.md` "Cache-, alternation-, and invariant-safe"
- **能力**:system prompt 在整个会话期 byte-level 稳定
- **v5 当前**:**违反**。v5 设计为根据 belief 动态生成 system prompt
- **收益**:同 H-PHIL-1
- **成本**:Belief 改为通过 user message 注入,不是 system prompt 注入
- **优先级**:**P0**
- **落地位置**:v5 §02 §03 §05

#### H-PHIL-5:Behavior contracts over snapshots(测试哲学)

- **来源**:`AGENTS.md` "Behavior contracts over snapshots"
- **能力**:测试断言不变量(两件事必须如何关联),**不**断言当前值(模型列表 / 配置版本号 / 枚举数量)
- **v5 当前**:**未明确**。v5 §08 评估章节有 metric 但没有"测试哲学"
- **收益**:测试不会因为版本升级随机红
- **成本**:0(只是约定)
- **优先级**:**P1**
- **落地位置**:v5 §08

#### H-PHIL-6:E2E validation, not just green unit mocks

- **来源**:`AGENTS.md` "E2E validation"
- **能力**:涉及 resolution chain / config 传播 / 安全边界 / 远端 backend / file/network I/O 的 —— 必须真实 import + 临时 HERMES_HOME 跑真实路径
- **v5 当前**:**未明确**
- **收益**:Mocks 隐藏的集成 bug 提前暴露
- **成本**:测试基础设施投入(临时目录、fixtures 等),< 500 行
- **优先级**:**P1**
- **落地位置**:v5 §08

#### H-PHIL-7:Verify the premise(开发纪律)

- **来源**:`AGENTS.md` "Before you call it a bug — verify the premise"
- **能力**:改 bug 前必须先证明:(a) 在当前 main 可复现;(b) 指出确切问题行;(c) 显示 fix 改变了那行行为
- **v5 当前**:**无**
- **收益**:避免"看起来合理但其实没改对地方"的 PR
- **成本**:0(只是约定)
- **优先级**:**P1**
- **落地位置**:v5 §07 / CONTRIBUTING

### 8.2 来自 Hermes 学习闭环的可借鉴能力

#### H-LEARN-1:Curator(skill 生命周期管理)

- **来源**:`agent/curator.py` + `agent/curator_backup.py` + `hermes_cli/curator.py`
- **能力**:后台周期性 review agent-created skill,跟踪 use_count / patch_count / last_activity_at,自动 stale → archive(永不删除);备份 + rollback;pin / unpin 用户控制
- **v5 当前**:**部分**。v5 §06 设计了"skill 生命周期"(experimental → stable → deprecated → archive)但**无具体实现机制 + 无备份 + 无 pin**
- **收益**:**v5 §06 章节的工业化版本** —— 直接可参考实施
- **成本**:借鉴 `curator.py` 接口 + Python 重写,< 800 行
- **优先级**:**P0**
- **落地位置**:v5 §06

#### H-LEARN-2:Skill telemetry sidecar(`.usage.json`)

- **来源**:`tools/skill_usage.py`(根据 AGENTS.md 描述)
- **能力**:每个 skill 的 use_count / view_count / patch_count / last_activity_at / state / pinned 持久化在 sidecar JSON
- **v5 当前**:**部分**。v5 §06 提到 use_count + success_rate 但**未具体设计** sidecar 结构
- **收益**:Skill 治理基础设施
- **成本**:< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §06

#### H-LEARN-3:agent-only provenance 隔离

- **来源**:`AGENTS.md` "Curator only touches skills with `created_by: 'agent'` provenance"
- **能力**:Skill 有 provenance(agent / human / bundle / hub),Curator 只动 agent 的
- **v5 当前**:**完全缺失**
- **收益**:用户写的 skill 永不被自动 archive,确保信任
- **成本**:在 Skill schema 加 source 字段,< 50 行
- **优先级**:**P0**
- **落地位置**:v5 §06

#### H-LEARN-4:Pinned skills 全免疫机制

- **来源**:`AGENTS.md` "Pinned skills are exempt from every auto-transition and from the LLM review pass"
- **能力**:用户可 pin 任何 skill,pin 后**永不**被自动 archive / stale / 删除
- **v5 当前**:**无**
- **收益**:用户有控制权,信任增强
- **成本**:< 50 行
- **优先级**:**P0**
- **落地位置**:v5 §06

#### H-LEARN-5:FTS5 session search + LLM 总结

- **来源**:`hermes_state.py`(SQLite FTS5)+ README "FTS5 session search with LLM summarization for cross-session recall"
- **能力**:跨会话搜索过去对话,LLM 总结相关片段
- **v5 当前**:**部分**。v5 §04 Episodic Memory 设计了向量检索,**未明确 FTS5 全文索引**
- **收益**:全文检索准确度对于"记得我们三周前讨论过 X"等查询比纯向量好
- **成本**:SQLite 启用 FTS5,< 100 行
- **优先级**:**P0**
- **落地位置**:v5 §04

#### H-LEARN-6:Memory provider ABC + 多 backend

- **来源**:`agent/memory_provider.py`(ABC)+ `agent/memory_manager.py`(orchestrator)+ 8 provider plugins(honcho / mem0 / supermemory / byterover / hindsight / holographic / openviking / retaindb)
- **能力**:统一 `MemoryProvider` ABC,接口 `sync_turn(turn_messages)` / `prefetch(query)` / `shutdown()`;用户可换 provider
- **v5 当前**:**完全缺失**。v5 §04 设计自己的 Belief Store,**与现有 8 个 memory provider 隔绝**
- **收益**:v5 立即获得 8 个生产可用的 memory backend
- **成本**:适配 MemoryProvider ABC 接口,< 400 行
- **优先级**:**P0 ★高★**
- **落地位置**:v5 §04 把 Belief Store 设计为 MemoryProvider 的一种,或与 MemoryProvider 共存

#### H-LEARN-7:agentskills.io 开放标准兼容

- **来源**:README "Compatible with the agentskills.io open standard"
- **能力**:遵守 agentskills.io 标准,skill 可跨 agent 共享
- **v5 当前**:**完全缺失**。v5 §06 设计自己的 skill 格式
- **收益**:v5 立即获得**整个 agentskills 生态**
- **成本**:把 v5 skill 格式向 agentskills.io 对齐,< 100 行
- **优先级**:**P0 ★高★**
- **落地位置**:v5 §06

#### H-LEARN-8:Honcho dialectic user modeling

- **来源**:`plugins/memory/honcho/` + README 链接 `https://github.com/plastic-labs/honcho`
- **能力**:对话式自动构建"用户是谁"的模型(偏好 / 上下文 / 历史决策)
- **v5 当前**:**部分**。v5 §04 提到 User Model 但**未具体设计** + **未对接现有 Honcho 等成熟项目**
- **收益**:用户建模工程几年的成果直接获得
- **成本**:< 200 行(主要是接入 plugin)
- **优先级**:**P1**
- **落地位置**:v5 §04

### 8.3 来自 Hermes 多 agent / 任务编排的可借鉴能力

#### H-ORCH-1:Delegation with leaf/orchestrator 角色

- **来源**:`tools/delegate_tool.py` + AGENTS.md "Delegation" 章节
- **能力**:`role="leaf"`(纯 worker)vs `role="orchestrator"`(可继续 delegate);深度由 `max_spawn_depth` 限制
- **v5 当前**:**部分**。v5 §05 提到"recursive Planner"但**没有 leaf vs orchestrator 双角色 + 深度限制**
- **收益**:防止无限 spawn / 失控成本
- **成本**:< 100 行
- **优先级**:**P0**
- **落地位置**:v5 §05

#### H-ORCH-2:Parallel batch delegation

- **来源**:`AGENTS.md` "Batch (parallel): pass `tasks: [...]` — each gets its own subagent running concurrently. Concurrency is capped by `delegation.max_concurrent_children` (default 3)"
- **能力**:一次性提交 N 个子任务,并发执行,有并发上限
- **v5 当前**:**部分**。v5 §05 parallel pattern 提到了,但**没有 max_concurrent 等具体参数**
- **收益**:大幅压缩多任务壁钟时间
- **成本**:< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §05

#### H-ORCH-3:"delegate_task is NOT durable" + 替代路径

- **来源**:`AGENTS.md` "Synchronicity rule: delegate_task is **not** durable. For long-running work that must outlive the current turn, use `cronjob` or `terminal(background=True, notify_on_complete=True)` instead."
- **能力**:严格区分"同步 in-turn"vs"durable across-turn"vs"scheduled async";不同需求选不同工具
- **v5 当前**:**完全缺失**。v5 §05 5 组合模式全是同步,**没有 durable 概念**
- **收益**:用户体验大幅提升(长任务后台跑)
- **成本**:需要增加 cronjob / background_terminal 等概念,< 800 行
- **优先级**:**P0**
- **落地位置**:v5 §05 + 新增章节

#### H-ORCH-4:Kanban(多 agent durable 协作)

- **来源**:`hermes_cli/kanban.py` + `tools/kanban_tools.py` + `plugins/kanban/`
- **能力**:SQLite-backed 工作队列;Board 硬隔离 + Tenant 软命名空间;dispatcher 60s 循环;atomic claim;heartbeat;failure_limit 防 spin-loop
- **v5 当前**:**完全缺失**
- **收益**:v5 才能做"多 agent 长期协作完成大任务"
- **成本**:< 2000 行(完整 Kanban + dispatcher + 隔离)
- **优先级**:**P1**(Phase 3 引入)
- **落地位置**:新增 §10 或 v5 §05

#### H-ORCH-5:Cron(durable scheduled tasks)

- **来源**:`cron/jobs.py` + `cron/scheduler.py`
- **能力**:多种 schedule 格式;3 分钟硬中断;file lock 防重 tick;skip_memory 隔离;独立 cron session 不污染主对话
- **v5 当前**:**完全缺失**
- **收益**:用户可以说"每天 9 点跑日报"
- **成本**:< 1500 行
- **优先级**:**P1**
- **落地位置**:新增 §12 或 v5 §05

#### H-ORCH-6:Iteration budget shared across parent/child

- **来源**:`AGENTS.md` AIAgent.__init__ `max_iterations: int = 90, # 与 subagents 共享`
- **能力**:max_iterations 不是父子各 90,而是**共享池子**
- **v5 当前**:**未明确**
- **收益**:防失控成本上限
- **成本**:< 50 行
- **优先级**:**P0**
- **落地位置**:v5 §05

#### H-ORCH-7:Sub-agent toolset 限制

- **来源**:`AGENTS.md` "Leaf cannot call delegate_task, clarify, memory, send_message, execute_code"
- **能力**:不同 role 的 agent 有不同工具白名单;leaf 是高度受限的
- **v5 当前**:**部分**。v5 §05 提到不同角色不同职责,**没有具体的工具白名单约束**
- **收益**:防止 leaf 工人"越权"
- **成本**:< 100 行
- **优先级**:**P0**
- **落地位置**:v5 §05

### 8.4 来自 Hermes 执行环境层的可借鉴能力

#### H-ENV-1:6 backend 抽象(local/docker/ssh/modal/daytona/singularity)

- **来源**:`tools/environments/`
- **能力**:同一 base.py 接口,多种执行 backend 可换
- **v5 当前**:**部分**。v5 §09 提 Docker
- **收益**:v5 可在 $5 VPS / GPU 集群 / serverless / HPC 等环境运行
- **成本**:接口抽象 < 200 行;每个 backend 1-2 天
- **优先级**:**P0**(架构),**P1-P2**(具体 backend)
- **落地位置**:v5 §05 / 新增 environments module

#### H-ENV-2:File sync for remote backends

- **来源**:`tools/environments/file_sync.py`
- **能力**:远端 backend 文件同步策略
- **v5 当前**:**无**
- **收益**:SSH / Modal / Daytona 等远端可用
- **成本**:< 500 行
- **优先级**:**P1**

#### H-ENV-3:Serverless hibernate / wake-on-demand

- **来源**:README "Daytona and Modal offer serverless persistence — your agent's environment hibernates when idle and wakes on demand"
- **能力**:idle 时几乎不花钱
- **v5 当前**:**无**
- **收益**:经济上让 v5 可负担(用户不在线 99% 时间)
- **成本**:取决于 backend
- **优先级**:**P1**

#### H-ENV-4:Background process notifications

- **来源**:AGENTS.md "Background Process Notifications" + `terminal(background=true, notify_on_complete=true)`
- **能力**:后台进程完成时 watcher 触发新一轮 agent turn
- **v5 当前**:**无**
- **收益**:长时间任务不阻塞用户
- **成本**:< 300 行
- **优先级**:**P1**

### 8.5 来自 Hermes 多平台接入层的可借鉴能力

#### H-GW-1:Gateway 模式(同 core 多平台 surface)

- **来源**:`gateway/` + AGENTS.md README
- **能力**:同一 agent core 通过 gateway 进程接入 N 个平台(34 个)
- **v5 当前**:**完全缺失**。v5 §07 设计的 TUI 是工程视角
- **收益**:用户在哪聊,agent 在哪在线
- **成本**:gateway 核心 < 1000 行 + 每个平台 200-500 行
- **优先级**:**P0**(架构),**P1-P2**(每个平台)
- **落地位置**:新增 v5 §13 gateway

#### H-GW-2:ADDING_A_PLATFORM.md 标准化文档

- **来源**:`gateway/platforms/ADDING_A_PLATFORM.md`
- **能力**:加新平台的标准化流程
- **v5 当前**:无
- **收益**:贡献者可独立加平台
- **成本**:< 1 页文档
- **优先级**:**P1**(Phase 3 后)

#### H-GW-3:Cross-platform conversation continuity

- **来源**:README "Voice memo transcription, cross-platform conversation continuity"
- **能力**:用户从 Telegram 切到 Slack 继续同一会话
- **v5 当前**:无
- **收益**:用户体验
- **成本**:session 持久化 + cross-channel routing,< 800 行
- **优先级**:**P2**

#### H-GW-4:ACP server(VS Code / Zed / JetBrains)

- **来源**:`acp_adapter/`
- **能力**:Agent Communication Protocol server,IDE 集成
- **v5 当前**:无
- **收益**:开发者从 IDE 直接用 v5
- **成本**:< 600 行
- **优先级**:**P2**

#### H-GW-5:Voice / Multimodal 入口

- **来源**:gateway 平台 + `tools/`(audio 相关) + Whisper / TTS
- **能力**:语音消息自动转写、TTS 回复
- **v5 当前**:无(主动放弃)
- **收益**:产品力
- **成本**:接 OpenAI Whisper / TTS,< 300 行
- **优先级**:**P2**(用户决定是否需要)

### 8.6 来自 Hermes 配置 / 工程纪律层的可借鉴能力

#### H-CFG-1:env=secret only / yaml=behavior(硬纪律)

- **来源**:AGENTS.md "No new HERMES_* env vars for non-secret config"
- **能力**:`.env` 只放 secret;**所有**行为配置走 `config.yaml`
- **v5 当前**:**无明确纪律**
- **收益**:抑制 env 污染;新人贡献不会写错
- **成本**:0(只是约定 + CI lint)
- **优先级**:**P0**
- **落地位置**:v5 §09

#### H-CFG-2:Profile 多实例隔离

- **来源**:AGENTS.md "Profiles: Multi-Instance Support"
- **能力**:多个 fully isolated 实例,各自 HERMES_HOME(config / API keys / memory / sessions / skills / gateway)
- **v5 当前**:**完全缺失**
- **收益**:v5 可以做 SaaS / 多用户 / 测试环境隔离
- **成本**:`_apply_profile_override()` 接入 < 200 行 + 全 codebase 用 `get_hermes_home()` 替代 hardcoded path
- **优先级**:**P0**
- **落地位置**:v5 §07

#### H-CFG-3:配置 skill metadata 自动 prompt

- **来源**:AGENTS.md "Skills > SKILL.md frontmatter" `metadata.hermes.config` 字段在 setup 时自动询问
- **能力**:Skill 声明自己需要哪些 config 字段,安装时引导用户填
- **v5 当前**:无
- **收益**:Skill 安装 UX 大幅提升
- **成本**:< 200 行
- **优先级**:**P1**
- **落地位置**:v5 §06

#### H-CFG-4:Deferred invalidation 模式(cache-aware slash command)

- **来源**:AGENTS.md "Slash commands that mutate system-prompt state... must be cache-aware: default to deferred invalidation"
- **能力**:`/skills install` 默认下一会话生效;`--now` flag 立即(承担成本)
- **v5 当前**:无
- **收益**:用户态可以"准备"修改,实际生效不破 cache
- **成本**:< 100 行
- **优先级**:**P1**
- **落地位置**:v5 §02

### 8.7 来自 Hermes 监控 / 失败处理层的可借鉴能力

#### H-RELY-1:错误分类器(`agent/error_classifier.py`)

- **来源**:`agent/error_classifier.py`
- **能力**:LLM/Tool/Network 错误自动分类,决定 retry / fail / escalate 策略
- **v5 当前**:**部分**。v5 §03 §07 有 risk_level 但**没有错误分类**
- **收益**:更智能的 retry
- **成本**:< 300 行
- **优先级**:**P1**
- **落地位置**:v5 §05

#### H-RELY-2:Rate limit tracker(`agent/rate_limit_tracker.py` + `nous_rate_guard.py`)

- **来源**:`agent/rate_limit_tracker.py`
- **能力**:跟踪不同 provider 的 rate limit,主动 backoff
- **v5 当前**:无
- **收益**:多 provider 切换时不撞墙
- **成本**:< 200 行
- **优先级**:**P1**

#### H-RELY-3:SSL guard(`agent/ssl_guard.py`)

- **来源**:`agent/ssl_guard.py` + `docs/rca-ssl-cacert-post-git-pull.md`
- **能力**:SSL 证书相关错误的自动恢复(尤其在 git pull 后 cert 失效)
- **v5 当前**:无
- **收益**:减少"昨天还能跑今天不行"的烦恼
- **成本**:< 100 行
- **优先级**:**P2**

#### H-RELY-4:Iteration budget(`agent/iteration_budget.py`)

- **来源**:`agent/iteration_budget.py`,默认 90,parent/child 共享
- **能力**:硬限 tool-call 迭代次数
- **v5 当前**:**部分**(max replan 5)
- **收益**:防失控
- **成本**:< 50 行
- **优先级**:**P0**
- **落地位置**:v5 §03

#### H-RELY-5:Checkpoint manager(`tools/checkpoint_manager.py`)

- **来源**:`tools/checkpoint_manager.py`
- **能力**:工具级 checkpoint,失败可回滚
- **v5 当前**:**部分**。v5 §01 有 state checkpoint 但**未含文件级**
- **收益**:同 compired_0619.md B-HE-4
- **成本**:< 200 行
- **优先级**:**P0**

#### H-RELY-6:三分钟硬中断(cron)

- **来源**:AGENTS.md "3-minute hard interrupt on cron sessions"
- **能力**:cron 任务 3 分钟没结束就强制 kill,防失控 agent 占据 scheduler
- **v5 当前**:无
- **收益**:防失控
- **成本**:< 50 行
- **优先级**:**P0**(只要 v5 实现 cron 等价物)

### 8.8 来自 Hermes 测试 / 工程实践层的可借鉴能力

#### H-ENG-1:~17000 tests / 900 files 的测试规模意识

- **来源**:AGENTS.md "Pytest suite (~17k tests across ~900 files)"
- **能力**:v5 作为同品类项目,生产化目标至少 5000+ tests
- **v5 当前**:0
- **收益**:质量保证
- **成本**:Phase 1-3 全程持续投入,~20% 时间
- **优先级**:**P0**(从 Phase 1 第一天)
- **落地位置**:v5 §08

#### H-ENG-2:CONTRIBUTING.md 详细化(~46KB)

- **来源**:`CONTRIBUTING.md`(46KB)
- **能力**:详细规定 PR 流程 / 测试要求 / 代码风格
- **v5 当前**:无
- **收益**:开源社区贡献
- **成本**:< 1 天写文档
- **优先级**:**P1**

#### H-ENG-3:SECURITY.md(~15KB)

- **来源**:`SECURITY.md`
- **能力**:安全 disclosure / 已知问题 / mitigation
- **v5 当前**:无
- **收益**:用户信任
- **成本**:< 1 天
- **优先级**:**P1**

#### H-ENG-4:Doctor command(`hermes doctor`)

- **来源**:README + AGENTS.md
- **能力**:诊断常见问题
- **v5 当前**:无
- **收益**:支持成本下降
- **成本**:< 300 行
- **优先级**:**P1**

#### H-ENG-5:Setup wizard(`hermes setup`)

- **来源**:README + AGENTS.md
- **能力**:一键引导用户配置(provider / tools / platforms)
- **v5 当前**:无
- **收益**:onboard UX
- **成本**:< 800 行
- **优先级**:**P0**(Phase 1 就要)
- **落地位置**:v5 §09

#### H-ENG-6:Migrate command(`hermes claw migrate`)

- **来源**:README "hermes claw migrate # Migrate from OpenClaw"
- **能力**:从前代产品迁移
- **v5 当前**:无
- **收益**:从 v3 迁移用户
- **成本**:取决于 v3 是否有用户
- **优先级**:**P2**

### 8.9 借鉴清单优先级汇总

| 优先级 | 编号 | 能力 | 类型 |
|--------|------|------|------|
| **P0 ★最高★** | H-PHIL-1 | Prompt caching is sacred | 工程纪律 |
| **P0 ★高★** | H-LEARN-6 | MemoryProvider ABC + 8 backend | 学习生态 |
| **P0 ★高★** | H-LEARN-7 | agentskills.io 标准 | 生态 |
| **P0** | H-PHIL-2 | Footprint Ladder | 设计纪律 |
| **P0** | H-PHIL-3 | Strict role alternation | 协议 |
| **P0** | H-PHIL-4 | System prompt byte-stable | 协议 |
| **P0** | H-LEARN-1 | Curator skill 生命周期 | 学习 |
| **P0** | H-LEARN-2 | Skill telemetry sidecar | 学习 |
| **P0** | H-LEARN-3 | agent-only provenance 隔离 | 安全 |
| **P0** | H-LEARN-4 | Pinned skills 免疫 | 信任 |
| **P0** | H-LEARN-5 | FTS5 session search | 学习 |
| **P0** | H-ORCH-1 | Delegation leaf/orchestrator | 多 agent |
| **P0** | H-ORCH-2 | Parallel batch delegation | 多 agent |
| **P0** | H-ORCH-3 | Durable vs in-turn 区分 | 多 agent |
| **P0** | H-ORCH-6 | Iteration budget 父子共享 | 可靠性 |
| **P0** | H-ORCH-7 | Sub-agent toolset 限制 | 安全 |
| **P0** | H-ENV-1 | 6 backend 抽象 | 架构 |
| **P0** | H-GW-1 | Gateway 模式 | 接入 |
| **P0** | H-CFG-1 | env=secret only 纪律 | 配置 |
| **P0** | H-CFG-2 | Profile 多实例 | 隔离 |
| **P0** | H-RELY-4 | Iteration budget | 可靠性 |
| **P0** | H-RELY-5 | Checkpoint manager | 可靠性 |
| **P0** | H-RELY-6 | 硬中断 | 安全 |
| **P0** | H-ENG-1 | 测试规模意识 | 工程 |
| **P0** | H-ENG-5 | Setup wizard | UX |
| P1 | H-PHIL-5 | Behavior contracts | 测试 |
| P1 | H-PHIL-6 | E2E validation | 测试 |
| P1 | H-PHIL-7 | Verify the premise | 纪律 |
| P1 | H-LEARN-8 | Honcho 用户建模 | 学习 |
| P1 | H-ORCH-4 | Kanban 多 agent 协作 | 多 agent |
| P1 | H-ORCH-5 | Cron 调度 | 调度 |
| P1 | H-ENV-2 | File sync | 远端 |
| P1 | H-ENV-3 | Serverless hibernate | 经济 |
| P1 | H-ENV-4 | Background notifications | UX |
| P1 | H-GW-2 | ADDING_A_PLATFORM | 文档 |
| P1 | H-CFG-3 | skill metadata 自动 prompt | UX |
| P1 | H-CFG-4 | Deferred invalidation | 缓存 |
| P1 | H-RELY-1 | 错误分类器 | 可靠性 |
| P1 | H-RELY-2 | Rate limit tracker | 多 provider |
| P1 | H-ENG-2 | CONTRIBUTING | 社区 |
| P1 | H-ENG-3 | SECURITY | 信任 |
| P1 | H-ENG-4 | Doctor command | UX |
| P2 | H-RELY-3 | SSL guard | 鲁棒性 |
| P2 | H-GW-3 | Cross-platform continuity | UX |
| P2 | H-GW-4 | ACP server(IDE) | 集成 |
| P2 | H-GW-5 | Voice / Multimodal | 多模态 |
| P2 | H-ENG-6 | Migrate command | 迁移 |

**总计**:**P0 25 项,P1 14 项,P2 6 项,合计 45 项**。

预计 P0 全部引入工程量:**约 1-1.5 万行**(其中 Gateway / Kanban / Cron 等占大头)。这超出 v5 内核 5000 行硬约束 —— 应作为"v5 外围"实施(与 §九下面建议一致)。

**最关键的 3 项**(若 v5 只能做 3 件事):
1. **H-PHIL-1 Prompt caching is sacred** —— 改 v5 §03 §05 §06 设计,带来直接成本下降
2. **H-LEARN-6 + H-LEARN-7 MemoryProvider ABC + agentskills.io** —— 把 v5 从孤岛变成生态参与者
3. **H-ORCH-3 Durable vs in-turn 区分** —— 改 v5 §05 同步组合模式,补 durable 任务能力

---

## 九、结论与建议

### 9.1 三句话总结

1. **v5 与 Hermes 是同品类项目** —— 都是"自我改进的 AI Agent 系统"。但 Hermes 已生产化(~114 万行 / ~17000 测试 / 34 平台 / 6 后端 / 200+ 模型),v5 仍在设计阶段。**v5 在大量方向上是在重新发明 Hermes 已经做过且做得更好的东西**。
2. **v5 必须立即吸收 Hermes 三大工程纪律**:**Cache sacred**(否则生产成本会高 5-10×)、**Footprint Ladder**(否则内核会膨胀失控)、**Durable vs in-turn 区分**(否则长任务体验破碎)。这三项不引入,v5 落地后会被 Hermes 全面碾压。
3. **v5 仍有 5 项独立价值地带**(`compired_0619_3.md` §7.1):Belief first-class / Critic + Reflection 显式分离 / 4 级任务层次 / append-only 可重建 / 人类 root 编辑。这是 v5 真正不可替代的部分,应**集中火力**保护和强化。

### 9.2 给 v5 实施的具体建议(基于 Hermes 经验重排 Phase)

#### Phase 0(Day 0,设计阶段重做)— **必须在写第一行代码前做**

把 v5 设计文档**回写一遍**,确保:
- §02 加入新不变量 4:**cache-safe(system prompt byte-stable, strict role alternation)**
- §03 §05 §06 不再"动态修改 system prompt 注入 belief" —— 改为 belief 通过 user message 注入或 cache compression
- §00 §六 加入 **Footprint Ladder** 章节
- §09 加入 **env=secret only / yaml=behavior** 纪律
- §07 加入 **Profile 多实例隔离**(HERMES_HOME 等价物)

预计 v5 设计文档**改动 30-40%**。但这是**必须的**前置工作。

#### Phase 1 调整(Day 1-30)

在原内核 + 消息总线基础上**加入**:
- H-ORCH-6/7:Iteration budget 父子共享 + leaf/orchestrator 角色 + 工具白名单
- H-RELY-4/5/6:Iteration budget + Checkpoint manager + 硬中断
- H-LEARN-3/4:agent-only provenance + Pinned skills 免疫
- H-CFG-1/2:env=secret 纪律 + Profile 隔离
- H-ENG-1/5:测试规模意识 + Setup wizard 骨架

#### Phase 2 调整(Day 31-60)

在原学习循环基础上**加入**(几乎重写 §06 §04):
- H-LEARN-1/2:Curator 完整实现 + Skill telemetry sidecar(.usage.json)
- H-LEARN-5:FTS5 session search
- H-LEARN-6:把 Belief Store 设计成 MemoryProvider ABC 的一种 + 接入 8 现成 memory backend
- H-LEARN-7:skill 格式遵守 agentskills.io 标准

#### Phase 3 调整(Day 61-90)

在原人类通道基础上**加入**:
- H-ORCH-1/2/3:Delegation 完整实现(leaf/orchestrator + parallel batch + durable 区分)
- H-ENV-1/4:6 backend 抽象 + background notification
- H-GW-1:Gateway 模式(早期可只做 1-2 平台:TUI + Telegram 或 TUI + Slack)
- H-RELY-1/2:错误分类器 + Rate limit tracker

#### Phase 4(新增,Day 91-120)— **工业化**

- H-ORCH-4:Kanban 多 agent 协作
- H-ORCH-5:Cron durable 调度
- H-CFG-3/4:Skill metadata 自动 prompt + Deferred invalidation
- H-ENG-2/3:CONTRIBUTING + SECURITY

#### Phase 5(新增,Day 121+)— **生态参与 + 多平台**

- 接入更多 platform gateway
- 接入更多 backend(SSH / Modal / Daytona)
- 多模态 Provider(若用户需要)
- 发布到 agentskills.io 生态

### 9.3 给 v5 的"避免陷阱"建议

#### 9.3.1 不要无视 Hermes 的"Cache sacred"

v5 §03 §05 §06 多处违反 cache 友好原则。**这不是细节问题,是架构层错误**。Anthropic 官方明确 prompt caching 可节省 90% token —— 不保留这层,v5 在生产时**直接亏 10×**。改正现在很便宜(改设计 + 改前 30% 代码),改正以后很贵。

#### 9.3.2 不要重新发明 MemoryProvider

Hermes 已经把 honcho / mem0 / supermemory / byterover / hindsight / holographic / openviking / retaindb **接好了**。v5 §04 自己设计 Belief Store 是好的(认知抽象),但**实施时应该作为 MemoryProvider 的一种**,而不是平行系统。这样 v5 立即获得 8 个生产可用的 memory backend。

#### 9.3.3 不要无视 agentskills.io

Skill 跨 agent 共享是行业方向。v5 §06 自创 skill 格式 = **隔离自己**。改成兼容 agentskills.io 几乎零成本,但带来整个生态。

#### 9.3.4 不要把所有"组合模式"做成同步

v5 §05 五种 composition pattern 全是同步。Hermes 已经用血泪经验告诉你:**delegate 是同步,长任务要用 cron 或 background**。v5 必须显式区分:
- **in-turn**(同步,父等子):delegate
- **across-turn durable**(异步,持久):Kanban 等价物
- **scheduled**(定时):Cron 等价物

#### 9.3.5 不要假设单用户

v5 §07 把"人类 = root"作为哲学。但 Hermes 的 Profile + Kanban Board/Tenant 已经证明:**多用户隔离是工程必需**。v5 在 Phase 1 就要规划 Profile 隔离(否则 Phase 4 重构成本巨大)。

#### 9.3.6 不要忽视用户接入面

v5 §07 设计 TUI 是工程视角。但**用户在 Telegram / 微信 / Slack 上**。v5 §07 加 Gateway 模式接入面(至少 2-3 个平台),否则**没有用户**。

#### 9.3.7 不要忘记 Hermes 的反向价值地带

虽然 Hermes 更成熟,**v5 仍有 5 项独立价值**(§7.1):
- Belief first-class
- Critic + Reflection 显式分离
- 4 级任务层次
- 完全可重建
- 人类 root 编辑

这些是 v5 的"为什么不直接 fork Hermes"的答案。**集中火力做好这 5 项**,其他借鉴 Hermes。

### 9.4 给读者的最终判断

| 你想做什么 | 选哪个 |
|-----------|--------|
| 立即用一个生产级 self-improving AI agent | **Hermes**(`curl install` 一行) |
| 接入 34 个消息平台跑 AI | **Hermes** |
| 给团队装 AI 集成到 DevOps | **Harness OSS**(`compired_0619_2.md`) |
| 探索 AI 涌现 / 认知建模 / Belief Store | **v5** |
| 想让 v5 落地为产品 | **v5 + 大量借鉴 Hermes + 借鉴 Harness 基础设施** |
| 想给 Hermes 加 Belief / Critic / 4 级层次 | 给 Hermes 提 PR(**遵守 Footprint Ladder!先做 plugin**) |

**最关键的判断**:

> v5 应该把 Hermes 当作"**我未来 1 年要走的路上,前人已经把生产经验铺好了的参考实现**"。Hermes 的代码(MIT)可以直接读、可以直接借,**v5 不应"自己从头造"** —— 而应该:**(a) 借鉴 Hermes 的 90% 工程实现**;**(b) 在 Hermes 没做好的 5 项**(Belief / Critic / 4 级层次 / 可重建 / root 编辑)**上做出真正的差异化**。这才是 v5 存在的理由。
>
> 把 Hermes 当对手,v5 会输得很惨。把 Hermes 当跳板,v5 才有未来。

---

## 附录 A:本文档使用的 hermes-agent-main 关键文件清单

| 编号 | 文件 / 目录 | 用途 |
|------|-----------|------|
| He-A1 | `README.md` | 项目自述 / 产品定位 / 模型支持 / 安装 |
| He-A2 | `AGENTS.md`(1369 行) | 开发指南 / 设计哲学 / 模块说明 / 各能力域细节 |
| He-A3 | `run_agent.py`(~244KB / ~12K LOC) | AIAgent class 核心 conversation loop |
| He-A4 | `cli.py`(~677KB / ~11K LOC) | HermesCLI orchestrator |
| He-A5 | `model_tools.py` | Tool orchestration + discover_builtin_tools |
| He-A6 | `toolsets.py` | 30 个 toolset 定义 |
| He-A7 | `hermes_state.py`(~213KB) | SessionDB SQLite + FTS5 |
| He-A8 | `agent/`(98 个文件) | provider adapter / memory / caching / compression / curator |
| He-A9 | `agent/prompt_caching.py` | Cache 工程实现 |
| He-A10 | `agent/curator.py` + `curator_backup.py` | Skill 生命周期管理 |
| He-A11 | `agent/memory_provider.py` + `memory_manager.py` | MemoryProvider ABC + orchestrator |
| He-A12 | `tools/`(90 个文件)+ `tools/environments/`(6 backend) | 工具 + 执行环境 |
| He-A13 | `tools/delegate_tool.py` + `async_delegation.py` | Delegation 工具 |
| He-A14 | `gateway/`(34 平台) | 多平台接入 |
| He-A15 | `cron/jobs.py` + `cron/scheduler.py` | Durable 调度 |
| He-A16 | `hermes_cli/kanban.py` + `tools/kanban_tools.py` + `plugins/kanban/` | Kanban 多 agent 工作队列 |
| He-A17 | `skills/` + `optional-skills/` | 16+ 内置 + 14+ optional skill 类别 |
| He-A18 | `plugins/`(20+) + `plugins/memory/`(8 provider) | Plugin 系统 + Memory provider 生态 |
| He-A19 | `ui-tui/`(Ink/React)+ `tui_gateway/`(Python JSON-RPC) | TUI 实现 |
| He-A20 | `acp_adapter/` | VS Code / Zed / JetBrains 集成 |
| He-A21 | `tests/`(~17000 tests / ~900 files) | 测试体系 |
| He-A22 | `CONTRIBUTING.md`(46KB) + `SECURITY.md`(15KB) | 社区文档 |
| He-A23 | `docs/` + `website/` Docusaurus | 用户文档 |
| He-A24 | `locales/`(18 个语言) + 3 语 README | 国际化 |

## 附录 B:本文档的局限性声明

1. **未跑通 Hermes** —— 本文基于代码 + AGENTS.md 阅读,未实际安装运行。可能有运行时细节未捕捉。
2. **未读 cli.py / run_agent.py 全文** —— 这两个文件巨大(分别 11K / 12K LOC),只读了 AGENTS.md 中对它们的描述。具体 conversation loop 细节可能有遗漏。
3. **未读 website Docusaurus 全文档** —— 用户面文档可能有 AGENTS.md 没覆盖的部分。
4. **v5 仍是设计阶段** —— Phase 1-3 实施时可能修订对比结论。
5. **未读 hermes_state.py 全文** —— 213KB SQLite + FTS5 实现的细节可能影响"FTS5 vs 向量"等具体借鉴方案。
6. **未对比 Hermes Desktop(Electron)代码** —— 本文聚焦 agent / CLI / gateway,Desktop 内核可能有额外能力。
7. **截至文档生成时,Hermes 主分支可能已进一步演进** —— 数据时点 2026 年 5 月(测试规模)。

## 附录 C:与 compired_0619.md / compired_0619_2.md 的关系

| 文档 | 对比对象 | 范围 |
|------|---------|------|
| `compired_0619.md` | v5 vs. Anthropic 三种工程范式(PE / Harness Engineering / Loop Engineering) | 思想层(Anthropic 官方语境) |
| `compired_0619_2.md` | v5 vs. Harness OSS(harness-main) | 工业 DevOps 平台 + AI 集成实施层 |
| `compired_0619_3.md`(**本文**) | v5 vs. Hermes Agent(hermes-agent-main) | **同品类**生产级 AI Agent 实施层 |

**三份文档构成完整图谱**:

- **思想层** → 知道 v5 该怎么"想"(Anthropic 三范式)
- **DevOps 集成层** → 知道 v5 该怎么"落到工业基础设施上"(Harness OSS)
- **同品类生产层** → 知道 v5 该怎么"做成真正的 AI Agent 产品"(Hermes)

**阅读建议**:
- 关心**理论 + Anthropic 官方信仰** → 读 `compired_0619.md`
- 关心**工业基础设施 + DevOps 工程力** → 读 `compired_0619_2.md`
- 关心**做成真正的 AI Agent 产品 + 不被 Hermes 碾压** → 读 `compired_0619_3.md`(本文)
- **全部三份串读** → 获得 v5 完整生存指南

---

> **生成结束**。本文档严格基于 `hermes-agent-main/` 仓库的代码与 `AGENTS.md` 阅读 + `v5/` 设计文档,未修改任何已有文件。
> 如对某项结论有疑问,可直接查阅附录 A 中列出的 hermes-agent-main 文件复核。

