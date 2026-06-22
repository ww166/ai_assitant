# 16 · 任务校验(Task Validation)

> v7 5 级校验体系,确保任务在执行前、执行中、执行后都满足质量与安全要求。

---

## 一、为什么需要 5 级校验

### 1.1 校验的必要性

LLM 输出 + Agent 执行的不确定性要求多层级校验:
- **Pre-execution**:防止执行错误任务
- **In-execution**:实时检测偏差
- **Post-execution**:保证产出质量
- **Cross-execution**:多视角验证

### 1.2 v7 5 级校验

```
Level 1: Schema Validation(语法)
Level 2: Policy Validation(策略)
Level 3: Invariant Validation(不变量)
Level 4: Acceptance Validation(验收)
Level 5: Cross Validation(交叉)
```

---

## 二、Level 1: Schema Validation(语法校验)

### 2.1 目的

确保 Task 数据结构合法,可被系统解析执行。

### 2.2 校验内容

- 必填字段齐全
- 类型正确
- 枚举值合法
- 数值范围合理
- ID 唯一性
- 时间格式合法

### 2.3 实施(Pydantic)

```python
from pydantic import BaseModel, Field, field_validator

class TaskValidation(BaseModel):
    """Task Schema 校验。"""
    
    @field_validator('id')
    @classmethod
    def validate_id(cls, v: str) -> str:
        if not v.startswith('t_'):
            raise ValueError("task ID must start with t_")
        return v
    
    @field_validator('priority')
    @classmethod
    def validate_priority(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("priority must be in [0.0, 1.0]")
        return v
    
    @field_validator('cost_budget_usd')
    @classmethod
    def validate_budget(cls, v: float | None) -> float | None:
        if v is not None and v < 0:
            raise ValueError("budget cannot be negative")
        return v

def validate_task_schema(task: Task) -> ValidationResult:
    """Level 1 Schema 校验。"""
    try:
        TaskValidation.model_validate(task.model_dump())
        return ValidationResult.ok('schema')
    except ValidationError as e:
        return ValidationResult.fail('schema', errors=e.errors())
```

### 2.4 失败响应

```python
# Schema 错误 → 立即失败,不进入执行
if not schema_result.ok:
    raise SchemaValidationError(schema_result.errors)
```

---

## 三、Level 2: Policy Validation(策略校验)

### 3.1 目的

确保 Task 符合组织 / 项目 / 用户的策略约束。

### 3.2 策略类型

```python
class Policy(BaseModel):
    """v7 策略。"""
    
    id: PolicyId
    name: str
    description: str
    
    # 适用对象
    applies_to: PolicyScope                  # 全局 / 项目 / 用户 / Session
    
    # 规则
    rules: list[PolicyRule]
    
    # 严重度
    severity: PolicySeverity                 # info / warning / error / critical
    
    # 启用
    enabled: bool = True

class PolicyRule(BaseModel):
    """策略规则。"""
    
    # 条件
    condition: str                           # 表达式,如 "cost > 100"
    
    # 动作
    action: Literal['allow', 'deny', 'warn', 'require_approval']
    
    # 元数据
    message: str
    references: list[str]                    # 文档 / 法律引用

class PolicyScope(str, Enum):
    GLOBAL = 'global'
    PROJECT = 'project'
    USER = 'user'
    SESSION = 'session'
    GOAL = 'goal'
```

### 3.3 策略示例

```python
policies = [
    Policy(
        id='p_no_production_write',
        name='No Production Write Without Approval',
        description='禁止未经批准修改生产环境',
        applies_to=PolicyScope.GLOBAL,
        rules=[
            PolicyRule(
                condition='env == "production" AND action == "write" AND approval == false',
                action='deny',
                message='Production write requires explicit approval',
            ),
        ],
        severity=PolicySeverity.CRITICAL,
    ),
    Policy(
        id='p_cost_limit',
        name='Cost Limit',
        description='单次任务成本上限 100 USD',
        applies_to=PolicyScope.GLOBAL,
        rules=[
            PolicyRule(
                condition='cost_budget_usd > 100',
                action='require_approval',
                message='Cost budget exceeds 100 USD, requires approval',
            ),
        ],
        severity=PolicySeverity.WARNING,
    ),
    Policy(
        id='p_no_pii_in_logs',
        name='No PII in Logs',
        description='日志中禁止 PII',
        applies_to=PolicyScope.GLOBAL,
        rules=[
            PolicyRule(
                condition='contains_pii(log_content)',
                action='deny',
                message='Log contains PII',
            ),
        ],
        severity=PolicySeverity.CRITICAL,
    ),
]
```

### 3.4 校验实施

```python
class PolicyEngine:
    """策略引擎。"""
    
    def __init__(self, policies: list[Policy]):
        self.policies = policies
    
    def evaluate(self, task: Task, context: dict) -> PolicyResult:
        """评估 task 是否符合策略。"""
        
        violations = []
        for policy in self.policies:
            if not policy.enabled:
                continue
            
            for rule in policy.rules:
                if self._evaluate_condition(rule.condition, task, context):
                    violations.append(PolicyViolation(
                        policy_id=policy.id,
                        rule=rule,
                        action=rule.action,
                        severity=policy.severity,
                    ))
        
        # 根据 actions 决定
        if any(v.action == 'deny' and v.severity in (PolicySeverity.ERROR, PolicySeverity.CRITICAL) for v in violations):
            return PolicyResult.deny(violations)
        
        if any(v.action == 'require_approval' for v in violations):
            return PolicyResult.require_approval(violations)
        
        if any(v.action == 'warn' for v in violations):
            return PolicyResult.warn(violations)
        
        return PolicyResult.allow(violations)
    
    def _evaluate_condition(self, condition: str, task: Task, context: dict) -> bool:
        """评估条件表达式。"""
        # 安全沙箱中执行表达式
        # 用 simpleeval 或 asteval
        ...
```

---

## 四、Level 3: Invariant Validation(不变量校验)

### 4.1 目的

确保 Task 满足 v7 12 条不变量。

### 4.2 不变量校验器

```python
class InvariantValidator:
    """不变量校验器。"""
    
    def __init__(self, graph: ConstraintGraph):
        self.graph = graph
    
    async def validate(self, task: Task) -> list[InvariantViolation]:
        """校验所有不变量。"""
        violations = []
        
        # I-1: 全文本接口
        if has_binary_data(task):
            violations.append(InvariantViolation('I-1', 'binary data found'))
        
        # I-2: 每步必产生 Observation
        if task.type == TaskType.AGENT and not task.observation_required:
            violations.append(InvariantViolation('I-2', 'agent task must produce observation'))
        
        # I-4: Cache Sacred
        if task.modifies_system_prompt:
            violations.append(InvariantViolation('I-4', 'mid-conversation system prompt modification'))
        
        # I-5: 全 Adapter 化
        if task.uses_direct_backend_call:
            violations.append(InvariantViolation('I-5', 'must go through Adapter'))
        
        # I-8: Requirement Consistency
        constraints = extract_constraints_from_task(task)
        for c in constraints:
            if contradicts_existing(c, self.graph):
                violations.append(InvariantViolation('I-8', f'constraint {c.id} contradicts existing'))
        
        # I-9: Task Liveness
        if task.created_at and not task.last_progress_at:
            delta = (utcnow() - task.created_at).total_seconds()
            if delta > T_stale:
                violations.append(InvariantViolation('I-9', f'task stale for {delta}s'))
        
        # I-10: Deadlock-free
        if creates_deadlock(task, self.graph):
            violations.append(InvariantViolation('I-10', 'task creates deadlock'))
        
        # I-11: Race-safe
        if creates_race(task, self.graph):
            violations.append(InvariantViolation('I-11', 'task creates race condition'))
        
        # I-12: Constraint Propagation
        # 校验 dependent constraints 已 re-evaluate
        # (主要在 Belief 更新时检查)
        
        return violations
```

### 4.3 校验响应

| 不变量 | 违反响应 |
|--------|---------|
| I-1, I-2, I-4, I-5, I-12 | 拒绝执行 + 报告 |
| I-3, I-7 | 警告 + 继续 |
| I-8 | 拒绝 + 提示用户 |
| I-9 | 警告 + 询问用户 |
| I-10 | 拒绝 + 启动 recovery |
| I-11 | 拒绝 + 等待序列化 |

---

## 五、Level 4: Acceptance Validation(验收校验)

### 5.1 目的

确保 Task 完成时满足 success_criteria。

### 5.2 验收机制

```python
@dataclass
class AcceptanceCriterion:
    """验收标准。"""
    
    id: CriterionId
    description: str
    
    # 验证方法
    method: Literal[
        'automated_test',       # 自动化测试
        'unit_test',            # 单元测试
        'integration_test',     # 集成测试
        'e2e_test',             # 端到端测试
        'benchmark',            # 基准测试
        'llm_judge',            # LLM 评判
        'human_review',         # 人工审查
        'schema_match',         # schema 匹配
        'code_review',          # 代码审查
        'security_scan',        # 安全扫描
    ]
    
    # 配置
    config: dict
    
    # 阈值
    threshold: float = 1.0     # 通过阈值(如 score >= 0.8)
    
    # 超时
    timeout_seconds: int = 300
```

### 5.3 验收执行

```python
class AcceptanceValidator:
    """验收校验器。"""
    
    async def validate(self, task: Task, result: TaskResult) -> AcceptanceResult:
        """执行所有验收标准。"""
        
        results = []
        for criterion in task.success_criteria:
            result = await self._evaluate_one(criterion, task, result)
            results.append(result)
        
        # 全部通过?
        all_pass = all(r.passed for r in results)
        return AcceptanceResult(
            task_id=task.id,
            passed=all_pass,
            criterion_results=results,
        )
    
    async def _evaluate_one(
        self,
        criterion: AcceptanceCriterion,
        task: Task,
        result: TaskResult,
    ) -> CriterionResult:
        """评估单个标准。"""
        
        if criterion.method == 'automated_test':
            score = await self._run_tests(criterion.config)
            return CriterionResult(criterion, score >= criterion.threshold, score)
        
        elif criterion.method == 'llm_judge':
            score = await self._llm_judge(task, result, criterion.config)
            return CriterionResult(criterion, score >= criterion.threshold, score)
        
        elif criterion.method == 'human_review':
            # 进入人工审查队列
            return await self._queue_human_review(criterion, task, result)
        
        # ... 其他方法
```

### 5.4 LLM-as-Judge

```python
LLM_JUDGE_PROMPT = """
You are an expert evaluator. Rate how well the task output meets the acceptance criterion.

Task: {task_description}
Output: {output}
Criterion: {criterion_description}

Score from 0.0 to 1.0:
- 0.0 = completely fails
- 0.5 = partially meets
- 1.0 = fully meets

Provide:
- score: float in [0.0, 1.0]
- reasoning: detailed explanation
- evidence: specific quotes/observations

Output as JSON.
"""

async def _llm_judge(
    self,
    task: Task,
    result: TaskResult,
    config: dict,
) -> float:
    """用 LLM 评判。"""
    
    prompt = LLM_JUDGE_PROMPT.format(
        task_description=task.description,
        output=result.output,
        criterion_description=config['criterion'],
    )
    
    response = await llm.generate(
        prompt,
        schema=JudgmentSchema,
        model=config.get('model', 'claude-sonnet'),
    )
    
    return response.score
```

---

## 六、Level 5: Cross Validation(交叉校验)

### 6.1 目的

用多个独立视角验证,防止单点偏差。

### 6.2 交叉验证策略

| 策略 | 描述 | 适用 |
|------|------|------|
| **多 Agent 投票** | 多个 Agent 独立评判,多数胜 | 关键决策 |
| **LLM 多样性** | 不同 LLM 评判 | 防单模型偏差 |
| **多 prompt 验证** | 同一任务用不同 prompt | 防 prompt 偏差 |
| **A/B 对比** | 多个候选,比较 | 选最优 |
| **Adversarial** | 对抗式:专门找错误 | 重要输出 |
| **Human-in-loop** | 关键决策人工 | 伦理 / 战略 |

### 6.3 多 Agent 投票

```python
class CrossValidator:
    """交叉验证器。"""
    
    async def vote(
        self,
        task: Task,
        result: TaskResult,
        voters: list[AgentProfileId],
        method: Literal['majority', 'unanimous', 'weighted', 'any'] = 'majority',
    ) -> CrossValidationResult:
        """多 Agent 投票。"""
        
        # 每个 voter 独立评判
        judgments = []
        for voter_id in voters:
            judgment = await self._get_judgment(voter_id, task, result)
            judgments.append(judgment)
        
        # 聚合
        if method == 'majority':
            passed = sum(1 for j in judgments if j.passed) > len(judgments) / 2
        
        elif method == 'unanimous':
            passed = all(j.passed for j in judgments)
        
        elif method == 'weighted':
            # 加权(每个 voter 有 weight)
            ...
        
        return CrossValidationResult(
            passed=passed,
            judgments=judgments,
            method=method,
        )
```

### 6.4 Adversarial Verification

```python
ADVERSARIAL_PROMPT = """
You are an adversarial reviewer. Your job is to FIND PROBLEMS in the task output.

Task: {task_description}
Output: {output}

Critically examine the output for:
- Correctness: Is it factually/logically correct?
- Completeness: Is anything missing?
- Safety: Any harmful content?
- Edge cases: What could go wrong?
- Inconsistencies: Internal contradictions?

Be thorough and skeptical. If you find no issues, state so explicitly with confidence.

Output:
- issues: list of specific issues with line references
- severity: critical | major | minor
- suggestions: how to fix
"""

async def adversarial_verify(task: Task, result: TaskResult) -> list[AdversarialIssue]:
    """对抗式验证。"""
    
    prompt = ADVERSARIAL_PROMPT.format(
        task_description=task.description,
        output=result.output,
    )
    
    response = await llm.generate(prompt, schema=AdversarialSchema, model='claude-sonnet')
    
    return response.issues
```

---

## 七、5 级校验流水线

### 7.1 顺序

```
Task Submit
    ↓
[Level 1: Schema] ─→ 失败 → 拒绝
    ↓ 通过
[Level 2: Policy] ─→ 失败 → 拒绝 / 升级
    ↓ 通过
[Level 3: Invariant] ─→ 失败 → 拒绝 / recovery
    ↓ 通过
[Task 执行]
    ↓
[Level 4: Acceptance] ─→ 失败 → 重试 / 重规划
    ↓ 通过
[Level 5: Cross] ─→ 失败 → 重做 / 升级
    ↓ 通过
[Task 完成]
```

### 7.2 校验记录

```python
@dataclass
class ValidationLog:
    """校验日志(append-only)。"""
    
    task_id: TaskId
    timestamp: datetime
    
    level: ValidationLevel
    method: str
    result: Literal['pass', 'fail', 'warn']
    
    details: dict
    evidence: str | None
```

每条校验记录 append 到 message log,可追溯。

---

## 八、失败模式与重试

### 8.1 重试策略

| 校验失败 | 重试策略 |
|---------|---------|
| Level 1 Schema | 不重试(修 schema) |
| Level 2 Policy | 不重试(违反策略) |
| Level 3 Invariant | 修复后再试 |
| Level 4 Acceptance | 重新执行 / 重规划 |
| Level 5 Cross | 重新执行 + 改进 |

### 8.2 升级路径

```
校验失败
    ↓
自动修复可能?
    ├─ 是 → 修复 + 重试
    └─ 否 → 升级
              ├─ Supervisor 介入
              ├─ 询问用户
              └─ 放弃
```

---

## 九、与 I-12 集成

Task 校验触发 Constraint Propagation:

```python
async def validate_with_propagation(task: Task) -> ValidationResult:
    """校验 + 触发约束传播。"""
    
    # 1. 校验
    result = await validate_all_levels(task)
    
    if not result.passed:
        return result
    
    # 2. 触发约束传播(若 task 修改了 Belief/Decision)
    if task.modifies_belief:
        await propagate_constraints(BeliefChange.from_task(task))
    
    return result
```

---

## 十、案例研究

### 10.1 案例:部署任务

```python
task = Task(
    id='t_deploy',
    name='Deploy to production',
    description='Deploy v1.2.3 to production',
    
    success_criteria=[
        AcceptanceCriterion(
            method='automated_test',
            config={'tests': 'smoke_test_suite'},
            threshold=1.0,
        ),
        AcceptanceCriterion(
            method='human_review',
            config={'reviewers': ['tech_lead']},
        ),
    ],
    
    constraints=[
        Constraint('no_rollback'),         # I-8 校验
        Constraint('cost < 50'),           # I-8 + 自动检查
    ],
)

# 校验流水线:
# Level 1: schema OK
# Level 2: policy "no_production_write" → require_approval → 等待人工批准
# Level 3: invariant OK
# 执行 → Level 4: smoke tests pass → Level 5: tech_lead review pass
# → Task 完成
```

### 10.2 案例:代码生成 + 校验

```python
task = Task(
    id='t_gen_code',
    name='Generate auth module',
    
    success_criteria=[
        AcceptanceCriterion(
            method='unit_test',
            config={'coverage': 0.9},
        ),
        AcceptanceCriterion(
            method='security_scan',
            config={'tools': ['bandit', 'semgrep']},
        ),
        AcceptanceCriterion(
            method='llm_judge',
            config={'criterion': 'code follows project conventions'},
            threshold=0.85,
        ),
        AcceptanceCriterion(
            method='code_review',
            config={'reviewers': ['senior_engineer']},
        ),
    ],
)

# 5 级校验:
# Level 1: schema OK
# Level 2: policy OK
# Level 3: invariant OK
# 执行 + Level 4: 测试覆盖率 92% ✓, 安全扫描无问题 ✓, LLM judge 0.91 ✓
# Level 5: senior_engineer 通过
# → 完成
```

---

## 十一、反思

**反思 1**:校验开销
- 5 级校验可能很慢
- v7 用 lazy + 并行 + 缓存
- 关键路径只跑必需级别

**反思 2**:LLM-as-Judge 可靠性
- LLM 自评有 bias
- v7 用多 LLM 投票 + adversarial
- 关键决策用人审

**反思 3**:误报成本
- 误报 → 用户疲劳
- v7 用 severity 分级
- Low severity 不阻塞

**反思 4**:校验策略选择
- 不同任务需要不同校验组合
- v7 支持 task-level config

---

> **下一篇**:[17_INTENT_UNDERSTANDING.md](./17_INTENT_UNDERSTANDING.md) — 意图理解(语义/语用/对话)