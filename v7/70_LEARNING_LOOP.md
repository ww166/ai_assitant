# 70 · 学习闭环 v7(Learning Loop)

> v7 学习闭环 = 4 类学习信号 + Curator + 形式化证据 + Supervisor 验证(扩展 v5/v6)。

---

## 一、4 类学习信号(继承 v5/v6)

| 信号 | 触发 | 提取 |
|------|------|------|
| **Skill** | 成功方法 | 自动提取 |
| **Reflection** | 异常 | 元认知循环 |
| **Belief** | 新事实 | Bayesian 更新 |
| **Strategy** | 反馈 | 策略调整 |

### 1.1 v7 增强

每类信号都增加:
- **形式化证据**(file:line)
- **Supervisor 验证**
- **反理性化检查**
- **Effectiveness 追踪**

---

## 二、Skill 信号

### 2.1 Skill 提取

```python
class SkillExtractor:
    """v7 Skill 提取器。"""
    
    async def extract_from_success(
        self,
        episode: Episode,
        agent: AgentId,
    ) -> Skill | None:
        """从成功 episode 提取 skill。"""
        
        # 1. 检查是否值得提取
        if not self._is_repeatable(episode):
            return None
        
        # 2. LLM 提取方法
        prompt = SKILL_EXTRACTION_PROMPT.format(
            episode=episode.summary,
            actions=episode.actions,
        )
        
        skill_data = await llm.generate(prompt, schema=SkillExtractionSchema)
        
        # 3. 校验
        if not self._validate_skill(skill_data):
            return None
        
        # 4. 反理性化检查
        if await self._is_rationalization(skill_data, episode):
            return None
        
        # 5. 创建 Skill
        skill = Skill(
            id=SkillId(ulid()),
            name=skill_data.name,
            description=skill_data.description,
            trigger=skill_data.trigger,
            action=skill_data.action,
            examples=skill_data.examples,
            source=SkillSource(
                kind='agent_extracted',
                agent_id=agent,
                episode_id=episode.id,
                confidence=skill_data.confidence,
            ),
            lifecycle=SkillLifecycle.EXPERIMENTAL,
            evidence=skill_data.evidence,
        )
        
        return skill
    
    def _is_repeatable(self, episode: Episode) -> bool:
        """检查 episode 是否可重复(适合提取 skill)。"""
        
        # 必须成功
        if not episode.success:
            return False
        
        # 至少 3 个 action(避免 trivial)
        if episode.observations_count < 3:
            return False
        
        # 不应是偶然成功
        if episode.cost_usd > episode.budget_usd * 0.9:
            return False  # 接近预算,可能是侥幸
        
        return True
```

### 2.2 Skill 生命周期

```
EXPERIMENTAL → 验证 N 次 → STABLE
     ↓                              ↓
  失败 → DEPRECATED              长期不用 → DEPRECATED
```

### 2.3 Skill 库

```python
class SkillLibrary:
    """v7 Skill Library,集成 Curator(借 Hermes)。"""
    
    def __init__(self):
        self.skills: dict[SkillId, Skill] = {}
        self.usage_stats: dict[SkillId, UsageStats] = {}
        self.provenance_index: dict[Literal['user', 'agent'], set[SkillId]] = {
            'user': set(),
            'agent': set(),
        }
    
    async def add(self, skill: Skill) -> None:
        # user-authored → immutable
        if skill.source.kind == 'user':
            skill.pinned = True
        
        self.skills[skill.id] = skill
        self.provenance_index[skill.source.provenance].add(skill.id)
    
    async def curator_review(self) -> list[CuratorAction]:
        """Curator 定期审核(借 Hermes)。"""
        
        actions = []
        
        for skill in self.skills.values():
            stats = self.usage_stats.get(skill.id)
            
            if not stats:
                continue
            
            # 长期未用 → archive
            if stats.days_since_use > 90 and stats.total_uses < 5:
                actions.append(CuratorAction(
                    skill_id=skill.id,
                    action='archive',
                    reason='unused',
                ))
            
            # 失败率高 → deprecate
            if stats.uses > 10 and stats.failure_rate > 0.5:
                actions.append(CuratorAction(
                    skill_id=skill.id,
                    action='deprecate',
                    reason='high_failure_rate',
                ))
            
            # 高使用率 + 高成功 → promote to stable
            if stats.uses > 50 and stats.failure_rate < 0.1 and skill.lifecycle == SkillLifecycle.EXPERIMENTAL:
                actions.append(CuratorAction(
                    skill_id=skill.id,
                    action='promote',
                    reason='high_success',
                ))
        
        return actions
```

### 2.4 v7 Skill 不变量

```python
# Skill 必须满足
def validate_skill(skill: Skill) -> bool:
    """v7 Skill 必须有效。"""
    
    # 1. 必须有 name + description + trigger + action
    if not (skill.name and skill.description and skill.trigger and skill.action):
        return False
    
    # 2. 必须有 evidence(若由 agent 创建)
    if skill.source.kind == 'agent_extracted' and not skill.evidence:
        return False
    
    # 3. 必须有 example
    if not skill.examples:
        return False
    
    return True
```

---

## 三、Reflection 信号

详见 [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md)。

v7 形式化反思:
- 4 类元认知信号(Flavell)
- 必须有 file:line 证据
- 反理性化保护
- Supervisor 验证

---

## 四、Belief 信号

详见 [40_MEMORY_ARCHITECTURE.md §3](./40_MEMORY_ARCHITECTURE.md) + [42_BELIEF_STORE.md](./42_BELIEF_STORE.md)。

v7 Bayesian 更新:
- 先验 × 似然 = 后验
- 触发 I-12 propagation
- Supervisor 监督

---

## 五、Strategy 信号

### 5.1 策略调整

```python
@dataclass
class Strategy:
    """v7 策略。"""
    
    id: StrategyId
    name: str
    
    # 适用范围
    applicable_contexts: list[ContextMatch]
    
    # 决策规则
    decision_rules: list[DecisionRule]
    
    # 优先级
    priority: float
    
    # 效果追踪
    effectiveness: EffectivenessTracker
    
    # 元数据
    version: int
    created_at: datetime
    last_modified: datetime

@dataclass
class DecisionRule:
    """决策规则。"""
    
    condition: str                                  # 表达式
    action: str                                     # 触发动作
    confidence: float
    learned_from: list[EpisodeId]                   # 学习的来源
```

### 5.2 策略学习

```python
class StrategyLearner:
    """v7 策略学习器。"""
    
    async def learn_from_feedback(
        self,
        feedback: Feedback,
        current_strategy: Strategy,
    ) -> StrategyUpdate:
        """从反馈学习。"""
        
        # 1. 分析反馈
        analysis = await self._analyze_feedback(feedback, current_strategy)
        
        # 2. 提议更新
        proposed_rules = await self._propose_rule_updates(analysis)
        
        # 3. Supervisor 验证
        verification = await supervisor.verify_strategy_update(proposed_rules)
        
        if not verification.approved:
            return StrategyUpdate(status='rejected', reason=verification.reason)
        
        # 4. 应用更新
        new_strategy = current_strategy.copy(update={
            'decision_rules': proposed_rules,
            'version': current_strategy.version + 1,
        })
        
        return StrategyUpdate(status='applied', new_strategy=new_strategy)
```

---

## 六、Curator(继承 Hermes)

### 6.1 Curator 职责

- 定期审视 Skill Library
- 归档 / 弃用 / 提升 Skill
- 不修改 user-authored Skill
- 备份 + rollback

### 6.2 v7 Curator 增强

```python
class V7Curator:
    """v7 Curator,扩展 Hermes。"""
    
    async def review_cycle(self) -> CuratorReport:
        """定期审核周期。"""
        
        actions = []
        
        # 1. Skill Library
        actions.extend(await self.skill_curator())
        
        # 2. Reflection Library
        actions.extend(await self.reflection_curator())
        
        # 3. Belief Store
        actions.extend(await self.belief_curator())
        
        # 4. Strategy Library
        actions.extend(await self.strategy_curator())
        
        return CuratorReport(actions=actions, timestamp=utcnow())
```

### 6.3 Sidecar Telemetry(借 Hermes)

```python
# 每次 skill 使用,记录
await sidecar_telemetry.record({
    'skill_id': skill.id,
    'agent_id': agent.id,
    'success': result.success,
    'duration_seconds': result.duration,
    'context': context.summary,
})
```

---

## 七、Learning Effectiveness 追踪

```python
class LearningEffectivenessTracker:
    """v7 学习效果追踪。"""
    
    async def track(
        self,
        signal_type: Literal['skill', 'reflection', 'belief', 'strategy'],
        signal_id: str,
        before_metrics: Metrics,
        after_metrics: Metrics,
    ) -> EffectivenessRecord:
        """追踪学习效果。"""
        
        # 计算改善
        delta = {
            metric: after_metrics[metric] - before_metrics[metric]
            for metric in before_metrics
        }
        
        return EffectivenessRecord(
            signal_type=signal_type,
            signal_id=signal_id,
            before=before_metrics,
            after=after_metrics,
            delta=delta,
            helpful=any(d > 0 for d in delta.values()),
            timestamp=utcnow(),
        )
```

### 7.1 Learning Curve 度量

```
Learning Curve = (Cost_1st - Cost_10th) / Cost_1st
```

- v7 目标:重复任务第 10 次耗时 -40%

---

## 八、Meta-Learning(学习如何学习)

### 8.1 学习策略优化

```python
class MetaLearner:
    """v7 元学习器。"""
    
    async def optimize_learning_strategy(self) -> MetaStrategy:
        """优化学习策略本身。"""
        
        # 1. 收集学习效果数据
        effectiveness = await self.collect_effectiveness_data()
        
        # 2. 分析哪种学习信号最有效
        signal_effectiveness = {}
        for record in effectiveness:
            signal_effectiveness.setdefault(record.signal_type, []).append(record.delta)
        
        # 3. 选择最优学习策略
        best_signals = sorted(
            signal_effectiveness,
            key=lambda s: avg_effectiveness(signal_effectiveness[s]),
            reverse=True,
        )
        
        # 4. 调整未来学习的优先级
        return MetaStrategy(
            prioritize_signals=best_signals[:2],
            deprioritize_signals=best_signals[-1:],
        )
```

详见 [74_META_LEARNING.md](./74_META_LEARNING.md)。

---

## 九、Learning Budget

```python
@dataclass
class LearningBudget:
    """v7 学习预算(防止失控)。"""
    
    # 学习占总成本上限
    max_learning_cost_ratio: float = 0.05            # 5%
    
    # Curator 频率
    curator_review_interval_hours: int = 24
    
    # Skill 库大小上限
    max_skill_count: int = 1000
    
    # Reflection 库大小上限
    max_reflection_count: int = 5000
```

---

## 十、与 v7 不变量集成

| 不变量 | 与学习的关系 |
|--------|------------|
| I-2 每步 Observation | 学习数据来源 |
| I-3 可重放 | 学习可追溯 |
| I-6 OTel | 学习追踪 |
| I-8 需求一致 | 学习不破坏约束 |
| I-12 约束传播 | 学习触发 propagation |

---

## 十一、案例研究

### 11.1 案例:代码生成 Skill 学习

```
Task: "Implement user authentication"
Success rate: 0.7 → 0.85 (after Skill extraction)

Skill learned:
  name: "input-validation-with-tests"
  trigger: "when implementing user input handlers"
  action: "1. Add input validation 2. Write validation tests 3. Check edge cases"
  examples: [episode_001, episode_002]
  
Effectiveness tracking:
  Before: avg_cost=10, avg_duration=30min, success_rate=0.7
  After: avg_cost=8, avg_duration=24min, success_rate=0.85
  
Learning Curve: -25% cost, -20% duration, +15% success
```

### 11.2 案例:Reflection 学习

```
Task: "Deploy to production"
Failure: "Forgot to backup database"

Reflection:
  what_happened: "Deployment failed due to missing backup"
  expected: "Should have backed up before deploy"
  discrepancy: "Skipped backup step"
  root_cause: "Plan didn't include backup step"
  lesson: "Always backup before deploy"
  generalization: "All production deploys need backup"
  
Skill extracted:
  name: "production-deploy-backup"
  trigger: "before any production deployment"
  action: "1. Create backup 2. Verify backup 3. Then deploy"
  
Curator:
  - Use count: 15 in next 30 days
  - Success rate: 100%
  - Promotion: EXPERIMENTAL → STABLE
```

---

## 十二、反思

**反思 1**:学习真实性
- LLM 学到的可能不通用
- v7 用 effectiveness tracking 验证

**反思 2**:Skill 爆炸
- 长期积累可能数千 Skill
- Curator 治理

**反思 3**:Reflection 噪音
- 无效 reflection 拖累系统
- v7 用反理性化 + 证据要求

**反思 4**:Meta-learning 风险
- 学习策略本身可能错
- v7 用 A/B 测试

---

> **下一篇**:[72_BELIEF_UPDATING.md](./72_BELIEF_UPDATING.md) — Bayesian 更新细节