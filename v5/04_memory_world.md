# 04 · 世界模型与记忆（World Model & Memory）

> 当前 LLM 的核心缺陷：**没有持久的世界模型**。每次对话从空白开始，决策只能基于上下文窗口。
> v5 用 **3 层记忆 + 显式 Belief** 让系统有"持续的认知"。
> 借鉴 Voyager 技能库 <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup> + Reflexion 反思存储 <sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>。

---

## 一、为什么需要独立的世界模型

### 1.1 当前 LLM 的"世界"

LLM 在每次对话中只有两类信息：
1. **context window**（有限，几万到几十万 token）
2. **RAG 检索结果**（按 query 取回，临时）

问题：
- 上下文窗满 → 丢失早期信息
- RAG 不查 → 不知道有什么
- **没有任何"持续的状态"** 跨对话存在
- **没有"我相信什么"的概念**——LLM 不会说"我对此不确定"

### 1.2 v5 的方案：显式世界模型

```
          ┌─────────────────────────────────────┐
          │       BELIEF STORE（信念库）          │
          │   持续、可查询、可编辑、可追溯           │
          │   "用户偏好中文"（confidence: 0.9）  │
          │   "项目用 React"（confidence: 0.7）  │
          │   "晚上 8 点后不打扰"（0.95）        │
          └─────────────────────────────────────┘
                          ▲
                          │ update/query
                          │
   ┌──────────────────────┴──────────────────────┐
   │          KERNEL / AGENTS                     │
   │   决策时：query(BELIEF)                       │
   │   观察后：update(BELIEF, observation)        │
   │   反思时：consolidate(BELIEF)                 │
   └─────────────────────────────────────────────┘
```

**关键**：
- Belief 是**持久**的（重启不丢）
- Belief 是**可查询**的（"用户偏好什么？"）
- Belief 是**可编辑**的（人类可手动修正）
- Belief 是**可追溯**的（每条都有 evidence）

---

## 二、3 层记忆架构

### 2.1 L1: Working Memory（工作记忆）

**类比**：人脑的"意识焦点"。

```typescript
interface WorkingMemory {
  // 当前 focus
  currentGoalId: GoalId;
  currentPlanId: PlanId;
  currentBeliefSnapshot: BeliefId[];  // 当前相关的 belief 子集
  
  // 临时变量
  scratchpad: Record<string, any>;    // planner 用的中间状态
  attentionFocus: string[];           // LLM 当前"注意"的 5-9 件事（Miller 7±2）
  
  // 边界
  maxItems: 9;                         // Miller's Law 限制
  evictionPolicy: 'lru' | 'relevance';
}
```

**约束（来自 Miller 1956 经典工作记忆研究）** <sup>[已验证·官方](https://en.wikipedia.org/wiki/The_Magical_Number_Seven,_Plus_or_Minus_Two)</sup>：
- 容量 **7±2 项**（强制限制）
- 超限必须 evict 或 consolidate

### 2.2 L2: Episodic Memory（情景记忆）

**类比**：人脑的"自传体记忆"——我昨天做了什么。

```typescript
interface Episode {
  id: EpisodeId;
  // 时间
  timestamp: ISODate;
  // 上下文
  goalId: GoalId;
  threadId: string;
  // 摘要
  summary: string;                    // "清理下载文件夹，按类型分组"
  // 关键事件
  keyActions: ActionSummary[];        // 重要的 3-5 个动作
  outcome: 'success' | 'partial' | 'failure';
  // 反思
  reflection?: Reflection;            // v5 §3.6
  // 索引
  embedding: Vector;                  // 用于相似检索
  importance: number;                 // 0-1，决定是否保留
  tags: string[];
}
```

**写入策略**：
- 每个 goal 完成后 → 写一个 episode
- 重要中间状态变化 → 增量写
- importance 低的 → 定期清理

**检索**：
- 相似 query → 找相似 episode
- 时间窗口 → 找最近 episode
- 标签 → 精确过滤

### 2.3 L3: World Model（世界模型 / 长期知识）

**类比**：人脑的"语义记忆"——世界是怎样的、规则是什么。

```typescript
interface Belief {
  id: BeliefId;
  claim: string;                       // 事实陈述
  // 元数据
  confidence: number;                  // 0-1
  source: 'user_stated' | 'observed' | 'inferred' | 'external_doc';
  // 证据
  evidenceRefs: string[];              // 支撑这个 claim 的 evidence IDs
  // 时效
  createdAt: ISODate;
  lastConfirmedAt: ISODate;
  expiresAt?: ISODate;                 // 比如"用户当前项目"半年后失效
  // 关系
  supersedes?: BeliefId[];             // 取代了哪些旧 belief
  contradicts?: BeliefId[];            // 与哪些冲突
  // 重要性
  importance: number;
  accessCount: number;                 // 多少 goal 引用过
}
```

**L3 包含 4 类**：
1. **User Model**（用户偏好、习惯、目标）
2. **Domain Knowledge**（领域事实、概念关系）
3. **System State**（当前项目的状态、配置）
4. **Self Model**（系统自身的能力边界、已知失败）

### 2.4 L3 的特殊性：信念会变

L3 **不是只读的事实库**——belief 会改变。

```python
# 例子：用户偏好改变
old_belief = Belief("用户偏好中文", confidence=0.9)
# 用户突然用英文 → 新 observation
update_belief(old_belief, "用户用英文提问", new_confidence=0.3)
# 旧 belief 被 supersede，不是删除
```

**关键**：不删除，supersede——保留历史可追溯。

---

## 三、Belief 引擎（v5 核心）

### 3.1 Belief 是 v5 的"认知"

```python
# 决策时
def make_decision(goal: Goal) -> Plan:
    relevant = belief_store.query(goal.context, top_k=10)
    return planner.plan(goal, relevant, history)

# 观察后
def update_from_observation(obs: Observation) -> None:
    new_beliefs = extract_beliefs(obs)  # LLM 提取
    for new in new_beliefs:
        existing = belief_store.find_similar(new)
        if existing:
            belief_store.update(existing, new)  # Bayesian-like
        else:
            belief_store.add(new)

# 反思时
def consolidate_beliefs() -> None:
    """定期整理：合并、清理、抽象"""
    related = belief_store.find_clusters()
    for cluster in related:
        if contradiction(cluster):
            resolve_by_evidence(cluster)
        elif redundant(cluster):
            merge(cluster)
```

### 3.2 Confidence 更新（类 Bayesian）

```python
def update_confidence(old_belief: Belief, new_evidence: Evidence) -> float:
    """
    类似 log-odds 更新。
    支持证据：增加 confidence
    反对证据：降低 confidence
    """
    log_odds_old = log(old_belief.confidence / (1 - old_belief.confidence))
    # 简化：每条支持证据 +0.5，反对 -0.5
    log_odds_new = log_odds_old + new_evidence.support_strength
    return sigmoid(log_odds_new)
```

**示例**：
- 用户说"我不喜欢 X"（user_stated，证据强）→ confidence: 0.9
- 用户用 X 完成了任务（observed，证据中）→ confidence: 0.7
- 用户从未用 X（observed，证据弱）→ 不变
- 用户多次说"我不喜欢 X" → confidence: 0.99

### 3.3 冲突解决

```python
def resolve_contradiction(belief_a: Belief, belief_b: Belief) -> Belief:
    """
    两条 belief 冲突时怎么办？
    """
    # 1. 比较 evidence 强度
    if evidence_strength(belief_a) > evidence_strength(belief_b) * 2:
        return belief_a  # A 明显胜出
    
    # 2. 比较 source 优先级
    source_priority = {'user_stated': 3, 'external_doc': 2, 'observed': 1, 'inferred': 0}
    if source_priority[belief_a.source] > source_priority[belief_b.source]:
        return belief_a
    
    # 3. 比较时效
    if belief_a.lastConfirmedAt > belief_b.lastConfirmedAt:
        return belief_a
    
    # 4. 都保留，但标记 conflict（让上层决策）
    return mark_conflict(belief_a, belief_b)
```

**关键原则**：**不**轻易覆盖用户陈述——`user_stated` 优先级最高。

---

## 四、Belief 与 RAG 的关系

### 4.1 RAG 是检索层，不是认知层

v3 的 RAG：
- 文档分块 → embedding → 向量库
- query → 相似度检索 → 返回 top-k

v3 的 RAG 是**事实查找器**——给你"已知文档中的相关段落"。

v5 的 Belief **不**是 RAG 的替代品——而是**认知层**：
- "用户偏好"（不在任何文档里）
- "这个项目的约定"（来自历史经验）
- "上次类似任务失败是因为 X"（来自反思）

### 4.2 二者协同

```python
def get_context_for_planning(goal: Goal) -> Context:
    return Context(
        beliefs=belief_store.query(goal.context, top_k=10),  # 认知
        rag_results=vector_store.search(goal.context, top_k=5),  # 事实
        relevant_episodes=episodic_store.search(goal.context, top_k=3),  # 经验
    )
```

**v5 的 context = Beliefs + RAG + Episodes**，缺一不可。

---

## 五、借鉴 Voyager 的技能库（Skill Library）

Voyager (Wang et al, 2023) 的核心创新之一是**持续增长的技能库** <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>。

### 5.1 Skill = 成功执行轨迹的提炼

```typescript
interface Skill {
  id: SkillId;
  name: string;
  // 触发条件
  applicableWhen: string;             // "当需要清理下载文件夹时"
  preconditions: Belief[];            // 需要的 belief
  // 步骤
  steps: SkillStep[];                 // 提炼的执行序列
  // 验证
  successCriteria: Criterion[];
  // 元数据
  source: 'human_taught' | 'auto_extracted' | 'imported';
  extractionEvidence: EpisodeId[];    // 哪些 episode 提炼出
  useCount: number;
  successRate: number;
  lastUsedAt: ISODate;
}
```

### 5.2 提取流程

```
成功完成 goal
  ↓
检查 episode 是否值得提炼
  - 复杂度 ≥ N 步
  - 不是 trivial
  - 通用性高（不依赖具体数据）
  ↓
LLM 提炼：抽象出 steps
  ↓
存入 skill_library
  ↓
下次相似 goal → planner 优先检索 skill
```

### 5.3 技能 vs 反思：区别

| 维度 | Skill | Reflection |
|------|-------|------------|
| 内容 | 怎么做（procedural） | 怎么避免失败（declarative） |
| 形式 | 步骤序列 | 文字教训 |
| 使用 | 触发即执行 | 决策时参考 |
| 例子 | "清理下载：1. 扫描 2. 分类..." | "不要一次性移动所有文件，应先备份" |

**关键**：Skill 让"会的"变多；Reflection 让"错的"变少。两者结合 → 学习。

---

## 六、借鉴 Reflexion 的反思存储

Reflexion (Shinn et al, 2023) 用 linguistic feedback 实现 91% HumanEval <sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>。

### 6.1 Reflection 结构

```typescript
interface Reflection {
  id: ReflectionId;
  // 来源
  episodeId: EpisodeId;
  trigger: 'failure' | 'partial_success' | 'unexpected_success' | 'human_feedback';
  // 内容
  whatHappened: string;              // 客观
  whatExpected: string;               // 期望
  discrepancy: string;                // 差距
  rootCause: string;                  // 最可能原因
  lesson: string;                     // 具体教训
  generalization: string;             // 抽象为通用模式
  // 应用
  appliedInGoalIds: GoalId[];         // 哪些后续 goal 用过
  effectiveness: number;              // 应用后是否真的改善
}
```

### 6.2 Reflection 的检索

```python
def get_relevant_reflections(current_goal: Goal) -> Reflection[]:
    """在规划时检索相似失败案例"""
    similar_episodes = episodic_store.search(
        embedding(current_goal.description),
        top_k=5,
        filter={'outcome': ['failure', 'partial_success']},
    )
    return [ep.reflection for ep in similar_episodes if ep.reflection]
```

**关键**：让"过去的失败"被未来的"自己"看见——这是学习的本质。

---

## 七、记忆的工程实现

### 7.1 存储后端

| 层级 | 后端 | 理由 |
|------|------|------|
| L1 Working | 内存（Python dict） | 高速，无持久需求 |
| L2 Episodic | SQLite + LanceDB | 文本 + 向量混合 |
| L3 Belief | SQLite + 全文索引 | 结构化查询 |
| Skill Library | SQLite + 文件（`skills/*.yaml`） | 人类可读可编辑 |

**关键**：**L3 是可读文件**——人类可以直接 `cat` 修改。

### 7.2 写入时机

```
工作记忆    → 实时（每个 step）
情景记忆    → 每个 goal 完成后异步
Belief      → 观察后立刻 + 反思后整合
Skill       → 成功 goal 后异步提炼
```

### 7.3 遗忘机制

| 层级 | 策略 |
|------|------|
| L1 | LRU（满就 evict） |
| L2 | 重要性 < 阈值 → 30 天后清理（但用户可标记永久保留） |
| L3 | 不主动遗忘（用户可手动 retract） |
| Skill | success_rate < 0.3 且 30 天未用 → 标记 deprecated |

---

## 八、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 记忆模型 | 3 层（working/episodic/long-term）| 3 层 + 显式 Belief + Skill + Reflection |
| Belief 表示 | 隐式（藏在 context） | 显式（JSON，有 confidence、evidence） |
| 学习机制 | "上下文工程" | Skill 自动提取 + Reflection 检索 |
| 长期知识 | 文档分块 RAG | RAG + Belief + Skill 混合 |
| 知识更新 | append-only | supersede + 版本化 |
| 人类干预 | 不可编辑记忆 | 可手动 retract 任何 belief |

---

> 下一篇：[05_agent_composition.md](./05_agent_composition.md) — 智能体组合
