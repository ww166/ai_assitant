# v7 Architecture — 统一架构参考

> 本文件是 v7 项目的**架构单一真相源**。任何架构相关的决策(包分层、API 契约、
> 前端组织、术语定义)都以此文件 + 它引用的代码为准。

---

## 1. 三层 + 横切

```
┌────────────────────────────────────────────────────────────┐
│  L5 Application    v7-channels + v7-cli + v7-benchmarks    │
│  ↑ Web UI / TUI / CLI / HTTP / Slack / Discord / Telegram  │
├────────────────────────────────────────────────────────────┤
│  L4 Service        v7-services                            │
│  ↑ orchestration + multiagent + hooks + safety + security │
├────────────────────────────────────────────────────────────┤
│  L3 Cognition      v7-cognition                            │
│  ↑ memory + constraint + belief + intent + learning      │
├────────────────────────────────────────────────────────────┤
│  L2 Agent          v7-agents                               │
│  ↑ profile + workflow + subagent + prompt                 │
├────────────────────────────────────────────────────────────┤
│  L1 Kernel        v7-core                                 │
│  ↑ 8 primitives + KernelLoop + Runtime + Supervisor       │
├────────────────────────────────────────────────────────────┤
│  L0 Infrastructure v7-infra                                │
│  ↑ persistence + sandbox + vector + graph + secrets + llm│
├────────────────────────────────────────────────────────────┤
│  Cross-cutting     v7-shared                              │
│  ↑ ids + errors + config + logging + time + terminology  │
├────────────────────────────────────────────────────────────┤
│  Testing           v7-testing                              │
└────────────────────────────────────────────────────────────┘
```

**强制约束**:
- 单向依赖,下层不能 import 上层
- 任何反向 import 在 code review 阶段拒绝
- 验证命令:`for pkg in v7-shared v7-infra v7-core v7-agents v7-cognition; do
  grep -r "from v7_" packages/$pkg/src | grep -E "v7_(services|channels|cli)" && echo
  "❌ $pkg 反向 import" || echo "✅ $pkg clean"; done`

---

## 2. 7 大核心域(决定一切 UI / API / TUI pane)

```
Goal       /v1/goal/*        GoalsPage        #p_goals
Belief     /v1/belief/*      BeliefsPage      #p_beliefs
Constraint /v1/constraint/*  ConstraintsPage  #p_constraints
Memory     /v1/memory/*      MemoryPage       #p_memory
Hook       /v1/hook/*        HooksPage        #p_hooks
MultiAgent /v1/multiagent/*  MultiAgentPage   #p_multiagent
Orchestration /v1/cost/*     CostPage         (cost/slo/safety)
```

**规则**:
- 新功能先归到现有 7 域之一,跨域功能放 Orchestration
- 每个域对应一个 router(在 `packages/v7-channels/src/v7_channels/api/routers/`)
- 每个域对应一个 Web 页面(在 `web/src/pages/`)
- 每个域对应一个 TUI pane(在 `packages/v7-channels/src/v7_channels/tui.py` 的 Pane class)

**完整术语表** (单一真相源):`packages/v7-shared/src/v7_shared/terminology.py`
+ TS 镜像 `web/src/lib/terminology.ts`

---

## 3. API 架构(FastAPI 工厂)

`packages/v7-channels/src/v7_channels/api/` 是完整后端,~60 端点 + 5 SSE 路由 + 1 WebSocket 房间。

```
v7_channels/api/
├── app.py                 # create_app() 工厂,挂 15 router + CORS + lifespan
├── deps.py                # 共享依赖:StateDep / CurrentUserDep / require_permission
├── schemas.py             # 所有 Pydantic 请求/响应模型
└── routers/               # 17 router,按域拆分
    ├── terminology.py     # GET /v1/terminology  ← 单一真相源
    ├── goals.py           # POST/GET /v1/goal/*
    ├── belief.py          # /v1/belief/*
    ├── constraint.py      # /v1/constraint/*
    ├── memory.py          # /v1/memory/{L0..L5}/*
    ├── hook.py            # /v1/hook/*
    ├── skill.py           # /v1/skill/*
    ├── multiagent.py      # /v1/multiagent/*
    ├── cost.py            # /v1/cost/*
    ├── safety.py          # /v1/safety/*
    ├── slo.py             # /v1/slo/*
    ├── auth.py            # /v1/auth/*
    ├── admin.py           # /v1/admin/*
    ├── sse.py             # /v1/events/stream*
    └── ws.py              # /v1/ws/{room}
```

### 3.1 响应格式统一

所有 endpoint 返回 `ApiResponse[T]` 包装:

```python
class ApiResponse(BaseModel, Generic[T]):
    ok: bool = True
    data: T | None = None
    error: str | None = None
    timestamp: datetime
```

错误通过 HTTP status code 表达(401 / 403 / 404 / 422 / 500),不在 `data` 字段里。

### 3.2 鉴权 + RBAC

- 头部: `X-V7-User` + `X-V7-Role` (开发模式)
- 生产替换为 OAuth2 / JWT(扩展点在 `v7_channels.api.deps`)
- 角色:`viewer` (read) / `editor` (read + write) / `admin` (full)
- 权限字符串:`read:*` / `write:goal` / `admin:*` (支持通配符)

### 3.3 实时通道

| 通道 | 端点 | 用途 |
|---|---|---|
| SSE | `/v1/events/stream` | 全局事件流 |
| SSE | `/v1/events/stream/{goal,belief,constraint,hook,memory}` | 按域过滤 |
| WS | `/v1/ws/{goal,belief,hook,all}` | 双向控制(暂停 / override / fire hook) |

前端 `web/src/lib/api.ts` 的 `subscribeSSE()` 自动重连 + 事件 ID 去重。

---

## 4. 前端架构

### 4.1 Web UI (`web/`)

```
web/
├── package.json          # 依赖:react@18 + vite + typescript
├── tsconfig.json
├── vite.config.ts        # dev proxy /v1 → http://localhost:8080
├── index.html
├── scripts/
│   └── check-terminology.mjs   # 校验 TS 镜像 == Python 源
├── src/
│   ├── main.tsx
│   ├── App.tsx           # 路由 + 顶栏 + 设置对话框
│   ├── styles.css        # 暗色主题
│   ├── lib/
│   │   ├── terminology.ts     # ⚠ 跟 Python 源保持一致(单一真相源镜像)
│   │   └── api.ts             # fetch 包装 + SSE 客户端
│   └── pages/
│       ├── HomePage.tsx       # 术语 + SLO 摘要 + 实时事件
│       ├── GoalsPage.tsx      # Goal CRUD + 阶段控制
│       ├── BeliefsPage.tsx    # Bayesian 列表 + override
│       ├── ConstraintsPage.tsx # 图视图
│       ├── MemoryPage.tsx     # 6 层切换
│       ├── HooksPage.tsx      # 38 事件 + 订阅
│       ├── MultiAgentPage.tsx # 7 协议状态
│       ├── CostPage.tsx       # 实时 cost + SLO
│       └── AuditPage.tsx      # audit log + safety check
```

### 4.2 TUI (`packages/v7-channels/src/v7_channels/tui.py`)

真 Textual App,7 个 Pane(每个域一个),BINDINGS / command mode / SSE 订阅。
依赖:`textual>=0.50`(可选 extra `v7-channels[tui]`)。
启动:`v7 ui` / `python -m v7_channels.tui`

### 4.3 CLI (`packages/v7-cli/src/v7_cli/main.py`)

Typer,子命令:
- `v7 run` / `v7 chat` / `v7 status` / `v7 serve` / `v7 ui` — 入口
- `v7 init` / `v7 logs` / `v7 config` / `v7 skills` / `v7 mcp` / `v7 auth` /
  `v7 blueprints` / `v7 import-cc` / `v7 exec` — 工具

---

## 5. 共享单例与进程状态

`packages/v7-shared/src/v7_shared/app_state.py` 的 `AppState` 是进程级单例,
持有:
- `goals: dict[GoalId, Goal]` + `goal_phase` + `goal_observations` + `goal_events`
- `belief_store: BeliefStore` (v7-cognition 真实实例)
- `constraint_graph: ConstraintGraph` (v7-cognition 真实实例)
- `memory_layers: dict[L0..L5]` (6 个真实 layer)
- `hook_registry: HookRegistry` (v7-services 真实实例)
- `skill_registry: SkillRegistry`
- `multiagent_protocols: dict` (3 个真实 + 4 个占位)
- `cost_today_usd / cost_by_model`
- `audit_log: list[dict]`
- `broker: EventBroker` (进程内 pub/sub,SSE 推 + WS 推共用)

`get_app_state()` 是线程安全单例;`reset_app_state()` 测试用。

**架构铁律**:
- 后端 API 直接读写 `AppState`(永远不直接 `import` 业务包的内部对象)
- TUI / Web UI 通过 HTTP 调后端,**不直接读** `AppState`(隔离 + 多进程兼容)
- 测试可 reset 单例

---

## 6. 关键文件索引(任何 AI 任务执行时优先查这里)

| 关注点 | 路径 |
|---|---|
| 术语(单一真相源) | `packages/v7-shared/src/v7_shared/terminology.py` |
| 术语(TS 镜像) | `web/src/lib/terminology.ts` |
| API 工厂 | `packages/v7-channels/src/v7_channels/api/app.py` |
| API schemas | `packages/v7-channels/src/v7_channels/api/schemas.py` |
| AppState 单例 | `packages/v7-shared/src/v7_shared/app_state.py` |
| 8 原语 | `packages/v7-core/src/v7_core/primitives/` |
| 12 不变量 | `packages/v7-core/src/v7_core/kernel/invariants.py` |
| 38 Hook 事件 | `packages/v7-services/src/v7_services/hooks/events.py` |
| 6 协议 | `packages/v7-services/src/v7_services/multiagent/` |
| 6 层记忆 | `packages/v7-cognition/src/v7_cognition/memory/layers.py` |
| 5 约束边 | `packages/v7-cognition/src/v7_cognition/constraint/graph.py` |
| 11 阶段 | `packages/v7-core/src/v7_core/kernel/loop.py` |
| Web UI 入口 | `web/src/main.tsx` + `web/src/App.tsx` |
| TUI 入口 | `packages/v7-channels/src/v7_channels/tui.py` |
| 实践手册 | `learn_book/` (20 章) |

---

## 7. CI 检查项

```bash
# 1. 术语一致性(Python ↔ TypeScript)
node web/scripts/check-terminology.mjs

# 2. 单测 + e2e(32+ 个 e2e 测试,覆盖全部 7 域)
uv run pytest packages/v7-channels/tests/unit/test_api.py -v

# 3. Lint + 类型
uv run ruff check .
uv run mypy packages/v7-shared/src packages/v7-infra/src packages/v7-testing/src

# 4. 前端类型
cd web && pnpm typecheck
```

任何 CI 失败 → 拒绝合并。

---

## 8. AI 任务执行清单(任何改 v7 前后端的 AI agent 用)

1. **改前先读**:本文件 + `learn_book/` 19 章
2. **改术语**:`packages/v7-shared/src/v7_shared/terminology.py` + `web/src/lib/terminology.ts`(双改)+ `node web/scripts/check-terminology.mjs` 验证
3. **改 API**:`packages/v7-channels/src/v7_channels/api/`(schemas + routers)+ 同步 `web/src/lib/api.ts` + `web/src/pages/<Domain>Page.tsx`
4. **加新域**:**先想清楚是否真的需要新域**(7 域是 contract,加第 8 域需要 RFC)
5. **加新 metric**:`packages/v7-channels/src/v7_channels/metrics.py` + 同步 `ops/prometheus/slo-rules.yaml` + `ops/grafana/dashboards/`
6. **加新 Hook 事件**:`packages/v7-services/src/v7_services/hooks/events.py` + `web/src/lib/terminology.ts` HOOK_EVENTS
7. **测试**:`make test` + e2e + 端到端 curl

---

## 9. 版本基线

- v7.0.0 GA(2026-06-23)
- Python 3.11+
- React 18.3 + TypeScript 5.6 + Vite 5.4
- 412+ 单测 + 32+ e2e + 7 形式化属性测试 + 4 混沌场景 + 4 k6 压测脚本
