# v7 项目目录结构

> 完整的 v7 仓库目录规划,支持高内聚低耦合、可扩展、可维护。

---

## 一、Monorepo 顶层结构

```
v7/                                  # Monorepo 根
├── .github/                          # GitHub 配置
│   ├── workflows/                    # GitHub Actions
│   │   ├── ci.yml                    # 主 CI
│   │   ├── release.yml               # 发布
│   │   ├── docs.yml                  # 文档构建
│   │   └── security.yml              # 安全扫描
│   ├── ISSUE_TEMPLATE/               # Issue 模板
│   ├── PULL_REQUEST_TEMPLATE.md      # PR 模板
│   └── CODEOWNERS                    # 代码所有者
├── .vscode/                          # VS Code 配置
│   ├── settings.json
│   ├── extensions.json
│   └── launch.json
├── docker/                           # Docker 配置
│   ├── Dockerfile                    # 主镜像
│   ├── Dockerfile.dev                # 开发镜像
│   ├── docker-compose.yml            # 完整堆栈
│   ├── docker-compose.dev.yml        # 开发堆栈
│   └── entrypoint.sh
├── k8s/                              # Kubernetes 清单
│   ├── base/                         # 基础
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   └── configmap.yaml
│   ├── overlays/                     # 环境覆盖
│   │   ├── dev/
│   │   ├── staging/
│   │   └── prod/
│   └── kustomization.yaml
├── scripts/                          # 运维脚本
│   ├── bootstrap.sh                  # 项目初始化
│   ├── lint.sh
│   ├── test.sh
│   ├── coverage.sh
│   ├── migrate.sh                    # DB migration
│   ├── seed.sh
│   └── release.sh
├── tools/                            # 开发工具
│   ├── codegen/                      # 代码生成
│   ├── mocks/                        # Mock 数据
│   └── fixtures/                     # 测试 fixture
├── docs/                             # 用户文档(架构、API、教程)
│   ├── architecture/
│   ├── api/
│   ├── tutorials/
│   ├── deployment/
│   └── operations/
├── packages/                         # Python 包
│   └── (见下文)
├── tests/                            # 顶层集成测试
│   ├── integration/                  # 跨包集成
│   ├── e2e/                          # 端到端
│   └── load/                         # 性能/负载
├── configs/                          # 配置示例
│   ├── default.yaml
│   ├── development.yaml
│   ├── production.yaml
│   └── profiles/
│       ├── claude-sonnet.yaml
│       ├── gpt-4o.yaml
│       └── local-qwen.yaml
├── pyproject.toml                    # 项目配置(uv)
├── uv.lock                           # 锁定文件
├── .python-version                   # Python 版本
├── .gitignore
├── .gitattributes
├── .editorconfig
├── .pre-commit-config.yaml           # Pre-commit hooks
├── .dockerignore
├── Makefile                          # 任务快捷方式
├── README.md                         # 项目主 README
├── CHANGELOG.md                      # 变更日志
├── CONTRIBUTING.md                   # 贡献指南
├── SECURITY.md                       # 安全策略
├── CODE_OF_CONDUCT.md                # 行为准则
└── LICENSE                           # Apache-2.0
```

---

## 二、Python 包结构(Monorepo with `uv workspaces`)

### 2.1 包列表

```
packages/
├── v7-core/                  # L1 Kernel + 原语(必选)
├── v7-agents/                # L2 Agent Profiles
├── v7-cognition/             # L3 Memory + Context + Constraint + Belief
├── v7-services/              # L4 Multi-agent + Hooks + Tasks + PMP
├── v7-infra/                 # L0 Adapters
├── v7-channels/              # L5 Channels(CLI/HTTP/Slack/...)
├── v7-cli/                   # CLI 入口
├── v7-shared/                # 横切关注点(config/errors/types)
├── v7-testing/               # 测试工具(独立测试包)
└── v7-benchmarks/            # 性能基准
```

### 2.2 每个包的内部结构

```
packages/v7-core/
├── pyproject.toml
├── README.md
├── src/
│   └── v7_core/
│       ├── __init__.py
│       ├── _version.py
│       ├── primitives/
│       │   ├── __init__.py
│       │   ├── goal.py
│       │   ├── plan.py
│       │   ├── action.py
│       │   ├── observation.py
│       │   ├── belief.py
│       │   ├── value.py
│       │   ├── request.py
│       │   ├── constraint.py
│       │   └── contract.py
│       ├── kernel/
│       │   ├── __init__.py
│       │   ├── loop.py
│       │   ├── state.py
│       │   └── invariants.py       # I-1 ~ I-12 检查函数
│       ├── runtime/
│       │   ├── __init__.py
│       │   ├── agent.py
│       │   ├── instance.py
│       │   ├── harness.py
│       │   ├── session.py
│       │   ├── operation.py
│       │   ├── turn.py
│       │   └── supervisor.py
│       ├── protocol/
│       │   ├── __init__.py
│       │   ├── messages.py
│       │   ├── v7mp.py
│       │   └── errors.py           # 50+ V7Error
│       └── py.typed               # PEP 561
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── unit/
    │   ├── primitives/
    │   │   ├── test_goal.py
    │   │   ├── test_plan.py
    │   │   └── ...
    │   ├── kernel/
    │   │   ├── test_loop.py       # 主循环测试
    │   │   └── test_invariants.py
    │   ├── runtime/
    │   └── protocol/
    ├── functional/
    │   └── test_kernel_loop_e2e.py
    ├── fixtures/
    │   └── mock_actions.py
    └── conftest.py
```

---

## 三、各包详细结构

### 3.1 v7-shared(横切关注点)

```
packages/v7-shared/
├── src/v7_shared/
│   ├── __init__.py
│   ├── config.py                # 统一配置加载
│   ├── errors.py                # V7Error 基类
│   ├── types.py                 # 公共类型(IDs/时间)
│   ├── constants.py             # 常量
│   ├── logging.py               # 结构化日志
│   ├── i18n.py                  # 国际化
│   ├── ids.py                   # ULID 生成
│   ├── time.py                  # 时间工具
│   ├── validation.py            # Pydantic 工具
│   └── py.typed
└── tests/
    ├── unit/
    └── conftest.py
```

### 3.2 v7-infra(基础设施)

```
packages/v7-infra/
├── src/v7_infra/
│   ├── __init__.py
│   ├── persistence/
│   │   ├── __init__.py
│   │   ├── adapter.py            # PersistenceAdapter Protocol
│   │   ├── sqlite.py
│   │   ├── postgres.py
│   │   ├── redis.py
│   │   └── memory.py            # 内存版(测试用)
│   ├── sandbox/
│   │   ├── __init__.py
│   │   ├── adapter.py            # SandboxAdapter Protocol
│   │   ├── local.py
│   │   ├── docker.py
│   │   ├── firecracker.py
│   │   ├── podman.py
│   │   └── wasm.py
│   ├── vector/
│   │   ├── __init__.py
│   │   ├── adapter.py            # VectorStore Protocol
│   │   ├── qdrant.py
│   │   ├── pgvector.py
│   │   └── chroma.py
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── adapter.py            # GraphStore Protocol
│   │   ├── neo4j.py
│   │   └── memory.py
│   ├── observability/
│   │   ├── __init__.py
│   │   ├── tracer.py             # OTel Tracer 封装
│   │   ├── metrics.py            # Prometheus metrics
│   │   ├── logger.py             # 结构化日志
│   │   └── health.py             # 健康检查
│   ├── secrets/
│   │   ├── __init__.py
│   │   ├── manager.py            # SecretManager
│   │   ├── kms.py                # KMS 集成
│   │   └── env.py                # 环境变量
│   └── py.typed
└── tests/
    ├── unit/                     # 每个 adapter 单元测试
    ├── integration/              # 真实数据库集成(可选)
    └── conftest.py
```

### 3.3 v7-core(Kernel + 原语)

```
packages/v7-core/
├── src/v7_core/
│   ├── __init__.py
│   ├── _version.py
│   ├── primitives/
│   │   ├── __init__.py
│   │   ├── goal.py             # Goal + GoalStatus
│   │   ├── plan.py             # Plan + PlanStep + PlanGraph
│   │   ├── action.py           # Action + ActionStatus
│   │   ├── observation.py      # Observation
│   │   ├── belief.py           # Belief + BeliefSource
│   │   ├── value.py            # Value + ValueRecommendation
│   │   ├── request.py          # Request
│   │   ├── constraint.py       # Constraint
│   │   └── contract.py         # Contract
│   ├── kernel/
│   │   ├── __init__.py
│   │   ├── loop.py             # 250 行主循环
│   │   ├── state.py            # KernelState
│   │   ├── invariants.py       # I-1 ~ I-12 强制检查
│   │   └── checkpoint.py       # 检查点
│   ├── runtime/
│   │   ├── __init__.py
│   │   ├── agent.py            # Agent(代码模块)
│   │   ├── instance.py         # AgentInstance(URL id)
│   │   ├── harness.py          # Harness(运行时)
│   │   ├── session.py          # Session
│   │   ├── operation.py        # Operation
│   │   ├── turn.py             # Turn
│   │   └── supervisor.py       # Supervisor
│   ├── protocol/
│   │   ├── __init__.py
│   │   ├── messages.py         # 50+ MessageType
│   │   ├── v7mp.py             # V7 Message Protocol
│   │   └── errors.py           # 50+ V7Error 子类
│   └── py.typed
└── tests/
    ├── unit/
    │   ├── primitives/
    │   │   ├── test_goal.py
    │   │   ├── test_plan.py
    │   │   ├── test_action.py
    │   │   ├── test_observation.py
    │   │   ├── test_belief.py
    │   │   ├── test_value.py
    │   │   ├── test_request.py
    │   │   ├── test_constraint.py
    │   │   └── test_contract.py
    │   ├── kernel/
    │   │   ├── test_loop.py
    │   │   ├── test_state.py
    │   │   ├── test_invariants.py
    │   │   └── test_checkpoint.py
    │   ├── runtime/
    │   │   ├── test_agent.py
    │   │   ├── test_session.py
    │   │   ├── test_supervisor.py
    │   │   └── ...
    │   └── protocol/
    │       ├── test_messages.py
    │       └── test_errors.py
    ├── functional/
    │   └── test_kernel_full_cycle.py
    └── property/                # Property-based testing
        └── test_invariants_property.py
```

### 3.4 v7-agents(Agent Profile)

```
packages/v7-agents/
├── src/v7_agents/
│   ├── __init__.py
│   ├── profile.py               # AgentProfile
│   ├── executor.py              # Agent Executor
│   ├── workflow.py              # 5 种 Workflow 模式
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── system_prompts.py    # 8 个内置 profile
│   │   └── task_prompts.py
│   ├── subagents/
│   │   ├── __init__.py
│   │   └── manager.py           # 5 个内置 + 自定义
│   └── py.typed
├── profiles/                    # 内置 Profile 配置
│   ├── general-purpose.yaml
│   ├── explore.yaml
│   ├── plan.yaml
│   ├── code-reviewer.yaml
│   ├── debugger.yaml
│   └── security-auditor.yaml
└── tests/
    ├── unit/
    └── functional/
```

### 3.5 v7-cognition(认知层)

```
packages/v7-cognition/
├── src/v7_cognition/
│   ├── __init__.py
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── layer.py             # MemoryLayer 抽象
│   │   ├── l0_conversation.py
│   │   ├── l1_session.py
│   │   ├── l2_project.py
│   │   ├── l3_individual.py
│   │   ├── l4_company.py
│   │   ├── l5_domain.py
│   │   ├── extractor.py         # 自动提取
│   │   ├── rationalizer.py      # 合理性检查
│   │   ├── integrator.py        # 加入方式决策
│   │   └── archiver.py          # 归档/衰减
│   ├── context/
│   │   ├── __init__.py
│   │   ├── engineer.py          # ContextEngineer
│   │   ├── compressor.py       # 4 级压缩
│   │   ├── reference.py         # 引用系统
│   │   └── loader.py            # 按需加载
│   ├── constraint/
│   │   ├── __init__.py
│   │   ├── graph.py             # Constraint Graph
│   │   ├── drift_detector.py   # T-2 算法
│   │   ├── propagator.py       # I-12
│   │   └── state_machine.py
│   ├── belief/
│   │   ├── __init__.py
│   │   ├── store.py             # Bayesian BeliefStore
│   │   ├── updater.py           # Bayesian + Kalman
│   │   └── decay.py             # 衰减
│   ├── intent/
│   │   ├── __init__.py
│   │   ├── parser.py            # 语义层
│   │   ├── analyzer.py          # 语用层
│   │   └── reasoner.py          # 对话层
│   ├── knowledge/
│   │   ├── __init__.py
│   │   └── kg.py                # Knowledge Graph 操作
│   └── py.typed
└── tests/
    ├── unit/
    │   ├── memory/
    │   │   ├── test_l0_conversation.py
    │   │   ├── test_l2_project.py
    │   │   ├── test_extractor.py
    │   │   └── ...
    │   ├── context/
    │   │   ├── test_compressor.py
    │   │   └── test_reference.py
    │   ├── constraint/
    │   │   ├── test_graph.py
    │   │   ├── test_drift_detector.py
    │   │   └── test_propagator.py
    │   ├── belief/
    │   │   ├── test_bayesian.py
    │   │   └── test_decay.py
    │   └── intent/
    └── functional/
        └── test_memory_extraction_e2e.py
```

### 3.6 v7-services(服务层)

```
packages/v7-services/
├── src/v7_services/
│   ├── __init__.py
│   ├── orchestration/                # 任务编排
│   │   ├── __init__.py
│   │   ├── orchestrator.py            # V7TaskOrchestrator
│   │   ├── scheduler.py               # Cron + Interval
│   │   ├── executor.py                # Durable execution
│   │   ├── conditions.py              # Condition engine
│   │   ├── history.py                 # Event Sourcing
│   │   ├── hooks_bridge.py            # Hook 集成
│   │   └── tasks/
│   │       ├── __init__.py
│   │       ├── scheduled.py
│   │       ├── one_time.py
│   │       ├── conditional.py
│   │       ├── hook_triggered.py
│   │       └── dependent.py
│   ├── multiagent/                    # 多 Agent 协议
│   │   ├── __init__.py
│   │   ├── delegate.py                # 同步 in-turn
│   │   ├── kanban.py                  # 异步 durable
│   │   ├── cron.py                    # 定时
│   │   ├── contract_net.py            # CNP
│   │   ├── auction.py                 # Vickrey + Combinatorial
│   │   ├── consensus.py               # Raft-inspired
│   │   ├── deadlock.py                # WFG + Banker's + Wound-Wait
│   │   ├── race.py                    # Priority Inheritance
│   │   └── supervisor.py              # Monitor-Actor
│   ├── hooks/                         # 35 事件 Hook
│   │   ├── __init__.py
│   │   ├── registry.py                # Hook 注册
│   │   ├── executor.py                # 执行(command/http/prompt/python/webhook/agent)
│   │   ├── events.py                  # 35 事件定义
│   │   └── builtin/
│   │       ├── security.py
│   │       ├── auto_format.py
│   │       └── auto_commit.py
│   ├── pmp/                           # PMP
│   │   ├── __init__.py
│   │   ├── wbs.py                     # Work Breakdown
│   │   ├── raci.py                    # Responsibility
│   │   ├── risk_register.py           # Risk + Monte Carlo
│   │   ├── change_control.py          # Change Control + Baseline
│   │   └── monte_carlo.py
│   ├── safety/                        # 安全
│   │   ├── __init__.py
│   │   ├── policy.py                  # PolicyEngine
│   │   ├── moderator.py               # 输出审核
│   │   ├── pii_filter.py              # PII 检测
│   │   ├── injection_detector.py      # Prompt Injection
│   │   └── red_team.py                # 红队
│   ├── security/                      # Security
│   │   ├── __init__.py
│   │   ├── iam.py                     # AuthN/AuthZ
│   │   ├── secret_manager.py
│   │   ├── audit.py
│   │   └── rate_limit.py
│   └── py.typed
└── tests/
    ├── unit/
    │   ├── orchestration/
    │   ├── multiagent/
    │   ├── hooks/
    │   ├── pmp/
    │   ├── safety/
    │   └── security/
    ├── functional/
    │   ├── test_cnp_workflow.py
    │   ├── test_auction.py
    │   ├── test_consensus.py
    │   └── test_deadlock_detection.py
    └── integration/
```

### 3.7 v7-channels(通道层)

```
packages/v7-channels/
├── src/v7_channels/
│   ├── __init__.py
│   ├── adapter.py                     # ChannelAdapter Protocol
│   ├── gateway.py                     # Gateway(消息路由)
│   ├── session_router.py              # SessionRouter
│   ├── cli_channel.py
│   ├── http_channel.py
│   ├── websocket_channel.py
│   ├── sse_channel.py
│   ├── slack_channel.py
│   ├── discord_channel.py
│   ├── telegram_channel.py
│   ├── email_channel.py
│   ├── voice_channel.py
│   ├── web_channel.py
│   └── py.typed
└── tests/
    ├── unit/
    └── integration/
```

### 3.8 v7-cli(CLI 入口)

```
packages/v7-cli/
├── src/v7_cli/
│   ├── __init__.py
│   ├── __main__.py                   # python -m v7_cli
│   ├── main.py                       # CLI 入口
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── run.py                    # v7 run
│   │   ├── exec.py                   # v7 exec
│   │   ├── chat.py                   # v7 chat(交互)
│   │   ├── init.py                   # v7 init
│   │   ├── import_cc.py              # v7 import(claude code)
│   │   ├── import_codex.py           # v7 import-codex
│   │   ├── status.py
│   │   ├── logs.py
│   │   ├── config.py
│   │   ├── mcp.py
│   │   ├── skills.py
│   │   ├── blueprints.py
│   │   └── auth.py
│   ├── tui/
│   │   ├── __init__.py
│   │   ├── app.py                     # Textual App
│   │   ├── screens/
│   │   │   ├── chat.py
│   │   │   ├── status.py
│   │   │   ├── tasks.py
│   │   │   └── logs.py
│   │   └── widgets.py
│   └── py.typed
└── tests/
    ├── unit/
    │   └── commands/
    └── functional/
        └── test_cli_workflow.py
```

### 3.9 v7-testing(独立测试包)

```
packages/v7-testing/
├── src/v7_testing/
│   ├── __init__.py
│   ├── factories.py                  # 工厂函数
│   ├── mocks/                         # Mock 对象
│   │   ├── __init__.py
│   │   ├── llm.py                    # MockLLM
│   │   ├── persistence.py
│   │   ├── sandbox.py
│   │   └── channel.py
│   ├── fixtures/                      # 测试数据
│   │   ├── __init__.py
│   │   ├── beliefs.py
│   │   ├── constraints.py
│   │   └── tasks.py
│   ├── assertions.py                 # 自定义断言
│   └── conftest.py                    # pytest fixture
└── tests/
    └── unit/
```

### 3.10 v7-benchmarks(性能基准)

```
packages/v7-benchmarks/
├── src/v7_benchmarks/
│   ├── __init__.py
│   ├── kernel_bench.py
│   ├── memory_bench.py
│   ├── context_bench.py
│   └── multiagent_bench.py
├── scenarios/
│   ├── 50_tasks.json
│   └── learning_curve.json
└── tests/
    └── unit/
```

---

## 四、依赖关系(workspace 配置)

### 4.1 uv workspaces 配置

```toml
# 根 pyproject.toml
[project]
name = "v7"
version = "7.0.0"
requires-python = ">=3.11,<3.14"

[tool.uv.workspace]
members = [
    "packages/v7-shared",
    "packages/v7-core",
    "packages/v7-agents",
    "packages/v7-cognition",
    "packages/v7-services",
    "packages/v7-infra",
    "packages/v7-channels",
    "packages/v7-cli",
    "packages/v7-testing",
    "packages/v7-benchmarks",
]

[tool.uv.sources]
v7-shared   = { workspace = true }
v7-core     = { workspace = true }
# ... 其他内部包
```

### 4.2 依赖方向

```
v7-cli ────────────┐
    ↓              │
v7-channels ──┐   │
    ↓         ↓   ↓
v7-services ──┤
    ↓         ↓
v7-cognition ─┤
    ↓         ↓
v7-agents ────┤
    ↓         ↓
v7-core ──────┤
    ↓         ↓
v7-infra ─────┘
    ↓
v7-shared(横切,所有包依赖)
```

---

## 五、文档结构

### 5.1 代码内文档

- **每个模块**: 顶部 docstring 说明用途
- **每个类**: 用途 + 例子
- **每个函数**: Google 风格 docstring
- **复杂逻辑**: inline 注释说明 "why" 而非 "what"

### 5.2 设计文档

- `v7/` 目录(89 篇设计文档,**已完成**)
- `v7_impl/` 目录(实现规范,**本文档**)

### 5.3 用户文档

```
docs/
├── getting-started/
│   ├── installation.md
│   ├── quickstart.md
│   └── first-task.md
├── architecture/
│   ├── overview.md        # 链接到 v7/00_FOUNDATION_MANIFEST.md
│   ├── kernel.md          # 链接到 v7/20_KERNEL_ARCHITECTURE.md
│   └── ...
├── api/
│   ├── core.md
│   ├── agents.md
│   └── ...
├── tutorials/
│   ├── 01-create-profile.md
│   ├── 02-run-first-task.md
│   └── ...
├── deployment/
│   ├── docker.md
│   ├── kubernetes.md
│   └── observability.md
└── operations/
    ├── runbook.md
    └── troubleshooting.md
```

### 5.4 API 参考(自动生成)

- 由 `mkdocs` + `mkdocstrings` 自动从 docstring 生成
- 部署到 GitHub Pages
- 每次 release 自动更新

---

## 六、扩展性指南

### 6.1 添加新 Adapter

```
1. 在 packages/v7-infra/src/v7_infra/<category>/ 创建:
   - adapter.py(继承 Protocol)
   - <new_backend>.py
2. 在 packages/v7-infra/tests/ 添加:
   - test_<new_backend>.py
3. 在 packages/v7-infra/src/v7_infra/<category>/__init__.py 注册
4. 添加文档
```

### 6.2 添加新 Agent Profile

```
1. 在 packages/v7-agents/profiles/ 创建 new_profile.yaml
2. 在 packages/v7-agents/src/v7_agents/profile.py 添加引用
3. 添加测试
```

### 6.3 添加新 Hook

```
1. 在 packages/v7-services/src/v7_services/hooks/events.py 添加事件类型
2. 在 packages/v7-services/src/v7_services/hooks/executor.py 添加 handler
3. 在 packages/v7-services/tests/ 添加测试
```

### 6.4 添加新 Channel

```
1. 在 packages/v7-channels/src/v7_channels/ 创建 new_channel.py
2. 实现 ChannelAdapter Protocol
3. 注册到 Gateway
4. 添加测试
```

---

## 七、命名规范

### 7.1 文件命名

- **snake_case**: `kernel_loop.py`, `memory_store.py`
- **测试**: `test_<module>.py`
- **Fixture**: `conftest.py`
- **YAML 配置**: `lowercase-with-hyphens.yaml`

### 7.2 类命名

- **PascalCase**: `KernelState`, `MemoryLayer`
- **接口**: 名词或形容词,无前缀(`Iterable`, `Comparable`)
- **抽象类**: `Abstract<Name>` 或 `Base<Name>`
- **异常**: `<Error>Error` 后缀

### 7.3 函数命名

- **动词**: `update_belief`, `propagate_constraint`
- **私有**: `_` 前缀: `_validate_invariant`
- **Async**: 无 `async_` 前缀(类型注解表明)
- **Getter/Setter**: `get_<name>`, `set_<name>`(或 `@property`)

### 7.4 常量

- **UPPER_SNAKE**: `MAX_TOKENS`, `DEFAULT_CACHE_TTL`
- **文件顶部**: 紧跟 imports 后

### 7.5 ID 生成

- **ULID**: `GoalId`, `SessionId`, `BeliefId`(`ulid` 库)

---

## 八、版本控制

### 8.1 Git 配置

```
.gitignore 包含:
- __pycache__/
- *.pyc
- .venv/
- .env
- *.db
- node_modules/
- dist/
- build/
- .pytest_cache/
- .mypy_cache/
- .ruff_cache/
- coverage/
```

### 8.2 分支策略

```
main          - 生产分支(受保护)
├── develop   - 开发分支
├── feature/* - 功能分支
├── fix/*     - Bug 修复分支
├── docs/*    - 文档分支
└── release/* - 发布分支
```

### 8.3 Commit 规范

Conventional Commits:

```
feat(kernel): add supervisor with 5 check types
fix(memory): resolve belief decay race condition
docs(api): update CLI reference
test(agents): add tests for profile loading
refactor(services): split hooks into submodules
chore(deps): upgrade pydantic to 2.10
```

### 8.4 版本号

Semantic Versioning:

```
7.0.0
├── 7.0.0 - Phase 0-6 完成(初始发布)
├── 7.1.0 - Phase 7(高级特性)
├── 7.0.x - Bug 修复
```

---

> **下一步**: [03_MODULE_DESIGN.md](./03_MODULE_DESIGN.md)