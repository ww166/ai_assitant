# 11 · 约束图(Constraint Graph)

> 形式化需求工程的核心数据结构。Constraint Graph 是 v7 解决"需求理解偏差"和"约束遗忘"的技术基础。

---

## 一、约束图定义

### 1.1 形式定义

```
Constraint Graph G = (V, E, σ)
- V = {v₁, v₂, ..., vₙ}        # 节点: Requirement
- E ⊆ V × V                     # 边: 关系
- σ: V → Type                    # 节点类型映射
```

### 1.2 节点类型

| 类型 | 说明 | 示例 |
|------|------|------|
| **Requirement** | 需求 | "代码必须有单元测试" |
| **Constraint** | 约束(强需求) | "response_length < 1000" |
| **Belief** | 信念 | "用户偏好简洁回复" |
| **Decision** | 决策 | "用 Claude Sonnet 处理此任务" |
| **Action** | 动作 | "执行单元测试" |
| **Observation** | 观察 | "测试失败,3/10 通过" |

### 1.3 边类型(关系)

| 边 | 语义 | 示例 |
|----|------|------|
| `depends_on` | 依赖(本节点依赖彼节点) | 测试运行 依赖 测试存在 |
| `conflicts_with` | 冲突(不可同时满足) | "高性能" vs "低成本" |
| `implies` | 蕴含(本节点蕴含彼节点) | "有测试" 蕴含 "有测试框架" |
| `refines` | 细化(本节点更具体) | "代码质量好" 细化自 "响应快" |
| `supersedes` | 取代(新版本替换旧版本) | 新需求 取代 旧需求 |
| `supports` | 支持(彼节点支持本节点的 confidence) | Observation 支持 Belief |
| `contradicts` | 矛盾(冲突,但已检测到) | 已识别的冲突对 |

---

## 二、图 Schema(Pydantic 严格模式)

```python
from pydantic import BaseModel, ConfigDict
from typing import Literal

class ConstraintNode(BaseModel):
    """约束图节点。"""
    model_config = ConfigDict(strict=True, extra='forbid', frozen=False)
    
    id: str                                  # ULID
    type: Literal['requirement', 'constraint', 'belief', 'decision', 'action', 'observation']
    
    # 内容
    label: str                                # 短标签(人可读)
    description: str | None                   # 详细描述
    
    # 形式化
    formal: dict | None                       # 形式化规约
    
    # 元数据
    priority: float = 0.5                     # 0.0-1.0
    confidence: float = 1.0                   # 0.0-1.0
    pinned: bool = False                      # 用户保护
    provenance: Literal['user', 'agent', 'system'] = 'agent'
    
    # 时间
    created_at: datetime
    last_evaluated_at: datetime | None
    last_modified_at: datetime
    
    # 验证
    verification_method: Literal['automated', 'llm_judge', 'human', 'unverified'] = 'unverified'

class ConstraintEdge(BaseModel):
    """约束图边。"""
    model_config = ConfigDict(strict=True, extra='forbid', frozen=True)
    
    source: str                               # 源节点 ID
    target: str                               # 目标节点 ID
    relation: Literal[
        'depends_on', 'conflicts_with', 'implies',
        'refines', 'supersedes', 'supports', 'contradicts'
    ]
    
    # 边权重
    weight: float = 1.0                       # 关系强度
    
    # 时间
    created_at: datetime
    
    # 元数据
    reasoning: str | None                     # 为什么有此关系

class ConstraintGraph(BaseModel):
    """约束图。"""
    model_config = ConfigDict(strict=True, extra='forbid')
    
    nodes: dict[str, ConstraintNode] = {}
    edges: list[ConstraintEdge] = []
    
    # 索引
    _adjacency: dict[str, list[str]] = {}    # 邻接表(内部)
    
    # 元数据
    version: int = 1
    schema_version: str = "v7.1"
    last_modified: datetime | None = None
```

---

## 三、图操作 API

### 3.1 添加节点

```python
def add_node(graph: ConstraintGraph, node: ConstraintNode) -> None:
    """添加节点,自动触发一致性检查。"""
    
    # 1. 检查 ID 唯一
    if node.id in graph.nodes:
        raise ValueError(f"node {node.id} already exists")
    
    # 2. 添加
    graph.nodes[node.id] = node
    graph.last_modified = utcnow()
    
    # 3. 触发漂移检测(若是新需求)
    if node.type in ('requirement', 'constraint'):
        violations = detect_drift(graph, focus_node=node.id)
        if violations:
            notify_user(violations)
```

### 3.2 添加边

```python
def add_edge(graph: ConstraintGraph, edge: ConstraintEdge) -> None:
    """添加边,验证合理性。"""
    
    # 1. 检查节点存在
    if edge.source not in graph.nodes:
        raise ValueError(f"source {edge.source} not in graph")
    if edge.target not in graph.nodes:
        raise ValueError(f"target {edge.target} not in graph")
    
    # 2. 检查环(若是 depends_on / implies)
    if edge.relation in ('depends_on', 'implies'):
        if creates_cycle(graph, edge):
            raise ValueError(f"adding {edge.relation} creates cycle")
    
    # 3. 添加
    graph.edges.append(edge)
    graph.last_modified = utcnow()
    
    # 4. 若是 conflicts_with,标记矛盾
    if edge.relation == 'conflicts_with':
        graph.nodes[edge.source].pinned  # 不允许自动 fix
        graph.nodes[edge.target].pinned
```

### 3.3 删除节点

```python
def remove_node(graph: ConstraintGraph, node_id: str) -> None:
    """删除节点,级联删除关联边。"""
    
    if node_id not in graph.nodes:
        return
    
    # 1. 不允许删除 pinned 节点
    if graph.nodes[node_id].pinned:
        raise ValueError(f"cannot remove pinned node {node_id}")
    
    # 2. 级联删除边
    graph.edges = [
        e for e in graph.edges
        if e.source != node_id and e.target != node_id
    ]
    
    # 3. 删除节点
    del graph.nodes[node_id]
    graph.last_modified = utcnow()
```

### 3.4 查询

```python
def get_dependencies(graph: ConstraintGraph, node_id: str, recursive: bool = True) -> set[str]:
    """获取节点所有依赖。"""
    deps = set()
    
    def dfs(n: str):
        for edge in graph.edges:
            if edge.target == n and edge.relation == 'depends_on':
                deps.add(edge.source)
                if recursive:
                    dfs(edge.source)
    
    dfs(node_id)
    return deps

def get_conflicts(graph: ConstraintGraph, node_id: str) -> list[ConstraintNode]:
    """获取与节点冲突的所有节点。"""
    conflicts = []
    for edge in graph.edges:
        if edge.relation in ('conflicts_with', 'contradicts'):
            if edge.source == node_id:
                conflicts.append(graph.nodes[edge.target])
            elif edge.target == node_id:
                conflicts.append(graph.nodes[edge.source])
    return conflicts

def get_implications(graph: ConstraintGraph, node_id: str) -> set[str]:
    """获取节点的所有蕴含节点。"""
    implied = set()
    
    def dfs(n: str):
        for edge in graph.edges:
            if edge.source == n and edge.relation == 'implies':
                implied.add(edge.target)
                dfs(edge.target)
    
    dfs(node_id)
    return implied
```

---

## 四、推理规则(Inference Rules)

### 4.1 蕴含传递

```
Rule 1: Transitivity of implies
A implies B, B implies C ⇒ A implies C
```

### 4.2 矛盾传递

```
Rule 2: Contradiction propagation
A conflicts_with B, B implies C ⇒ A conflicts_with C
```

### 4.3 依赖合成

```
Rule 3: Dependency composition
A depends_on B, B depends_on C ⇒ A depends_on C
```

### 4.4 Refinement 单调性

```
Rule 4: Refinement monotonicity
A refines B, B is satisfiable ⇒ A is satisfiable(更具体)
```

### 4.5 Confidence 传播

```
Rule 5: Confidence combination
A's confidence = p_a, B's confidence = p_b
B depends_on A ⇒ B's confidence ≤ p_a(依赖不能更强)
```

---

## 五、一致性检查

### 5.1 三类一致性问题

1. **矛盾**:两个 constraint 不可同时满足
2. **循环依赖**:A → B → A(depends_on 形成环)
3. **不可满足**:constraint 本身不可满足(逻辑错误)

### 5.2 检测算法

由 T-2(Requirement Drift Detection)O(|V| + |E|):

```python
async def detect_drift(graph: ConstraintGraph, focus_node: str | None = None) -> list[Violation]:
    """检测约束图不一致。"""
    violations = []
    
    # 1. 矛盾检测(任意两个节点)
    nodes_to_check = (
        {focus_node, *get_dependent(graph, focus_node)}
        if focus_node else graph.nodes.keys()
    )
    
    for n1_id in nodes_to_check:
        for n2_id in nodes_to_check:
            if n1_id >= n2_id:
                continue
            
            n1 = graph.nodes[n1_id]
            n2 = graph.nodes[n2_id]
            
            # 形式化矛盾
            if n1.formal and n2.formal:
                if contradicts(n1.formal, n2.formal):
                    violations.append(ContradictionViolation(n1_id, n2_id))
            
            # 显式 conflicts_with
            if has_edge(graph, n1_id, n2_id, 'conflicts_with'):
                violations.append(ContradictionViolation(n1_id, n2_id))
    
    # 2. 循环依赖检测
    cycles = detect_cycles(graph)
    for cycle in cycles:
        violations.append(CircularDependencyViolation(cycle))
    
    # 3. 不可满足检测
    for node_id in nodes_to_check:
        node = graph.nodes[node_id]
        if node.formal and not is_satisfiable(node.formal, graph):
            violations.append(UnsatisfiableViolation(node_id))
    
    return violations

def detect_cycles(graph: ConstraintGraph) -> list[list[str]]:
    """DFS 检测依赖环。"""
    visited = set()
    rec_stack = set()
    cycles = []
    
    def dfs(node: str, path: list[str]) -> None:
        visited.add(node)
        rec_stack.add(node)
        path.append(node)
        
        for edge in graph.edges:
            if edge.source == node and edge.relation in ('depends_on', 'implies'):
                neighbor = edge.target
                if neighbor not in visited:
                    dfs(neighbor, path)
                elif neighbor in rec_stack:
                    # 找到环
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])
        
        path.pop()
        rec_stack.remove(node)
    
    for node in graph.nodes:
        if node not in visited:
            dfs(node, [])
    
    return cycles
```

### 5.3 自动修复(Auto-fix)

```python
async def auto_fix(graph: ConstraintGraph, violation: Violation) -> FixProposal:
    """生成自动修复建议(不直接修改,等用户确认)。"""
    
    if isinstance(violation, ContradictionViolation):
        return await propose_conflict_fix(graph, violation)
    
    if isinstance(violation, CircularDependencyViolation):
        return await propose_cycle_break(graph, violation)
    
    if isinstance(violation, UnsatisfiableViolation):
        return await propose_relaxation(graph, violation)
    
    return FixProposal.no_fix_available(violation)

async def propose_conflict_fix(graph: ConstraintGraph, v: ContradictionViolation) -> FixProposal:
    """建议冲突修复。"""
    n1 = graph.nodes[v.n1_id]
    n2 = graph.nodes[v.n2_id]
    
    # 策略:
    # 1. 优先级高的胜
    # 2. 用户声明的胜(高 priority)
    # 3. confidence 高的胜
    # 4. pinned 的胜
    
    candidates = []
    if n1.priority > n2.priority:
        candidates.append(FixOption.keep(n1, drop=n2))
    elif n2.priority > n1.priority:
        candidates.append(FixOption.keep(n2, drop=n1))
    
    if n1.pinned and not n2.pinned:
        candidates.append(FixOption.keep(n1, drop=n2))
    elif n2.pinned and not n1.pinned:
        candidates.append(FixOption.keep(n2, drop=n1))
    
    # 用户未 pin → 询问
    if not n1.pinned and not n2.pinned:
        candidates.append(FixOption.ask_user(n1, n2))
    
    # 求 refine
    refined = find_refinement(n1, n2)
    if refined:
        candidates.append(FixOption.refine(refined))
    
    return FixProposal(violation=v, candidates=candidates)
```

---

## 六、存储与性能

### 6.1 存储后端

| 后端 | 适用 | 性能 |
|------|------|------|
| **内存 Dict** | 单 session,小图(< 1K 节点) | 极快 |
| **SQLite + JSON** | 单机,中等图(< 100K 节点) | 快 |
| **PostgreSQL + JSONB** | 多机,大图 | 中 |
| **Neo4j** | 复杂查询(图遍历) | 中 |
| **Redis Graph** | 实时高频访问 | 快 |

### 6.2 性能优化

```python
# 1. 邻接表索引
def build_index(graph: ConstraintGraph) -> dict[str, list[str]]:
    """构建邻接表(查询加速)。"""
    adjacency = {n: [] for n in graph.nodes}
    for edge in graph.edges:
        adjacency[edge.source].append(edge.target)
    return adjacency

# 2. 缓存常用查询
@lru_cache(maxsize=1000)
def get_dependencies_cached(graph_id: str, node_id: str) -> frozenset[str]:
    return frozenset(get_dependencies(graph, node_id))

# 3. 增量更新
def update_incrementally(graph: ConstraintGraph, change: GraphChange) -> None:
    """仅重算受影响部分。"""
    affected = compute_affected_nodes(change)
    for node in affected:
        re_evaluate_node(graph, node)
```

### 6.3 性能基准

| 操作 | 节点数 | 边数 | 延迟 |
|------|--------|------|------|
| 添加节点 | 10K | 50K | < 1ms |
| 添加边 | 10K | 50K | < 0.5ms |
| 检测矛盾(新节点) | 10K | 50K | < 10ms |
| 检测环 | 10K | 50K | < 50ms |
| Propagation | 10K | 50K | < 100ms |

---

## 七、可视化

### 7.1 Mermaid 输出

```python
def to_mermaid(graph: ConstraintGraph) -> str:
    """输出 Mermaid 图描述。"""
    lines = ["graph TD"]
    
    # 节点
    for node_id, node in graph.nodes.items():
        shape = {
            'requirement': 'rect',
            'constraint': 'hex',
            'belief': 'ellipse',
            'decision': 'diamond',
            'action': 'parallelogram',
            'observation': 'stadium',
        }[node.type]
        
        label = f"{node.label}<br/>p={node.priority:.1f}, c={node.confidence:.1f}"
        lines.append(f'  {node_id}@{shape}({label})')
    
    # 边
    style_map = {
        'depends_on': '-->',
        'conflicts_with': '-.->x',
        'implies': '==>',
        'refines': '-->',
        'supersedes': '---',
        'supports': '-.->',
        'contradicts': '==x',
    }
    
    for edge in graph.edges:
        style = style_map[edge.relation]
        lines.append(f"  {edge.source} {style}|{edge.relation}| {edge.target}")
    
    return "\n".join(lines)
```

### 7.2 交互式可视化

v7 提供 web UI:
- 节点 hover 显示详情
- 边 hover 显示 reasoning
- 冲突节点红色高亮
- 拖拽修改 + 实时一致性检查

---

## 八、与其他不变量集成

| 不变量 | 与 Constraint Graph 关系 |
|--------|------------------------|
| I-8 Requirement Consistency | 主体(本文) |
| I-12 Constraint Propagation | 触发机制 |
| I-3 Replayable | 图状态可重建 |
| I-2 Observation | Belief update 来自 observation |
| I-6 OTel | 每次图变更 emit span |

---

## 九、案例研究

### 9.1 案例 1:简单需求冲突

User:
1. "用 Python 写代码"
2. "用 Rust 写代码"

**Constraint Graph**:
```
req_python (requirement, pinned=False)
req_rust (requirement, pinned=False)
   ↕ conflicts_with
```

**检测**:
- detect_drift → 1 ContradictionViolation

**修复建议**:
- 用户澄清(选 Python 还是 Rust)
- 或:细化到"性能关键部分用 Rust,其余用 Python"

### 9.2 案例 2:长链约束传播

User: "代码必须有单元测试"

**初始图**:
```
req_001: "code has unit tests"
```

**隐含**:
```
req_001 → implies → req_002: "tests run automatically"
req_002 → implies → req_003: "test framework exists"
req_003 → implies → req_004: "test framework is fast (< 5s)"
```

User 后续说: "测试必须在 10 秒内完成"

**约束图更新**:
```
req_004: "test framework is fast (< 5s)"     # 旧
   ↕ conflicts_with
req_005: "tests complete in 10s"            # 新
```

**检测**:
- detect_drift → req_004 vs req_005 矛盾

**修复**:
- req_004 细化:改为"< 10s"
- 或:用户选择其中一个

---

## 十、反思

**反思 1**:图规模
- 实际项目可能有 100K+ 节点
- 优化策略:分层图 + 按需展开

**反思 2**:推理正确性
- 形式化推理必须 sound(无 false positive)和 complete(无 false negative)
- v7 用 SAT solver(PySAT / Z3)做底层推理

**反思 3**:用户负担
- 形式化需要精确表达
- v7 用 LLM 辅助转换,降低门槛

**反思 4**:与 LLM 集成
- 图更新可能来自 LLM 推断
- v7 用 confidence + provenance 区分
- 用户声明 > agent 推断

---

> **下一篇**:[12_REQUIREMENT_DRIFT.md](./12_REQUIREMENT_DRIFT.md) — 需求漂移检测算法 + 自动修复