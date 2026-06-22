# 08 · 多 Agent 编排(Multi-Agent Orchestration)

> v6 综合三种平行机制:**同步 delegation**(Flue Task tool)+ **异步 durable Kanban**(Hermes)+ **scheduled Cron**(Hermes)。
> 严格反递归(借 Flue / Hermes)+ 共享 iteration budget(借 Hermes)+ 多 agent profile(借 Flue)。

---

## 一、3 种平行机制(关键 v6 设计)

来自 [CMP-3/H-ORCH-3](../v5/compired_0619_3.md):**delegate_task is NOT durable**。Hermes / Flue 都把 multi-agent 拆为三套互补:

| 机制 | 同步/异步 | Durable | 标识 | 适用 |
|------|----------|---------|------|------|
| **Delegate**(in-turn) | 同步 | ❌(parent wait child) | OperationId | 短任务、父需要结果 |
| **Kanban**(durable) | 异步 | ✅(SQLite-backed,可恢复) | KanbanTaskId | 长任务、多 agent 协作 |
| **Cron**(scheduled) | 定时异步 | ✅ | DispatchId | 定时任务 / 后台 polling |

**v5 缺这个区分** —— v5 §05 五种 composition 全是同步。**v6 强制三套互补**。

---

## 二、Agent Profile 模式(借 Flue F-ABS-1)

### 2.1 定义

```python
# v6/agents/profiles.py
from v6.runtime import define_agent_profile

reviewer = define_agent_profile({
    "name": "reviewer",
    "description": "Code review specialist",
    "model": "anthropic/claude-sonnet-4-6",
    "instructions": REVIEWER_INSTRUCTIONS,
    "tools": ["read", "grep", "glob"],            # 受限,没有 write
    "skills": ["code-review", "security-check"],
    "thinking_level": "medium",
    # v6 新增
    "role": "leaf",                                # 不能再 spawn subagent
    "max_iterations": 30,
})

triager = define_agent_profile({
    "name": "triager",
    "model": "anthropic/claude-sonnet-4-6",
    "tools": ["read", "grep", "glob", "edit", "bash", "task"],
    "skills": ["triage", "verify"],
    "role": "orchestrator",                        # 可以 spawn leaf subagent
    "max_spawn_depth": 1,                          # 最多 1 层
})
```

### 2.2 命名约定(借 Flue)

- profile 有 **name**(`"reviewer"`)
- 引用时:`session.task(agent="reviewer", ...)`

### 2.3 Profile 验证(Pydantic strict mode,借 Flue Valibot)

```python
def define_agent_profile(spec: dict) -> AgentProfile:
    return AgentProfile.model_validate(spec, strict=True)
```

未知字段直接报错(I-7 + 借 Flue F-ENG-7)。

---

## 三、机制 1:Delegate(同步 in-turn)

### 3.1 Task 工具(详见 [06_tools_skills.md](./06_tools_skills.md))

```python
@tool(name="Task")
async def task_tool(
    env: ToolEnv,
    prompt: str,
    description: str | None = None,
    agent: str = "default-worker",        # profile name
    cwd: str | None = None,
    attachments: list[AttachmentRef] | None = None,
    tasks: list[dict] | None = None,      # batch 模式
) -> ToolResult:
    """同步 delegation。
    
    模式 A:single — pass prompt + agent
    模式 B:batch (parallel) — pass tasks=[{prompt,agent},...]
    """
    if tasks:
        return await _run_batch(env, tasks)
    return await _run_single(env, prompt, agent, ...)
```

### 3.2 并发上限(借 Hermes)

```yaml
# config.yaml
delegation:
  max_concurrent_children: 3
  max_spawn_depth: 2
  child_timeout_seconds: 300
  subagent_auto_approve: true
  inherit_mcp_toolsets: false
  max_iterations: 90        # 父子共享(借 Hermes)
```

### 3.3 反递归(借 Flue / Hermes)

```python
def _run_single(env, prompt, agent_name, ...):
    profile = agent_registry.get(agent_name)
    
    if profile.role == "leaf":
        # leaf 不能调 Task / clarify / memory / send_message / execute_code
        restricted_tools = ["read", "grep", "glob", "edit", "bash"]
    elif profile.role == "orchestrator":
        # orchestrator 可调 Task(但 spawn_depth 限)
        if env.spawn_depth + 1 > env.config.max_spawn_depth:
            raise V6Error("max_spawn_depth exceeded",
                          code='DELEGATION_DEPTH_EXCEEDED',
                          details={'depth': env.spawn_depth})
        restricted_tools = profile.tools
    
    sub_env = env.fork(
        agent=profile,
        tools=restricted_tools,
        spawn_depth=env.spawn_depth + 1,
    )
    return await execute_with_env(sub_env, prompt)
```

### 3.4 共享 iteration budget(借 Hermes)

```python
class IterationBudget:
    """父子共享池子,不是父子各 90。"""
    total: int
    remaining: int
    
    def consume(self, n: int = 1) -> None:
        if self.remaining < n:
            raise IterationBudgetExhaustedError(...)
        self.remaining -= n
```

### 3.5 同步等待 + cancel 联动

```python
async def _run_single(env, prompt, agent_name, ...):
    sub_op = await spawn_subagent(env, prompt, agent_name)
    try:
        return await wait_for_completion(sub_op)
    except asyncio.CancelledError:
        # 父被取消 → 取消子
        await cancel_operation(sub_op.id)
        raise
```

---

## 四、机制 2:Kanban(异步 durable)

### 4.1 概念(借 Hermes [CMP-3/§1.4 G](../v5/compired_0619_3.md))

```
Board(硬隔离)
   ├─ Tenant(软命名空间)
   │   ├─ Task(claim / heartbeat / failure_limit)
   │   ├─ Task
   │   └─ ...
   └─ Tenant
```

### 4.2 适用场景

- 长任务(> 30 秒)
- 多 agent 协作完成大任务
- 任务可能跨多个 turn 甚至跨 session
- 需 durable 恢复(进程崩了不丢)

### 4.3 数据库 schema

```sql
-- v6/persistence/migrations/0020_kanban.sql
CREATE TABLE kanban_board (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE kanban_tenant (
    id TEXT PRIMARY KEY,
    board_id TEXT NOT NULL REFERENCES kanban_board(id),
    name TEXT NOT NULL,
    workspace_path TEXT,
    memory_key TEXT,
    UNIQUE(board_id, name)
);

CREATE TABLE kanban_task (
    id TEXT PRIMARY KEY,
    board_id TEXT NOT NULL REFERENCES kanban_board(id),
    tenant_id TEXT REFERENCES kanban_tenant(id),
    title TEXT NOT NULL,
    description TEXT,
    state TEXT NOT NULL,                  -- pending|claimed|in_progress|blocked|completed|failed
    assigned_to TEXT,                     -- profile name
    claimed_by TEXT,                      -- session/instance id
    claimed_at INTEGER,
    heartbeat_at INTEGER,
    failure_count INTEGER DEFAULT 0,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE INDEX kanban_task_state_idx ON kanban_task(state, assigned_to);
```

### 4.4 Dispatcher(借 Hermes)

```python
class KanbanDispatcher:
    """长寿循环。默认 60s 一次:
    1. reclaim stale claims(claim 后 heartbeat 失联 > 5min)
    2. promote ready tasks(unblocked)
    3. atomic claim + spawn assigned profile
    """
    tick_interval_seconds: int = 60
    failure_limit: int = 2                # 连续失败 N 次自动 block
    heartbeat_timeout_seconds: int = 300
    
    async def run_forever(self) -> None:
        while not self.stopped:
            await self._reclaim_stale()
            await self._promote_ready()
            await self._dispatch_pending()
            await asyncio.sleep(self.tick_interval_seconds)
```

### 4.5 CLI(借 Hermes)

```bash
v6 kanban init <board>
v6 kanban create <title> --board <board> --assigned-to <profile>
v6 kanban list [--board <board>] [--state ...]
v6 kanban show <task-id>
v6 kanban assign <task-id> --to <profile>
v6 kanban link <task> <depends-on>
v6 kanban complete <task-id>
v6 kanban block <task-id> --reason ...
v6 kanban unblock <task-id>
v6 kanban archive <task-id>
v6 kanban tail              # watch
v6 kanban dispatch          # 手动跑一次
v6 kanban daemon            # 启动 dispatcher
```

### 4.6 Worker 工具集

Worker(被 dispatch 的 agent)有专属 toolset(借 Hermes):
- `kanban_show` / `kanban_complete` / `kanban_block` / `kanban_heartbeat` / `kanban_comment` / `kanban_create` / `kanban_link`

普通 profile **不会**带这个 toolset(I-4 cache 友好,服务隔离)。

### 4.7 隔离模型(借 Hermes)

- **Board 硬边界**:worker spawn 时 `V6_KANBAN_BOARD` env 锁定
- **Tenant 软边界**:workspace_path + memory_key 隔离

---

## 五、机制 3:Cron(scheduled durable)

### 5.1 适用

- 定时任务("每天 9 点跑日报")
- 长时间 polling("每 5 分钟检查 PR")
- 跨用户后台计算

### 5.2 数据库 schema

```sql
CREATE TABLE cron_job (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    schedule TEXT NOT NULL,               -- "30m" | "every monday 9am" | "0 9 * * *" | ISO ts
    profile TEXT NOT NULL,                -- 用哪个 agent profile
    prompt TEXT NOT NULL,
    skills TEXT,                          -- JSON list
    model_override TEXT,
    script TEXT,                          -- 预运行脚本,stdout 注入 prompt
    no_agent INTEGER DEFAULT 0,           -- script 即整个 job
    context_from TEXT,                    -- 链上一个 job 的输出
    workdir TEXT,
    delivery_channel TEXT,                -- 投递平台
    enabled INTEGER NOT NULL DEFAULT 1,
    last_run_at INTEGER,
    last_status TEXT,
    created_at INTEGER NOT NULL
);
```

### 5.3 Scheduler(借 Hermes 硬化策略)

```python
class CronScheduler:
    HARD_INTERRUPT_SECONDS = 180          # 3 分钟硬中断
    CATCHUP_WINDOW_HALF = True            # 半个周期内 catchup
    GRACE_WINDOW_SECONDS = 120            # 一次性任务的容错
    
    async def tick(self) -> None:
        # 文件锁防重(借 Hermes)
        with file_lock("~/.v6/cron/.tick.lock"):
            for job in await self._fetch_due_jobs():
                asyncio.create_task(self._run_with_timeout(job))
    
    async def _run_with_timeout(self, job: CronJob) -> None:
        try:
            await asyncio.wait_for(
                self._execute(job),
                timeout=self.HARD_INTERRUPT_SECONDS,
            )
        except asyncio.TimeoutError:
            await self._mark_failed(job, reason="hard_interrupt")
```

### 5.4 Cron 隔离(借 Hermes)

- Cron sessions 默认 `skip_memory=True` —— **memory providers 在 cron 期间不运行**(防 cron 污染主对话)
- Cron 投递走**独立 session**,不进主对话 message log(I-4 alternation 不破)

### 5.5 CLI

```bash
v6 cron add <name> --schedule "0 9 * * *" --profile reporter --prompt "..."
v6 cron list
v6 cron run <name>          # 立即跑一次
v6 cron pause <name>
v6 cron resume <name>
v6 cron remove <name>
```

---

## 六、5 种 Workflow 模式(详见 [03_agent_workflow.md](./03_agent_workflow.md))

Anthropic 5 种(prompt chaining / routing / parallelization / orchestrator-workers / evaluator-optimizer)是**Workflow 范式**,与本章 Agent 多机制平行:

| 范式 | 适用 | 看哪章 |
|------|------|--------|
| Workflow | 代码主导 | [03](./03_agent_workflow.md) |
| Agent + 3 机制 | 模型主导(本章) | [08](#) |

---

## 七、Adversarial verification(借 Hermes [CMP-3/H-ORCH-3](../v5/compired_0619_3.md) + Anthropic Multi-Agent Research)

### 7.1 设计

每个关键发现 / 决策,**多 verifier 独立验证**(每个用不同 lens):

```python
async def adversarial_verify(claim: Claim, lenses: list[Lens]) -> Verdict:
    """同时用 N 个不同视角的 verifier,需多数 refute 才杀。"""
    verdicts = await asyncio.gather(*[
        verify_with_lens(claim, lens) for lens in lenses
    ])
    refuted = sum(1 for v in verdicts if v.refuted)
    return Verdict(
        is_real=refuted < len(lenses) // 2 + 1,
        votes=verdicts,
    )
```

### 7.2 防 Critic 共谋(关键)

来自 v6 [00_v6_manifest.md](./00_v6_manifest.md) 哲学 9:Critic 是 advisory + 必需 evidence。

**adversarial_verify 是 Critic 的工具**,不是替代:
- Critic 用 adversarial_verify 验证自己的 finding
- Critic 输出仍是 advisory
- Planner 最终决定

---

## 八、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| 多 agent 机制数 | 1 / 2 / 3 | **3**(delegate + Kanban + Cron) | Hermes 生产经验 |
| 反递归 | 允许 / 禁止 / 限深 | **限深**(leaf 0 / orchestrator ≤ 2) | Flue + Hermes |
| 并发上限 | 无 / 配置 / 硬编码 | **配置**(默认 3) | 防失控 |
| 同步等子完成 | 同步 / 异步 / 可选 | **同步默认**(Flue 模式)+ Kanban async 选项 | 行为可预测 |
| Cron 跑 memory | 跑 / 不跑 / 可配置 | **不跑**(skip_memory=True) | Hermes 经验 |
| 硬中断时长 | 1m / 3m / 10m | **3 分钟**(Cron),300s(delegate) | Hermes 经验 |
| Worker toolset | 全开 / 隔离 | **隔离**(kanban_* 专属) | I-4 cache + 安全 |

---

> 下一篇:[09_human_channels.md](./09_human_channels.md) — 人机协作 + 多平台 Channel
