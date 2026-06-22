# 12 · 需求漂移检测(Requirement Drift Detection)

> 直接解决用户提出的"需求理解经常出现偏差"痛点。毫秒级检测需求变化,保证系统始终对齐用户真实意图。

---

## 一、需求漂移的定义

### 1.1 什么是需求漂移

**需求漂移**(Requirement Drift):在多轮交互中,系统的需求理解逐步偏离用户真实意图的现象。

### 1.2 漂移的类型

| 类型 | 描述 | 检测难度 |
|------|------|---------|
| **显式矛盾** | 用户后续声明与前期矛盾 | 易(字符串对比) |
| **隐式矛盾** | 隐含推出的需求与现有冲突 | 中(逻辑推理) |
| **范围漂移** | 任务范围扩大/缩小 | 中(增量 diff) |
| **优先级漂移** | 用户对某需求优先级变化 | 易(显式声明) |
| **遗忘漂移** | 早期约束被遗忘 | **难**(v7 重点) |
| **语义漂移** | 同一词含义变化 | 难(语义理解) |

### 1.3 v7 检测范围

v7 重点解决:
- ✅ 显式矛盾
- ✅ 隐式矛盾
- ✅ 范围漂移
- ✅ 优先级漂移
- ✅ **遗忘漂移(I-12 解决)**

---

## 二、检测算法

### 2.1 单次检测:DriftDetector

```python
class DriftDetector:
    """v7 需求漂移检测器。"""
    
    def __init__(self, graph: ConstraintGraph):
        self.graph = graph
    
    def detect(self, change: GraphChange) -> list[DriftViolation]:
        """检测单次变更带来的漂移。"""
        violations = []
        
        # 1. 直接矛盾(change 与现有节点)
        violations.extend(self._detect_direct_conflicts(change))
        
        # 2. 隐式矛盾(change 的 implications 与现有)
        violations.extend(self._detect_implied_conflicts(change))
        
        # 3. 范围漂移
        violations.extend(self._detect_scope_drift(change))
        
        # 4. 优先级漂移
        violations.extend(self._detect_priority_drift(change))
        
        # 5. 遗忘漂移(I-12 机制)
        violations.extend(self._detect_forgetting_drift(change))
        
        return violations
```

### 2.2 持续检测:DriftMonitor

```python
class DriftMonitor:
    """持续监控图状态变化。"""
    
    def __init__(self, graph: ConstraintGraph):
        self.graph = graph
        self.detector = DriftDetector(graph)
        self.violation_history: list[DriftViolation] = []
        self.subscribers: list[Callable] = []
    
    def on_change(self, change: GraphChange) -> None:
        """图变更回调。"""
        violations = self.detector.detect(change)
        
        for v in violations:
            self.violation_history.append(v)
            self._notify(v)
    
    def _notify(self, violation: DriftViolation) -> None:
        """通知订阅者。"""
        for sub in self.subscribers:
            try:
                sub(violation)
            except Exception as e:
                log.error(f"subscriber error: {e}")
```

---

## 三、各类漂移检测算法

### 3.1 显式矛盾

```python
def _detect_direct_conflicts(self, change: GraphChange) -> list[DriftViolation]:
    """检测与现有约束的直接矛盾。"""
    violations = []
    
    if change.kind == ChangeKind.ADD_NODE:
        new_node = change.node
        
        for existing_id, existing_node in self.graph.nodes.items():
            if existing_id == new_node.id:
                continue
            
            # 形式化矛盾
            if new_node.formal and existing_node.formal:
                if contradicts(new_node.formal, existing_node.formal):
                    violations.append(DriftViolation(
                        kind=DriftKind.DIRECT_CONFLICT,
                        new_node_id=new_node.id,
                        existing_node_id=existing_id,
                        severity=self._severity(new_node, existing_node),
                    ))
    
    return violations

def contradicts(formal1: FormalSpec, formal2: FormalSpec) -> bool:
    """判断两个形式化规约是否矛盾。"""
    # 简单情形
    if formal1.type == 'boolean' and formal2.type == 'boolean':
        # 例: x < 5 vs x > 10
        return check_boolean_contradiction(formal1, formal2)
    
    if formal1.type == 'predicate' and formal2.type == 'predicate':
        return check_predicate_contradiction(formal1, formal2)
    
    if formal1.type == 'temporal' or formal2.type == 'temporal':
        return check_temporal_contradiction(formal1, formal2)
    
    return False
```

### 3.2 隐式矛盾

```python
def _detect_implied_conflicts(self, change: GraphChange) -> list[DriftViolation]:
    """检测 change 隐含推出的节点与现有冲突。"""
    violations = []
    
    if change.kind == ChangeKind.ADD_NODE:
        new_node = change.node
        
        # 推导 implications
        implied = derive_implications(new_node, self.graph)
        
        for imp_id in implied:
            imp_node = self.graph.nodes[imp_id]
            
            # 检查与现有冲突
            for existing_id, existing_node in self.graph.nodes.items():
                if existing_id in implied:
                    continue
                
                if contradicts(imp_node, existing_node):
                    violations.append(DriftViolation(
                        kind=DriftKind.IMPLIED_CONFLICT,
                        new_node_id=new_node.id,
                        implied_node_id=imp_id,
                        existing_node_id=existing_id,
                        severity='medium',
                    ))
    
    return violations
```

### 3.3 范围漂移

```python
def _detect_scope_drift(self, change: GraphChange) -> list[DriftViolation]:
    """检测任务范围扩大/缩小。"""
    violations = []
    
    if change.kind == ChangeKind.ADD_NODE:
        new_node = change.node
        
        # 比较范围大小
        old_scope = self._current_scope_size()
        new_scope = old_scope + 1  # 简化
        
        # 范围 > 阈值时报警
        if new_scope > old_scope * 1.5:  # 范围扩大 50%
            violations.append(DriftViolation(
                kind=DriftKind.SCOPE_EXPANSION,
                severity='low',
                message=f"scope expanded from {old_scope} to {new_scope}",
            ))
    
    return violations
```

### 3.4 遗忘漂移(I-12 实施)

```python
def _detect_forgetting_drift(self, change: GraphChange) -> list[DriftViolation]:
    """检测早期约束被遗忘(I-12 核心)。"""
    violations = []
    
    if change.kind == ChangeKind.ADD_NODE:
        new_node = change.node
        
        # 查找所有引用此 change 类型的早期约束
        # 例: 用户新增 "must be secure", 早期有 "must be fast"
        #       → 检查是否所有 secure 相关都还在
        
        # 查找"被覆盖"的早期约束
        for existing_id, existing_node in self.graph.nodes.items():
            if existing_id == new_node.id:
                continue
            
            # 检查新节点是否"覆盖"了旧节点
            if self._is_superseded(existing_node, new_node):
                if not existing_node.pinned:  # 非 pinned → 可自动移除
                    violations.append(DriftViolation(
                        kind=DriftKind.SUPERSEDED,
                        old_node_id=existing_id,
                        new_node_id=new_node.id,
                        severity='medium',
                        auto_fix_available=True,
                    ))
                else:
                    # pinned → 警告
                    violations.append(DriftViolation(
                        kind=DriftKind.SUPERSEDED_PINNED,
                        old_node_id=existing_id,
                        new_node_id=new_node.id,
                        severity='high',
                        auto_fix_available=False,
                    ))
    
    return violations

def _is_superseded(old: ConstraintNode, new: ConstraintNode) -> bool:
    """新节点是否取代旧节点。"""
    # 主题相同
    if topic_similarity(old, new) < 0.7:
        return False
    
    # 新节点是更具体版本
    if new.description and old.description:
        if new.description in old.description or is_more_specific(new, old):
            return True
    
    # 时间顺序
    if new.created_at > old.created_at:
        # 时间新 + 主题相似 → 取代
        if topic_similarity(old, new) > 0.85:
            return True
    
    return False
```

---

## 四、漂移修复

### 4.1 修复策略

| 漂移类型 | 自动修复 | 用户确认 |
|---------|---------|---------|
| 显式矛盾 | ❌ | ✅ 必需 |
| 隐式矛盾 | ⚠️ 半自动 | ✅ 推荐 |
| 范围漂移 | ⚠️ 半自动 | ✅ 推荐 |
| 优先级漂移 | ❌ | ✅ 必需 |
| 遗忘漂移(非 pinned) | ✅ | ✅ 通知 |
| 遗忘漂移(pinned) | ❌ | ✅ 警告 |

### 4.2 修复流程

```
Drift Violation
    ↓
[分类] → 自动可修? 用户必需?
    ↓
[自动修复] → 通知用户 + log
    ↓
[用户确认] → 应用 / 拒绝 / 调整
    ↓
[继续]
```

### 4.3 修复算法

```python
class DriftFixer:
    """漂移修复器。"""
    
    async def propose_fix(self, violation: DriftViolation) -> FixProposal:
        """生成修复建议。"""
        
        if violation.kind == DriftKind.DIRECT_CONFLICT:
            return await self._fix_direct_conflict(violation)
        
        if violation.kind == DriftKind.IMPLIED_CONFLICT:
            return await self._fix_implied_conflict(violation)
        
        if violation.kind == DriftKind.SCOPE_EXPANSION:
            return await self._fix_scope_expansion(violation)
        
        if violation.kind == DriftKind.SUPERSEDED:
            return await self._fix_superseded(violation)
        
        return FixProposal.no_fix()
    
    async def _fix_direct_conflict(self, v: DriftViolation) -> FixProposal:
        """修复直接矛盾。"""
        new_node = self.graph.nodes[v.new_node_id]
        old_node = self.graph.nodes[v.existing_node_id]
        
        options = []
        
        # 1. 优先级高的胜
        if old_node.priority > new_node.priority:
            options.append(FixOption.drop(new_node, reason="lower priority"))
        else:
            options.append(FixOption.drop(old_node, reason="lower priority"))
        
        # 2. 用户声明 > agent 推断
        if old_node.provenance == 'user' and new_node.provenance != 'user':
            options.append(FixOption.drop(new_node, reason="user-stated supersedes"))
        
        # 3. pinned > 非 pinned
        if old_node.pinned and not new_node.pinned:
            options.append(FixOption.drop(new_node, reason="user-pinned"))
        
        # 4. 询问用户
        options.append(FixOption.ask_user(
            f"Conflict: {old_node.label} vs {new_node.label}. "
            f"Which one should be kept?"
        ))
        
        # 5. 尝试细化
        refined = self._try_refine(old_node, new_node)
        if refined:
            options.append(FixOption.refine(refined))
        
        return FixProposal(violation=v, options=options)
```

---

## 五、I-12 传播机制

### 5.1 触发场景

```
新需求 R1 加入
    ↓
DependencyTracker 找到所有依赖 R1 的下游节点
    ↓
DriftDetector 对每个下游节点重新检测
    ↓
发现 Violation V1
    ↓
修复 V1
    ↓
V1 的修复可能触发新的 Violation V2
    ↓
递归,直到 fixpoint
```

### 5.2 传播终止条件

```python
def propagate_until_fixpoint(
    self,
    initial_change: GraphChange,
    max_iterations: int = 100,
) -> PropagationResult:
    """传播直到 fixpoint(无新 violation)。"""
    
    visited_changes = set()
    queue = [initial_change]
    all_violations = []
    iterations = 0
    
    while queue and iterations < max_iterations:
        iterations += 1
        change = queue.pop(0)
        
        if change.id in visited_changes:
            continue
        visited_changes.add(change.id)
        
        violations = self.detector.detect(change)
        all_violations.extend(violations)
        
        # 对每个 violation 修复,可能产生新 change
        for v in violations:
            fix_proposal = await self.fixer.propose_fix(v)
            
            if fix_proposal.auto_apply:
                new_change = await self.apply_fix(fix_proposal)
                queue.append(new_change)
    
    return PropagationResult(
        violations=all_violations,
        iterations=iterations,
        reached_fixpoint=len(queue) == 0,
    )
```

---

## 六、性能优化

### 6.1 增量检测

```python
class IncrementalDriftDetector:
    """增量漂移检测,只检查受影响节点。"""
    
    def __init__(self, graph: ConstraintGraph):
        self.graph = graph
        self.cache: dict[tuple[str, str], bool] = {}  # (n1, n2) → contradicts?
    
    def detect_incremental(self, change: GraphChange) -> list[DriftViolation]:
        """仅检查受 change 影响的节点。"""
        
        affected = self._compute_affected(change)
        
        violations = []
        for n1 in affected:
            for n2 in self.graph.nodes:
                if n2 in affected:
                    continue
                
                # 用缓存
                cache_key = (n1.id, n2.id) if n1.id < n2.id else (n2.id, n1.id)
                if cache_key in self.cache:
                    if self.cache[cache_key]:
                        violations.append(DriftViolation(...))
                else:
                    contradict = contradicts(n1, n2)
                    self.cache[cache_key] = contradict
                    if contradict:
                        violations.append(DriftViolation(...))
        
        return violations
```

### 6.2 缓存失效

```python
def invalidate_cache(self, change: GraphChange) -> None:
    """变更后失效相关缓存。"""
    affected = self._compute_affected(change)
    
    to_remove = []
    for (n1, n2) in self.cache:
        if n1 in affected or n2 in affected:
            to_remove.append((n1, n2))
    
    for key in to_remove:
        del self.cache[key]
```

---

## 七、评估指标

### 7.1 检测质量

| 指标 | 目标 | 测量 |
|------|------|------|
| **Precision** | ≥ 90% | 真矛盾 / 检测为矛盾 |
| **Recall** | ≥ 85% | 检测矛盾 / 所有真矛盾 |
| **F1** | ≥ 87% | 2PR/(P+R) |
| **Detection Latency** | < 100ms | 从 change 到 violation |
| **False Positive Rate** | < 10% | |

### 7.2 用户体验

| 指标 | 目标 |
|------|------|
| 误报导致用户疲劳 | < 5 次/天 |
| 用户对修复建议接受率 | ≥ 70% |
| 平均修复时间 | < 30s |

---

## 八、案例研究

### 8.1 案例:多轮对话漂移

对话:
```
Turn 1: User: "用 Python 实现 HTTP 服务器"
Turn 2: User: "支持 1000 并发"
Turn 3: User: "用 Go 实现"  ← 漂移!
```

**Constraint Graph 演化**:
```
Turn 1: {req_python: "implement in python"}
Turn 2: + {req_concurrency: "1000 concurrent"} → implies req_fast_runtime
Turn 3: + {req_go: "implement in go"}
        → conflicts_with req_python!
        → 检测:DIRECT_CONFLICT
```

**修复**:
- FixOption.ask_user
- 或 FixOption.refine: "性能关键用 Go,业务逻辑用 Python"

### 8.2 案例:遗忘漂移

对话:
```
Turn 1: User: "输出必须是英文"
Turn 2-10: 其他需求
Turn 11: User: "翻译成中文"  ← 早期约束被遗忘?
```

**Constraint Graph 检查**:
```
req_english (pinned=True) ← 早期约束
req_translate_chinese (新)
    → 直接矛盾
    → 检测:DIRECT_CONFLICT, severity=high
    → 提示用户:"之前你说输出必须英文,现在要翻译成中文?"
```

**修复**:
- 用户确认: "对,英文 → 中文" → req_english supersede
- 或: "输出仍是英文,但解释用中文" → 细化

---

## 九、与 Claude Code / Codex 对比

| 能力 | Claude Code | Codex | v7 |
|------|-------------|-------|-----|
| 检测矛盾 | 提示 LLM 自检 | 提示 LLM 自检 | **形式化算法** |
| 检测速度 | 秒级 | 秒级 | **< 100ms** |
| 漂移检测 | 无 | 无 | **增量检测** |
| 自动修复 | 建议 | 建议 | **多种选项** |
| 遗忘检测 | 无 | 无 | **I-12 强制** |
| 用户疲劳保护 | 无 | 无 | **缓存 + 优先级** |

---

## 十、反思

**反思 1**:LLM 能否完成形式化检测?
- LLM 适合自然语言,不适合严格形式化
- v7 用 LLM 解析 + 算法验证

**反思 2**:修复建议是否过于激进?
- pinned 节点永不自动移除(用户保护)
- 用户必须确认每次修复
- v7 提供"撤销"机制

**反思 3**:误报成本
- 误报 → 用户疲劳 + 信任下降
- v7 用 precision 优先 + 阈值过滤

**反思 4**:与 Supervisor 集成
- 高 severity 漂移 → Supervisor 必须介入
- 低 severity → 通知用户即可

---

> **下一篇**:[13_INTERACTION_CONSTRAINTS.md](./13_INTERACTION_CONSTRAINTS.md) — 交互约束状态机(防遗忘)