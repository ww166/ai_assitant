# 06 · 学习循环与涌现（Learning & Emergence）

> 智能**不**来自 LLM 的参数——**智能从学习循环中涌现**。
> 工业证据：Reflexion 91% HumanEval <sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>、Self-Refine +20% <sup>[已验证·官方](https://arxiv.org/abs/2303.17651)</sup>、Voyager 3.3× 物品/15.3× 速度 <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>。

---

## 一、核心信念

### 1.1 当前 LLM 系统的"学习"假象

v3 看似"学习"了，但只是：
- 写 episodic memory（事后记录）
- 检索相似 episode（事后查找）
- 改 prompt（人类手动）

**真正的学习 = 系统行为随时间变得更好，且无需人类干预**。

### 1.2 v5 的学习承诺

v5 系统在**不更新 LLM 权重**的情况下：
- 第 1 次做任务 X：成功率 60%
- 第 10 次做任务 X：成功率 90%
- 关键：**无人类干预**，纯系统内部循环

---

## 二、4 类学习信号

```
   Action 执行
      ↓
   ┌──────────────────────────────────────────┐
   │ 4 类信号                                  │
   │                                          │
   │ 1. 成功信号  → 提炼 Skill                  │
   │ 2. 失败信号  → 提炼 Reflection             │
   │ 3. 异常信号  → 更新 Belief                 │
   │ 4. 反馈信号  → 调整目标或策略              │
   └──────────────────────────────────────────┘
      ↓
   Skill Library / Reflection Store / Belief Store
      ↓
   下次决策时检索
```

### 2.1 成功信号 → Skill 提炼

借鉴 Voyager：每次成功执行 → 提炼为可复用 skill <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>。

```python
def extract_skill(episode: Episode) -> Skill | None:
    # 启发式：值得提炼的特征
    if not (episode.outcome == 'success' and len(episode.keyActions) >= 3):
        return None
    
    # 不能太具体（依赖特定数据）
    if is_too_specific(episode):
        return None
    
    # LLM 提炼
    skill_draft = llm_call(
        prompt=SKILL_EXTRACTION_PROMPT,
        input=episode,
        schema=SkillSchema,
    )
    
    return Skill(
        name=skill_draft.name,
        applicableWhen=skill_draft.trigger,
        steps=skill_draft.steps,
        successCriteria=skill_draft.criteria,
        source='auto_extracted',
        extractionEvidence=[episode.id],
    )
```

**关键设计**：
- **不是每次成功都提炼**（避免 skill 库爆炸）
- 只提炼"有通用价值"的
- 提炼后 LLM 验证（"这个 skill 是否真的能独立运行"）

### 2.2 失败信号 → Reflection 提炼

借鉴 Reflexion：失败不重试——**反思后**重试 <sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>。

```python
def extract_reflection(episode: Episode) -> Reflection | None:
    if episode.outcome == 'success':
        return None  # 成功不需要反思
    
    return Reflection(
        episodeId=episode.id,
        trigger='failure',
        whatHappened=summarize(episode),
        whatExpected=episode.goal.successCriteria,
        discrepancy=analyze_gap(episode),
        rootCause=llm_call(ROOT_CAUSE_PROMPT, episode),
        lesson=llm_call(LESSON_PROMPT, episode),
        generalization=llm_call(GENERALIZE_PROMPT, episode),
    )
```

**关键**：Reflection 的**质量**决定系统的学习质量。

### 2.3 异常信号 → Belief 更新

```python
def update_beliefs_from_episode(episode: Episode) -> BeliefUpdate:
    """从 episode 中提取 fact，更新世界模型"""
    facts = llm_call(
        prompt=FACT_EXTRACTION_PROMPT,
        input=episode,
        schema=List[Fact],
    )
    
    updates = []
    for fact in facts:
        existing = belief_store.find_matching(fact.claim)
        if existing:
            updates.append(BeliefUpdate(
                beliefId=existing.id,
                newConfidence=update_confidence(existing, fact),
                newEvidence=existing.evidenceRefs + [episode.id],
            ))
        else:
            updates.append(BeliefUpdate(
                new=Belief(claim=fact.claim, confidence=fact.initial_confidence, ...),
            ))
    
    return updates
```

### 2.4 反馈信号 → 策略调整

```python
def adjust_strategy_from_feedback(feedback: UserFeedback) -> None:
    """用户显式反馈（thumbs up/down、文字反馈）"""
    if feedback.sentiment == 'negative':
        # 找到相关 episode，提取详细 reflection
        episode = episodic_store.get(feedback.episodeId)
        detailed_reflection = llm_call(
            prompt=DETAILED_REFLECTION_PROMPT,
            input={'episode': episode, 'feedback': feedback},
        )
        belief_store.add(detailed_reflection)
    
    if feedback.sentiment == 'positive':
        # 强化相关 skill
        skill = skill_library.find_used_in(feedback.episodeId)
        skill.successCount += 1
```

---

## 三、Skill Library 的演化

### 3.1 借鉴 Voyager 3.3× 证据

Voyager 在 Minecraft 中通过**持续增长 skill library**实现：
- 3.3× 独特物品
- 2.3× 距离
- 15.3× 解锁科技树速度

关键不是"skill 多"——而是"skill 可组合"。"skills are temporally extended, interpretable, and **compositional**, which compounds the agent's abilities rapidly" <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>。

### 3.2 v5 的 Skill 组织

```
Skill Library
├── primitives/        # 原子 skill（用 Claude API 等）
│   ├── web.fetch
│   ├── web.search
│   ├── file.read
│   └── file.write
├── compositions/      # 组合 skill（用 primitives）
│   ├── research.summarize
│   │   = web.search + web.fetch + llm.summarize
│   ├── code.refactor
│   │   = file.read + llm.refactor + file.write + test.run
│   └── project.setup
│       = shell.git_init + file.write + ...
└── meta/              # 元 skill（管理其他 skill）
    ├── skill.compose       # 如何组合 skill
    ├── skill.refine        # 如何改进 skill
    └── skill.deprecate     # 如何淘汰 skill
```

**关键**：Skill 是**可组合**的——新 skill 可基于旧 skill 构建。这让能力"指数级"增长。

### 3.3 Skill 的生命周期

```
诞生:    auto_extracted (从成功 episode)
  ↓
试用:    used_count < 5 → 标"experimental"
  ↓
验证:    success_rate > 0.7 AND used_count > 5 → 标"stable"
  ↓
淘汰:    success_rate < 0.3 OR 30 天未用 → 标"deprecated"
  ↓
删除:    deprecated 90 天 → 移到 archive
```

### 3.4 避免 Skill 库爆炸

- **优先级**：use_count × success_rate
- **去重**：相似 skill 自动合并
- **抽象**：当 N 个相似 skill → 提炼更上层的"meta skill"

---

## 四、Reflection 的有效性

### 4.1 借鉴 Reflexion 的关键发现

Reflexion 论文关键数据 <sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>：
- HumanEval: 91% pass@1（vs GPT-4 基线 80%）
- 提升主要来自**反思 + 检索相似反思** 的组合
- 纯反思不够，需要**结构化反思**（不是"这个不对"而是"这个不对，因为 X，下次应该 Y"）

### 4.2 v5 的 Reflection 质量保证

不是所有反思都有效。v5 跟踪反思的 effectiveness：

```python
class Reflection:
    # ...
    appliedInGoalIds: list[GoalId]      # 哪些 goal 用过这个反思
    effectiveness: float                 # 用了之后是否真的改善（0-1）
    
    def update_effectiveness(self, outcome: 'success' | 'failure'):
        if outcome == 'success':
            self.effectiveness = min(1.0, self.effectiveness + 0.1)
        else:
            self.effectiveness = max(0.0, self.effectiveness - 0.2)
```

**关键**：低 effectiveness 的反思自动降权——让 system 学会"什么反思值得信"。

### 4.3 反思的形式化

借鉴 Self-Refine：feedback 必须**可操作** <sup>[已验证·官方](https://arxiv.org/abs/2303.17651)</sup>。

```yaml
# ❌ 差的反思
reflection: "结果不好"
# 没用——下次还是不知道怎么做

# ✅ 好的反思（v5 要求）
reflection:
  what_happened: "我先 grep 了所有匹配，然后逐一检查，最后统计"
  what_expected: "我应该先看所有匹配的整体分布，再决定检查策略"
  root_cause: "我没考虑总样本数，先逐一检查是低效的"
  lesson: "搜索类任务先看分布再行动"
  generalization: "任何统计/计数任务，先了解总量再决定策略"
```

---

## 五、Belief 演化（知识更新）

### 5.1 Bayesian-like 置信度更新

```python
def update_confidence(belief: Belief, new_evidence: Evidence) -> float:
    """
    简化版 Bayesian 更新。
    - 支持证据：confidence 上升
    - 反对证据：confidence 下降
    - 强证据 > 弱证据
    - 用户陈述 > 观察
    """
    log_odds_old = log(belief.confidence / (1 - belief.confidence + 1e-10))
    log_odds_new = log_odds_old + new_evidence.log_likelihood_ratio
    return 1 / (1 + exp(-log_odds_new))
```

**5.2 Belief 演化的具体例子**

```
T0: 用户初次对话
  → 新 belief: "用户可能说中文" (confidence: 0.5, source: prior)
T1: 用户用中文提问
  → observation: 用户用中文
  → belief update: confidence 0.5 → 0.7
T2: 用户用中文 5 次
  → belief update: confidence 0.7 → 0.95
T3: 用户突然用英文
  → observation: 用户用英文
  → 不立即覆盖
  → belief update: confidence 0.95 → 0.85
  → 加新 belief: "用户在某些场景下用英文" (confidence: 0.4)
T4: 用户解释"我在练习英文"
  → user_stated: 用户在练习英文
  → 新 belief 升级: confidence 0.4 → 0.95
  → 原"用户偏好中文"维持
  → 系统有 2 个 belief 共存，根据 context 选择
```

### 5.3 Belief 冲突处理

借鉴认知科学：人脑允许"矛盾信念"共存（cognition 心理学：认知失调），但会在行动时加权。

```python
def get_active_beliefs(goal: Goal) -> Belief[]:
    """根据 goal context 检索相关 belief，加权"""
    candidates = belief_store.search(goal.context, top_k=20)
    
    # 加权：与 goal 相关性 × confidence × 时效
    weighted = []
    for b in candidates:
        relevance = compute_relevance(b, goal)
        recency = compute_recency(b)
        weight = relevance * b.confidence * recency
        weighted.append((b, weight))
    
    # 返回 top-k（按 weight）
    return sorted(weighted, key=lambda x: -x[1])[:10]
```

---

## 六、Meta-Learning（学习如何学习）

### 6.1 借鉴 MAML 的精神

MAML (Finn et al, 2017) 核心："train the model to be **easy to fine-tune**" <sup>[已验证·官方](https://arxiv.org/abs/1703.03400)</sup>。

v5 不更新 LLM 权重，但**可**让系统"更容易被新情境 fine-tune"：
- 更结构化的 belief → 更易迁移
- 更清晰的 reflection → 更易复用
- 更通用的 skill → 更易组合

### 6.2 Meta-Skill（元技能）

当系统发现某类反思**反复出现**时，升级为 meta-skill：

```
Episode N: "学 React" 失败
  → reflection: "应该先看官方教程"

Episode N+1: "学 Vue" 失败
  → reflection: "应该先看官方教程"

Meta-pattern detected!
  → meta_skill: "学习新框架"
    适用条件: 任何 "学新 X"
    步骤:
      1. 找官方入门教程
      2. 跑通 hello world
      3. 找一个小型实战项目
      4. 对比 1-2 个替代方案
```

**关键**：Meta-skill 让"学新东西"这件事本身可复用——这是"学习如何学习"。

### 6.3 Self-Improvement Loop

```
任务失败
  ↓
反思提取
  ↓
反思存储
  ↓
新任务遇到相似问题
  ↓
检索反思 → 避免重蹈覆辙
  ↓
新方法成功
  ↓
提炼为 Skill
  ↓
下次更高效
  ↓
（循环）
```

这就是 **emergence**——智能不来自某个单点，而来自这个循环**的不断运转**。

---

## 七、避免学习陷阱

### 7.1 陷阱 1: 错误信念固化

如果一个错误 belief 被反复强化，会变得"自信"。

**对策**：
- 人类可手动 retract 任何 belief
- 定期 audit belief source（user_stated > observed > inferred）
- "遗忘机制"：未被访问的 belief 衰减 confidence

### 7.2 陷阱 2: Skill 库爆炸

太多相似 skill 难维护。

**对策**：
- 自动去重（相似度 > 0.8 → 合并）
- 自动抽象（多个 specific skill → 一个 general skill）
- 优先级排序（use_count × success_rate）

### 7.3 陷阱 3: 反思不具操作性

"结果不好" 之类反思没用。

**对策**：
- 反思必须包含"下次应该"（actionable）
- Reflection schema 强制要求 generalization 字段
- LLM-as-judge 评估反思质量

### 7.4 陷阱 4: 过度拟合历史

太多历史经验 → 新情境难以适配。

**对策**：
- 按"相似度 + 时效"加权检索
- 新情境下 0 反思时，**不**强制套用
- 保留"无经验"路径

---

## 八、涌现指标

### 8.1 v5 可测量的涌现指标

| 指标 | 含义 | 测量 |
|------|------|------|
| **任务成功率提升** | 重复任务的成功率随时间变化 | 跟踪每个 goal 的 outcome |
| **平均步数下降** | 重复任务的完成步数 | 跟踪 plan 长度 |
| **反思命中率** | 检索反思后避免失败的比例 | 反思应用 vs 失败 |
| **Skill 复用率** | Skill 被调用的频次 | skill.use_count |
| **人类介入率** | 需要人类 escalate 的比例 | escalation 计数 |

### 8.2 涌现的"曲线"

```
Time →
     能力
      ↑
      │           ___________
      │          /
      │         / ← 后期：skill 库 + 反思成熟
      │        /
      │       / ← 中期：开始有 reflection
      │      /
      │     / ← 初期：trial-and-error
      │____/
      └──────────────────────
       Time → (天/月)
```

**关键**：早期投入大，**但**后期能力快速涌现（指数/对数增长）。

---

## 九、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 学习内容 | 写 episodic memory | Skill + Reflection + Belief 三件套 |
| 学习来源 | 事后记录 | 实时反思 + 异步提炼 |
| 检索方式 | 按相似度 | 按相似度 × 时效 × 重要性 |
| Skill 库 | 无 | 自动提取 + 元 skill |
| 反思质量 | 隐式 | 强制结构化 + effectiveness 跟踪 |
| 涌现能力 | 无 | 设计上鼓励（4 类学习信号） |

---

> 下一篇：[07_human_loop.md](./07_human_loop.md) — 人类在环
