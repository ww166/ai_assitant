# 80 · 质量保障(Quality Assurance)

> v7 QA 体系 = 5 级校验 + Observable Contracts + Behavior Tests + Cost-aware 评估。

---

## 一、QA 框架

### 1.1 5 层质量

```
L5: User Satisfaction(用户满意度)
L4: Business Outcome(业务结果)
L3: Task Success(任务完成)
L2: Behavior(行为契约)
L1: Code/Test(代码/测试)
L0: Type/Syntax(类型/语法)
```

### 1.2 v7 QA 原则

- **可观察**(Observable):每个阶段可测
- **可比较**(Comparable):用 metrics 对比
- **可改进**(Improvable):反馈驱动改进
- **可追溯**(Traceable):问题可回溯

---

## 二、5 级评估架构

### 2.1 Level 0: Type/Syntax

```python
async def l0_type_syntax_check(artifact: Artifact) -> QualityResult:
    """Level 0:类型/语法检查。"""
    
    if artifact.type == 'python':
        # 编译检查
        try:
            compile(artifact.content, artifact.path, 'exec')
        except SyntaxError as e:
            return QualityResult.fail(f'syntax error: {e}')
    
    elif artifact.type == 'typescript':
        # tsc check
        ...
    
    elif artifact.type == 'json':
        try:
            json.loads(artifact.content)
        except json.JSONDecodeError as e:
            return QualityResult.fail(f'json error: {e}')
    
    return QualityResult.ok()
```

### 2.2 Level 1: Code/Test

```python
async def l1_code_test_check(artifact: Artifact) -> QualityResult:
    """Level 1:代码质量 + 测试。"""
    
    results = []
    
    # 1. Linter
    if artifact.type == 'python':
        pylint_result = await run_pylint(artifact)
        results.append(('pylint', pylint_result))
    
    # 2. 单元测试
    if artifact.tests:
        test_result = await run_tests(artifact.tests)
        results.append(('tests', test_result))
    
    # 3. 覆盖率
    coverage_result = await run_coverage(artifact)
    results.append(('coverage', coverage_result))
    
    # 综合
    return aggregate_results(results)
```

### 2.3 Level 2: Behavior Contracts

```python
class BehaviorContract(BaseModel):
    """v7 Behavior Contract(借 Flue F-ENG-2)。"""
    
    id: ContractId
    name: str
    
    # 输入/输出
    preconditions: list[FormalSpec]
    postconditions: list[FormalSpec]
    
    # 不变量
    invariants: list[FormalSpec]
    
    # 性能
    performance: PerformanceSpec | None

async def l2_behavior_check(
    artifact: Artifact,
    contracts: list[BehaviorContract],
) -> QualityResult:
    """Level 2:行为契约验证。"""
    
    failures = []
    
    for contract in contracts:
        # 验证 preconditions
        for pre in contract.preconditions:
            if not eval_formal(pre, artifact.context):
                failures.append(f'precondition failed: {pre}')
        
        # 执行 → 验证 postconditions
        result = await execute_artifact(artifact)
        for post in contract.postconditions:
            if not eval_formal(post, result):
                failures.append(f'postcondition failed: {post}')
        
        # 验证 invariants
        for inv in contract.invariants:
            if not eval_formal(inv, result):
                failures.append(f'invariant violated: {inv}')
    
    return QualityResult.ok() if not failures else QualityResult.fail(failures)
```

### 2.4 Level 3: Task Success

```python
async def l3_task_success_check(task: Task) -> QualityResult:
    """Level 3:任务成功度。"""
    
    # 1. Success criteria
    criteria_results = []
    for criterion in task.success_criteria:
        result = await evaluate_criterion(criterion, task.result)
        criteria_results.append(result)
    
    # 2. Cost budget
    cost_ok = task.actual_cost_usd <= task.cost_budget_usd
    
    # 3. Time budget
    time_ok = task.actual_duration <= task.deadline
    
    return QualityResult(
        success=all(r.passed for r in criteria_results) and cost_ok and time_ok,
        criteria_results=criteria_results,
        cost_violation=not cost_ok,
        time_violation=not time_ok,
    )
```

### 2.5 Level 4: Business Outcome

```python
async def l4_business_outcome_check(task: Task) -> QualityResult:
    """Level 4:业务结果(真实世界影响)。"""
    
    # 1. KPI 达成
    kpi_results = await evaluate_kpis(task)
    
    # 2. 用户反馈(若有)
    user_feedback = await collect_user_feedback(task)
    
    return QualityResult(
        kpi_results=kpi_results,
        user_feedback=user_feedback,
    )
```

### 2.6 Level 5: User Satisfaction

```python
async def l5_user_satisfaction_check(task: Task) -> QualityResult:
    """Level 5:用户满意度。"""
    
    # 1. NPS / CSAT
    # 2. 长期使用
    # 3. 推荐率
    ...
```

---

## 三、Observable Contracts(借 Flue F-ENG-2)

### 3.1 设计

```python
class ObservableContract(BaseModel):
    """v7 可观察契约。"""
    
    id: ContractId
    
    # 描述
    name: str
    description: str
    
    # 观察接口(测试可见)
    observe_methods: list[ObserveMethod]
    
    # 行为
    behavior: BehaviorSpec
    
    # 不变量
    invariants: list[Invariant]
    
    # 性能
    performance: PerformanceSpec | None

class ObserveMethod(BaseModel):
    """观察方法。"""
    
    name: str
    signature: str
    returns: str
    
    # 用途
    purpose: str
```

### 3.2 测试设计

```python
def test_behavior_contract(contract: ObservableContract, fixture: Any) -> None:
    """测试必须通过 observable methods 验证 behavior。"""
    
    # 1. 通过观察方法验证 behavior
    for behavior in contract.behavior:
        result = getattr(fixture, behavior.observe_method)()
        assert result == behavior.expected
    
    # 2. 验证 invariants
    for invariant in contract.invariants:
        for method in invariant.observe_methods:
            result = getattr(fixture, method)()
            assert invariant.check(result)
```

**禁止**:测试快照(snapshot testing)→ 用 behavior contract 替代。

---

## 四、Behavior Contract Tests vs Snapshot Tests

### 4.1 反模式:Snapshot Tests

```python
# ❌ 反模式:快照测试
def test_output_with_snapshot(snapshot):
    result = generate_report()
    snapshot.assert_match(result)        # 快照对比,实现细节强耦合
```

### 4.2 推荐:Behavior Tests

```python
# ✅ 推荐:行为契约
def test_report_has_required_fields():
    report = generate_report()
    
    # 通过观察方法
    assert report.has_field('total_revenue')
    assert report.get_field('total_revenue') > 0
    
    # Behavior invariants
    assert report.total_revenue == sum(report.line_items)
    assert report.tax_rate in [0.0, 0.05, 0.1]
```

---

## 五、Cost-aware 评估(借 Hermes)

### 5.1 Cost Metrics

```python
class CostTracker:
    """v7 成本追踪。"""
    
    def __init__(self):
        self.metrics = {
            'total_cost_usd': 0.0,
            'total_tokens_in': 0,
            'total_tokens_out': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'duration_seconds': 0.0,
            'llm_calls': 0,
        }
    
    def record_turn(self, turn: Turn) -> None:
        self.metrics['total_cost_usd'] += turn.cost_usd
        self.metrics['total_tokens_in'] += turn.usage.tokens_in
        self.metrics['total_tokens_out'] += turn.usage.tokens_out
        self.metrics['llm_calls'] += 1
        if turn.cache_hit:
            self.metrics['cache_hits'] += 1
        else:
            self.metrics['cache_misses'] += 1
    
    def report(self) -> CostReport:
        return CostReport(
            total_cost_usd=self.metrics['total_cost_usd'],
            cost_per_success=self.metrics['total_cost_usd'] / max(1, self.success_count),
            cache_hit_rate=self.metrics['cache_hits'] / max(1, self.metrics['cache_hits'] + self.metrics['cache_misses']),
            avg_cost_per_llm_call=self.metrics['total_cost_usd'] / max(1, self.metrics['llm_calls']),
        )
```

---

## 六、Emergence Curve(涌现曲线)

### 6.1 定义

任务完成质量随时间/重复的变化:

```
Quality
   ↑
   │            ●  ← 拐点(开始涌现)
   │         ●
   │      ●
   │   ●
   │ ●
   └─────────────────→ Time / Repetitions
```

### 6.2 度量

```python
class EmergenceCurve:
    """v7 涌现曲线。"""
    
    def __init__(self):
        self.data_points: list[tuple[int, float]] = []  # (repetition, quality)
    
    def record(self, repetition: int, quality: float) -> None:
        self.data_points.append((repetition, quality))
    
    def detect_emergence(self) -> EmergenceStatus:
        """检测涌现是否发生。"""
        
        if len(self.data_points) < 5:
            return EmergenceStatus.INSUFFICIENT_DATA
        
        # 计算斜率变化
        recent = self.data_points[-5:]
        slope_changes = []
        for i in range(1, len(recent)):
            slope = (recent[i][1] - recent[i-1][1]) / (recent[i][0] - recent[i-1][0])
            slope_changes.append(slope)
        
        # 涌现:近期斜率 > 早期斜率
        early_slope = np.mean(slope_changes[:2])
        late_slope = np.mean(slope_changes[-2:])
        
        if late_slope > early_slope * 2 and late_slope > 0.1:
            return EmergenceStatus.EMERGING
        
        return EmergenceStatus.STABLE
```

### 6.3 涌现里程碑(继承 v6)

| 时间 | 期望质量 |
|------|---------|
| Week 1-2 | baseline LLM 能力 |
| Week 4 | 涌现曲线开始(基本学习) |
| Week 8 | 拐点(Skill Library 成熟) |
| Week 12 | 接近成熟(跨任务迁移) |

---

## 七、A/B 测试(继承 v6)

### 7.1 A/B 框架

```python
class ABTest:
    """v7 A/B 测试。"""
    
    def __init__(
        self,
        name: str,
        variants: dict[str, Any],
        success_metric: str,
        min_sample_size: int = 100,
    ):
        self.name = name
        self.variants = variants
        self.success_metric = success_metric
        self.min_sample_size = min_sample_size
    
    async def run(
        self,
        n_users: int,
        duration_days: int,
    ) -> ABTestResult:
        """运行 A/B 测试。"""
        
        # 1. 分配流量
        # 2. 收集结果
        # 3. 统计显著性检验
        # 4. 决策
        ...
```

---

## 八、Meta-Failure Detection(继承 v6)

```python
class MetaFailureDetector:
    """v7 元失败检测器。"""
    
    async def detect(
        self,
        task: Task,
        result: TaskResult,
    ) -> list[FailureIndicator]:
        """检测元失败模式。"""
        
        indicators = []
        
        # 1. 反复失败(> 3 次)
        if task.retry_count > 3:
            indicators.append('excessive_retry')
        
        # 2. 输出异常(空、超长、超短)
        if not result.output:
            indicators.append('empty_output')
        elif len(str(result.output)) > 50000:
            indicators.append('excessive_output')
        
        # 3. 时间异常
        if result.duration_seconds > task.estimated_duration * 5:
            indicators.append('time_overrun')
        
        # 4. Cost 异常
        if result.cost_usd > task.cost_budget_usd * 1.5:
            indicators.append('cost_overrun')
        
        # 5. Confidence 低
        if result.confidence < 0.5:
            indicators.append('low_confidence')
        
        # 6. Supervisor 多次干预
        if result.supervisor_intervention_count > 5:
            indicators.append('excessive_supervision')
        
        return indicators
```

---

## 九、QA 报告

```python
class QAReport(BaseModel):
    """v7 QA 报告。"""
    
    task_id: TaskId
    
    # 5 级结果
    l0_result: QualityResult
    l1_result: QualityResult
    l2_result: QualityResult
    l3_result: QualityResult
    l4_result: QualityResult | None
    l5_result: QualityResult | None
    
    # 综合
    overall_passed: bool
    
    # 度量
    cost_usd: float
    duration_seconds: float
    cache_hit_rate: float
    
    # 问题
    issues: list[Issue]
    
    # 改进建议
    recommendations: list[str]
    
    # 时间
    timestamp: datetime
```

---

## 十、与其他不变量集成

| 不变量 | QA 关系 |
|--------|--------|
| I-7 结构化错误 | QA 失败用 V7Error |
| I-3 可重放 | QA 历史可回放 |
| I-6 OTel | QA 指标追踪 |
| I-8 需求一致 | QA 验证一致性 |

---

## 十一、案例研究

### 11.1 案例:代码生成 QA

```
任务: 生成 user authentication module
5 级 QA:
L0: Python 语法 OK ✓
L1: Pylint 9/10, Tests 95% coverage, Mypy OK ✓
L2: Behavior contract 满足: 
    - login() 正确返回 token ✓
    - register() 创建 user 并 hash password ✓
    - logout() 清除 session ✓
L3: Success criteria 全过,cost < budget ✓
L4: KPI 达成(API response < 200ms) ✓
L5: User feedback 4.5/5 ✓

Overall: PASSED
```

### 11.2 案例:失败诊断

```
任务: 生成 payment processing
L1: Tests 失败(2/10)
L2: Behavior 不满足 PCI-DSS compliance
L3: Cost 超 50%

Issue 分析:
- LLM 幻觉(虚构 PCI-DSS 标准)
- 测试覆盖不足
- 复杂度超出预算

Recommendations:
- 使用更具体的约束
- 添加 security 检查
- 启用 fallback model
```

---

## 十二、反思

**反思 1**:5 级是否足够
- 可能需更细粒度
- v7 允许自定义级别

**反思 2**:QA 开销
- 5 级可能慢
- v7 用并行 + cache

**反思 3**:User Satisfaction 难测
- 需长期跟踪
- v7 用 proxy metrics(NPS 等)

**反思 4**:涌现可量化吗
- 难以完全量化
- v7 用 Emergence Curve + 关键任务

---

> **下一篇**:[81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) — Safety Engineering