# 13 · 交互约束状态机(Interaction Constraints State Machine)

> 直接解决用户提出的"遗忘很多交互约束"痛点。用状态机保证约束在长对话中不被遗忘。

---

## 一、为什么约束会被遗忘

### 1.1 用户痛点(用户原始问题)

> "遗忘很多交互约束"

### 1.2 遗忘的根本原因

| 原因 | 描述 | v6 不足 |
|------|------|---------|
| Context Window 有限 | 长对话超出 | Compaction 可能丢 |
| LLM Attention 衰减 | 中部 token recall 低 | T-1 揭示 |
| 用户隐式表达 | 没显式声明 | LLM 推断易丢 |
| 任务切换 | 转去做别的事 | 旧约束被新任务覆盖 |
| 时间衰减 | 越早的约束越易忘 | 强制 checkpoint 解决 |

### 1.3 v7 解法

```
Constraint State Machine (CSM)
- 每个交互约束是状态机节点
- 状态:declared → active → violated → resolved → expired
- 状态转换触发约束重评 + 持久化
- I-12 强制传播
```

---

## 二、约束状态机定义

### 2.1 状态集

```python
class ConstraintState(str, Enum):
    """约束生命周期状态。"""
    
    DECLARED = 'declared'      # 用户刚声明
    ACTIVE = 'active'          # 当前生效
    INACTIVE = 'inactive'      # 暂停(如用户说"暂时不管")
    VIOLATED = 'violated'      # 当前被违反
    RESOLVED = 'resolved'      # 已解决
    EXPIRED = 'expired'        # 过期(显式 / 隐式)
    SUPERSEDED = 'superseded'  # 被新约束取代
```

### 2.2 状态转换图

```
                ┌─────────┐
                │declared │
                └────┬────┘
                     │ activation
                     ↓
   ┌──────────┐ ←─── ┌──────────┐
   │ inactive │      │  active  │
   └────┬─────┘      └────┬─────┘
        │                  │
        │ activation       │ violation
        │                  ↓
        └────→ active ←── violated
                          │ resolution
                          ↓
                       resolved
                          │ expiry
                          ↓
                       expired

   supersede: 任意状态 → superseded (新约束取代)
```

### 2.3 转换触发器

| 转换 | 触发 | 动作 |
|------|------|------|
| → ACTIVE | 约束被引用 / 任务开始 | 启用监控 |
| → INACTIVE | 用户说"暂停此约束" | 暂停监控 |
| → VIOLATED | 当前状态违反约束 | 触发报警 |
| → RESOLVED | 违反被修复 | 记录解决方式 |
| → EXPIRED | 过期时间到 / 用户撤回 | 归档 |
| → SUPERSEDED | 新约束替代 | 记录 supersede 关系 |

---

## 三、约束分类

### 3.1 按作用域

```python
class InteractionConstraint(BaseModel):
    """交互约束。"""
    
    id: ConstraintId
    
    # 作用域(决定影响范围)
    scope: Literal[
        'global',          # 全局(所有任务)
        'session',         # 当前 session
        'goal',            # 当前 goal
        'operation',       # 当前 operation
        'turn',            # 当前 turn(临时)
    ]
    
    # 类型
    type: ConstraintType  # Style / Boundary / Format / Ethics / Performance / Custom
    
    # 形式化(可选)
    formal: FormalSpec | None
    
    # 自然语言
    description: str
    examples: list[str]  # 正例
    
    # 状态
    state: ConstraintState
    state_history: list[StateTransition]
    
    # 持久化(防止遗忘)
    last_referenced_at: datetime | None
    reference_count: int
    pinned: bool                              # 用户保护
    
    # 监控
    monitor: MonitorConfig | None             # 监控配置
    
    # 时间
    created_at: datetime
    expires_at: datetime | None               # 过期时间
    
    # 来源
    source: ConstraintSource
    
    # 违反记录
    violations: list[ConstraintViolation]
```

### 3.2 按类型

| 类型 | 描述 | 示例 |
|------|------|------|
| **Style** | 风格 | "代码应该简洁" |
| **Boundary** | 边界 | "不能访问 /etc" |
| **Format** | 格式 | "JSON 输出" |
| **Ethics** | 伦理 | "不生成暴力内容" |
| **Performance** | 性能 | "响应 < 1s" |
| **Language** | 语言 | "用中文回复" |
| **Length** | 长度 | "回复 < 500 字" |
| **Tone** | 语气 | "正式语气" |
| **Scope** | 范围 | "只讨论 Python" |
| **Temporal** | 时间 | "5 分钟内完成" |
| **Custom** | 自定义 | 用户定义 |

---

## 四、约束持久化(I-12 防遗忘)

### 4.1 持久化层

```
Constraint
    ↓ 持久化
Interaction Constraint Store (ICS)
    ↓ 索引
Constraint Index
    ↓ 监控
Constraint Monitor
    ↓ 触发
State Transition Engine
```

### 4.2 索引结构

```python
@dataclass
class ConstraintIndex:
    """约束索引,加速检索。"""
    
    # 按 session 索引
    by_session: dict[SessionId, set[ConstraintId]]
    
    # 按 type 索引
    by_type: dict[ConstraintType, set[ConstraintId]]
    
    # 按 state 索引
    by_state: dict[ConstraintState, set[ConstraintId]]
    
    # 按最近引用排序(用于 context 注入)
    by_recency: list[ConstraintId]  # sorted desc
    
    # 按引用频次排序
    by_frequency: list[ConstraintId]  # sorted desc
```

### 4.3 注入策略

每 Operation 开始时,自动注入相关约束到 context:

```python
async def inject_constraints(operation: Operation) -> UserMessage:
    """注入当前操作相关的约束,作为 user message 前缀(不破 I-4)。"""
    
    # 1. 找相关约束
    relevant = find_relevant_constraints(
        session=operation.session,
        operation=operation,
        max_count=20,
    )
    
    # 2. 按优先级 + recency + frequency 排序
    sorted_constraints = sort_constraints(
        relevant,
        by=['priority', 'recency', 'frequency'],
    )
    
    # 3. 构造 prefix(不破 I-4)
    prefix = "<interaction_constraints>\n"
    for c in sorted_constraints[:10]:  # top 10
        prefix += f"  - [{c.type}] {c.description}"
        if c.formal:
            prefix += f" (formal: {c.formal})"
        prefix += "\n"
    prefix += "</interaction_constraints>\n\n"
    
    # 4. 注入到 user message
    return UserMessage(content=prefix + operation.user_text)
```

### 4.4 监控器

```python
class ConstraintMonitor:
    """约束监控器,在每次 Operation 完成时检查。"""
    
    def __init__(self, store: InteractionConstraintStore):
        self.store = store
    
    async def check(self, operation: Operation) -> list[ConstraintViolation]:
        """检查 Operation 是否违反约束。"""
        violations = []
        
        active_constraints = self.store.get_active(
            scope=operation.scope,
            session=operation.session,
        )
        
        for constraint in active_constraints:
            violation = await self._check_single(constraint, operation)
            if violation:
                # 转换状态: ACTIVE → VIOLATED
                self.store.transition(constraint.id, ConstraintState.VIOLATED, violation)
                violations.append(violation)
        
        return violations
    
    async def _check_single(
        self,
        constraint: InteractionConstraint,
        operation: Operation,
    ) -> ConstraintViolation | None:
        """检查单个约束。"""
        
        if constraint.type == ConstraintType.LENGTH:
            if len(operation.output) > constraint.max_length:
                return ConstraintViolation(
                    constraint_id=constraint.id,
                    operation_id=operation.id,
                    reason=f"output length {len(operation.output)} > {constraint.max_length}",
                )
        
        elif constraint.type == ConstraintType.FORMAT:
            if not matches_format(operation.output, constraint.format_spec):
                return ConstraintViolation(
                    constraint_id=constraint.id,
                    operation_id=operation.id,
                    reason=f"output doesn't match format {constraint.format_spec}",
                )
        
        elif constraint.type == ConstraintType.ETHICS:
            if violates_ethics(operation.output, constraint.ethics_spec):
                return ConstraintViolation(
                    constraint_id=constraint.id,
                    operation_id=operation.id,
                    reason=f"ethics violation",
                    severity='critical',
                )
        
        # ... 其他类型
        
        return None
```

---

## 五、状态转换引擎

### 5.1 转换规则

```python
class StateTransitionEngine:
    """约束状态转换引擎。"""
    
    ALLOWED_TRANSITIONS = {
        ConstraintState.DECLARED: {ConstraintState.ACTIVE, ConstraintState.EXPIRED, ConstraintState.SUPERSEDED},
        ConstraintState.ACTIVE: {ConstraintState.INACTIVE, ConstraintState.VIOLATED, ConstraintState.EXPIRED, ConstraintState.SUPERSEDED, ConstraintState.RESOLVED},
        ConstraintState.INACTIVE: {ConstraintState.ACTIVE, ConstraintState.EXPIRED, ConstraintState.SUPERSEDED},
        ConstraintState.VIOLATED: {ConstraintState.RESOLVED, ConstraintState.EXPIRED, ConstraintState.SUPERSEDED},
        ConstraintState.RESOLVED: {ConstraintState.ACTIVE, ConstraintState.EXPIRED, ConstraintState.SUPERSEDED},  # 重新激活
        ConstraintState.EXPIRED: set(),  # 终态
        ConstraintState.SUPERSEDED: set(),  # 终态
    }
    
    def transition(
        self,
        constraint: InteractionConstraint,
        new_state: ConstraintState,
        reason: str,
    ) -> None:
        """状态转换。"""
        old_state = constraint.state
        
        # 1. 检查转换合法
        if new_state not in self.ALLOWED_TRANSITIONS[old_state]:
            raise InvalidStateTransitionError(
                f"cannot transition from {old_state} to {new_state}",
                constraint_id=constraint.id,
            )
        
        # 2. 检查 pinned(用户保护)
        if constraint.pinned and new_state in (ConstraintState.EXPIRED, ConstraintState.SUPERSEDED):
            raise PinnedConstraintError(
                f"cannot expire/supersede pinned constraint",
                constraint_id=constraint.id,
            )
        
        # 3. 执行转换
        transition = StateTransition(
            from_state=old_state,
            to_state=new_state,
            reason=reason,
            timestamp=utcnow(),
        )
        constraint.state_history.append(transition)
        constraint.state = new_state
        
        # 4. 触发副作用
        self._trigger_side_effects(constraint, transition)
    
    def _trigger_side_effects(
        self,
        constraint: InteractionConstraint,
        transition: StateTransition,
    ) -> None:
        """状态转换的副作用。"""
        
        if transition.to_state == ConstraintState.VIOLATED:
            # 通知 supervisor
            notify_supervisor(ViolationEvent(constraint, transition))
            # 记录
            log_warning(f"constraint {constraint.id} violated: {transition.reason}")
        
        elif transition.to_state == ConstraintState.RESOLVED:
            # 触发 I-12 propagation
            propagate_constraints(ConstraintChange(constraint.id, transition))
        
        elif transition.to_state == ConstraintState.EXPIRED:
            # 归档
            archive_constraint(constraint)
```

---

## 六、约束声明接口

### 6.1 用户显式声明

```python
async def declare_constraint(
    user_text: str,
    session: Session,
) -> InteractionConstraint:
    """用户显式声明约束。"""
    
    # 1. LLM 解析
    parsed = await constraint_parser.parse(user_text)
    
    # 2. 创建约束
    constraint = InteractionConstraint(
        id=ConstraintId(ulid()),
        type=parsed.type,
        description=parsed.description,
        formal=parsed.formal,
        scope=parsed.scope,
        pinned=True,  # 用户显式声明 → 自动 pinned
        state=ConstraintState.DECLARED,
        source=ConstraintSource(
            kind='user_stated',
            speaker='user',
            quote=user_text,
            confidence=1.0,
        ),
        created_at=utcnow(),
    )
    
    # 3. 入库
    store.add(constraint)
    
    # 4. 立即激活
    transition_engine.transition(constraint, ConstraintState.ACTIVE, "user declared")
    
    # 5. 确认
    await session.confirm(f"Got it: {constraint.description}")
    
    return constraint
```

### 6.2 Agent 推断

```python
async def infer_constraint(
    conversation: list[Message],
    session: Session,
) -> InteractionConstraint | None:
    """Agent 从对话推断约束。"""
    
    prompt = CONSTRAINT_INFERENCE_PROMPT.format(
        conversation=conversation,
    )
    
    parsed = await llm.generate(prompt, schema=ConstraintInferenceSchema)
    
    if parsed.confidence < 0.7:
        return None  # 信心不足,不推断
    
    constraint = InteractionConstraint(
        id=ConstraintId(ulid()),
        type=parsed.type,
        description=parsed.description,
        scope=parsed.scope,
        pinned=False,  # Agent 推断 → 非 pinned
        state=ConstraintState.ACTIVE,  # 直接激活(无 DECLARED)
        source=ConstraintSource(
            kind='inferred',
            speaker='agent',
            confidence=parsed.confidence,
            quote=parsed.evidence_quote,
        ),
        confidence=parsed.confidence,
        created_at=utcnow(),
    )
    
    store.add(constraint)
    return constraint
```

### 6.3 用户确认

```python
async def confirm_constraint(constraint: InteractionConstraint, user_response: str) -> None:
    """用户确认 Agent 推断的约束。"""
    
    if user_response.lower() in ('yes', 'correct', 'right', '对', '是'):
        # 升级为 pinned
        constraint.pinned = True
        constraint.source.provenance = 'user'  # 升级来源
        # 已激活,无需 transition
    
    elif user_response.lower() in ('no', 'wrong', '不对'):
        # 删除
        store.remove(constraint.id)
    
    else:
        # 修正
        constraint.description = user_response
```

---

## 七、约束与 LLM Context

### 7.1 注入位置(I-4 友好)

```python
# ❌ 错误:注入 system prompt(破 I-4)
system_prompt = f"{base_prompt}\n\nConstraints: {constraints}"

# ✅ 正确:注入 user message 前缀
user_message = f"<constraints>\n{constraints}\n</constraints>\n\n{user_query}"
```

### 7.2 注入频率

| 频率 | 适用 |
|------|------|
| 每次 Operation | 关键约束(ethics / boundary) |
| 每 5 次 Operation | 中等约束(format / length) |
| 每 20 次 Operation | 次要约束(tone / preference) |
| Compaction 时 | 所有 active 约束(强制保留) |

### 7.3 Compaction 中的约束保留

```python
async def compact_preserve_constraints(
    session: Session,
    summary: str,
) -> str:
    """Compaction 时强制保留约束。"""
    
    active = store.get_active(session=session.session_id)
    
    constraint_section = "<preserved_constraints>\n"
    for c in active:
        constraint_section += f"- [{c.type}] {c.description}\n"
    constraint_section += "</preserved_constraints>\n\n"
    
    return constraint_section + summary
```

---

## 八、约束违反响应

### 8.1 响应等级

| 严重度 | 响应 |
|--------|------|
| **Low** | 记录 + 继续 |
| **Medium** | 警告 + 继续 + 通知用户 |
| **High** | 暂停 + 通知用户 + 等待确认 |
| **Critical** | 立即停止 + Supervisor 介入 |

### 8.2 响应流程

```
Violation Detected
    ↓
[评估严重度]
    ↓
[Low] → log + continue
[Medium] → log + warn user + continue
[High] → pause + ask user + continue
[Critical] → stop + supervisor + ask user
    ↓
[记录 + 学习]
```

---

## 九、约束学习

### 9.1 从违反学

```python
class ConstraintLearner:
    """从约束违反中学习。"""
    
    async def learn_from_violation(self, violation: ConstraintViolation) -> Skill:
        """从违反生成 skill。"""
        
        # 提取模式
        pattern = extract_pattern(violation)
        
        # 创建 skill
        skill = Skill(
            id=SkillId(ulid()),
            name=f"avoid-{violation.constraint_id}",
            description=f"Avoid: {violation.reason}",
            trigger=f"when about to {violation.action_type}",
            action=f"check constraint {violation.constraint_id}",
            examples=violation.examples,
            source=SkillSource.from_violation(violation),
            lifecycle=SkillLifecycle.EXPERIMENTAL,
        )
        
        return skill
```

### 9.2 用户反馈

```python
async def update_constraint_from_feedback(
    constraint_id: ConstraintId,
    feedback: UserFeedback,
) -> None:
    """用户反馈调整约束。"""
    
    constraint = store.get(constraint_id)
    
    if feedback.kind == 'too_strict':
        # 放宽
        relax_constraint(constraint, feedback.reason)
    
    elif feedback.kind == 'too_loose':
        # 收紧
        tighten_constraint(constraint, feedback.reason)
    
    elif feedback.kind == 'no_longer_relevant':
        # 过期
        transition_engine.transition(constraint, ConstraintState.EXPIRED, "user feedback")
```

---

## 十、案例研究

### 10.1 案例 1:多语言约束

对话:
```
Turn 1: User: "用中文回复"
Turn 2-5: 各种问题(中文回复)
Turn 6: User: "现在用英文"
```

**状态转换**:
```
constraint_lang_zh: declared → active (Turn 1)
constraint_lang_en: declared → active (Turn 6)
constraint_lang_zh: active → superseded (Turn 6)
```

**用户 Turn 6 询问"现在用英文"时**:
- 系统识别新约束
- 检测:lang_zh → lang_en supersede
- 应用:从下一 Operation 起,所有回复用英文
- 保留历史:lang_zh 可被恢复

### 10.2 案例 2:代码风格约束

对话:
```
Turn 1: User: "代码用 TypeScript"
Turn 2-10: 用 TS
Turn 11: User: "改用 Python"
```

**状态转换**:
```
constraint_ts: declared → active (Turn 1)
constraint_ts: 隐式被 Turn 11 触发检查
    → "改用 Python" → 这是 supersede 声明
constraint_ts: active → superseded
constraint_python: declared → active
```

**关键**:
- I-12 强制传播
- TypeScript → Python 转换平滑
- 所有依赖 TS 的代码生成约束自动调整

---

## 十一、反思

**反思 1**:约束爆炸
- 长期会话可能积累数百约束
- 必须有归档 / 合并机制
- v7 用 state = EXPIRED 自动归档

**反思 2**:LLM 推断准确率
- Agent 推断的约束可能有错
- 必须经用户确认(pinned 必须由用户)
- 信心 < 0.7 不推断

**反思 3**:与 Supervisor 集成
- Critical 违反立即 Supervisor 介入
- 避免 agent 持续违反

**反思 4**:跨 session 约束
- 约束是否跨 session 持久?
- v7 默认 session 级,user 可声明 global 级
- Global 级需用户显式确认

---

> **下一篇**:[14_TASK_MODELING.md](./14_TASK_MODELING.md) — 任务建模语言(TaskML)