# 42 · Belief Store 详细

> v7 Belief Store = 完整 Bayesian 实现 + I-12 触发 + Supervisor 验证。

---

## 一、Belief Store 架构

```
┌─────────────────────────────────────────────────────┐
│                Belief Store v7                       │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐  │
│  │ Active Layer │  │ Index Layer  │  │ Audit Log  │  │
│  │ (hot)        │  │ (by type/    │  │ (all       │  │
│  │              │  │  topic/      │  │  updates)  │  │
│  │              │  │  recency)    │  │            │  │
│  └──────────────┘  └──────────────┘  └────────────┘  │
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │ Persistence(SQLite/Postgres)                  │   │
│  └──────────────────────────────────────────────┘   │
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │ Vector Index(semantic search)                │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

---

## 二、Belief Schema(完整)

```python
@dataclass
class Belief:
    """v7 Belief 完整定义。"""
    
    # === 标识 ===
    id: BeliefId                                  # ULID
    type: BeliefType
    
    # === 内容 ===
    claim: str                                     # 事实陈述
    formal: FormalSpec | None                     # 形式化规约(可选)
    
    # === 不确定性 ===
    confidence: float                             # 0.0-1.0
    covariance: float                             # 不确定性
    
    # === 来源 ===
    source: BeliefSource                          # 详见下
    
    # === 证据 ===
    evidence_refs: list[ObservationId]
    evidence_strength: float                      # 平均证据强度
    
    # === 时间 ===
    created_at: datetime
    last_confirmed_at: datetime
    last_evaluated_at: datetime | None
    expires_at: datetime | None
    
    # === 关系 ===
    supersedes: list[BeliefId]
    contradicted_by: list[BeliefId]
    supports: list[BeliefId]                      # 反向:被谁支持
    derived_from: list[BeliefId]                  # 反向:从哪推出
    
    # === 重要性 ===
    importance: float                             # 0.0-1.0
    access_count: int                              # 访问次数
    last_access_at: datetime | None
    
    # === 用户保护 ===
    pinned: bool
    
    # === 元数据 ===
    provenance: Literal['user', 'agent', 'system']
    tags: list[str]
    
    # === 向量索引 ===
    embedded_vector_id: str | None                # 不内嵌向量
    
    # === 衰减 ===
    decay_rate: float
    
    # === I-12 ===
    triggers_propagation: bool                    # 更新是否触发 constraint propagation
```

---

## 三、Bayesian 更新算法

### 3.1 单条更新

```python
def bayesian_update(
    belief: Belief,
    observation: Observation,
) -> Belief:
    """v7 单条 belief Bayesian 更新。"""
    
    # 1. 计算似然比
    likelihood_ratio = compute_likelihood_ratio(belief, observation)
    
    # 2. 后验 odds
    prior_odds = belief.confidence / max(1 - belief.confidence, 1e-10)
    posterior_odds = prior_odds * likelihood_ratio
    
    # 3. 后验概率
    posterior = posterior_odds / (1 + posterior_odds)
    
    # 4. 证据强度调整
    # 多次证据 → 更确定;矛盾证据 → 不确定
    evidence_strength = (
        belief.evidence_strength * len(belief.evidence_refs) +
        observation.confidence
    ) / (len(belief.evidence_refs) + 1)
    
    # 5. 衰减
    decayed = apply_decay(posterior, belief.last_confirmed_at, belief.decay_rate)
    
    # 6. 创建新版本
    return belief.copy(update={
        'confidence': clamp(decayed, 0.0, 1.0),
        'covariance': 1 - decayed,                  # 不确定性
        'evidence_refs': belief.evidence_refs + [observation.id],
        'evidence_strength': evidence_strength,
        'last_confirmed_at': utcnow(),
    })
```

### 3.2 似然比计算

```python
def compute_likelihood_ratio(belief: Belief, observation: Observation) -> float:
    """计算 P(observation | belief) / P(observation | ¬belief)。"""
    
    if belief.formal and observation.formal:
        # 形式化:精确计算
        return compute_formal_likelihood(belief.formal, observation.formal)
    
    # 自然语言:用 LLM 估计
    prompt = f"""
    Belief: {belief.claim}
    Observation: {observation.raw}
    
    Estimate the likelihood ratio:
    - If observation strongly supports belief: LR > 10
    - If observation somewhat supports belief: LR 1-10
    - If observation is neutral: LR = 1
    - If observation somewhat contradicts belief: LR 0.1-1
    - If observation strongly contradicts belief: LR < 0.1
    
    Output: float in [0.01, 100]
    """
    
    response = await llm.generate(prompt, schema=LRSchema)
    return response.likelihood_ratio
```

### 3.3 矛盾检测

```python
def detect_contradictions(
    beliefs: list[Belief],
    new_belief: Belief,
) -> list[Belief]:
    """检测与新 belief 矛盾的现有 belief。"""
    
    contradictions = []
    
    for existing in beliefs:
        if existing.id == new_belief.id:
            continue
        
        # 形式化矛盾
        if new_belief.formal and existing.formal:
            if contradicts_formal(new_belief.formal, existing.formal):
                contradictions.append(existing)
        
        # 自然语言矛盾
        elif await llm_judge_contradicts(new_belief, existing):
            contradictions.append(existing)
    
    return contradictions
```

---

## 四、Belief 生命周期

### 4.1 状态

```python
class BeliefLifecycleState(str, Enum):
    """Belief 生命周期状态。"""
    
    ASSERTED = 'asserted'           # 刚声明
    ACTIVE = 'active'              # 当前活跃
    CONTESTED = 'contested'         # 有矛盾
    DECAYED = 'decayed'            # 衰减到阈值以下
    RETRACTED = 'retracted'        # 主动撤回
    EXPIRED = 'expired'             # 过期
    SUPERSEDED = 'superseded'      # 被取代
```

### 4.2 状态机

```
Asserted → Active → Contested → Retracted
              ↓
          Decayed → Expired
          
Active → Superseded(被新 belief 取代)
```

### 4.3 衰减

```python
def apply_decay(
    confidence: float,
    last_confirmed_at: datetime,
    decay_rate: float,
    current_time: datetime = None,
) -> float:
    """指数衰减。"""
    
    current_time = current_time or utcnow()
    delta = (current_time - last_confirmed_at).total_seconds()
    
    return confidence * math.exp(-decay_rate * delta / 86400)
```

---

## 五、检索

### 5.1 多维索引

```python
class BeliefIndex:
    """v7 Belief 多维索引。"""
    
    def __init__(self):
        # 按 type
        self.by_type: dict[BeliefType, set[BeliefId]] = defaultdict(set)
        
        # 按 topic(tags)
        self.by_tag: dict[str, set[BeliefId]] = defaultdict(set)
        
        # 按 recency(linked list)
        self.by_recency: list[BeliefId] = []
        
        # 按 confidence(降序)
        self.by_confidence: list[BeliefId] = []
        
        # 按 pinned
        self.pinned: set[BeliefId] = set()
    
    def search(
        self,
        query: str,
        filters: dict | None = None,
        k: int = 10,
    ) -> list[Belief]:
        """搜索。"""
        
        # 1. 向量搜索
        vector_results = self.vector_index.search(query, k=k * 2)
        
        # 2. 应用 filters
        candidates = self._apply_filters(vector_results, filters)
        
        # 3. 评分(相关性 + recency + confidence + importance)
        scored = [
            (self._compute_score(b, query), b)
            for b in candidates
        ]
        
        # 4. 排序 + top-k
        scored.sort(reverse=True)
        return [b for _, b in scored[:k]]
    
    def _compute_score(self, belief: Belief, query: str) -> float:
        """评分函数。"""
        
        relevance = cosine_sim(belief.embedding, query.embedding)
        recency = self._recency_score(belief)
        confidence = belief.confidence
        importance = belief.importance
        
        # 加权
        return (
            0.5 * relevance +
            0.2 * recency +
            0.2 * confidence +
            0.1 * importance
        )
```

---

## 六、I-12 传播集成

```python
class BeliefStoreWithPropagation:
    """v7 Belief Store with I-12 propagation。"""
    
    async def update_belief(
        self,
        belief_id: BeliefId,
        observation: Observation,
    ) -> BeliefUpdateResult:
        """更新 belief + 触发 propagation。"""
        
        belief = await self.get(belief_id)
        
        # 1. Bayesian 更新
        updated = bayesian_update(belief, observation)
        await self.save(updated)
        
        # 2. I-12:触发约束传播
        if belief.triggers_propagation or self._affects_constraints(updated):
            propagations = await self.propagation_engine.propagate(
                BeliefUpdateEvent(belief_id, belief, updated),
            )
            
            # 3. 通知 supervisor(若有违反)
            violations = [p for p in propagations if p.is_violated]
            if violations:
                await self.supervisor_service.notify(
                    ConstraintViolationEvent(violations),
                )
        
        return BeliefUpdateResult(
            belief=updated,
            confidence_delta=updated.confidence - belief.confidence,
            propagation_triggered=belief.triggers_propagation,
            violations=[v.id for v in violations] if 'violations' in dir() else [],
        )
    
    def _affects_constraints(self, belief: Belief) -> bool:
        """判断 belief 是否影响 constraints。"""
        
        # 检查 constraint 依赖
        dependent = self.constraint_store.find_dependent(belief.id)
        return len(dependent) > 0
```

---

## 七、持久化

### 7.1 Schema(SQLite)

```sql
CREATE TABLE beliefs (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    claim TEXT NOT NULL,
    formal_json TEXT,                            -- JSON 序列化
    confidence REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    covariance REAL NOT NULL,
    source_kind TEXT NOT NULL,
    source_reference TEXT,
    source_speaker TEXT,
    source_quote TEXT,
    evidence_refs TEXT NOT NULL,                 -- JSON 数组
    evidence_strength REAL,
    created_at TIMESTAMP NOT NULL,
    last_confirmed_at TIMESTAMP NOT NULL,
    last_evaluated_at TIMESTAMP,
    expires_at TIMESTAMP,
    supersedes TEXT,                              -- JSON 数组
    contradicted_by TEXT,                        -- JSON 数组
    importance REAL DEFAULT 0.5,
    access_count INTEGER DEFAULT 0,
    last_access_at TIMESTAMP,
    pinned BOOLEAN DEFAULT 0,
    provenance TEXT NOT NULL,
    tags TEXT,                                    -- JSON 数组
    embedded_vector_id TEXT,
    decay_rate REAL DEFAULT 0.01,
    triggers_propagation BOOLEAN DEFAULT 1
);

CREATE INDEX idx_beliefs_type ON beliefs(type);
CREATE INDEX idx_beliefs_provenance ON beliefs(provenance);
CREATE INDEX idx_beliefs_pinned ON beliefs(pinned);
CREATE INDEX idx_beliefs_last_confirmed ON beliefs(last_confirmed_at);
```

### 7.2 FTS5 全文搜索

```sql
CREATE VIRTUAL TABLE beliefs_fts USING fts5(
    id UNINDEXED,
    claim,
    tags,
    content='beliefs',
    content_rowid='rowid'
);
```

---

## 八、Belief 合并与去重

```python
class BeliefMerger:
    """v7 Belief 合并(检测重复)。"""
    
    async def merge_duplicates(self, beliefs: list[Belief]) -> list[Belief]:
        """合并相似 belief。"""
        
        # 1. 计算相似度
        embeddings = await embed_batch([b.claim for b in beliefs])
        similarity_matrix = cosine_similarity(embeddings)
        
        # 2. 聚类(相似度 > 0.9)
        clusters = self._cluster(beliefs, similarity_matrix, threshold=0.9)
        
        # 3. 合并每个 cluster
        merged = []
        for cluster in clusters:
            if len(cluster) == 1:
                merged.append(cluster[0])
            else:
                merged.append(self._merge_cluster(cluster))
        
        return merged
    
    def _merge_cluster(self, cluster: list[Belief]) -> Belief:
        """合并 cluster。"""
        
        # 取 confidence 最高的作为基础
        primary = max(cluster, key=lambda b: b.confidence)
        
        # 合并证据
        all_evidence = []
        for b in cluster:
            all_evidence.extend(b.evidence_refs)
        
        # 用 LLM 综合 claim
        combined_claim = self._combine_claims([b.claim for b in cluster])
        
        return primary.copy(update={
            'claim': combined_claim,
            'evidence_refs': list(set(all_evidence)),
            'evidence_strength': max(b.evidence_strength for b in cluster),
            'last_confirmed_at': max(b.last_confirmed_at for b in cluster),
            'importance': max(b.importance for b in cluster),
        })
```

---

## 九、Belief + Constraint 联动(I-12)

```python
class BeliefConstraintLinker:
    """v7 Belief ↔ Constraint 联动。"""
    
    async def on_belief_change(self, change: BeliefChange) -> None:
        """Belief 变化时,通知依赖 constraint。"""
        
        # 1. 找依赖此 belief 的 constraints
        dependent_constraints = await self.constraint_store.find_dependent(change.belief_id)
        
        # 2. 重评
        for constraint in dependent_constraints:
            new_status = await self.constraint_store.evaluate(constraint.id)
            
            if new_status == 'violated':
                # 通知
                await self.supervisor.notify(ConstraintViolation(
                    constraint_id=constraint.id,
                    belief_change=change,
                ))
```

---

## 十、Belief 反理性化

```python
class BeliefRationalizationDetector:
    """v7 Belief 反理性化检测。"""
    
    async def check(self, belief: Belief, recent_changes: list[BeliefChange]) -> bool:
        """检测 belief 是否是理性化。"""
        
        indicators = []
        
        # 1. 无证据支撑却高 confidence
        if belief.confidence > 0.8 and len(belief.evidence_refs) == 0:
            indicators.append('high_confidence_no_evidence')
        
        # 2. 与多 belief 矛盾但仍高 confidence
        contradictions = [c for c in recent_changes if self._is_contradictory(c, belief)]
        if len(contradictions) > 2 and belief.confidence > 0.7:
            indicators.append('contradicted_but_confident')
        
        # 3. 来源不可靠但高 confidence
        if belief.source.kind == 'inferred' and belief.confidence > 0.9:
            indicators.append('inferred_high_confidence')
        
        return len(indicators) > 0
```

---

## 十一、案例研究

### 11.1 案例:用户偏好学习

```python
# 用户多次表达偏好"简洁回复"
observations = [
    Observation(text="回复太长,简短点", source='user_stated'),
    Observation(text="能不能简短", source='user_stated'),
    Observation(text="please be concise", source='user_stated'),
]

# Bayesian 更新
belief = await belief_store.assert_belief(
    claim='User prefers concise responses',
    confidence=0.7,
    source=BeliefSource(kind='inferred', speaker='agent'),
)

for obs in observations:
    belief = await belief_store.update_belief(
        belief_id=belief.id,
        observation=obs,
    )

# confidence 上升: 0.7 → 0.85 → 0.92 → 0.96
# 最终 pinned(用户声明)
```

### 11.2 案例:矛盾解决

```python
# 两个矛盾 observations
obs1 = Observation(text="Python is the best", source='user_stated')
obs2 = Observation(text="Rust is faster than Python", source='external_doc')

belief = await belief_store.assert_belief(
    claim='Python is best language',
    confidence=0.8,
    source=BeliefSource(kind='user_stated', speaker='user'),
)

# 更新后,confidence 下降(因为矛盾)
result = await belief_store.update_belief(belief.id, obs2)
# confidence: 0.8 → 0.65
# evidence: 增加矛盾 observation
# 后续:Supervisor 注意到矛盾,询问用户澄清
```

---

## 十二、与其他不变量集成

| 不变量 | Belief 关系 |
|--------|-----------|
| I-2 Observation | Belief 来源 |
| I-12 Propagation | Belief 更新触发 constraint 重评 |

---

## 十三、反思

**反思 1**:Bayesian vs 频率派
- Bayesian 灵活(可融入先验)
- v7 选 Bayesian

**反思 2**:LLM 估计似然比的准确性
- LLM 可能不准确
- v7 用 confidence + Supervisor

**反思 3**:Belief 数量爆炸
- 长期任务可能 10K+ belief
- v7 用归档 + 重要性筛选

**反思 4**:跨 session 隐私
- 某些 belief 不应跨 session
- v7 用 scope 字段

---

> **下一篇**:[43_VECTOR_STORE.md](./43_VECTOR_STORE.md) — 向量存储