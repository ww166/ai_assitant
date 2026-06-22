# 15 · 任务生命周期(Task Lifecycle)

> v7 用 Petri Net / State Chart 形式化任务生命周期,根本性解决"任务死活不知"、"失败无恢复"、"进度不可知"等问题。

---

## 一、为什么需要形式化生命周期

### 1.1 v6 的不足

v6 用 Goal / Plan / Action / Observation 4 级认知 + Agent/Harness/Session/Operation/Turn 5 级运行时,但:
- 任务状态转换是隐式的
- 死锁检测缺算法
- 进度不可形式化度量
- 失败恢复策略不完整

### 1.2 v7 解法

```
v7 任务生命周期 = 扩展 State Chart + Petri Net
- 状态:declared → ready → executing → verifying → completed/failed/abandoned
- 转换:由事件触发,可形式化推理
- 死锁检测:Wait-For Graph 算法(O(V+E),T-3)
- 进度:形式化度量函数
- 恢复:策略表驱动
```

---

## 二、任务状态机(Task State Chart)

### 2.1 状态集

```python
class TaskStatus(str, Enum):
    """任务状态(扩展 v6)。"""
    
    # 初始
    DECLARED = 'declared'             # 已声明,未启动
    
    # 准备
    PLANNING = 'planning'             # 规划中(LLM 生成 Plan)
    PLANNED = 'planned'               # 规划完成
    READY = 'ready'                   # 可执行(依赖满足)
    BLOCKED = 'blocked'               # 依赖未满足
    
    # 执行
    EXECUTING = 'executing'           # 执行中
    PAUSED = 'paused'                 # 暂停(用户/系统)
    AWAITING_APPROVAL = 'awaiting_approval'  # 等待用户批准
    AWAITING_INPUT = 'awaiting_input'  # 等待用户输入
    
    # 验证
    VERIFYING = 'verifying'           # 验证中
    RE_PLANNING = 're_planning'       # 重规划中
    
    # 终态
    COMPLETED = 'completed'           # 成功完成
    FAILED = 'failed'                 # 失败(可达,不可恢复)
    ABANDONED = 'abandoned'           # 主动放弃
    EXPIRED = 'expired'               # 超时过期
```

### 2.2 状态转换图

```
                 ┌──────────┐
                 │ declared │
                 └────┬─────┘
                      │ plan()
                      ↓
                 ┌──────────┐
        ┌────────│ planning │────────┐
        │        └────┬─────┘        │
        │ replan()    │ plan_done    │ plan_failed
        │             ↓              ↓
        │        ┌────────┐      ┌────────┐
        │        │planned │      │failed  │
        │        └───┬────┘      └────────┘
        │            │ deps_satisfied
        │            ↓
        │        ┌────────┐  start()
        ├────────│ ready  │─────────┐
        │        └────────┘         │
        │                           ↓
        │        ┌──────────┐  pause() ┌────────┐
        │        │executing │──────────│paused  │
        │        └──┬───────┘  resume()└────────┘
        │           │
        │           │ finish / verify
        │           ↓
        │       ┌──────────┐
        │       │verifying │
        │       └────┬─────┘
        │            │ verify_done
        │            ↓
        │       ┌──────────┐
        │       │completed │
        │       └──────────┘
        │
        │ (重规划)
        ↓
   ┌────────┐
   │ re_    │ ──→ planned (loop)
   │planning│
   └────────┘
   
   任意状态 → abandoned / expired (终态)
   任意状态 → failed (验证失败)
```

### 2.3 转换触发器

```python
@dataclass
class TransitionTrigger:
    """状态转换触发器。"""
    
    from_state: TaskStatus
    to_state: TaskStatus
    event: str                          # 触发事件
    guard: Callable[[Task], bool]       # 守卫条件
    action: Callable[[Task], None]      # 转换动作
    metadata: dict
```

```python
TRANSITIONS = [
    TransitionTrigger(
        from_state=TaskStatus.DECLARED,
        to_state=TaskStatus.PLANNING,
        event='start_planning',
        guard=lambda t: True,
        action=lambda t: t.start_planning(),
    ),
    TransitionTrigger(
        from_state=TaskStatus.PLANNING,
        to_state=TaskStatus.PLANNED,
        event='plan_success',
        guard=lambda t: t.plan is not None,
        action=lambda t: log.info(f"task {t.id} planned"),
    ),
    TransitionTrigger(
        from_state=TaskStatus.PLANNED,
        to_state=TaskStatus.READY,
        event='check_deps',
        guard=lambda t: all_deps_satisfied(t),
        action=lambda t: notify_ready(t),
    ),
    TransitionTrigger(
        from_state=TaskStatus.READY,
        to_state=TaskStatus.EXECUTING,
        event='start_execution',
        guard=lambda t: resources_available(t),
        action=lambda t: acquire_resources(t),
    ),
    TransitionTrigger(
        from_state=TaskStatus.EXECUTING,
        to_state=TaskStatus.VERIFYING,
        event='execution_complete',
        guard=lambda t: True,
        action=lambda t: t.completed_at = utcnow(),
    ),
    TransitionTrigger(
        from_state=TaskStatus.VERIFYING,
        to_state=TaskStatus.COMPLETED,
        event='verify_success',
        guard=lambda t: all_criteria_met(t),
        action=lambda t: t.status = TaskStatus.COMPLETED,
    ),
    TransitionTrigger(
        from_state=TaskStatus.VERIFYING,
        to_state=TaskStatus.RE_PLANNING,
        event='verify_failed',
        guard=lambda t: t.replan_count < MAX_REPLAN,
        action=lambda t: t.replan_count += 1,
    ),
    TransitionTrigger(
        from_state=TaskStatus.VERIFYING,
        to_state=TaskStatus.FAILED,
        event='verify_failed',
        guard=lambda t: t.replan_count >= MAX_REPLAN,
        action=lambda t: log.error(f"task {t.id} failed after max replan"),
    ),
    # ... 等等
]
```

---

## 三、Petri Net 建模(高级)

### 3.1 Petri Net 简介

Petri Net(1962, Carl Adam Petri)是并发系统建模的数学工具:
- **Place**(库所):状态
- **Transition**(变迁):事件
- **Token**(令牌):状态实例
- **Arc**(弧):流转关系

### 3.2 v7 任务 Petri Net

```
Places:
  P1 = declared
  P2 = planned
  P3 = ready
  P4 = executing
  P5 = verifying
  P6 = completed (sink)
  P7 = failed (sink)

Transitions:
  T1 = plan()        : P1 → P2
  T2 = check_deps()  : P2 → P3
  T3 = start()       : P3 → P4
  T4 = finish()      : P4 → P5
  T5 = verify_ok()   : P5 → P6
  T6 = verify_fail() : P5 → P7

Tokens:
  每个 Task = 1 token,沿路径流动
```

### 3.3 Petri Net 优势

- **并发建模**:多个 Task 可同时在不同 place
- **死锁检测**:可通过 reachability 分析
- **活性证明**:可达性 + boundedness
- **形式化工具**:可用 LoLA、PIPE 等工具验证

### 3.4 扩展:带资源的 Petri Net

```
Places:
  P_resource = available_resources  # 容量 = N
  P_idle = idle_agents              # 容量 = M

Transitions:
  T_start: 需要 (token in P_idle) AND (token in P_resource)
  T_finish: 释放 token 到 P_idle 和 P_resource
```

---

## 四、进度度量(Progress Metrics)

### 4.1 形式化进度函数

设任务 T 有 N 个子任务,每个子任务 s_i 完成度 c_i ∈ [0, 1]:

```
Progress(T) = (Σ w_i · c_i) / Σ w_i
```

其中 w_i 是子任务权重(默认 1)。

### 4.2 进度采集

```python
class ProgressTracker:
    """任务进度跟踪器。"""
    
    def __init__(self, task: Task):
        self.task = task
        self.subtask_progress: dict[TaskId, float] = {}
    
    def update_subtask(self, subtask_id: TaskId, progress: float) -> None:
        self.subtask_progress[subtask_id] = max(0.0, min(1.0, progress))
    
    def overall_progress(self) -> float:
        total_weight = sum(s.weight for s in self.task.subtasks)
        if total_weight == 0:
            return 0.0
        
        weighted_sum = sum(
            self.subtask_progress.get(s.id, 0.0) * s.weight
            for s in self.task.subtasks
        )
        return weighted_sum / total_weight
    
    def velocity(self, window_minutes: int = 5) -> float:
        """最近 N 分钟的进度速率。"""
        # 采样历史进度
        samples = self.history.samples_in_window(window_minutes)
        if len(samples) < 2:
            return 0.0
        return (samples[-1].progress - samples[0].progress) / window_minutes
```

### 4.3 进度可视化

```python
def render_progress(task: Task, progress: ProgressTracker) -> str:
    """渲染进度条。"""
    p = progress.overall_progress()
    filled = int(p * 20)
    bar = "█" * filled + "░" * (20 - filled)
    return f"[{bar}] {p * 100:.1f}% | ETA: {progress.eta()}"
```

---

## 五、I-9 Task Liveness(任务活性)

### 5.1 不变量

∀ task: (progressed(Δt) ∨ abandoned(Δt)) where Δt < T_stale

### 5.2 Staleness 检测

```python
class LivenessMonitor:
    """任务活性监控器。"""
    
    DEFAULT_T_STALE = timedelta(hours=1)  # 默认 1 小时
    
    async def check(self, task: Task) -> LivenessStatus:
        """检查任务活性。"""
        
        now = utcnow()
        last_progress = task.last_progress_at or task.created_at
        delta = now - last_progress
        
        # 终态 → 永远 live
        if task.status in TERMINAL_STATES:
            return LivenessStatus.LIVE
        
        # 在 T_stale 内有进度 → live
        if delta < self.DEFAULT_T_STALE:
            return LivenessStatus.LIVE
        
        # 超时
        return LivenessStatus.STALE
    
    async def escalate_stale(self, task: Task) -> None:
        """升级停滞任务。"""
        
        # 1. 通知 supervisor
        await notify_supervisor(StaleTaskEvent(task))
        
        # 2. 尝试恢复
        recovery = await self.attempt_recovery(task)
        
        if not recovery.success:
            # 3. 询问用户
            await ask_user(
                f"Task {task.name} has been stale for {delta}. "
                f"Options: (a) continue, (b) replan, (c) abandon"
            )
```

### 5.3 自动恢复

```python
async def attempt_recovery(task: Task) -> RecoveryResult:
    """尝试自动恢复停滞任务。"""
    
    # 策略 1:重规划
    if task.replan_count < MAX_AUTO_REPLAN:
        return await replan(task)
    
    # 策略 2:重新分配 executor
    if task.executor and await is_executor_stuck(task.executor):
        return await reassign_executor(task)
    
    # 策略 3:增加超时
    if task.timeout:
        return await extend_timeout(task)
    
    return RecoveryResult(success=False, reason='no_recovery_available')
```

---

## 六、失败模式与恢复

### 6.1 失败分类

```python
class FailureKind(str, Enum):
    TIMEOUT = 'timeout'                   # 超时
    TOOL_ERROR = 'tool_error'             # 工具调用失败
    LLM_ERROR = 'llm_error'              # LLM 错误(API/超时/截断)
    PERMISSION_DENIED = 'permission_denied'  # 权限不足
    BUDGET_EXHAUSTED = 'budget_exhausted' # 预算耗尽
    DEADLOCK = 'deadlock'                 # 死锁
    RACE_CONDITION = 'race_condition'     # 竞争
    REQUIREMENT_CONFLICT = 'requirement_conflict'  # 需求冲突
    LLM_HALLUCINATION = 'llm_hallucination'   # LLM 幻觉
    USER_CANCEL = 'user_cancel'           # 用户取消
    UNKNOWN = 'unknown'
```

### 6.2 失败恢复策略

```python
@dataclass
class RecoveryStrategy:
    """失败恢复策略。"""
    
    failure_kind: FailureKind
    recovery_action: Literal[
        'retry',                # 重试
        'replan',               # 重规划
        'fallback',             # 降级
        'escalate',             # 升级(给 supervisor 或 user)
        'abandon',              # 放弃
    ]
    max_attempts: int
    backoff: BackoffConfig
    
RECOVERY_TABLE = {
    FailureKind.TIMEOUT: RecoveryStrategy(
        failure_kind=FailureKind.TIMEOUT,
        recovery_action='retry',
        max_attempts=3,
        backoff=ExponentialBackoff(base=5, max=60),
    ),
    FailureKind.TOOL_ERROR: RecoveryStrategy(
        failure_kind=FailureKind.TOOL_ERROR,
        recovery_action='retry',
        max_attempts=3,
        backoff=ExponentialBackoff(base=2, max=30),
    ),
    FailureKind.LLM_ERROR: RecoveryStrategy(
        failure_kind=FailureKind.LLM_ERROR,
        recovery_action='retry',
        max_attempts=5,
        backoff=ExponentialBackoff(base=1, max=20),
    ),
    FailureKind.LLM_HALLUCINATION: RecoveryStrategy(
        failure_kind=FailureKind.LLM_HALLUCINATION,
        recovery_action='replan',
        max_attempts=2,
        backoff=None,
    ),
    FailureKind.DEADLOCK: RecoveryStrategy(
        failure_kind=FailureKind.DEADLOCK,
        recovery_action='replan',
        max_attempts=1,
        backoff=None,
    ),
    FailureKind.BUDGET_EXHAUSTED: RecoveryStrategy(
        failure_kind=FailureKind.BUDGET_EXHAUSTED,
        recovery_action='escalate',
        max_attempts=0,
        backoff=None,
    ),
    FailureKind.PERMISSION_DENIED: RecoveryStrategy(
        failure_kind=FailureKind.PERMISSION_DENIED,
        recovery_action='escalate',
        max_attempts=0,
        backoff=None,
    ),
    FailureKind.USER_CANCEL: RecoveryStrategy(
        failure_kind=FailureKind.USER_CANCEL,
        recovery_action='abandon',
        max_attempts=0,
        backoff=None,
    ),
}
```

### 6.3 Saga 模式(分布式事务回滚)

```python
class TaskSaga:
    """任务 Saga(用于长任务的回滚)。"""
    
    def __init__(self, name: str):
        self.name = name
        self.steps: list[SagaStep] = []
        self.compensations: list[SagaStep] = []  # 反向补偿
    
    def add_step(self, step: SagaStep, compensation: SagaStep) -> None:
        self.steps.append(step)
        self.compensations.append(compensation)
    
    async def execute(self) -> SagaResult:
        """执行 Saga,失败时反向补偿。"""
        
        completed = []
        try:
            for step in self.steps:
                await step.execute()
                completed.append(step)
            return SagaResult.success()
        
        except Exception as e:
            # 反向补偿
            for step in reversed(completed):
                compensation = self.compensations[self.steps.index(step)]
                try:
                    await compensation.execute()
                except Exception as comp_e:
                    log.error(f"compensation failed: {comp_e}")
                    # 继续补偿,但记录失败
            return SagaResult.failure(e)
```

---

## 七、SLA 与超时

### 7.1 SLA 定义

```python
@dataclass
class TaskSLA:
    """任务 SLA。"""
    
    max_duration_seconds: int | None
    max_cost_usd: float | None
    max_iterations: int | None
    
    # 软目标(尽力而为)
    target_duration_seconds: int | None
    target_cost_usd: float | None
    
    # 升级阈值(超过触发)
    escalation_threshold: float  # 0.0-1.0
```

### 7.2 超时监控

```python
class TimeoutMonitor:
    """超时监控器。"""
    
    def __init__(self, sla: TaskSLA):
        self.sla = sla
        self.started_at: datetime | None = None
    
    def start(self) -> None:
        self.started_at = utcnow()
    
    def check(self) -> TimeoutStatus:
        if self.started_at is None:
            return TimeoutStatus.OK
        
        elapsed = (utcnow() - self.started_at).total_seconds()
        
        if self.sla.max_duration_seconds and elapsed > self.sla.max_duration_seconds:
            return TimeoutStatus.EXCEEDED
        
        if self.sla.target_duration_seconds and elapsed > self.sla.target_duration_seconds * self.sla.escalation_threshold:
            return TimeoutStatus.WARNING
        
        return TimeoutStatus.OK
```

---

## 八、长期任务的特殊性

### 8.1 长任务挑战

- 数小时/数天的任务
- 多 session 跨度
- 多次 Compaction
- LLM 状态易丢失

### 8.2 长任务支持

```python
class LongRunningTask:
    """长期任务支持。"""
    
    # 1. Checkpoint 频率
    checkpoint_interval_minutes: int = 15
    
    # 2. Belief 持久化
    persist_beliefs_to_db: bool = True
    
    # 3. 自动 Compaction
    auto_compact: bool = True
    
    # 4. Resume 协议
    resumable: bool = True
    
    # 5. State preservation
    preserve_full_state: bool = True
    
    # 6. Cross-session continuity
    cross_session: bool = True
```

### 8.3 Resume 协议

```python
async def resume_task(task_id: TaskId) -> Task:
    """恢复长期任务。"""
    
    # 1. 加载最新 checkpoint
    checkpoint = await load_latest_checkpoint(task_id)
    
    # 2. 重建状态
    state = await rebuild_state(checkpoint)
    
    # 3. 重放后续 message
    async for msg in bus.read_after(checkpoint.msg_id):
        state = apply_message(state, msg)
    
    # 4. 验证状态
    validate_state(state)
    
    # 5. 恢复执行
    task = state.task
    task.status = TaskStatus.EXECUTING
    return task
```

---

## 九、与 PMP 集成

任务生命周期 = PMP Executing + Monitoring & Controlling 流程:

```
PMP Executing → v7 TaskStatus.EXECUTING
PMP Monitoring → v7 ProgressTracker + LivenessMonitor
PMP Change Control → v7 Replanning
PMP Closing → v7 TaskStatus.COMPLETED
```

详见 [100_PMP_OVERVIEW.md](./100_PMP_OVERVIEW.md)。

---

## 十、案例研究

### 10.1 案例:长时间数据迁移

```python
task_migration = Task(
    id='t_migration',
    name='migrate_database',
    estimated_duration_seconds=4 * 3600,  # 4 小时
    
    sla=TaskSLA(
        max_duration_seconds=6 * 3600,
        target_duration_seconds=4 * 3600,
        max_cost_usd=100.0,
    ),
    
    long_running_config=LongRunningTask(
        checkpoint_interval_minutes=15,
        auto_compact=True,
        resumable=True,
    ),
    
    decomposition={
        'phase_1_export': {'duration': 3600},
        'phase_2_transform': {'duration': 7200},
        'phase_3_import': {'duration': 7200},
        'phase_4_verify': {'duration': 1800},
    },
)
```

执行中:
- 每 15 分钟 checkpoint
- 自动 Compaction
- 失败时 resume from checkpoint
- 监控进度,触发 I-9 liveness check

### 10.2 案例:Saga 回滚

```python
saga = TaskSaga('create_user_account')

saga.add_step(
    step=CreateUserInDB(),
    compensation=DeleteUserFromDB(),
)
saga.add_step(
    step=CreateUserInEmailService(),
    compensation=DeleteUserFromEmailService(),
)
saga.add_step(
    step=CreateUserInBillingService(),
    compensation=RefundUserInBillingService(),
)

# 执行
result = await saga.execute()

if not result.success:
    # 自动反向补偿已执行步骤
    # 最终状态:无副作用
```

---

## 十一、反思

**反思 1**:Petri Net 复杂度
- 完整 Petri Net 难以手写
- v7 用 State Chart 简化,关键路径用 Petri Net
- 用户多数只需 State Chart

**反思 2**:Liveness 检测误报
- 长任务可能正常慢(编译/部署)
- T_stale 需可配置(per-task)
- 误报 → 询问用户

**反思 3**:Saga 实施复杂度
- 补偿 action 难写(需要 idempotent)
- v7 提供 Saga 框架简化

**反思 4**:长期任务的 LLM 上下文
- 多次 Compaction 后,LLM 可能"忘记"任务目的
- v7 用 Belief Store + I-12 保证不丢

---

> **下一篇**:[16_TASK_VALIDATION.md](./16_TASK_VALIDATION.md) — 5 级校验(Schema/Policy/Invariant/Acceptance/Cross)