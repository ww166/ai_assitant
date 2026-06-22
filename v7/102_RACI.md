# 102 · RACI 矩阵(责任分配)

> v7 RACI 把责任分配形式化,每个 WBS 节点明确谁做、谁负责、谁咨询、谁知情。

---

## 一、RACI 定义

### 1.1 经典 RACI

| 字母 | 含义 | 说明 |
|------|------|------|
| **R** | Responsible | 执行任务 |
| **A** | Accountable | 最终负责(签字) |
| **C** | Consulted | 提供咨询(双向) |
| **I** | Informed | 知情(单向) |

### 1.2 扩展 RACI

有时扩展为:
- **RASCI**:+ Support(支持)
- **RACI-VS**:+ Verifies / Signs off
- **DACI**:Driver/Approver/Contributor/Informed(决策)

v7 默认 RACI,支持扩展。

---

## 二、v7 RACI Schema

```python
@dataclass
class RACIAssignment:
    """v7 RACI 分配。"""
    
    wbs_node_id: WBSNodeId
    
    # R: 执行(可多个)
    responsible: list[AgentId]
    
    # A: 最终负责(只能 1 个)
    accountable: AgentId
    
    # C: 咨询(双向沟通)
    consulted: list[AgentId]
    
    # I: 知情(单向通知)
    informed: list[AgentId]
    
    # v7 扩展
    supports: list[AgentId] = []                    # RASCI 扩展
    verifies: list[AgentId] = []                    # RACI-VS 扩展

class RACIMatrix(BaseModel):
    """v7 RACI 矩阵。"""
    
    project_id: ProjectId
    assignments: dict[WBSNodeId, RACIAssignment]
    
    # 一致性规则
    validate_single_accountable: bool = True        # 每个节点 1 个 A
    validate_at_least_one_responsible: bool = True  # 至少 1 个 R
```

---

## 三、RACI 一致性规则

### 3.1 必须规则

```python
def validate_raci(raci: RACIMatrix) -> list[RACIViolation]:
    """v7 RACI 一致性验证。"""
    
    violations = []
    
    for node_id, assignment in raci.assignments.items():
        # 规则 1:恰好 1 个 A
        if len([assignment.accountable]) != 1:
            violations.append(RACIViolation(
                node_id=node_id,
                rule='single_accountable',
                message=f"node {node_id} has {len([assignment.accountable])} A's, expected 1",
            ))
        
        # 规则 2:至少 1 个 R
        if not assignment.responsible:
            violations.append(RACIViolation(
                node_id=node_id,
                rule='at_least_one_responsible',
                message=f"node {node_id} has no Responsible",
            ))
        
        # 规则 3:A 不能也是 R(避免角色冲突)
        # 注:实际中 A 可以 R,这是常见的"执行+负责"
        # 但太多职责会失焦
        if assignment.accountable in assignment.responsible:
            if len(assignment.responsible) == 1:
                # 一个人做所有事 → 警告(非错误)
                violations.append(RACIViolation(
                    node_id=node_id,
                    rule='sole_owner',
                    message=f"node {node_id} has only one person as both R and A",
                    severity='warning',
                ))
        
        # 规则 4:A 必须在所有角色中出现(在 responsible / consulted / informed 之一)
        if assignment.accountable not in (
            assignment.responsible + 
            assignment.consulted + 
            assignment.informed
        ):
            violations.append(RACIViolation(
                node_id=node_id,
                rule='accountable_must_be_some_role',
                message=f"node {node_id} A not in R/C/I",
            ))
    
    return violations
```

### 3.2 推荐规则

| 规则 | 描述 |
|------|------|
| R 数量 ≤ 5 | 避免责任分散 |
| C 数量 ≤ 10 | 避免咨询过多 |
| A 跨节点 ≤ 3 | 避免单点 A 负担过重 |
| I 适当 | I 太多造成通知泛滥 |

---

## 四、RACI 与 v7 Agent Profile 集成

```python
class AgentRACI:
    """v7 Agent + RACI 角色。"""
    
    def __init__(
        self,
        agent_profile: AgentProfile,
        raci_role: RACIRole,
    ):
        self.profile = agent_profile
        self.raci_role = raci_role                     # R / A / C / I / S / V

class RACIRole(str, Enum):
    RESPONSIBLE = 'R'
    ACCOUNTABLE = 'A'
    CONSULTED = 'C'
    INFORMED = 'I'
    SUPPORT = 'S'                                    # 扩展
    VERIFIES = 'V'                                   # 扩展
```

---

## 五、RACI 自动生成

```python
class RACIGenerator:
    """v7 RACI 自动生成。"""
    
    async def generate(
        self,
        wbs: WBS,
        agent_registry: AgentRegistry,
        default_rules: RACIRules = RACIRules(),
    ) -> RACIMatrix:
        """根据 WBS + Agent 注册表生成 RACI。"""
        
        prompt = RACI_GENERATION_PROMPT.format(
            wbs=wbs,
            agents=agent_registry.list_agents(),
            rules=default_rules,
        )
        
        raci_data = await llm.generate(prompt, schema=RACIResponseSchema)
        
        raci = RACIMatrix(
            project_id=wbs.project_id,
            assignments={},
        )
        
        for assignment_data in raci_data.assignments:
            raci.assignments[assignment_data.wbs_node_id] = RACIAssignment(**assignment_data)
        
        # 验证一致性
        violations = validate_raci(raci)
        if violations:
            # 自动修复一些
            raci = await self._auto_fix(raci, violations)
        
        return raci
    
    async def _auto_fix(
        self,
        raci: RACIMatrix,
        violations: list[RACIViolation],
    ) -> RACIMatrix:
        """自动修复常见违规。"""
        
        for v in violations:
            if v.rule == 'single_accountable' and v.severity != 'error':
                # 取第一个 R 提升为 A
                ...
        
        return raci
```

---

## 六、RACI 在 v7 Kernel 中的应用

### 6.1 任务执行时的 RACI 检查

```python
async def execute_with_raci(
    task: Task,
    raci: RACIMatrix,
) -> TaskResult:
    """执行 task 时应用 RACI。"""
    
    assignment = raci.assignments[task.wbs_node_id]
    
    # 1. 检查执 agent 在 R 中
    if task.executor_profile not in assignment.responsible:
        raise RACIViolationError(
            f"agent {task.executor_profile} not in R for task {task.id}",
        )
    
    # 2. 通知 I(informed)
    for informed_agent in assignment.informed:
        await bus.send(informed_agent, Message(
            type=MessageType.RACI_NOTIFY,
            payload={'task_id': task.id, 'status': 'starting'},
        ))
    
    # 3. 询问 C(consulted)
    for consulted_agent in assignment.consulted:
        consultation = await bus.send(consulted_agent, Message(
            type=MessageType.RACI_CONSULT,
            payload={'task_id': task.id, 'question': task.description},
        ))
        # 应用咨询反馈
    
    # 4. 执行
    result = await task.execute()
    
    # 5. V(verifies)验证
    for verifier in assignment.verifies:
        verification = await verifier.verify(result)
        if not verification.passed:
            raise VerificationFailedError(verification.reason)
    
    # 6. A(accountable)签收
    await bus.send(assignment.accountable, Message(
        type=MessageType.RACI_ACCEPT,
        payload={'task_id': task.id, 'result': result},
    ))
    
    return result
```

### 6.2 RACI 变更追踪

```python
@dataclass
class RACIChange:
    """RACI 变更记录。"""
    
    project_id: ProjectId
    wbs_node_id: WBSNodeId
    change_type: Literal['add_R', 'remove_R', 'change_A', ...]
    old_value: Any
    new_value: Any
    reason: str
    changed_by: ComponentId
    timestamp: datetime
```

---

## 七、案例研究:电商部署 RACI

```
WBS 节点              R                 A              C                  I
1.3.1 后端实现    [dev_a, dev_b]    orchestrator    [architect, db_admin]   [cto, qa]
1.4.1 单元测试    [dev_a]          orchestrator    [architect]             [cto, qa]
1.4.3 性能测试    [perf_tester]    orchestrator    [architect, devops]     [cto]
1.5.3 生产部署    [devops]         orchestrator    [security, cto]         [all]
1.6.1 监控部署    [sre]            orchestrator    [devops]                [cto]
```

**v7 验证**:
- 每个节点 1 个 A ✓
- 每个节点 ≥ 1 个 R ✓
- A 都是 orchestrator(项目经理) ✓
- 1.5.3 生产部署的 C 包含 CTO ✓(高风险任务)

---

## 八、RACI 与 v7 不变量

| 不变量 | RACI 角色 |
|--------|----------|
| I-2 每步 Observation | R 必须记录 |
| I-6 OTel | 所有角色可见 |
| I-7 Structured Errors | A 必须处理 |
| I-8 需求一致 | A 负责最终对齐 |
| I-9 任务活性 | A 监控 liveness |
| I-10 无死锁 | R 协调锁 |

---

## 九、RACI 与 Supervisor

v7 Supervisor 通常是 RACI 中的 **A**(Accountable):
- Supervisor 监控 R 的执行
- 异常时升级到 A
- 最终签字

---

## 十、反思

**反思 1**:RACI 在 AI 系统的特殊性
- LLM Agent 既是 R 又是 A(自我监督)
- v7 强制 Supervisor 分离

**反思 2**:RACI 粒度
- 太细:管理成本高
- 太粗:责任不清
- v7 默认按 WBS work package

**反思 3**:动态 RACI
- 长期项目 R/A 可能变化
- v7 用 RACIChange 追踪

**反思 4**:与 RACI 工具集成
- v7 支持导入标准 RACI 模板
- 可视化 RACI 矩阵

---

> **下一篇**:[103_RISK_REGISTER.md](./103_RISK_REGISTER.md) — 风险管理