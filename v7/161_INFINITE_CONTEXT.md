# 161 · 无限上下文工程 v7(Infinite Context Engineering)

> 基于 Anthropic Context Engineering、Mem0 Token-efficient Algorithm、Claude Code Context Window,实现 v7 近似无限上下文能力。

**参考来源**:
- Anthropic Context Engineering
- Mem0 token-efficient algorithm(7K tokens, 0.88s p50)
- Letta memory blocks(分层结构)
- Cognee session + persistent(双层)
- Claude Code context window visualization

---

## 一、问题陈述

### 1.1 LLM Context Window 限制

即使是 Claude Sonnet 4.6(200K tokens)、GPT-5(400K+) 也有窗口限制。

### 1.2 用户痛点

| 痛点 | 现状 | v7 目标 |
|------|------|---------|
| 长对话丢失早期信息 | 简单截断 | **自动摘要 + 引用** |
| 重复内容占用 token | 重复嵌入 | **引用而非重复** |
| 跨 session 记忆丢失 | 不可用 | **6 层记忆自动加载** |
| 大文档消耗 context | 全量加载 | **按章节懒加载** |
| Cache miss 频繁 | 不可控 | **稳定 system + 引用** |

### 1.3 v7 目标

**"近似无限上下文"**= LLM 看到的相关信息 ≈ 用户全部上下文,但 context tokens 远小于窗口。

类比:操作系统的虚拟内存——应用"看到"的是完整的地址空间,但实际物理内存远小于此。

---

## 二、核心机制(5 层)

### 2.1 总览

```
┌─────────────────────────────────────────────┐
│            LLM Context Window                 │
│  ┌──────────────────────────────────────┐   │
│  │  L0: System Prompt(字节稳定,cache)     │   │  ← 静态
│  ├──────────────────────────────────────┤   │
│  │  L1: 关键摘要(对话/任务摘要)        │   │  ← 压缩
│  ├──────────────────────────────────────┤   │
│  │  L2: 当前任务相关 Beliefs             │   │  ← 检索
│  ├──────────────────────────────────────┤   │
│  │  L3: 用户查询                          │   │  ← 当前
│  └──────────────────────────────────────┘   │
│                                              │
│  ──────────── Context 边界 ─────────────     │
│                                              │
│  L4-7: 引用系统(不占 context tokens)         │
│  - 完整历史                                  │  ← 存储
│  - 完整 Beliefs                               │  ← 检索
│  - 完整文档                                   │  ← 按需
│  - 完整 KG                                    │  ← 摘要
└─────────────────────────────────────────────┘
```

### 2.2 关键 insight

**实际放进 context 的内容**:
- ✅ System prompt
- ✅ **压缩摘要**(不是原始)
- ✅ **检索到的相关 Belief**(不是全部)
- ✅ 当前 query

**通过引用访问,不占 context**:
- 完整对话历史
- 完整 Beliefs
- 完整文档
- 完整 KG

类比:**指针 vs 拷贝**。

---

## 三、压缩策略(4 级)

### 3.1 压缩级别

```python
class CompressionLevel(str, Enum):
    """压缩级别。"""
    
    NONE = 'none'                                  # 原文(~1x)
    LIGHT = 'light'                                # 轻度(~0.5x)
    MEDIUM = 'medium'                              # 中度(~0.2x)
    AGGRESSIVE = 'aggressive'                      # 激进(~0.05x)
```

### 3.2 智能压缩器

```python
class V7SmartCompressor:
    """v7 智能压缩器。"""
    
    async def compress(
        self,
        content: str,
        target_tokens: int,
        level: CompressionLevel | None = None,
    ) -> CompressedContent:
        """智能压缩到目标 tokens。"""
        
        # 1. 估算当前 tokens
        current_tokens = count_tokens(content)
        
        # 2. 自动选择级别
        if level is None:
            level = self._choose_level(current_tokens, target_tokens)
        
        # 3. 应用压缩策略
        if level == CompressionLevel.NONE:
            return CompressedContent(text=content, ratio=1.0)
        
        elif level == CompressionLevel.LIGHT:
            return await self._light_compress(content, target_tokens)
        
        elif level == CompressionLevel.MEDIUM:
            return await self._medium_compress(content, target_tokens)
        
        elif level == CompressionLevel.AGGRESSIVE:
            return await self._aggressive_compress(content, target_tokens)
    
    async def _light_compress(
        self,
        content: str,
        target_tokens: int,
    ) -> CompressedContent:
        """轻度压缩(去冗余 + 关键句提取)。"""
        
        # 1. 去重
        deduped = self._deduplicate_sentences(content)
        
        # 2. 提取关键句
        key_sentences = await self._extract_key_sentences(deduped)
        
        # 3. 拼接
        result = '\n'.join(key_sentences)
        
        return CompressedContent(
            text=result,
            ratio=len(result) / len(content),
            method='light',
        )
    
    async def _medium_compress(
        self,
        content: str,
        target_tokens: int,
    ) -> CompressedContent:
        """中度压缩(LLM 摘要)。"""
        
        prompt = MEDIUM_COMPRESS_PROMPT.format(
            content=content,
            target_tokens=target_tokens,
        )
        
        summary = await llm.generate(prompt, model='haiku')         # 用便宜 model
        
        return CompressedContent(
            text=summary,
            ratio=len(summary) / len(content),
            method='medium_llm',
        )
    
    async def _aggressive_compress(
        self,
        content: str,
        target_tokens: int,
    ) -> CompressedContent:
        """激进压缩(结构化提取 + 实体链接)。"""
        
        # 1. 提取实体 + 关系
        entities = await self._extract_entities(content)
        relations = await self._extract_relations(entities)
        
        # 2. 提取决策 / 行动
        decisions = await self._extract_decisions(content)
        
        # 3. 关键事实
        facts = await self._extract_facts(content)
        
        # 4. 构造压缩表示
        compressed = self._build_structured_summary(entities, relations, decisions, facts)
        
        return CompressedContent(
            text=compressed,
            ratio=len(compressed) / len(content),
            method='aggressive_structured',
            structured={
                'entities': entities,
                'relations': relations,
                'decisions': decisions,
                'facts': facts,
            },
        )
```

### 3.3 T-6 质量保证

```python
class V7CompactionQualityValidator:
    """压缩质量验证(对应 T-6)。"""
    
    async def validate(
        self,
        original: str,
        compressed: CompressedContent,
    ) -> QualityReport:
        """验证压缩后信息保留率 ≥ 0.95。"""
        
        # 1. 提取原文中关键事实
        original_facts = await self._extract_facts(original)
        
        # 2. 检查压缩后是否保留
        preserved_facts = await self._extract_facts(compressed.text)
        
        # 3. 计算保留率
        preserved_count = sum(
            1 for f in original_facts
            if any(self._is_similar(f, p) for p in preserved_facts)
        )
        retention_rate = preserved_count / max(len(original_facts), 1)
        
        # 4. LLM 评判
        llm_score = await self._llm_judge(original, compressed)
        
        # 综合
        overall = (retention_rate + llm_score) / 2
        
        if overall < 0.95:
            # 升级 model 重试
            return QualityReport(
                pass=False,
                score=overall,
                recommend_upgrade=True,
            )
        
        return QualityReport(pass=True, score=overall)
```

---

## 四、引用系统

### 4.1 引用而非重复

```python
class V7ReferenceSystem:
    """v7 引用系统(用引用代替重复内容)。"""
    
    async def resolve(
        self,
        summary: str,
        original_content: str,
        context_window: ContextWindow,
    ) -> str:
        """将摘要中的引用展开为完整内容(按需)。"""
        
        # 解析摘要中的 [REF:xxx] 标记
        refs = self._extract_refs(summary)
        
        # 按需加载
        resolved_text = summary
        for ref in refs:
            if ref.priority >= self.PRIORITY_THRESHOLD:
                content = await self._load_full(ref)
                resolved_text = self._replace_ref(resolved_text, ref, content)
        
        return resolved_text
    
    def _extract_refs(self, text: str) -> list[Reference]:
        """从文本中提取 [REF:xxx] 标记。"""
        
        pattern = r'\[REF:(\w+):(\w+)\]'
        matches = re.findall(pattern, text)
        
        return [
            Reference(
                type=m[0],                              # belief / document / episode / etc.
                id=m[1],
                priority=self._compute_priority(m),
            )
            for m in matches
        ]
```

### 4.2 引用 vs 完整内容

```python
# 示例:摘要(短)
"""
User 偏好:简洁回复(Python)。
[REF:belief:b_001]
Project 用 TypeScript + React。[REF:fact:p_tech_stack]
"""

# vs 完整内容(长)
"""
- 用户偏好(置信度 0.95,source=user_stated):
  * 简洁回复
  * Python 优先
  * 不喜欢冗长
- 项目技术栈(置信度 1.0,source=agent_observed):
  * TypeScript 5.x
  * React 18.x
  * Webpack 5
  * ...
"""
```

**效果**:
- 摘要:~50 tokens(满足上下文限制)
- 完整:~500 tokens(按需展开)

---

## 五、按需加载

### 5.1 Lazy Loader

```python
class V7LazyLoader:
    """v7 按需加载器。"""
    
    async def load_if_needed(
        self,
        reference: Reference,
        trigger: str,
    ) -> str | None:
        """根据 trigger 决定是否加载。"""
        
        # 1. 判断 trigger
        if not self._should_load(reference, trigger):
            return None
        
        # 2. 加载
        return await self._load_full(reference)
    
    def _should_load(self, reference: Reference, trigger: str) -> bool:
        """是否应该加载?"""
        
        # 用户明确提到 → 加载
        if reference.id in trigger:
            return True
        
        # LLM 表示需要 → 加载
        if reference.id in self._extract_mentioned_ids(trigger):
            return True
        
        # 高 importance + 用户查询相关 → 加载
        if reference.importance > 0.8 and self._is_relevant(reference, trigger):
            return True
        
        # 否则不加载
        return False
```

### 5.2 文档按章节加载

```python
class DocumentChapterLoader:
    """文档按章节懒加载。"""
    
    async def load_relevant_chapters(
        self,
        document: Document,
        query: str,
    ) -> str:
        """加载文档的相关章节。"""
        
        # 1. 索引章节
        if not document.chapter_index:
            document.chapter_index = await self._build_chapter_index(document)
        
        # 2. 找相关章节
        relevant_chapters = await self._rank_chapters(document, query)
        
        # 3. 只加载 top-k
        top_chapters = relevant_chapters[:3]
        
        # 4. 拼接
        return '\n\n'.join(c.content for c in top_chapters)
```

---

## 六、Token 预算分配

### 6.1 自适应分配

```python
class V7TokenBudgetAllocator:
    """v7 Token 预算分配器。"""
    
    DEFAULT_BUDGET = {
        'system_prompt': 8000,        # 4% of 200K
        'context_summary': 20000,    # 10%
        'relevant_beliefs': 10000,    # 5%
        'relevant_constraints': 5000, # 2.5%
        'relevant_skills': 5000,     # 2.5%
        'recent_messages': 50000,    # 25%
        'compaction_summary': 30000, # 15%
        'tool_results': 30000,      # 15%
        'output_reserve': 8000,      # 4%
        # 引用 + 索引:不占
    }
    
    async def allocate(
        self,
        goal: Goal,
        operation: Operation,
    ) -> TokenAllocation:
        """自适应分配。"""
        
        budget = dict(self.DEFAULT_BUDGET)
        
        # 1. 任务复杂度
        if goal.complexity == 'high':
            budget['relevant_beliefs'] += 5000
            budget['relevant_constraints'] += 3000
            budget['compaction_summary'] += 10000
        
        # 2. 操作类型
        if operation.type == 'complex_reasoning':
            budget['recent_messages'] += 20000
        
        # 3. 总和检查
        total = sum(budget.values())
        if total > self.MAX_TOKENS:
            # 按比例缩减
            scale = self.MAX_TOKENS / total
            budget = {k: int(v * scale) for k, v in budget.items()}
        
        return TokenAllocation(budget=budget)
```

### 6.2 动态调整

```python
class V7DynamicContextAdjuster:
    """动态上下文调整(基于操作中累积)。"""
    
    async def adjust(
        self,
        current_state: ContextState,
        budget: TokenAllocation,
        recent_observations: list[Observation],
    ) -> TokenAllocation:
        """基于实际情况调整。"""
        
        # 1. 累积的 observation 占用了多少?
        obs_tokens = sum(count_tokens(o.content) for o in recent_observations)
        
        # 2. 如果 observation 占太多,缩减其他
        if obs_tokens > budget['recent_messages']:
            # 触发更早 compaction
            await self.compressor.compress_recent_observations(
                recent_observations,
                target_tokens=budget['recent_messages'],
            )
        
        return budget
```

---

## 七、Cache 优化

### 7.1 I-4 Cache Sacred(强化)

```python
class V7CacheOptimizer:
    """v7 Cache 优化器。"""
    
    async def optimize_for_cache(
        self,
        prompt: Prompt,
    ) -> OptimizedPrompt:
        """优化 prompt 以最大化 cache hit。"""
    
        # 1. System prompt 字节稳定(已有)
        # 2. 动态内容必须走 user message(已有)
        
        # 3. 进一步:避免在 user message 中动态内容影响 cache
        #    因为 cache key 是 prefix,user message 前缀变 → cache miss
        
        optimized = OptimizedPrompt(
            system_prompt=prompt.system_prompt,           # 不变
            messages=[
                # 1. 第一个 user message(总是 cache miss,因为每次 query 不同)
                Message(role='user', content=query),
                
                # 2. 之后的 dynamic content 用独立 message(不破坏 cache)
                #    通过占位符引用
            ],
        )
        
        return optimized
```

### 7.2 Cache Hit Rate 优化策略

```python
class V7CacheStrategy:
    """v7 Cache 策略(目标:hit rate ≥ 90%)。"""
    
    async def optimize(self):
        strategies = [
            'system_prompt_byte_stable',                # I-4 核心
            'dynamic_content_in_user_message',          # 不破坏 cache
            'compaction_preserves_constraints',          # I-12
            'toolset_stable_per_session',                 # 不切换 tool
            'examples_in_user_message_fork',              # examples 隔离
            'no_random_ids_in_prefix',                   # 不放随机 ID
        ]
        
        # 应用所有策略
        for s in strategies:
            await self._apply(s)
        
        # 监控
        hit_rate = await self._measure_hit_rate()
        return hit_rate
```

---

## 八、Mem0 Token Efficiency 借鉴

### 8.1 Mem0 关键算法

来源:Mem0 README(April 2026 algorithm)

```
新算法(2026-04):
- 单遍 ADD-only 提取(一次 LLM 调用)
- 7K tokens(对比 full history 几百万 tokens)
- 91.6 LoCoMo, 94.8 LongMemEval
- 0.88s p50 latency
```

### 8.2 v7 实现借鉴

```python
class V7Mem0InspiredRetriever:
    """v7 借鉴 Mem0 的 token-efficient retrieval。"""
    
    async def retrieve(
        self,
        query: str,
        session: Session,
        max_tokens: int = 7000,                       # 借鉴 Mem0 目标
    ) -> RetrievalResult:
        """token-efficient retrieval。"""
        
        # 借鉴 1: 单遍提取,no UPDATE/DELETE
        # 借鉴 2: Agent-generated facts first-class
        
        # 借鉴 3: Entity linking
        entities = await self._extract_query_entities(query)
        entity_memories = await self._entity_search(entities, limit=20)
        
        # 借鉴 4: Multi-signal retrieval
        semantic_results = await self._semantic_search(query, limit=10)
        bm25_results = await self._bm25_search(query, limit=10)
        entity_results = await self._entity_link_search(entities, limit=10)
        
        # RRF 融合
        combined = reciprocal_rank_fusion(
            semantic_results,
            bm25_results,
            entity_results,
            k=60,
        )
        
        # 借鉴 5: Temporal reasoning
        # 区分 current / past / future
        now = utcnow()
        ranked = []
        for memory in combined:
            recency = self._recency_score(memory, now)
            ranked.append((memory, recency))
        ranked.sort(key=lambda x: x[1], reverse=True)
        
        # 限制 tokens(借鉴 Mem0 的 7K)
        result_tokens = 0
        selected = []
        for memory, _ in ranked:
            tokens = count_tokens(memory.content)
            if result_tokens + tokens > max_tokens:
                break
            selected.append(memory)
            result_tokens += tokens
        
        return RetrievalResult(
            memories=selected,
            total_tokens=result_tokens,
        )
```

---

## 九、Anthropic Context Engineering 集成

### 9.1 系统方法

Anthropic Context Engineering 原则:
1. **Just enough context**: 不要给太多,精准相关
2. **Structured notes**: 用结构化笔记(替代原始 transcript)
3. **Sub-agent architectures**: 子 agent 在独立 context 工作
4. **Just-in-time retrieval**: 按需加载

### 9.2 v7 实施

```python
class V7ContextEngineer:
    """v7 Context Engineer(Anthropic 方法)。"""
    
    async def build_context(
        self,
        operation: Operation,
        goal: Goal,
    ) -> BuiltContext:
        """构建 context(应用 4 原则)。"""
    
        # 原则 1: Just enough
        # 只放当前 operation 真正需要的信息
        relevant = await self._find_relevant(operation, goal)
        
        # 原则 2: Structured notes
        # 用结构化 Belief(而非原始 transcript)
        notes = await self._build_structured_notes(relevant)
        
        # 原则 3: Sub-agent 隔离
        # 如果操作复杂,delegate 给 sub-agent(独立 context)
        if self._is_complex(operation):
            return await self._delegate_to_subagent(operation, goal)
        
        # 原则 4: Just-in-time retrieval
        # 初始 context 只放必要信息,其他按需加载
        just_in_time = await self._build_jit_context(notes, operation)
        
        return BuiltContext(
            system_prompt=just_in_time.system,
            messages=just_in_time.messages,
            references=just_in_time.references,         # 按需加载
        )
```

---

## 十、案例研究

### 10.1 案例:长对话(50 轮)→ 高效 context

**未优化**:
- 50 轮 messages × 平均 500 tokens = 25K tokens
- 占用 context 12.5%

**v7 优化后**:
- 最近 10 轮:5000 tokens(L1)
- 早期 40 轮摘要:2000 tokens(L2 Compaction)
- 相关 Beliefs:1000 tokens
- 相关 Skills:500 tokens
- **总计:~8500 tokens**(节省 66%)

### 10.2 案例:大文档(100 页)→ 按章节加载

**未优化**:
- 100 页 × 500 tokens = 50K tokens

**v7 优化后**:
- 章节索引:500 tokens(全部章节 + 标题)
- 相关章节(top 3):~6000 tokens
- **总计:~6500 tokens**(节省 87%)
- 用户问其他章节时:lazy load

### 10.3 案例:跨 session 上下文延续

**场景**:用户 2 周前问过类似问题

**未优化**:
- 没有 cross-session 记忆 → 重复

**v7 优化后**:
- L2 Project 检索 → 找到相关历史 Belief
- L3 Individual 检索 → 找到用户偏好
- **总计:~2000 tokens**,高度相关

---

## 十一、监控与度量

```python
class V7ContextMetrics:
    """v7 Context 监控指标。"""
    
    # 容量
    avg_context_tokens: float                       # 平均 tokens
    p99_context_tokens: int
    max_context_tokens: int
    
    # Cache
    cache_hit_rate: float                          # ≥ 90%
    cache_miss_rate: float
    avg_cache_hit_size: int
    
    # 检索效率
    avg_retrieval_tokens: int                     # 借鉴 Mem0:7K
    avg_retrieval_latency_ms: float
    
    # 质量
    recall_at_k: float                            # 检索质量
    precision_at_k: float
    
    # 节省
    compression_ratio: float                      # 原始 → 压缩后
    reference_usage_rate: float                   # 引用被实际加载的频率
```

---

## 十二、与其他不变量集成

| 不变量 | 关系 |
|--------|------|
| I-2 每步 Observation | 压缩来源 |
| I-4 Cache Sacred | 核心目标 |
| I-12 Constraint Propagation | 压缩时保留 |
| T-6 Compaction Correctness | 质量保证 |

---

## 十三、与其他文档集成

| 文档 | 集成 |
|------|------|
| [40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) | 5 层记忆 → context 来源 |
| [41_CONTEXT_ENGINEERING.md](./41_CONTEXT_ENGINEERING.md) | v6 基础 |
| [160_HIERARCHICAL_MEMORY.md](./160_HIERARCHICAL_MEMORY.md) | 分层记忆 |
| [162_TASK_ORCHESTRATION.md](./162_TASK_ORCHESTRATION.md) | 任务编排 |

---

## 十四、反思

**反思 1**:"无限"不是真无限
- LLM window 仍是有限
- v7 "近似无限"= 压缩 + 引用 + 按需加载

**反思 2**:压缩 vs 准确性
- 过度压缩会丢失信息
- v7 用 T-6 质量保证(≥ 95% 保留)

**反思 3**:Cache 是关键
- I-4 Cache Sacred 是最大杠杆
- v7 字节稳定 + 引用 → 高 hit rate

**反思 4**:Mem0 token-efficiency 是关键 insight
- 7K tokens 处理 1M history
- v7 借鉴,目标同样

**反思 5**:sub-agent 是 context 隔离利器
- v7 Supervisor + Subagent 天然支持

---

> **下一篇**:[162_TASK_ORCHESTRATION.md](./162_TASK_ORCHESTRATION.md) — 任务编排系统