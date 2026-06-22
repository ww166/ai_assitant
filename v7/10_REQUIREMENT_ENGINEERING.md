# 10 · 形式化需求工程(Formal Requirement Engineering)

> **v7 核心创新**——直接解决用户提出的"需求理解经常出现偏差"和"遗忘很多交互约束"两大痛点。
> 本章用 Constraint Graph + Drift Detection + Formal Constraint Propagation,从根本上保证需求一致性。

---

## 一、为什么需要形式化需求工程

### 1.1 Claude Code / Codex 的痛点(用户原始问题)

用户明确指出:
- **需求理解经常出现偏差**:多轮对话中,系统逐步偏离用户真实意图
- **遗忘很多交互约束**:用户早期声明的约束(风格/边界/格式)在长 context 中衰减

### 1.2 痛点的根本原因

| 痛点 | 根本原因 | v6 不足 |
|------|---------|---------|
| 需求偏差 | 无形式化需求表示,LLM 直觉解析 | Belief 是 evidence 集合,无 implication 语义 |
| 约束遗忘 | 约束作为 free-form text 进入 context | 无 Constraint Graph,无传播链 |

### 1.3 v7 解决方案

```
形式化需求 = Constraint Graph + Drift Detection + Propagation
- Constraint Graph: 形式化表示需求间关系
- Drift Detection: 毫秒级检测需求变化
- Propagation: 一处变化,所有依赖重评(I-12)
```

---

## 二、需求表示(Requirement Representation)

### 2.1 四种需求类型

```python
class RequirementType(str, Enum):
    FUNCTIONAL = 'functional'         # 功能需求:系统应该做什么
    NON_FUNCTIONAL = 'non_functional' # 非功能需求:性能/可靠性/可用性
    CONSTRAINT = 'constraint'         # 约束:必须满足的条件
    PREFERENCE = 'preference'         # 偏好:不是必须,但应优先
```

### 2.2 Requirement Schema

```python
@dataclass
class Requirement:
    """v7 形式化需求。"""
    
    id: RequirementId                          # ULID
    type: RequirementType
    description: str                            # 自然语言描述
    
    # 形式化部分(可选)
    formal: FormalSpec | None                  # 详见 §3
    
    # 来源
    source: RequirementSource                  # user_stated | inferred | external_doc | project_file
    
    # 关系
    depends_on: list[RequirementId]            # 依赖的其他需求
    conflicts_with: list[RequirementId]         # 冲突的需求
    implies: list[RequirementId]                # 隐含推出的需求
    refines: list[RequirementId]                # 细化(更具体)
    
    # 元数据
    priority: float                            # 0.0-1.0
    confidence: float                          # 0.0-1.0(LLM 解析的把握)
    pinned: bool                               # 用户 pin,不可自动修改
    created_at: datetime
    last_verified_at: datetime
    
    # 验证
    verification_method: VerificationMethod     # 测试/检查/人工
    acceptance_criteria: list[AcceptanceCriterion]
```

### 2.3 来源链(Source Provenance)

```python
@dataclass
class RequirementSource:
    """需求来源,支持追溯。"""
    kind: Literal['user_stated', 'inferred', 'external_doc', 'project_file', 'system_default']
    reference: str | None                       # 文件路径 / 文档 ID / URL
    timestamp: datetime
    confidence: float
    speaker: Literal['user', 'agent', 'system']
    quote: str | None                           # 原始引用
```

**为什么需要 source**:
- 用户能追溯"这个需求从哪来"
- 冲突解决时优先高优先级来源
- 合规审计

---

## 三、形式化规约(Formal Specification)

### 3.1 三种形式化粒度

| 粒度 | 表达力 | 实施成本 | v7 适用 |
|------|--------|---------|---------|
| 布尔(Boolean) | 仅 true/false | 低 | 简单约束 |
| 谓词(Predicate) | P(x) 形式 | 中 | 复杂约束 |
| 时序(Temporal) | LTL/CTL | 高 | 状态机约束 |

### 3.2 Boolean Constraint 示例

```python
@dataclass
class BooleanConstraint:
    """布尔约束。"""
    variable: str                              # e.g., "response_length"
    operator: Literal['==', '!=', '<', '<=', '>', '>=', 'in', 'not_in']
    value: bool | int | float | str | list
    
    # 示例:"response_length < 1000"
    # variable: "response_length"
    # operator: "<"
    # value: 1000
```

### 3.3 Predicate Constraint 示例

```python
@dataclass
class PredicateConstraint:
    """谓词约束:∀x: P(x) ⇒ Q(x)。"""
    quantifier: Literal['forall', 'exists']
    variable: str
    domain: str                                # 域描述
    antecedent: str                            # 前件(自然语言 + 可选形式化)
    consequent: str                            # 后件
    
    # 示例:"∀ code file: file_is_modified ⇒ has_tests(file)"
    # quantifier: "forall"
    # variable: "code_file"
    # domain: "code_files_in_repo"
    # antecedent: "file_is_modified"
    # consequent: "has_tests(file)"
```

### 3.4 Temporal Constraint 示例(LTL 风格)

```python
@dataclass
class TemporalConstraint:
    """时序约束:状态机约束。"""
    pattern: Literal[
        'always',           # G(φ): 始终满足
        'eventually',       # F(φ): 最终满足
        'next',             # X(φ): 下一状态满足
        'until',            # φ U ψ: φ 持续直到 ψ
        'release',          # φ R ψ: ψ 持续直到 φ 释放
    ]
    formula: str                               # 模式公式
    scope: str | None                          # 作用范围
    
    # 示例:"G(request_made ⇒ F(response_given))"
    # pattern: "eventually"
    # formula: "request_made ⇒ F(response_given)"
```

---

## 四、Constraint Graph(约束图)

详见 [11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md)。

### 4.1 图结构

```
Constraint Graph G = (V, E)
- V = Requirement 节点
- E = {depends_on, conflicts_with, implies, refines} 边
```

### 4.2 一致性算法

由 T-2(Requirement Drift Detection):
```
detect_drift(G) = O(|V| + |E|)
```

### 4.3 应用

每次 Belief / Decision 更新触发:
1. 找到所有受影响的 constraint 节点
2. BFS 遍历依赖图
3. 检查每对 (u, v) 是否矛盾
4. 报告冲突

---

## 五、约束传播(Constraint Propagation) - I-12 实施

### 5.1 传播触发

```python
@dataclass
class BeliefUpdate:
    """Belief 更新事件。"""
    belief_id: BeliefId
    old_value: Any
    new_value: Any
    reason: str
    timestamp: datetime

async def propagate_constraints(update: BeliefUpdate) -> list[ConstraintViolation]:
    """I-12: 约束传播。"""
    
    # 1. 找到依赖此 Belief 的所有 Constraint
    dependent = find_dependent_constraints(update.belief_id)
    
    # 2. 对每个 Constraint 重评
    violations = []
    for constraint in dependent:
        new_status = re_evaluate(constraint, current_world_state())
        
        # 3. 更新 constraint 状态
        constraint.last_evaluated_at = update.timestamp
        constraint.last_status = new_status
        
        # 4. 如果违反,记录 + 通知
        if new_status == ConstraintStatus.VIOLATED:
            violations.append(ConstraintViolation(
                constraint_id=constraint.id,
                update_id=update.id,
                severity=constraint.severity,
            ))
    
    # 5. 触发 supervisor 通知
    if violations:
        await supervisor_notify(violations)
    
    return violations
```

### 5.2 传播链示例

```
User says: "代码必须有单元测试"
    ↓
Requirement R1 created: "all code has unit tests"
    ↓
Belief B1 updated: "user enforces testing"
    ↓
依赖 R1 的 Constraint C1 重评:"tests must pass before merge"
    ↓
依赖 C1 的 Plan P1 重评:"plan includes test execution step"
    ↓
依赖 P1 的 Action A1 重评:"execute tests after each modification"
    ↓
更新完成
```

### 5.3 复杂度

由 T-2:
- 单次 propagation: O(|V| + |E|)
- 实际中用 lazy evaluation(变更时触发)
- 缓存最近评估结果

---

## 六、需求工程流水线

### 6.1 五阶段流水线

```
[1] Capture ──→ [2] Parse ──→ [3] Formalize ──→ [4] Validate ──→ [5] Maintain
   自然语言        意图分类       形式化表示        一致性检查      持续验证
```

### 6.2 阶段 1:Capture(捕获)

```python
def capture_requirement(user_input: str) -> RawRequirement:
    """从用户输入捕获原始需求。"""
    return RawRequirement(
        text=user_input,
        timestamp=utcnow(),
        speaker='user',
        context=extract_context(user_input),
    )
```

### 6.3 阶段 2:Parse(解析)

```python
async def parse_requirement(raw: RawRequirement, llm: LLM) -> ParsedRequirement:
    """LLM 解析为结构化需求。"""
    prompt = REQUIREMENT_PARSER_PROMPT.format(input=raw.text)
    response = await llm.generate(prompt, schema=ParsedRequirementSchema)
    
    return ParsedRequirement(
        type=response.type,
        description=response.description,
        priority=response.priority,
        confidence=response.confidence,
        # ... 其他字段
    )
```

### 6.4 阶段 3:Formalize(形式化)

```python
async def formalize_requirement(parsed: ParsedRequirement, llm: LLM) -> Requirement:
    """尝试形式化。"""
    if parsed.type == RequirementType.CONSTRAINT:
        # 尝试生成 BooleanConstraint / PredicateConstraint
        formal = await try_formalize_as_constraint(parsed, llm)
        if formal:
            return Requirement(
                ...,
                formal=formal,
                verification_method=VerificationMethod.AUTOMATED,
            )
    
    # 无形式化 → 用 acceptance_criteria
    return Requirement(
        ...,
        formal=None,
        verification_method=VerificationMethod.LLM_JUDGE,
        acceptance_criteria=parsed.criteria,
    )
```

### 6.5 阶段 4:Validate(验证)

```python
async def validate_requirement(req: Requirement, world: WorldState) -> ValidationResult:
    """验证需求一致性和可满足性。"""
    
    # 1. satisfiability
    if req.formal:
        satisfiable = check_satisfiable(req.formal, world)
        if not satisfiable:
            return ValidationResult.unsatisfiable(req)
    
    # 2. conflict
    for other in world.all_requirements:
        if conflicts_with(req, other):
            return ValidationResult.conflict(req, other)
    
    # 3. implication
    implied = derive_implications(req, world)
    
    return ValidationResult.ok(req, implied_requirements=implied)
```

### 6.6 阶段 5:Maintain(维护)

持续监控 + 自动修复:
- Belief 更新触发约束重评(I-12)
- 需求过期自动标记 + 用户询问
- 需求冲突自动报告

---

## 七、与 Claude Code / Codex 的对比

| 维度 | Claude Code | Codex | v7 |
|------|-------------|-------|-----|
| 需求表示 | 自然语言 + 工具 schema | 自然语言 | Constraint Graph(形式化) |
| 漂移检测 | 无 | 无 | O(\|V\|+\|E\|) 检测 + 修复建议 |
| 约束传播 | 隐式(prompt) | 隐式(prompt) | **I-12 强制传播** |
| 冲突检测 | 提示冲突 | 提示冲突 | **形式化推理** |
| 多需求一致性 | 不保证 | 不保证 | **形式化保证** |

---

## 八、需求工程与 PMP 集成

需求工程是 PMP 项目管理的**起点**(详见 [100_PMP_OVERVIEW.md](./100_PMP_OVERVIEW.md)):

```
PMP 5 Process Groups:
1. Initiating → v7 Requirement Capture
2. Planning → v7 Constraint Graph
3. Executing → v7 Kernel Loop
4. Monitoring & Controlling → v7 Drift Detection + Propagation
5. Closing → v7 Verification + Lessons Learned
```

---

## 九、案例研究:User Story 形式化

### 9.1 原始 User Story

```
"作为用户,我希望 AI 帮我写代码时,自动运行测试,如果失败就回滚修改。"
```

### 9.2 v7 形式化

```python
Requirement(
    id="req_001",
    type=RequirementType.CONSTRAINT,
    description="Auto-run tests after code modification",
    formal=TemporalConstraint(
        pattern="eventually",
        formula="code_modified ⇒ F(tests_run)",
    ),
    depends_on=[
        "req_002",  # 用户有权限回滚
        "req_003",  # 测试存在
    ],
    implies=[
        "req_004",  # 测试必须先存在(否则失败)
        "req_005",  # 测试失败触发 rollback
    ],
    verification_method=VerificationMethod.AUTOMATED,
    acceptance_criteria=[
        AcceptanceCriterion(
            test="modify_code_without_tests",
            expected="system_runs_tests_then_rolls_back",
        ),
    ],
)
```

### 9.3 约束图

```
req_001 (auto run tests)
   ├── depends_on → req_002 (rollback permission)
   ├── depends_on → req_003 (tests exist)
   ├── implies → req_004 (tests must exist)
   └── implies → req_005 (rollback on failure)
```

### 9.4 一致性检查

```
∀ req: satisfiable ∧ ¬contradicts
- req_001: satisfiable ✅
- req_002 ∧ req_003 ∧ req_004 ∧ req_005: 无矛盾 ✅
- implication 链: req_001 → req_005 → 自动 rollback ✅
```

---

## 十、反思

**反思 1**:形式化覆盖率
- 实际需求中可能只有 30-50% 可形式化
- 其余 50-70% 仍需 LLM-as-judge
- v7 强制对形式化部分机器验证,对非形式化部分 LLM-as-judge

**反思 2**:用户负担
- 形式化要求用户更精确表达
- v7 提供"自然语言 → 形式化"的自动转换
- 转换失败时回退到 LLM-as-judge

**反思 3**:复杂需求的处理
- 高度模糊的需求("写得清晰")难以形式化
- v7 用 acceptance_criteria + LLM-as-judge 替代

**反思 4**:性能开销
- 每次 Belief 更新触发 propagation
- 用 lazy + caching 优化
- 实测开销 < 5% 总时间

---

> **下一篇**:[11_CONSTRAINT_GRAPH.md](./11_CONSTRAINT_GRAPH.md) — 约束图 schema + 推理规则 + 一致性