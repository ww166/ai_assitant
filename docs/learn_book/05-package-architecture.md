# 05 · 10 个包的分层架构

> 仓库是一个 uv monorepo,`pyproject.toml` 第 25-37 行用 `[tool.uv.workspace]` 声明了 10 个成员。这一章讲清楚它们的依赖方向、职责边界、版本同步。

---

## 分层图

```
L5 ────────────────────────────────────────────────────────
  v7-channels   v7-cli            v7-benchmarks
  (协议适配)     (Typer 入口)       (性能基线)
  ▲             ▲                  ▲
  │             │                  │
L4 ────────────┴──────────────────┘
  v7-services
  (orchestration + multiagent + hooks + safety +
   security + quality + pmp + resilience + cost)
  ▲
  │
L3 ─────────────┐
  v7-cognition │
  (memory + context + constraint + belief + │
   intent + knowledge + learning) │
  ▲
  │
L2 ─────────────┴────────────┐
  v7-agents                   │
  (profile + workflow +       │
   subagent + prompt)         │
  ▲                           │
  │                           │
L1 ──────────────────────┐    │
  v7-core               │    │
  (8 primitives +       │    │
   KernelLoop + Runtime │    │
   + Supervisor +       │    │
   12 invariants)       │    │
  ▲                     │    │
  │                     │    │
L0 ─────────────────────┴────┴──────────────────
  v7-infra   (persistence + sandbox + vector +
              graph + secrets + observability)
  ▲
  │
Cross-cutting ──────────────────────────────────
  v7-shared  (ids + errors + config + logging +
              time + validation)
  ▲
  │
Testing ───────────────────────────────────────
  v7-testing  (MockLLM + factories + assertions)
```

> 图里所有 `▲` 箭头方向是 **"依赖"**(L5 依赖 L4 依赖 L3 ...),**L5 永远不能被 L0 引用**。

## 10 个包一句话

| 包 | 一句话 | 关键路径 |
|---|---|---|
| **v7-shared** | 横切关注点(ids / errors / config / logging / time / validation),所有包都依赖 | `packages/v7-shared/src/v7_shared/` |
| **v7-core** | 微内核 + 8 原语 + KernelLoop + Runtime + Supervisor + 12 不变量 | `packages/v7-core/src/v7_core/` |
| **v7-agents** | Agent Profile / Workflow / Subagent / Prompt 模板 | `packages/v7-agents/src/v7_agents/` |
| **v7-cognition** | 6 层记忆 / Context / Constraint / Belief / Intent / Knowledge Graph / Learning | `packages/v7-cognition/src/v7_cognition/` |
| **v7-services** | 任务编排 / 多 Agent 协议 / Hooks / Safety / Security / Quality / PMP / Resilience / Cost | `packages/v7-services/src/v7_services/` |
| **v7-infra** | 5 个 Adapter:persistence / sandbox / vector / graph / secrets / observability | `packages/v7-infra/src/v7_infra/` |
| **v7-channels** | 17 个通道适配器:cli / http / ws / slack / discord / telegram / ... | `packages/v7-channels/src/v7_channels/` |
| **v7-cli** | Typer 入口,把 v7 暴露成 `v7` 命令 | `packages/v7-cli/src/v7_cli/` |
| **v7-testing** | 测试工具:MockLLM / factories / assertions,只用于 tests | `packages/v7-testing/src/v7_testing/` |
| **v7-benchmarks** | pytest-benchmark 性能基线 | `packages/v7-benchmarks/src/v7_benchmarks/` |

## 依赖方向(强制规则)

`pyproject.toml` 的 `dependencies` 段把这条单向链写成机器可读的形式。例如 `v7-cognition/pyproject.toml` 应该 `dependencies = ["v7-shared>=7.0.0", "v7-core>=7.0.0"]`,**不能**加 `v7-services` 或 `v7-channels`。

| 包 | 允许依赖 |
|---|---|
| v7-shared | (无内部依赖) |
| v7-testing | v7-shared |
| v7-infra | v7-shared |
| v7-core | v7-shared, v7-infra |
| v7-agents | v7-shared, v7-core, v7-infra |
| v7-cognition | v7-shared, v7-core, v7-infra |
| v7-services | v7-shared, v7-core, v7-agents, v7-cognition, v7-infra |
| v7-channels | v7-shared, v7-core, v7-cognition, v7-services, v7-infra |
| v7-cli | v7-shared, v7-channels(以及上面全部,用于 `v7 status` 报数) |
| v7-benchmarks | 任何包(用于基准) |

> **判断"循环依赖"的最快方法**:`grep -r "from v7_X" packages/v7_Y/src/`,看 X 是不是 X ≥ Y(下层不能 import 上层)。

## 各包的关键文件速查

### v7-shared

```
src/v7_shared/
├── ids.py        # ID 生成(NanoID + UUIDv7 混合)
├── errors.py     # 错误码体系(V7Error 基类 + 30+ 子类)
├── config.py     # Pydantic Settings
├── logging.py    # 结构化 JSON 日志
├── time.py       # 时钟抽象(便于测试冻结)
└── validation.py # Pydantic validators 复用
```

### v7-core

```
src/v7_core/
├── primitives/        # 8 原语:Goal / Plan / PlanStep / Action / Observation /
│                      #         Belief / Value / Request / Constraint / Contract
├── kernel/
│   ├── loop.py        # 11 阶段主循环(Supervisor → Invariant → ... → Done)
│   └── invariants.py  # 12 条不变量(I-1 ~ I-12)
├── runtime/           # KernelRuntime,PlanExecutor
├── supervisor/        # 5 类 Check + ViolationAction
└── state/             # 状态机
```

### v7-cognition

```
src/v7_cognition/
├── memory/            # L0~L5 六层
├── context/           # Context Window 管理
├── constraint/        # Constraint Graph + I-12
├── belief/            # Bayesian Belief Store
├── intent/            # Intent Recognition
├── knowledge/         # KG adapter
└── learning/          # Reflection + Devil's Advocate + Skill Curator
```

### v7-services

```
src/v7_services/
├── orchestration/     # TaskScheduler(5 种 Task 类型)
├── multiagent/        # CNP / Raft-inspired / WFG 死锁检测
├── hooks/             # 38 事件 + 6 类 Executor
├── lifecycle/         # 14 状态机
├── safety/            # PolicyEngine + OutputModerator + PII Filter
├── security/          # IAM + RBAC + Audit + Rate Limiter
├── quality/           # 5-Level Validation
├── pmp/               # WBS / RACI / Risk Register / CCB
├── resilience/        # Circuit Breaker / Retry / Bulkhead
├── cost/              # Token 计数 / 预算 / 熔断
├── mcp/               # MCP Client/Server
├── a2a/               # A2A Client/Server + Agent Card
├── tools/             # Tool Registry
├── skills/            # Skill 加载 + 调度
└── prompt/            # Prompt 模板 + Jinja
```

### v7-infra

```
src/v7_infra/
├── persistence/       # SQLite / Postgres / Redis adapter
├── sandbox/           # Docker sandbox adapter
├── vector/            # Qdrant / pgvector adapter
├── graph/             # Neo4j / NetworkX adapter
├── secrets/           # Secrets Manager(支持 Vault / AWS SM / env)
├── llm/               # LiteLLM 客户端封装
└── observability/     # OTel setup + Tracer + Meter
```

### v7-channels

```
src/v7_channels/
├── http_server.py     # FastAPI app(本手册 §04 详解)
├── metrics.py         # Prometheus 指标(本手册 §13 详解)
├── ws/                # WebSocket 通道
├── slack/             # Slack SDK 适配
├── discord/           # Discord SDK 适配
└── telegram/          # Telegram Bot 适配
```

### v7-cli

```
src/v7_cli/
├── main.py            # 顶层命令(run / chat / status / serve)
├── commands/extra.py  # 其余子命令
└── tui/               # Textual TUI
```

## 测试分布(来自 `PROGRESS.md`)

| 包 | 测试数 |
|---|---|
| v7-shared | 79 |
| v7-testing | 26 |
| v7-infra | 61 |
| v7-core | 69 |
| v7-cognition | 26 |
| v7-services | 78 |
| v7-agents | 6 |
| v7-channels | 49 |
| v7-benchmarks | smoke |
| v7-cli | 集成在 v7-channels |
| **合计** | **412+** |

## 加一个新包的 checklist

假如要加一个 `v7-analytics` 包:

1. `pyproject.toml` 第 30 行附近 `[tool.uv.workspace]` 加成员
2. `mkdir packages/v7-analytics/src/v7_analytics`
3. `cd packages/v7-analytics && pyproject.toml`(参考 v7-shared 的最小版)
4. `mkdir tests/unit`
5. `cd .. && uv sync` 让 workspace 注册
6. `uv run pytest packages/v7-analytics/tests/unit -v` 验证
7. 把它加进 `Makefile` 的 `type-check` target(如果要 strict)
8. 在 `CHANGELOG.md` 加一条
