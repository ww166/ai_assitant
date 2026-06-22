# 14 · 任务建模(Task Modeling)

> v7 任务建模是需求工程到任务执行的桥梁。本章定义任务的形式化表示(TaskML)、分解策略、依赖图。

---

## 一、任务建模语言(TaskML)

### 1.1 设计目标

TaskML 是 v7 内部任务表示语言:
- **机器可读**:可被 Kernel 直接执行
- **人可读**:开发者可审计
- **可形式化验证**:依赖、死锁、优先级可推理
- **LLM 友好**:可由 LLM 生成 / 修改

### 1.2 与现有表示对比

| 表示 | 表达力 | 形式化 | LLM 友好 |
|------|--------|--------|---------|
| 自然语言 | 高 | ❌ | ✅ |
| JSON Schema | 中 | 部分 | ✅ |
| YAML | 中 | ❌ | ✅ |
| PDDL(AI planning) | 高 | ✅ | ❌ |
| BPMN | 中 | 部分 | ❌ |
| **TaskML(v7)** | **高** | **✅** | **✅** |

### 1.3 TaskML 设计

TaskML 是 JSON-LD 风格,可嵌入 Markdown 或独立 JSON:

```yaml
# taskml/v1
task:
  id: t_001
  name: "Implement HTTP server"
  goal_id: g_001
  
  type: workflow         # workflow | agent | hybrid
  priority: 0.8
  deadline: 2026-06-30T00:00:00Z
  
  inputs:
    - name: language
      type: enum[python, go, rust]
      required: true
    - name: concurrency
      type: int
      default: 1000
  
  outputs:
    - name: server_binary
      type: file
    - name: benchmark_report
      type: file
  
  decomposition:
    strategy: htn         # htn | dag | linear | llm_free
    children:
      - task: t_002_setup
        type: workflow
      - task: t_003_implement
        type: agent
        depends_on: [t_002_setup]
      - task: t_004_test
        type: workflow
        depends_on: [t_003_implement]
      - task: t_005_benchmark
        type: workflow
        depends_on: [t_004_test]
      - task: t_006_deploy
        type: workflow
        depends_on: [t_005_benchmark]
  
  success_criteria:
    - test: all_unit_tests_pass
    - test: benchmark_concurrency >= 1000
    - test: latency_p99 < 100ms
  
  failure_modes:
    - mode: timeout
      recovery: increase_timeout_or_simplify
    - mode: test_failure
      recovery: replan_or_escalate
  
  constraints:
    - "use_async_io"
    - "code_has_unit_tests"
  
  budget:
    cost_usd: 50.0
    wall_clock_minutes: 120
    iterations: 30
```

---

## 二、任务原语(Task Primitives)

### 2.1 8 个核心原语

```python
class TaskType(str, Enum):
    """任务类型。"""
    
    WORKFLOW = 'workflow'         # 代码主导,固定步骤
    AGENT = 'agent'              # LLM 主导,开放推理
    HYBRID = 'hybrid'             # 混合:workflow + agent 嵌套
    
    # 内部原语(用于 decomposition)
    SEQUENTIAL = 'sequential'     # 顺序
    PARALLEL = 'parallel'         # 并行
    CHOICE = 'choice'             # 选择(运行期决定)
    LOOP = 'loop'                 # 循环
```

### 2.2 任务原语 schema

```python
class TaskPrimitive(BaseModel):
    """v7 任务原语。"""
    
    id: TaskId
    name: str
    description: str
    
    type: TaskType
    priority: float                            # 0.0-1.0
    status: TaskStatus
    
    # 依赖
    depends_on: list[TaskId]
    
    # 资源
    required_resources: list[ResourceId]
    
    # 执行
    executor: AgentProfileId | None
    workflow_id: WorkflowId | None
    
    # 预算
    cost_budget_usd: float | None
    iteration_budget: int | None
    wall_clock_budget_seconds: int | None
    
    # 验证
    success_criteria: list[AcceptanceCriterion]
    
    # 失败处理
    on_failure: FailureStrategy
    
    # 元数据
    created_at: datetime
    created_by: str  # agent / user / system
    pinned: bool
```

---

## 三、任务分解(Task Decomposition)

### 3.1 4 种分解策略

| 策略 | 适用 | 工具 |
|------|------|------|
| **HTN** | 已知方法库 | v6 inherited |
| **DAG** | 步骤并行/串行依赖明确 | TaskML `decomposition.children` |
| **Linear** | 步骤固定顺序 | TaskML `sequential` |
| **LLM-free** | 步骤未知,LLM 决定 | Agent paradigm |

### 3.2 HTN 分解(继承 v6)

```python
class HTNMethod(BaseModel):
    """HTN 方法。"""
    
    name: str
    applicable_conditions: list[str]          # 何时适用
    preconditions: list[FormalSpec]           # 前置条件
    subtasks: list[TaskPrimitive]             # 子任务列表
    decomposition: Literal['sequential', 'parallel', 'choice']
```

### 3.3 DAG 分解(TaskML 核心)

```python
class TaskDAG(BaseModel):
    """任务 DAG(并行 + 串行依赖)。"""
    
    tasks: dict[TaskId, TaskPrimitive]
    edges: list[TaskEdge]                     # depends_on
    
    def topological_order(self) -> list[TaskId]:
        """拓扑排序,生成执行计划。"""
        ...
    
    def critical_path(self) -> list[TaskId]:
        """关键路径(决定总时长)。"""
        ...
    
    def parallel_groups(self) -> list[set[TaskId]]:
        """可并行的任务组。"""
        ...

class TaskEdge(BaseModel):
    """DAG 边(任务依赖)。"""
    source: TaskId
    target: TaskId
    relation: Literal['depends_on', 'blocks', 'informs']
```

### 3.4 自动分解

```python
async def auto_decompose(
    goal: Goal,
    methods: list[HTNMethod],
    llm: LLM,
) -> TaskDAG:
    """自动分解 goal 为 DAG。"""
    
    # 1. 尝试 HTN 匹配
    for method in methods:
        if matches(goal, method.applicable_conditions):
            return build_dag(method.subtasks)
    
    # 2. LLM 分解
    prompt = TASK_DECOMPOSITION_PROMPT.format(
        goal=goal.description,
        criteria=goal.success_criteria,
    )
    
    decomposition = await llm.generate(prompt, schema=TaskDecompositionSchema)
    
    # 3. 验证分解
    validate_decomposition(decomposition)
    
    return TaskDAG(tasks=..., edges=...)
```

---

## 四、任务依赖与排序

### 4.1 依赖类型

```python
class TaskDependency(BaseModel):
    """任务间依赖。"""
    
    source: TaskId
    target: TaskId
    
    type: Literal[
        'hard',          # 硬依赖:target 必须等 source 完成
        'soft',          # 软依赖:prefer target 等 source
        'data',          # 数据依赖:target 需要 source 输出
        'resource',      # 资源依赖:source 和 target 共享资源
    ]
    
    # 软依赖的置信度
    soft_confidence: float | None
    
    # 数据依赖的具体数据
    data_flow: DataFlow | None
```

### 4.2 拓扑排序

```python
def topological_sort(dag: TaskDAG) -> list[TaskId]:
    """拓扑排序(可能多个合法解)。"""
    
    in_degree = {task_id: 0 for task_id in dag.tasks}
    for edge in dag.edges:
        in_degree[edge.target] += 1
    
    queue = [t for t, d in in_degree.items() if d == 0]
    result = []
    
    while queue:
        task_id = queue.pop(0)
        result.append(task_id)
        
        for edge in dag.edges:
            if edge.source == task_id:
                in_degree[edge.target] -= 1
                if in_degree[edge.target] == 0:
                    queue.append(edge.target)
    
    if len(result) != len(dag.tasks):
        raise CyclicDependencyError("cycle detected in task DAG")
    
    return result
```

### 4.3 关键路径(CPM)

```python
def critical_path(dag: TaskDAG, durations: dict[TaskId, float]) -> list[TaskId]:
    """关键路径法(CPM)求最长路径。"""
    
    # Forward pass
    earliest = {task_id: 0.0 for task_id in dag.tasks}
    for task_id in topological_sort(dag):
        for edge in dag.edges:
            if edge.target == task_id:
                earliest[task_id] = max(
                    earliest[task_id],
                    earliest[edge.source] + durations[edge.source]
                )
    
    # Backward pass
    latest = {task_id: max(earliest.values()) for task_id in dag.tasks}
    for task_id in reversed(topological_sort(dag)):
        for edge in dag.edges:
            if edge.source == task_id:
                latest[task_id] = min(
                    latest[task_id],
                    latest[edge.target] - durations[task_id]
                )
    
    # Critical: slack = 0
    critical = []
    for task_id in dag.tasks:
        if abs(earliest[task_id] - latest[task_id]) < 1e-6:
            critical.append(task_id)
    
    return critical
```

---

## 五、任务并行与调度

### 5.1 并行粒度

```python
class ParallelismLevel(str, Enum):
    NONE = 'none'                  # 完全串行
    SUBTASK = 'subtask'             # 子任务并行
    OPERATION = 'operation'         # Operation 并行(在 subagent 中)
    TURN = 'turn'                  # Turn 并行(罕见)
```

### 5.2 并行策略

```python
async def execute_parallel(
    tasks: list[TaskPrimitive],
    max_concurrency: int = 5,
) -> list[TaskResult]:
    """并行执行任务,带信号量限制。"""
    
    semaphore = asyncio.Semaphore(max_concurrency)
    
    async def execute_one(task: TaskPrimitive) -> TaskResult:
        async with semaphore:
            return await execute_task(task)
    
    results = await asyncio.gather(
        *[execute_one(t) for t in tasks],
        return_exceptions=True,
    )
    
    # 处理失败
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            handle_task_failure(tasks[i], result)
    
    return results
```

### 5.3 调度策略

| 策略 | 适用 | 行为 |
|------|------|------|
| **FIFO** | 默认 | 按创建顺序 |
| **Priority** | 多任务 | 按 priority 排序 |
| **Critical Path** | 时间敏感 | 关键路径优先 |
| **Shortest First** | 资源有限 | 短任务优先 |
| **Deadline** | 有 deadline | 最早 deadline 优先 |
| **Resource-aware** | 资源约束 | 资源可用优先 |

```python
class TaskScheduler:
    """任务调度器。"""
    
    def __init__(self, strategy: Literal['fifo', 'priority', 'critical_path', 'shortest_first', 'deadline', 'resource_aware']):
        self.strategy = strategy
    
    async def next_task(self, ready_queue: list[TaskPrimitive]) -> TaskPrimitive:
        """从 ready queue 选下一个任务。"""
        
        if self.strategy == 'fifo':
            return ready_queue[0]
        
        elif self.strategy == 'priority':
            return max(ready_queue, key=lambda t: t.priority)
        
        elif self.strategy == 'shortest_first':
            return min(ready_queue, key=lambda t: t.estimated_duration)
        
        elif self.strategy == 'deadline':
            return min(ready_queue, key=lambda t: t.deadline or datetime.max)
        
        # ...
```

---

## 六、任务执行与状态

### 6.1 任务状态机

详见 [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md)。

### 6.2 任务结果

```python
@dataclass
class TaskResult:
    """任务执行结果。"""
    
    task_id: TaskId
    status: TaskStatus
    output: Any                              # 任务输出
    
    # 度量
    duration_seconds: float
    cost_usd: float
    iterations: int
    
    # 产出
    artifacts: list[Artifact]               # 文件 / 数据
    observations: list[Observation]
    
    # 元数据
    started_at: datetime
    finished_at: datetime
    error: V7Error | None
```

---

## 七、与 LLM 集成

### 7.1 LLM 生成 TaskML

```python
TASK_DECOMPOSITION_PROMPT = """
You are a task decomposition expert. Given a goal, decompose it into a task DAG.

Goal: {goal}
Success Criteria: {criteria}
Constraints: {constraints}
Budget: {budget}

Output a TaskML JSON with:
- tasks: list of task primitives
- edges: dependencies
- critical_path: estimated critical tasks

Use the following patterns:
- SEQUENTIAL for fixed-order steps
- PARALLEL for independent steps
- CHOICE for runtime-decision steps

Each task must have:
- id (unique)
- name (short)
- description (1 sentence)
- type (workflow/agent/hybrid)
- estimated_duration_minutes
- dependencies
"""
```

### 7.2 LLM 修改 TaskML

```python
TASK_MODIFICATION_PROMPT = """
You are a task modification expert. Given an existing TaskML and a modification request, output the modified TaskML.

Existing TaskML:
```yaml
{existing_taskml}
```

Modification: {modification_request}

Output the modified TaskML with clear annotations of changes.
"""
```

---

## 八、案例研究

### 8.1 案例:部署 Web 应用

```yaml
task:
  id: deploy_webapp
  goal_id: g_deploy
  
  decomposition:
    strategy: dag
    children:
      - id: build
        type: workflow
        estimated_duration: 5m
        
      - id: test_unit
        type: workflow
        depends_on: [build]
        estimated_duration: 2m
      
      - id: test_integration
        type: workflow
        depends_on: [build]
        estimated_duration: 5m
      
      - id: test_e2e
        type: agent           # LLM-driven e2e test gen
        depends_on: [build]
        estimated_duration: 10m
      
      - id: deploy_staging
        type: workflow
        depends_on: [test_unit, test_integration, test_e2e]
        estimated_duration: 3m
      
      - id: smoke_test_staging
        type: agent
        depends_on: [deploy_staging]
        estimated_duration: 5m
      
      - id: deploy_production
        type: workflow
        depends_on: [smoke_test_staging]
        requires_approval: true   # 用户必须批准
        estimated_duration: 3m
  
  critical_path: [build, test_e2e, deploy_staging, smoke_test_staging, deploy_production]
  total_estimated_duration: 26m
```

**分析**:
- test_unit, test_integration, test_e2e 可并行(都在 build 之后)
- 关键路径:build → test_e2e(最长) → deploy_staging → smoke_test_staging → deploy_production
- deploy_production 需用户批准(伦理约束)

### 8.2 案例:动态分解(LLM 自由)

```yaml
task:
  id: research_topic
  goal_id: g_research
  
  decomposition:
    strategy: llm_free       # 完全 LLM 决定
  
  # 无预定义子任务
  # LLM 在执行中动态生成子任务
```

执行时:
```
LLM 决定: 研究分 4 个子主题
生成: subtask_1, subtask_2, subtask_3, subtask_4
执行: 并行(各自独立)
汇总: synthesis_task
```

---

## 九、任务 vs Action vs Operation

| 抽象 | 层级 | 视角 | 示例 |
|------|------|------|------|
| **Task** | 业务层 | 用户视角 | "实现 HTTP 服务器" |
| **Action** | Kernel 层 | 系统视角 | "调用 tool: write_file" |
| **Operation** | 运行时层 | 资源视角 | "session.prompt('...')" |

**映射**:
```
Task → (decomposed to) → Subtask → ... → Action(s) → Operation(s) → Turn(s)
```

---

## 十、反思

**反思 1**:TaskML 复杂度
- YAML schema 多,可能让用户门槛高
- v7 提供 GUI 编辑器 + 模板
- LLM 可自动生成

**反思 2**:分解质量
- LLM 分解可能不合理(任务太大/太小/有错)
- v7 用 PMC(Planner, Monitor, Critic)三层保障

**反思 3**:依赖爆炸
- 复杂项目可能有 1000+ 任务
- v7 用分层任务 + 抽象

**反思 4**:动态调整
- 长任务执行中可能需重排
- v7 用 Plan Repair 算法

---

> **下一篇**:[15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md) — Petri Net / State Chart 形式化生命周期