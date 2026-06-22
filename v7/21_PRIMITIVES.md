# 21 · 8 原语详细定义(Primitives)

> v7 8 原语:Goal / Plan / Action / Observation / Belief / Value / Request / Constraint / Contract
> (注:Request/Constraint/Contract 是 v7 新增)

---

## 一、原语设计原则

### 1.1 设计原则

1. **正交**:原语职责互不重叠
2. **完整**:覆盖任务生命周期所有阶段
3. **形式化**:可用 schema 严格校验
4. **持久化**:append-only,可重建
5. **可序列化**:JSON / JSONL 格式

### 1.2 原语关系

```
Request(用户/系统发起) 
    ↓ accepted_as
Goal(承诺达成)
    ↓ has
Plan(达成路径)
    ↓ has
Action(具体动作)
    ↓ produces
Observation(结果)
    ↓ updates
Belief(世界模型)
    ↓ evaluated by
Value(效用评估)
    ↓ judged against
Constraint(约束)
    ↓ committed by
Contract(承诺)
```

---

## 二、Goal 详细定义

```python
@dataclass
class Goal:
    """v7 目标原语。"""
    
    # === 标识 ===
    id: GoalId                                    # ULID
    
    # === 内容 ===
    description: str                              # 人类语言描述
    success_criteria: list[Criterion]             # 必须可机器验证
    priority: float                               # 0.0-1.0
    parent_goal_id: GoalId | None                 # 嵌套
    status: GoalStatus                            # pending|active|achieved|failed|abandoned
    
    # === 范围 ===
    scope: GoalScope                              # global / project / session / operation
    
    # === 范式(继承 v6) ===
    workflow_or_agent: Literal['workflow', 'agent']
    
    # === 预算(I-6) ===
    cost_budget_usd: float | None
    iteration_budget: int | None
    wall_clock_budget_seconds: int | None
    token_budget: int | None
    
    # === 时间 ===
    created_at: datetime
    deadline: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    
    # === 引用(不内嵌) ===
    context_snapshot_id: BeliefSnapshotId         # 创建时世界模型快照
    root_request_id: RequestId | None             # v7: 反向追溯
    constraint_refs: list[ConstraintId]           # v7: 关联约束
    contract_refs: list[ContractId]               # v7: 关联契约
    
    # === 监督(v7 新增) ===
    supervisor_id: SupervisorId | None
    
    # === 元数据 ===
    created_by: ComponentId
    pinned: bool
    provenance: Literal['user', 'agent', 'system']
```

---

## 三、Plan 详细定义

```python
@dataclass
class Plan:
    """v7 计划原语。"""
    
    id: PlanId
    
    # === 关联 ===
    goal_id: GoalId
    supersedes: PlanId | None                     # 重规划时链
    
    # === 内容 ===
    description: str
    rationale: str                                # 为什么这样规划
    confidence: float                             # 0.0-1.0
    
    # === 步骤(DAG) ===
    steps: list[PlanStep]
    graph: PlanGraph                              # DAG 表示
    
    # === 估算 ===
    estimated_cost: CostEstimate
    estimated_duration_seconds: float
    critical_path: list[PlanStepId]
    
    # === 备选 ===
    alternatives: list[PlanId]                    # ID 列表(不内嵌)
    
    # === 分解策略 ===
    decomposition_strategy: Literal['htn', 'dag', 'linear', 'llm_free', 'hybrid']
    
    # === 状态 ===
    status: PlanStatus                            # drafted|approved|executing|completed|replanning|failed
    
    # === 时间 ===
    created_at: datetime
    approved_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    
    # === 元数据 ===
    created_by: AgentProfileId
    pinned: bool

@dataclass
class PlanStep:
    """v7 计划步骤。"""
    
    id: PlanStepId
    plan_id: PlanId
    
    # === 内容 ===
    name: str
    description: str
    type: Literal['workflow', 'agent', 'hybrid']
    
    # === 依赖 ===
    depends_on: list[PlanStepId]
    
    # === 估算 ===
    estimated_duration_seconds: float
    estimated_cost_usd: float
    
    # === 资源 ===
    required_resources: list[ResourceId]
    required_capabilities: list[Capability]
    
    # === 执行 ===
    executor_profile: AgentProfileId | None
    workflow_id: WorkflowId | None
    
    # === 状态 ===
    status: PlanStepStatus
    
    # === 验证 ===
    success_criteria: list[Criterion]
    
    # === 失败 ===
    on_failure: FailureStrategy
```

---

## 四、Action 详细定义

```python
@dataclass
class Action:
    """v7 动作原语。"""
    
    id: ActionId
    
    # === 关联 ===
    plan_step_id: PlanStepId
    goal_id: GoalId
    
    # === 内容 ===
    type: ActionType                              # tool_call|ask_user|subgoal|observe_only|delegate
    specification: dict                           # 工具调用参数 / 用户问题 / 子目标描述
    
    # === 风险 ===
    risk_level: RiskLevel                         # read|local_write|remote_write|irreversible
    risk_assessment: RiskAssessment | None
    
    # === 依赖 ===
    depends_on: list[ActionId]
    
    # === 状态 ===
    status: ActionStatus                          # pending|awaiting_permission|running|succeeded|failed|denied
    
    # === 时间 ===
    started_at: datetime | None
    finished_at: datetime | None
    
    # === 重试 ===
    retry_count: int
    max_retries: int
    retry_strategy: RetryStrategy | None
    
    # === 运行时关联(v6 改进) ===
    parent_operation_id: OperationId
    parent_turn_id: TurnId | None
    
    # === 成本(I-6) ===
    cost_usd: float | None
    tokens_in: int | None
    tokens_out: int | None
    
    # === 可观测 ===
    span_id: str | None                           # OTel
    
    # === 结果引用 ===
    observation_ids: list[ObservationId]
    
    # === 监督 ===
    supervisor_observation_ids: list[SupervisorObservationId]  # v7
```

---

## 五、Observation 详细定义

```python
@dataclass(frozen=True)
class Observation:
    """v7 观察原语。"""
    
    id: ObservationId
    
    # === 关联 ===
    action_id: ActionId
    plan_step_id: PlanStepId
    goal_id: GoalId
    
    # === 内容 ===
    raw: bytes | str | dict                       # 原始数据(可能含图片)
    interpretation: str                           # LLM 生成的解读
    
    # === 元数据 ===
    matched_expectation: bool                     # 是否符合预期
    discrepancy: str | None                       # 偏差描述
    
    # === 副作用 ===
    side_effects: list[SideEffect]
    
    # === 时间 ===
    timestamp: datetime
    
    # === 大对象引用(v6 改进) ===
    persisted_attachments: list[AttachmentRef]    # 不内嵌大对象
    
    # === 信念更新(I-2) ===
    belief_updates: list[BeliefUpdateRef]
    
    # === 约束影响(I-12) ===
    affected_constraints: list[ConstraintId]
    
    # === 可信度 ===
    confidence: float                             # 0.0-1.0
    source_reliability: Literal['high', 'medium', 'low']
    
    # === 可观测 ===
    span_id: str
```

---

## 六、Belief 详细定义

```python
@dataclass
class Belief:
    """v7 信念原语。"""
    
    id: BeliefId
    
    # === 内容 ===
    claim: str                                    # 事实陈述
    confidence: float                             # 0.0-1.0(永不用布尔)
    
    # === 来源 ===
    source: BeliefSource                          # user_stated|observed|inferred|external_doc|project_file
    provenance: Literal['user', 'agent', 'system']  # 治理依据(v6 改进)
    
    # === 证据 ===
    evidence_refs: list[ObservationId]            # 支撑的 observation
    
    # === 时间 ===
    created_at: datetime
    last_confirmed_at: datetime
    expires_at: datetime | None
    
    # === 关系 ===
    supersedes: list[BeliefId]                    # 此 belief 取代
    contradicts: list[BeliefId]                   # 与之矛盾
    
    # === 重要性 ===
    importance: float                             # 0.0-1.0
    access_count: int                             # 多少 goal 引用过
    
    # === 用户保护(v6 改进) ===
    pinned: bool                                  # 用户 pin 后免疫自动衰减
    
    # === 向量引用(v6 改进) ===
    embedded_vector_id: str | None                # 不内嵌向量
    
    # === 衰减 ===
    decay_rate: float                             # 0.0-1.0(默认 0.01)
    
    # === 形式化(可选) ===
    formal: FormalSpec | None
    
    # === 约束触发(I-12) ===
    triggers_propagation: bool                    # 更新是否触发 constraint propagation
```

---

## 七、Value 详细定义

```python
@dataclass(frozen=True)
class Value:
    """v7 价值原语。"""
    
    id: ValueId
    goal_id: GoalId
    
    # === 维度 ===
    dimensions: ValueDimensions                   # progress / confidence / cost / risk / alignment
    
    # === 聚合 ===
    utility: float                                # 加权后总效用
    recommendation: ValueRecommendation           # continue|replan|escalate|abandon
    
    # === 解释 ===
    reason: str
    
    # === 强制证据(v6 改进) ===
    is_advisory: bool = True                      # 默认 advisory
    file_line_evidence: list[FileLineRef]         # 必须给出文件:行 证据
    concrete_risk: str | None                     # 具体正确性或耐久性风险
    invariant_violated: str | None                # 或违反的不变量
    
    # === 时间 ===
    timestamp: datetime
    
    # === 可信度 ===
    confidence: float                             # critic 自己的 confidence
    
    # === 监督者来源 ===
    source: Literal['critic', 'supervisor', 'user', 'metric']
```

---

## 八、Request 详细定义(**v7 新增**)

```python
@dataclass(frozen=True)
class Request:
    """v7 请求原语:用户/系统发起的请求。
    
    与 Goal 区别:
    - Request 是"想要什么",可能拒绝
    - Goal 是"承诺达成",一旦接受必须尝试
    """
    
    id: RequestId
    
    # === 内容 ===
    description: str                              # 原始自然语言
    requester: ComponentId                        # user / system / agent_id
    
    # === 解析(v7 增强) ===
    intent_parse: IntentNode | None               # 意图解析结果
    
    # === 关联 ===
    constraint_refs: list[ConstraintId]           # 关联约束
    
    # === 时间 ===
    created_at: datetime
    deadline: datetime | None
    
    # === 优先级 ===
    priority: float
    
    # === 状态 ===
    status: RequestStatus                         # pending|accepted|rejected|in_progress|completed|failed
    rejection_reason: str | None
    accepted_as_goal_id: GoalId | None
    
    # === 元数据 ===
    provenance: Literal['user', 'agent', 'system']
```

---

## 九、Constraint 详细定义(**v7 新增 first-class**)

```python
@dataclass
class Constraint:
    """v7 约束原语:first-class 表示。"""
    
    id: ConstraintId
    
    # === 类型 ===
    type: ConstraintType                          # functional/non_functional/constraint/preference
    
    # === 作用域 ===
    scope: ConstraintScope                        # global/session/goal/operation/turn
    
    # === 形式化(关键) ===
    formal: FormalSpec | None                     # BooleanConstraint / PredicateConstraint / TemporalConstraint
    
    # === 自然语言 ===
    description: str
    examples: list[str]                           # 正例
    
    # === 状态机(详见 [13_INTERACTION_CONSTRAINTS.md](./13_INTERACTION_CONSTRAINTS.md)) ===
    state: ConstraintState                         # declared/active/inactive/violated/resolved/expired/superseded
    state_history: list[StateTransition]
    
    # === 来源 ===
    source: ConstraintSource
    provenance: Literal['user', 'agent', 'system']
    
    # === 元数据 ===
    priority: float
    confidence: float
    pinned: bool
    
    # === 时间 ===
    created_at: datetime
    last_evaluated_at: datetime | None
    expires_at: datetime | None
    
    # === 监控 ===
    monitor: MonitorConfig | None
    
    # === 验证 ===
    verification_method: VerificationMethod
    acceptance_criteria: list[AcceptanceCriterion]
    
    # === 违反记录 ===
    violations: list[ConstraintViolation]
    
    # === 依赖(I-12 传播) ===
    depends_on: list[ConstraintId]
    depended_by: list[ConstraintId]
```

---

## 十、Contract 详细定义(**v7 新增**)

```python
@dataclass(frozen=True)
class Contract:
    """v7 契约原语:Agent 之间的承诺。"""
    
    id: ContractId
    
    # === 签约方 ===
    parties: list[AgentId]                        # 签约方(通常 2 个)
    
    # === 条款 ===
    terms: list[ContractTerm]                      # 详细条款
    
    # === 时间 ===
    created_at: datetime
    expires_at: datetime
    
    # === 状态 ===
    status: ContractStatus                        # proposed|negotiating|active|fulfilled|breached|terminated
    
    # === 履行追踪 ===
    fulfilled_by: list[PartyId]                   # 谁履行了哪个条款
    breach_history: list[ContractBreach]
    
    # === 形式化(可选) ===
    formal: ContractFormalSpec | None             # TLA+ / Alloy
    
    # === 关联 ===
    goal_ids: list[GoalId]                        # 关联的 goals
    
    # === 仲裁 ===
    arbiter: AgentId | None                       # 争议仲裁方

@dataclass(frozen=True)
class ContractTerm:
    """契约条款。"""
    
    id: TermId
    description: str
    obligation: Literal['must', 'must_not', 'may', 'should']
    
    # 形式化
    preconditions: list[FormalSpec]
    postconditions: list[FormalSpec]
    
    # 履约期限
    deadline: datetime | None
    
    # 违反后果
    breach_consequence: str

@dataclass(frozen=True)
class ContractBreach:
    """契约违反。"""
    
    contract_id: ContractId
    term_id: TermId
    breaching_party: AgentId
    timestamp: datetime
    reason: str
    consequence_triggered: bool
```

---

## 十一、原语持久化与一致性

### 11.1 持久化 Schema

所有原语支持:
- JSON 序列化(model_dump_json)
- JSON 反序列化(model_validate_json)
- Schema 版本化(schema_version 字段)

### 11.2 不变量强制

```python
def validate_primitive(primitive: BaseModel) -> list[InvariantViolation]:
    """校验原语满足不变量。"""
    violations = []
    
    # I-1: 全文本
    json_data = primitive.model_dump_json()
    primitive_reconstructed = type(primitive).model_validate_json(json_data)
    if primitive != primitive_reconstructed:
        violations.append(InvariantViolation('I-1', 'serialization round-trip failed'))
    
    # I-7: 结构化错误(若有 error 字段)
    # ...
    
    return violations
```

---

## 十二、原语生命周期

| 原语 | 创建时机 | 终止时机 | 持久期 |
|------|---------|---------|--------|
| Request | 用户/系统输入 | 被接受/拒绝 | 长 |
| Goal | Request 接受 | 达成/失败/放弃 | 长 |
| Plan | Goal 规划 | 执行完成 | 中 |
| Action | Plan 步骤执行 | 完成 | 短 |
| Observation | Action 完成 | - | 永久 |
| Belief | Observation / 用户声明 | 显式 retract / 过期 | 长 |
| Value | Critic 评估 | - | 短 |
| Constraint | 用户声明 / Agent 推断 | 过期 / 取代 | 中 |
| Contract | 多 Agent 协商 | 履行 / 终止 / 过期 | 中 |

---

## 十三、反思

**反思 1**:原语数量
- v7 8 原语(vs v6 5),增加 60%
- 但每个原语独立简单,职责清晰
- v7 用 Namespace 隔离

**反思 2**:Request vs Goal 区分
- 两者相似,容易混淆
- v7 强制:Request 是"输入",Goal 是"承诺"
- 一旦 Request 转为 Goal,Goal 不可拒绝

**反思 3**:Constraint first-class 的代价
- 每次更新涉及 Constraint,操作多
- v7 用 lazy + 索引优化
- 实测开销 < 5%

**反思 4**:Contract 的实施
- 多 Agent 协商复杂
- v7 简化为 2-方契约 + 简单条款
- 复杂契约留 P2

---

> **下一篇**:[22_RUNTIME_HIERARCHY.md](./22_RUNTIME_HIERARCHY.md) — 5 级运行时 + Supervisor