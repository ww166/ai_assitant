# 41 · Context Engineering v7

> v7 Context Engineering = Context 构造 + Compaction + 注入策略 + I-12 强制约束保留。

---

## 一、Context 生命周期

```
LLM call context:
- L0: System Prompt(byte-stable)
- L1: 最近 N tokens messages
- L2: Compaction Summary(老消息)
- L3: 动态 belief prefix
- L4: 动态 constraint prefix

每 Operation 重组:
1. 计算 tokens
2. 若超 threshold → compact
3. 注入动态内容
4. 构造 LLM 请求
```

---

## 二、Token 预算管理

### 2.1 各层预算

```python
class ContextTokenBudget:
    """v7 Token 预算。"""
    
    # 总预算 = LLM context window
    total_budget: int = 200_000                   # Claude Sonnet
    
    # L0 不可压缩
    l0_system: int = 8_000
    
    # L1 可截断
    l1_recent_messages: int = 50_000
    
    # L2 摘要(占空间小)
    l2_summary: int = 20_000
    
    # L3/L4 动态注入
    l3_dynamic: int = 10_000
    
    # 预留 output
    l5_output_reserve: int = 8_000
    
    # 触发 Compaction 阈值
    compaction_threshold: int = 170_000            # 85%
    
    @property
    def headroom(self) -> int:
        return self.total_budget - self.compaction_threshold
```

### 2.2 动态预算

```python
def derive_compaction_defaults(model: str) -> ContextTokenBudget:
    """根据模型动态调整(借 Flue)。"""
    
    meta = MODEL_METADATA[model]
    
    return ContextTokenBudget(
        total_budget=meta.context_window,
        l0_system=int(meta.context_window * 0.04),
        l1_recent_messages=int(meta.context_window * 0.25),
        l2_summary=int(meta.context_window * 0.10),
        l3_dynamic=int(meta.context_window * 0.05),
        l5_output_reserve=int(meta.context_window * 0.04),
        compaction_threshold=int(meta.context_window * 0.85),
    )
```

---

## 三、Compaction 算法(T-6)

### 3.1 双触发

```python
class CompactionTrigger:
    """v7 Compaction 触发器。"""
    
    @staticmethod
    def should_threshold(messages: list[Message], budget: ContextTokenBudget) -> bool:
        """Token 超 threshold?"""
        total = count_tokens(messages)
        return total > budget.compaction_threshold
    
    @staticmethod
    def should_overflow(error: LLMError) -> bool:
        """LLM 返回 overflow?"""
        return error.code == 'LLM_CONTEXT_OVERFLOW'
```

### 3.2 Compact 算法

```python
async def compact_v7(
    session: Session,
    messages: list[Message],
    budget: ContextTokenBudget,
) -> list[Message]:
    """v7 Compaction。"""
    
    # 1. 锁定 system prompt(I-4)
    new_messages = [messages[0]]
    
    # 2. 计算保留点
    keep_recent_tokens = budget.l1_recent_messages
    cutoff_idx = compute_cutoff_for_keep_recent(messages, keep_recent_tokens)
    
    # 3. 摘要老段
    old_segment = messages[1:cutoff_idx]
    summary = await summarize_with_validation(old_segment)
    
    # 4. 用 summary 替换(保留 alternation)
    new_messages.append(UserMessage(
        content=f"<conversation_summary>\n{summary}\n</conversation_summary>"
    ))
    
    # 5. 追加最近段(处理 alternation)
    recent = messages[cutoff_idx:]
    new_messages = enforce_alternation(new_messages, recent)
    
    # 6. v7 关键:约束保留(I-12)
    new_messages = await preserve_active_constraints(session, new_messages)
    
    # 7. v7 关键:Belief 保留
    new_messages = await preserve_active_beliefs(session, new_messages)
    
    # 8. v7 关键:关键决策保留
    new_messages = await preserve_key_decisions(session, new_messages)
    
    # 9. 校验
    assert_cache_safe(new_messages, session)
    
    return new_messages
```

### 3.3 摘要质量验证(T-6)

```python
async def summarize_with_validation(
    messages: list[Message],
    summarizer_model: str = 'haiku',
) -> str:
    """带质量验证的摘要。"""
    
    max_attempts = 3
    
    for attempt in range(max_attempts):
        # 摘要
        summary = await llm.generate(
            build_summarize_prompt(messages),
            model=summarizer_model if attempt < 2 else 'sonnet',  # 升级
        )
        
        # 验证
        quality = await evaluate_summary_quality(messages, summary)
        
        if quality >= 0.95:
            return summary
        
        log.warning(f'compaction quality {quality} < 0.95, attempt {attempt}')
    
    raise CompactionQualityError('failed to reach quality 0.95')
```

---

## 四、动态注入

### 4.1 Belief 注入(Operation-dynamic)

```python
async def inject_beliefs(
    user_message: UserMessage,
    relevant_beliefs: list[Belief],
) -> UserMessage:
    """v7 Belief 注入 user message(不破 I-4 cache)。"""
    
    if not relevant_beliefs:
        return user_message
    
    belief_xml = "<active_beliefs>\n"
    for belief in relevant_beliefs[:20]:                      # top 20
        belief_xml += f"  <belief confidence={belief.confidence:.2f}>{belief.claim}</belief>\n"
    belief_xml += "</active_beliefs>\n\n"
    
    return UserMessage(content=belief_xml + user_message.content)
```

### 4.2 Constraint 注入

```python
async def inject_constraints(
    user_message: UserMessage,
    active_constraints: list[Constraint],
) -> UserMessage:
    """v7 约束注入(解决"约束遗忘")。"""
    
    if not active_constraints:
        return user_message
    
    constraint_xml = "<active_constraints>\n"
    for c in active_constraints[:10]:                          # top 10
        constraint_xml += f"  - [{c.type}] {c.description}\n"
        if c.formal:
            constraint_xml += f"    (formal: {c.formal})\n"
    constraint_xml += "</active_constraints>\n\n"
    
    return UserMessage(content=constraint_xml + user_message.content)
```

### 4.3 Few-shot Examples 注入

```python
async def inject_examples(
    user_message: UserMessage,
    query: str,
    skill_library: SkillLibrary,
    max_examples: int = 3,
) -> UserMessage:
    """Few-shot 注入。"""
    
    # 选相关 examples
    examples = await skill_library.search_examples(query, k=20)
    selected = maximal_marginal_relevance(examples, query, k=max_examples)
    
    if not selected:
        return user_message
    
    example_xml = "<examples>\n"
    for i, ex in enumerate(selected, 1):
        example_xml += f"  <example n={i}>\n"
        example_xml += f"    <input>{ex.input}</input>\n"
        example_xml += f"    <output>{ex.output}</output>\n"
        example_xml += f"  </example>\n"
    example_xml += "</examples>\n\n"
    
    return UserMessage(content=example_xml + user_message.content)
```

---

## 五、Context 检索

### 5.1 相关性检索

```python
class ContextRetriever:
    """v7 Context 检索。"""
    
    async def retrieve_relevant(
        self,
        query: str,
        session: Session,
        max_budget: int,
    ) -> RelevantContext:
        """检索相关 context。"""
        
        # 1. Belief 检索
        beliefs = await self.belief_store.search(query, k=10)
        
        # 2. Constraint 检索
        constraints = await self.constraint_store.search(query, k=5)
        
        # 3. Skill 检索
        skills = await self.skill_library.search(query, k=5)
        
        # 4. Episode 检索
        episodes = await self.episodic.search(query, k=3)
        
        # 5. Knowledge 检索
        knowledge = await self.knowledge.search(query, k=5)
        
        # 6. 排序 + 限预算
        ranked = self._rank_and_truncate(
            query=query,
            beliefs=beliefs,
            constraints=constraints,
            skills=skills,
            episodes=episodes,
            knowledge=knowledge,
            max_tokens=max_budget,
        )
        
        return RelevantContext(
            beliefs=ranked.beliefs,
            constraints=ranked.constraints,
            skills=ranked.skills,
            episodes=ranked.episodes,
            knowledge=ranked.knowledge,
        )
    
    def _rank_and_truncate(self, **kwargs) -> RankedContext:
        """排序 + 截断到预算。"""
        
        # 按 relevance 排序
        # 按 priority 加权
        # 截断到 max_tokens
        ...
```

---

## 六、Context 优化策略

### 6.1 Token 压缩

```python
class ContextCompressor:
    """v7 Context 压缩器。"""
    
    async def compress(self, messages: list[Message]) -> list[Message]:
        """多策略压缩。"""
        
        # 1. 重复消除
        messages = self._deduplicate(messages)
        
        # 2. 截断长 message
        messages = [self._truncate_long(m) for m in messages]
        
        # 3. 移除 metadata 噪音
        messages = [self._strip_noise(m) for m in messages]
        
        # 4. 摘要重复 tool call 结果
        messages = await self._summarize_duplicate_tool_results(messages)
        
        return messages
    
    def _truncate_long(self, message: Message) -> Message:
        """截断长 message(保留首尾)。"""
        
        max_content_tokens = 1000
        
        if count_tokens(message.content) <= max_content_tokens:
            return message
        
        # 保留前 60% + 后 40%
        truncated = self._head_tail_split(message.content, 0.6, 0.4)
        message.content += '\n\n[... truncated ...]'
        
        return message
```

### 6.2 选择性历史

```python
class SelectiveHistory:
    """v7 选择性历史。"""
    
    async def select_relevant_messages(
        self,
        messages: list[Message],
        query: str,
        k: int = 20,
    ) -> list[Message]:
        """只保留最相关的 k 条。"""
        
        # 向量化
        embeddings = await embed_batch([m.content for m in messages])
        
        # 查询向量
        query_embedding = await embed(query)
        
        # 相似度排序
        scores = cosine_similarity([query_embedding], embeddings)[0]
        
        # Top-k
        top_indices = np.argsort(scores)[-k:]
        
        # 保持顺序
        return [messages[i] for i in sorted(top_indices)]
```

---

## 七、Context Monitoring

```python
class ContextMonitor:
    """v7 Context 监控。"""
    
    async def monitor(self, session: Session) -> ContextMetrics:
        return ContextMetrics(
            total_tokens=count_tokens(session.history),
            budget_used_pct=count_tokens(session.history) / session.context_window,
            compaction_count=session.compaction_count,
            avg_message_length=np.mean([len(m.content) for m in session.history]),
            cache_hit_rate=session.cache_hit_rate,
        )
```

---

## 八、案例研究

### 8.1 案例:长对话管理

```
对话长度: 50 轮
Token 使用: 195K / 200K(97.5%)

触发 Compaction:
1. 保留 system prompt(L0,8K)
2. 保留最近 20 轮 messages(L1,50K)
3. 摘要前 30 轮(L2,20K)
4. 注入 active constraints(I-12)
5. 注入 active beliefs(L3,10K)
6. 预留 output(L5,8K)

结果: 96K tokens,远低于 200K,留有空间
```

### 8.2 案例:约束保留

```
Active constraints:
- "response length < 500"
- "use TypeScript"
- "no external API calls"

经过 Compaction 后:
- 上述约束仍在 system prompt(L0)或 user message prefix(L3)
- LLM 仍受约束
- I-12 强制
```

---

## 九、与其他不变量集成

| 不变量 | Context 关系 |
|--------|------------|
| I-4 Cache Sacred | system prompt 字节稳定 |
| I-12 Propagation | constraints 必保留 |

---

## 十、反思

**反思 1**:压缩质量
- 经验值 ≥ 95%
- v7 用 LLM-as-judge 验证

**反思 2**:动态注入顺序
- L3 → L4 → user query
- 影响 LLM 注意力

**反思 3**:性能
- 检索 + 注入有开销
- v7 用 caching

**反思 4**:与 Few-shot 平衡
- Few-shot 占 token
- v7 限制 max_examples=3

---

> **下一篇**:[42_BELIEF_STORE.md](./42_BELIEF_STORE.md) — Belief Store 详细