# v5 vs. Harness OSS(harness-main)深度对比分析

> **生成时间**:2026-06-20
> **对比对象 A**:当前目录 `v5/` 子目录中 10 份设计文档(涌现式智能系统)
> **对比对象 B**:当前目录 `harness-main/` 中的 **Harness Open Source**(Gitness 演进版)代码仓库 —— 一个工业级、Apache-2.0 开源的端到端 DevOps 平台,Go 语言,~2735 个 .go 文件 / ~39 万行代码
> **本文件**:**只读** `harness-main/` 与 `v5/`,**不修改任何已有文件**
> **参照基准**:本文延续 `v5/compired_0619.md` 的对比逻辑(15+ 维度、官方权威、客观、有效)

---

## 〇、阅读导引与重要前提

### 0.1 一个必须先澄清的事实

`harness-main` 是 **Harness 公司开源的 Harness Open Source 平台**(GitHub: `harness/harness`,基于 Drone CI 演进),**与** `v5/compired_0619.md` §2 讨论的 Anthropic 语境的 "**Harness Engineering**"(即 "agentic harness around Claude" —— Claude Code 的运行骨架)**是完全不同的概念**:

| 名称 | 是什么 | 与本文档对比对象 |
|------|--------|-----------------|
| **Anthropic "agentic harness"** | Anthropic 在 *How Claude Code Works* 文章中提出的术语,指 LLM 周围的 tools / context / env 三件套 | 见 `compired_0619.md` §2 |
| **Harness OSS(本文档对象)** | Harness 公司的 DevOps 开源平台:Code Hosting + Pipelines + Gitspaces + Registries | **本文档**讨论 |

两者**完全不能混用**。本文严格指 **Harness OSS = harness-main 代码仓库**。

### 0.2 本对比的"维度公平性"声明

v5 与 Harness OSS **不是同一品类的产品**:

- **v5** = 一个研究/工程构想 —— "让 AI 涌现独立任务完成能力的系统",**9 份设计文档**,**未实施**
- **Harness OSS** = 一个工业产品 —— "端到端开源 DevOps 平台",**Apache-2.0 开源,有生产部署、Docker 镜像、官方文档**

对比这两者**像对比"一个住宅建筑学手稿"与"一栋已建成的科技园区"**。但用户的需求很明确:**v5 可以从 Harness OSS 学到什么,以及它们各自的工程范式优劣**。本文采取的策略是:

1. **客观描述**两者的能力域、设计边界
2. **不做"谁更好"的总体评判**(两者目标不同)
3. **在每个维度**给出"v5 缺失了什么 / Harness 缺失了什么"
4. **聚焦"v5 可借鉴"**(这是用户明示的诉求)

---

## 一、Harness OSS 的工程能力全景

### 1.1 官方自述(README 原文)

> "Harness Open Source is an open source development platform packed with the power of **code hosting**, automated **DevOps pipelines**, hosted development environments (**Gitspaces**), and **artifact registries**."

部署方式:`docker run -d -p 3000:3000 -p 3022:3022 ... harness/harness`。

### 1.2 顶层目录全集(总规模)

代码组织(以下统计基于 `harness-main` 顶层一级目录):

| 类型 | 目录(节选) | 角色 |
|------|------|------|
| **业务核心** | `app/`、`git/`、`registry/`、`gitspace/` | 业务实现 |
| **基础设施** | `events/`、`pubsub/`、`job/`、`lock/`、`cache/`、`stream/`、`livelog/` | 平台基座 |
| **存储/编码** | `store/`、`blob/`、`encrypt/`、`crypto/`、`secret/` | 数据 + 安全 |
| **通信** | `http/`、`ssh/`、`client/` | 入站/出站 |
| **运维** | `audit/`、`logging/`、`profiler/`、`langstats/`、`version/` | 观测 + 治理 |
| **生命周期** | `cli/`、`cmd/`、`charts/`、`Dockerfile`、`scripts/`、`Makefile` | 构建 + 部署 |
| **CI/CD** | `.github/`、`.devcontainer/`、`.engops/`、`.testapi/`、`tests/` | 工程实践 |
| **接口** | `types/`(94 个文件)、`errors/`、`web/`(完整前端) | 类型 + UI |

### 1.3 五大业务能力域

#### A. 代码托管(`git/`,56 个子模块)

- 自实现 Git 协议(blob/branch/blame/commit/diff/hash/hook 等子模块)
- Live log streaming
- LFS、kuberesolver、maintenance、push-pull 协议
- 与 Linux Git 服务器对等的能力面

#### B. DevOps Pipelines(`app/pipeline/`)

- `manager/`(管理器:client/manager/setup/teardown/updater)
- `runner/`(执行器:poller + runner)
- `triggerer/`、`scheduler/`、`canceler/`、`commit/`、`converter/`、`resolver/`
- Docker 容器内执行,自动协商 Docker API 版本

#### C. Gitspaces(云端开发环境,`app/gitspace/`)

- `orchestrator/`:容器编排,trigger / resume
- `infrastructure/`:基础设施供应
- `ide/`:**支持 VSCode / JetBrains / Cursor / Windsurf / VSCode Web**(5 种 IDE)
- `platformconnector/`、`platformsecret/`、`scm/`

#### D. Artifact Registries(`registry/`)

支持多种包格式:
- **Docker**(`docker/`)
- **Maven**(`maven/`)
- **NPM**(`npm/`)
- **Python**(`python/`)
- **NuGet**(`nuget/`)
- **RPM**(`rpm/`)
- **Cargo**(`cargo/`)
- **Go modules**(`gopackage/`)
- **HuggingFace**(`huggingface/`,**包含 ML 模型!**)
- **Generic**(`generic/`)

含 quarantine 隔离、垃圾回收(`gc/`)、event、validation、conformance test。

#### E. AI Task(`types/ai_*.go` + `app/events/aitask/` + `app/services/aitaskevent/`)

**这是 v5 最需要关注的部分** —— Harness OSS 已经把 AI Agent 作为 first-class 概念集成。

**AI Task 数据模型**(节选自 `types/ai_task.go`):

```go
type AITask struct {
    ID                 int64
    Identifier         string
    GitspaceConfigID   int64                  // ← 强绑定到 Gitspace
    GitspaceInstanceID int64
    InitialPrompt      string                 // ← 初始 prompt
    DisplayName        string
    UserUID            string
    SpaceID            int64
    APIURL             *string
    AIAgent            enum.AIAgent           // ← 当前仅 "claude-code"
    State              enum.AITaskState       // ← 状态机
    Output             *string
    OutputMetadata     json.RawMessage
    AIUsageMetric      *AIUsageMetric         // ← 成本/token 追踪
    ErrorMessage       *string
}

type AIUsageMetric struct {
    TotalCostUSD      float64
    DurationMs        int64
    TotalInputTokens  int64
    TotalOutputTokens int64
    LLMModels         []string
}
```

**AI Task 状态机**(`types/enum/ai_task_state.go`):

```
Uninitialized → Running → Completed
                       ↘ Error
```

**AI Task 事件**(`types/enum/ai_task_event.go`):`Start` / `Stop`

**支持的 AI Agent**(`types/enum/ai_agent.go`):**当前仅 `"claude-code"`**

**触发链**(从 README 与代码追踪):

```
HTTP API 创建 AITask
   ↓
events bus 投递 AITaskEvent{type:Start, ...}
   ↓
aitaskevent.Service.handleAITaskEvent
   ↓
检查 GitspaceState 必须 = Running
   ↓
orchestrator.TriggerAITask(ctx, aiTask, gitspaceConfig)
   ↓
获取 provisioned infra → containerOrchestrator → 在容器里启动 Claude Code
   ↓
状态机: Uninitialized → Running → (Completed | Error)
   ↓
output / OutputMetadata / AIUsageMetric 回写
```

**关键设计选择**:
- AI Task 必须**绑定到一个 running Gitspace**(无沙箱,无空跑)
- AI Task **没有自己的 plan/replan/reflection 机制** —— 这些都委托给 ClaudeCode 内部 loop
- AI Task **不携带任何"涌现"语义** —— 它是一个**作业(job)**,有起点、终点、成本、产出
- AI Task **持久化在关系库**(Postgres/SQLite,数据库 migration 已到 0151+)

### 1.4 基础设施基座(v5 完全没有的工业件)

#### 1.4.1 Events 框架(`events/`)

```go
events.go
reader.go        // 消费者
reporter.go      // 生产者
stream.go        // 流式
system.go        // 系统事件
options.go
error.go
wire.go          // DI(Google Wire)
```

**特征**:
- 通用 event 框架(不是 message bus)
- 支持 reader/reporter 模式
- 支持错误隔离
- 可被任意业务模块复用(已在 git/pullreq/gitspace/aitask/pipeline/repo/rule 等 13 个域使用)

#### 1.4.2 PubSub(`pubsub/`)

```
config.go
inmem.go / inmem_test.go    // 内存实现
redis.go                    // Redis 实现
options.go
pubsub.go
wire.go
```

**两套实现**(内存 / Redis)同接口 —— 开发用 inmem,生产换 Redis,**零业务改动**。

#### 1.4.3 Job(`job/`,定时/异步任务)

```
config.go      definition.go    enum.go
executor.go    job_overdue.go   job_purge.go
lock.go        pubsub.go        scheduler.go
store.go
```

**职责**:任务调度、过期检测、自动清理、分布式锁、持久化。**生产级 job runner**。

#### 1.4.4 Lock(`lock/`,分布式锁)

抽象层 + 多种后端(内存 + Redis)。

#### 1.4.5 LiveLog(`livelog/`,流式日志)

> AI Task 产生的日志、Pipeline 步骤的日志,都通过 livelog 实时流到前端

#### 1.4.6 SSE(Server-Sent Events,`app/sse/`)

> 前端可订阅 AI Task / Pipeline 等的实时状态变化

#### 1.4.7 Audit(`audit/`)

> 所有敏感操作的审计日志

#### 1.4.8 Cache、Blob、Crypto、Encrypt、Secret

各自独立模块,提供标准接口 + 多后端实现。

### 1.5 Web 与 API

- 完整 React 前端(`web/`,与后端同仓)
- REST + Swagger/OpenAPI(`/swagger`、`/openapi.yaml`)
- 自动生成 TypeScript client(`yarn services`)
- 双 swagger(主 swagger + registry swagger)
- gRPC + protobuf

### 1.6 工程实践(DevOps 自吃狗粮)

| 项 | 内容 |
|----|------|
| `.devcontainer/` | Codespaces / DevContainer 一键启动开发环境 |
| `.engops/` | 工程运营脚本 |
| `.githooks/` | Git hooks |
| `.golangci.yml` | 14K 行 lint 规则 |
| `.testapi/` | API 测试 |
| `Makefile` | dep/tools/build/conformance-test/hot-conformance-test |
| `Dockerfile` + `Dockerfile.uiv2` | 多镜像 |
| `charts/` | Helm chart |
| `tests/` | 集成测试 |
| `mocks/` | mock 生成 |

### 1.7 AI Task 与 v5 的核心差异(预告)

| 维度 | Harness OSS AI Task | v5 |
|------|---------------------|----|
| **抽象** | "Job" —— 起点+终点+成本 | "Goal → Plan → Action → Observation → Belief → Value" |
| **沙箱** | Gitspace 容器(完整开发环境) | Sandbox(待定,§09 提及 Docker) |
| **持久化** | 关系库表 + 14 个迁移版本 | JSONL + SQLite + LanceDB(设计) |
| **状态机** | 4 个状态(Uninit/Running/Completed/Error) | Plan/Action 各自有 6+ 状态 |
| **学习** | 无 | Skill/Reflection/Belief 三层学习 |
| **多 agent** | 无(单 task 单 agent) | 5 角色 + 组合模式 |
| **可观察性** | livelog + SSE + audit | message bus + 全状态 JSON |
| **Agent 来源** | 外部接入(目前仅 Claude Code) | 内部自实现(planner/executor/critic/learner) |
| **生产就绪** | 是 | 否(设计阶段) |

---

## 二、v5 自身定位的复用陈述

为避免重复,v5 设计哲学、5 原语、3 不变量、5 角色、4 级层次、4 类学习信号详见 `compired_0619.md` §4 与 `v5/00_v5_manifest.md` ~ `v5/09_implementation_path.md`。

本文档中需要 v5 的核心信息时,将以**[v5/§NN]**形式直接引用,不再重述。

**简要回顾**(供阅读本文用):

| v5 关键概念 | 一句话 |
|-----------|-------|
| 5 原语 | Goal / Plan / Action / Observation / Belief / Value |
| 3 不变量 | 全文本 + 每步必产生 observation + 可重建 |
| 5 角色 | Planner / Executor / Critic / Learner / Human |
| 4 级层次 | Goal → Subgoal → Plan → Action |
| 4 类学习信号 | 成功→Skill / 失败→Reflection / 异常→Belief / 反馈→策略 |
| 硬约束 | ≤ 5000 行内核 / 纯文本接口 / 无 LLM 锁定 / 离线学习 / 可中断 |

---

## 三、Harness OSS 的设计哲学(从代码读出来的)

虽然 Harness OSS 没有像 v5 那样**显式声明**设计哲学,但从代码结构、模块边界、抽象选择可以**反推**:

### 3.1 设计哲学 1:**系统比智能优先**

- AI Task 只是 47 个 `app/services/` 之一,**不是中心**
- 中心是 git、pipeline、gitspace、registry —— 这些是**稳态系统能力**
- AI 是**叠加到稳态系统上的能力**,不是系统本身

**对照 v5**:v5 把 AI(planner/executor/critic/learner)**当作中心**,工程脚手架(executor、tool registry)是配套。

### 3.2 设计哲学 2:**模块化优先**

每个模块都有:
- `wire.go`(Google Wire 依赖注入)
- `config.go`(显式配置)
- 接口与多后端实现(inmem / redis、postgres / sqlite、docker / k8s)
- 独立的单元测试

**对照 v5**:v5 §02 提出"消息总线 + 组件契约",但**未**显式提到 DI 框架、未显式提到多后端可替换的接口设计模式。

### 3.3 设计哲学 3:**事件驱动 + 状态机**

- 13 个域(git、pullreq、gitspace、aitask、pipeline、repo、rule、user、check 等)都用事件
- AI Task 是有清晰状态机的 entity
- 状态转换通过事件触发,不是直接函数调用

**对照 v5**:v5 §02 的消息总线**思路相同**,但 v5 没有给"状态机"这个概念第一类公民地位 —— v5 的 plan.status / action.status 散落在各原语中。

### 3.4 设计哲学 4:**可运维优先**

- 完整的 livelog / sse / audit / job / lock / metric
- 内置 profiler、langstats
- Helm chart、Docker、DevContainer 一应俱全
- 数据库迁移机制(0001..0151+)

**对照 v5**:v5 §08 评估章节有 metric 但**完全没有**生产可运维设计 —— 没有 helm、没有 audit log、没有 db migration、没有 profiler。

### 3.5 设计哲学 5:**为人服务,不是为 AI 服务**

- README 第一句话讲的是开发者得到了什么(code hosting / pipelines / gitspaces / registries)
- AI Task 只是众多功能之一,**没有任何"涌现"或"自治"承诺**
- 5 种 IDE 集成、完整 web UI、CLI

**对照 v5**:v5 §00 第一句话讲的是"让 AI 真正涌现出独立任务完成能力" —— **完全相反的价值锚点**。

### 3.6 哲学冲突一句话总结

| 系统 | 优先级 |
|------|--------|
| **Harness OSS** | DevOps 系统 → 集成 AI → 让人用得爽 |
| **v5** | AI 涌现 → 配工程脚手架 → 偶尔人介入 |

这不是"对错"问题,是**不同时代不同诉求**:Harness OSS 是 2024-2026 工业级平台,需要"今天就能跑生产";v5 是面向"3-5 年后的 AI"的设计实验,需要"涌现条件先备好"。

---

## 四、多维对比矩阵(15 维 × 4 对象)

### 4.1 总览矩阵

| # | 维度 | v5 | Harness OSS | 优势方 |
|---|------|----|----|------|
| 1 | **核心定位** | AI 涌现系统 | DevOps 平台 + AI 集成 | 不同物种 |
| 2 | **代码规模** | 0(设计) | ~39 万行 / 2735 .go | Harness(已实施) |
| 3 | **抽象层级** | 微内核 5 原语 + 4 级层次 | 多业务域 + 共享基座 | v5(认知更细) |
| 4 | **核心单元** | Goal/Plan/Action/Obs/Belief/Value | Repo/Pipeline/Gitspace/Registry/AITask | 不同物种 |
| 5 | **AI 是…** | 系统中心 | 系统中一个 service | v5(认知中心化)/ Harness(去中心稳健) |
| 6 | **状态管理** | 3 层记忆 + Belief Store | 关系库 + 状态机 + 事件 | Harness(工业级) |
| 7 | **持久化** | JSONL + SQLite + LanceDB(设计) | Postgres / SQLite + 0151+ migration | Harness |
| 8 | **学习能力** | 4 类学习信号 | **完全无** | v5(独有) |
| 9 | **可观察性** | append-only bus + 全状态 JSON | livelog + SSE + audit + metric + profiler | Harness(广度)/ v5(深度) |
| 10 | **多 agent** | 5 角色组合 | 无(单 agent 单 task) | v5(独有) |
| 11 | **人机协作** | root 级特权 | 标准 IAM + web UI + 5 IDE | Harness(广度)/ v5(深度) |
| 12 | **沙箱** | 设计中(Docker) | Gitspace 容器(已实施)+ infra provider 抽象 | Harness |
| 13 | **可移植** | 微内核 + 纯文本接口 | DI + 多后端实现 + Docker | 两者各有优势 |
| 14 | **生产就绪** | 否 | 是 | Harness |
| 15 | **演进可能** | 学习曲线验证 / 多 agent 扩展 | AI Agent 类型扩展 / 模型多样化 | 两者均高 |

### 4.2 关键维度深度对比

#### 4.2.1 抽象层级

**v5**:
```
Goal (小时-天)
  └─ Subgoal (分钟-小时)
       └─ Plan (秒-分钟)
            └─ Action (毫秒-秒)
```
4 级层次 + 内核协调 4 角色循环(planner/executor/critic/learner)。

**Harness OSS**:
```
Space(组织/团队)
  └─ Project / Repo
       └─ Pipeline / Gitspace / Registry / Webhook / ...
            └─ Execution / Instance / Artifact / AITask
                 └─ Step / Container / Layer / Event
```
5+ 级业务层次,每层有自己的 controller / service / store。

**洞见**:v5 的层次是**认知层次**(目标→动作),Harness 的层次是**资源层次**(组织→执行单元)。v5 的层次更深、更细;Harness 的层次更宽、更工业化。

#### 4.2.2 状态管理

**v5**:
- Working Memory(L1)= 内存 dict + Miller 7±2 限制
- Episodic Memory(L2)= SQLite + LanceDB(向量)
- Belief Store(L3)= SQLite + 全文索引 + confidence + evidence
- Skill Library = SQLite + YAML 文件
- 所有状态:**JSONL 可读** + Belief 有 supersede / contradict / 时效

**Harness OSS**:
- Postgres 或 SQLite,**已迁移到 0151+**(意味着结构稳定演进多年)
- AI Task 表 schema 简单清晰:state / output / cost / token / models
- 关系库 + 外键约束(CASCADE DELETE)
- 没有 "belief / reflection / skill" 概念 —— 只有 entity + event log

**洞见**:v5 的状态层模型**更接近"认知"** —— belief 是 first-class 概念;Harness 的状态层**更接近"事务"** —— entity 是 first-class 概念。两者哲学不同,无法互换,但**可借鉴**(见 §9)。

#### 4.2.3 可观察性

**v5**(设计):
- Append-only message bus,可重放任意时刻
- 所有 5 原语是 JSON,人可 `cat * | jq`
- Reflection 显式结构化记录

**Harness OSS**(已实施):
- `livelog/`:实时日志流到前端
- `app/sse/`:Server-Sent Events,前端订阅状态变化
- `audit/`:所有敏感操作的审计日志
- `profiler/`:运行时性能剖析
- `metric/`(`app/services/metric/`):业务指标
- `langstats/`:代码语言统计
- 完整 Swagger / OpenAPI 自描述

**洞见**:
- **v5 强在"决策可重建"** —— 任意时刻的 belief、plan、observation 都可重放
- **Harness 强在"生产可运维"** —— 实时性、审计、性能、指标一应俱全
- **v5 缺**:运维级 observability(SSE / metric / profiler)
- **Harness 缺**:决策路径的"为什么"(它只记录 what happened,不记录 why decided)

#### 4.2.4 沙箱与执行环境

**v5**(设计):
- §09 implementation_path 提到"沙箱 = Docker"
- 没有更细的设计
- Executor 文档(§05)提到 SandboxedExecutor 但无具体实现

**Harness OSS**(已实施):
- **Gitspace = 完整云端开发环境** —— 容器内有 IDE、shell、文件系统
- `infraprovider/` 抽象基础设施供应(Docker、K8s 等)
- `app/gitspace/orchestrator/container/` 容器编排
- `app/gitspace/orchestrator/ide/` 多 IDE 接入(vscode / jetbrains / cursor / windsurf / vscodeweb)
- AI Task 必须**绑定到已 provisioned 的 Gitspace** —— 不是临时拉个 Docker

**洞见**:Harness 的"AI Task 必须挂在 Gitspace 里执行"是个**重要工程范式**:
- AI 不会污染主机
- AI 有完整开发环境(不只是 shell)
- AI 失败可整个 Gitspace 重启,不丢主仓状态
- 用户可在同一个 Gitspace 里**接管** AI 的工作(IDE 已连接)

**v5 §07** "人类接管"是设计目标但**没有**这种"共享同一个执行环境"的具体落地方式。

#### 4.2.5 学习能力

**v5**:
- 4 类学习信号:成功→Skill / 失败→Reflection / 异常→Belief / 反馈→策略
- Skill Library:procedural,可组合
- Reflection Store:declarative,有 effectiveness 跟踪
- Belief Bayesian-like 更新
- Meta-Skill:学习如何学习

**Harness OSS**:
- **完全无学习机制**
- AI Task 是一次性 job:start → run → completed/error
- 不保留历史经验,不沉淀技能,不更新世界模型
- Output 只是文本,**不被结构化为"知识"**

**洞见**:这是 **v5 相对 Harness 最大的独立价值** —— Harness 把 AI 当成"召之即来挥之即去的工人",v5 把 AI 当成"长期成长的学徒"。

但要注意:v5 的学习机制**全是设计,未经实证**;Harness 的"无学习"是工业现实选择 —— 不引入未经验证的不确定性。

#### 4.2.6 人机协作

**v5**:
- Human Agent = root,可在任意层级编辑 belief / plan / goal
- 4 种介入方式:旁路观察 / 暂停编辑 / 提示引导 / 接管执行
- 默认自主,高风险才询问

**Harness OSS**:
- IAM:user / usergroup / serviceaccount / principal / token
- Permission 通过 controller 层 enforce
- Web UI 是主要交互面
- 5 种 IDE + CLI + REST API + SSH + Webhook
- 用户在 Gitspace 里**与 AI 平等对话**(Gitspace 是个开发环境)
- **没有** v5 那种"root 级编辑 AI 的 belief / plan"的概念

**洞见**:
- **v5 强在"协作粒度"** —— 可编辑 AI 的认知状态
- **Harness 强在"协作渠道"** —— 5 IDE + Web + CLI + SSH 等多面板
- v5 可借鉴 Harness 的多渠道,Harness 可借鉴 v5 的认知编辑(目前不能编辑 Claude Code 的内部信念)

#### 4.2.7 模型/Agent 可替换性

**v5**:
- 硬约束之一:**无 LLM 锁定** —— Claude ↔ GPT ↔ Qwen 可换
- 内核不变,只换 planner/executor 的 LLM 后端
- 设计上**为多模型**

**Harness OSS**:
- `enum.AIAgent` **当前只有一个值:`claude-code`**
- 设计上 AIAgent 是个 enum,**可扩展**(为新 agent 添加新枚举值即可)
- 已有 `AIAgentAuth.AuthType` 支持不同 auth 类型(目前 APIKey)
- 但**业务逻辑(orchestrator.TriggerAITask)目前与 Claude Code 强耦合**

**洞见**:
- v5 的可替换性是**设计承诺**
- Harness 的可替换性是**枚举接口** —— 真要换 agent,需要 orchestrator 改造
- **谁更好实证**:都没有(v5 没实施,Harness 只有一个 agent)

#### 4.2.8 成本管控

**v5**:
- §08 评估章节有 token / 成本指标
- §03 Plan 有 `estimatedCost: { tokens, dollars, time }`
- **但**:没有主动 budget 管控、没有超出预算的自动中断

**Harness OSS**:
- `AIUsageMetric.TotalCostUSD / DurationMs / TotalInputTokens / TotalOutputTokens / LLMModels[]`
- **持久化在每个 AI Task 里**
- 可被聚合查询、产生账单
- `app/services/usage/` 服务支持配额

**洞见**:**v5 在成本管控上明显落后于 Harness**。这是 v5 应立即借鉴的能力(详见 §9)。

#### 4.2.9 安全性

**v5**:
- §07 提到 action.riskLevel = 'read' | 'local_write' | 'remote' | 'irreversible'
- 4 级风险 → 不同执行路径
- 设计上 default 自主,高风险询问

**Harness OSS**:
- 完整 RBAC(`app/auth/`、`app/services/publicaccess/`、`app/services/protection/`)
- Secret 管理(`secret/`、`app/services/secret/`、`app/gitspace/platformsecret/`)
- Encrypt + Crypto(`encrypt/`、`crypto/`)
- Audit log(`audit/`)
- 公钥/私钥(`app/services/publickey/`)
- Token 生成(`app/services/tokengenerator/`)
- AI Agent Auth(`types/ai_agent_auth.go`)

**洞见**:Harness 在安全上是**完整工业体系**,v5 只有"风险等级"概念。v5 可借鉴 Harness 的:
- Secret 抽象层
- Audit log 标准
- IAM 模型

#### 4.2.10 部署 / 运维

**v5**:
- 单机 Python(LiteLLM + Ollama + SQLite)
- **完全无**生产部署设计

**Harness OSS**:
- Docker(`Dockerfile` + `Dockerfile.uiv2`)
- Helm chart(`charts/`)
- DevContainer(`.devcontainer/`)
- Makefile + scripts(`scripts/`)
- 多数据库后端(Postgres / SQLite)
- 多基础设施提供者(`infraprovider/`)

**洞见**:这不是公平对比 —— v5 是设计阶段。但说明 v5 在生产化时必须从 Harness 等工业项目学习。

#### 4.2.11 接口 / API

**v5**:
- 内部:JSON 消息总线
- 外部:CLI(TUI Textual)+ 设计中的 Web

**Harness OSS**:
- REST + Swagger(主 swagger + registry swagger)
- gRPC + protobuf
- SSH(`ssh/`)
- Webhook(入站 + 出站)
- SSE(实时推送)
- Web UI(React,完整)
- CLI(`./gitness`)
- 自动生成 TypeScript client

**洞见**:Harness 的接口面是 v5 完全没有覆盖的。v5 当前的设计**默认本地工具**,Harness 默认**网络服务**。这两种 stance 决定了不同的工程体量。

#### 4.2.12 错误处理 / 失败恢复

**v5**:
- 3 层验证(工具/结果/意图)
- Replan(保留成功 + 规避失败)
- max replan 5
- Escalate to human
- 元失败检测

**Harness OSS**:
- AI Task:`fetchWithRetry` 重试 3 次
- 失败状态 = `AITaskStateError` + `ErrorMessage`
- **没有** replan / 反思 / 自适应恢复 —— 委托给 Claude Code 内部
- `errors/`(8 个子模块)+ 标准 error wrapping

**洞见**:
- v5 在 AI Task 失败恢复的**抽象层**比 Harness 强
- Harness 在**基础设施失败恢复**(job_overdue / job_purge / lock 续期 / retry)比 v5 强

#### 4.2.13 可演进性 / 兼容

**v5**:
- 微内核 ≤ 5000 行 —— 内核不变,外围可换
- 纯文本接口 —— 协议演化容易
- 9 篇设计文档明确**不做什么**(§00 §六)

**Harness OSS**:
- Wire DI —— 模块解耦
- 数据库迁移机制(0001..0151+)—— schema 可演进
- API 双 swagger —— 接口可演进
- enum + 状态机 —— 扩展新状态/类型方便
- 子模块都有 `wire.go` + `config.go`

**洞见**:**这是少数 Harness 不显著强于 v5 的维度** —— v5 的微内核哲学更激进、更彻底;Harness 的模块化是工业级但保守。

#### 4.2.14 测试 / 验证

**v5**(设计):
- §08 评估:成功率 / 部分成功率 / 完成质量 / 完成时间
- A/B 对比(v5 vs v3)
- 涌现曲线
- LLM-as-judge + 人类评分

**Harness OSS**(已实施):
- `tests/`(集成测试)
- `mocks/`(mock 生成)
- 单元测试遍布所有模块(`*_test.go`)
- `make conformance-test`(registry 一致性测试)
- `.testapi/`(API 测试套件)

**洞见**:**完全不同维度** —— v5 测试的是"系统能力涌现",Harness 测试的是"代码契约正确"。v5 可借鉴 Harness 的工程测试方法学,Harness 可借鉴 v5 的能力涌现评估(但 Harness 目前不需要,因为它不追求涌现)。

#### 4.2.15 国际化 / 多平台

**v5**:
- 未设计
- 默认中文/英文友好(Python + JSON)

**Harness OSS**:
- Docker 多平台
- Docker socket 协商(Docker Desktop / Rancher / Colima / Linux native)
- macOS / Linux / WSL 全支持
- VSCode / JetBrains / Cursor / Windsurf 多 IDE

**洞见**:Harness 是工业级产品,v5 是工程构想 —— 这是预期差异。

---

## 五、当前现状对比

### 5.1 Harness OSS 的现状

**成熟度**:**生产级**(已发布、有公司支持、Apache-2.0 开源)

**信号**:
- README 提到 "harness/harness" Docker 镜像在 hub.docker.com 已发布
- 数据库迁移已到 0151+(几年的演进)
- 提供 `developer.harness.io` 官方开发者文档站
- README 提到从 Drone CI 演进而来 —— **承接了 Drone 多年的 CI 经验**
- 完整工程实践(.devcontainer / .engops / .githooks / .golangci.yml)
- 商业版 Harness CI/CD 也基于同一根基

**当前 AI 集成深度**:
- AI Task 是 **新加入的能力**(从 migration 0147 开始)
- 当前**只支持 1 个 agent: Claude Code**
- 没有 multi-agent、没有 agent 编排、没有学习
- 委托给 Claude Code 内部完成所有"智能"工作

**Harness OSS 的"AI 立场"**:
- 不重复造 AI 智能轮子
- 把 AI 当成"一个新的 worker 类型"挂载到现有平台
- 重点是**给 AI 提供工业级运行环境**(Gitspace),不是定义 AI 怎么思考

### 5.2 v5 的现状

**成熟度**:**设计完成,未实施**(Phase 0)

详见 `compired_0619.md` §7.4。简言之:9 篇设计文档完成,90 天落地路径(Phase 1-3)未启动。

### 5.3 现状对比

| 维度 | v5 | Harness OSS |
|------|----|----|
| 代码行数 | 0 | ~39 万 |
| 测试覆盖 | 0 | 大量 \*\_test.go + tests/ + .testapi/ + conformance |
| 文档 | 10 篇设计 | README + developer.harness.io 完整开发者文档 |
| 用户 | 0 | Drone 用户基数 + Harness 商业用户 |
| AI 集成 | 设计中(planner/executor/critic/learner) | 已上线(AI Task → Claude Code via Gitspace) |
| 模型支持 | 设计为多模型 | 接口为多 agent 但当前仅 Claude Code |
| 学习能力 | 4 类学习信号(设计) | 无 |
| 生产部署 | 无 | Docker / Helm / DevContainer 一应俱全 |

---

## 六、未来演进对比

### 6.1 Harness OSS 未来 1-2 年的演进信号

从代码可读出的信号:

1. **AI Agent 多样化** — `enum.AIAgent` 当前仅 `claude-code`,但 enum 设计支持扩展。下一步可能加入 GPT-5、Gemini、本地模型
2. **AI Task 与 Pipeline 融合** — 现在 AI Task 与 Pipeline 是平行模块,未来可能"AI 编排 Pipeline"或"Pipeline 调用 AI"
3. **HuggingFace Registry 与 AI 联动** — `registry/app/pkg/huggingface/` 已存在,未来可能 AI Task 直接消费仓库里的模型
4. **MCP 集成** — Anthropic 的 MCP 是事实标准,Harness 当前没集成,但未来必然
5. **AI Task 状态机扩展** — 当前 4 个状态过于简单(Uninitialized/Running/Completed/Error),未来可能扩展 Paused / WaitingForUser / Replanning 等
6. **AI Task 流式 output** — 当前是 `*string`,未来可能改为 streaming via livelog

**Harness OSS 的演进哲学**(从代码风格读出):
- 渐进式 + 向后兼容
- 不引入未经验证的复杂度
- 工业级,优先稳定性

### 6.2 v5 未来 1-2 年的演进信号

详见 `compired_0619.md` §8.4。简言之:
- 6 个月内 Phase 1-3 落地
- 1 年关键验证点:emergence 曲线是否陡
- 2-3 年三种可能路径:独立产品 / 被官方吸收 / 回退到 Loop Engineering

### 6.3 两条演进路径的交汇可能

**Harness OSS 与 v5 不是竞争关系**,它们可能在未来某点交汇:

```
2026(当前):
  Harness OSS:DevOps 平台 + 单 agent AI 集成
       ↓ AI Agent 多样化 + 编排能力 + 学习能力
  
  v5:设计阶段的涌现式智能系统
       ↓ Phase 1-3 落地 + 生产化考虑

2027:
  Harness OSS:多 agent + agent 编排 + 任务学习
       ←──── 借鉴 v5 的 belief / reflection / skill 概念
  
  v5:可工作系统 + 部分被生产环境集成
       ←──── 借鉴 Harness 的工业件(events/job/lock/audit/livelog)

2028:
  可能出现一个融合体: 工业级 DevOps 平台 + 涌现式 AI 智能
```

**v5 可以学习 Harness 怎么从"DevOps 平台 + 0 AI"演进到"DevOps 平台 + 1 AI agent",并把这个工程经验内化到 v5 实施中**。

---

## 七、v5 相对 Harness OSS 的优缺点

### 7.1 v5 的优势(独有的)

#### 7.1.1 认知抽象层

- v5 把 AI 的"思考"建模为 5 原语 + 4 角色 + 4 学习信号
- Harness 把 AI 当黑盒,不关心内部
- **v5 独有价值**:可编辑 AI 的认知状态(Belief)

#### 7.1.2 学习机制

- v5 设计了 Skill / Reflection / Belief 三层学习
- Harness 完全没有
- **v5 独有价值**:任务越用越好(若验证成立)

#### 7.1.3 多 agent 协作

- v5 设计了 5 角色组合
- Harness 单 agent 单 task
- **v5 独有价值**:复杂任务可分解到 N 个角色

#### 7.1.4 可重建性

- v5 设计 append-only message bus,任意时刻可重建
- Harness 有 event log 但不一定可重建任意状态
- **v5 独有价值**:决策可重放、可"假设分析"

#### 7.1.5 模型不锁定

- v5 设计为多模型可换
- Harness 当前只支持 Claude Code(虽然 enum 可扩展,但实际锁定)
- **v5 独有价值**:供应商风险低

### 7.2 v5 的劣势(相对 Harness OSS 缺失的)

#### 7.2.1 完全没有工业基础设施

| 缺失项 | Harness 对应模块 | v5 §对应 |
|--------|-----------------|---------|
| 分布式 PubSub | `pubsub/` (inmem + redis 双实现) | §02 仅设计单进程 bus |
| Job scheduler | `job/` (executor / overdue / purge / lock / scheduler) | 无 |
| 分布式锁 | `lock/` | 无 |
| LiveLog | `livelog/` | 无 |
| SSE | `app/sse/` | 无 |
| Audit log | `audit/` | §07 提及但未具体设计 |
| Cache | `cache/` | 无 |
| Blob 存储 | `blob/` | 无 |
| Stream 处理 | `stream/` | 无 |
| Profiler | `profiler/` | 无 |
| Metric 服务 | `app/services/metric/` | §08 提及指标但无服务 |
| Helm chart | `charts/` | 无 |
| Docker | Dockerfile × 2 | 无 |
| DB migration | `app/store/database/migrate/` | 无 |
| API 自动生成 | swagger / openapi / yarn services | 无 |

**洞见**:v5 在生产化时**必须**补齐这些。直接拿 Harness 的设计模式套用是最快路径。

#### 7.2.2 完全没有运行环境抽象

- v5 §05 提及 SandboxedExecutor,但**只是接口**
- Harness 的 `infraprovider/` + `app/gitspace/orchestrator/` 是完整的"基础设施 + 容器 + IDE"工程实现
- **v5 缺失**:AI 在哪里跑、怎么和用户共享、IDE 怎么接

#### 7.2.3 完全没有成本管控

- v5 §08 有 token / cost 指标
- Harness 有 `AIUsageMetric` 完整 schema + 持久化 + 可查询
- **v5 缺失**:成本超限自动停 / 预算配额

#### 7.2.4 完全没有安全工程

- v5 §07 有"风险等级",但没有 IAM / Secret / Audit 的工程实现
- Harness 有完整 8+ 安全相关模块
- **v5 缺失**:多用户、权限、密钥、审计

#### 7.2.5 完全没有多通道接口

- v5 §07 只覆盖 TUI
- Harness 有 REST + SSH + Webhook + SSE + Web + CLI + IDE 集成 + gRPC
- **v5 缺失**:接入面狭窄

#### 7.2.6 完全没有"AI Task 与开发环境融合"的设计

- v5 §05 把 Executor / Tools 当成内部抽象
- Harness 把 AI Task 设计为"挂在 Gitspace 上跑" —— 用户用 IDE 看见 AI 在做什么、可以直接接手
- **v5 缺失**:AI 与人共享同一环境的设计

### 7.3 Harness OSS 的劣势(相对 v5 缺失的)

虽然这不是用户问的重点,但客观列出:

1. **没有 AI 自我反思** — AI Task 失败就是失败,无 reflection 提炼
2. **没有 AI 能力积累** — 同样任务做 100 次和做 1 次效果相同
3. **没有 AI 间协作** — 单 agent 单 task,无多 agent 编排
4. **没有可编辑的 AI 认知** — 用户无法说"AI 你相信 X 是错的,改一下"
5. **没有自适应规划** — 失败只能由 Claude Code 自己 retry,Harness 层不感知

**洞见**:这些是**v5 真正的独立价值地带**。v5 应该**专注**强化这 5 项,而**借鉴** Harness 把其他工业件补上。

---

## 八、v5 可借鉴的能力清单(逐项)

格式同 `compired_0619.md` §9:每项给出来源、v5 当前状态、收益、成本、优先级、落地位置。

### 8.1 来自 Harness OSS 基础设施层的可借鉴能力

#### B-INF-1:Events 框架(reader/reporter 解耦)

- **来源**:`events/` 模块(`events.go`、`reader.go`、`reporter.go`、`stream.go`、`system.go`)
- **能力**:通用 event 框架,分 reader 和 reporter,带错误隔离、流式、系统事件
- **v5 当前**:**部分**。v5 §02 有消息总线设计,但**未**分 reader/reporter,未引入 stream / system event 区分
- **收益**:13 个业务域复用同一套 event 基础设施,避免每个 agent 写自己的总线
- **成本**:借鉴 Harness 的 `events/` 接口 + Go DI 模式重写到 v5 Python,< 500 行
- **优先级**:**P0**
- **落地位置**:v5 §02 io_abstractions

#### B-INF-2:PubSub 双后端模式(inmem + redis)

- **来源**:`pubsub/`(`inmem.go` / `redis.go` 同接口)
- **能力**:开发用内存,生产换 Redis,**业务零改动**
- **v5 当前**:**缺失**
- **收益**:v5 从单机扩到分布式不需要重写
- **成本**:接口设计 + 双实现 + 切换逻辑,< 300 行
- **优先级**:**P0**(Phase 2 引入)
- **落地位置**:v5 §02

#### B-INF-3:Job scheduler(定时/异步任务,executor / overdue / purge)

- **来源**:`job/` 模块(10 个文件)
- **能力**:任务调度、过期检测、自动清理、分布式锁集成、持久化
- **v5 当前**:**完全缺失**
- **收益**:v5 的 Learner(异步后台)、Reflection 提取、Skill 提取等需要 job scheduler
- **成本**:借鉴 Harness 的 schema(job table + scheduler + executor),< 800 行
- **优先级**:**P0**
- **落地位置**:v5 §06(学习循环异步执行)

#### B-INF-4:分布式锁(Lock with multiple backends)

- **来源**:`lock/`
- **能力**:同一抽象 + 内存 / Redis 后端,可加锁、续期、释放、TTL
- **v5 当前**:**缺失**
- **收益**:Belief Store 并发写、Skill Library 提炼并发等需要锁
- **成本**:< 200 行
- **优先级**:**P1**
- **落地位置**:v5 §02 / §04

#### B-INF-5:LiveLog(流式日志)

- **来源**:`livelog/`
- **能力**:实时日志流到前端;支持订阅、缓冲、回放
- **v5 当前**:**缺失**。v5 §07 提到 `v5 log --follow` 但**未具体设计**
- **收益**:用户实时看 AI 的"想法"和"动作"
- **成本**:livelog server + client 协议,< 500 行
- **优先级**:**P1**
- **落地位置**:v5 §07 human_loop

#### B-INF-6:SSE(Server-Sent Events 实时推送)

- **来源**:`app/sse/`
- **能力**:前端订阅 entity 状态变化(AI Task / Plan / Belief 等)
- **v5 当前**:**缺失**
- **收益**:Web UI 实时看到 Belief 更新、Plan 调整、Action 完成
- **成本**:SSE handler 注册到 message bus,< 300 行
- **优先级**:**P1**
- **落地位置**:v5 §07(Web UI 通道)

#### B-INF-7:Audit log

- **来源**:`audit/`
- **能力**:所有敏感操作的审计日志,支持 query + 长期保留
- **v5 当前**:**部分**。v5 §07 提到 audit_log 但**未给出**实现细节
- **收益**:合规、追责、可观察"AI 做过什么"
- **成本**:audit recorder + storage + query API,< 400 行
- **优先级**:**P0**
- **落地位置**:v5 §07

#### B-INF-8:Cache 抽象层

- **来源**:`cache/`
- **能力**:LLM call cache、tool result cache、belief query cache
- **v5 当前**:**缺失**。v5 §00 §09 提到 Anthropic prompt caching 但未设计本地缓存
- **收益**:Belief Store 查询频繁,缓存可大幅降延迟
- **成本**:< 200 行
- **优先级**:**P1**
- **落地位置**:v5 §04 belief store 查询层

#### B-INF-9:Metric service

- **来源**:`app/services/metric/`
- **能力**:业务级指标采集 + 暴露 Prometheus
- **v5 当前**:**缺失**。v5 §08 评估有 metric 概念但**无服务化**
- **收益**:运维可观察、告警、容量规划
- **成本**:metric registry + collector + Prometheus exporter,< 300 行
- **优先级**:**P1**
- **落地位置**:v5 §08 evaluation

#### B-INF-10:Profiler

- **来源**:`profiler/`
- **能力**:运行时性能剖析(CPU / 内存 / goroutine)
- **v5 当前**:**缺失**
- **收益**:发现 belief update 慢 / planner LLM call 卡 / executor 死锁等
- **成本**:借 pprof / py-spy 直接接入,< 100 行
- **优先级**:**P2**

### 8.2 来自 Harness OSS 业务层的可借鉴能力

#### B-BIZ-1:Gitspace 模式 —— AI 与人共享开发环境

- **来源**:`app/gitspace/`(orchestrator + ide + infrastructure)
- **能力**:AI 跑在一个云端 IDE 环境里;用户用同一个 IDE(VSCode / JetBrains / Cursor / Windsurf)接管;不污染主机
- **v5 当前**:**完全缺失**。v5 §05 Executor 是抽象沙箱
- **收益**:
  - AI 失败时,用户进 IDE 直接看现场
  - AI 与人**协作**而不是接力(同一文件系统、同一终端)
  - 多 IDE 支持降低用户切换成本
- **成本**:Gitspace 等价物较重(infra + container + IDE 注入),v5 早期可只做单 IDE(如 VSCode + dev container)< 1500 行
- **优先级**:**P0**(架构级)
- **落地位置**:v5 §05 + 新增 §11 environment

#### B-BIZ-2:AI Task entity + 状态机持久化

- **来源**:`types/ai_task.go` + `ai_task_state.go` + `app/store/database/.../ai_task.go`
- **能力**:AI Task 是 first-class 持久化 entity,有清晰状态机、绑定运行环境
- **v5 当前**:**部分**。v5 §01 有 Goal 但**不是持久化 entity** —— 更像内存对象
- **收益**:goal/task 可被 query、可 resume、可 cancel、可 audit
- **成本**:Goal 增加 persistent ID + state machine + store API,< 300 行
- **优先级**:**P0**
- **落地位置**:v5 §01 microkernel

#### B-BIZ-3:AIUsageMetric —— 完整成本追踪 schema

- **来源**:`types/ai_task.go` 中的 `AIUsageMetric{TotalCostUSD, DurationMs, TotalInputTokens, TotalOutputTokens, LLMModels[]}`
- **能力**:每个 AI 任务的成本、token、模型清单都持久化
- **v5 当前**:**部分**。v5 §03 §08 提及 cost 但 schema 不全 —— **没有 LLMModels 数组**(若一次任务用了多个模型,无法追溯)
- **收益**:可生成账单、可分析"哪个模型贵但效果差"、可设预算
- **成本**:在 Goal 上加 `usage_metric` 字段 + 累加逻辑,< 100 行
- **优先级**:**P0**
- **落地位置**:v5 §01 + §08

#### B-BIZ-4:enum.AIAgent 可扩展接口

- **来源**:`types/enum/ai_agent.go`
- **能力**:AIAgent 是 enum,易于扩展(claude-code, gpt, gemini, ollama, qwen 等)
- **v5 当前**:**部分**。v5 §05 让 Executor 用 LLM 调用,但**未把"使用哪个 agent"作为 first-class 字段**
- **收益**:同一 Goal 可指定不同 agent;统计哪个 agent 性能好
- **成本**:在 Goal / Plan 上加 `preferred_agent` 字段 + agent registry,< 150 行
- **优先级**:**P1**
- **落地位置**:v5 §03 + §05

#### B-BIZ-5:AI Agent Auth 抽象

- **来源**:`types/ai_agent_auth.go`
- **能力**:不同 agent 有不同 auth 类型(APIKey, OAuth, etc),统一抽象
- **v5 当前**:**完全缺失**。v5 假设所有 LLM 都能直接调用
- **收益**:支持多用户、多账号、配额隔离、密钥轮换
- **成本**:auth provider 接口 + APIKey 实现 + secret store 集成,< 300 行
- **优先级**:**P1**
- **落地位置**:v5 §07 / 新增 auth module

#### B-BIZ-6:Infrastructure Provider 抽象(`infraprovider/`)

- **来源**:`infraprovider/`(8+ 文件)
- **能力**:AI Task 运行的基础设施(Docker / K8s / 远程)统一抽象
- **v5 当前**:**部分**。v5 §09 提"Docker 沙箱"但未抽象
- **收益**:v5 可从单机 Docker 扩展到 K8s 多租户
- **成本**:接口 + Docker 实现,< 600 行
- **优先级**:**P1**
- **落地位置**:v5 §05 / 新增 infraprovider module

#### B-BIZ-7:Multi-IDE 集成(VSCode / JetBrains / Cursor / Windsurf / Web)

- **来源**:`app/gitspace/orchestrator/ide/`(5 个 IDE 实现 + factory + common)
- **能力**:同一 AI 环境可通过 5 种 IDE 接入
- **v5 当前**:**完全缺失**。v5 §07 只提 TUI
- **收益**:让现有开发者无切换成本
- **成本**:1 个 IDE / 1-2 周;先做 VSCode + dev container
- **优先级**:**P1**(早期 P2)
- **落地位置**:v5 §07

#### B-BIZ-8:Webhook 系统

- **来源**:`app/services/webhook/` + `app/events/`
- **能力**:外部系统订阅 v5 事件(任务完成 / belief 重大变化 / replan 触发等)
- **v5 当前**:**完全缺失**
- **收益**:v5 可嵌入到现有 DevOps / SOC / 通知系统
- **成本**:webhook registry + dispatcher + retry,< 400 行
- **优先级**:**P2**

#### B-BIZ-9:Database Migration 机制

- **来源**:`app/store/database/migrate/` 目录(已到 0151+,sqlite + postgres 双 schema)
- **能力**:数据库 schema 可演进、可回滚、有 migration ID
- **v5 当前**:**完全缺失**。v5 §04 用 SQLite 但**没设计 migration**
- **收益**:Belief Store / Episodic Memory / Skill Library 的 schema 可演进
- **成本**:借鉴 golang-migrate / Python alembic 等成熟工具,接入成本 < 200 行
- **优先级**:**P0**
- **落地位置**:v5 §04

#### B-BIZ-10:Secret 抽象层

- **来源**:`secret/` + `app/services/secret/` + `app/gitspace/platformsecret/`
- **能力**:统一 secret store + masking + 注入 + 轮换
- **v5 当前**:**完全缺失**
- **收益**:LLM API key / tool 凭证安全管理
- **成本**:< 400 行
- **优先级**:**P1**

#### B-BIZ-11:Webhook + Event-driven 业务集成

- **来源**:`app/events/aitask/` + `app/services/aitaskevent/`
- **能力**:AI Task 完成 → 事件 → 触发 webhook / SSE / 业务后续动作
- **v5 当前**:**部分**。v5 §02 有 bus,但**未把"业务集成钩子"作为 first-class**
- **收益**:v5 不需自己实现全部"完成后做什么",由 event handler 解耦
- **成本**:< 300 行
- **优先级**:**P1**
- **落地位置**:v5 §02

#### B-BIZ-12:fetchWithRetry 模式 + 优雅幂等

- **来源**:`app/services/aitaskevent/handler.go` 中 `fetchWithRetry`(3 次重试 + ErrResourceNotFound 特殊处理)
- **能力**:基础设施级 retry,区分"暂时找不到"和"真错了"
- **v5 当前**:**部分**。v5 §05 Executor 有 retry 但未明确区分错误类型
- **收益**:小成本,大稳定性
- **成本**:< 50 行
- **优先级**:**P1**
- **落地位置**:v5 §05 Executor

### 8.3 来自 Harness OSS 工程实践层的可借鉴能力

#### B-ENG-1:Google Wire(依赖注入)

- **来源**:每个模块都有 `wire.go`(13+ 个)
- **能力**:编译时 DI,无运行时反射,清晰依赖关系
- **v5 当前**:**缺失**。v5 用 Python,DI 容易随便用
- **收益**:大型 v5(planner/executor/critic/learner + 多个工具 + 多个 store)的依赖关系可视化
- **成本**:Python 可用 `wired` / `dependency-injector` / 自实现
- **优先级**:**P1**
- **落地位置**:v5 整体

#### B-ENG-2:Wire-based 模块化(每个 service 有 service.go / handler.go / wire.go)

- **来源**:大量 service 都遵循此结构(如 `app/services/aitaskevent/{service,handler,wire}.go`)
- **能力**:统一模块结构,降低认知成本
- **v5 当前**:**未规范**
- **收益**:大项目下每个模块"长得像",上手快
- **成本**:仅约定,无代码成本
- **优先级**:**P0**
- **落地位置**:v5 整体规约

#### B-ENG-3:tests / mocks / conformance 三套测试体系

- **来源**:`tests/` + `mocks/` + `make conformance-test`
- **能力**:集成测试 / mock 生成 / 协议一致性测试
- **v5 当前**:**未设计**
- **收益**:v5 涌现能力的验证需要这套
- **成本**:借鉴 + 适配,< 500 行 + 测试用例
- **优先级**:**P0**(Phase 1 就要)
- **落地位置**:v5 §08

#### B-ENG-4:.devcontainer + Codespaces

- **来源**:`.devcontainer/`
- **能力**:开发者一键拉起 dev 环境
- **v5 当前**:**缺失**
- **收益**:contributor onboard 时间从小时降到分钟
- **成本**:< 50 行 devcontainer.json
- **优先级**:**P1**

#### B-ENG-5:.golangci.yml 风格(深度 lint)

- **来源**:`.golangci.yml`(14K 行)
- **能力**:lint 是契约,违反不通过 CI
- **v5 当前**:**缺失**
- **收益**:大项目下代码质量底线
- **成本**:借鉴现成的 Python ruff / pylint 配置
- **优先级**:**P1**

#### B-ENG-6:Helm chart 早期介入

- **来源**:`charts/`
- **能力**:K8s 部署一键化
- **v5 当前**:**缺失**
- **收益**:Phase 3 后可直接生产
- **成本**:< 200 行 chart
- **优先级**:**P2**

#### B-ENG-7:Swagger / OpenAPI 自描述

- **来源**:`/swagger` + `/openapi.yaml` + 自动生成 TypeScript client
- **能力**:接口可被外部工具自动消费
- **v5 当前**:**未设计**
- **收益**:v5 的 API 可被任意客户端使用
- **成本**:Python 用 FastAPI 自带 swagger,< 100 行
- **优先级**:**P1**

### 8.4 借鉴清单优先级汇总

| 优先级 | 编号 | 能力 | 类型 |
|--------|------|------|------|
| **P0** | B-INF-1 | Events 框架 reader/reporter | 基础设施 |
| **P0** | B-INF-2 | PubSub 双后端 | 基础设施 |
| **P0** | B-INF-3 | Job scheduler | 基础设施 |
| **P0** | B-INF-7 | Audit log | 基础设施 |
| **P0** | B-BIZ-1 | Gitspace 模式(AI/人共享环境) | 架构 |
| **P0** | B-BIZ-2 | AI Task entity 持久化 + 状态机 | 架构 |
| **P0** | B-BIZ-3 | AIUsageMetric 成本 schema | 架构 |
| **P0** | B-BIZ-9 | Database migration 机制 | 工程 |
| **P0** | B-ENG-2 | Wire-based 模块化约定 | 工程 |
| **P0** | B-ENG-3 | tests/mocks/conformance 三套 | 工程 |
| P1 | B-INF-4 | 分布式锁 | 基础设施 |
| P1 | B-INF-5 | LiveLog | 基础设施 |
| P1 | B-INF-6 | SSE | 基础设施 |
| P1 | B-INF-8 | Cache 抽象 | 基础设施 |
| P1 | B-INF-9 | Metric service | 基础设施 |
| P1 | B-BIZ-4 | enum.AIAgent 可扩展 | 架构 |
| P1 | B-BIZ-5 | AI Agent Auth 抽象 | 架构 |
| P1 | B-BIZ-6 | Infrastructure Provider 抽象 | 架构 |
| P1 | B-BIZ-7 | Multi-IDE 集成 | UX |
| P1 | B-BIZ-10 | Secret 抽象层 | 安全 |
| P1 | B-BIZ-11 | Webhook + event-driven | 集成 |
| P1 | B-BIZ-12 | fetchWithRetry 幂等模式 | 工程 |
| P1 | B-ENG-1 | Google Wire DI | 工程 |
| P1 | B-ENG-4 | .devcontainer | 工程 |
| P1 | B-ENG-5 | 深度 lint | 工程 |
| P1 | B-ENG-7 | Swagger / OpenAPI | 接口 |
| P2 | B-INF-10 | Profiler | 工程 |
| P2 | B-BIZ-8 | Webhook 系统 | 集成 |
| P2 | B-ENG-6 | Helm chart | 部署 |

**P0 共 10 项,P1 共 16 项,P2 共 3 项,合计 29 项**。

预计全部 P0 + P1 引入工程量:**约 1.5 万行新代码**,主要来自基础设施基座 + Gitspace 等价物 + 工程框架。这超过了 v5 内核 5000 行的硬约束 —— 因此应**作为"v5 外围"**实施,而**不进入内核**(符合 v5 §00 §四的微内核原则)。

---

## 九、结论与建议

### 9.1 三句话总结

1. **Harness OSS 与 v5 是不同物种** —— Harness 是工业 DevOps 平台带 AI 集成,v5 是 AI 涌现智能系统设计;但两者**正在交汇**(Harness 的 AI 能力会变深,v5 的工业属性会变强)
2. **v5 的独立价值在 5 个地方**:认知抽象层 / 学习机制 / 多 agent 协作 / 决策可重建 / 模型不锁定;**这 5 项 Harness 完全没有**
3. **v5 的最大借鉴空间是 2 类**:(a) 工业级基础设施基座(events / pubsub / job / lock / audit / livelog / sse / cache / metric / migration / Wire DI)— Harness 已经实证;(b) "AI 与人共享开发环境"的 Gitspace 模式 — 这是 v5 §05 §07 完全缺失的架构性能力

### 9.2 给 v5 实施的具体建议(Phase-by-Phase)

#### Phase 1 调整(Day 1-30)

在原 Phase 1(内核 + 消息总线)基础上**加入**:
- B-ENG-2:Wire-based 模块化约定(零成本)
- B-ENG-3:tests/mocks/conformance 三套测试体系骨架
- B-INF-1:Events 框架的 reader/reporter 分离(从一开始就做对)
- B-BIZ-2:Goal/AI Task 作为持久化 entity + 显式状态机
- B-BIZ-3:AIUsageMetric 完整 schema 集成到 Goal
- B-BIZ-9:Database migration 机制(Phase 1 第一天就要)
- B-INF-7:Audit log(Phase 1 内 schema + recorder)

预计**额外 1500-2500 行**,但**避免后期返工**。

#### Phase 2 调整(Day 31-60)

在原 Phase 2(学习循环)基础上**加入**:
- B-INF-2:PubSub 双后端(inmem 先,redis 留接口)
- B-INF-3:Job scheduler(Learner 异步运行的基座)
- B-INF-4:分布式锁(Belief Store / Skill Library 并发安全)
- B-BIZ-12:fetchWithRetry 幂等模式

#### Phase 3 调整(Day 61-90)

在原 Phase 3(人类通道)基础上**加入**:
- **B-BIZ-1:Gitspace 等价物**(轻量版:Docker dev container + VSCode 远程)
- B-INF-5/6:LiveLog + SSE 实时通道
- B-BIZ-7:VSCode 集成(其他 IDE 留接口)
- B-ENG-7:Swagger / OpenAPI 自动生成
- B-BIZ-10:Secret 抽象层

#### Phase 4(原文档没有,建议新增,Day 91-120)

**"工业化阶段"** —— 专门补足借鉴 Harness 的剩余工业件:
- B-BIZ-5:Auth 抽象
- B-BIZ-6:Infrastructure Provider
- B-BIZ-11:Webhook + event-driven 集成
- B-INF-8:Cache
- B-INF-9:Metric service
- B-ENG-5:深度 lint

#### Phase 5(原文档没有,建议新增,Day 121+)

**"多 agent + 多模型阶段"** —— 把 v5 独立价值发挥到位:
- 引入 B-BIZ-4:多 AIAgent 接入(Claude Code、OpenAI 的 Codex 风格、Gemini、本地 Ollama)
- 引入 `compired_0619.md` §9 的 B-LE-2(orchestrator-workers)、B-LE-3(adversarial verification)
- 真正测试 v5 §06 的学习曲线

### 9.3 给 v5 的"避免陷阱"建议

#### 9.3.1 不要把 Harness 业务模块"全量搬运"

- Harness 有 git / pipeline / registry —— v5 **不需要这些**(v5 不是 DevOps 平台)
- 借鉴的是**基础设施抽象**和**架构模式**,不是业务

#### 9.3.2 不要把 v5 内核搞重

- v5 §00 §四明确"微内核 ≤ 5000 行"
- 所有借鉴能力都应放在**外围**(类似 Harness 把 events / pubsub / lock 放在 root)
- 内核只协调,不实现

#### 9.3.3 不要把 AI Task 设计为"和 Goal 平级"

- Harness 的 AI Task 是"一个 job"
- v5 的 Goal 是"一个目标"
- 在 v5 中,**Goal 就是 AI Task** —— 不要双轨制
- 把 AIUsageMetric 直接挂到 Goal 上,不要新建 AITask 表

#### 9.3.4 不要把 Gitspace 做成 Harness 那么重

- Harness 的 Gitspace 是完整 IDE + IDE 服务器 + 多协议
- v5 早期只需"AI 跑在 Docker dev container 里,用户用 VSCode Remote 连进去"
- < 500 行就能达到核心价值

#### 9.3.5 不要忽略 v5 的"涌现"独立性

- 借鉴 Harness 是为了**让 v5 站得住、跑得起来**
- 不是**变成 Harness**
- v5 的 belief / reflection / skill / 4 角色 / 多 agent / 学习曲线 **必须保留** —— 这是 v5 存在的理由

### 9.4 给读者的最终判断

| 你想做什么 | 选哪个 |
|-----------|--------|
| 立即上生产的 DevOps + 给团队装 AI | **Harness OSS** |
| 给已有平台加单一 AI agent 入口 | 借鉴 Harness OSS 的 AI Task 模式 |
| 探索 AI 涌现 / 长期学习 / 多 agent | **v5** |
| 想让 v5 落地为生产可用产品 | **v5 + 借鉴 Harness 基础设施基座** |
| 想让 Harness 长出真正的多 agent / 学习能力 | **Harness + 借鉴 v5 的认知模型** |

**最重要的判断**:

> v5 不应该把 Harness OSS 当作竞争对手,而应当作"我未来 1-2 年要走的路上,前人已经把工程基础设施铺好了的参考"。把 Harness 工业件**复制粘贴(架构而非代码)** 是 v5 落地的最快路径。v5 真正不可替代的部分是上层 —— 把这部分做扎实,下面的基础设施直接借鉴。

---

## 附录 A:本文档使用的 harness-main 关键文件清单

| 编号 | 文件 / 目录 | 用途 |
|------|-----------|------|
| H-A1 | `README.md` | 项目自述 |
| H-A2 | `types/ai_task.go` | AITask + AIUsageMetric schema |
| H-A3 | `types/ai_agent_auth.go` | Agent auth |
| H-A4 | `types/enum/ai_agent.go` | AIAgent 枚举 |
| H-A5 | `types/enum/ai_task_state.go` | AITask 状态机 |
| H-A6 | `types/enum/ai_task_event.go` | AITask 事件类型 |
| H-A7 | `app/events/aitask/events.go` | AI Task 事件载荷 |
| H-A8 | `app/services/aitaskevent/handler.go` | AI Task handler(启动逻辑) |
| H-A9 | `app/services/aitaskevent/service.go` | AI Task 服务装配 |
| H-A10 | `app/store/database/migrate/postgres/0147_create_table_ai_task.up.sql` | AI Task 数据库表 |
| H-A11 | `app/gitspace/orchestrator/orchestrator_trigger.go` | TriggerAITask 实现 |
| H-A12 | `app/gitspace/orchestrator/ide/` | 5 种 IDE 集成 |
| H-A13 | `events/`, `pubsub/`, `job/`, `lock/`, `livelog/`, `audit/`, `cache/`, `blob/` 等基础设施模块 | 基础设施基座 |
| H-A14 | `Makefile`, `Dockerfile`, `charts/` | 工程实践 |
| H-A15 | `app/services/` 47 个子服务 | 业务能力分解参考 |

## 附录 B:本对比文档的局限性声明

1. **未跑通 Harness OSS** —— 本文基于代码阅读,未实际 `docker run -d ... harness/harness`。可能有运行时细节未捕捉。
2. **未读 Harness 完整文档** —— `developer.harness.io` 的完整开发者文档未通读;若有重要架构细节遗漏,以官方文档为准。
3. **v5 仍是设计阶段** —— v5 的"对手是 Harness"或"借鉴清单"在 Phase 1-3 实施过程中可能修订。
4. **未对比 Harness 商业版** —— 本文只对比 Harness OSS,不涉及 Harness 商业 CI/CD 平台。商业版可能有更多 AI / agent 能力未开源。
5. **AI Agent 数仅 1 个** —— Harness 当前仅集成 Claude Code,未来扩展时本文 §6.1 的演进信号可能改写。

## 附录 C:与 compired_0619.md 的关系

| 文档 | 对比对象 | 范围 |
|------|---------|------|
| `compired_0619.md` | v5 vs. Anthropic 三种工程范式(Prompt / Harness / Loop Engineering) | Anthropic 语境的"工程哲学" |
| `compired_0619_2.md`(**本文**) | v5 vs. Harness OSS(Harness 公司的 DevOps 开源平台) | 一个具体工业代码库的工程能力 |

**两份文档互补**:
- `compired_0619.md` 给 v5 提供**思想层**的对比与借鉴
- `compired_0619_2.md` 给 v5 提供**工程实施层**的对比与借鉴
- 一起阅读可获得"v5 应该往哪个方向走 + 路上有什么前人铺好的基础设施"的完整视图

---

> **生成结束**。本文档严格基于 `harness-main/` 仓库的代码阅读 + `v5/` 设计文档,未修改任何已有文件。
> 如对某项结论有疑问,可直接查阅附录 A 中列出的 harness-main 文件复核。

