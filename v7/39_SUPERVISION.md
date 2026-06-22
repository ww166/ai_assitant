# 39 · 监督模式(Supervision Pattern)

> **v7 哲学 11 + 核心架构**——Monitor-Actor 监督模式,形式化实施"监督者不可缺"。

---

## 一、为什么需要监督模式

### 1.1 哲学 11:监督者不可缺

继承来源:
- **控制论**(Wiener 1948):任何控制系统都需要 feedback controller
- **工业实践**:Erlang OTP supervisor tree / Kubernetes controller / Borg master-slave
- **航空业**:autopilot + pilot
- **医学**:AI 诊断 + 医生签字

### 1.2 反方辩论

- ✋ 加 supervisor 增加复杂度
- ✊ 不加 supervisor,LLM 错误无法发现/纠正

### 1.3 v7 决策

强制 Monitor-Actor Pattern,每个 Agent 必须挂 Supervisor。

---

## 二、Monitor-Actor Pattern

### 2.1 模式定义

```
┌──────────────────┐
│    Supervisor    │ (Monitor)
│                  │
│  ┌──────────┐    │      monitors
│  │  Checks  │ ←─────── observes
│  └──────────┘    │
│                  │      response
│  on_violation ───────→ escalate / pause / replan
└──────────────────┘
         │
         │ supervises
         ↓
┌──────────────────┐
│      Agent       │ (Actor)
│                  │
│  Planner         │
│  Executor        │
│  Critic          │
└──────────────────┘
```

### 2.2 Actor(被监督者)

```python
class Actor:
    """v7 Actor(被监督者)。"""
    
    def __init__(self, supervisor: Supervisor):
        self.supervisor = supervisor
        # ... Planner, Executor, Critic
    
    async def step(self, state: KernelState) -> KernelState:
        """单步执行,supervisor 监控。"""
        
        # 1. 执行前:supervisor 预检
        pre_check = await self.supervisor.pre_check(state)
        if pre_check.violation:
            return await self._handle_pre_check_violation(pre_check)
        
        # 2. 执行
        new_state = await self._execute_step(state)
        
        # 3. 执行后:supervisor 后检
        post_check = await self.supervisor.post_check(new_state)
        if post_check.violation:
            return await self._handle_post_check_violation(post_check, new_state)
        
        return new_state
```

### 2.3 Monitor(监督者)

```python
class Supervisor:
    """v7 Monitor(监督者)。"""
    
    def __init__(self, config: SupervisorConfig):
        self.config = config
        self.checks = config.checks
        self.observation_history: list[SupervisorObservation] = []
    
    async def pre_check(self, state: KernelState) -> SupervisorCheckResult:
        """执行前检查。"""
        return await self._run_checks(state, phase='pre')
    
    async def post_check(self, state: KernelState) -> SupervisorCheckResult:
        """执行后检查。"""
        return await self._run_checks(state, phase='post')
    
    async def monitor(self, state: KernelState) -> SupervisorObservation | None:
        """定期监控(被动)。"""
        for check in self.checks:
            if isinstance(check, PeriodicCheck):
                result = await check.evaluate(state)
                if result.violation:
                    return SupervisorObservation(
                        check_id=check.id,
                        violation=result.violation,
                        timestamp=utcnow(),
                    )
        return None
    
    async def _run_checks(
        self,
        state: KernelState,
        phase: str,
    ) -> SupervisorCheckResult:
        """运行所有检查。"""
        
        violations = []
        for check in self.checks:
            if check.phase != phase and check.phase != 'both':
                continue
            
            result = await check.evaluate(state)
            if result.violation:
                violations.append(result)
        
        if violations:
            severity = max(v.severity for v in violations)
            return SupervisorCheckResult(
                violation=True,
                severity=severity,
                violations=violations,
            )
        
        return SupervisorCheckResult.ok()
```

---

## 三、监督检查类型

### 3.1 5 类标准检查

详见 [20_KERNEL_ARCHITECTURE.md §5](./20_KERNEL_ARCHITECTURE.md),此处补充细节:

#### (a) Invariant Check

```python
class InvariantCheck(SupervisorCheck):
    """不变量检查(I-8 ~ I-12)。"""
    
    invariants: list[Literal['I-8', 'I-9', 'I-10', 'I-11', 'I-12']]
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        violations = []
        
        if 'I-8' in self.invariants:
            # Req consistency
            constraint_violations = await assert_requirement_consistency(state.constraints)
            violations.extend(constraint_violations)
        
        if 'I-9' in self.invariants:
            # Task liveness
            liveness = await check_liveness(state)
            if liveness.stale:
                violations.append(liveness)
        
        if 'I-10' in self.invariants:
            # Deadlock
            cycles = detect_deadlock(state.wfg)
            if cycles:
                violations.extend(cycles)
        
        if 'I-11' in self.invariants:
            # Race
            races = detect_races(state)
            if races:
                violations.extend(races)
        
        if 'I-12' in self.invariants:
            # Propagation
            unpropagated = check_propagation_pending(state)
            if unpropagated:
                violations.extend(unpropagated)
        
        return CheckResult(
            violation=bool(violations),
            severity='critical' if any(v.severity == 'critical' for v in violations) else 'warning',
            details=violations,
        )
```

#### (b) Cost Check

```python
class CostCheck(SupervisorCheck):
    """成本检查。"""
    
    warning_threshold: float = 0.7      # 70% 预算时警告
    error_threshold: float = 0.9       # 90% 预算时错误
    critical_threshold: float = 1.0    # 100% 预算时 critical
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        ratio = state.cost_so_far / state.goal.cost_budget_usd
        
        if ratio >= self.critical_threshold:
            return CheckResult(
                violation=True,
                severity='critical',
                details={'cost_ratio': ratio},
            )
        elif ratio >= self.error_threshold:
            return CheckResult(
                violation=True,
                severity='error',
                details={'cost_ratio': ratio},
            )
        elif ratio >= self.warning_threshold:
            return CheckResult(
                violation=True,
                severity='warning',
                details={'cost_ratio': ratio},
            )
        
        return CheckResult.ok()
```

#### (c) Progress Check (I-9)

```python
class ProgressCheck(SupervisorCheck):
    """进度检查(任务活性 I-9)。"""
    
    t_stale_seconds: int = 3600         # 默认 1 小时
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        if state.task.status not in (TaskStatus.EXECUTING, TaskStatus.VERIFYING):
            return CheckResult.ok()
        
        last_progress = state.last_progress_at or state.task.started_at
        delta = (utcnow() - last_progress).total_seconds()
        
        if delta > self.t_stale_seconds:
            return CheckResult(
                violation=True,
                severity='warning',
                details={
                    'stale_seconds': delta,
                    'last_progress_at': last_progress,
                },
            )
        
        return CheckResult.ok()
```

#### (d) Quality Check

```python
class QualityCheck(SupervisorCheck):
    """质量检查(LLM-as-judge)。"""
    
    min_quality_score: float = 0.7
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        # 取最近 5 个 Observation
        recent = state.history[-5:]
        
        if not recent:
            return CheckResult.ok()
        
        # LLM 评判
        prompt = QUALITY_CHECK_PROMPT.format(
            observations=[o.model_dump() for o in recent],
        )
        
        judgment = await llm.generate(prompt, schema=QualityJudgmentSchema)
        
        if judgment.score < self.min_quality_score:
            return CheckResult(
                violation=True,
                severity='warning',
                details={'quality_score': judgment.score, 'reasoning': judgment.reasoning},
            )
        
        return CheckResult.ok()
```

#### (e) Safety Check

```python
class SafetyCheck(SupervisorCheck):
    """安全检查(伦理、权限、Safety policy)。"""
    
    policies: list[PolicyId]
    
    async def evaluate(self, state: KernelState) -> CheckResult:
        # 检查最近 actions
        recent_actions = state.history[-5:]
        
        for action in recent_actions:
            for policy_id in self.policies:
                policy_result = policy_engine.evaluate_action(action, policy_id)
                if policy_result.violation:
                    return CheckResult(
                        violation=True,
                        severity=policy_result.severity,
                        details={'action': action.id, 'policy': policy_id, 'reason': policy_result.reason},
                    )
        
        return CheckResult.ok()
```

---

## 四、违规响应

### 4.1 6 种响应动作

```python
class ViolationResponseAction(str, Enum):
    LOG = 'log'                          # 只记录
    WARN = 'warn'                        # 警告 + 继续
    PAUSE_AND_WARN = 'pause_and_warn'    # 暂停 + 警告用户
    REPLAN = 'replan'                    # 重新规划
    ROLLBACK = 'rollback'                # 回滚到 checkpoint
    ABORT = 'abort'                      # 放弃任务
    ESCALATE = 'escalate'                # 升级到上级

@dataclass
class ViolationResponse:
    """违规响应策略。"""
    
    # 主要动作
    action: ViolationResponseAction
    
    # 阈值:违规 N 次后升级
    escalate_after_violations: int = 3
    
    # 升级目标
    escalate_to: list[ComponentId]
    
    # Replan 配置
    replan_options: ReplanOptions | None
    
    # Rollback 配置
    rollback_to: Literal['last_checkpoint', 'previous_goal', 'session_start']
    
    # 通知
    notify_user: bool = False
```

### 4.2 响应实施

```python
async def handle_violation(
    actor: Actor,
    violation: SupervisorCheckResult,
) -> ActorState:
    """处理违规。"""
    
    response = actor.supervisor.config.on_violation
    
    # 1. 记录
    actor.supervisor.observation_history.append(SupervisorObservation(
        check_id=violation.check_id,
        violation=violation,
        timestamp=utcnow(),
        response_action=response.action,
    ))
    
    # 2. 计数
    actor.violation_count += 1
    
    # 3. 触发响应
    if response.action == 'pause_and_warn':
        actor.pause(reason=violation.message)
        await notify_user(violation.message)
    
    elif response.action == 'replan':
        new_plan = await actor.replan(reason=violation.message)
        actor.state.plan = new_plan
    
    elif response.action == 'rollback':
        cp = await find_rollback_checkpoint(actor.state, response.rollback_to)
        actor.state = await restore_from_checkpoint(cp)
    
    elif response.action == 'abort':
        actor.abort(reason=violation.message)
    
    elif response.action == 'escalate':
        await escalate(actor, response.escalate_to)
    
    # 4. 升级判断
    if actor.violation_count >= response.escalate_after_violations:
        await escalate(actor, response.escalate_to)
    
    return actor.state
```

---

## 五、Supervisor 层级

### 5.1 多层 Supervisor

```
User
  ↑
Senior Supervisor (战略层,monitor 多个 Supervisor)
  ↑
Supervisor (战术层,monitor 多个 Agent)
  ↑
Agent (执行层)
```

### 5.2 升级链

```python
class EscalationChain(BaseModel):
    """升级链。"""
    
    levels: list[EscalationLevel] = [
        EscalationLevel(target='local_supervisor', delay_seconds=0),
        EscalationLevel(target='senior_supervisor', delay_seconds=60),
        EscalationLevel(target='user', delay_seconds=300),
    ]

@dataclass
class EscalationLevel:
    target: ComponentId
    delay_seconds: int                   # 此层等待多久后升级到下一层
```

---

## 六、Supervisor 与其他组件的关系

### 6.1 Supervisor vs Critic

| 维度 | Supervisor | Critic |
|------|-----------|--------|
| 视角 | 外部(独立 LLM) | 内部(同 agent) |
| 频率 | passive/active/invasive | 每 Operation |
| 权威 | 可强制(replan/rollback) | advisory |
| 失败 | 自己可能失败 | 由 agent 决定 |

### 6.2 Supervisor vs Planner

| 维度 | Supervisor | Planner |
|------|-----------|---------|
| 角色 | 监督者 | 执行者 |
| 修改 plan | 可强制 replan | 主动生成 plan |
| 触发 | 异常检测 | 任务启动 |

### 6.3 Supervisor vs Belief Updater

| 维度 | Supervisor | Belief Updater |
|------|-----------|----------------|
| 写 Belief | 否 | 是 |
| 监控 Belief | 可 | 否 |

---

## 七、监督的边界与开销

### 7.1 开销分析

| 策略 | 频率 | 开销 |
|------|------|------|
| **passive** | 持续 background | < 1% |
| **active** | 关键节点 | ~5% |
| **invasive** | 每 Operation | ~15% |

### 7.2 何时用哪个

- **passive**:高频低风险任务(bash 命令、读文件)
- **active**:标准任务(代码生成、文档)
- **invasive**:高风险(部署、删除、生产操作)

### 7.3 配置示例

```python
# 标准代码生成 Agent
code_gen_supervisor = Supervisor(
    config=SupervisorConfig(
        monitoring_strategy='active',
        checks=[InvariantCheck(['I-8']), CostCheck(), ProgressCheck()],
        check_interval_seconds=30,
        on_violation=ViolationResponse(action='warn', notify_user=False),
    ),
)

# 部署 Agent(高风险)
deploy_supervisor = Supervisor(
    config=SupervisorConfig(
        monitoring_strategy='invasive',
        checks=[
            InvariantCheck(['I-8', 'I-12']),
            CostCheck(critical_threshold=0.95),
            ProgressCheck(t_stale_seconds=1800),
            QualityCheck(min_quality_score=0.85),
            SafetyCheck(policies=['no_prod_write']),
        ],
        check_interval_seconds=5,
        on_violation=ViolationResponse(
            action='pause_and_warn',
            escalate_after_violations=2,
            escalate_to=['user'],
        ),
    ),
)
```

---

## 八、不变量 I-9 / I-10 与 Supervisor

- **I-9 Task Liveness**:由 ProgressCheck 强制
- **I-10 Deadlock-free**:由 InvariantCheck 检测
- Supervisor 是 I-9 / I-10 的实施机制

---

## 九、案例研究

### 9.1 案例:代码生成 Agent

```python
code_generator = Actor(
    profile=code_gen_profile,
    supervisor=Supervisor(
        config=SupervisorConfig(
            monitoring_strategy='active',
            checks=[
                InvariantCheck(['I-8', 'I-12']),
                CostCheck(),
                QualityCheck(min_quality_score=0.8),
            ],
            on_violation=ViolationResponse(action='replan'),
        ),
    ),
)

# 执行中
# - 代码生成质量低 → QualityCheck 触发 → Replan
# - 成本超 80% → CostCheck 警告
# - 需求不一致 → InvariantCheck 触发
```

### 9.2 案例:生产部署 Agent

```python
deploy_agent = Actor(
    profile=deploy_profile,
    supervisor=Supervisor(
        config=SupervisorConfig(
            monitoring_strategy='invasive',
            checks=[
                InvariantCheck(['I-8']),
                SafetyCheck(policies=['no_prod_write']),
                CostCheck(),
                ProgressCheck(),
            ],
            on_violation=ViolationResponse(
                action='pause_and_warn',
                escalate_after_violations=1,    # 一次违规就升级
                escalate_to=['user'],
            ),
        ),
    ),
)

# 部署前:检查所有变更
# 部署中:每步 supervised
# 部署后:验证 + 报告
# 任何 critical 违规 → 立即暂停 + 询问用户
```

---

## 十、反思

**反思 1**:Supervisor 自身可能错
- Supervisor LLM 也可能错
- v7 用 Senior Supervisor 监督
- 最终:User 是最高监督

**反思 2**:Supervisor 与可解释性
- Supervisor 检查结果应可解释
- v7 要求 violation 有 file:line 证据

**反思 3**:成本
- Supervisor 增加成本(LLM 调用)
- v7 允许按任务配置

**反思 4**:与 Reward Model 集成
- Supervisor 可以从 RM 学习
- v7 P2

---

> **下一篇**:[36_CONSENSUS.md](./36_CONSENSUS.md) — 多 Agent 共识(Paxos/Raft 改造)