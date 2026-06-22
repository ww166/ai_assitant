# v5 vs. Flue(flue-main)深度对比分析

> **生成时间**:2026-06-20
> **对比对象 A**:当前目录 `v5/` 子目录中 10 份设计文档(涌现式智能系统)
> **对比对象 B**:当前目录 `flue-main/` 中的 **Flue Framework** 仓库 —— TypeScript Agent Harness Framework,pnpm + turbo monorepo,~514 个 ts/js 文件 / 27 packages / 45 blueprints / 27 examples
> **本文件**:**只读** `flue-main/` 与 `v5/`,**不修改任何已有文件**
> **参照基准**:本文延续 `v5/compired_0619.md`、`v5/compired_0619_2.md`、`v5/compired_0619_3.md` 的对比逻辑(15+ 维度、官方权威、客观、详尽、有效)

---

## 〇、阅读导引与对比公平性声明

### 0.1 Flue 是"框架"不是"产品" —— 一个新的物种登场

| 项 | 数值 | 来源 |
|---|------|------|
| 物种 | **Agent Harness Framework**(TypeScript) | README "Not another SDK. ... programmable TypeScript harness" |
| 代码量 | ~514 个 ts/js 文件 | `find -name "*.ts" -o -name "*.tsx" \| wc -l` |
| 单仓 packages | **27 个** | `packages/` 子目录 |
| Blueprints(实现指南) | **45 个** | `blueprints/` 子目录 |
| Examples | 27 个 | `examples/` 子目录 |
| 构建系统 | **pnpm workspace + turbo + biome + Vite** | `pnpm-workspace.yaml` + `turbo.jsonc` + `biome.jsonc` |
| 文档 | `AGENTS.md` 8KB + `apps/docs` + `apps/www`(Docusaurus + 主页) | 仓库根 |
| CHANGELOG | 69KB(成熟的版本史) | `CHANGELOG.md` |
| License | 11KB License 文件(待复核协议类型) | `LICENSE` |
| 部署目标 | Node / Cloudflare Workers / GitHub Actions / GitLab CI / Daytona / Render | README |
| 底层依赖 | `@earendil-works/pi-agent-core` + `@earendil-works/pi-ai` | runtime imports |

### 0.2 四者(v5 / Hermes / Harness OSS / Flue)的完整物种学

为延续前三份文档的对比图谱,加入 Flue:

| 项目 | 本质 | 与 AI 的关系 | 用户面向 | 实施状态 |
|------|------|-------------|---------|---------|
| **v5** | AI 涌现系统设计学手稿 | AI 是中心 | 系统设计者 | 设计阶段,0 代码 |
| **Hermes Agent** | 个人 AI Agent 产品 | AI 就是产品本身 | 终端用户 | 生产,~114 万行 Python |
| **Harness OSS** | DevOps 平台 + AI 集成 | AI 是新加入的一个 service | 工程团队 | 生产,~39 万行 Go |
| **Flue** | **Agent Harness 框架** | **AI 是用户用框架构建的** | **开发者**(写 TypeScript) | 生产,~514 文件,monorepo,有完整 CHANGELOG |

**关键**:**Flue 与 Hermes 都是"AI Agent 系统",但目标用户不同**:
- Hermes 卖给**最终用户**(`curl install` 一行,`hermes` 命令开聊)
- Flue 卖给**开发者**(`pnpm create flue-app`,写 `agents/triage.ts`,`flue deploy` 部署)

**Flue 与 v5 关系最微妙** —— 都自称"harness",都是基础设施层、不是产品。

### 0.3 一个尖锐的反观察

**Flue 与 v5 在自我定位上高度相似 —— 但商业策略完全相反**:

| 维度 | Flue | v5 |
|------|------|----|
| 自我定位 | "The Agent Harness Framework" | "涌现式智能系统的微内核" |
| 抽象层 | TypeScript 类型化的 `harness.session().prompt()` | Goal/Plan/Action/Belief 五原语 + 4 角色循环 |
| 目标用户 | 写 TS 的开发者 | 系统设计者 / 研究者 |
| 实施 | **已经做到了**:27 packages、45 blueprints、9 sandbox、8 database、6 deploy target | 0 代码 |
| 销售点 | "deploy anywhere" + "blueprints" 生态 | "涌现" + "学习曲线" + "可重建" |
| 商业模型 | open framework + `apps/www` 主站(可能托管/SaaS) | 无 |

**残酷洞察**:Flue 已经把 v5 §02 IO 抽象 + §05 Agent Composition 章节的**绝大部分工程承诺**做成了**类型安全的、可编译的、可部署的产品**。**而且做得更精致**(TypeScript import attributes 把 `SKILL.md` 当类型化资源、blueprints 模式让 AI coding agent 编辑用户项目而非 npm install)。

### 0.4 Flue 在 `compired_0619.md` 三种范式中的位置

| Anthropic 范式 | Flue 对应 |
|----------------|-----------|
| **Prompt Engineering** | 用户负责(在 `instructions` 字段);Flue 不管 |
| **Harness Engineering** | **Flue 的核心定位** —— "Agent Harness Framework"(README 标题原话) |
| **Loop Engineering** | Flue runtime 内的 conversation loop + compaction + retry + durable dispatch |

**Flue 是 Anthropic"Harness Engineering"概念的工业级 TypeScript 实施**。这与 v5 在 `compired_0619.md` §6.2.2 提出的"v5 应吸收 Harness Engineering 能力"是同一方向 —— **但 Flue 已经做完了**。

### 0.5 本对比的策略

与前三份一致:
1. **客观描述** Flue 与 v5 各自的能力边界
2. **聚焦 v5 可借鉴的具体能力**
3. **指出 v5 仍有的独立价值地带**
4. **不做"谁更好"的总体评判**

---

## 一、Flue 的工程能力全景

### 1.1 官方自述(README + AGENTS.md 原文)

**README 第一段**:
> "Not another SDK. Build autonomous agents and powerful AI workflows with Flue's programmable TypeScript harness."

**README 关键定位**:
> "The first agents were built with raw LLM API calls. ... Agents like Claude Code and Codex broke the mold. These were real agents. Autonomous. ... **Flue unlocks this new architecture for agents.** Its built-in TypeScript harness gives any model the context and environment it needs for truly autonomous work: sessions, tools, skills, instructions, filesystem access, and a secure sandbox to run in."

**AGENTS.md 项目本质**:
> "Framework where projects containing agents and workflows are compiled into deployable server artifacts."

**关键洞察**:Flue 把"agent"视为**可编译产物**(compiled artifact),不是运行时构造。这是与 Hermes(运行时产品)的根本区别。

### 1.2 核心术语体系(AGENTS.md 原文)

```
Agent profile             — 一个可复用的 defineAgentProfile(...) 值
Created agent             — 一个 createAgent(...) 返回的 runtime initializer
Agent module              — agents/<name>.ts;default-exports 一个 created agent
└─ AgentInstance          — URL <id>;提供给 createAgent(({ id }))
   └─ Harness             — runtime-initialized agent environment;默认名 "default"
      └─ Session          — 一个 harness.session(name?);默认名 "default"
         └─ Operation     — 一个 session.prompt / skill / task / shell 调用
            └─ Turn       — pi-agent-core 内部的一次 LLM round-trip
Workflow                  — workflows/<name>.ts;exports run(...)
└─ Workflow run/invocation — 唯一 ctx.id === runId;通过 init(agent) 初始化本地 created agents
```

**注意**:`Run` 这一概念**只属于 workflow**,不属于 agent。Direct HTTP/WebSocket agent prompts 与 dispatched agent inputs 运行在**持久 sessions** 中,不能称为 runs。

**关键命名约定**:
- agents 有 **names**
- agent instances 有 **ids**
- harnesses 和 sessions 有 **names**
- operations 有**生成的 ids**

### 1.3 27 个 Packages(完整生态地图)

**核心 5 个**:

| Package | 角色 |
|---------|------|
| `@flue/runtime` | Runtime:harness / sessions / tools / sandbox |
| `@flue/cli` | CLI(`flue` 二进制) + Vite build graph + dev tooling |
| `@flue/sdk` | Client SDK 消费已部署的 agents 和 workflows |
| `@flue/opentelemetry` | OpenTelemetry tracing adapter |
| `@flue/postgres` | Postgres 持久化 adapter |

**Database adapters(5 个)**:
- `@flue/libsql` / `@flue/mongodb` / `@flue/mysql` / `@flue/postgres` / `@flue/redis`

**Channel adapters(17 个)—— 多平台接入面**:
- 国际:`discord` / `slack` / `teams` / `telegram` / `whatsapp` / `messenger` / `google-chat` / `linear` / `notion` / `github` / `zendesk` / `intercom` / `resend` / `stripe` / `shopify` / `twilio`
- 营销:`salesforce-marketing-cloud`

**UI adapter(1 个)**:
- `@flue/react` —— React 集成

### 1.4 45 Blueprints(独特的设计创新)

**这是 Flue 最有意思的设计** —— Blueprint 不是 npm 包,而是**Markdown 实现指南给 AI coding agent 让它编辑用户项目**。

**Blueprints README 原文**:
> "A blueprint is a Markdown guide for an AI coding agent, not an npm package or runtime abstraction. The CLI fetches and prints the guide; the coding agent edits the user's project."

**4 个 Kind**:

| Kind | 数量 | 用途 |
|------|------|------|
| `sandbox` | **9 + 1 通用** | 远端执行 provider adapter:boxd / cloudflare / cloudflare-shell / daytona / e2b / exedev / islo / mirage / modal / vercel |
| `channel` | **17 + 1 通用** | Verified provider ingress + 客户端 + 应用拥有的 tools |
| `database` | **8 + 1 通用** | Flue `PersistenceAdapter` 实现:libsql / mongodb / mysql / postgres / redis / supabase / turso / valkey |
| `tooling` | **3 + 1 通用** | Dev-tool 集成:braintrust / sentry / vitest-evals |

**Frontmatter 标准**:JSON(不是 YAML)`{ "kind": "sandbox", "version": 1, "website": "..." }`

**关键设计意图**:**用户的 AI coding agent**(如 Claude Code)运行 `flue add sandbox modal`,Flue CLI 返回 `sandbox--modal.md` 让 coding agent 在用户项目中**直接生成 `src/sandboxes/modal.ts`**。**这避免了"npm install + 配置"的脆弱性,把"集成"变成"AI 改代码"**。这是个工业级 agent-native package manager 模型。

### 1.5 Runtime 内部架构(`packages/runtime/src/`)

#### A. 核心入口

| 文件 | 角色 |
|------|------|
| `index.ts` | 公共导出 |
| `agent.ts` | Agent tool 工厂(`createTools`)+ 6 个 built-in tool |
| `agent-definition.ts` | `defineAgentProfile()` + `createAgent()` —— **Valibot strict schema 校验** |
| `harness.ts` | `Harness` class —— sessions / fs / 协调 |
| `session.ts` | `Session` class —— `prompt` / `skill` / `task` / `shell` |
| `sandbox.ts` | Sandbox 抽象(virtual / local / remote container) |

#### B. Context & 持久化

| 文件 | 角色 |
|------|------|
| `compaction.ts` | **Context compaction** —— threshold + overflow 双触发 |
| `context.ts` | Session context discovery |
| `session-history.ts` | 历史管理 |
| `agent-execution-store.ts` | Agent 执行存储抽象 |
| `sql-agent-execution-store.ts` | SQL 后端 |
| `sql-run-store.ts` | Workflow run store SQL 实现 |
| `sql-persisted-chunk-store.ts` | 流式 chunk 持久化 |
| `sql-storage.ts` | SQL 通用层 |
| `persisted-images.ts` + `persisted-image-placement.ts` | 图片持久化 |

#### C. Tool & MCP & 路由

| 文件 | 角色 |
|------|------|
| `mcp.ts` | **MCP 集成 first-class** |
| `tool-entrypoint.ts` | Tool 入口标准化 |
| `tool-schema.ts` + `tool-types.ts` | Tool schema 与类型 |
| `routing.ts` | 路由 |
| `client.ts` | Client SDK 内部 |

#### D. 错误 / 流 / 事件

| 文件 | 角色 |
|------|------|
| `errors.ts` | **结构化 error class**(AGENTS.md "Errors" 章节强制) |
| `abort.ts` | Abort signal 协调 |
| `event-redaction.ts` | 事件脱敏 |
| `submission-state.ts` | 提交状态 |
| `result.ts` | 结果 |
| `internal.ts` | 内部 |

#### E. Runtime 入口子目录

**`runtime/`**(通用 runtime 协调):
- `agent-submissions.ts`、`dispatch-queue.ts`、`dispatch.ts` —— **Durable dispatch + queue**
- `event-stream-store.ts`、`events.ts`、`stream-chunks.ts` —— 事件流
- `flue-app.ts`、`handle-agent.ts`、`handle-stream-routes.ts` —— HTTP 处理
- `inspect.ts`、`providers.ts`、`run-store.ts`、`schemas.ts` —— 检视 + provider

**`node/`**(Node 部署目标):
- `agent-coordinator.ts`、`agent-execution-store.ts`、`local-env.ts`、`local.ts`、`run-store.ts`

**`cloudflare/`**(Cloudflare 部署目标):
- `agent-coordinator.ts`、`agent-execution-store.ts`、`cf-sandbox.ts`、`context.ts`、`extension.ts`、`gateway.ts`
- `registry-do.ts`、`registry-ops.ts`、`registry-router.ts` —— **Durable Object 注册表**
- `workers-ai-provider.ts` —— Workers AI provider

### 1.6 6 个 Built-in Tool(`packages/runtime/src/agent.ts`)

源码 `createTools()` 默认返回:

```ts
const tools: AgentTool<any>[] = [
    createReadTool(env, options?.packagedSkills ?? {}),
    createWriteTool(env),
    createEditTool(env),
    createBashTool(env),
    createGrepTool(env),
    createGlobTool(env),
];
if (options?.task) tools.push(createTaskTool(options.task, options.subagents ?? {}));
```

加上可选 `task` tool(用于 subagent delegation)= **7 个核心工具**。

**关键边界值**(同文件):
- `MAX_READ_LINES = 2000`
- `MAX_READ_BYTES = 50 * 1024`(50KB)
- `MAX_GREP_MATCHES = 100`
- `MAX_GREP_LINE_LENGTH = 500`
- `MAX_GLOB_RESULTS = 1000`
- `BASE64_READ_LINE_LENGTH = 76`
- `PACKAGED_SKILLS_ROOT = '/.flue/packaged-skills/'`

**洞察**:这套工具集**与 Claude Code 几乎完全对齐**(`Read` / `Write` / `Edit` / `Bash` / `Grep` / `Glob` + Task)。这是 Anthropic Claude Code 工具范式的**TypeScript 标准实现**。

### 1.7 Context Compaction(关键创新)

`packages/runtime/src/compaction.ts` 原文(开头注释):
> "Context compaction for long sessions. When context approaches the model's window limit, older messages are summarized and replaced with a structured summary.
>
> **Trigger modes**:
> 1. Threshold — tokens exceed (contextWindow - reserveTokens). Compact, no retry.
> 2. Overflow — LLM returned context overflow. Compact, then auto-retry."

**默认值**(`DEFAULT_COMPACTION_SETTINGS`):
```ts
{
    enabled: true,
    reserveTokens: 20000,
    keepRecentTokens: 8000,
}
```

**关键 API**:`deriveCompactionDefaults` —— 根据 active model 元数据动态调整 headroom,而不是固定 Sonnet-size 假设。

**洞察**:这与 Anthropic 的"context window 衰减"建议(参见 `compired_0619.md` §2.4)直接对应。**Flue 把它工业化了**:`shouldCompact` / `prepareCompaction` / `compact` 完整流程 + auto-retry。

### 1.8 Sandbox 抽象(9 个 backend + local + virtual)

来自 README:
> "complete with virtual, local, or remote container sandbox"

来自 `blueprints/sandbox--*`:
- **boxd / cloudflare / cloudflare-shell / daytona / e2b / exedev / islo / mirage / modal / vercel** —— **10 个 remote sandbox adapter**
- 加上 `local()` 和 virtual,共 **12 种 sandbox 类型**

每个 sandbox 通过 blueprint **生成**到用户项目 `src/sandboxes/`,不是 npm install。

**洞察**:Flue 在 sandbox 维度上**远超 Hermes**(Hermes 6 backend)和 Harness OSS(Gitspace 单一)。

### 1.9 多模型支持(@earendil-works/pi-ai)

来自 `agent.ts` 导入:
```ts
import type { AgentTool, AgentToolResult } from '@earendil-works/pi-agent-core';
import { type Static, Type } from '@earendil-works/pi-ai';
```

底层是 `@earendil-works/pi-ai` —— 一个独立的模型抽象层(Pi-AI),Flue 通过它支持多模型。Cloudflare runtime 还有专门 `workers-ai-provider.ts`。

来自 `agent-definition.ts`:
```ts
model: v.optional(v.union([v.string(), v.literal(false)])),  // 'provider/model' 或 false
thinkingLevel: v.optional(v.string()),  // off | minimal | low | medium | high | xhigh
```

**支持 6 级 thinking** —— Anthropic extended thinking 的标准化抽象。

### 1.10 Durability 与 Dispatch

来自 `agent-definition.ts`:
```ts
durability: v.optional(v.looseObject({})),
```

来自 `session.ts`:
```ts
DURABILITY_DEFAULT_MAX_ATTEMPTS,
DURABILITY_DEFAULT_TIMEOUT_MS,
type SubmissionDurability,
```

来自 `runtime/dispatch.ts` + `dispatch-queue.ts`:**dispatch** 是异步入站事件的标准入口,有 `dispatchId`,与同步 prompt 区分(参见 §1.2 术语)。

**洞察**:这与 Hermes "delegate_task is NOT durable" 区分一致。**Flue 把"同步/异步/durable"作为类型级别区分**,而 Hermes 是文档约定。

### 1.11 Compilation Model(独特设计)

**`SKILL.md` 作为类型化 import**(README 例子):
```ts
import triage from '../skills/triage/SKILL.md' with { type: 'skill' };
```

这是 **TypeScript Import Attributes** —— 新提案(ES2025)允许 import 不同类型的资源。Flue 利用它把 markdown 文件作为类型化模块。

加上 `tsconfig.base.json` + Vite build graph(`@flue/cli`),整个 agent 项目可以**编译成 deployable server artifact**(AGENTS.md 原文)。

**洞察**:这是与 Hermes(运行时解释)的根本区别。Flue 的"compile to artifact"使得部署到 Cloudflare Workers(纯静态 worker)成为可能。

### 1.12 设计哲学(从 AGENTS.md 总结)

| 哲学 | 原文体现 |
|------|----------|
| **Framework-as-Compiler** | "Framework where projects ... are compiled into deployable server artifacts" |
| **Structured errors over string matching** | "Throw structured error classes from `packages/runtime/src/errors.ts` rather than ad-hoc `new Error('[flue] ...')`" / "error message strings are not API" |
| **Observable contracts over implementation structure** | "Design tests from observable contracts, not implementation structure" |
| **Highest practical public interface** | "Prefer the highest practical public interface: user-facing behavior for public APIs" |
| **No regression-test-for-every-change** | "Do not add a regression test for every change. Before adding coverage, ask whether a reasonable suite designed from scratch would intentionally protect this behavior" |
| **No deduplication in tests** | "Prefer explicit, self-contained `it()` blocks over deduplication" |
| **Avoid extensive mocking** | "treat that as a design smell" |
| **Behavior stubs before assertions** | "create and review behavior stubs before implementing assertions" |
| **Simplify over patch** | "Prefer changes that simplify the system over narrow patches that preserve accidental complexity" |
| **Review feedback is INPUT, not REQUIREMENTS** | "Treat `review` task feedback as input, not requirements" + 必须有"concrete correctness or durability risk" + `file:line evidence` |
| **Subagent must not spawn subagents** | "When using `task` to delegate to subagents, you MUST include a notice that the subagent must not spawn its own subagents" |
| **plans/ is gitignored** | "When writing new plans to disk, write them to `plans/` (gitignored intentionally) with a `YYYY-MM-DD` filename prefix" |

---

## 二、v5 自身定位复用陈述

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

## 三、Flue 的设计哲学 vs v5 的设计哲学(对位映射)

| Flue 哲学 | v5 对应 / 状态 |
|---|---|
| **Framework-as-Compiler**(项目→deployable artifact) | v5 §09 提"Python 单机",**没有 compile to artifact 概念**。运行时 vs 编译时区分缺失 |
| **TypeScript 类型化资源 import**(`SKILL.md with { type: 'skill' }`) | v5 §06 设计自己 YAML skill,**与 TS 生态无连接**。Python 没有等价机制 |
| **Structured error classes** | v5 §02 §07 提到 audit log 但**没有结构化 error 约定** |
| **Observable contracts over implementation** | v5 §08 评估有 metric 但**没有"测试哲学"约定** |
| **Review is INPUT, not REQUIREMENTS** | v5 §05 Critic 的"recommendation"被设计为强制决策路径。Flue 哲学认为这是危险的 —— review 应被审视,而非盲信 |
| **Subagent must NOT spawn subagents** | v5 §05 5 角色允许递归 Planner。Flue 认为这会失控,要求**显式禁止** |
| **No regression test for every change** | v5 §08 评估倾向"全面 metric",Flue 哲学反对 |
| **plans/ gitignored**(临时性) | v5 §01 把 Plan 作为持久 first-class 实体。Flue 把 plan 视为过程,不是契约 |
| **defineAgentProfile() 强 schema 校验**(Valibot) | v5 §02 设计 schema 但**未明确校验机制** |
| **Compaction is the ONLY allowed context mutation** | 完全对应 Anthropic 的"cache sacred"。v5 多处违反(详见 `compired_0619_3.md` §4.2.2 已分析) |
| **Operation / Turn / Run 严格区分** | v5 §01 §03 Action / Step / Plan 区分**没有 Flue 这么干净** |
| **`dispatch(dispatchId)` vs `run(runId)`** | v5 完全没有区分 |

**关键洞见**:Flue 是"**生产中长出来的 TypeScript 工程纪律**",同时是"**Anthropic Harness Engineering 概念的工业级实施**"。v5 的哲学是"**研究性第一性原则推演**" —— 两者价值取向不同,但 Flue 的纪律对 v5 落地极具指导意义。

---

## 四、多维对比矩阵(20 维 × 4 对象:v5 / Flue / Hermes / Harness OSS)

为完整,本文加入前三份对比对象作为参照。

### 4.1 总览矩阵

| # | 维度 | v5 | Flue | Hermes Agent | Harness OSS |
|---|------|----|----|----|----|
| 1 | **物种** | AI 涌现设计 | **Agent Harness 框架** | AI Agent 产品 | DevOps 平台 + AI |
| 2 | **核心定位** | 让 AI 涌现独立任务能力 | TypeScript 程序员构建 + 部署 agent | self-improving 个人 AI agent | end-to-end DevOps |
| 3 | **代码规模** | 0 | ~514 ts/js + 27 packages | ~114 万行 Python | ~39 万行 Go |
| 4 | **抽象层级** | 5 原语 + 4 角色 + 4 层次 | Agent / Harness / Session / Operation / Turn(5 级) + Workflow / Run 平行 | narrow waist + 6 rung Footprint Ladder | 业务域 + 共享基座 |
| 5 | **核心抽象** | Goal/Plan/Action/Obs/Belief/Value | `defineAgentProfile()` + `createAgent()` + `harness.session()` + `session.prompt/skill/task/shell` | AIAgent class + Conversation Loop + ToolRegistry | Repo/Pipeline/Gitspace/Registry/AITask |
| 6 | **目标用户** | 系统设计者 | TypeScript 开发者 | 最终用户 | 工程团队 |
| 7 | **AI 是…** | 系统中心 | 用户构建的产物 | 产品本身 | 平台中一个 service |
| 8 | **状态管理** | 3 层记忆 + Belief Store | SQL stores(execution / run / chunk / images / submission) + Session history + Compaction | hermes_state.py(SQLite + FTS5)+ MemoryProvider plugins | 关系库 + 状态机 + 事件 |
| 9 | **持久化** | JSONL + SQLite + LanceDB(设计) | **SQL adapter 抽象**(libsql/mongodb/mysql/postgres/redis/supabase/turso/valkey)+ 持久 chunks/images | SQLite + 8 memory providers | Postgres/SQLite + migration |
| 10 | **学习能力** | 4 类学习信号(设计) | **无**显式学习闭环。Skill 是用户编写的 .md 文件 | Curator + Honcho + FTS5 + agent-curated skill | 无 |
| 11 | **可观察性** | append-only bus + 全状态 JSON | **OpenTelemetry first-class** + Braintrust + Sentry + 自定义 observer | agent.log / errors.log / gateway.log | livelog / SSE / audit / metric |
| 12 | **多 agent** | 5 角色组合 + 消息总线 | **subagent 通过 `task` tool**;明确禁止递归 spawn;Workflow 编排多 agent | leaf/orchestrator + parallel batch + Kanban | 无 |
| 13 | **人机协作** | root 编辑 belief | HTTP / WebSocket / 17 channel | TUI + 34 平台 + Electron | web UI + 5 IDE |
| 14 | **沙箱/执行环境** | Docker(设计) | **12 种 sandbox**(virtual + local + 10 remote) | 6 backends | Gitspace 容器 |
| 15 | **多模型支持** | 设计为多模型 | **Pi-AI(`@earendil-works/pi-ai`)** 抽象 + Cloudflare Workers AI + thinking 6 级 | 200+ 模型 / 多 adapter | 仅 claude-code |
| 16 | **多部署目标** | 单机 Python | **Node + Cloudflare + GitHub Actions + GitLab CI + Daytona + Render** | uv/pip/Docker/Termux/Windows native | Docker/Helm |
| 17 | **API 暴露** | 无 | **HTTP routes**(`AgentRouteHandler`) + **client SDK**(`@flue/sdk`) | API server(其中一个 platform) | REST + Swagger + gRPC + webhook |
| 18 | **持久 vs 临时区分** | 无 | **`run(runId)` vs `dispatchId` 严格区分** + durable submission | Cron / Kanban / Background terminal 区分 | 状态机 |
| 19 | **生产就绪** | 否 | **是** | 是 | 是 |
| 20 | **生态规模** | 0 | **27 packages + 45 blueprints + 27 examples** | 20+ plugins + 16+ skill 类别 + agentskills.io | service modules |

### 4.2 关键维度深度对比(v5 vs Flue)

#### 4.2.1 抽象层级对比

**v5**(认知抽象):
```
Goal(小时-天)
  └─ Subgoal(分钟-小时)
       └─ Plan(秒-分钟)
            └─ Action(毫秒-秒)
```

**Flue**(运行时抽象):
```
Agent module(代码文件)
  └─ AgentInstance(URL id)
       └─ Harness(运行时环境,名 "default")
            └─ Session(默认 "default")
                 └─ Operation(prompt/skill/task/shell 调用)
                      └─ Turn(LLM round-trip)
```

**洞察**:
- v5 抽象关注**认知粒度**(目标→动作)
- Flue 抽象关注**运行时粒度**(模块→进程→会话→请求→LLM 调用)
- **两者正交,可以共存**

#### 4.2.2 Sandbox / 执行环境对比

**v5**:Docker(§09 提及)

**Flue**:
- `local()` —— 本机
- 虚拟 sandbox
- 10 remote container adapters(boxd / cloudflare / cloudflare-shell / daytona / e2b / exedev / islo / mirage / modal / vercel)
- 每个通过 blueprint 生成到 `src/sandboxes/`

**洞察**:Flue 在 sandbox 上**碾压所有其他对比对象**:
- Hermes:6 backends
- Harness OSS:Gitspace 单一
- v5:Docker

**v5 应直接借鉴 Flue 的 PersistenceAdapter / Sandbox 抽象设计模式**(blueprint + adapter 双层)。

#### 4.2.3 多部署目标(deploy anywhere)

**v5**:单机 Python

**Flue**:
- **Node.js**
- **Cloudflare Workers**(包括 Durable Objects + Workers AI)
- **GitHub Actions**
- **GitLab CI/CD**
- **Daytona**
- **Render**

**洞察**:Flue 把"agent 可在任何地方运行"作为产品定位 —— `compile to artifact` 模型让这成为可能。**v5 当前设计假设单机 Python**,无 compile / artifact 概念,无法实现等价能力。

#### 4.2.4 Channel adapters(用户接入面)

**v5**:无(§07 设计 TUI)

**Flue 17 个 channel packages**:
- 国际:Discord / Slack / Teams / Telegram / WhatsApp / Messenger / Google Chat / Linear / Notion / GitHub / Zendesk / Intercom / Resend / Stripe / Shopify / Twilio
- 营销:Salesforce Marketing Cloud

**对比 Hermes**(34 平台):
- Hermes 更广(包括中国平台:Feishu / 钉钉 / 企微 / 微信 / QQ / Yuanbao)
- Flue 更深(每个 channel 是独立 npm package + blueprint + verified ingress)

**洞察**:Flue 与 Hermes 在 channel 数量上有差距,但 Flue 的**接入模式更工程化**(package + blueprint + 类型安全)。

#### 4.2.5 持久化抽象对比

**v5**:JSONL + SQLite + LanceDB(混合)

**Flue PersistenceAdapter**(8 种 database blueprint):
- libsql / mongodb / mysql / postgres / redis / supabase / turso / valkey

加上 SQL store 抽象层(`sql-agent-execution-store.ts` / `sql-run-store.ts` / `sql-persisted-chunk-store.ts` / `sql-storage.ts`),Flue 把**持久化作为可换实现**。

**洞察**:这是 v5 设计中**最严重的缺口** —— v5 假设 SQLite 单机,但 Flue 已证明 agent 系统可以跨 8 种数据库。v5 §04 §05 应**重做持久化抽象**。

#### 4.2.6 OpenTelemetry first-class

**v5**:无标准 observability,只有 message bus log

**Flue**:
- `@flue/opentelemetry` 独立 package
- README 列出 OTel + Braintrust + Sentry + 自定义 observer 4 种集成

**洞察**:OpenTelemetry 是工业可观测性标准。**v5 应直接借鉴**(零成本接 OTel,获得整个生态)。

#### 4.2.7 Workflow vs Agent 区分

**v5**:**无此区分** —— v5 的 4 级层次模型其实接近"agent",但没有显式"workflow"

**Flue**:
- **Agent** —— persistent session,autonomous,跨 prompt 保留 context
- **Workflow** —— `workflows/<name>.ts` exports `run(...)`,有 `runId`,**结构化自动化**,代码引导 agent reasoning 从输入到结果

这与 Anthropic "Building Effective Agents"(`compired_0619.md` §3.4)的 agent vs workflow 区分**完全一致**。Flue 实施了 Anthropic 哲学。

**洞察**:v5 应在 §03 加入 Workflow 概念,与 Goal/Plan 平行,作为"代码主导,LLM 辅助"的另一极。

#### 4.2.8 Compaction 工业化

**v5**:Belief 更新有 "lastConfirmedAt",但**无系统级 context compaction**

**Flue**:
- 默认 enabled:`reserveTokens: 20000` / `keepRecentTokens: 8000`
- 双触发:threshold + overflow
- auto-retry on overflow
- `deriveCompactionDefaults` 根据 active model 动态调整

**洞察**:**Compaction 是"唯一允许的 context mutation"**(Anthropic + Hermes + Flue 共识)。v5 没有此机制,导致长会话失控。

#### 4.2.9 Built-in 工具与 Claude Code 对齐

**v5**:抽象提及 Read/Write/Bash 等

**Flue**:**Read + Write + Edit + Bash + Grep + Glob + Task** —— 与 Anthropic Claude Code 工具 **几乎完全对齐**

**洞察**:这是 Anthropic Claude Code 工具范式的**TypeScript 工业标准**。v5 可以**直接采纳同一工具集**,获得 Claude Code 的全部 prompt engineering 收益(包括官方对这些工具的优化建议)。

#### 4.2.10 Subagent 反递归

**v5**:§05 允许递归 Planner

**Flue**(AGENTS.md):
> "When using `task` to delegate to subagents, you MUST include a notice that the subagent must not spawn its own subagents."

**洞察**:Flue 经过生产实战,**明确禁止 subagent 再 spawn**。这是控制成本的工程纪律。v5 应该考虑。

#### 4.2.11 Skill 系统对比

**v5**(设计):
- Skill 自动从成功 episode 提炼
- 元数据:applicableWhen / preconditions / steps / successCriteria / source
- 生命周期:experimental → stable → deprecated

**Flue**(已实施):
- Skill 是 `SKILL.md` 文件,**用户编写**(不是 agent 自动生成)
- 通过 `import skill from '../skills/X/SKILL.md' with { type: 'skill' }` 类型化导入
- `skill-frontmatter.ts` 解析 frontmatter
- 与 Anthropic Agent Skills 标准对齐
- 不强制生命周期(用户 git 管理)

**洞察**:
- v5 是"agent 自动学",Flue 是"开发者写"
- **不冲突,但目标不同**
- v5 应该兼容 Flue 的 SKILL.md 格式(便于交换)

#### 4.2.12 Review 哲学

**v5**:§05 Critic 持续评估 + recommendation 强制决策(continue/replan/escalate/abandon)

**Flue**(AGENTS.md):
> "Treat `review` task feedback as input, not requirements. The primary agent is responsible for deciding whether to act: require a concrete correctness or durability risk within the user's requested scope, supported by a clear failure scenario or violated invariant and relevant `file:line` evidence. Do not accept a reviewer's severity label, proposed fix, or scope expansion at face value, and do not make changes solely to satisfy repeated reviews."

**洞察**:**Flue 哲学是 v5 应深度反思的** —— v5 的 Critic 设计可能太"强势",会导致 agent 被无效 review 推着改。Flue 提出:**review 必须有 file:line 级证据 + concrete risk**。

#### 4.2.13 错误处理对比

**v5**:§07 4 级 riskLevel

**Flue**:
- `errors.ts` 集中定义所有 structured error class
- 强制:`instanceof` 检查 + structured fields 测试 + **error message 不是 API**
- 错误信息分两层:`details`(machine-readable)/ `dev`(开发者指导,filesystem paths)
- **caller-visible message 不能含 dev guidance**

**洞察**:v5 应直接采用 Flue 的结构化错误纪律 —— 错误信息分层是工程级最佳实践。

#### 4.2.14 测试哲学

**v5**:§08 评估有 emergence 曲线 + LLM-as-judge + A/B 对比

**Flue**(AGENTS.md):
- "Design tests from observable contracts, not implementation structure"
- "Do not add a regression test for every change"
- "Prefer explicit, self-contained `it()` blocks over deduplication"
- "Avoid extensive mocking, especially mocks of entire files"
- "Use `<package>/test/` for the intentional active suite and `<package>/test-legacy/` for archived tests"
- 命名:`describe('someFunction()')` + `it('X when Y')`
- **`apps/<X>/test-legacy/` 模式承认遗留测试**

**洞察**:v5 §08 没有"测试组织 + 不变量优于实现"哲学,应借鉴。

#### 4.2.15 Plans 是临时的

**v5**:Plan 是持久 first-class 实体(§01 §03)

**Flue**(AGENTS.md):
> "When writing new plans to disk, write them to `plans/` (gitignored intentionally) with a `YYYY-MM-DD` filename prefix."

**洞察**:Flue 把 plan 视为**过程,不是契约**。这与 v5 哲学**根本冲突**。

值得 v5 反思:**Plan 真的应该 first-class 持久吗?**Flue 的实践表明:plan 是用完即弃的脚手架,不是产物。v5 §03 可能过度结构化了。

#### 4.2.16 Agent profile 模式

**v5**:5 角色硬编码(planner/executor/critic/learner/human)

**Flue**:**`defineAgentProfile({...})` —— profile 是可复用、可命名、可作为 subagent 注入**:

```ts
const reviewer = defineAgentProfile({
  name: 'reviewer',
  model: 'anthropic/claude-sonnet-4-6',
  instructions: '...',
  tools: [...],
  subagents: [...],
});

// 然后在 agent 中:
session.task({ agent: 'reviewer', prompt: '...' });
```

**洞察**:Flue 的 profile 模式比 v5 的硬编码 5 角色**更灵活**。**v5 应将 5 角色重构为 profile**(planner profile / critic profile 等)。

---

## 五、当前现状对比(v5 / Flue / Hermes / Harness)

### 5.1 Flue 的现状

**成熟度**:**生产级框架**(有完整 CHANGELOG 69KB,~514 ts/js 文件,27 packages)

**信号**:
- `flueframework.com` 完整产品站(README 多处链接)
- `apps/docs` 完整 Docusaurus 文档 + `apps/www` 主页
- CHANGELOG 69KB —— 版本演进史长
- `.opencode`、`.agents`、`.flue` 等多个工程目录 —— 有清晰的开发工作流
- monorepo 使用 pnpm + turbo + biome + Vite + tsdown + vitest —— 工业级 JS 工程栈
- 多个 deploy target 已就绪(Node / Cloudflare Workers / GitHub Actions / GitLab CI / Daytona / Render)
- 9 个 sandbox blueprint 已存在(boxd / cloudflare / cloudflare-shell / daytona / e2b / exedev / islo / mirage / modal / vercel)
- 8 个 database blueprint 已存在
- 17 个 channel package 已发布
- 加入了 `apps/ecosystem-catalog.ts` —— **暗示有 marketplace / 生态目录**

**Flue 的"AI 立场"**:
- 与 Anthropic 哲学高度对齐("agents like Claude Code and Codex broke the mold")
- 默认 model:`anthropic/claude-sonnet-4-6`(README 例子)
- 内置工具集与 Claude Code 高度对齐(Read/Write/Edit/Bash/Grep/Glob)
- 把 Anthropic Skills 标准(SKILL.md)作为类型化 import

### 5.2 v5 的现状

详见 `compired_0619.md` §7.4、`compired_0619_2.md` §5.2、`compired_0619_3.md` §5.2。

**简言之**:Phase 0(设计完成),Day 1-90 落地路径未启动。

### 5.3 现状对比

| 维度 | v5 | Flue | Hermes | Harness OSS |
|------|----|----|----|----|
| 代码行数 | 0 | ~514 ts/js / 27 packages | ~114 万 Python | ~39 万 Go |
| 测试 | 0 | vitest(`packages/runtime/test/` + `test-legacy/`) | ~17000 tests | 大量 |
| 文档 | 10 篇设计 | AGENTS.md 8KB + Docusaurus + CHANGELOG 69KB | AGENTS.md 70KB + Docusaurus | README + dev 站 |
| 用户面 | 0 | HTTP routes + SDK + 17 channels | 34 平台 + Desktop + TUI + ACP | 5 IDE + Web |
| 多 sandbox | Docker 设计 | **12 种**(local + virtual + 10 remote) | 6 backends | Gitspace |
| 多 database | SQLite 设计 | **8 种** adapter | SQLite | Postgres/SQLite |
| 多 deploy | 单机 Python | **6 种**(Node/CF/GHA/GLCI/Daytona/Render) | 多平台脚本安装 | Docker/Helm |
| 模型支持 | 设计为多模型 | Pi-AI 抽象 + CF Workers AI + thinking 6 级 | 200+ 模型 / 多 adapter | 仅 claude-code |
| Compaction | 无 | **enabled by default + 双触发 + auto-retry** | 有(context_compressor.py) | 无 |
| 学习闭环 | 设计 4 类信号 | **无**(由用户在 instructions / skills 中体现) | Curator + agent-created skill | 无 |
| 持久 vs 临时 | 无 | **`runId` vs `dispatchId` 类型级区分** | 文档区分 | 状态机 |

---

## 六、未来演进对比

### 6.1 Flue 未来 1-2 年的演进信号

从 README / AGENTS.md / 代码可读出:

1. **Marketplace / Ecosystem catalog** — `apps/ecosystem-catalog.ts` 暗示有官方目录;blueprints 模式天然适合社区贡献
2. **更多 sandbox blueprints** — 现在 10 个,容易扩展(Modal Labs / RunPod / Brev / Lambda Labs 等)
3. **更多 channel packages** — 现在 17 个,未来可加(WeChat / DingTalk / Feishu 等中国平台,以及 Email / SMS / Voice)
4. **托管运行时(SaaS)** — `flueframework.com` 像产品站,可能演化出托管 deployment
5. **跨 Workflow / Agent 复合编排** — 现在两者并列,未来可能融合
6. **学习闭环引入** — 当前 Flue 没有学习闭环,但 SKILL.md 标准已经在位;未来可能加入"agent 自动改进 skill"机制
7. **Browser / Multimodal** — 当前 Flue 工具集纯文本,未来可能加 browser tool / multimodal
8. **更细的成本管控** — `usage.ts`(`addUsage` / `fromProviderUsage` 已存在)暗示成本治理在路上

**Flue 的演进哲学**(从 AGENTS.md 读出):
- "Prefer changes that simplify the system over narrow patches"
- "Do not expand into speculative redesign; call out meaningful user-facing behavior or migration tradeoffs"
- "Behavior contracts over snapshots" —— 反对锁定当前实现细节

### 6.2 v5 未来演进信号

详见 `compired_0619.md` §8.4、`compired_0619_2.md` §6.2、`compired_0619_3.md` §6.2。

### 6.3 四者融合趋势

```
2026(当前):
  Flue:   TypeScript harness framework,多 sandbox/database/deploy 生态
  Hermes: Python AI agent 产品,生产中,学习闭环成熟
  Harness: DevOps 平台 + AI 集成
  v5:     设计阶段

2027 预测:
  Flue × Hermes:学习闭环引入 Flue;Python ↔ TS 互通(SKILL.md 标准)
  Flue × Anthropic:Claude Agent SDK 与 Flue 互操作(两者都 cement "Claude Code 范式")
  v5:   Phase 1-3 落地,初步可工作
       ←─── 借鉴 Flue 的 Workflow / Operation / Turn 区分
       ←─── 借鉴 Flue 的 PersistenceAdapter / Sandbox blueprint 模式
       ←─── 借鉴 Flue 的 OpenTelemetry first-class

2028 外推:
  可能融合体:
  - Flue 的可编译多目标部署
  - Hermes 的学习闭环 + 34 平台
  - v5 的认知抽象(Belief / Critic)
  - Anthropic 的 prompt caching / Footprint Ladder
```

---

## 七、v5 相对 Flue 的优缺点

### 7.1 v5 仍有的独立价值地带(Flue 没有/弱的)

#### 7.1.1 Belief Store(显式认知层 first-class)

- v5 §04 把 Belief 作为 first-class:confidence / evidence / source / supersede / contradict
- Flue **完全没有这个概念** —— `session-history` 只是 message log
- Flue 的"context"是 messages + tools + skills,**没有"系统对世界的信念"显式建模**

**v5 独有价值**:同 `compired_0619_3.md` §7.1.1

#### 7.1.2 显式 Critic + Reflection 区分

- v5 §05 Critic 独立于 Planner
- Flue **没有 Critic 概念** —— review 通过 `task` 委派给 subagent,**且 AGENTS.md 明确"review 是 input,不是 requirement"**

**v5 独有价值**:决策树更显式可读(但 Flue 哲学认为这是过度结构化,值得反思)

#### 7.1.3 4 级层次任务模型(Goal/Subgoal/Plan/Action)

- Flue 的层次是**运行时层次**(Agent/Harness/Session/Operation/Turn),不是**认知层次**(目标分解)
- v5 的 4 级层次理论上更精细

**v5 独有价值**:适合复杂多阶段、长时间跨度任务

但**注意**:Flue 把 plans/ 放在 gitignored —— Flue 哲学不相信"持久 plan"有价值。这是 v5 应深度反思的(§4.2.15)

#### 7.1.4 4 类学习信号

- v5 §06 设计了 Skill / Reflection / Belief / Strategy 四种学习信号
- Flue **完全没有自动学习**(skill 是用户写的 .md 文件,由 git 管理)

**v5 独有价值**:同 `compired_0619_3.md` §7.1

#### 7.1.5 人类 root 编辑

- v5 §07 人类可任意编辑 belief / plan / goal
- Flue 没有这种概念 —— 用户通过 HTTP / SDK 与 agent 对话

**v5 独有价值**:研究 / 调试场景

#### 7.1.6 append-only 可重建性

- v5 §02 任意时刻可重建
- Flue 有 SQL stores,但**重建语义不是设计目标**

**v5 独有价值**:同前

### 7.2 v5 相对 Flue 的劣势(必须正视的)

#### 7.2.1 几乎所有"工程化的"能力 v5 都没有

详见 §5.3 表格。**v5 是设计,Flue 是生产框架**。

#### 7.2.2 没有 TypeScript / 类型安全

- v5 设计为 Python
- Flue 用 TypeScript + Valibot strict schema + import attributes —— **编译时捕获大量错误**
- Anthropic 官方 Agent SDK 也有 TypeScript 版本

**洞察**:这不是简单"选语言"问题。**类型系统对 agent 框架的工程质量影响巨大** —— Flue 通过 `with { type: 'skill' }` 把 SKILL.md 编译期校验,这种能力 Python 没有

#### 7.2.3 没有"compile to deployable artifact"

- v5 是运行时 Python
- Flue 通过 Vite build graph 把整个 agent 项目编译成单一可部署 artifact
- 这让 Cloudflare Workers / GitHub Actions 等纯静态运行时可用

**洞察**:**这是部署模式的代际差** —— v5 当前设计无法部署到 Cloudflare Workers / Edge runtimes

#### 7.2.4 没有 Compaction(context 工业化管理)

- v5 设计了 belief 衰减 + 3 层记忆 + 摘要
- 但没有 Flue 那种 **threshold + overflow 双触发 + auto-retry** 的工业级 compaction
- 没有 `reserveTokens` / `keepRecentTokens` / `deriveCompactionDefaults` 等具体参数

**洞察**:这是 v5 实施时**必须解决**的工程现实

#### 7.2.5 没有 PersistenceAdapter 抽象

- v5 假设 SQLite + LanceDB
- Flue **8 种 database** 通过 adapter 模式可换

**洞察**:v5 §04 §05 应**重做持久化层** —— 抽象成 `PersistenceAdapter` 接口

#### 7.2.6 没有 Sandbox 抽象

- v5 §05 SandboxedExecutor 是接口名,无具体实现
- Flue **10 种 remote sandbox**(boxd/cf/daytona/e2b/exedev/islo/mirage/modal/vercel/cf-shell)+ local + virtual

**洞察**:同 `compired_0619_3.md` §7.2 H-ENV-1,但 Flue 数量更多

#### 7.2.7 没有 OpenTelemetry first-class

- v5 §08 提到 metric 但**未集成 OTel**
- Flue 把 OTel 作为 first-class package

**洞察**:OTel 是行业可观测性标准,**接入零成本,收益巨大**

#### 7.2.8 没有 17 channel packages

- 同 `compired_0619_3.md` §7.2.8
- 但 Flue 的 channel 模式比 Hermes 更工程化(独立 package + blueprint + verified ingress)

#### 7.2.9 没有 dispatch vs run 类型级区分

- Flue:`runId` 属于 workflow,`dispatchId` 属于 agent inbound event,types 强制
- v5:没有这种区分

**洞察**:**类型级区分**比文档约定更强。v5 在落地时应直接采纳

#### 7.2.10 没有 Operation / Turn 区分

- Flue:`Operation` 是用户级调用(prompt/skill/task/shell),`Turn` 是底层 LLM round-trip
- v5:Action / Step 区分模糊

**洞察**:这是计费 / 限流 / 追踪的基础粒度。v5 缺这层抽象,会导致**成本不可控**

#### 7.2.11 没有 Workflow first-class

- Flue:Agent 与 Workflow 平行,代码可在两种范式间选择
- v5:只有 Goal/Plan 层次(类似 agent),没有 workflow

**洞察**:对应 Anthropic "Building Effective Agents" 哲学 —— agent vs workflow 是 Anthropic 官方区分。v5 应该补全

#### 7.2.12 没有 Subagent toolset 限制(reproducibility)

- Flue:子 agent 不能再 spawn 子 agent(明文)
- v5:递归 Planner 允许

**洞察**:Flue 的限制是生产经验

#### 7.2.13 没有 thinking level 类型化

- Flue:`thinkingLevel: off | minimal | low | medium | high | xhigh`(6 级)
- v5:未明确

**洞察**:Anthropic extended thinking 标准化,Flue 把它类型化

#### 7.2.14 没有 Blueprint 模式

- Flue 独有创新:`flue add` 返回 markdown 给 AI coding agent 让它编辑用户项目
- v5 没有这种生态扩展机制

**洞察**:Blueprint 是**agent-native package manager 的雏形**,可能成为行业标准。v5 应考虑借鉴

#### 7.2.15 没有结构化错误层

- Flue:`errors.ts` 集中,`instanceof` + structured fields,message **不是 API**
- v5 §07 提了 audit 但没有结构化错误约定

**洞察**:工程基础设施缺失

#### 7.2.16 没有 review-as-input 哲学

- Flue 明确:**review 是输入,不是要求**;反对"被 review 推着改"
- v5 §05 Critic recommendation 是强制路径(continue/replan/escalate/abandon)

**洞察**:Flue 哲学更成熟。**v5 §05 Critic 设计应被反思** —— 把 Critic 输出降级为"建议",而非"指令"

### 7.3 Flue 相对 v5 的劣势(罕见反向场景)

客观列出:

1. **没有显式 Belief / Critic / Reflection** —— Flue 隐含在 conversation history 中
2. **没有"可重建到任意时刻"** —— Flue 有 SQL stores 但语义不同
3. **没有"4 级任务认知层次"** —— Flue 是平的 session.prompt 系列
4. **没有自动学习** —— Skill 由用户 git 管理
5. **没有"涌现"目标** —— Flue 不追求 emergence,只追求"工程化 deploy autonomous agent"

**这些是 v5 的真正独立价值** —— 但同 `compired_0619_3.md` §7.3 的结论,**v5 必须先做到 Flue 的工程成熟度**,才能让独立价值发挥出来。

---

## 八、v5 可借鉴的能力清单(逐项)

格式同前三份文档。

### 8.1 来自 Flue 抽象层的可借鉴能力

#### F-ABS-1:Agent profile 模式(取代硬编码 5 角色)

- **来源**:`packages/runtime/src/agent-definition.ts` `defineAgentProfile()` + Valibot 校验
- **能力**:可复用、可命名、可作为 subagent 注入的 agent 定义
- **v5 当前**:**部分**。v5 §05 5 角色硬编码
- **收益**:v5 用户可定义自己的 critic / planner / specialist
- **成本**:`defineAgentProfile` Python 等价物 + schema 校验,< 500 行
- **优先级**:**P0**
- **落地位置**:v5 §05 重构

#### F-ABS-2:Agent / Harness / Session / Operation / Turn 5 级运行时区分

- **来源**:AGENTS.md Terminology 章节
- **能力**:每个层级有清晰职责和命名约定;agents 有 names / instances 有 ids / harnesses 和 sessions 有 names / operations 有生成 ids
- **v5 当前**:**完全缺失**。v5 概念混杂
- **收益**:计费 / 限流 / 追踪粒度清晰
- **成本**:文档约定 + 接口签名调整,< 300 行
- **优先级**:**P0**
- **落地位置**:v5 §01 §05

#### F-ABS-3:Workflow vs Agent 平行区分

- **来源**:AGENTS.md Terminology
- **能力**:`agents/` 是 autonomous,`workflows/` 是 code-driven
- **v5 当前**:无
- **收益**:对应 Anthropic 官方哲学;用户可选合适范式
- **成本**:在 v5 §03 加 Workflow 概念,< 500 行
- **优先级**:**P0**
- **落地位置**:v5 §03

#### F-ABS-4:`run(runId)` vs `dispatchId` 类型级区分

- **来源**:AGENTS.md 第一段
- **能力**:run 只属于 workflow,dispatch 只属于 agent inbound event
- **v5 当前**:无
- **收益**:类型安全;不会混淆 workflow run 与 agent prompt
- **成本**:< 100 行 schema
- **优先级**:**P0**
- **落地位置**:v5 §02

#### F-ABS-5:Thinking level 类型化(6 级)

- **来源**:`agent-definition.ts` VALID_THINKING_LEVELS
- **能力**:`off | minimal | low | medium | high | xhigh`
- **v5 当前**:**无**
- **收益**:Anthropic extended thinking 标准化
- **成本**:< 50 行
- **优先级**:**P1**

### 8.2 来自 Flue 持久化/抽象层的可借鉴能力

#### F-PERSIST-1:PersistenceAdapter 抽象

- **来源**:`packages/runtime/src/sql-*.ts` + 8 个 database blueprint
- **能力**:同一 adapter 接口,多 backend(libsql/mongodb/mysql/postgres/redis/supabase/turso/valkey)
- **v5 当前**:**完全缺失**。v5 假设 SQLite + LanceDB
- **收益**:v5 立即获得 8 种生产 database 选项
- **成本**:接口设计 + 1-2 个 adapter 实现 + 文档,< 1000 行
- **优先级**:**P0 ★高★**
- **落地位置**:v5 §04 重做

#### F-PERSIST-2:Sandbox 抽象(10 个 remote adapter)

- **来源**:`packages/runtime/src/sandbox.ts` + 10 个 sandbox blueprint
- **能力**:统一接口 + 10 种 remote backend(boxd/cf/cf-shell/daytona/e2b/exedev/islo/mirage/modal/vercel)+ local + virtual
- **v5 当前**:**部分**。v5 §05 SandboxedExecutor 抽象,无具体实现
- **收益**:v5 立即获得 12 种 sandbox
- **成本**:接口 + 1-2 个实现,< 800 行
- **优先级**:**P0 ★高★**
- **落地位置**:v5 §05

#### F-PERSIST-3:Persisted images / chunks

- **来源**:`persisted-images.ts` + `persisted-image-placement.ts` + `sql-persisted-chunk-store.ts`
- **能力**:多模态附件、流式响应 chunk 持久化
- **v5 当前**:**完全缺失**
- **收益**:支持图片输入 / 流式响应回放
- **成本**:< 600 行
- **优先级**:**P1**

### 8.3 来自 Flue Context 管理的可借鉴能力

#### F-CTX-1:Context Compaction(threshold + overflow 双触发)

- **来源**:`packages/runtime/src/compaction.ts`
- **能力**:`reserveTokens: 20000` / `keepRecentTokens: 8000` 默认;threshold 触发 compact,overflow 触发 compact + auto-retry
- **v5 当前**:**完全缺失**
- **收益**:长会话不爆炸;**与 prompt caching 一致(唯一允许的 context mutation)**
- **成本**:< 500 行
- **优先级**:**P0 ★最高★**
- **落地位置**:v5 §02 / §04

#### F-CTX-2:`deriveCompactionDefaults` 根据模型动态调整

- **来源**:`compaction.ts` 注释
- **能力**:根据 active model 元数据动态调整 headroom,不固定 Sonnet-size
- **v5 当前**:无
- **收益**:多模型场景下 compaction 阈值合适
- **成本**:< 100 行
- **优先级**:**P0**
- **落地位置**:v5 §02

#### F-CTX-3:Session env discovery

- **来源**:`context.ts` `discoverSessionContext` + `isWorkspaceSkill` + `skillsDirIn`
- **能力**:自动发现 session 的 workspace / cwd / 可用 skills
- **v5 当前**:**部分**(v5 §05 提及但未具体设计)
- **收益**:用户不需手动注册所有 skill
- **成本**:< 300 行
- **优先级**:**P1**

### 8.4 来自 Flue 工具/MCP 层的可借鉴能力

#### F-TOOL-1:与 Claude Code 对齐的 6 个 built-in tool

- **来源**:`agent.ts` `createTools()`:Read / Write / Edit / Bash / Grep / Glob
- **能力**:Anthropic Claude Code 工具范式的工业标准实现
- **v5 当前**:**部分**(v5 §05 §10 提及 Read/Write/Bash 等)
- **收益**:可借鉴 Anthropic 的 prompt engineering 投入
- **成本**:< 800 行(6 个工具实现)
- **优先级**:**P0**
- **落地位置**:v5 §05

#### F-TOOL-2:工具边界值硬编码

- **来源**:`agent.ts` MAX_READ_LINES / MAX_READ_BYTES / MAX_GREP_MATCHES / MAX_GREP_LINE_LENGTH / MAX_GLOB_RESULTS / BASE64_READ_LINE_LENGTH
- **能力**:每个工具都有清晰的输出上限,防失控
- **v5 当前**:无
- **收益**:防 context 爆炸
- **成本**:< 30 行
- **优先级**:**P0**
- **落地位置**:v5 §05

#### F-TOOL-3:Task tool(subagent delegation)+ 反递归

- **来源**:`agent.ts` `createTaskTool` + AGENTS.md "subagent must not spawn its own subagents"
- **能力**:`task` 工具是 first-class subagent 入口;**禁止 subagent 再 spawn**
- **v5 当前**:**部分**(v5 §05 允许递归)
- **收益**:防失控成本
- **成本**:< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §05

#### F-TOOL-4:MCP first-class

- **来源**:`packages/runtime/src/mcp.ts`
- **能力**:MCP 集成是 first-class runtime 能力,不是 plugin
- **v5 当前**:**未明确**(v5 §09 提及 MCP 但未具体集成)
- **收益**:同 `compired_0619.md` B-HE-8
- **成本**:< 400 行
- **优先级**:**P0**
- **落地位置**:v5 §05

#### F-TOOL-5:Tool entrypoint / schema 分层

- **来源**:`tool-entrypoint.ts` + `tool-schema.ts` + `tool-types.ts`
- **能力**:工具入口、schema、类型三件分离
- **v5 当前**:**部分**
- **收益**:工具开发者写一个文件,自动生成所有需要的部分
- **成本**:< 300 行
- **优先级**:**P1**

### 8.5 来自 Flue 部署 / 运行时层的可借鉴能力

#### F-DEPLOY-1:Compile-to-artifact 模式

- **来源**:AGENTS.md "compiled into deployable server artifacts" + Vite build graph
- **能力**:整个 agent 项目编译成单一可部署 artifact;支持 Cloudflare Workers / GitHub Actions 等纯静态运行时
- **v5 当前**:**完全缺失**。v5 是运行时 Python
- **收益**:部署到 edge / serverless 运行时
- **成本**:Python 等价物较难(Python 不像 TS 有静态编译),可考虑用 PyInstaller / Nuitka 或重做架构
- **优先级**:**P2**(需评估 Python 限制)

#### F-DEPLOY-2:多 deploy target

- **来源**:README 6 个目标
- **能力**:Node / Cloudflare / GitHub Actions / GitLab CI / Daytona / Render 都能跑
- **v5 当前**:单机 Python
- **收益**:用户选合适部署环境
- **成本**:每个 target 1-2 周
- **优先级**:**P1**

#### F-DEPLOY-3:Cloudflare Durable Objects 注册表模式

- **来源**:`runtime/cloudflare/registry-do.ts` + `registry-ops.ts` + `registry-router.ts`
- **能力**:用 DO 作为 agent instance registry,支持 sticky routing
- **v5 当前**:无
- **收益**:Cloudflare 场景下的高可用 agent
- **成本**:Cloudflare-specific,< 800 行
- **优先级**:**P2**

#### F-DEPLOY-4:Cloudflare-specific sandbox(CF Workers shell)

- **来源**:`runtime/cloudflare/cf-sandbox.ts` + blueprints `sandbox--cloudflare.md` / `sandbox--cloudflare-shell.md`
- **能力**:CF Workers 内嵌 sandbox + 外部 CF shell
- **v5 当前**:无
- **收益**:edge agent 可用
- **成本**:CF-specific
- **优先级**:**P2**

### 8.6 来自 Flue 生态 / 接入面的可借鉴能力

#### F-ECO-1:Blueprint 模式(agent-native package manager)

- **来源**:`blueprints/` + AGENTS.md
- **能力**:`flue add <kind> <name>` 返回 markdown 实现指南给 AI coding agent,让它编辑用户项目
- **v5 当前**:**完全缺失**
- **收益**:用户用 Claude Code 等就能扩展 v5,**不需要 v5 自己维护 npm 包**
- **成本**:CLI 命令 + blueprint 标准 + 至少 5-10 个起步 blueprint,< 1500 行
- **优先级**:**P0 ★极高★**(可能是 v5 最有价值的借鉴)
- **落地位置**:新增 v5 §11 blueprints

#### F-ECO-2:17 个 channel adapters 模式

- **来源**:`packages/{discord,slack,teams,telegram,...}/`
- **能力**:每个 channel 是独立 package + verified provider ingress + client + 应用拥有的 tools
- **v5 当前**:无
- **收益**:多平台接入
- **成本**:每个 channel 1-2 周
- **优先级**:**P1**(早期 1-2 个,后续社区扩展)

#### F-ECO-3:HTTP route handler 模式

- **来源**:README 例子 `export const route: AgentRouteHandler = async (_c, next) => next();`
- **能力**:Agent 通过 HTTP route 暴露,可在 `_c, next` 中加 auth / rate limit / logging
- **v5 当前**:无
- **收益**:agent over HTTP 标准化
- **成本**:< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §07

#### F-ECO-4:Client SDK(`@flue/sdk`)

- **来源**:`packages/sdk/`
- **能力**:消费已部署 agents / workflows 的 client SDK
- **v5 当前**:无
- **收益**:用户应用可以从 frontend 调 v5 agent
- **成本**:< 500 行 Python(也可生成 TS / JS)
- **优先级**:**P1**

#### F-ECO-5:React 集成

- **来源**:`packages/react/`
- **能力**:`<FlueChat />` 等 React 组件
- **v5 当前**:无
- **收益**:Frontend 开发者快速集成
- **成本**:< 600 行
- **优先级**:**P2**

### 8.7 来自 Flue 工程纪律的可借鉴能力

#### F-ENG-1:Structured error classes

- **来源**:`errors.ts` + AGENTS.md "Errors" 章节
- **能力**:`instanceof` + structured `details` + 开发者 `dev` 字段;**error message 不是 API**
- **v5 当前**:**完全缺失**
- **收益**:错误处理标准化;测试稳定
- **成本**:< 300 行 + 全 codebase 改写
- **优先级**:**P0**
- **落地位置**:v5 §02 / §07

#### F-ENG-2:Observable contracts 测试哲学

- **来源**:AGENTS.md Testing 章节
- **能力**:测试断言不变量,不锁定实现;反对 mock 整个文件;`describe('SomeManager') / it('X when Y')` 命名
- **v5 当前**:**未明确**
- **收益**:测试不脆;refactor 不破测试
- **成本**:0(约定)
- **优先级**:**P0**
- **落地位置**:v5 §08

#### F-ENG-3:"No regression test for every change"

- **来源**:AGENTS.md
- **能力**:加测试前问"reasonable suite from scratch would protect this?";"Every test makes a behavior harder to change before 1.0"
- **v5 当前**:倾向"全面 metric"
- **收益**:测试规模可控
- **成本**:0(约定)
- **优先级**:**P1**

#### F-ENG-4:`apps/<X>/test/` vs `test-legacy/` 分层

- **来源**:AGENTS.md
- **能力**:active suite 与 archived 物理分离
- **v5 当前**:无
- **收益**:legacy 测试不污染主线
- **成本**:0(目录约定)
- **优先级**:**P1**

#### F-ENG-5:Review-as-input(不是 requirement)

- **来源**:AGENTS.md 长段
- **能力**:reviewer 必须给出 file:line 证据 + concrete risk + violated invariant 才接受;**反对 "为满足 review 而改"**
- **v5 当前**:**完全相反**(v5 §05 Critic recommendation 是强制路径)
- **收益**:Agent 不被无效 review 推着改
- **成本**:重构 v5 §05 Critic 模型,< 200 行
- **优先级**:**P0 ★高★**
- **落地位置**:v5 §05 重构

#### F-ENG-6:`plans/` gitignored(plan 是过程)

- **来源**:AGENTS.md
- **能力**:plan 写入 gitignored 目录,YYYY-MM-DD 前缀
- **v5 当前**:**根本冲突**(v5 把 Plan 视为持久 first-class 实体)
- **收益**:plan 不污染历史;简化数据模型
- **成本**:需 reconsider v5 §01 §03
- **优先级**:**P1**(值得反思,不一定立即采纳)

#### F-ENG-7:Profile-validation with Valibot strict schema

- **来源**:`agent-definition.ts` 用 Valibot `v.strictObject({}, (issue) => ...)`
- **能力**:profile 配置强 schema 校验,未知字段直接报错
- **v5 当前**:**无**
- **收益**:配置错误启动时即发现
- **成本**:< 200 行(Python 用 Pydantic v2 strict mode)
- **优先级**:**P0**
- **落地位置**:v5 §02 §03 §05

### 8.8 来自 Flue 工具链 / 工程的可借鉴能力

#### F-TOOLING-1:OpenTelemetry first-class

- **来源**:`packages/opentelemetry/`
- **能力**:tracing 标准化,可对接 Honeycomb / Jaeger / Tempo / Datadog 等
- **v5 当前**:**无**
- **收益**:工业级可观测性,生态最大
- **成本**:< 400 行
- **优先级**:**P0 ★高★**
- **落地位置**:v5 §08

#### F-TOOLING-2:Braintrust + Sentry + Vitest-evals 集成

- **来源**:3 个 tooling blueprint
- **能力**:eval 平台 / 错误监控 / 测试套
- **v5 当前**:无
- **收益**:vendor lock 风险低,生态广
- **成本**:adapter 每个 < 200 行
- **优先级**:**P1**

#### F-TOOLING-3:`flue add` / `flue update` CLI 模式

- **来源**:`packages/cli/` + `blueprints/README.md`
- **能力**:CLI 命令从远端获取 blueprint 给本地 coding agent
- **v5 当前**:无
- **收益**:v5 的生态扩展机制
- **成本**:< 500 行
- **优先级**:**P0**
- **落地位置**:配套 F-ECO-1

#### F-TOOLING-4:CHANGELOG-as-code 文化

- **来源**:`CHANGELOG.md`(69KB)
- **能力**:每个版本有详细 changelog;**release notes 不是 git log**
- **v5 当前**:无
- **收益**:用户清楚升级影响
- **成本**:0(约定)
- **优先级**:**P1**

#### F-TOOLING-5:Biome + tsdown + Vitest + Vite

- **来源**:配置文件
- **能力**:现代 JS 工具链(format + bundle + test + build)
- **v5 当前**:Python 工具链(ruff / pytest / hatch)
- **收益**:N/A(语言不同)
- **优先级**:N/A

#### F-TOOLING-6:`apps/ecosystem-catalog.ts`

- **来源**:`apps/ecosystem-catalog.ts`
- **能力**:Marketplace / 生态目录(从 blueprints 自动生成?)
- **v5 当前**:无
- **收益**:发现机制
- **成本**:< 200 行
- **优先级**:**P2**

### 8.9 借鉴清单优先级汇总

| 优先级 | 编号 | 能力 | 类型 |
|--------|------|------|------|
| **P0 ★最高★** | F-CTX-1 | Context Compaction(双触发 + auto-retry) | Context |
| **P0 ★极高★** | F-ECO-1 | Blueprint 模式(agent-native pkg manager) | 生态 |
| **P0 ★高★** | F-PERSIST-1 | PersistenceAdapter 8 backend | 持久化 |
| **P0 ★高★** | F-PERSIST-2 | Sandbox 12 种 backend | Sandbox |
| **P0 ★高★** | F-ENG-5 | Review-as-input | 哲学 |
| **P0 ★高★** | F-TOOLING-1 | OpenTelemetry first-class | 可观察 |
| **P0** | F-ABS-1 | Agent profile 模式 | 抽象 |
| **P0** | F-ABS-2 | 5 级运行时区分 | 抽象 |
| **P0** | F-ABS-3 | Workflow vs Agent 平行 | 抽象 |
| **P0** | F-ABS-4 | run/dispatch 类型级区分 | 抽象 |
| **P0** | F-CTX-2 | deriveCompactionDefaults | Context |
| **P0** | F-TOOL-1 | Claude Code 对齐 6 工具 | 工具 |
| **P0** | F-TOOL-2 | 工具边界值 | 工具 |
| **P0** | F-TOOL-3 | Task + 反递归 | 多 agent |
| **P0** | F-TOOL-4 | MCP first-class | 工具 |
| **P0** | F-ECO-3 | HTTP route handler | 接入 |
| **P0** | F-ENG-1 | Structured error classes | 工程 |
| **P0** | F-ENG-2 | Observable contracts | 测试 |
| **P0** | F-ENG-7 | Valibot strict schema(Pydantic) | 工程 |
| **P0** | F-TOOLING-3 | flue add 等价物 | 生态工具 |
| P1 | F-ABS-5 | thinking level 6 级 | 抽象 |
| P1 | F-PERSIST-3 | Persisted images/chunks | 多模态 |
| P1 | F-CTX-3 | Session env discovery | Context |
| P1 | F-TOOL-5 | Tool entrypoint/schema 分层 | 工具 |
| P1 | F-DEPLOY-2 | 多 deploy target | 部署 |
| P1 | F-ECO-2 | 17 channel 模式 | 接入 |
| P1 | F-ECO-4 | Client SDK | SDK |
| P1 | F-ENG-3 | No regression test for every change | 测试 |
| P1 | F-ENG-4 | test/ vs test-legacy/ | 测试 |
| P1 | F-ENG-6 | plans/ gitignored | 哲学 |
| P1 | F-TOOLING-2 | Braintrust+Sentry+Vitest-evals | tooling |
| P1 | F-TOOLING-4 | CHANGELOG-as-code | 文化 |
| P2 | F-DEPLOY-1 | Compile-to-artifact(Python 限制) | 部署 |
| P2 | F-DEPLOY-3 | CF Durable Objects 注册表 | CF-specific |
| P2 | F-DEPLOY-4 | CF Workers sandbox | CF-specific |
| P2 | F-ECO-5 | React 集成 | 前端 |
| P2 | F-TOOLING-6 | ecosystem-catalog | 生态 |

**总计**:**P0 20 项,P1 12 项,P2 5 项,合计 37 项**。

**最关键的 5 项**(若 v5 只能做 5 件事):
1. **F-CTX-1 Context Compaction** —— 长会话稳定性的基石
2. **F-ECO-1 Blueprint 模式** —— v5 生态扩展的最优解(可能是 Flue 最有价值的设计)
3. **F-PERSIST-1+2 PersistenceAdapter + Sandbox 抽象** —— 解决 v5 "单机 SQLite + Docker" 假设
4. **F-ENG-5 Review-as-input** —— 重新设计 v5 §05 Critic,避免被无效 review 推着改
5. **F-TOOLING-1 OpenTelemetry first-class** —— 立即可用的工业级可观测性

---

## 九、结论与建议

### 9.1 三句话总结

1. **Flue 是 Anthropic "Harness Engineering" 概念的工业级 TypeScript 实施**。它把 v5 §02 §05 §07 §09 的多数工程承诺**做成了**类型安全、可编译、多目标部署的产品。**v5 在 harness 维度上被 Flue 全方位领先**。

2. **Flue 的真正独立创新是 Blueprint 模式** —— `flue add` 返回 markdown 给 AI coding agent 让它编辑用户项目,**不是 npm install**。这是 agent-native package manager 的雏形。**v5 应优先借鉴这个**(P0 ★极高★)。

3. **v5 仍有 6 项独立价值地带**(§7.1):Belief / Critic / Reflection / 4 级层次 / 学习闭环 / append-only 可重建 / 人类 root 编辑。**但 v5 必须先达到 Flue 的工程成熟度**,这些独立价值才能发挥。

### 9.2 给 v5 实施的具体建议

#### Phase 0(设计阶段回写)— **必须在写第一行代码前做**

参考 `compired_0619_3.md` §9.2 Phase 0 已经提的内容,**加上**:
- §02 加入 **Compaction 不变量**(F-CTX-1)+ **Workflow vs Agent 平行区分**(F-ABS-3)+ **run vs dispatch 区分**(F-ABS-4)
- §04 重做为 **PersistenceAdapter 抽象**(F-PERSIST-1)
- §05 重做为:
  - **Agent profile 模式取代硬编码 5 角色**(F-ABS-1)
  - **5 级运行时区分**(F-ABS-2)
  - **Sandbox 抽象 + 至少 2 个 adapter**(F-PERSIST-2)
  - **6 个 built-in tool 与 Claude Code 对齐**(F-TOOL-1)
  - **Task tool + 反递归**(F-TOOL-3)
  - **Critic 改为 review-as-input,降级建议**(F-ENG-5)
- §07 加入 **HTTP route handler 模式**(F-ECO-3)
- §08 重做为:
  - **Observable contracts 测试哲学**(F-ENG-2)
  - **OpenTelemetry first-class**(F-TOOLING-1)
- §09 加入:
  - **Blueprint 模式**(F-ECO-1)
  - **Structured error classes**(F-ENG-1)
  - **Pydantic strict schema**(F-ENG-7 等价物)

预计 v5 设计文档**改动 50-60%**。这是必须的前置工作。

#### Phase 1-3 调整

参考 `compired_0619_3.md` §9.2,但**优先级重排**:
- **Phase 1**:Microkernel + Profile + Tools + Compaction + 2 个 Sandbox adapter + OpenTelemetry + Structured errors
- **Phase 2**:Workflow vs Agent + Subagent (Task tool) + Persistence adapter 2 个 + Blueprint CLI 骨架
- **Phase 3**:学习闭环(v5 独有)+ Belief Store(v5 独有)+ HTTP + 第 1 个 channel(如 Slack)

#### Phase 4 调整(新增)— 工业化

- 更多 sandbox adapter
- 更多 channel adapter
- Blueprint 公共目录
- Client SDK

#### Phase 5 调整(新增)— 学习闭环 + 多 agent + 多模型

- v5 独有价值(Belief / Critic / Reflection / 4 类学习信号)

### 9.3 给 v5 的"避免陷阱"建议

#### 9.3.1 不要把 v5 设计成"Flue 的 Python 版"

v5 的独立价值在 §7.1 的 6 项,**不在 harness 工程**(那是 Flue 已经赢的领域)。v5 应:
- **借鉴** Flue 的 harness 工程(直接抄架构)
- **专注**自己的认知抽象(Belief / Critic / 学习闭环)

#### 9.3.2 不要重新设计 Sandbox / PersistenceAdapter

Flue 的设计经过生产验证,**直接照搬接口**。Python 等价实现工作量不大。

#### 9.3.3 不要忽视 Compaction

v5 设计 belief 衰减 + episodic memory 衰减,但**完全没有 message-level compaction**。这是工程基础设施缺失。直接照搬 Flue 模式。

#### 9.3.4 不要让 Critic 成为"决策者"

Flue 的 `review-as-input` 哲学是生产经验。v5 §05 Critic 设计成"continue/replan/escalate/abandon 四种 recommendation 强制决策" —— 应改为**Critic 输出是 input**,Planner 自主决定是否采纳(需要 file:line 证据 + concrete risk)。

#### 9.3.5 不要重做 Blueprint —— 应深度借鉴 Flue 的设计

Blueprint 模式是 Flue 最大创新。v5 应:
- 采用相同的 4-kind 分类(sandbox / channel / database / tooling)
- 采用相同的 frontmatter 标准(JSON)
- 采用 `<kind>--<name>.md` 命名
- 也用 markdown 给 coding agent

考虑直接**兼容 Flue blueprint 格式** —— 用户的 blueprint 可在 v5 和 Flue 间共享。

#### 9.3.6 不要忽视 Workflow

`compired_0619.md` §3.4 已强调 Anthropic 哲学的 agent vs workflow 区分。Flue 把它做成 first-class。v5 必须补这层。

#### 9.3.7 不要把 plan 持久化

Flue 实践:plans 是 gitignored,YYYY-MM-DD 文件名 —— **plan 是过程,不是契约**。v5 应深度反思 §01 §03 把 Plan 作为 first-class 持久实体的决定。

### 9.4 给读者的最终判断

| 你想做什么 | 选哪个 |
|-----------|--------|
| 立即用 TS 构建可部署 agent | **Flue** |
| 立即用一个生产级 self-improving AI agent(终端用户) | **Hermes** |
| 给团队装 AI 集成到 DevOps | **Harness OSS** |
| 探索 AI 涌现 / 认知建模 / Belief Store | **v5** |
| 想让 v5 落地为产品 | **v5 + 借鉴 Flue 的 harness 工程 + 借鉴 Hermes 的学习闭环 + 借鉴 Harness 的基础设施** |
| 想让 Flue 有学习闭环 | 给 Flue 写 plugin / blueprint(他们的设计允许) |

**最关键的判断**:

> Flue 是 v5 在"**harness 工程**"维度上**最该研究的参照实现**,因为它:
> - 把 Anthropic Harness Engineering 概念**类型化**
> - 把 Anthropic Claude Code 工具集**工业标准化**
> - 用 **Blueprint 模式**解决了 agent 框架的生态扩展问题(可能是 2026 年最重要的设计创新)
> - 把 **Compaction** 工程化(threshold + overflow + auto-retry)
>
> v5 不应试图"打败 Flue 的 harness" —— 应该:
> - **借鉴** Flue 的全部工程实现(P0 20 项)
> - **保留并强化** v5 §7.1 的 6 项独立价值(Belief / Critic / 4 级层次 / 学习闭环 / 可重建 / root 编辑)
> - **兼容** Flue 的 Blueprint / SKILL.md / 工具命名等开放标准 —— 加入生态而不是隔离
>
> 把 Flue 当对手,v5 会输得很惨。把 Flue 当 reference implementation,v5 才能在自己的价值地带跑出真正的差异化。

### 9.5 与前三份文档的统一结论

**v5 实施的"最优路径"**:

```
1. 借鉴 compired_0619.md(Anthropic 三范式)的工程纪律
       —— Prompt Engineering + Loop Engineering 13 项 P0
2. 借鉴 compired_0619_2.md(Harness OSS)的工业基础设施
       —— events / pubsub / job / lock / audit / migration 10 项 P0
3. 借鉴 compired_0619_3.md(Hermes)的学习闭环 + 工程纪律
       —— Cache sacred + Curator + MemoryProvider + Footprint Ladder 25 项 P0
4. 借鉴 compired_0619_4.md(Flue,本文)的 harness 抽象 + 生态机制
       —— Compaction + Blueprint + PersistenceAdapter + Sandbox 20 项 P0
5. 集中火力强化 v5 独有的认知抽象
       —— Belief / Critic / Reflection / 4 级层次 / 学习曲线
```

**P0 合计**:13 + 10 + 25 + 20 = **68 项 P0 借鉴**(部分重叠)。

**v5 真正独有的价值地带**:
- Belief 显式认知层
- Critic + Reflection 显式分离(但需重设计为 input,不是 requirement)
- 4 级任务认知层次(但应平行 Workflow 范式)
- 4 类学习信号(借鉴 Hermes Curator 实现)
- append-only 可重建
- 人类 root 编辑

---

## 附录 A:本文档使用的 flue-main 关键文件清单

| 编号 | 文件 / 目录 | 用途 |
|------|-----------|------|
| F-A1 | `README.md`(5KB) | 产品定位 + 6 deploy target + packages 概览 |
| F-A2 | `AGENTS.md`(8KB) | 开发指南 + Terminology + Errors + Testing + Plans 哲学 |
| F-A3 | `CHANGELOG.md`(69KB) | 版本演进史 |
| F-A4 | `LICENSE`(11KB) | 协议 |
| F-A5 | `packages/runtime/src/`(40+ 文件) | Runtime 内部架构 |
| F-A6 | `packages/runtime/src/agent.ts` | createTools + 6 个 built-in tool + 边界值 |
| F-A7 | `packages/runtime/src/agent-definition.ts` | defineAgentProfile + createAgent + Valibot |
| F-A8 | `packages/runtime/src/harness.ts` | Harness class |
| F-A9 | `packages/runtime/src/session.ts` | Session class + durability |
| F-A10 | `packages/runtime/src/compaction.ts` | Compaction 双触发 + auto-retry |
| F-A11 | `packages/runtime/src/sandbox.ts` | Sandbox 抽象 |
| F-A12 | `packages/runtime/src/sql-*.ts` | SQL 持久化层 |
| F-A13 | `packages/runtime/src/mcp.ts` | MCP first-class |
| F-A14 | `packages/runtime/src/errors.ts` | Structured error classes |
| F-A15 | `packages/runtime/src/runtime/`(13 文件) | dispatch + events + flue-app + handlers |
| F-A16 | `packages/runtime/src/node/`(6 文件) | Node deploy target |
| F-A17 | `packages/runtime/src/cloudflare/`(13 文件) | Cloudflare deploy target + DO 注册表 |
| F-A18 | `blueprints/`(45 个 .md) | 4-kind blueprint 体系 |
| F-A19 | `blueprints/README.md` | Blueprint 标准 |
| F-A20 | `packages/{cli,sdk,opentelemetry,postgres,react}/` | 核心 5 package |
| F-A21 | `packages/{libsql,mongodb,mysql,redis}/` | Database 5 adapter |
| F-A22 | `packages/{discord,slack,teams,...,17 个}/` | Channel adapters |
| F-A23 | `examples/`(27 个) | 集成示例 |
| F-A24 | `apps/docs/` + `apps/www/` | 文档站 + 主页 |
| F-A25 | `apps/ecosystem-catalog.ts` | 生态目录(暗示 marketplace) |
| F-A26 | `pnpm-workspace.yaml` + `turbo.jsonc` + `biome.jsonc` | 工具链配置 |

## 附录 B:本文档的局限性声明

1. **未读 `apps/docs` 完整文档** —— Docusaurus 站点可能有 AGENTS.md 未覆盖的部分
2. **未跑通 Flue** —— 基于代码 + AGENTS.md 阅读,未实际 `pnpm create flue-app`
3. **未读完整 `cli.py` 等价物**(`packages/cli/src/`)—— CLI 内部细节可能有遗漏
4. **未读所有 27 个 package 源码** —— channel adapters 与 database adapters 的具体实现细节未深入
5. **`@earendil-works/pi-agent-core` 与 `pi-ai`** 是外部依赖,未读其源 —— Flue 的 Turn 级行为依赖这两个包
6. **未对比 Flue 商业版 / SaaS** —— 如果 flueframework.com 有托管服务,可能有额外能力
7. **截至文档生成时,Flue 主分支可能进一步演进** —— CHANGELOG 显示活跃迭代
8. **v5 仍是设计阶段** —— Phase 1-3 实施时可能修订对比结论

## 附录 C:与 compired_0619.md / _2.md / _3.md 的关系

| 文档 | 对比对象 | 范围 |
|------|---------|------|
| `compired_0619.md` | v5 vs. Anthropic 三种工程范式(PE / Harness Engineering / Loop Engineering) | 思想层(Anthropic 官方语境) |
| `compired_0619_2.md` | v5 vs. Harness OSS(harness-main) | 工业 DevOps 平台 + AI 集成层 |
| `compired_0619_3.md` | v5 vs. Hermes Agent(hermes-agent-main) | 同品类生产级 AI Agent **产品**层 |
| `compired_0619_4.md`(**本文**) | v5 vs. Flue(flue-main) | 同维度生产级 AI Agent **框架**层(TypeScript) |

**四份文档构成完整图谱**:

- **思想层**:Anthropic 三范式 → v5 该怎么想
- **DevOps 集成层**:Harness OSS → v5 怎么落到基础设施上
- **产品层**:Hermes → v5 怎么做成真正的 AI Agent 产品
- **框架层(本文)**:Flue → v5 怎么做成真正的 AI Agent 框架(harness 工程标杆)

**阅读建议**:
- 关心**理论 + Anthropic 官方信仰** → 读 `compired_0619.md`
- 关心**工业基础设施 + DevOps 工程力** → 读 `compired_0619_2.md`
- 关心**做产品 + 不被 Hermes 碾压** → 读 `compired_0619_3.md`
- 关心**做框架 + Anthropic Harness Engineering 工业实施** → 读 `compired_0619_4.md`(本文)
- **全部四份串读** → 获得 v5 完整生存指南

---

> **生成结束**。本文档严格基于 `flue-main/` 仓库的代码与 `AGENTS.md` 阅读 + `v5/` 设计文档,未修改任何已有文件。
> 如对某项结论有疑问,可直接查阅附录 A 中列出的 flue-main 文件复核。

