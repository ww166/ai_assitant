# 07 · 学习闭环(Learning Loop)

> **v6 的真正独立价值地带之一**(继承 v5 §06)。
> 把 v5 4 类学习信号(概念框架)与 Hermes 工程实现(Curator / agent-created skill / sidecar telemetry)结合,补 Belief Bayesian 更新。
> Flue / Harness OSS / Anthropic 三范式都**没有**这一层,这是 v6 不被替代的理由。

---

## 一、为什么学习闭环是 v6 独立价值

### 1.1 横向对比

| 对比对象 | 学习闭环 |
|---------|---------|
| **Anthropic 三范式** | 无(Prompt/Harness/Loop Engineering 都不含学习) |
| **Harness OSS** | 无 |
| **Flue** | 无(skill 是用户写的 .md,git 管理) |
| **Hermes** | **有**(Curator / agent-curated skill / Honcho / FTS5 search) |
| **v5** | 设计:4 类学习信号(Skill / Reflection / Belief / Strategy) |

### 1.2 v6 决策

**继承 v5 的"4 类学习信号"概念框架** + **借鉴 Hermes 工程实现** + **新增 Belief Bayesian 更新**。

---

## 二、4 类学习信号(继承 v5)

```
任务执行
   ↓
┌──────────────────────────────────────────────┐
│ 4 类信号                                      │
│                                              │
│ 1. 成功信号  → 提炼 Skill                     │
│ 2. 失败信号  → 提炼 Reflection                │
│ 3. 异常信号  → 更新 Belief(Bayesian-like)    │
│ 4. 反馈信号  → 调整策略                       │
└──────────────────────────────────────────────┘
   ↓
Skill Library / Reflection Store / Belief Store
   ↓
下次决策时检索
```

### 2.1 与 v5 §06 的差异

| 项 | v5 §06 | v6 §07 |
|----|--------|--------|
| 4 类信号概念 | ✅ | ✅(继承) |
| Skill 自动提取 | ✅(LLM 提炼) | ✅(借 Hermes Curator 工程化) |
| Reflection 结构化 | ✅ | ✅(强化:必含 file:line evidence) |
| Belief 更新 | ✅(Bayesian) | ✅(强化:加 Hermes pinned + agent-only) |
| 反思有效性跟踪 | ✅ | ✅(强化:加 OTel cost-aware) |
| Skill 生命周期 | 设计中 | **实施**:借 Hermes Curator |
| sidecar telemetry | 无 | **新增**(借 Hermes H-LEARN-2) |
| Skill 备份 / rollback | 无 | **新增**(借 Hermes curator_backup) |
| Pinned 免疫 | 无 | **新增**(借 Hermes H-LEARN-4) |
| agent-only provenance | 无 | **新增**(借 Hermes H-LEARN-3) |

---

## 三、信号 1:成功 → Skill 提炼

### 3.1 触发

```python
@on_message(MessageType.GOAL_ACHIEVE)
async def on_goal_achieved(state: KernelState) -> None:
    if learner.should_extract_skill(state):
        await learner.extract_skill_async(state)  # 异步,不阻塞
```

### 3.2 启发式:何时值得提炼

```python
def should_extract_skill(state: KernelState) -> bool:
    return (
        state.goal.success_criteria_met
        and len(state.episode.key_actions) >= 3
        and not is_too_specific(state)              # 不依赖具体数据
        and not_already_covered(state.episode)       # 不重复
    )
```

### 3.3 LLM 提炼

```python
SKILL_EXTRACTION_PROMPT = """
Analyze this successful task episode and extract a reusable skill.

<episode>
{episode_summary}
</episode>

Extract:
1. trigger: When is this skill applicable?
2. preconditions: What beliefs / state required?
3. steps: Generalized step list (no specific data)
4. success_criteria: How to verify success
5. risks: Known failure modes

Output JSON matching SkillDraft schema.
"""

async def extract_skill_async(state: KernelState) -> Skill | None:
    draft = await llm_call(
        SKILL_EXTRACTION_PROMPT.format(episode_summary=summarize(state.episode)),
        schema=SkillDraft,
    )
    
    skill = Skill(
        id=ulid(),
        name=draft.name,
        applicable_when=draft.trigger,
        preconditions=draft.preconditions,
        steps=draft.steps,
        success_criteria=draft.success_criteria,
        # 元数据
        source='auto_extracted',
        provenance='agent',                        # 借 Hermes(Curator 只动这个)
        extraction_evidence=[state.episode.id],
        use_count=0,
        success_rate=None,
        last_used_at=None,
    )
    await skill_store.add(skill)
    await skill_usage.init(skill.id)
    return skill
```

### 3.4 提炼频率限制

避免 skill 库爆炸:
- 每个 session 最多提炼 1 个 skill
- 24h 内同类任务只提炼 1 次
- LLM-judge 验证("这个 skill 是否真的能独立运行")

---

## 四、信号 2:失败 → Reflection 提炼

### 4.1 触发

```python
@on_message(MessageType.GOAL_FAIL)
async def on_goal_failed(state: KernelState) -> None:
    reflection = await learner.extract_reflection(state)
    await reflection_store.add(reflection)
```

### 4.2 Reflection 结构(强化 v5)

```python
@dataclass(frozen=True)
class Reflection:
    id: ReflectionId
    episode_id: EpisodeId
    trigger: ReflectionTrigger              # failure | partial_success | unexpected_success | human_feedback
    
    # v5 字段(保留)
    what_happened: str
    what_expected: str
    discrepancy: str
    root_cause: str
    lesson: str
    generalization: str
    
    # v6 强化字段
    file_line_evidence: list[FileLineRef]   # 借 Flue F-ENG-5
    concrete_failure_mode: str | None
    violated_invariant: str | None
    
    # 治理
    applied_in_goal_ids: list[GoalId] = field(default_factory=list)
    effectiveness: float = 0.0              # 应用后是否真的改善
    pinned: bool = False                    # 用户可 pin
    provenance: Literal['agent', 'user'] = 'agent'
```

### 4.3 v6 新增:Reflection effectiveness 跟踪 + OTel cost

```python
async def track_reflection_effectiveness(
    reflection: Reflection,
    applied_to_goal: Goal,
    outcome: Outcome,
) -> None:
    if outcome.success:
        reflection.effectiveness = min(1.0, reflection.effectiveness + 0.1)
    else:
        reflection.effectiveness = max(0.0, reflection.effectiveness - 0.2)
    
    # OTel 追踪
    tracer.span_event('reflection.applied', {
        'reflection_id': reflection.id,
        'goal_id': applied_to_goal.id,
        'outcome': outcome.success,
        'effectiveness': reflection.effectiveness,
    })
    
    await reflection_store.update(reflection)
```

### 4.4 低 effectiveness 自动降权

```python
async def get_relevant_reflections(goal: Goal) -> list[Reflection]:
    candidates = await reflection_store.search(goal.description, top_k=20)
    # 按 effectiveness × 相似度 加权
    weighted = [(r, similarity(r, goal) * r.effectiveness) for r in candidates]
    return [r for r, score in sorted(weighted, key=lambda x: -x[1])[:5]]
```

---

## 五、信号 3:异常 → Belief 更新(Bayesian-like)

### 5.1 触发

```python
@on_message(MessageType.OBSERVATION_REPORT)
async def on_observation(obs: Observation) -> None:
    new_facts = await extract_facts(obs)
    for fact in new_facts:
        await update_belief_from_fact(fact, obs.id)
```

### 5.2 Bayesian-like 更新(继承 v5 §04.3)

```python
def update_confidence(old_belief: Belief, new_evidence: Evidence) -> float:
    eps = 1e-10
    log_odds_old = math.log(old_belief.confidence / (1 - old_belief.confidence + eps))
    log_odds_new = log_odds_old + new_evidence.support_strength
    return 1.0 / (1.0 + math.exp(-log_odds_new))


async def update_belief_from_fact(fact: Fact, obs_id: ObservationId) -> None:
    existing = await belief_store.find_similar(fact.claim)
    if existing:
        if existing.pinned and existing.provenance == 'user':
            # 不动用户 pin 的 belief(借 Hermes)
            return
        new_conf = update_confidence(existing, fact.evidence)
        await belief_store.update(
            existing.id,
            confidence=new_conf,
            evidence_refs=existing.evidence_refs + [obs_id],
            last_confirmed_at=datetime.utcnow(),
        )
    else:
        await belief_store.add(Belief(
            id=ulid(),
            claim=fact.claim,
            confidence=fact.initial_confidence,
            source=fact.source,
            provenance='agent',
            evidence_refs=[obs_id],
            ...
        ))
```

### 5.3 冲突检测(继承 v5)

```python
async def check_belief_conflict(new: Belief) -> Belief | None:
    similar = await belief_store.find_contradicting(new.claim)
    if similar and similar.confidence > 0.8:
        return similar  # 触发上层 conflict resolution
    return None
```

---

## 六、信号 4:反馈 → 策略调整

### 6.1 用户显式反馈

```python
@on_user_feedback
async def on_user_feedback(feedback: UserFeedback) -> None:
    if feedback.sentiment == 'negative':
        episode = await episode_store.get(feedback.episode_id)
        detailed_reflection = await llm_call(
            DETAILED_REFLECTION_PROMPT,
            input={'episode': episode, 'feedback': feedback},
        )
        await reflection_store.add(detailed_reflection)
    elif feedback.sentiment == 'positive':
        # 强化相关 skill
        for skill in episode.skills_used:
            await skill_usage.increment_success(skill.id)
```

### 6.2 隐式反馈(行为信号)

```python
async def detect_implicit_feedback(state: KernelState) -> None:
    # 例如:用户重复发同一指令 = 上次没做好
    # 用户立即关 session = 不满意
    # 用户后续继续问 = 满意
    ...
```

---

## 七、Curator(借 Hermes,详见 [04/§6.2](./04_context_memory.md))

```python
# v6/learning/curator.py
class Curator:
    """后台 skill 维护。详细设计见 04/§6.2。
    
    职责:
    - 周期性 review agent-created skill
    - stale → archive(永不删除)
    - backup + rollback
    """
    settings: CuratorSettings
    
    async def run_periodic(self):
        ...
```

---

## 八、Meta-Learning(继承 v5 §06.6)

### 8.1 Meta-Skill(模式识别)

当系统发现某类 reflection 反复出现 → 升级为 meta-skill:

```python
async def detect_meta_patterns(reflections: list[Reflection]) -> list[MetaSkill]:
    """例如:
    - "学新框架时,reflection 都说'应先看官方教程'" → meta-skill: "学习新框架"
    - "调试时,reflection 都说'应先看日志而非猜测'" → meta-skill: "调试流程"
    """
    clusters = cluster_by_pattern(reflections)
    meta_skills = []
    for cluster in clusters:
        if len(cluster) >= 3:
            meta = await llm_synthesize_meta_skill(cluster)
            meta_skills.append(meta)
    return meta_skills
```

### 8.2 Self-Improvement Loop

```
任务失败
  ↓
Reflection 提取
  ↓
Reflection 存储 + 索引
  ↓
新任务遇相似问题
  ↓
检索 reflection
  ↓
应用避免失败
  ↓
新方法成功
  ↓
提炼 Skill
  ↓
下次更高效
  ↓ (循环)
```

---

## 九、避免学习陷阱(继承 v5 §06.7)

### 9.1 错误信念固化

**对策**:
- 用户可手动 retract belief
- 定期 audit belief source(user_stated > observed > inferred)
- 未访问的 belief 衰减(Curator 等价物)

### 9.2 Skill 库爆炸

**对策**:
- 自动去重(相似度 > 0.8 合并)
- 自动抽象(N 个 specific 合并为 1 个 general)
- Curator stale 归档

### 9.3 反思不具操作性

**对策**:
- Reflection schema 强制 `generalization` + `concrete_failure_mode` 字段
- LLM-as-judge 评估反思质量

### 9.4 过度拟合历史

**对策**:
- 按"相似度 + 时效 + effectiveness"加权检索
- 新情境下 0 反思时不强制套用

### 9.5 学习成本爆炸(v6 新增)

**对策**(I-6):
- 每次 reflection / skill 提炼记 cost
- 月度报告 "学习成本 / 学习收益"
- 配置 `learning.budget_pct_of_total = 5%`,超过自动 disable

---

## 十、可测的涌现指标(继承 v5 §06.8)

```python
class EmergenceMetrics:
    """涌现可测的 5 个指标。"""
    
    async def compute(self, time_window: timedelta) -> dict:
        return {
            'task_success_rate_trend': self._success_rate_trend(time_window),
            'avg_steps_to_complete_trend': self._steps_trend(time_window),
            'reflection_hit_rate': self._reflection_hits(time_window),
            'skill_reuse_rate': self._skill_reuse(time_window),
            'human_escalation_rate': self._escalation_rate(time_window),
        }
```

详见 [13_evaluation_quality.md](./13_evaluation_quality.md)。

---

## 十一、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| 学习是否做 | 做 / 不做 / 借鉴 Hermes | **做** | v5 独立价值 |
| Reflection 必含 file:line | 必含 / 选 | **必含** | 借 Flue,提升质量 |
| Curator | 自实现 / 借 Hermes | **借 Hermes 设计** | 已经生产验证 |
| Belief Bayesian 简化版 | 完整 / 简化 | **简化**(log-odds) | 工程合理 |
| Meta-Skill | 实施 / Phase 5 | **Phase 5** | 先验证基础有效 |
| 学习预算 | 无 / 5% / 10% | **5%**(可配置) | 防失控 |

---

> 下一篇:[08_multi_agent.md](./08_multi_agent.md) — 多 agent 编排
