# 33 · Cron(定时调度)

> v6 继承 + v7 增强的定时任务调度机制。

---

## 一、Cron 概览

### 1.1 定义

Cron = 定时触发的异步任务,持久化。

| 特性 | 值 |
|------|-----|
| 同步 | ❌(异步) |
| Durable | ✅(持久化) |
| 标识 | DispatchId |
| 适用 | 周期任务、后台 polling |

### 1.2 v7 Cron vs 系统 Cron

| 维度 | 系统 Cron | v7 Cron |
|------|----------|---------|
| 调度 | crontab | 集成 scheduler |
| 任务 | shell 命令 | Agent task |
| 监控 | 日志 | OTel + Dashboard |
| 重试 | 无 | 内置 |

---

## 二、Cron 调度

### 2.1 调度表达式

```python
@dataclass
class CronSchedule:
    """v7 Cron 调度表达式。"""
    
    # 标准 cron 表达式
    cron_expression: str                         # "*/5 * * * *" = 每 5 分钟
    
    # 或精细定义
    minute: str = '*'
    hour: str = '*'
    day_of_month: str = '*'
    month: str = '*'
    day_of_week: str = '*'
    
    # 高级
    interval_seconds: int | None = None         # 简单间隔
    start_at: datetime | None = None
    end_at: datetime | None = None
    timezone: str = 'UTC'
    
    # 任务类型
    task_type: Literal['once', 'recurring', 'interval']
    max_runs: int | None = None
```

### 2.2 任务定义

```python
class CronTask(BaseModel):
    """v7 Cron 任务。"""
    
    id: CronTaskId
    
    # 名称 + 描述
    name: str
    description: str
    
    # 调度
    schedule: CronSchedule
    
    # 任务内容
    agent: AgentId                               # 用哪个 agent
    prompt: str                                   # prompt 模板
    
    # 参数
    params: dict
    
    # 状态
    enabled: bool = True
    last_run_at: datetime | None
    last_run_status: TaskStatus | None
    next_run_at: datetime | None
    
    # 重试
    retry_strategy: RetryStrategy
    max_consecutive_failures: int = 3
    
    # 失败处理
    on_failure: Literal['skip', 'retry', 'notify', 'disable']
    
    # 元数据
    created_at: datetime
    created_by: ComponentId
    
    # v7 增强
    constraints: list[ConstraintId]
    supervisor_id: SupervisorId | None
    cost_budget_usd: float | None
    
    # 历史
    run_history: list[CronRun]                  # 最近 N 次运行
```

### 2.3 Cron Run

```python
class CronRun(BaseModel):
    """v7 Cron 运行记录。"""
    
    id: CronRunId
    cron_task_id: CronTaskId
    
    # 时间
    scheduled_at: datetime
    started_at: datetime
    finished_at: datetime | None
    
    # 状态
    status: TaskStatus
    
    # 结果
    output: str | None
    error: str | None
    
    # 度量
    cost_usd: float
    duration_seconds: float
    
    # 触发 Dispatch
    dispatch_id: DispatchId
```

---

## 三、Cron 调度器

### 3.1 核心循环

```python
class CronScheduler:
    """v7 Cron 调度器。"""
    
    def __init__(self):
        self.tasks: dict[CronTaskId, CronTask] = {}
        self.running: set[CronTaskId] = set()
    
    async def start(self) -> None:
        """启动调度器。"""
        
        # 加载 tasks
        await self._load_tasks()
        
        # 主循环(每秒检查)
        while True:
            now = utcnow()
            
            for task_id, task in self.tasks.items():
                if not task.enabled or task_id in self.running:
                    continue
                
                if self._should_run(task, now):
                    # 触发
                    asyncio.create_task(self._execute(task_id))
            
            await asyncio.sleep(1)
    
    def _should_run(self, task: CronTask, now: datetime) -> bool:
        """判断是否该运行。"""
        
        if task.schedule.task_type == 'once':
            return task.last_run_at is None
        
        if task.schedule.cron_expression:
            return croniter.match(task.schedule.cron_expression, now)
        
        if task.schedule.interval_seconds:
            if task.last_run_at is None:
                return True
            return (now - task.last_run_at).total_seconds() >= task.schedule.interval_seconds
        
        return False
```

### 3.2 执行

```python
async def _execute(self, task_id: CronTaskId) -> None:
    """执行 Cron 任务。"""
    
    self.running.add(task_id)
    
    task = self.tasks[task_id]
    
    run = CronRun(
        id=CronRunId(ulid()),
        cron_task_id=task_id,
        scheduled_at=utcnow(),
        status=TaskStatus.RUNNING,
        dispatch_id=DispatchId(ulid()),
    )
    
    try:
        # 1. 创建 dispatch
        dispatch = await self.dispatch_service.create(
            agent=task.agent,
            prompt=task.prompt,
            params=task.params,
            constraints=task.constraints,
            supervisor_id=task.supervisor_id,
            cost_budget_usd=task.cost_budget_usd,
        )
        
        run.dispatch_id = dispatch.id
        await self.run_store.add(run)
        
        # 2. 等待完成(durable)
        result = await self.dispatch_service.wait_for_completion(dispatch.id)
        
        # 3. 记录结果
        run.status = TaskStatus.SUCCEEDED if result.success else TaskStatus.FAILED
        run.output = result.output
        run.error = result.error
        run.cost_usd = result.cost_usd
        run.finished_at = utcnow()
        
        task.last_run_at = utcnow()
        task.last_run_status = run.status
        task.run_history.append(run)
        
        # 4. 失败处理
        if run.status == TaskStatus.FAILED:
            await self._handle_failure(task, run)
    
    except Exception as e:
        run.status = TaskStatus.FAILED
        run.error = str(e)
        await self._handle_failure(task, run)
    
    finally:
        self.running.discard(task_id)
        await self.run_store.update(run)
        await self.task_store.update(task)
```

---

## 四、失败处理

### 4.1 重试

```python
async def _handle_failure(self, task: CronTask, run: CronRun) -> None:
    """处理 Cron 失败。"""
    
    # 统计连续失败
    consecutive = self._count_consecutive_failures(task)
    
    if consecutive >= task.max_consecutive_failures:
        # 连续失败过多,根据策略处理
        if task.on_failure == 'disable':
            task.enabled = False
            await self.notify_admin(f'Cron task {task.name} disabled after {consecutive} failures')
        
        elif task.on_failure == 'notify':
            await self.notify_admin(f'Cron task {task.name} failed {consecutive} times')
        
        elif task.on_failure == 'retry':
            # 已经 retry,不再 retry
            pass
        
        elif task.on_failure == 'skip':
            # 跳过此次
            pass
    
    else:
        # 重试
        if task.retry_strategy.enabled:
            await asyncio.sleep(task.retry_strategy.backoff_seconds(consecutive))
            # 注意:重试由下次 scheduler 触发(自然 retry)
```

### 4.2 告警

```python
class CronAlerter:
    """v7 Cron 告警。"""
    
    async def alert(self, task: CronTask, run: CronRun, reason: str) -> None:
        """告警。"""
        
        message = f"""
        ⚠️ Cron task failed
        
        Task: {task.name} ({task.id})
        Scheduled: {run.scheduled_at}
        Reason: {reason}
        Error: {run.error}
        
        Please investigate.
        """
        
        # 通过 Channel 通知
        await self.channel_service.broadcast(
            channel='admin-alerts',
            message=message,
            priority='high',
        )
```

---

## 五、Cron + 其他组件

### 5.1 Cron + Kanban

```python
# Cron 触发后,创建 Kanban task
async def cron_to_kanban_handler(task: CronTask, run: CronRun) -> None:
    """Cron 完成 → Kanban task(后续处理)。"""
    
    kanban_task = await kanban.create_task(
        title=f'Process result of {task.name}',
        description=f'Process the cron output: {run.output}',
        priority=0.5,
    )
```

### 5.2 Cron + Supervisor

```python
# Cron 任务必须有 supervisor(独立)
class SupervisedCronTask(CronTask):
    """v7 Cron task 必挂 supervisor。"""
    
    supervisor_id: SupervisorId
    
    async def _execute(self):
        # 启动 supervisor
        await supervisor_service.start(self.supervisor_id)
        # 执行
        ...
```

---

## 六、Cron Dashboard

```python
class CronDashboard:
    """v7 Cron 仪表板。"""
    
    async def render(self) -> DashboardData:
        tasks = await self.task_store.list_all()
        
        return DashboardData(
            tasks=[
                {
                    'id': t.id,
                    'name': t.name,
                    'enabled': t.enabled,
                    'next_run': t.next_run_at,
                    'last_run_status': t.last_run_status,
                    'consecutive_failures': self._count_consecutive_failures(t),
                }
                for t in tasks
            ],
            stats={
                'total': len(tasks),
                'enabled': sum(1 for t in tasks if t.enabled),
                'failed_last_hour': await self._count_failures_since(now - timedelta(hours=1)),
                'success_rate_24h': await self._success_rate_24h(),
            },
        )
```

---

## 七、案例研究

### 7.1 案例:每日报告生成

```python
daily_report_cron = CronTask(
    name='daily_report',
    description='Generate daily metrics report',
    schedule=CronSchedule(
        cron_expression='0 9 * * *',              # 每天 9:00
        timezone='America/New_York',
    ),
    agent='report-generator',
    prompt='Generate yesterday\'s metrics report',
    retry_strategy=RetryStrategy(
        enabled=True,
        max_attempts=3,
        backoff_seconds=300,
    ),
    on_failure='notify',
    supervisor_id='sup_daily_report',
)
```

### 7.2 案例:每 5 分钟 health check

```python
health_check_cron = CronTask(
    name='health_check',
    description='Periodic system health check',
    schedule=CronSchedule(
        interval_seconds=300,                     # 5 分钟
        task_type='interval',
    ),
    agent='health-checker',
    prompt='Check system health and report anomalies',
    on_failure='skip',                           # 不重试,记录即可
    cost_budget_usd=0.50,
)
```

### 7.3 案例:依赖数据可用性

```python
# 等数据库有数据后才触发
data_dependent_cron = CronTask(
    name='data_dependent_analysis',
    schedule=CronSchedule(
        cron_expression='*/30 * * * *',          # 每 30 分钟
    ),
    agent='analyst',
    prompt='Run analysis if data is available',
    params={
        'check_data': True,
        'data_source': 'postgres://main',
    ),
    on_failure='skip',
)
```

---

## 八、与其他多 Agent 关系

| 维度 | Cron | Kanban | Delegate |
|------|------|--------|----------|
| 同步 | ❌ | ❌ | ✅ |
| Durable | ✅ | ✅ | ❌ |
| 触发 | 定时 | 事件/手动 | 立即 |
| 适用 | 周期 | 长任务 | 短任务 |

详见 [31_DELEGATION.md](./31_DELEGATION.md) / [32_KANBAN.md](./32_KANBAN.md)。

---

## 九、反思

**反思 1**:Cron 与时区
- 时区错误导致任务错乱
- v7 强制 timezone 字段

**反思 2**:并发 Cron
- 同一 cron 可能并行触发
- v7 用 running 集合防重入

**反思 3**:历史保留
- run_history 可能爆炸
- v7 限制最近 N 次

**反思 4**:可观测性
- Cron 失败难发现
- v7 用 OTel + 告警

---

> **下一篇**:[41_CONTEXT_ENGINEERING.md](./41_CONTEXT_ENGINEERING.md) — Context Engineering