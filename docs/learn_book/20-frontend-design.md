# 20 · 前端 / UI 设计

> 本章**先说真相**,再给方案。
> 写给所有关心"v7 看上去长什么样"的人。

---

## 0. 先看现实(基于 `git ls-files` 的硬事实)

`packages/v7-channels/src/v7_channels/tui.py` 全文 88 行,4 个 dataclass:"Screen" 没有 `compose()`,没有 `BINDINGS`,没有 `__init_subclass__` —— **不是真正的 Textual App**,只是把 `TUIState` 字段拼成 ASCII 方框。

`packages/v7-channels/src/v7_channels/http_server.py` 全文 103 行,6 个 endpoint,4 个是硬编码 stub:

| 路径 | 真实程度 | 行 |
|---|---|---|
| `GET /health/live` | 真(返回 `{"status": "alive"}`) | 41-44 |
| `GET /health/ready` | 假(`checks` 全部 `True` 写死) | 46-56 |
| `POST /v1/run` | 假(返回 `goal_id: "goal_demo_001"` 写死) | 58-63 |
| `GET /v1/goals/{goal_id}` | 假(任何 id 都返回 `status: "completed"`) | 65-68 |
| `GET /v1/metrics` | 半真(从 metrics registry 读,但只暴露 3 个字段) | 70-83 |
| `GET /metrics` | 真(Prometheus 格式) | 85-97 |

`packages/v7-channels/` 下:

```
adapter.py        # 5 个 ChannelAdapter,无 HTTP/SSE 真实实现
external.py       # 聚合 re-export
slack.py          # 1 个 SDK 包装
discord.py        # 1 个 SDK 包装
telegram.py       # 1 个 SDK 包装
tui.py            # 上面说的 88 行 stub
http_server.py    # 上面说的 103 行
metrics.py        # prometheus_client,真
```

`find packages/v7-channels -name "*.html" -o -name "*.tsx" -o -name "*.jsx"`: **0 命中**。

`pyproject.toml` 没有 `react`、`vue`、`svelte`、`@fastapi/jinja2`、`jinja2` 任何前端依赖。

`harness-main/web` / `hermes-agent-main/web` 是别的项目(早期 PoC),跟 v7 无关。

> **结论一句话:v7 当前**没有**任何形态的 GUI 前端。TUI 是 stub,HTTP API 是 stub,Grafana 仪表盘是 SRE 用的运维面板不是用户控制台。**

---

## 1. 那该做什么样的前端?(回答用户的两个问题)

> "能够完美的交互核心功能"

v7 的"核心功能"可以从源码里数出来,共 **7 大域** + **38 个 Hook 事件** + **6 个多 Agent 协议** + **12 条不变量**:

| 核心域 | 包/模块 | 用户想做的交互 |
|---|---|---|
| **Goal 执行** | `v7-core.kernel.loop` | 提交 Goal、观察 11 阶段流转、暂停 / 续跑 / 取消 / 回滚到 Checkpoint、看 Observation 序列 |
| **Plan / PlanStep** | `v7-core.primitives` | 树形编辑、依赖图、插入 / 删除 / 重排步骤、并行分支 |
| **Belief Store** | `v7-cognition.belief` | 看置信度热力图、点开看 evidence 链、强制 set confidence、对矛盾 Belief 投票 |
| **Constraint Graph** | `v7-cognition.constraint` | 5 种边的可视化、DriftDetector 实时报警、I-12 传播路径重放 |
| **6 层记忆** | `v7-cognition.memory` | L0~L5 切换、每层 query / 手动注入 / TTL 调整、Extractor 配规则 |
| **Hook 系统** | `v7-services.hooks` | 38 事件订阅、6 类型 executor(command/http/prompt/python/webhook/agent)、事件回放、测试运行 |
| **多 Agent 协议** | `v7-services.multiagent` | CNP 6 阶段时间线、Raft 任期切换、WFG 死锁图、Auction 实时出价 |
| **Skill 库** | `v7-services.skills` | 浏览 / 搜索 / 编辑 Skill、调用记录、成功率趋势、Curator 合并建议 |
| **Tool 注册表** | `v7-services.tools` | 启停 MCP server、看 Tool schema、权限矩阵 |
| **MCP / A2A** | `v7-services.mcp` + `a2a` | Agent Card 浏览器、Capability 协商、跨 Agent 调用 trace |
| **Cost / Budget** | `v7-services.cost` | 实时 spend 仪表、按 model 拆分、熔断阈值配置 |
| **Safety / Security** | `v7-services.safety/security` | Policy 规则编辑、PII 命中、Injection 攻击 replay、Audit log |
| **PMP** | `v7-services.pmp` | WBS 甘特图、RACI 矩阵、Risk Register(RPN + Monte Carlo)、CCB 变更单 |
| **Learning** | `v7-cognition.learning` | Reflection 历史、Devil's Advocate 抓到的问题、Skill Curator 建议 |
| **Prometheus / SLO** | `ops/prometheus/slo-rules.yaml` | Burn rate 实时图、Error budget 倒计时、Alertmanager 静默、规则 YAML 编辑 |
| **Tracing** | OTel → Jaeger | 选 span、看 I-12 传播链、对比两次 Goal 的差异 |

> "提供给进阶高级人员的负责配置交互逻辑"

这是"开发者 + SRE + 平台工程师"视角,他们要的**不是"看数据",是"改配置"**:

- **YAML / Protobuf 实时编辑**:改了立刻 dry-run,失败回滚
- **表达式构造器**:可视化构造 PromQL / Belief predicate / Constraint edge
- **多窗口 diff**:同一资源 3 个 region / 3 个 PR / 3 个时间点的对比
- **Command palette**:`Ctrl+K` 调任意命令,带 fuzzy search
- **键盘全控**:vim 风格 hjkl / `:` 命令 / `/` 搜索
- **可脚本化**:每个 UI 动作都有对应的 CLI / API 入口
- **多用户 / RBAC**:Viewer / Editor / Admin 三级,后端强校验
- **审计 + 回放**:任何 UI 操作都有 audit trail

---

## 2. 双轨设计:Web UI(所有人)+ TUI(高级用户)

| 维度 | Web UI | TUI |
|---|---|---|
| 用户 | 所有 v7 用户 | 平台工程师 / SRE / 高级 dev |
| 部署 | 浏览器,远程 | 终端,本地 + SSH |
| 框架 | React 18 + Vite + TypeScript | Textual 0.50+ |
| 状态 | Zustand / Redux Toolkit | Textual reactive |
| 实时 | SSE / WebSocket | async TUI reactive |
| 美观 | Fluent 2 / shadcn/ui / Tailwind | Rich / Textual CSS |
| 键盘 | 鼠标 + 快捷键 | 全键盘,命令 palette |
| 入口 | `https://v7.example.com/ui` | `v7 ui` 或 `v7 tui` |

两者**共用同一套后端**(`v7-channels/src/v7_channels/http_server.py` 扩展),前端只是后端的两个不同渲染层。

---

## 3. 后端扩展(基于现有 `http_server.py`)

把 `http_server.py` 从 6 个 endpoint 扩到 80+。本节给出**完整目录树**与每个路由的职责,所有路径都可以直接用现成的 `v7-*` 包 API 实现(不是 mock,是真的调)。

```
v7-channels/src/v7_channels/api/
├── __init__.py
├── app.py                 # create_app() 工厂,挂 CORS / auth / rate-limit
├── deps.py                # FastAPI Depends:current_user, db, broker
├── auth.py                # OAuth2 / API Key / 集成 v7-services/security/iam
├── streaming.py           # SSE 辅助 + WebSocket 房间
├── routers/
│   ├── goals.py           # /v1/goals 提交/查询/控制(pause/resume/cancel/rollback)
│   ├── plans.py           # /v1/plans CRUD + DAG 查询
│   ├── belief.py          # /v1/belief CRUD + 查询 + 热力图聚合
│   ├── constraint.py      # /v1/constraint 图查询 + 边 CRUD + drift 历史
│   ├── memory.py          # /v1/memory/{l0..l5} 切换层 + query/put
│   ├── hooks.py           # /v1/hooks 38 事件订阅 + executor CRUD + 回放
│   ├── multiagent.py      # /v1/multiagent/cnp|raft|auction 状态 + 操控
│   ├── skills.py          # /v1/skills CRUD + 调用历史 + curator 建议
│   ├── tools.py           # /v1/tools 启停 + schema
│   ├── mcp.py             # /v1/mcp/servers + agent cards
│   ├── cost.py            # /v1/cost 实时 + 拆分 + 阈值配置
│   ├── safety.py          # /v1/safety/policies + PII/injection replay
│   ├── pmp.py             # /v1/pmp/wbs + raci + risks + changes
│   ├── learning.py        # /v1/learning/reflections + advocate + curator
│   ├── sli.py             # /v1/sli/burn-rate + budget + alertmanager
│   ├── traces.py          # /v1/traces 代理 Jaeger API
│   ├── admin.py           # /v1/admin/users/roles/audit
│   └── ws.py              # /v1/ws WebSocket 房间(Belief/Constraint/Live Goal)
└── schemas/               # Pydantic v2,所有请求/响应模型
    ├── goal.py
    ├── plan.py
    ├── belief.py
    ├── ...
```

### 3.1 关键端点(精选,不是全部)

```python
# routers/goals.py
@router.post("/v1/goals", status_code=202)
async def submit_goal(spec: GoalSubmit) -> GoalAccepted:
    """提交一个 Goal,立即返回 202 + goal_id,后续 SSE 推阶段事件。"""
    goal = await kernel.submit(spec)         # v7-core.kernel
    await broker.publish("goal.created", goal)
    return GoalAccepted(goal_id=goal.id, status="accepted")


@router.get("/v1/goals/{goal_id}/events")
async def stream_goal_events(goal_id: str) -> EventSourceResponse:
    """SSE 推送 Goal 的 11 阶段事件,前端画甘特图。"""
    return EventSourceResponse(_goal_event_stream(goal_id))


@router.post("/v1/goals/{goal_id}/pause")
@router.post("/v1/goals/{goal_id}/resume")
@router.post("/v1/goals/{goal_id}/cancel")
@router.post("/v1/goals/{goal_id}/rollback/{checkpoint_id}")
async def control_goal(...): ...


# routers/hooks.py
@router.get("/v1/hooks/events")
async def list_events() -> list[HookEventInfo]:
    return [HookEventInfo(name=e.name, value=e.value, category=category_of(e)) for e in HookEvent]


@router.post("/v1/hooks/subscribe")
async def subscribe(req: HookSubscribe) -> HookSubscription:
    """订阅 1+ 个事件,选 1+ executor。"""
    return await hooks.subscribe(req)


@router.post("/v1/hooks/replay")
async def replay(req: HookReplay) -> ReplayResult:
    """拿历史 Goal 重新触发某个 hook,测试 executor。"""
    return await hooks.replay(req)


# routers/belief.py
@router.get("/v1/belief")
async def list_beliefs(filter: BeliefFilter) -> BeliefHeatmap:
    """返回所有 Belief + 置信度,前端画热力图。"""
    return BeliefHeatmap(items=await belief_store.list_all(filter))


@router.post("/v1/belief/{id}/override")
async def override_confidence(id: str, value: float, reason: str) -> Belief:
    """高级用户强制 set confidence,带 reason 写 audit。"""
    return await belief_store.override(id, value, reason=reason, actor=current_user)
```

### 3.2 实时通道(3 选 1 或并行)

| 通道 | 协议 | 适合 |
|---|---|---|
| **SSE** | `text/event-stream` over HTTP | 单向:服务器 → 客户端(GitHub 风格) |
| **WebSocket** | RFC 6455 | 双向:客户端 → 服务器(控制 / 协作编辑) |
| **gRPC-Web** | HTTP/2 + protobuf | 类型化,跟 OTel 同源 |

> 选型:**SSE 推 / WebSocket 控**。SSE 一旦断,自动重连+事件 ID 去重,HTTP 友好。WebSocket 留给"前端反向控制 server"(比如 Belief override、Hook 暂停)。

依赖(FastAPI 侧):

```python
# pyproject.toml
"sse-starlette>=2.1",        # 已有
"fastapi-websocket-pubsub>=0.3",
"pydantic>=2.5",
"python-jose[cryptography]>=3.3",   # JWT
"passlib[bcrypt]>=1.7",
```

---

## 4. Web UI 实现(React 18 + Vite + TypeScript)

### 4.1 仓库结构(新增 `web/` 目录)

```
web/
├── package.json
├── tsconfig.json
├── vite.config.ts
├── index.html
├── public/                  # favicon, PWA
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── router.tsx           # react-router 6
│   ├── api/                 # OpenAPI 生成的 client(用 openapi-typescript)
│   │   ├── client.ts        # 自动从 backend /openapi.json 生成
│   │   └── hooks/           # useGoals, useBelief, useConstraintGraph...
│   ├── components/          # 通用组件
│   │   ├── ui/              # shadcn 风格
│   │   ├── goal/            # Goal 相关
│   │   ├── plan/            # Plan DAG 编辑器(react-flow)
│   │   ├── belief/          # Belief 热力图(d3 + canvas)
│   │   ├── constraint/      # Constraint 图(cytoscape.js)
│   │   ├── memory/          # 6 层切换 + tree
│   │   ├── hooks/           # 事件流(react-diff-viewer, JSON tree)
│   │   ├── multiagent/      # 时间线(recharts + d3-timeline)
│   │   ├── cost/            # 实时仪表(treemap)
│   │   ├── traces/          # Jaeger 嵌入
│   │   └── admin/           # RBAC 管理
│   ├── stores/              # Zustand:goal, belief, constraint, auth
│   ├── styles/              # Tailwind, 主题切换
│   ├── lib/                 # ws client, sse client, promql builder
│   └── pages/               # 路由级别
│       ├── GoalsPage.tsx
│       ├── GoalDetailPage.tsx
│       ├── BeliefPage.tsx
│       ├── ConstraintPage.tsx
│       ├── MemoryPage.tsx
│       ├── HooksPage.tsx
│       ├── MultiagentPage.tsx
│       ├── SkillsPage.tsx
│       ├── CostPage.tsx
│       ├── SafetyPage.tsx
│       ├── PMPPage.tsx
│       ├── LearningPage.tsx
│       ├── AdminPage.tsx
│       └── SettingsPage.tsx
└── e2e/                     # Playwright
```

### 4.2 关键交互(挑 4 个最复杂的说)

#### A. Goal 实时执行视图

```tsx
// pages/GoalDetailPage.tsx
export function GoalDetailPage({ id }: { id: string }) {
  const goal = useGoal(id);                       // React Query
  const events = useGoalEvents(id);               // SSE 订阅
  const stages = useKernelStages(goal.kernel_id); // 11 阶段状态

  return (
    <Dashboard>
      <Header>
        <GoalId value={id} />
        <StatusBadge state={goal.state} />
        <CostMeter value={goal.cost} budget={goal.budget} />
        <Actions>
          <Button onClick={pause}>⏸ Pause</Button>
          <Button onClick={cancel} variant="destructive">⨯ Cancel</Button>
          <DropdownMenu>
            <DropdownItem>↶ Rollback to Checkpoint #{goal.checkpoint_count}</DropdownItem>
          </DropdownMenu>
        </Actions>
      </Header>

      <Grid cols={3}>
        <Card title="11 阶段进度">
          <StageTimeline current={stages.current} history={events} />
          {/* 每阶段 click 看 Observation 序列 */}
        </Card>

        <Card title="Plan DAG">
          <PlanGraph nodes={goal.plan.steps} onNodeClick={openStepDetail} />
          {/* react-flow,支持 zoom, drag, edge click */}
        </Card>

        <Card title="Belief 状态">
          <BeliefHeatmap items={goal.beliefs} onCellClick={openBelief} />
        </Card>
      </Grid>

      <Tabs>
        <Tab value="Observations">
          <ObservationList items={events.filter(e => e.type === 'observation')} />
        </Tab>
        <Tab value="Cost">
          <CostBreakdown items={goal.token_usage} />
        </Tab>
        <Tab value="Traces">
          <JaegerEmbed service="v7" traceId={goal.trace_id} />
        </Tab>
        <Tab value="Belief">
          <BeliefTable items={goal.beliefs} />
        </Tab>
        <Tab value="Hooks">
          <HookTimeline items={events.filter(e => e.category === 'hooks')} />
        </Tab>
      </Tabs>
    </Dashboard>
  );
}
```

SSE 客户端(`lib/sse.ts`)用 `fetch + ReadableStream` + 自动重连 + 事件 ID:

```ts
export function subscribeSSE<T>(url: string, onMessage: (e: T) => void) {
  let es: EventSource | null = null;
  let retryDelay = 1000;
  function connect() {
    es = new EventSource(url, { withCredentials: true });
    es.onmessage = (e) => onMessage(JSON.parse(e.data));
    es.onerror = () => {
      es?.close();
      setTimeout(connect, retryDelay = Math.min(retryDelay * 2, 30000));
    };
  }
  connect();
  return () => es?.close();
}
```

#### B. Constraint Graph 可视化(cytoscape.js)

```tsx
import cytoscape from 'cytoscape';
import { useEffect, useRef } from 'react';

export function ConstraintGraph({ data }: { data: ConstraintGraphData }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;
    const cy = cytoscape({
      container: ref.current,
      elements: [
        ...data.nodes.map(n => ({ data: { id: n.id, label: n.label, type: n.type } })),
        ...data.edges.map(e => ({ data: { id: e.id, source: e.from, target: e.to,
                                          kind: e.kind, /* depends_on | implies | conflicts_with | refines | supersedes */ } })),
      ],
      style: [
        { selector: 'edge[kind="conflicts_with"]', style: { 'line-color': 'red', 'target-arrow-color': 'red' }},
        { selector: 'edge[kind="implies"]',        style: { 'line-color': 'green', 'target-arrow-color': 'green' }},
        // ... 其他 3 种边不同颜色
      ],
      layout: { name: 'cose', animate: true },
    });
    cy.on('tap', 'node', evt => openNodeDetail(evt.target.id()));
    cy.on('tap', 'edge', evt => showEdgeKind(evt.target.data('kind')));
  }, [data]);

  return <div ref={ref} className="w-full h-[600px]" />;
}
```

I-12 Drift 报警时,出问题的节点红色闪烁 + 边高亮 + Toast 弹窗,点开看 evidence 链。

#### C. Hook 事件流 + 测试运行

```tsx
// pages/HooksPage.tsx
export function HooksPage() {
  return (
    <Split>
      <LeftPane>
        <HookEventList />          {/* 38 个事件,分组折叠,搜索 */}
        <HookSubscriptions />      {/* 现有订阅 */}
      </LeftPane>

      <CenterPane>
        <LiveEventStream />        {/* SSE 实时事件 */}
        {/* 每行:时间 + 事件名 + 颜色(category) + JSON tree */}
        <EventDetail />            {/* 点开看 payload + executor 触发结果 */}
      </CenterPane>

      <RightPane>
        <ExecutorForm />           {/* 新建订阅:事件 matcher + 1+ executor */}
        {/* 类型选 command / http / prompt / python / webhook / agent */}
        <ReplayForm />             {/* 拿历史 Goal 重放 hook,测 executor */}
      </RightPane>
    </Split>
  );
}
```

#### D. Command Palette(高级用户)

```tsx
// components/CommandPalette.tsx  (Ctrl+K)
import { Command } from 'cmdk';

export function CommandPalette() {
  const router = useRouter();
  return (
    <Command.Dialog open={isOpen} onOpenChange={setOpen}>
      <Command.Input placeholder="Type a command or search..." />
      <Command.List>
        <Command.Group heading="Goals">
          <Command.Item onSelect={() => router.push('/goals')}>📋 List Goals</Command.Item>
          <Command.Item onSelect={() => router.push('/goals/new')}>▶ Submit New Goal</Command.Item>
        </Command.Group>
        <Command.Group heading="Belief">
          <Command.Item onSelect={() => router.push('/belief')}>🔥 View Heatmap</Command.Item>
          <Command.Item onSelect={() => router.push('/belief/conflicts')}>⚠ View Conflicts</Command.Item>
        </Command.Group>
        <Command.Group heading="Constraint">
          <Command.Item onSelect={() => router.push('/constraint')}>🕸 View Graph</Command.Item>
        </Command.Group>
        <Command.Group heading="Admin">
          <Command.Item onSelect={() => openYamlEditor('slo-rules')}>📝 Edit SLO Rules</Command.Item>
        </Command.Group>
      </Command.List>
    </Command.Dialog>
  );
}
```

### 4.3 美观细节(shadcn/ui + Tailwind)

- 主题:支持 light / dark / system,默认 dark
- 主色:`oklch(0.7 0.15 220)`(v7 蓝)
- 字体:Inter(variable)
- 图标:Lucide
- 组件:shadcn/ui(可复制粘贴)
- 实时通知:Sonner
- 数据可视化:Recharts(简单) + D3(复杂) + Cytoscape(图) + React Flow(Plan DAG)
- 状态:Zustand(轻量) + React Query(异步)
- 路由:React Router 6(loader/action)
- 表单:React Hook Form + Zod
- 错误边界:全局 ErrorBoundary,失败显示 5 段 stack + "复制到剪贴板"

### 4.4 权限 / RBAC(对接 `v7-services.security.iam`)

```python
# auth.py
ROLES = {
    "viewer":  ["read:*"],
    "editor":  ["read:*", "write:goals", "write:belief"],
    "admin":   ["read:*", "write:*", "admin:*"],
}

@router.post("/v1/belief/{id}/override", dependencies=[Depends(require_role("editor"))])
async def override_belief(id: str, ...): ...

@router.post("/v1/admin/users", dependencies=[Depends(require_role("admin"))])
async def create_user(...): ...
```

前端:

```tsx
<Can action="write:belief">
  <Button onClick={openOverrideDialog}>Override Confidence</Button>
</Can>
```

---

## 5. TUI 实现(Textual 0.50+,真 App)

### 5.1 `tui.py` 重写

当前 88 行 dataclass stub 改造成真正的 Textual App:

```python
# packages/v7-channels/src/v7_channels/tui.py
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, DataTable, Static, Input
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.reactive import reactive
from textual.binding import Binding
import httpx
import asyncio

class V7TUI(App):
    CSS = """
    Screen { layout: vertical; }
    #top { height: 1fr; }
    #bottom { height: 12; border-top: solid $accent; }
    """

    BINDINGS = [
        Binding("ctrl+k", "command_palette", "Palette"),
        Binding("g", "goal_view", "Goals"),
        Binding("b", "belief_view", "Belief"),
        Binding("c", "constraint_view", "Constraint"),
        Binding("m", "memory_view", "Memory"),
        Binding("h", "hook_view", "Hooks"),
        Binding("a", "multiagent_view", "Agents"),
        Binding("s", "skill_view", "Skills"),
        Binding("p", "pmp_view", "PMP"),
        Binding("l", "learning_view", "Learning"),
        Binding("e", "edit_yaml", "Edit YAML"),
        Binding("ctrl+r", "reload", "Reload"),
        Binding("ctrl+c", "quit", "Quit"),
        Binding(":", "command_mode", "Command"),
        Binding("/", "search", "Search"),
    ]

    current_view = reactive("goals")

    def __init__(self, endpoint: str = "http://localhost:8080") -> None:
        super().__init__()
        self.endpoint = endpoint
        self.client = httpx.AsyncClient(base_url=endpoint)
        self.sse_tasks: dict[str, asyncio.Task] = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="top"):
            yield GoalsPane()
            yield BeliefPane()
            yield ConstraintPane()
        with VerticalScroll(id="bottom"):
            yield LogPane()
        yield Footer()

    async def on_mount(self) -> None:
        # 自动 subscribe 全部 SSE 流
        await self.subscribe_all_sse()

    async def subscribe_all_sse(self) -> None:
        for stream in ("goals", "belief", "constraint", "hooks", "memory"):
            self.sse_tasks[stream] = asyncio.create_task(
                self._sse_loop(stream)
            )

    async def _sse_loop(self, stream: str) -> None:
        """SSE 客户端,断线重连。"""
        backoff = 1
        while True:
            try:
                async with self.client.stream("GET", f"/v1/{stream}/events") as r:
                    backoff = 1
                    async for line in r.aiter_lines():
                        if line.startswith("data:"):
                            payload = json.loads(line[5:].strip())
                            self.post_message(StreamEvent(stream, payload))
            except Exception:
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30)

    # Action: 命令模式
    def action_command_mode(self) -> None:
        self.push_screen(CommandInputScreen())

    def action_command_palette(self) -> None:
        self.push_screen(CommandPaletteScreen())

    def action_edit_yaml(self) -> None:
        # 调 $EDITOR
        ...

# 7 个 Pane,每个 view 一个 Screen
class GoalsPane(Static):
    def render(self) -> str: ...
class BeliefPane(Static):
    def render(self) -> str: ...
# ...
```

### 5.2 命令模式

按 `:` 进入 vim-like 命令:

```
:goal submit "Run pytest on v7-core"
:belief list --min-confidence 0.5
:constraint add --from A --to B --kind depends_on
:memory put l3 --key "user-alice-pref" --value {...}
:hooks subscribe PreToolUse --executor command --command "echo $TOOL"
:sl query "rate(v7_http_requests_total[5m])"
:edit /etc/v7/slo-rules.yaml
:reload
:quit
```

`v7/ui` CLI 入口(在 `packages/v7-cli/src/v7_cli/main.py` 加):

```python
@app.command()
def ui(
    endpoint: str = typer.Option("http://localhost:8080", "--endpoint", "-e"),
    remote: bool = typer.Option(False, "--remote"),
) -> None:
    """Launch the v7 TUI console."""
    from v7_channels.tui import V7TUI
    V7TUI(endpoint=endpoint).run()
```

---

## 6. 部署

### 6.1 Web UI(独立 build,挂到 FastAPI)

```bash
cd web
pnpm install
pnpm build           # 输出 dist/

# dist/ 复制到 v7-channels 包
cp -r dist/* ../packages/v7-channels/src/v7_channels/web/dist/

# FastAPI 在 create_app() 里 mount
app.mount("/ui", StaticFiles(directory="web/dist", html=True), name="ui")
# 现在 https://v7.example.com/ui/ 就是 SPA
```

CI 加 step:

```yaml
- name: Build web
  run: pnpm install && pnpm build
- name: Embed in package
  run: cp -r web/dist packages/v7-channels/src/v7_channels/web/
```

### 6.2 TUI(走 Python wheel,跟现在一样)

`v7 ui` 直接调,不需要 build 步骤。

### 6.3 多用户 / 多租户

`v7 ui --remote --endpoint wss://v7.example.com/ws` —— 高级用户从笔记本 SSH 到跳板机,跑 TUI,后端走 WebSocket(走 TLS)。

Web UI 走 HTTPS + JWT cookie + CSRF token,登录页 + OAuth2(对接公司 IdP)。

---

## 7. 实施路线图(8 周)

| 周 | 后端 | Web UI | TUI |
|---|---|---|---|
| 1 | FastAPI 扩展:goals / plans / belief / hooks router(只读) | 项目脚手架 + 路由 + 主题 | Textual app 脚手架 + 4 视图 |
| 2 | 写操作 + RBAC | Goal 列表 + 详情 + 11 阶段时间线 | 7 个 Pane + SSE |
| 3 | SSE 流 + WebSocket 房间 | Plan DAG(react-flow) | 命令模式 + vim 键 |
| 4 | memory / constraint / multiagent router | Belief 热力图(d3) + Constraint 图(cytoscape) | Edit YAML + 调 $EDITOR |
| 5 | skills / tools / mcp / cost / safety | 多 Agent 时间线 + Cost 仪表 | Hook 事件流 + 回放 |
| 6 | pmp / learning / sli / traces | PMP(WBS 甘特 + RACI 矩阵) + Learning | 多窗口 diff(3 region / 3 PR) |
| 7 | admin / audit / 多租户 | Admin + 审计 log + RBAC UI | Command palette + 脚本化 |
| 8 | 性能 / 缓存 / 限流 | e2e(Playwright) + 主题 + 国际化 | 文档 + 截图 + 录屏 |

每周末:发一个 milestone PR,跑全量 `make test` + `pnpm test` + `pnpm e2e` + k6。

---

## 8. 拒绝造的轮子(基于"不引入新问题"原则)

| 不要 | 替代 |
|---|---|
| 不要自己写 DAG 画图 | `react-flow` 12k star,4 年成熟 |
| 不要自己写图 | `cytoscape.js` 12k star,IGV / NDEX 都在用 |
| 不要自己写热力图 | `d3 + canvas`,或 `recharts` 的 `Heatmap` |
| 不要自己写表达式构造器 | `promql-builder` 或 `react-querybuilder` |
| 不要自己写认证 | `python-jose` + OAuth2 + 已有的 `v7-services.security.iam` |
| 不要自己写主题 | `shadcn/ui` copy-paste 风格 |
| 不要自己写 WebSocket 重连 | `reconnecting-websocket`(前端) + `sse-starlette`(后端) |
| 不要自己写后端 client | `openapi-typescript` 自动从 FastAPI `/openapi.json` 生成 |

## 9. 选型一句话

- **后端**:扩 `http_server.py`,加 routers、auth、SSE,跟现有 `v7-services` 真接
- **Web UI**:React 18 + Vite + TypeScript + Tailwind + shadcn/ui,组件复用现成开源
- **TUI**:Textual 0.50+,真 App,有 compose/BINDINGS/reactive,跟 Web UI 共享同一个后端
- **状态**:Zustand(轻) + React Query(异步)
- **可视化**:D3(底层) + Recharts(快) + React Flow(Plan) + Cytoscape(Constraint) + Jaeger embed(Trace)
- **认证**:OAuth2 + JWT,跟 `v7-services.security.iam` 接
- **实时**:SSE 推(Web UI 友好,自动重连)+ WebSocket 双向控制

---

## 10. 结论

- **v7 现状**:**没有前端**。TUI 是 stub,HTTP API 是 stub,没有 web 包。Grafana 是 SRE 用的运维面板,不是用户控制台。
- **要做的话**:**双轨** —— Web UI 服务大众,TUI 服务高级用户,共享后端。
- **核心交互**:7 大域(Goal/Plan/Belief/Constraint/Memory/Hook/Multiagent)+ Skill/Tool/MCP/Cost/Safety/PMP/Learning/SLI/Trace + admin/RBAC。
- **高级用户**:Command Palette + vim 键 + YAML 实时编辑 + 多窗口 diff + 全脚本化。
- **工期**:8 周,后端 + Web + TUI 三轨并行。
- **不造轮子**:React Flow / Cytoscape / D3 / shadcn / openapi-typescript 都是成熟开源。
- **真实落地**:所有交互后端调 `v7-core` / `v7-cognition` / `v7-services` 的真 API,不 mock。
