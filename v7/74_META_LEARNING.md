# 74 · Meta-Learning v7

> v7 元学习:学习"如何学习",优化学习策略本身。

---

## 一、Meta-Learning 概览

### 1.1 定义

Meta-Learning = 学习如何学习。

- L0:任务执行
- L1:从任务结果学习(Skill / Reflection / Belief)
- L2:学习 L1 的策略(Meta-Learning)

### 1.2 v7 三层学习

```
L0: 执行任务
    ↓ 结果
L1: 学习 → Skill / Reflection / Belief
    ↓ 模式
L2: 元学习 → 学习策略优化
```

---

## 二、Meta-Strategy

### 2.1 定义

```python
class MetaStrategy(BaseModel):
    """v7 Meta-Strategy(学习策略)。"""
    
    id: MetaStrategyId
    
    # 学习的优先级
    prioritize_signals: list[Literal['skill', 'reflection', 'belief', 'strategy']]
    deprioritize_signals: list[Literal['skill', 'reflection', 'belief', 'strategy']]
    
    # 阈值
    skill_extraction_threshold: float = 0.7         # 提取 skill 的最低成功率
    reflection_trigger_threshold: float = 0.5      # 触发反思的失败阈值
    belief_update_min_likelihood: float = 0.3      # 最小 likelihood ratio
    
    # Curator 频率
    curator_interval_hours: int = 24
    
    # 学习预算
    max_skill_count: int = 1000
    max_reflection_count: int = 5000
    max_learning_cost_ratio: float = 0.05           # 学习占总成本
    
    # A/B 测试配置
    ab_test_traffic_split: tuple[float, float] = (0.5, 0.5)
    
    # 元数据
    version: int
    created_at: datetime
    last_optimized: datetime | None
```

### 2.2 优化目标

```python
class MetaOptimizationObjective(BaseModel):
    """v7 元学习优化目标。"""
    
    # 优化什么
    target_metric: Literal[
        'task_success_rate',                       # 任务成功率
        'learning_speed',                          # 学习速度(重复任务第 N 次耗时)
        'cost_efficiency',                          # 成本效率
        'user_satisfaction',                        # 用户满意度
    ]
    
    # 权重
    weights: dict[str, float] = {
        'task_success_rate': 0.4,
        'learning_speed': 0.3,
        'cost_efficiency': 0.2,
        'user_satisfaction': 0.1,
    }
    
    # 约束
    constraints: dict[str, float] = {
        'max_cost_increase': 0.1,                   # 优化不能增加 10% 成本
        'min_quality': 0.95,                        # 质量不能降低
    }
```

---

## 三、Meta-Learning 算法

### 3.1 效果追踪

```python
class MetaLearningTracker:
    """v7 元学习追踪器。"""
    
    async def collect_data(self) -> list[LearningEpisode]:
        """收集学习 episode 数据。"""
        
        episodes = []
        
        # 1. Skill 使用记录
        skill_uses = await self.skill_stats.all()
        for use in skill_uses:
            episodes.append(LearningEpisode(
                signal_type='skill',
                signal_id=use.skill_id,
                timestamp=use.timestamp,
                before_metrics=use.before_metrics,
                after_metrics=use.after_metrics,
                helpful=use.was_helpful,
            ))
        
        # 2. Reflection 触发记录
        reflections = await self.reflection_store.all()
        for r in reflections:
            episodes.append(LearningEpisode(
                signal_type='reflection',
                signal_id=r.id,
                timestamp=r.created_at,
                before_metrics=r.before_metrics,
                after_metrics=r.after_metrics,
                helpful=r.helpful,
            ))
        
        # 3. Belief 更新记录
        beliefs = await self.belief_store.recent_updates()
        for b in beliefs:
            episodes.append(LearningEpisode(
                signal_type='belief',
                signal_id=b.belief_id,
                timestamp=b.timestamp,
                before_metrics=b.before,
                after_metrics=b.after,
                helpful=b.improved_outcome,
            ))
        
        return episodes
```

### 3.2 优化算法

```python
class MetaLearningOptimizer:
    """v7 元学习优化器。"""
    
    async def optimize(
        self,
        current_strategy: MetaStrategy,
        objective: MetaOptimizationObjective,
    ) -> MetaStrategy:
        """优化 meta-strategy。"""
        
        # 1. 收集数据
        episodes = await self.tracker.collect_data()
        
        # 2. 分析每个 signal 的 effectiveness
        effectiveness = {}
        for signal_type in ['skill', 'reflection', 'belief', 'strategy']:
            signal_episodes = [e for e in episodes if e.signal_type == signal_type]
            helpful_rate = sum(1 for e in signal_episodes if e.helpful) / max(len(signal_episodes), 1)
            
            effectiveness[signal_type] = {
                'helpful_rate': helpful_rate,
                'count': len(signal_episodes),
                'avg_improvement': np.mean([
                    e.after_metrics.get('task_success_rate', 0.5) -
                    e.before_metrics.get('task_success_rate', 0.5)
                    for e in signal_episodes
                ]) if signal_episodes else 0,
            }
        
        # 3. 按 effectiveness 排序
        ranked = sorted(effectiveness.items(), key=lambda x: x[1]['helpful_rate'], reverse=True)
        
        # 4. 应用 top signals
        new_strategy = current_strategy.copy(update={
            'prioritize_signals': [s[0] for s in ranked[:2]],
            'deprioritize_signals': [s[0] for s in ranked[-1:]],
            'last_optimized': utcnow(),
            'version': current_strategy.version + 1,
        })
        
        # 5. 验证不违反约束
        if not self._validate_constraints(new_strategy):
            raise MetaOptimizationFailed(...)
        
        return new_strategy
```

---

## 四、Meta-Strategy A/B 测试

```python
class MetaStrategyABTester:
    """v7 Meta-Strategy A/B 测试。"""
    
    async def run_test(
        self,
        strategy_a: MetaStrategy,
        strategy_b: MetaStrategy,
        duration_days: int = 7,
        min_sample_size: int = 1000,
    ) -> ABTestResult:
        """A/B 测试两种 meta-strategy。"""
        
        # 1. 分配流量
        # 2. 收集结果
        # 3. 统计显著性检验
        # 4. 决策
        ...
```

---

## 五、Learning Curve 度量

### 5.1 学习曲线定义

```
Performance
     ↑
     │                       ●  ← 拐点(开始涌现)
     │                    ●
     │                 ●
     │              ●
     │           ●
     │        ●
     │     ●
     │  ●
     └──────────────────→ Repetitions / Time
```

### 5.2 度量

```python
class LearningCurve:
    """v7 学习曲线。"""
    
    async def measure(
        self,
        task_signature: str,                          # 任务标识
    ) -> CurveMetrics:
        """度量学习曲线。"""
        
        # 1. 收集该任务的所有历史完成记录
        history = await self.task_history.get_by_signature(task_signature)
        
        if len(history) < 3:
            return CurveMetrics(insufficient_data=True)
        
        # 2. 计算每次的耗时 / 成功率
        repetitions = []
        for h in history:
            repetitions.append(RepetitionMetric(
                attempt=h.attempt_count,
                success=h.success,
                duration=h.duration,
                cost=h.cost,
            ))
        
        # 3. 拟合曲线
        curve = self._fit_curve(repetitions)
        
        # 4. 检测拐点
        inflection = self._detect_inflection(curve)
        
        # 5. 计算改善率
        first = repetitions[0]
        tenth = repetitions[9] if len(repetitions) > 9 else repetitions[-1]
        
        improvement = {
            'duration_reduction': (first.duration - tenth.duration) / first.duration,
            'cost_reduction': (first.cost - tenth.cost) / first.cost,
            'success_rate_increase': (
                sum(1 for r in repetitions[-10:] if r.success) / 10
                - sum(1 for r in repetitions[:10] if r.success) / 10
            ),
        }
        
        return CurveMetrics(
            curve=curve,
            inflection_point=inflection,
            improvement=improvement,
            reached_plateau=curve.is_plateau(),
        )
```

---

## 六、Meta-Reflection

```python
class MetaReflection(BaseModel):
    """v7 Meta-Reflection(对学习本身的反思)。"""
    
    id: MetaReflectionId
    
    # 反思对象
    subject: Literal['skill_extraction', 'reflection_quality', 'belief_accuracy', 'curator_effectiveness']
    
    # 内容
    what_happened: str
    why_it_happened: str
    what_was_learned: str
    recommendation: str
    
    # 元数据
    timestamp: datetime
    period: tuple[datetime, datetime]                # 反思的时期
    
    # 证据
    evidence: list[FileLineEvidence]
```

### 6.1 自动 Meta-Reflection

```python
class AutoMetaReflection:
    """v7 自动 Meta-Reflection。"""
    
    async def weekly_reflection(self) -> list[MetaReflection]:
        """每周自动反思。"""
        
        reflections = []
        
        # 1. Skill 提取质量
        skill_reflection = await self._reflect_on_skill_extraction()
        reflections.append(skill_reflection)
        
        # 2. Reflection 自身质量
        reflection_reflection = await self._reflect_on_reflection()
        reflections.append(reflection_reflection)
        
        # 3. Belief 准确性
        belief_reflection = await self._reflect_on_belief()
        reflections.append(belief_reflection)
        
        # 4. Curator 效果
        curator_reflection = await self._reflect_on_curator()
        reflections.append(curator_reflection)
        
        return reflections
```

---

## 七、案例研究

### 7.1 案例:优化 Skill 提取策略

```python
# 数据:一个月内 100 个 skill 提取事件
# 发现: 60% 的 extracted skill 从未使用(失败率高 / 不实用)

# Meta-analysis
episodes = await meta_tracker.collect_data()

# 发现: 提取阈值过低
# - 阈值 0.7 → 30% 使用率
# - 阈值 0.9 → 70% 使用率

# 优化
new_strategy = MetaStrategy(
    skill_extraction_threshold=0.9,                 # 从 0.7 提升到 0.9
)

# 部署 + A/B 测试
# 一个月后: skill 使用率从 30% → 75%
```

### 7.2 案例:学习拐点检测

```
任务: 实现用户认证
重复 1-10 次耗时:
1: 30 min
2: 28 min
3: 25 min
4: 22 min
5: 18 min
6: 15 min  ← 拐点!开始涌现
7: 12 min
8: 10 min
9: 9 min
10: 8 min

改善率: (30 - 8) / 30 = 73%
达到 plateau: 接近
```

---

## 八、与其他组件集成

| 组件 | 集成 |
|------|------|
| Learning Loop | 元学习优化 L1 |
| Skill Evolution | 元学习调整 Skill 提取 |
| Curator | 元学习调整治理 |

---

## 九、反思

**反思 1**:Meta-learning 开销
- 计算量大
- v7 用 weekly 而非 daily

**反思 2**:Meta-strategy 漂移
- 频繁优化导致不稳定
- v7 用 A/B 测试

**反思 3**:评估准确性
- Meta-effectiveness 难测量
- v7 用足够样本(>100)

**反思 4**:与人类学习对齐
- 人类也有 meta-learning
- v7 借鉴 ACT-R

---

> **下一篇**:[81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) — Safety Engineering