# 160 · 多层次记忆系统 v7(Hierarchical Memory)

> 基于 MemGPT/Letta、Cognee、Mem0、Anthropic Context Engineering 的真实设计,实现 v7 跨层次记忆体系。

**参考来源**:
- Letta(原 MemGPT):https://github.com/letta-ai/letta,https://docs.letta.com/guides/core-concepts/memory/memory-blocks/
- Cognee:https://github.com/topoteretes/cognee
- Mem0:https://github.com/mem0ai/mem0(April 2026 算法:91.6 LoCoMo, 94.8 LongMemEval)
- Anthropic Context Engineering

---

## 一、设计哲学

### 1.1 核心命题

人类记忆是**分层**(短期/长期/语义/情景)、**主动遗忘**(衰减)、**有意识整理**(反思)的复杂系统。

LLM 没有真实记忆,必须**人为构建**分层、衰减、反思机制。

v7 不模仿单一记忆模型,而是融合多种真实系统的精华:
- **Letta**:Memory blocks(分块结构化)
- **Cognee**:Knowledge graph + vector 双索引
- **Mem0**:多层次(User/Session/Agent)+ 实体链接 + 时间推理
- **Anthropic**:Context engineering 系统方法

### 1.2 v7 5+1 层记忆层次

```
L0: Conversation(对话层)        — 当前对话的 messages
L1: Session(会话层)              — 整个 session 的状态
L2: Project(项目层)              — 当前项目的知识
L3: Individual(个人层)           — 当前用户的画像/偏好
L4: Company(公司层)              — 用户所在组织的知识
L5: Domain(领域层)                — 工程/科学/医学/法律等垂直知识

+ Cross-layer Relations(跨层关系) — 实体跨层链接
+ Reflection(反思层)               — 元认知,跨层整理
```

---

## 二、每层详细定义

### 2.1 L0: Conversation(对话层)

```python
@dataclass
class ConversationMemory:
    """对话层 - 当前对话的 messages 和上下文。"""
    
    session_id: SessionId
    
    # 原始消息
    messages: list[Message]
    
    # 当前任务
    active_goal: Goal | None
    active_plan: Plan | None
    
    # 临时变量
    scratchpad: dict[str, Any]
    
    # 提取的实体(临时)
    entities: dict[EntityId, Entity]
    
    # 即将被提取的内容(等 L1 整理)
    pending_extractions: list[PendingExtraction]
    
    # 时间
    started_at: datetime
    last_active_at: datetime
```

**关键特性**:
- ✅ **完整保留**(无损)
- ✅ **自动压缩**(context 满时)
- ✅ **每 Operation 后**评估是否提取到上层
- ✅ **Session 结束**时强制整理

### 2.2 L1: Session(会话层)

```python
@dataclass
class SessionMemory:
    """会话层 - 整个 session 的关键状态。"""
    
    session_id: SessionId
    
    # 关键 Beliefs
    session_beliefs: list[Belief]                  # 高 confidence 提升到 L1
    session_constraints: list[Constraint]          # 本次 active 的约束
    session_skills: list[SkillId]                 # 本次用过的 skill
    
    # Task 历史
    completed_tasks: list[TaskSummary]
    pending_tasks: list[TaskSummary]
    
    # 关键决策
    key_decisions: list[DecisionRecord]
    
    # 提取到 L2 的候选
    candidates_for_l2: list[PendingExtraction]
    
    # 时间
    session_started_at: datetime
    last_activity_at: datetime
```

**vs Cognee**:
- Cognee 的 "session memory"(sync to graph in background)对应 v7 的"待提取到 L2 的候选"

**vs Mem0**:
- Mem0 Session memory 是 per-conversation 的临时存储
- v7 Session 是 per-task 的状态

### 2.3 L2: Project(项目层)

```python
@dataclass
class ProjectMemory:
    """项目层 - 当前项目的知识。"""
    
    project_id: ProjectId
    project_name: str
    project_root: str
    
    # 项目 Facts
    facts: list[ProjectFact]                       # 技术栈/架构/约定
    architecture: ArchitectureSpec | None
    conventions: list[Convention]
    
    # 跨 session Beliefs
    project_beliefs: list[Belief]                  # 在 L2
    project_constraints: list[Constraint]          # 项目级强约束
    project_skills: list[Skill]                    # 项目定制 skill
    
    # Entities
    project_entities: dict[EntityId, Entity]
    project_knowledge_graph: KnowledgeGraph        # v7 L5 的一部分
    
    # 历史
    session_summaries: list[SessionSummary]
    completed_episodes: list[EpisodeSummary]
    
    # 文档
    project_documents: list[Document]              # README, docs/, etc.
    
    # 时间
    project_started_at: datetime
    last_session_at: datetime
```

**vs Cognee**:
- Cognee "main dataset"(persistent graph)对应 v7 ProjectMemory 的 knowledge graph
- v7 + Project-level facts/conventions/skills

**vs Mem0**:
- Mem0 没有显式 project 概念
- v7 Project 是天然的代码项目边界

### 2.4 L3: Individual(个人层)

```python
@dataclass
class IndividualMemory:
    """个人层 - 当前用户的画像。"""
    
    user_id: UserId
    username: str
    
    # 用户偏好(Letta human memory block)
    preferences: UserPreferences                   # 沟通风格/工具偏好
    communication_style: CommunicationStyle
    expertise_level: ExpertiseLevel
    language: str
    timezone: str
    
    # 长期习惯
    work_patterns: list[WorkPattern]               # 工作时间/习惯
    typical_tasks: list[TypicalTask]
    
    # 历史决策
    user_decisions: list[UserDecision]
    
    # 用户声明
    user_pinned_beliefs: set[BeliefId]
    user_pinned_constraints: set[ConstraintId]
    
    # 跨项目
    projects_worked_on: list[ProjectId]
    
    # 用户技能水平
    skills: dict[str, SkillLevel]                  # python: expert, sql: intermediate
    
    # 时间
    first_seen_at: datetime
    last_active_at: datetime
```

**vs Letta human memory block**:
- Letta 字段:value="Name: Timber. Status: dog..."(free text)
- v7 **结构化**(typed fields + 验证)

**vs Mem0 User memory**:
- Mem0 User memory 通过 `add` 自动提取
- v7 支持自动提取 + 显式声明 + 用户编辑

### 2.5 L4: Company(公司层)

```python
@dataclass
class CompanyMemory:
    """公司层 - 用户所在组织的知识。"""
    
    company_id: CompanyId
    company_name: str
    
    # 组织 Facts
    org_structure: OrgStructure
    teams: list[Team]
    projects: list[ProjectSummary]
    
    # 编码规范
    coding_standards: list[CodingStandard]
    security_policies: list[SecurityPolicy]
    compliance_requirements: list[ComplianceRequirement]
    
    # 技术栈
    preferred_technologies: dict[str, Technology]   # language → preferred stack
    
    # 流程
    workflows: list[Workflow]                     # CI/CD, code review, etc.
    
    # 人
    employees: dict[UserId, EmployeeSummary]
    
    # 跨用户共享
    shared_beliefs: list[Belief]                   # 公司级共识
    shared_constraints: list[Constraint]
    
    # 时间
    company_founded_at: datetime | None
    data_as_of: datetime
```

**vs Cognee "Company Brain"**:
- Cognee 主推 "build company brain"(统一公司知识)
- v7 CompanyMemory 实现同样目标 + 更严格治理

### 2.6 L5: Domain(领域层)

```python
@dataclass
class DomainMemory:
    """领域层 - 垂直领域知识。"""
    
    domain_id: DomainId
    domain_name: str                              # "engineering", "medicine", "law"
    
    # 领域知识图谱
    knowledge_graph: KnowledgeGraph
    ontologies: list[Ontology]
    taxonomies: list[Taxonomy]
    
    # 领域规范
    standards: list[DomainStandard]                # IEEE / W3C / RFC
    best_practices: list[BestPractice]
    common_pitfalls: list[CommonPitfall]
    
    # 领域公式 / 定理
    formulas: list[Formula]
    theorems: list[Theorem]
    
    # 领域工具 / 库
    recommended_tools: list[Tool]
    recommended_libraries: list[Library]
    
    # 时间
    last_updated: datetime
```

**Domain 类型**(默认):
- engineering(工程)
- science(科学)
- medicine(医学)
- law(法律)
- finance(金融)
- education(教育)
- art(艺术)
- custom(用户自定义)

### 2.7 Reflection 层

```python
@dataclass
class ReflectionLayer:
    """反思层 - 跨层整理,元认知。"""
    
    # 整合任务
    pending_integrations: list[IntegrationTask]
    
    # 整合历史
    integration_history: list[IntegrationEvent]
    
    # 自动发现
    contradictions_detected: list[CrossLayerContradiction]
    redundancies_detected: list[Redundancy]
    upgrades_suggested: list[UpgradeSuggestion]
```

---

## 三、自动提取与归类

### 3.1 提取流水线

```python
class MemoryExtractor:
    """v7 记忆提取器(从 L0/L1 自动提取到 L2/L3/L4)。"""
    
    EXTRACTION_INTERVAL = 5                        # 每 5 Operation
    
    async def extract_after_operation(
        self,
        conversation: ConversationMemory,
        session: SessionMemory,
    ) -> list[Extraction]:
        """Operation 完成后提取。"""
        
        # 1. 实体提取
        entities = await self._extract_entities(conversation)
        
        # 2. 关系提取
        relations = await self._extract_relations(entities)
        
        # 3. 分类(到对应层)
        classifications = await self._classify(entities, relations)
        
        # 4. 合理性判断(每级)
        for classification in classifications:
            valid = await self._validate(classification)
            if not valid:
                continue  # 跳过
            
            # 5. 生成 Extraction 候选
            extraction = self._make_extraction(classification)
            conversation.pending_extractions.append(extraction)
        
        return classifications
    
    async def _classify(
        self,
        entities: list[Entity],
        relations: list[Relation],
    ) -> list[Classification]:
        """将实体/关系分类到合适的层。"""
        
        # 规则 1: 项目特定 → L2
        # 规则 2: 用户偏好/习惯 → L3
        # 规则 3: 组织/团队 → L4
        # 规则 4: 通用知识 → L5
        # 规则 5: 跨项目用户相关 → L3
        # 规则 6: LLM 推断的不确定 → 待确认
        
        classifications = []
        for entity in entities:
            classification = await self._llm_classify(entity)
            classifications.append(classification)
        
        return classifications
```

### 3.2 合理性判断(每级独立)

```python
class RationalityChecker:
    """合理性检查器 - 每级独立判断。"""
    
    async def check_l2(
        self,
        project: ProjectMemory,
        candidate: Extraction,
    ) -> RationalityResult:
        """L2 项目层合理性检查。"""
        
        issues = []
        
        # 1. 是否与项目已有内容一致?
        if await self._contradicts_existing(project, candidate):
            issues.append(RationalityIssue(
                kind='contradiction',
                details='...',
            ))
        
        # 2. 是否在项目范围内?
        if not await self._in_project_scope(project, candidate):
            issues.append(RationalityIssue(
                kind='out_of_scope',
                details='belongs to L4 company or L3 individual',
            ))
        
        # 3. 是否可验证?(file:line 等)
        if not await self._has_evidence(candidate):
            issues.append(RationalityIssue(
                kind='no_evidence',
                details='need file:line or source',
            ))
        
        # 4. 优先级是否合适?
        if candidate.proposed_priority > 0.7 and not await self._is_critical(candidate):
            issues.append(RationalityIssue(
                kind='priority_too_high',
                details='should be < 0.7',
            ))
        
        if issues:
            return RationalityResult(valid=False, issues=issues)
        
        return RationalityResult(valid=True)
    
    async def check_l3(...) -> RationalityResult:
        """L3 个人层合理性检查。"""
        ...
    
    async def check_l4(...) -> RationalityResult:
        """L4 公司层合理性检查。"""
        ...
    
    async def check_l5(...) -> RationalityResult:
        """L5 领域层合理性检查。"""
        ...
```

### 3.3 加入方式决策

```python
class IntegrationDecider:
    """决定如何加入提取的内容到对应层。"""
    
    INTEGRATION_STRATEGIES = {
        'merge': 'merge_with_existing',               # 合并到已有
        'replace': 'replace_existing',               # 替换已有
        'append': 'append_as_new',                   # 作为新条目
        'promote': 'promote_existing',                # 提升已有
        'demote': 'demote_existing',                 # 降级已有
        'skip': 'skip_no_change',                     # 跳过
        'flag': 'flag_for_review',                    # 标记人工 review
    }
    
    async def decide(
        self,
        target_layer: MemoryLayer,
        candidate: Extraction,
    ) -> IntegrationDecision:
        """决定如何加入。"""
        
        # 1. 检查相似内容
        similar = await target_layer.find_similar(candidate, threshold=0.85)
        
        if not similar:
            # 没有相似 → 直接 append
            return IntegrationDecision(strategy='append')
        
        # 2. 有相似 → 比较内容
        for existing in similar:
            relation = await self._compare(existing, candidate)
            
            if relation == 'duplicate':
                # 完全重复 → skip
                return IntegrationDecision(strategy='skip', reason='duplicate')
            
            elif relation == 'extension':
                # 扩展 → merge
                return IntegrationDecision(strategy='merge', target=existing.id)
            
            elif relation == 'update':
                # 更新 → replace
                return IntegrationDecision(strategy='replace', target=existing.id)
            
            elif relation == 'contradiction':
                # 矛盾 → flag for review
                return IntegrationDecision(strategy='flag', reason='contradiction')
        
        # 默认 append
        return IntegrationDecision(strategy='append')
```

### 3.4 跨层关系

```python
class CrossLayerLinker:
    """跨层关系链接器。"""
    
    async def link(
        self,
        entity: Entity,
        layers: list[MemoryLayer],
    ) -> list[CrossLayerLink]:
        """链接实体跨层。"""
        
        links = []
        
        for layer in layers:
            related = await layer.search(entity.name, top_k=3)
            for r in related:
                link = CrossLayerLink(
                    entity_id=entity.id,
                    target_layer=layer.name,
                    target_entity_id=r.id,
                    similarity=r.score,
                    relationship=await self._infer_relationship(entity, r),
                )
                links.append(link)
        
        return links
```

---

## 四、自动衰减与归档

### 4.1 衰减策略(每层独立)

```python
DECAY_RATES = {
    MemoryLayer.L0_CONVERSATION: timedelta(hours=1),       # 1 小时
    MemoryLayer.L1_SESSION: timedelta(days=1),               # 1 天
    MemoryLayer.L2_PROJECT: timedelta(days=30),             # 30 天
    MemoryLayer.L3_INDIVIDUAL: timedelta(days=90),          # 90 天
    MemoryLayer.L4_COMPANY: timedelta(days=180),            # 180 天
    MemoryLayer.L5_DOMAIN: float('inf'),                     # 永不过期
}

class MemoryArchiver:
    """记忆归档器 - 跨层衰减。"""
    
    async def archive_expired(self) -> list[ArchiveEvent]:
        """归档过期记忆。"""
        
        events = []
        
        for layer in self.layers:
            expired = await layer.find_expired()
            
            for memory in expired:
                # 1. 决定降级到下一层(更持久)OR 完全归档
                next_layer = self._next_layer(layer)
                
                if next_layer and await self._should_promote(memory):
                    # 提升到下一层(变持久)
                    await next_layer.add(memory.copy(layer=next_layer))
                    events.append(ArchiveEvent(
                        kind='promoted',
                        from_layer=layer,
                        to_layer=next_layer,
                        memory_id=memory.id,
                    ))
                else:
                    # 完全归档
                    await self.cold_store.archive(memory)
                    events.append(ArchiveEvent(
                        kind='archived',
                        from_layer=layer,
                        memory_id=memory.id,
                    ))
        
        return events
    
    async def _should_promote(self, memory: Memory) -> bool:
        """是否应该提升到下一层(变持久)?"""
        
        # 高 importance + 高 access_count + 项目相关 → 提升
        return (
            memory.importance > 0.7 and
            memory.access_count > 5 and
            memory.tags.intersection({'project', 'team', 'company'})
        )
```

---

## 五、Mem0 算法借鉴

### 5.1 关键经验(2026-04)

来自 Mem0 真实基准测试:

| 基准 | 老算法 | Mem0 新算法 | Tokens | Latency p50 |
|------|--------|-------------|--------|-------------|
| LoCoMo | 71.4 | **91.6** | 7.0K | 0.88s |
| LongMemEval | 67.8 | **94.8** | 6.8K | 1.09s |
| BEAM (1M) | — | **64.1** | 6.7K | 1.00s |

### 5.2 v7 借鉴的 5 个关键点

```python
class V7MemoryExtractionAlgorithm:
    """v7 记忆提取算法(借鉴 Mem0 + 改进)。"""
    
    async def extract(self, conversation: ConversationMemory) -> list[Memory]:
        """v7 提取算法。"""
        
        # 借鉴 1: Single-pass ADD-only extraction
        # 只 ADD,不 UPDATE/DELETE(避免循环更新)
        memories = await self._single_pass_extract(conversation)
        
        # 借鉴 2: Agent-generated facts first-class
        # Agent 确认的事实与用户事实等权
        # (v7 Belief 的 source field 已实现)
        
        # 借鉴 3: Entity linking
        # 提取实体、嵌入、跨记忆链接
        entities = await self._extract_entities(memories)
        for m in memories:
            m.entities = await self._link_entities(m, entities)
        
        # 借鉴 4: Multi-signal retrieval
        # semantic + BM25 + entity matching 融合
        # (v7 hybrid search 已实现)
        
        # 借鉴 5: Temporal reasoning
        # 时间感知检索,区分 current/past/future
        # (v7 Belief 已有 last_confirmed_at)
        
        return memories
    
    async def _single_pass_extract(self, conversation: ConversationMemory) -> list[Memory]:
        """单遍提取(借鉴 Mem0)。"""
        
        # 一次 LLM 调用,提取所有 memories
        # 不循环、不 update
        prompt = SINGLE_PASS_EXTRACTION_PROMPT.format(
            messages=conversation.messages[-20:],         # 最近 20 条
        )
        
        response = await llm.generate(prompt, schema=MemoryExtractionSchema)
        
        memories = []
        for memory_data in response.memories:
            memory = Memory(
                content=memory_data.content,
                entities=memory_data.entities,
                timestamp=utcnow(),
                # 不引用原 conversation ID(便于跨层流动)
            )
            memories.append(memory)
        
        return memories
```

### 5.3 性能目标

v7 借鉴 Mem0 目标:
- **Tokens**: ~7K(每次 retrieval,远小于 context window)
- **Latency p50**: < 1s
- **Recall**: ≥ 90%(LoCoMo 类基准)
- **Token efficiency**: 50x(对比 full history loading)

---

## 六、Letta Memory Block 借鉴

### 6.1 Letta 的核心 insight

来源:Letta 文档 - "Memory blocks (core memory)"

```
Letta Core Memory:
- human: User info
- persona: Agent identity
- (custom blocks)
```

**Insight**:Memory 应该是**显式分块的**,每块有 label + value,易于编辑、传输、引用。

### 6.2 v7 实现

```python
class V7MemoryBlock:
    """v7 内存块(借鉴 Letta)。"""
    
    label: str                                       # 'human', 'persona', 'project_facts', etc.
    value: str                                       # 内容(free text)
    
    # v7 增强
    schema: type | None                              # 可选 schema(让 value 结构化)
    scope: MemoryScope
    pinned: bool                                    # 用户保护
    
    # 元数据
    created_at: datetime
    last_modified_at: datetime
    access_count: int

class V7CoreMemory:
    """v7 核心内存(类似 Letta core memory,但分层)。"""
    
    # L3 个体层
    human_block: V7MemoryBlock                       # 用户信息
    persona_block: V7MemoryBlock                     # agent 身份
    
    # L2 项目层
    project_facts_block: V7MemoryBlock               # 项目 facts
    architecture_block: V7MemoryBlock                # 架构
    
    # L1 会话层
    session_state_block: V7MemoryBlock               # 当前 session
    
    # L0 对话层
    active_task_block: V7MemoryBlock                 # 当前任务
```

---

## 七、Cognee Knowledge Graph 借鉴

### 7.1 Cognee API(4 个核心操作)

来源:Cognee README

```python
# Cognee 的 4 个操作
await cognee.remember("Cognee turns documents into AI memory.")    # 记住
results = await cognee.recall("What does Cognee do?")              # 回忆
await cognee.forget(dataset="main_dataset")                        # 忘记
await cognee.improve(...)                                            # 改进
```

### 7.2 v7 对应实现

```python
class V7MemoryAPI:
    """v7 记忆 API(对齐 Cognee)。"""
    
    async def remember(
        self,
        content: str,
        scope: MemoryScope = MemoryScope.L0,
        entities: list[str] | None = None,
    ) -> MemoryId:
        """记住(Cognee 对齐)。"""
        
        memory = await self.extractor.extract_one(content, scope, entities)
        await self.store.add(scope, memory)
        
        # 触发 I-12 propagation
        await self.propagation.propagate(memory)
        
        return memory.id
    
    async def recall(
        self,
        query: str,
        scope: MemoryScope | None = None,
        max_results: int = 10,
    ) -> list[Memory]:
        """回忆(对齐 Cognee)。"""
        
        results = []
        
        # 1. 选择相关层
        target_layers = self._select_layers(scope)
        
        # 2. 多信号检索
        for layer in target_layers:
            semantic = await layer.semantic_search(query, k=max_results)
            keyword = await layer.keyword_search(query, k=max_results)
            entity = await layer.entity_search(query, k=max_results) if entities else []
            
            # RRF 融合
            combined = reciprocal_rank_fusion(semantic, keyword, entity)
            results.extend(combined[:max_results])
        
        # 3. 重排
        reranked = await self.rerank(query, results)
        return reranked[:max_results]
    
    async def forget(
        self,
        memory_id: MemoryId,
        confirm: bool = False,
    ) -> bool:
        """忘记(对齐 Cognee)。"""
        
        if not confirm:
            # 需用户确认(防误删)
            confirmed = await ask_user(f'Forget memory {memory_id}?')
            if not confirmed:
                return False
        
        await self.store.delete(memory_id)
        return True
    
    async def improve(
        self,
        feedback: UserFeedback,
    ) -> list[Memory]:
        """改进(基于用户反馈)。"""
        
        # v7 增强:从反馈学习,改善记忆质量
        improvements = await self.learner.process_feedback(feedback)
        return improvements
```

---

## 八、上下文工程集成(Anthropic)

### 8.1 Context Engineering 原则

来源:Anthropic Context Engineering

```
Context Engineering = Prompt Engineering + Memory Management + Tool Selection + State Management
```

### 8.2 v7 Context Engineering

详见 [161_INFINITE_CONTEXT.md](./161_INFINITE_CONTEXT.md)。

---

## 九、与其他文档集成

| 文档 | 集成 |
|------|------|
| [40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) | 5 层记忆架构(继承) |
| [42_BELIEF_STORE.md](./42_BELIEF_STORE.md) | L3 个体层 Belief |
| [44_KNOWLEDGE_GRAPH.md](./44_KNOWLEDGE_GRAPH.md) | L2/L4/L5 KG |
| [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md) | Reflection 层 |
| [161_INFINITE_CONTEXT.md](./161_INFINITE_CONTEXT.md) | 上下文压缩 |
| [162_TASK_ORCHESTRATION.md](./162_TASK_ORCHESTRATION.md) | 任务编排 |

---

## 十、案例研究

### 10.1 案例:用户说"我偏好 Python"

**L0 Conversation**:
- User: "我偏好 Python"

**L1 Session**:
- 提取 → session_beliefs(短期)

**L2 Project**:
- 检测:是项目 specific → 不提取

**L3 Individual**:
- 检测:用户画像相关 → 提取
- 类型:preference
- source:user_stated
- confidence:1.0
- pinned:true

**L4 Company**:
- 检测:不是组织级 → 不提取

**L5 Domain**:
- 不适用(过 specific)

**最终**:L3 Individual 收录。

### 10.2 案例:用户说"我们公司用 Stripe"

**L0 Conversation**:User: "我们公司用 Stripe"

**L4 Company**:
- 检测:组织级 → 提取
- 类型:technology_choice
- confidence:0.9
- scope:company

**L5 Domain**:
- 跨项目通用 → 也提取
- domain:finance/payment

**最终**:L4 + L5 都有(冗余但合理)。

### 10.3 案例:Claude Code 报告"项目用 TypeScript + React"

**L2 Project**:
- 检测:项目架构 → 提取
- facts:
  - language: TypeScript
  - framework: React
- source:agent_extracted
- pinned:false(可被更新)

**L4 Company**(如果同时是公司默认):
- 也可提取,作为"公司偏好 React"

---

## 十一、监控与 Dashboard

```python
class V7MemoryDashboard:
    """v7 记忆 Dashboard。"""
    
    async def metrics(self) -> MemoryMetrics:
        return MemoryMetrics(
            by_layer=await self._count_by_layer(),
            extraction_rate=await self._extraction_rate(),
            promotion_rate=await self._promotion_rate(),
            archive_rate=await self._archive_rate(),
            avg_extraction_quality=await self._extraction_quality(),
            contradictions_detected=await self._contradiction_count(),
            top_entities=await self._top_entities(),
        )
```

---

## 十二、反思

**反思 1**:借鉴不等于复制
- Mem0/Letta/Cognee 各自解决不同问题
- v7 融合精华但解决统一问题

**反思 2**:5+1 层是否过多?
- 实际场景中 L4/L5 较少用到
- v7 提供"快速模式"(只用 L0/L2/L3)

**反思 3**:提取准确性
- LLM 分类可能错
- v7 用合理性检查 + 用户确认

**反思 4**:衰减 vs 显式删除
- 自动衰减是 Mimic 人脑
- v7 提供"强制保留"机制

**反思 5**:跨层冗余
- L4 + L5 都有"用 Stripe"
- v7 用 Cross-layer Link 标记

---

> **下一篇**:[161_INFINITE_CONTEXT.md](./161_INFINITE_CONTEXT.md) — 无限上下文工程