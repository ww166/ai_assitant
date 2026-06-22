# 32 · Kanban(异步 durable 多 Agent)

> v6 继承 + v7 增强的异步多 Agent 协作机制。

---

## 一、Kanban 概览

### 1.1 定义

Kanban = 异步任务队列,支持跨 session、跨进程。

| 特性 | 值 |
|------|-----|
| 同步 | ❌(异步) |
| Durable | ✅(持久化) |
| 标识 | KanbanTaskId |
| 适用 | 长任务、跨 session |

### 1.2 与 Delegate 区别

| 维度 | Delegate | Kanban |
|------|----------|--------|
| 同步 | ✅ | ❌ |
| Durable | ❌ | ✅ |
| 父等待 | ✅ | ❌ |
| 跨 session | ❌ | ✅ |
| 失败恢复 | 父死了子死 | 子死了可重试 |

---

## 二、Kanban Board

### 2.1 状态列

```
[Backlog] → [Todo] → [In Progress] → [Review] → [Done]
                                  ↓
                              [Blocked]
```

### 2.2 v7 Kanban Board

```python
class KanbanBoard(BaseModel):
    """v7 Kanban Board。"""
    
    id: BoardId
    project_id: ProjectId
    
    # 状态列
    columns: dict[str, list[KanbanTask]] = {
        'backlog': [],
        'todo': [],
        'in_progress': [],
        'review': [],
        'done': [],
        'blocked': [],
    }
    
    # 配置
    config: BoardConfig
    
    # 元数据
    created_at: datetime
    last_modified: datetime
```

### 2.3 Kanban Task

```python
class KanbanTask(BaseModel):
    """v7 Kanban Task。"""
    
    id: KanbanTaskId
    
    # 内容
    title: str
    description: str
    
    # 状态
    column: Literal['backlog', 'todo', 'in_progress', 'review', 'done', 'blocked']
    status: TaskStatus
    
    # 关联
    goal_id: GoalId | None
    parent_task_id: KanbanTaskId | None        # 子任务
    
    # 分配
    assigned_agent: AgentId | None
    
    # 优先级
    priority: float
    deadline: datetime | None
    
    # 时间
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    
    # 依赖
    depends_on: list[KanbanTaskId]
    
    # 元数据
    tags: list[str]
    estimate_hours: float
    actual_hours: float
    
    # v7 增强
    constraints: list[ConstraintId]
    supervisor_id: SupervisorId | None
    cost_budget_usd: float | None
    
    # 上下文
    context_snapshot: dict | None              # 创建时的状态快照
```

---

## 三、Kanban 引擎

### 3.1 核心操作

```python
class KanbanEngine:
    """v7 Kanban 引擎。"""
    
    def __init__(self, store: KanbanStore):
        self.store = store
    
    async def create_task(
        self,
        title: str,
        description: str,
        assigned_agent: AgentId,
        **kwargs,
    ) -> KanbanTask:
        """创建 Kanban task。"""
        
        task = KanbanTask(
            id=KanbanTaskId(ulid()),
            title=title,
            description=description,
            assigned_agent=assigned_agent,
            column='todo',
            status=TaskStatus.PENDING,
            created_at=utcnow(),
            **kwargs,
        )
        
        await self.store.add(task)
        
        # 通知 worker
        await notify_agent(assigned_agent, NewTaskEvent(task.id))
        
        return task
    
    async def transition(
        self,
        task_id: KanbanTaskId,
        from_column: str,
        to_column: str,
    ) -> None:
        """状态转换。"""
        
        task = await self.store.get(task_id)
        assert task.column == from_column, f'expected {from_column}, got {task.column}'
        
        # 检查依赖
        if to_column == 'in_progress':
            for dep_id in task.depends_on:
                dep = await self.store.get(dep_id)
                if dep.column != 'done':
                    raise TaskBlockedError(
                        f'task {task_id} blocked by {dep_id} (in {dep.column})',
                    )
        
        # 转换
        task.column = to_column
        task.last_modified = utcnow()
        await self.store.update(task)
        
        # 触发事件
        await bus.publish(KanbanTransitionEvent(
            task_id=task.id,
            from_column=from_column,
            to_column=to_column,
            timestamp=utcnow(),
        ))
    
    async def claim(
        self,
        agent: AgentId,
        column: str = 'todo',
    ) -> KanbanTask | None:
        """Agent claim 一个 task(从 todo → in_progress)。"""
        
        # 找匹配 task
        available = await self.store.get_by_column(column, assigned_agent=agent)
        
        if not available:
            return None
        
        # 取最高优先级
        task = max(available, key=lambda t: t.priority)
        
        # 转换
        await self.transition(task.id, column, 'in_progress')
        task.assigned_agent = agent
        task.started_at = utcnow()
        await self.store.update(task)
        
        return task
```

---

## 四、Kanban 工作流

### 4.1 自动化规则

```python
class KanbanAutomation:
    """v7 Kanban 自动化。"""
    
    async def setup_default_rules(self) -> None:
        """设置默认自动化规则。"""
        
        # 规则 1: in_progress → review 当所有 action 完成
        self.add_rule(
            on='action_complete',
            condition=lambda ctx: ctx.task.column == 'in_progress' and all_actions_done(ctx.task),
            action=lambda ctx: self.engine.transition(ctx.task.id, 'in_progress', 'review'),
        )
        
        # 规则 2: review → done 当 supervisor approve
        self.add_rule(
            on='supervisor_approve',
            condition=lambda ctx: ctx.task.column == 'review',
            action=lambda ctx: self.engine.transition(ctx.task.id, 'review', 'done'),
        )
        
        # 规则 3: Stale in_progress → blocked(I-9 liveness)
        self.add_rule(
            on='periodic_check',
            condition=lambda ctx: ctx.task.column == 'in_progress' and is_stale(ctx.task),
            action=lambda ctx: self.engine.transition(ctx.task.id, 'in_progress', 'blocked'),
        )
```

### 4.2 WIP Limit

```python
class WIPLimit:
    """v7 Kanban WIP(Work In Progress)限制。"""
    
    LIMITS = {
        'in_progress': 3,                         # 同时最多 3 个
        'review': 2,                               # 同时最多 2 个
    }
    
    async def check(self, task: KanbanTask, to_column: str) -> bool:
        """检查 WIP 限制。"""
        
        limit = self.LIMITS.get(to_column, float('inf'))
        current = await self.store.count_by_column(to_column)
        
        return current < limit
```

---

## 五、Kanban 与 v7 其他组件

### 5.1 与 Supervisor 集成

```python
class KanbanTaskWithSupervisor:
    """v7 Kanban task 自动挂 Supervisor。"""
    
    async def start_task(self, task: KanbanTask) -> None:
        # 创建 supervisor session
        supervisor = Supervisor(
            id=f'sup_{task.id}',
            supervised_agents=[task.assigned_agent],
            monitoring_strategy='active',
            checks=[
                InvariantCheck(['I-8', 'I-12']),
                CostCheck(critical_threshold=task.cost_budget_usd),
                ProgressCheck(),
            ],
        )
        
        # 关联到 task
        task.supervisor_id = supervisor.id
        await self.store.update(task)
        
        # 启动 supervisor
        await supervisor.start()
```

### 5.2 与 CNP 集成

```python
async def create_task_via_cnp(
    title: str,
    description: str,
    required_capabilities: list[Capability],
) -> KanbanTask:
    """用 CNP 分配 Kanban task。"""
    
    # 1. Announcement
    announcement = await self.cnp_manager.announce(
        TaskSpec(description=description, required_capabilities=required_capabilities),
    )
    
    # 2. Bidding
    bids = await self.cnp_manager.collect_bids(announcement, timeout=60)
    
    # 3. Award
    winning_bid = self.cnp_manager.select_winner(announcement, bids)
    
    # 4. 创建 Kanban task
    return await self.kanban.create_task(
        title=title,
        description=description,
        assigned_agent=winning_bid.contractor_id,
        contract_id=winning_bid.contract_id,
    )
```

---

## 六、Kanban Dashboard

```python
class KanbanDashboard:
    """v7 Kanban 仪表板。"""
    
    async def render(self, board: KanbanBoard) -> DashboardData:
        return DashboardData(
            columns={
                col: await self._render_column(tasks)
                for col, tasks in board.columns.items()
            },
            metrics={
                'throughput': await self.compute_throughput(),
                'cycle_time': await self.compute_cycle_time(),
                'lead_time': await self.compute_lead_time(),
                'wip': await self.compute_wip(),
                'blocked_count': len(board.columns.get('blocked', [])),
            },
            bottlenecks=await self.identify_bottlenecks(),
        )
```

---

## 七、案例研究

### 7.1 案例:多 Agent 异步任务

```python
# 1. 主 Agent 创建多个 Kanban task
for subtask in subtasks:
    await kanban.create_task(
        title=subtask.name,
        description=subtask.description,
        assigned_agent=None,                     # 后续 claim
        priority=subtask.priority,
        depends_on=subtask.dependencies,
    )

# 2. Workers claim 并执行
worker1 = 'agent_a'
worker2 = 'agent_b'

task1 = await kanban.claim(worker1)
task2 = await kanban.claim(worker2)

# 3. 各自异步执行(主 Agent 不阻塞)
asyncio.create_task(worker1.execute(task1))
asyncio.create_task(worker2.execute(task2))

# 4. 主 Agent 继续其他工作
```

### 7.2 案例:跨 Session 任务

```
Session 1: 创建 task
Session 2: Worker claim 并执行
Session 3: 验证 + 完成

中间 Session 关闭,任务持久化。
```

---

## 八、与其他多 Agent 关系

| 维度 | Kanban | Delegate | Cron |
|------|--------|----------|------|
| 同步 | ❌ | ✅ | ❌ |
| Durable | ✅ | ❌ | ✅ |
| 触发 | 手动/事件 | 立即 | 定时 |
| 适用 | 长任务 | 短任务 | 周期任务 |

---

## 九、反思

**反思 1**:Kanban 复杂度
- 状态机 + 规则引擎 + WIP
- v7 提供 SDK 简化

**反思 2**:可视化
- Kanban 强依赖可视化
- v7 提供 web UI

**反思 3**:持久化
- SQLite / Postgres
- 必须 ACID

**反思 4**:与 CNP 关系
- Kanban 是任务队列
- CNP 是任务分配方式
- 可组合

---

> **下一篇**:[33_CRON.md](./33_CRON.md) — Cron