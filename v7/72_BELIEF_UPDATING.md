# 72 · Belief Updating 详细 v7

> v7 Belief 更新算法详解:Bayesian + Kalman + Decay + Conflict Resolution。

---

## 一、Bayesian 更新深入

### 1.1 Odds Form

```python
def bayesian_update_odds(
    prior_confidence: float,
    likelihood_ratio: float,
) -> float:
    """v7 Odds-form Bayesian 更新。
    
    后验 odds = 先验 odds × 似然比
    """
    
    prior_odds = prior_confidence / max(1 - prior_confidence, 1e-10)
    posterior_odds = prior_odds * likelihood_ratio
    posterior = posterior_odds / (1 + posterior_odds)
    
    return clamp(posterior, 0.001, 0.999)


def evidence_combination(
    beliefs_with_likelihoods: list[tuple[Belief, float]],
) -> float:
    """组合多个独立 evidence。
    
    Posterior ∝ ∏ Likelihoods × Prior
    """
    
    log_posterior = 0.0
    
    for belief, likelihood in beliefs_with_likelihoods:
        log_likelihood = math.log(max(likelihood, 1e-10))
        log_posterior += log_likelihood
    
    # 归一化
    return 1 / (1 + math.exp(-log_posterior))
```

### 1.2 Jeffrey's 更新(信念不确定时)

```python
def jeffrey_update(
    prior: dict[str, float],                       # 信念的概率分布
    likelihood: dict[str, float],                 # 新观测的似然
) -> dict[str, float]:
    """v7 Jeffrey's 更新(适用于不确定性先验)。
    
    当 prior 本身是分布(而非单值)时使用。
    """
    
    posterior = {}
    
    for state, prior_prob in prior.items():
        if state in likelihood:
            posterior[state] = prior_prob * likelihood[state]
        else:
            posterior[state] = 0.0
    
    # 归一化
    total = sum(posterior.values())
    
    if total > 0:
        posterior = {k: v / total for k, v in posterior.items()}
    else:
        posterior = prior.copy()
    
    return posterior
```

---

## 二、Kalman 滤波应用

### 2.1 思想

贝叶斯更新适用于离散 evidence。但有些情况下:
- Belief 是连续变量(如"温度 23°C")
- Evidence 有测量噪声
- 需要平滑处理

v7 用简化 Kalman 滤波:

### 2.2 实现

```python
class BeliefKalmanFilter:
    """v7 Belief Kalman 滤波器。"""
    
    def __init__(
        self,
        initial_confidence: float,
        initial_covariance: float,
        process_noise: float = 0.01,
        measurement_noise: float = 0.05,
    ):
        self.x = initial_confidence                  # 状态(confidence)
        self.P = initial_covariance                   # 不确定性
        self.Q = process_noise                        # 过程噪声
        self.R = measurement_noise                    # 测量噪声
    
    def predict(self) -> None:
        """预测步骤。"""
        
        # x⁻ = x(t-1)
        # P⁻ = P(t-1) + Q
        self.P += self.Q
    
    def update(self, measurement: float) -> float:
        """更新步骤(measurement 是新 observation 的 confidence 估计)。"""
        
        # Kalman gain
        K = self.P / (self.P + self.R)
        
        # 状态更新
        innovation = measurement - self.x
        self.x += K * innovation
        
        # 不确定性更新
        self.P = (1 - K) * self.P
        
        return self.x
```

### 2.3 用法

```python
# 初始化
kf = BeliefKalmanFilter(
    initial_confidence=0.5,
    initial_covariance=0.1,
)

# Observation 1: 用户说"用 Python"
kf.predict()
belief1 = kf.update(measurement=0.9)               # user 说 Python → high confidence
# confidence 上升,不确定性下降

# Observation 2: 用户说"Python 慢"
kf.predict()
belief2 = kf.update(measurement=0.3)               # user 说 Python 慢 → low confidence
# confidence 下降
```

---

## 三、衰减模型

### 3.1 指数衰减

```python
def exponential_decay(
    initial_confidence: float,
    elapsed_seconds: float,
    half_life_seconds: float,
) -> float:
    """v7 指数衰减。
    
    confidence(t) = initial × (0.5)^(t / half_life)
    """
    
    return initial_confidence * (0.5 ** (elapsed_seconds / half_life_seconds))


# 默认 half_life = 30 天
DEFAULT_HALF_LIFE = 30 * 86400


def decay_step(
    belief: Belief,
    now: datetime,
    half_life_seconds: float = DEFAULT_HALF_LIFE,
) -> Belief:
    """v7 单步衰减。"""
    
    if belief.pinned:
        return belief                               # 用户保护
    
    elapsed = (now - belief.last_confirmed_at).total_seconds()
    new_confidence = exponential_decay(
        belief.confidence, elapsed, half_life_seconds,
    )
    
    return belief.copy(update={
        'confidence': new_confidence,
        'last_evaluated_at': now,
    })
```

### 3.2 不同 Belief 不同衰减率

```python
class DecayProfile(str, Enum):
    """v7 衰减率配置。"""
    
    FAST = 'fast'                                   # 1 天 half-life
    NORMAL = 'normal'                                # 30 天
    SLOW = 'slow'                                    # 1 年
    NEVER = 'never'                                  # 不衰减

DECAY_PROFILES = {
    DecayProfile.FAST: 86400,
    DecayProfile.NORMAL: 30 * 86400,
    DecayProfile.SLOW: 365 * 86400,
    DecayProfile.NEVER: float('inf'),
}

def get_decay_rate(belief: Belief) -> float:
    """v7 根据 belief 类型获取衰减率。"""
    
    # 用户偏好 → 慢衰减
    if belief.provenance == 'user':
        return DECAY_PROFILES[DecayProfile.SLOW]
    
    # 临时观察 → 快衰减
    if belief.source.kind == 'observed' and not belief.pinned:
        return DECAY_PROFILES[DecayProfile.FAST]
    
    # Agent 推断 → 正常
    return DECAY_PROFILES[DecayProfile.NORMAL]
```

---

## 四、冲突检测与解决

### 4.1 检测

```python
class BeliefConflictDetector:
    """v7 Belief 冲突检测器。"""
    
    async def detect(
        self,
        new_belief: Belief,
        existing: list[Belief],
    ) -> list[BeliefConflict]:
        """检测新 belief 与现有 belief 的冲突。"""
        
        conflicts = []
        
        for other in existing:
            if other.id == new_belief.id:
                continue
            
            # 1. 形式化矛盾
            if new_belief.formal and other.formal:
                if contradicts_formal(new_belief.formal, other.formal):
                    conflicts.append(BeliefConflict(
                        kind='formal_contradiction',
                        belief_a=new_belief,
                        belief_b=other,
                        severity='high',
                    ))
            
            # 2. 自然语言矛盾
            elif await self._llm_contradicts(new_belief, other):
                conflicts.append(BeliefConflict(
                    kind='semantic_contradiction',
                    belief_a=new_belief,
                    belief_b=other,
                    severity='medium',
                ))
        
        return conflicts
    
    async def _llm_contradicts(
        self,
        belief_a: Belief,
        belief_b: Belief,
    ) -> bool:
        """用 LLM 检测矛盾。"""
        
        prompt = f"""
        Determine if these two beliefs contradict each other:
        
        A: {belief_a.claim} (confidence: {belief_a.confidence})
        B: {belief_b.claim} (confidence: {belief_b.confidence})
        
        Answer: contradictions (yes/no) + reasoning
        """
        
        response = await llm.generate(prompt, schema=ContradictionSchema)
        return response.contradicts
```

### 4.2 解决策略

```python
class BeliefConflictResolver:
    """v7 Belief 冲突解决器。"""
    
    async def resolve(
        self,
        conflict: BeliefConflict,
    ) -> ConflictResolution:
        """解决冲突。"""
        
        a, b = conflict.belief_a, conflict.belief_b
        
        # 1. 优先级高的胜
        if a.priority > b.priority:
            return ConflictResolution(
                winner=a,
                loser=b,
                strategy='priority',
            )
        elif b.priority > a.priority:
            return ConflictResolution(
                winner=b,
                loser=a,
                strategy='priority',
            )
        
        # 2. 用户声明 > Agent 推断
        if a.provenance == 'user' and b.provenance != 'user':
            return ConflictResolution(
                winner=a,
                loser=b,
                strategy='provenance',
            )
        
        # 3. Pinned > 非 Pinned
        if a.pinned and not b.pinned:
            return ConflictResolution(
                winner=a,
                loser=b,
                strategy='pinning',
            )
        
        # 4. Confidence 高的胜
        if a.confidence > b.confidence + 0.1:
            return ConflictResolution(
                winner=a,
                loser=b,
                strategy='confidence',
            )
        
        # 5. Evidence 多的胜
        if len(a.evidence_refs) > len(b.evidence_refs) * 1.5:
            return ConflictResolution(
                winner=a,
                loser=b,
                strategy='evidence_count',
            )
        
        # 6. 都较高 → 询问用户
        return ConflictResolution(
            strategy='ask_user',
            options=[a, b],
        )
```

---

## 五、Belief 演化历史

```python
class BeliefEvolutionTracker:
    """v7 Belief 演化追踪。"""
    
    async def record_change(
        self,
        belief: Belief,
        change: BeliefChange,
        new_belief: Belief,
    ) -> BeliefEvolution:
        """记录 belief 变化。"""
        
        return BeliefEvolution(
            belief_id=belief.id,
            timestamp=utcnow(),
            change=change,
            old_confidence=belief.confidence,
            new_confidence=new_belief.confidence,
            confidence_delta=new_belief.confidence - belief.confidence,
            reason=change.reason,
        )
    
    async def history(self, belief_id: BeliefId) -> list[BeliefEvolution]:
        """获取 belief 历史。"""
        return await self.evolution_store.get(belief_id)
```

---

## 六、Belief 治理(Curator)

详见 [70_LEARNING_LOOP.md](./70_LEARNING_LOOP.md)。

```python
class BeliefCurator:
    """v7 Belief 治理。"""
    
    async def review_cycle(self) -> list[CuratorAction]:
        actions = []
        
        for belief in await self.store.all():
            # 1. 衰减到阈值以下 → 归档
            if belief.confidence < 0.1 and not belief.pinned:
                actions.append(CuratorAction(
                    action='archive',
                    target=belief.id,
                    reason='low_confidence',
                ))
            
            # 2. 长期未用 → 归档
            last_used = belief.last_access_at or belief.created_at
            if (utcnow() - last_used) > timedelta(days=90) and not belief.pinned:
                actions.append(CuratorAction(
                    action='archive',
                    target=belief.id,
                    reason='unused',
                ))
            
            # 3. 矛盾未解决 → 标记
            conflicts = await self.conflict_detector.detect(belief, await self.store.all())
            if conflicts and not belief.pinned:
                actions.append(CuratorAction(
                    action='flag_conflict',
                    target=belief.id,
                    conflicts=conflicts,
                ))
        
        return actions
```

---

## 七、Belief + I-12 触发

```python
async def on_belief_change(
    self,
    change: BeliefChange,
) -> list[PropagationEvent]:
    """v7 I-12 触发。"""
    
    # 1. 找依赖此 belief 的 constraints
    dependent = await self.constraint_store.find_dependent(change.belief_id)
    
    # 2. 重评
    propagations = []
    for constraint in dependent:
        new_status = await self.constraint_store.evaluate(constraint.id)
        
        propagations.append(PropagationEvent(
            constraint_id=constraint.id,
            old_status=constraint.last_status,
            new_status=new_status,
            trigger=change,
        ))
    
    return propagations
```

---

## 八、案例研究

### 8.1 案例:用户偏好学习

```python
# 用户多次表达"我喜欢简短回复"
obs1 = Observation(text="please be brief", source='user_stated', confidence=0.95)
obs2 = Observation(text="短一点", source='user_stated', confidence=0.95)
obs3 = Observation(text="concise please", source='user_stated', confidence=0.95)

# Bayesian 更新
belief = Belief(
    claim='User prefers concise responses',
    confidence=0.5,
    source=BeliefSource(kind='inferred', speaker='agent'),
)

# 第一次更新
belief = bayesian_update(belief, obs1, likelihood_ratio=10)  # 0.5 → 0.91
# 第二次
belief = bayesian_update(belief, obs2, likelihood_ratio=8)   # 0.91 → 0.99
# 第三次
belief = bayesian_update(belief, obs3, likelihood_ratio=12)  # 0.99 → 1.0

# 用户声明 → pinned
belief.pinned = True
```

### 8.2 案例:矛盾 + 解决

```python
# 两个矛盾 belief
b1 = Belief(claim='Python is the best for ML', confidence=0.8, source=BeliefSource(kind='user_stated'))
b2 = Belief(claim='Julia is faster than Python', confidence=0.7, source=BeliefSource(kind='external_doc'))

# 检测
conflicts = await conflict_detector.detect(b1, [b2])
# [BeliefConflict(belief_a=b1, belief_b=b2, kind='semantic_contradiction')]

# 解决(用户声明胜)
resolution = await conflict_resolver.resolve(conflicts[0])
# winner=b1, loser=b2

# 标记 b2 为 contradicted
b2.contradicted_by.append(b1.id)
```

---

## 九、反思

**反思 1**:Bayesian 简化
- v7 用简化版(无 full Bayesian network)
- 实际:full Bayesian 复杂,简化更可工程化

**反思 2**:LLM 估计 likelihood ratio
- 不准确
- v7 用 confidence + Supervisor

**反思 3**:Belief 库膨胀
- 长期任务可能有 10K+ belief
- Curator 治理

**反思 4**:跨 session 持久
- 重要 belief 跨 session
- v7 用 Belief Store 持久化

---

> **下一篇**:[73_SKILL_EVOLUTION.md](./73_SKILL_EVOLUTION.md) — Skill Evolution