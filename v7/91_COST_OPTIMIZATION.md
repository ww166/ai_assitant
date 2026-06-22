# 91 · Cost Optimization v7

> v7 成本优化 = Cache + Model Routing + Budget + Cost Tracking。

---

## 一、成本组成

### 1.1 LLM 成本结构

```python
class CostBreakdown(BaseModel):
    """v7 成本分解。"""
    
    # LLM 成本(主要)
    llm_input_tokens: int
    llm_output_tokens: int
    llm_input_cost_usd: float
    llm_output_cost_usd: float
    
    # Tool 成本
    tool_calls: int
    tool_cost_usd: float
    
    # Infrastructure
    compute_cost_usd: float
    storage_cost_usd: float
    network_cost_usd: float
    
    # 总计
    total_cost_usd: float
```

### 1.2 v7 价格参考(2026 年初)

| Model | Input ($/1M tokens) | Output ($/1M tokens) |
|-------|---------------------|----------------------|
| Claude Opus 4 | $15 | $75 |
| Claude Sonnet 4.6 | $3 | $15 |
| Claude Haiku 4.5 | $0.80 | $4 |
| GPT-4o | $5 | $15 |
| GPT-4o-mini | $0.15 | $0.60 |

---

## 二、Cache 优化(核心)

### 2.1 I-4 Cache Sacred 实施

详见 [41_CONTEXT_ENGINEERING.md](./41_CONTEXT_ENGINEERING.md)。

### 2.2 Cache Hit Rate 目标

| 任务类型 | 目标 cache hit rate |
|---------|-------------------|
| 代码生成 | ≥ 90% |
| Debug | ≥ 85% |
| 分析 | ≥ 80% |
| 通用 | ≥ 90% |

### 2.3 Cache 优化策略

```python
class CacheOptimizer:
    """v7 Cache 优化器。"""
    
    async def optimize_session(self, session: Session) -> OptimizationResult:
        """优化 session 的 cache 使用。"""
        
        # 1. 分析当前 hit rate
        metrics = await session.metrics()
        
        # 2. 识别 miss 模式
        miss_patterns = await self._analyze_miss_patterns(session)
        
        # 3. 应用优化
        for pattern in miss_patterns:
            if pattern.kind == 'dynamic_in_system_prompt':
                # 把动态部分移到 user message
                await self._move_to_user_message(session, pattern)
            
            elif pattern.kind == 'unstable_examples':
                # 稳定 examples
                await self._stabilize_examples(session, pattern)
            
            elif pattern.kind == 'changing_toolset':
                # 减少 toolset 切换
                await self._stabilize_toolset(session, pattern)
        
        return OptimizationResult(
            before_hit_rate=metrics.cache_hit_rate,
            applied_optimizations=len(miss_patterns),
        )
```

---

## 三、Model Routing

### 3.1 智能路由

```python
class ModelRouter:
    """v7 Model Router(智能选择 model)。"""
    
    async def select_model(
        self,
        task: Task,
        context: dict,
    ) -> ModelSelection:
        """根据 task 选最合适的 model。"""
        
        # 1. 复杂度评估
        complexity = await self._estimate_complexity(task)
        
        # 2. 任务类型
        task_type = self._classify_task(task)
        
        # 3. 选 model
        if complexity == 'low' or task_type in ('simple_qa', 'translation'):
            return ModelSelection(
                model='anthropic/claude-haiku-4-5',
                reasoning='low complexity, use cheap model',
            )
        
        elif complexity == 'medium':
            # 看 cost vs quality
            if context.get('cost_sensitive', False):
                return ModelSelection(
                    model='anthropic/claude-haiku-4-5',
                    reasoning='medium complexity but cost sensitive',
                )
            else:
                return ModelSelection(
                    model='anthropic/claude-sonnet-4-6',
                    reasoning='medium complexity, default sonnet',
                )
        
        else:  # high
            return ModelSelection(
                model='anthropic/claude-opus-4',
                reasoning='high complexity, use opus',
            )
    
    async def _estimate_complexity(self, task: Task) -> str:
        """评估任务复杂度。"""
        
        # 用 LLM 评估
        prompt = COMPLEXITY_PROMPT.format(
            task=task.description,
            criteria=task.success_criteria,
        )
        
        response = await llm.generate(prompt, schema=ComplexitySchema)
        
        return response.level                      # 'low' / 'medium' / 'high'
```

### 3.2 成本预测

```python
class CostPredictor:
    """v7 成本预测器。"""
    
    async def predict(
        self,
        plan: Plan,
        model: str,
    ) -> CostPrediction:
        """预测 plan 的成本。"""
        
        # 1. 估算 token 数
        input_tokens = await self._estimate_input_tokens(plan)
        output_tokens = await self._estimate_output_tokens(plan)
        
        # 2. 计算成本
        input_cost = (input_tokens / 1_000_000) * self.pricing[model]['input']
        output_cost = (output_tokens / 1_000_000) * self.pricing[model]['output']
        
        # 3. Cache 折扣
        cache_savings = await self._estimate_cache_savings(plan)
        
        return CostPrediction(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost_usd=input_cost,
            output_cost_usd=output_cost,
            total_cost_usd=input_cost + output_cost - cache_savings,
        )
```

---

## 四、Budget 强制

### 4.1 三层 Budget

```python
class BudgetEnforcer:
    """v7 Budget 强制器。"""
    
    BUDGET_HIERARCHY = ['session', 'goal', 'task', 'operation']
    
    async def check_and_enforce(
        self,
        cost: float,
        context: ExecutionContext,
    ) -> BudgetCheck:
        """检查并强制 budget。"""
        
        # 1. Session budget
        if context.session.cost_so_far + cost > context.session.budget_usd:
            return BudgetCheck.deny(
                reason='session_budget_exhausted',
                details={
                    'session_budget': context.session.budget_usd,
                    'session_used': context.session.cost_so_far,
                },
            )
        
        # 2. Goal budget
        if context.goal.cost_budget_usd:
            if context.goal.cost_so_far + cost > context.goal.cost_budget_usd:
                return BudgetCheck.deny(reason='goal_budget_exhausted')
        
        # 3. Task budget
        if context.task.cost_budget_usd:
            if context.task.cost_so_far + cost > context.task.cost_budget_usd:
                return BudgetCheck.deny(reason='task_budget_exhausted')
        
        return BudgetCheck.allow()
```

### 4.2 Budget 超限响应

```python
class BudgetExceededHandler:
    """v7 Budget 超限处理。"""
    
    async def handle(
        self,
        level: str,                                 # session / goal / task
        exceeded: BudgetCheck,
    ) -> None:
        """处理 budget 超限。"""
        
        if level == 'session':
            # 询问用户是否继续
            await ask_user(
                f'Session budget exceeded. Continue?',
                options=['Stop', 'Continue with warning', 'Increase budget'],
            )
        
        elif level == 'goal':
            # 自动降级到 cheap model
            await switch_to_cheap_model()
            await notify_user('Goal budget near exhaustion, switched to cheap model')
        
        elif level == 'task':
            # 立即停止任务
            raise CostBudgetExhaustedError(
                code='BUDGET_COST_EXHAUSTED',
                details=exceeded.details,
            )
```

---

## 五、成本监控

### 5.1 实时 Dashboard

```python
class CostDashboard:
    """v7 成本 Dashboard。"""
    
    async def render(self) -> DashboardData:
        return DashboardData(
            today=TodayCosts(
                total_usd=await self._total_cost_today(),
                by_model=await self._cost_by_model('today'),
                by_agent=await self._cost_by_agent('today'),
                cache_hit_rate=await self._cache_hit_rate('today'),
            ),
            this_week=WeekCosts(
                total_usd=await self._total_cost_this_week(),
                trend=await self._cost_trend('week'),
                projection=await self._project_eom_cost(),
            ),
            this_month=MonthCosts(
                total_usd=await self._total_cost_this_month(),
                by_category=await self._cost_by_category('month'),
                budget_remaining=await self._budget_remaining(),
            ),
            alerts=await self._budget_alerts(),
        )
```

### 5.2 Cost Anomaly Detection

```python
class CostAnomalyDetector:
    """v7 成本异常检测。"""
    
    async def detect(self) -> list[CostAnomaly]:
        """检测成本异常。"""
        
        anomalies = []
        
        # 1. 突增检测
        recent_cost = await self._cost_last_hour()
        avg_cost = await self._cost_avg('week')
        
        if recent_cost > avg_cost * 3:
            anomalies.append(CostAnomaly(
                kind='spike',
                severity='high',
                details={
                    'recent': recent_cost,
                    'avg': avg_cost,
                    'ratio': recent_cost / avg_cost,
                },
            ))
        
        # 2. 任务成本异常
        for task in await self._recent_tasks():
            if task.cost_usd > task.estimated_cost * 2:
                anomalies.append(CostAnomaly(
                    kind='task_overrun',
                    task_id=task.id,
                    severity='medium',
                ))
        
        return anomalies
```

---

## 六、Cost-Aware 决策

### 6.1 选最便宜的可用 model

```python
class CostAwareModelSelector:
    """v7 成本感知模型选择器。"""
    
    async def select(
        self,
        task: Task,
        constraints: dict,
    ) -> ModelSelection:
        """根据 task + cost 约束选 model。"""
    
        candidates = [
            Model(name='claude-opus-4', cost_per_1m_input=15, quality=0.95),
            Model(name='claude-sonnet-4.6', cost_per_1m_input=3, quality=0.85),
            Model(name='claude-haiku-4.5', cost_per_1m_input=0.8, quality=0.7),
        ]
        
        # 1. 质量门槛
        min_quality = constraints.get('min_quality', 0.7)
        candidates = [c for c in candidates if c.quality >= min_quality]
        
        # 2. 成本优先
        if constraints.get('cost_priority', False):
            return min(candidates, key=lambda c: c.cost_per_1m_input)
        
        # 3. 性价比
        return min(candidates, key=lambda c: c.cost_per_1m_input / c.quality)
```

### 6.2 Batching 优化

```python
class BatchingOptimizer:
    """v7 批处理优化器。"""
    
    async def batch_calls(
        self,
        calls: list[LLMCall],
    ) -> list[LLMResult]:
        """批处理多个 LLM 调用。"""
        
        # 1. 按 model 分组
        by_model = defaultdict(list)
        for call in calls:
            by_model[call.model].append(call)
        
        # 2. 并行处理每组
        results = await asyncio.gather(*[
            self._process_batch(model, model_calls)
            for model, model_calls in by_model.items()
        ])
        
        # 3. 平铺结果
        return [r for batch in results for r in batch]
```

---

## 七、Cost Reports

### 7.1 报告生成

```python
class CostReportGenerator:
    """v7 成本报告生成器。"""
    
    async def weekly_report(self) -> WeeklyCostReport:
        """周报告。"""
        
        week_data = await self._collect_week_data()
        
        return WeeklyCostReport(
            period='week',
            total_usd=week_data.total,
            
            # By category
            by_model=week_data.by_model,
            by_agent=week_data.by_agent,
            by_task_type=week_data.by_task_type,
            
            # Trends
            daily_costs=week_data.daily_costs,
            trend=week_data.trend,                       # 'increasing' / 'stable' / 'decreasing'
            
            # Insights
            top_expensive_tasks=week_data.top_expensive,
            cache_savings=week_data.cache_savings,
            
            # Recommendations
            recommendations=await self._generate_recommendations(week_data),
        )
```

### 7.2 用户可见报告

```python
async def send_user_report(report: CostReport, channel: Channel) -> None:
    """给用户的成本报告。"""
    
    message = f"""
    📊 本周 v7 成本报告
    
    总成本: ${report.total_usd:.2f}
    Cache 节省: ${report.cache_savings:.2f}
    Cache hit rate: {report.cache_hit_rate:.1%}
    
    主要支出:
    {format_top_expensive(report.top_expensive)}
    
    优化建议:
    {format_recommendations(report.recommendations)}
    """
    
    await channel.send(message)
```

---

## 八、案例研究

### 8.1 案例:Cache 优化效果

```
Before optimization:
- Cache hit rate: 65%
- Avg cost/task: $0.50
- Monthly cost: $15,000

After optimization:
- Cache hit rate: 92%
- Avg cost/task: $0.18
- Monthly cost: $5,400

节省: 64% ($9,600/month)
```

### 8.2 案例:Model Routing

```python
# 100 个任务分析
task_types = ['simple_qa', 'translation', 'code_gen', 'analysis', 'debug']

# 自动 routing
for task in tasks:
    model = await model_router.select(task)
    
    # simple_qa → Haiku ($0.10)
    # translation → Haiku ($0.15)
    # code_gen → Sonnet ($0.50)
    # analysis → Sonnet ($0.40)
    # debug → Opus ($1.50)

# 总成本:从固定 Opus $150 → 智能 $45(节省 70%)
```

---

## 九、与其他组件集成

| 组件 | 集成 |
|------|------|
| Observability | cost metric |
| Reliability | cost-aware degradation |
| Learning Loop | cost as metric |

---

## 十、反思

**反思 1**:Cost vs Quality 权衡
- 极端省钱 = 质量低
- v7 用 min_quality 约束

**反思 2**:Cache 失效成本
- 频繁 cache miss 更贵
- v7 监控 + 自动优化

**反思 3**:Model routing 复杂度
- 多种 model 管理难
- v7 用 LiteLLM 统一接口

**反思 4**:预测准确性
- 预测不准确 = 实际超预算
- v7 用 budget alert 提前

---

> **下一篇**:[92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) — Human Channels