# 162 · 任务编排系统 v7(Task Orchestration)

> 基于 Temporal、Airflow、Celery、Inngest 的真实工业级实现,设计 v7 旁路任务编排系统。

**参考来源**:
- Temporal:https://github.com/temporalio/temporal(耐用执行 + 自动重试)
- Airflow:https://github.com/apache/airflow(DAG + 监控)
- Celery:https://github.com/celery/celery(分布式任务队列)
- Inngest:https://github.com/inngest/inngest(durable functions + steps)
- v7 现有 Hook 系统(详见 [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md))

---

## 一、设计目标

用户需求拆解:
1. **旁路执行**(不阻塞主流程)
2. **定时任务**(cron)
3. **一次性任务**(one-time,future)
4. **条件性任务**(满足条件时触发)
5. **Hook 触发任务**(事件驱动)
6. **足够灵活**(支持多种调度)
7. **健壮**(失败恢复)
8. **稳定**(工业级可靠性)

### 1.1 v7 任务编排核心原则

```
✅ Durable(耐用执行 - Temporal 借鉴)
✅ DAG-based(复杂工作流 - Airflow 借鉴)
✅ Step-based(可重试步骤 - Inngest 借鉴)
✅ Async queue(异步任务 - Celery 借鉴)
✅ Hook-triggered(事件驱动 - v7 自有)
✅ Conditional(条件触发 - v7 增强)
✅ Schedule(定时 - cron + interval)
✅ Bypass(旁路,不阻塞主流程)
```

---

## 二、5 种任务类型

### 2.1 任务类型

```python
class TaskTriggerType(str, Enum):
    """v7 任务触发类型。"""
    
    SCHEDULED = 'scheduled'                        # 定时(cron)
    ONE_TIME = 'one_time'                          # 一次性(future timestamp)
    CONDITIONAL = 'conditional'                    # 条件触发
    HOOK_TRIGGERED = 'hook_triggered'              # Hook 事件触发
    MANUAL = 'manual'                              # 手动触发
    
    # v7 扩展
    DEPENDENT = 'dependent'                        # 依赖其他任务完成
    INTERVAL = 'interval'                          # 间隔重复
```

### 2.2 详细定义

```python
@dataclass
class ScheduledTask:
    """定时任务(cron)。"""
    
    id: TaskId
    name: str
    description: str
    
    # 调度
    schedule: CronSchedule                          # cron 表达式
    timezone: str = 'UTC'
    
    # 任务内容
    action: TaskAction
    
    # 配置
    enabled: bool = True
    max_retries: int = 3
    retry_delay_seconds: int = 60
    
    # 历史
    last_run_at: datetime | None
    last_run_status: TaskStatus | None
    next_run_at: datetime | None
    
    # 元数据
    created_at: datetime
    created_by: ComponentId
    tags: list[str] = []

@dataclass
class OneTimeTask:
    """一次性任务。"""
    
    id: TaskId
    name: str
    description: str
    
    # 触发时间
    run_at: datetime
    
    # 任务内容
    action: TaskAction
    
    # 配置(同 Scheduled)
    max_retries: int = 3
    
    # 状态
    status: Literal['pending', 'running', 'completed', 'failed', 'cancelled']
    executed_at: datetime | None

@dataclass
class ConditionalTask:
    """条件性任务。"""
    
    id: TaskId
    name: str
    
    # 触发条件
    conditions: list[Condition]                     # 全部满足才触发
    condition_logic: Literal['and', 'or']
    
    # 检查频率
    check_interval_seconds: int = 60
    
    # 任务内容
    action: TaskAction
    
    # 配置
    enabled: bool = True
    max_triggers_per_day: int = 100                # 防止反复触发

@dataclass
class HookTriggeredTask:
    """Hook 触发任务。"""
    
    id: TaskId
    name: str
    
    # 触发 Hook(对齐 v7 hook 系统)
    trigger_event: str                             # 'PostToolUse', 'Notification', etc.
    matcher: str = '*'                              # tool/pattern matching
    conditions: list[Condition] = []
    
    # 任务内容
    action: TaskAction
    
    # 节流
    throttle_per_minute: int = 60

@dataclass
class DependentTask:
    """依赖任务。"""
    
    id: TaskId
    name: str
    
    depends_on: list[TaskId]                       # 依赖的任务
    trigger_when: Literal['all_success', 'any_success', 'all_complete', 'any_complete']
    
    action: TaskAction
```

---

## 三、Task Action 定义

```python
class TaskAction(BaseModel):
    """v7 Task 动作定义。"""
    
    # 模式 1:Agent task
    agent_id: AgentId | None
    prompt: str
    context: dict = {}
    
    # 模式 2:Workflow task
    workflow_name: str | None
    workflow_input: dict = {}
    
    # 模式 3:Tool call
    tool_name: str | None
    tool_args: dict = {}
    
    # 模式 4:Shell command
    command: str | None
    working_dir: str | None
    
    # 模式 5:HTTP webhook
    webhook_url: str | None
    webhook_method: Literal['GET', 'POST'] = 'POST'
    webhook_payload: dict = {}
    
    # 模式 6:复合(v7 增强)
    sequence: list[TaskAction] | None = None          # 顺序执行
    parallel: list[TaskAction] | None = None          # 并行执行
    condition: Condition | None = None                 # 条件执行
    
    # 通用
    timeout_seconds: int = 3600
    retry_strategy: RetryStrategy | None = None
    on_failure: FailureAction | None = None
    on_success: TaskAction | None = None              # 链式
```

---

## 四、Task Orchestration 引擎

### 4.1 引擎架构

```python
class V7TaskOrchestrator:
    """v7 任务编排引擎。"""
    
    def __init__(
        self,
        task_store: TaskStore,
        scheduler: TaskScheduler,
        executor: TaskExecutor,
        hook_bridge: HookBridge,
    ):
        self.task_store = task_store
        self.scheduler = scheduler
        self.executor = executor
        self.hook_bridge = hook_bridge
    
    async def start(self) -> None:
        """启动编排器。"""
        
        # 1. 加载所有任务
        await self._load_all_tasks()
        
        # 2. 启动 scheduler loop
        asyncio.create_task(self._scheduler_loop())
        
        # 3. 启动条件检查 loop
        asyncio.create_task(self._condition_check_loop())
        
        # 4. 注册 hook listeners
        await self.hook_bridge.register_listener(self._on_hook_event)
        
        log.info('V7 Task Orchestrator started')
    
    async def _scheduler_loop(self) -> None:
        """调度器主循环(每秒检查)。"""
        
        while True:
            try:
                await asyncio.sleep(1)
                
                # 1. 找到需要执行的任务
                now = utcnow()
                pending = await self.task_store.get_pending_due(now)
                
                # 2. 执行
                for task in pending:
                    # 防止重复执行
                    if task.id in self.running:
                        continue
                    
                    self.running.add(task.id)
                    asyncio.create_task(self._execute_safe(task))
                
            except Exception as e:
                log.error(f'Scheduler loop error: {e}')
                await asyncio.sleep(5)
    
    async def _condition_check_loop(self) -> None:
        """条件检查循环(每分钟)。"""
        
        while True:
            try:
                await asyncio.sleep(60)
                
                # 检查所有 conditional task
                conditional_tasks = await self.task_store.get_conditional()
                
                for task in conditional_tasks:
                    if await self._check_conditions(task.conditions):
                        await self._trigger_task(task)
                        
            except Exception as e:
                log.error(f'Condition check error: {e}')
    
    async def _on_hook_event(self, event: HookEvent) -> None:
        """Hook 事件处理。"""
        
        # 找匹配的任务
        hook_tasks = await self.task_store.get_hook_triggered(event.event_name)
        
        for task in hook_tasks:
            if self._match_hook_task(task, event):
                # 节流检查
                if self._is_throttled(task):
                    continue
                
                await self._trigger_task(task, event_data=event.data)
```

### 4.2 执行(借鉴 Temporal 的 durable execution)

```python
class V7TaskExecutor:
    """v7 任务执行器(durable execution)。"""
    
    async def execute(
        self,
        task: Task,
        context: ExecutionContext,
    ) -> TaskResult:
        """执行任务(借鉴 Temporal + Inngest)。"""
        
        attempt = context.attempt
        start_time = utcnow()
        
        # 1. 持久化 started(借鉴 Temporal event history)
        await self.history.record(TaskStartedEvent(
            task_id=task.id,
            attempt=attempt,
            started_at=start_time,
        ))
        
        try:
            # 2. 执行(action 类型分派)
            if task.action.agent_id:
                result = await self._execute_agent(task.action, context)
            
            elif task.action.workflow_name:
                result = await self._execute_workflow(task.action, context)
            
            elif task.action.tool_name:
                result = await self._execute_tool(task.action, context)
            
            elif task.action.command:
                result = await self._execute_command(task.action, context)
            
            elif task.action.webhook_url:
                result = await self._execute_webhook(task.action, context)
            
            # 3. 处理 sequence/parallel/condition
            elif task.action.sequence:
                result = await self._execute_sequence(task.action.sequence, context)
            
            elif task.action.parallel:
                result = await self._execute_parallel(task.action.parallel, context)
            
            else:
                raise TaskActionError(f'Unknown action type')
            
            # 4. 持久化 completed
            await self.history.record(TaskCompletedEvent(
                task_id=task.id,
                attempt=attempt,
                result=result,
                completed_at=utcnow(),
            ))
            
            # 5. on_success(链式)
            if task.action.on_success:
                await self._trigger_task(task.action.on_success)
            
            return result
        
        except Exception as e:
            # 6. 失败处理
            await self.history.record(TaskFailedEvent(
                task_id=task.id,
                attempt=attempt,
                error=e,
                failed_at=utcnow(),
            ))
            
            # 7. Retry(借鉴 Temporal auto-retry)
            if attempt < (task.max_retries or 3):
                await asyncio.sleep(task.retry_delay_seconds * (2 ** attempt))  # 指数 backoff
                return await self.execute(task, context.next_attempt())
            
            # 8. on_failure
            if task.action.on_failure:
                await self._execute_safe(task.action.on_failure)
            
            raise
```

---

## 五、Task Scheduler(调度器)

### 5.1 Cron 调度器

```python
class V7CronScheduler:
    """v7 Cron 调度器。"""
    
    def __init__(self):
        self.scheduled: dict[TaskId, CronExpression] = {}
    
    def should_run(self, task: ScheduledTask, now: datetime) -> bool:
        """判断是否应该运行。"""
        
        if not task.enabled:
            return False
        
        # 解析 cron
        from croniter import croniter
        itr = croniter(task.schedule.cron_expression, task.last_run_at or now)
        next_run = itr.get_next(datetime)
        
        return now >= next_run
    
    def get_next_run(self, task: ScheduledTask) -> datetime:
        """计算下次运行时间。"""
        
        from croniter import croniter
        itr = croniter(task.schedule.cron_expression, task.last_run_at or utcnow())
        return itr.get_next(datetime)
```

### 5.2 Interval 调度器

```python
class V7IntervalScheduler:
    """v7 Interval 调度器(借鉴 Inngest)。"""
    
    def should_run(self, task: IntervalTask, now: datetime) -> bool:
        if task.last_run_at is None:
            return True
        return (now - task.last_run_at).total_seconds() >= task.interval_seconds
```

---

## 六、Condition Engine(条件引擎)

### 6.1 Condition 类型

```python
class Condition(BaseModel):
    """v7 条件。"""
    
    # 类型
    kind: Literal[
        'time',              # 时间条件
        'metric',            # 指标条件
        'event',             # 事件条件
        'state',             # 状态条件
        'compound',          # 复合条件
    ]
    
    # 配置
    expression: str                              # 表达式
    
    # 评估
    eval_context: dict

class V7ConditionEvaluator:
    """v7 条件评估器。"""
    
    async def evaluate(
        self,
        condition: Condition,
        context: dict,
    ) -> bool:
        """评估条件。"""
        
        if condition.kind == 'time':
            return self._eval_time(condition, context)
        
        elif condition.kind == 'metric':
            return await self._eval_metric(condition, context)
        
        elif condition.kind == 'event':
            return await self._eval_event(condition, context)
        
        elif condition.kind == 'state':
            return await self._eval_state(condition, context)
        
        elif condition.kind == 'compound':
            return await self._eval_compound(condition, context)
    
    def _eval_time(self, condition: Condition, context: dict) -> bool:
        """时间条件示例。"""
        
        now = utcnow()
        
        # 表达式示例:'hour >= 9 and hour < 18'
        expr = condition.expression
        hour = now.hour
        
        # 安全 eval(白名单)
        safe_dict = {'hour': hour, 'now': now}
        return eval(expr, {'__builtins__': {}}, safe_dict)
    
    async def _eval_metric(self, condition: Condition, context: dict) -> bool:
        """指标条件示例。"""
        
        # 'cpu_usage < 0.8'
        metric_name, op, threshold = self._parse_metric_condition(condition.expression)
        
        current = await self.metrics_collector.get_current(metric_name)
        return self._compare(current, op, threshold)
    
    async def _eval_event(self, condition: Condition, context: dict) -> bool:
        """事件条件示例。"""
        
        # 'event_count(error, last_hour) > 10'
        ...
    
    async def _eval_state(self, condition: Condition, context: dict) -> bool:
        """状态条件示例。"""
        
        # 'belief_exists("server_cpu_high")'
        ...
```

### 6.2 常用 Condition 示例

```python
COMMON_CONDITIONS = {
    'cpu_high': Condition(
        kind='metric',
        expression='cpu_usage > 0.8',
    ),
    'error_spike': Condition(
        kind='event',
        expression='event_count(error, last_hour) > 10',
    ),
    'business_hours': Condition(
        kind='time',
        expression='hour >= 9 and hour < 18',
    ),
    'deployment_window': Condition(
        kind='time',
        expression='day_of_week == 6 or day_of_week == 7',   # 周末
    ),
    'low_disk': Condition(
        kind='metric',
        expression='disk_free_percent < 10',
    ),
}
```

---

## 七、Hook 集成(v7 优势)

### 7.1 Hook 触发器

```python
class V7HookTriggeredTask:
    """v7 Hook 触发任务。"""
    
    async def setup(
        self,
        task: HookTriggeredTask,
    ) -> None:
        """注册 Hook 监听。"""
        
        await self.hook_bridge.subscribe(
            event=task.trigger_event,
            matcher=task.matcher,
            handler=lambda event: self._handle_event(task, event),
        )
    
    async def _handle_event(
        self,
        task: HookTriggeredTask,
        event: HookEvent,
    ) -> None:
        """处理 Hook 事件。"""
        
        # 1. 检查条件
        for cond in task.conditions:
            if not await self.condition_evaluator.evaluate(cond, event.dict()):
                return
        
        # 2. 节流
        if not self._should_throttle(task):
            return
        
        # 3. 触发任务
        await self.trigger_task(task, event_data=event.data)
```

### 7.2 实际场景

```python
# 场景:PostToolUse Write → 自动 lint
lint_task = HookTriggeredTask(
    name='auto_lint_after_write',
    trigger_event='PostToolUse',
    matcher='Write|Edit',
    action=TaskAction(
        command='eslint --fix $FILE_PATH',
    ),
)

# 场景:检测到错误 → 通知 Slack
notify_task = HookTriggeredTask(
    name='notify_slack_on_error',
    trigger_event='PostToolUseFailure',
    matcher='*',
    conditions=[Condition(
        kind='event',
        expression='severity == "high"',
    )],
    action=TaskAction(
        webhook_url='https://hooks.slack.com/services/...',
        webhook_method='POST',
        webhook_payload={'text': 'Error detected: {{error_message}}'},
    ),
)
```

---

## 八、Task History & Replay(Temporal 借鉴)

### 8.1 Event Sourcing

```python
class V7TaskHistory:
    """v7 任务历史(借鉴 Temporal Event Sourcing)。"""
    
    async def record(self, event: TaskEvent) -> None:
        """记录事件。"""
        
        await self.event_store.append(EventRecord(
            id=EventId(ulid()),
            task_id=event.task_id,
            timestamp=utcnow(),
            event_type=type(event).__name__,
            data=event.model_dump(),
        ))
    
    async def get_history(self, task_id: TaskId) -> list[TaskEvent]:
        """获取任务完整历史。"""
        
        records = await self.event_store.query(task_id=task_id)
        return [self._deserialize(r) for r in records]
    
    async def replay(self, task_id: TaskId) -> TaskState:
        """重放任务到任意历史点(借鉴 Temporal)。"""
        
        events = await self.get_history(task_id)
        
        # 从头重放
        state = TaskState.initial()
        for event in events:
            state = self._apply_event(state, event)
        
        return state
```

### 8.2 Event Types

```python
TASK_EVENT_TYPES = [
    'TaskScheduled',          # 计划
    'TaskStarted',            # 开始
    'TaskRetried',            # 重试
    'TaskCompleted',          # 完成
    'TaskFailed',             # 失败
    'TaskCancelled',          # 取消
    'HookTriggered',          # Hook 触发
    'ConditionMet',           # 条件满足
    'StepCompleted',          # 步骤完成
    'StepFailed',             # 步骤失败
    'RetryScheduled',         # 计划重试
    'TimeoutOccurred',        # 超时
]
```

---

## 九、可靠性与重试(Inngest 借鉴)

### 9.1 重试策略

```python
class RetryStrategy(BaseModel):
    """v7 重试策略(借鉴 Inngest step-based retry)。"""
    
    # 基础配置
    max_attempts: int = 3
    initial_delay_ms: int = 1000
    
    # 退避策略
    backoff: Literal['constant', 'linear', 'exponential'] = 'exponential'
    multiplier: float = 2.0
    max_delay_ms: int = 300_000                    # 5 分钟
    
    # 重试条件
    retry_on: list[Literal['timeout', 'error', 'rate_limit', 'transient']] = ['timeout', 'error', 'rate_limit', 'transient']
    
    # 不可重试错误
    no_retry_on: list[str] = ['PermissionDeniedError', 'BudgetExhaustedError']

class V7RetryManager:
    """v7 重试管理器。"""
    
    async def should_retry(
        self,
        error: V7Error,
        attempt: int,
        strategy: RetryStrategy,
    ) -> bool:
        """是否应该重试?"""
        
        # 1. 超过最大次数?
        if attempt >= strategy.max_attempts:
            return False
        
        # 2. 不可重试错误?
        if type(error).__name__ in strategy.no_retry_on:
            return False
        
        # 3. 是否在 retry_on 列表中?
        category = classify_error(error)
        if category.value not in strategy.retry_on:
            return False
        
        return True
    
    async def get_next_delay(self, attempt: int, strategy: RetryStrategy) -> float:
        """计算下次重试延迟(秒)。"""
        
        if strategy.backoff == 'constant':
            return strategy.initial_delay_ms / 1000
        
        elif strategy.backoff == 'linear':
            return (strategy.initial_delay_ms * (attempt + 1)) / 1000
        
        elif strategy.backoff == 'exponential':
            delay = strategy.initial_delay_ms * (strategy.multiplier ** attempt)
            return min(delay, strategy.max_delay_ms) / 1000
```

### 9.2 Idempotency(幂等性)

```python
class V7IdempotencyManager:
    """v7 幂等性管理(避免重复执行)。"""
    
    async def execute_idempotent(
        self,
        task_id: TaskId,
        attempt_key: str,
        action: Callable,
    ) -> TaskResult:
        """幂等执行。"""
        
        # 1. 检查是否已执行
        cached = await self.idempotency_store.get(task_id, attempt_key)
        if cached:
            return cached  # 返回缓存结果
        
        # 2. 执行
        try:
            result = await action()
            
            # 3. 缓存结果(短 TTL)
            await self.idempotency_store.put(
                task_id, attempt_key, result,
                ttl=timedelta(hours=1),
            )
            
            return result
        
        except Exception as e:
            # 失败不缓存
            raise
```

---

## 十、Task Dashboard

```python
class V7TaskDashboard:
    """v7 任务编排 Dashboard。"""
    
    async def render(self) -> DashboardData:
        return DashboardData(
            stats=TaskStats(
                total_tasks=await self._count_total(),
                by_type=await self._count_by_type(),
                by_status=await self._count_by_status(),
                running=await self._count_running(),
                failed_last_24h=await self._count_failed_since(timedelta(hours=24)),
                success_rate=await self._success_rate(),
            ),
            upcoming=await self._list_upcoming(limit=20),
            recent=await self._list_recent(limit=20),
            hooks_subscribed=await self._list_hook_tasks(),
            conditional_tasks=await self._list_conditional_tasks(),
        )
```

---

## 十一、与其他 v7 组件集成

| 组件 | 集成 |
|------|------|
| Hook 系统(35 事件) | Hook 触发器 |
| 多 Agent(CNP/Auction) | 任务分配 |
| Supervisor | 监控 + 异常响应 |
| Belief Store | 条件评估上下文 |
| Skill Library | 任务中的 skill 调用 |
| Cost Optimizer | 任务成本预算 |
| Reliability | 重试 + 降级 |

---

## 十二、案例研究

### 12.1 案例:每日报告生成(Scheduled)

```python
daily_report = ScheduledTask(
    name='daily_metrics_report',
    schedule=CronSchedule(cron_expression='0 9 * * *'),  # 每天 9:00
    action=TaskAction(
        agent_id='report-generator',
        prompt='Generate yesterday\'s metrics report',
    ),
    enabled=True,
)
```

### 12.2 案例:Webhook 触发部署(One-time)

```python
deploy = OneTimeTask(
    name='deploy_v2_release',
    run_at=datetime(2026, 6, 25, 10, 0),          # 6/25 10:00
    action=TaskAction(
        workflow_name='deploy',
        workflow_input={'version': '2.0.0', 'env': 'production'},
    ),
)
```

### 12.3 案例:错误率飙升时告警(Conditional)

```python
alert = ConditionalTask(
    name='alert_on_error_spike',
    conditions=[
        Condition(kind='metric', expression='error_rate_5m > 0.05'),
    ],
    check_interval_seconds=30,
    action=TaskAction(
        webhook_url='https://hooks.slack.com/services/...',
        webhook_payload={'text': 'Error rate exceeded 5%!'},
    ),
)
```

### 12.4 案例:PostToolUse 自动 lint(Hook-triggered)

```python
auto_lint = HookTriggeredTask(
    name='auto_lint',
    trigger_event='PostToolUse',
    matcher='Write|Edit',
    action=TaskAction(
        command='eslint --fix $FILE_PATH',
    ),
    throttle_per_minute=30,
)
```

### 12.5 案例:部署完成后通知(Dependent)

```python
notify = DependentTask(
    name='notify_on_deploy_complete',
    depends_on=['deploy_v2_release'],
    trigger_when='all_success',
    action=TaskAction(
        webhook_url='https://hooks.slack.com/services/...',
        webhook_payload={'text': 'Deployment complete!'},
    ),
)
```

---

## 十三、配置示例(.v7/tasks.yaml)

```yaml
# .v7/tasks.yaml

tasks:
  - name: daily_metrics_report
    type: scheduled
    schedule:
      cron: "0 9 * * *"
      timezone: "America/New_York"
    action:
      agent: report-generator
      prompt: "Generate yesterday's metrics"
    enabled: true

  - name: deploy_v2_release
    type: one_time
    run_at: "2026-06-25T10:00:00Z"
    action:
      workflow: deploy
      input:
        version: "2.0.0"
        env: "production"
    retry:
      max_attempts: 3
      backoff: exponential

  - name: alert_on_error_spike
    type: conditional
    conditions:
      - kind: metric
        expression: 'error_rate_5m > 0.05'
    check_interval: 30
    action:
      webhook: "https://hooks.slack.com/..."
      payload: {"text": "Error rate exceeded 5%"}

  - name: auto_lint
    type: hook_triggered
    trigger:
      event: PostToolUse
      matcher: "Write|Edit"
    action:
      command: "eslint --fix $FILE_PATH"
    throttle: 30

  - name: notify_on_deploy_complete
    type: dependent
    depends_on:
      - deploy_v2_release
    trigger_when: all_success
    action:
      webhook: "https://hooks.slack.com/..."
```

---

## 十四、v7 vs 工业级实现对比

| 维度 | Temporal | Airflow | Celery | Inngest | **v7** |
|------|---------|---------|--------|---------|--------|
| Durable execution | ✅ | ❌ | ❌ | ✅ | ✅ |
| DAG | ❌ | ✅ | ❌ | ✅ | ✅ |
| Async queue | ✅ | ❌ | ✅ | ✅ | ✅ |
| Auto-retry | ✅ | ✅ | ✅ | ✅ | ✅ |
| Event-driven | ✅ | ❌ | ❌ | ✅ | ✅ **35 事件** |
| Conditional | ✅ | ❌ | ❌ | ✅ | ✅ |
| Hooks | ❌ | ❌ | ❌ | ❌ | ✅ **35 hook 事件** |
| 6 层 memory | ❌ | ❌ | ❌ | ❌ | ✅ |
| I-9 Liveness | ❌ | ❌ | ❌ | ❌ | ✅ |
| I-12 Propagation | ❌ | ❌ | ❌ | ❌ | ✅ |
| **Bypass 旁路执行** | 部分 | 部分 | ✅ | 部分 | ✅ **first-class** |

**v7 融合各家精华,且与 v7 整体架构深度集成**。

---

## 十五、反思

**反思 1**:复杂度 vs 实用性
- 5 种类型 + 多种 action,可能太复杂
- v7 提供 wizard + 模板

**反思 2**:可靠性 vs 性能
- 重试 + Event Sourcing 增加开销
- 但对工业级任务必要

**反思 3**:Hook 集成优势
- v7 35 事件 Hook + 任务编排,提供独特能力
- 其他系统无此集成

**反思 4**:学习成本
- 5 种类型 + YAML 配置 = 较高学习曲线
- v7 提供默认模板 + auto-discovery

**反思 5**:与现有编排系统的协作
- v7 任务可调用外部(Temporal / Airflow API)
- 互不冲突

---

> **返回**:[README.md](./README.md) — v7 主索引
> 或参考:[160_HIERARCHICAL_MEMORY.md](./160_HIERARCHICAL_MEMORY.md) — 多层次记忆
> 或参考:[161_INFINITE_CONTEXT.md](./161_INFINITE_CONTEXT.md) — 无限上下文