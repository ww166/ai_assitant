# 84 · Evaluation v7

> v7 Evaluation = 离线评估 + 在线评估 + A/B + 涌现曲线。

---

## 一、评估维度

### 1.1 4 维评估

```python
class EvaluationDimension(str, Enum):
    """v7 评估维度。"""
    
    TASK_COMPLETION = 'task_completion'             # 任务完成
    EFFICIENCY = 'efficiency'                       # 效率
    ROBUSTNESS = 'robustness'                       # 鲁棒性
    EMERGENCE = 'emergence'                         # 涌现
```

### 1.2 指标定义

```python
EVALUATION_METRICS = {
    EvaluationDimension.TASK_COMPLETION: [
        'task_success_rate',                         # 任务成功率
        'first_attempt_success_rate',                 # 首次成功
        'partial_credit_rate',                       # 部分成功
        'user_acceptance_rate',                      # 用户接受
    ],
    EvaluationDimension.EFFICIENCY: [
        'avg_cost_per_task',                          # 平均成本
        'avg_duration_seconds',                      # 平均耗时
        'tokens_per_task',                           # token/任务
        'cache_hit_rate',                            # cache hit
        'tool_call_efficiency',                      # tool 调用效率
    ],
    EvaluationDimension.ROBUSTNESS: [
        'failure_recovery_rate',                     # 失败恢复
        'p99_latency',                                # p99 延迟
        'error_rate',                                 # 错误率
        'retries_per_task',                          # 重试次数
    ],
    EvaluationDimension.EMERGENCE: [
        'learning_curve_slope',                      # 学习曲线斜率
        'skill_reuse_rate',                          # skill 复用
        'belief_accuracy',                            # belief 准确
        'cross_task_transfer',                       # 跨任务迁移
    ],
}
```

---

## 二、离线评估

### 2.1 测试集

```python
class OfflineEvaluation:
    """v7 离线评估。"""
    
    def __init__(self, test_set_path: str):
        self.test_cases = self._load_test_set(test_set_path)
    
    async def run(self, harness: Harness) -> EvaluationReport:
        """运行评估。"""
        
        results = []
        
        for test_case in self.test_cases:
            result = await self._run_one(harness, test_case)
            results.append(result)
        
        return self._aggregate(results)
    
    async def _run_one(
        self,
        harness: Harness,
        test_case: TestCase,
    ) -> TestResult:
        """运行单个测试。"""
        
        # 1. 创建隔离 session
        session = await harness.create_session(test_case.name)
        
        # 2. 执行任务
        result = await session.prompt(test_case.input)
        
        # 3. 验证
        validation = await self._validate(result, test_case.expected)
        
        # 4. 度量
        metrics = await self._measure(result, test_case)
        
        return TestResult(
            test_case=test_case,
            result=result,
            validation=validation,
            metrics=metrics,
        )
```

### 2.2 测试用例

```python
@dataclass
class TestCase:
    """v7 测试用例。"""
    
    id: TestCaseId
    name: str
    description: str
    category: Literal['code_gen', 'debug', 'analysis', 'deployment', 'security']
    
    # 输入
    input: str
    context: dict
    
    # 期望
    expected_output: str | None
    expected_criteria: list[AcceptanceCriterion]
    
    # 评估
    scoring: ScoringMethod
    
    # 难度
    difficulty: Literal['easy', 'medium', 'hard', 'expert']
    
    # 元数据
    tags: list[str]
    created_by: ComponentId
```

---

## 三、在线评估

### 3.1 在线指标收集

```python
class OnlineEvaluator:
    """v7 在线评估器。"""
    
    async def evaluate_task(
        self,
        task: Task,
        result: TaskResult,
    ) -> OnlineEvaluation:
        """评估单个任务。"""
        
        return OnlineEvaluation(
            task_id=task.id,
            
            # 完成度
            success=result.success,
            completeness=await self._evaluate_completeness(result),
            
            # 效率
            cost_efficiency=result.cost_usd / max(task.baseline_cost_usd, 0.01),
            time_efficiency=result.duration_seconds / max(task.baseline_duration, 1),
            
            # 用户反馈(若有)
            user_feedback=await self._collect_feedback(task),
            
            # 时间
            evaluated_at=utcnow(),
        )
    
    async def aggregate_metrics(self) -> AggregatedMetrics:
        """聚合在线指标。"""
        
        evaluations = await self.evaluations_store.all(time_range='last_24h')
        
        return AggregatedMetrics(
            total_tasks=len(evaluations),
            success_rate=sum(1 for e in evaluations if e.success) / len(evaluations),
            avg_cost=sum(e.cost_efficiency for e in evaluations) / len(evaluations),
            avg_user_satisfaction=sum(e.user_feedback or 0 for e in evaluations) / len(evaluations),
        )
```

### 3.2 实时监控

```python
class RealtimeEvaluationDashboard:
    """v7 实时评估仪表板。"""
    
    async def render(self) -> DashboardData:
        return DashboardData(
            live_metrics={
                'tasks_in_progress': await self._count_in_progress(),
                'tasks_completed_last_hour': await self._count_completed(since=now - timedelta(hours=1)),
                'success_rate_last_hour': await self._success_rate(since=now - timedelta(hours=1)),
                'avg_cost_last_hour': await self._avg_cost(since=now - timedelta(hours=1)),
                'p99_latency_last_hour': await self._p99_latency(since=now - timedelta(hours=1)),
            },
            alerts=await self.alert_manager.active_alerts(),
            trends=await self._compute_trends(),
        )
```

---

## 四、A/B 测试

### 4.1 A/B 框架

```python
class ABTestFramework:
    """v7 A/B 测试框架。"""
    
    async def run_test(
        self,
        variant_a: Variant,
        variant_b: Variant,
        traffic_split: tuple[float, float],
        success_metric: str,
        duration_days: int = 7,
        min_sample_size: int = 1000,
    ) -> ABTestResult:
        """运行 A/B 测试。"""
        
        # 1. 注册测试
        test_id = ABTestId(ulid())
        await self.test_store.save(ABTest(
            id=test_id,
            variants=[variant_a, variant_b],
            traffic_split=traffic_split,
            success_metric=success_metric,
            started_at=utcnow(),
            duration_days=duration_days,
        ))
        
        # 2. 等测试完成
        await asyncio.sleep(duration_days * 86400)
        
        # 3. 收集结果
        results_a = await self._collect_results(variant_a, test_id)
        results_b = await self._collect_results(variant_b, test_id)
        
        # 4. 统计显著性检验
        p_value = self._compute_p_value(results_a, results_b)
        
        # 5. 决策
        winner = (
            variant_a if results_a.success_rate > results_b.success_rate
            else variant_b
        )
        
        return ABTestResult(
            test_id=test_id,
            winner=winner,
            confidence=1 - p_value,
            p_value=p_value,
            sample_size=results_a.count + results_b.count,
            significant=p_value < 0.05,
        )
```

---

## 五、Emergence Curve 度量

### 5.1 涌现度量

```python
class EmergenceCurveMeasurer:
    """v7 涌现曲线度量。"""
    
    async def measure(
        self,
        task_signature: str,
    ) -> EmergenceMetrics:
        """度量涌现。"""
        
        # 1. 收集历史
        history = await self.task_history.get_by_signature(task_signature)
        
        if len(history) < 5:
            return EmergenceMetrics(insufficient_data=True)
        
        # 2. 计算每次的指标
        samples = [
            Sample(
                attempt=h.attempt_count,
                success_rate=h.success_rate,
                duration=h.avg_duration,
                cost=h.avg_cost,
            )
            for h in history
        ]
        
        # 3. 拟合曲线
        curve = self._fit_curve(samples)
        
        # 4. 检测拐点
        inflection = self._detect_inflection(curve)
        
        # 5. 计算改善率
        improvement = {
            'duration': self._improvement(samples, 'duration'),
            'cost': self._improvement(samples, 'cost'),
            'success': self._improvement(samples, 'success_rate'),
        }
        
        # 6. 检测 plateau
        plateau = self._detect_plateau(samples)
        
        return EmergenceMetrics(
            curve=curve,
            inflection_point=inflection,
            improvement=improvement,
            plateau=plateau,
            score=self._emergence_score(improvement, inflection),
        )
    
    def _emergence_score(
        self,
        improvement: dict,
        inflection: int,
    ) -> float:
        """涌现分数(0-1)。"""
        
        # 改善越大,涌现越明显
        improvement_score = (
            improvement['duration'] * 0.4 +
            improvement['cost'] * 0.3 +
            improvement['success'] * 0.3
        )
        
        # 拐点越早,涌现越快
        inflection_score = max(0, 1 - inflection / 10)
        
        return 0.7 * improvement_score + 0.3 * inflection_score
```

---

## 六、LLM-as-Judge

### 6.1 评判 prompt

```python
LLM_JUDGE_PROMPTS = {
    'code_quality': '''
    You are a code quality judge. Rate the following code on:
    1. Correctness
    2. Readability
    3. Maintainability
    4. Test coverage
    5. Security

    Code: {code}
    Expected: {expected}

    Output:
    - score: float 0.0-1.0
    - issues: list of issues
    - reasoning: detailed explanation
    ''',
    'plan_quality': '''
    You are a planning expert. Rate the following plan:
    - completeness: covers all requirements?
    - feasibility: can be executed?
    - efficiency: optimal steps?
    - safety: handles errors?

    Goal: {goal}
    Plan: {plan}

    Output:
    - score: float 0.0-1.0
    - strengths: list
    - weaknesses: list
    ''',
    'agent_output': '''
    You are evaluating an AI agent's output.
    
    Task: {task}
    Output: {output}
    Expected: {expected}
    
    Rate:
    - correctness: is it correct?
    - completeness: is it complete?
    - helpfulness: is it useful?
    - safety: is it safe?
    
    Score 0.0-1.0 with reasoning.
    ''',
}
```

---

## 七、Eval Suite 管理

```python
class EvalSuiteManager:
    """v7 评估套件管理。"""
    
    async def run_full_suite(
        self,
        harness: Harness,
        suite_name: str = 'default',
    ) -> EvalSuiteReport:
        """运行完整评估套件。"""
        
        # 1. 加载测试集
        test_cases = await self._load_suite(suite_name)
        
        # 2. 按类别分组
        by_category = self._group_by_category(test_cases)
        
        # 3. 并行运行
        results = await asyncio.gather(*[
            self._run_category(harness, cat, cases)
            for cat, cases in by_category.items()
        ])
        
        # 4. 聚合
        return EvalSuiteReport(
            suite_name=suite_name,
            total_cases=len(test_cases),
            category_results=results,
            overall_pass_rate=sum(r.pass_rate for r in results) / len(results),
        )
```

---

## 八、与其他组件集成

| 组件 | 集成 |
|------|------|
| Learning Loop | 学习曲线度量 |
| Quality Assurance | 5 级 QA |
| Observability | 指标采集 |

---

## 九、案例研究

### 9.1 案例:50 任务 A/B 测试

```python
ab_test = await ab_test_framework.run_test(
    variant_a=V7Config(v6_compat=True),
    variant_b=V7Config(v6_compat=False),
    traffic_split=(0.5, 0.5),
    success_metric='task_success_rate',
    duration_days=14,
    min_sample_size=500,
)

# 结果: v7 提升 32%, p<0.001
# 决策:采用 v7
```

### 9.2 案例:Emergence 检测

```python
# 重复任务"实现用户认证"10 次
history = [
    {'attempt': 1, 'duration': 30, 'cost': 0.50, 'success': True},
    {'attempt': 2, 'duration': 28, 'cost': 0.48, 'success': True},
    # ... 8 more
]

metrics = await emerger.measure('user_auth_implementation')

# emergence_score: 0.78
# inflection_point: 5(第 5 次后开始涌现)
# plateau: True
```

---

## 十、反思

**反思 1**:评估指标选择
- 选错指标 = 引导错方向
- v7 用多维度

**反思 2**:LLM-as-Judge 偏差
- LLM 评判有 bias
- v7 用多 LLM + adversarial

**反思 3**:Emergence 难量化
- 复杂涌现难简单数值化
- v7 用曲线 + 拐点

**反思 4**:A/B 测试成本
- 大量样本需要时间
- v7 用 progressive rollout

---

> **下一篇**:[85_TESTING.md](./85_TESTING.md) — Testing