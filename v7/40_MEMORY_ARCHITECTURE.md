# 40 · 记忆架构 v7(Memory Architecture)

> v7 记忆架构 = L1-L5 + Belief + Vector + Knowledge Graph(扩展 v6)
> 集成 Constraint Propagation(I-12)和 Supervisor 监督。

---

## 一、5 层记忆(继承 v6 + 扩展)

```
L0: System Prompt(byte-stable, I-4)
L1: Session Context(Working Memory, ~50K tokens)
L2: Compaction Summary(语义保留 ≥ 95%)
L3: Belief Store(中期,带 confidence)
L4: Episodic Memory(中期,事件序列)
L5: World Model(长期,Knowledge Graph + Belief)
```

### 1.1 各层详细规格

| 层 | 容量 | 持久 | 更新频率 | 检索 | v7 增强 |
|----|------|------|---------|------|---------|
| L0 | ~5K | ❌ | 一次 | 直接 | 字节锁 |
| L1 | ~50K | ❌ | 每 turn | LRU + relevance | belief prefix |
| L2 | ~20K | ✅ | Compaction | 最近 + summary | I-12 强制约束保留 |
| L3 | ~1M | ✅ | 每 Operation | 激活 + 索引 | Bayesian 更新 |
| L4 | ~10K episodes | ✅ | Goal 完成 | 时间 + 内容 | supervisor 监督 |
| L5 | 无限 | ✅ | 持续 | Graph + Vector | 形式化推理 |

---

## 二、MemoryProvider Adapter(继承 v6)

### 2.1 6 个 Backend

| Backend | 适用 |
|---------|------|
| v7-local (SQLite + FTS5) | 默认单机 |
| Honcho | 跨 session personalization |
| mem0 | 自动记忆提取 |
| supermemory | 长期 + 检索 |
| Zep | 时序记忆 |
| 自定义 | 用户实现 |

### 2.2 MemoryProvider ABC

```python
class MemoryProvider(Protocol):
    """v7 Memory Provider 抽象。"""
    
    async def sync_turn(
        self,
        session: SessionId,
        turn: Turn,
    ) -> None:
        """同步一个 turn 到记忆。"""
        ...
    
    async def prefetch(
        self,
        query: str,
        max_count: int = 10,
        filter_belief_types: list[BeliefType] | None = None,
    ) -> list[Memory]:
        """预取相关记忆。"""
        ...
    
    async def shutdown(self) -> None: ...
    async def post_setup(self, harness: Harness) -> None: ...
    
    # v7 新增
    async def search_constraints(
        self,
        query: str,
        session: SessionId,
    ) -> list[Constraint]: ...
    
    async def store_propagation(
        self,
        propagation: ConstraintPropagation,
    ) -> None: ...
```

---

## 三、L3 Belief Store(扩展 v6)

### 3.1 Bayesian Belief 更新

```python
class BeliefStore:
    """v7 Belief Store with Bayesian updates。"""
    
    async def update_belief(
        self,
        belief_id: BeliefId,
        observation: Observation,
    ) -> BeliefUpdateResult:
        """Bayesian 更新 + 触发 I-12。"""
        
        belief = self.get(belief_id)
        
        # 1. Bayesian 更新
        likelihood_ratio = self._compute_likelihood(belief, observation)
        posterior_odds = (belief.confidence / (1 - belief.confidence)) * likelihood_ratio
        new_confidence = posterior_odds / (1 + posterior_odds)
        
        # 2. 创建新版本
        updated_belief = belief.copy(update={
            'confidence': new_confidence,
            'evidence_refs': [*belief.evidence_refs, observation.id],
            'last_confirmed_at': utcnow(),
        })
        
        # 3. 保存
        self.save(updated_belief)
        
        # 4. 触发 I-12 propagation
        await propagate_constraints(BeliefUpdateEvent(
            belief_id=belief_id,
            old_value=belief,
            new_value=updated_belief,
        ))
        
        return BeliefUpdateResult(
            belief=updated_belief,
            confidence_delta=new_confidence - belief.confidence,
            propagation_triggered=True,
        )
```

### 3.2 Belief 衰减

```python
def decay_belief(belief: Belief, t: datetime) -> Belief:
    """v7 Belief 衰减(基于时间)。"""
    
    if belief.pinned:
        return belief  # 用户保护,不衰减
    
    delta = (t - belief.last_confirmed_at).total_seconds()
    decay_rate = belief.decay_rate  # 默认 0.01
    
    # 指数衰减
    new_confidence = belief.confidence * math.exp(-decay_rate * delta / 86400)
    
    return belief.copy(update={
        'confidence': max(0.0, new_confidence),
    })
```

---

## 四、L4 Episodic Memory(扩展 v6)

### 4.1 Episode 结构

```python
@dataclass
class Episode:
    """v7 Episode(完整任务执行历史)。"""
    
    id: EpisodeId
    goal_id: GoalId
    
    # 时间
    started_at: datetime
    finished_at: datetime
    
    # 内容
    summary: str                                    # 任务摘要
    key_decisions: list[DecisionRecord]
    constraints_violated: list[ConstraintViolation]
    observations_count: int
    
    # 元数据
    success: bool
    cost_usd: float
    duration_seconds: float
    
    # 学习信号
    skills_used: list[SkillId]
    skills_learned: list[SkillId]
    reflections: list[ReflectionId]
    
    # 因果
    cause_episode_ids: list[EpisodeId]             # 因果依赖
    
    # 可检索
    tags: list[str]
    embedding_id: str | None
```

### 4.2 Episode 检索

```python
class EpisodicRetriever:
    """v7 Episode 检索。"""
    
    async def retrieve_relevant(
        self,
        query: str,
        max_count: int = 5,
    ) -> list[Episode]:
        """检索相关 episode。"""
        
        # 1. 全文搜索(FTS5)
        fts_results = await self.fts.search(query, limit=max_count * 2)
        
        # 2. 向量搜索
        vector_results = await self.vector.search(query, limit=max_count * 2)
        
        # 3. 合并 + 重排
        combined = reciprocal_rank_fusion(fts_results, vector_results)
        
        # 4. 取 top
        return combined[:max_count]
```

---

## 五、L5 World Model(扩展 v6)

### 5.1 Knowledge Graph + Belief

```python
class WorldModel:
    """v7 World Model。"""
    
    # 三部分
    knowledge_graph: KnowledgeGraph                 # 实体 + 关系
    belief_store: BeliefStore                       # 不确定的事实
    constraint_graph: ConstraintGraph               # 约束(I-12)
    
    # 索引
    vector_index: VectorIndex                       # 语义检索
    fts_index: FTSIndex                             # 全文检索
    
    # 版本
    version: int
    last_modified: datetime
```

### 5.2 Knowledge Graph

详见 [44_KNOWLEDGE_GRAPH.md](./44_KNOWLEDGE_GRAPH.md)。

### 5.3 持久化

```python
class WorldModelStore:
    """v7 World Model 持久化。"""
    
    async def save(self, world: WorldModel) -> None:
        await self.kg.save(world.knowledge_graph)
        await self.belief.save(world.belief_store)
        await self.constraint.save(world.constraint_graph)
        await self.vector.rebuild(world.knowledge_graph, world.belief_store)
    
    async def load(self, version: int) -> WorldModel:
        return WorldModel(
            knowledge_graph=await self.kg.load(version),
            belief_store=await self.belief.load(version),
            constraint_graph=await self.constraint.load(version),
            vector_index=await self.vector.load(version),
        )
```

---

## 六、Working Memory(继承 v6 + 扩展)

### 6.1 v7 Working Memory

```python
@dataclass
class WorkingMemory:
    """v7 工作记忆,扩展 v6 + I-12 + Supervisor。"""
    
    # 7±2 活跃 Belief
    active_beliefs: list[Belief]                    # ≤ 9
    
    # 当前 Goal + Plan
    current_goal: Goal
    current_plan: Plan
    
    # 当前 Operation
    current_operation: Operation | None
    
    # 当前 attention 焦点
    attention_focus: str
    
    # v7 新增:active constraints
    active_constraints: list[Constraint]
    
    # v7 新增:active contracts
    active_contracts: list[Contract]
    
    # v7 新增:supervisor state
    supervisor_state: SupervisorState
    
    # v7 新增:violations
    pending_violations: list[ConstraintViolation]
    
    # 元认知状态
    metacognitive_state: MetacognitiveState
    
    # 监控
    memory_pressure: float                          # 0.0-1.0
```

### 6.2 Consolidation(类似人脑)

```python
class WorkingMemoryConsolidator:
    """v7 工作记忆整合(模拟人脑 consolidation)。"""
    
    async def consolidate(self, working: WorkingMemory) -> None:
        """当 memory_pressure > 阈值时触发。"""
        
        # 1. 选择低 importance belief
        candidates = sorted(working.active_beliefs, key=lambda b: b.importance)
        
        # 2. 转移到 L4 Episodic
        for belief in candidates[:3]:
            await self.episodic.store(BeliefEpisode.from_belief(belief))
            working.active_beliefs.remove(belief)
        
        # 3. 更新 working
        working.memory_pressure = self._compute_pressure(working)
```

---

## 七、Compaction v7(扩展 v6)

### 7.1 I-12 集成

```python
async def compact_v7(
    session: Session,
    messages: list[Message],
) -> list[Message]:
    """v7 Compaction,扩展 v6 + I-12 约束保留。"""
    
    # 1. 基础 compaction(v6 算法)
    new_messages = await base_compact(session, messages)
    
    # 2. 强制保留 active constraints(I-12)
    active_constraints = await constraint_store.get_active(session=session.session_id)
    
    if active_constraints:
        constraint_section = "<preserved_constraints>\n"
        for c in active_constraints:
            constraint_section += f"- [{c.type}] {c.description}\n"
        constraint_section += "</preserved_constraints>\n\n"
        
        # 注入到 user message(不破 I-4)
        new_messages = inject_as_user_message(new_messages, constraint_section)
    
    return new_messages
```

### 7.2 Quality Validation(T-6)

```python
async def validate_compaction_quality(
    original: list[Message],
    summary: str,
) -> float:
    """v7 压缩质量验证(T-6)。"""
    
    prompt = COMPACTION_QUALITY_PROMPT.format(
        original_recent=original[-10:],
        summary=summary,
    )
    
    response = await llm.generate(prompt, schema=CompactionQualitySchema)
    return response.quality_score
```

---

## 八、Vector Store

### 8.1 Embedding 模型选择

| 模型 | 维度 | 适用 |
|------|------|------|
| OpenAI text-embedding-3 | 1536-3072 | 通用 |
| Voyage AI | 1024 | 高质量 |
| Cohere | 1024 | 多语言 |
| BGE | 768 | 中文 |
| 自训练 | 自定 | 垂直领域 |

### 8.2 VectorStore Adapter

```python
class VectorStore(Protocol):
    """v7 向量存储抽象。"""
    
    async def add(self, id: str, embedding: list[float], metadata: dict) -> None: ...
    async def search(self, query_embedding: list[float], k: int = 10) -> list[VectorHit]: ...
    async def delete(self, id: str) -> None: ...
    async def update(self, id: str, embedding: list[float], metadata: dict) -> None: ...
```

---

## 九、Constraint 持久化(I-12 核心)

详见 [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md) + [13_INTERACTION_CONSTRAINTS.md](./13_INTERACTION_CONSTRAINTS.md)。

Constraint 必须持久化,防遗忘(I-12)。

---

## 十、反思

**反思 1**:记忆层次过多
- 5 层 + 多 backend 可能复杂
- v7 提供默认配置 + 简化模式

**反思 2**:Belief 数量爆炸
- 长期任务可能积累 10K+ Belief
- 必须有归档 / 合并

**反思 3**:Vector 检索质量
- embedding 不完美,需 rerank
- v7 用 hybrid search + LLM rerank

**反思 4**:跨 session 隐私
- 用户可能不希望某些 Belief 跨 session
- v7 支持 scope 隔离

---

> **下一篇**:[41_CONTEXT_ENGINEERING.md](./41_CONTEXT_ENGINEERING.md) — Context Engineering