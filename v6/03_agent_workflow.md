# 03 · Agent ⊥ Workflow(平行范式)

> v6 把 Anthropic 的 agent vs workflow 区分([CMP-1/§3.4](../v5/compired_0619.md))做成**first-class 平行范式**。
> 用户按任务特征选范式;两种范式共享 §01 的 5 级运行时,但**不共享** 4 级认知层次。

---

## 一、为什么需要两种范式

### 1.1 Anthropic 官方区分(原文)

来自 `Building Effective Agents`(2024-12,Erik S. & Barry Zhang)[官方·Anthropic]:

> **Workflows** are systems where LLMs and tools are orchestrated through **predefined code paths**.
>
> **Agents** are systems where LLMs dynamically direct their own processes and tool usage, **maintaining control over how they accomplish tasks**.

### 1.2 v5 的不足

v5 §03 的 4 级层次模型(Goal → Subgoal → Plan → Action)其实是 **Agent 范式的一种** —— LLM 自主规划。

v5 缺**workflow 范式** —— 代码主导、LLM 辅助的模式。

[CMP-4/§4.2.7](../v5/compired_0619_4.md) 已经指出:v5 §03 应在 §03 加入 Workflow 概念。

### 1.3 v6 决策:**两种平行 first-class**

```
v6 用户面对一个任务,先选范式:

   任务可清晰拆为固定步骤?
   ├ 是 → Workflow(代码主导)
   │      └─ 5 种 Anthropic 标准 pattern
   └ 否 → Agent(LLM 自主)
          └─ 4 级层次模型(v5 §03)
```

---

## 二、范式 1:Workflow(代码主导)

### 2.1 Anthropic 5 种 Workflow 模式(全部实施)

来自 Anthropic Building Effective Agents [官方]:

| 模式 | 何时用 | v6 模块 |
|------|--------|---------|
| **Prompt Chaining** | 任务清晰拆为固定串行子任务 | `v6/workflow/chain.py` |
| **Routing** | 输入分类后走不同路径 | `v6/workflow/router.py` |
| **Parallelization** | Sectioning(切分)/ Voting(投票) | `v6/workflow/parallel.py` |
| **Orchestrator-Workers** | 子任务动态拆,中心 LLM 综合 | `v6/workflow/orchestrator.py` |
| **Evaluator-Optimizer** | 生成+反馈+精化迭代 | `v6/workflow/eval_opt.py` |

### 2.2 Workflow 类型定义

```python
# v6/workflow/types.py
from typing import Protocol, TypeVar, Generic

TInput = TypeVar('TInput')
TOutput = TypeVar('TOutput')

class Workflow(Protocol, Generic[TInput, TOutput]):
    """Workflow 是 code-driven。用户写普通函数,
    在关键节点调用 LLM。LLM 不决定 control flow。"""
    name: str
    
    async def run(self, ctx: RunContext, input: TInput) -> TOutput:
        ...

@dataclass
class RunContext:
    """每个 Workflow run 的上下文。
    
    类型级区分:有 run_id,不是 operation_id 或 dispatch_id。
    """
    id: RunId                           # 见 [§01/§04]
    workflow_name: str
    started_at: datetime
    cost_tracker: CostTracker
    tracer: OTelTracer
    
    async def init(self, agent: CreatedAgent) -> Harness:
        """workflow 内可初始化 local agent。"""
        ...
```

### 2.3 示例:Prompt Chaining

```python
# v6/workflows/translate_doc.py
@workflow
def translate_doc() -> Workflow:
    async def run(ctx: RunContext, input: TranslateInput) -> TranslateOutput:
        # 步骤 1:写大纲
        outline = await call_llm(ctx, prompt=f"Write outline for: {input.topic}")
        
        # 程序化 gate
        if len(outline) < 100:
            raise WorkflowGateError("outline too short", details={'outline': outline})
        
        # 步骤 2:写文档
        doc = await call_llm(ctx, prompt=f"Write doc based on outline:\n{outline}")
        
        # 步骤 3:翻译
        translated = await call_llm(ctx, prompt=f"Translate to {input.lang}:\n{doc}")
        
        return TranslateOutput(content=translated)
    
    return Workflow(name="translate_doc", run=run)
```

### 2.4 示例:Orchestrator-Workers(代码自动 fan-out)

```python
# v6/workflows/research.py
async def run(ctx: RunContext, input: ResearchInput) -> ResearchOutput:
    # 1. 主 LLM 分析任务,生成子任务列表
    subtasks = await ctx.harness.session("planner").prompt(
        f"Decompose this research task into 3-5 subtasks: {input.question}",
        schema=SubtasksList,
    )
    
    # 2. 并行 fan-out 子任务到 worker agent
    workers = [
        ctx.init(research_worker_agent) for _ in subtasks.items
    ]
    results = await asyncio.gather(*[
        w.sessions.create(f"sub-{i}").prompt(st.prompt)
        for i, (w, st) in enumerate(zip(workers, subtasks.items))
    ])
    
    # 3. 主 LLM 综合
    synthesis = await ctx.harness.session("synthesizer").prompt(
        f"Synthesize: {results}",
        schema=ResearchOutput,
    )
    
    return synthesis
```

---

## 三、范式 2:Agent(LLM 自主)

### 3.1 4 级认知层次(继承 v5 §03)

```
Goal(小时-天) —— Human 输入,Meta-Controller 选
  └ Subgoal(分钟-小时)—— Planner 分解
       └ Plan(秒-分钟)—— Planner 规划
            └ Action(毫秒-秒)—— Executor 执行
```

详见 [01_microkernel.md](./01_microkernel.md) §2。

### 3.2 HTN + LLM fallback(继承 v5 §03.3)

v5 §03.3 设计:
- 优先 HTN(领域知识方法库)
- HTN 无匹配 → LLM 自由分解

v6 保留此设计,加 2 处精炼:
- ✅ HTN 方法库 schema 兼容 **Flue blueprint**(JSON frontmatter + Markdown body)
- ✅ LLM fallback 启用 prompt cache(不变量 I-4)

### 3.3 Replanning(继承 v5 §03.5,精炼)

```python
class Planner:
    async def replan(
        self,
        goal: Goal,
        beliefs: list[Belief],
        critic_advisory: Value,           # advisory only, see §01.2.6
    ) -> Plan:
        # 1. 保留成功 actions
        # 2. 失败 actions 转 belief("方法 X 在场景 Y 不工作")
        # 3. 检索 Skill Library(相似成功经验)
        # 4. 用 LLM 综合规划
        # ⚠️ v5 设计 max_replan_count_per_goal=5,v6 改为 budget 驱动:
        #     - 不限次数,但 cost_budget 限总成本
        ...
```

### 3.4 Iterative Self-Verification(继承 v5 §03.4)

3 层验证(工具/结果/意图)保留。详见 §01 不变量 I-2(每步必产生 Observation)。

---

## 四、Run vs Operation vs Dispatch(类型级强制)

来自 §01 + [CMP-4/§1.2 F-ABS-4](../v5/compired_0619_4.md):

```python
# v6/protocol/identifiers.py
class RunId(NewType): ...           # 只属于 Workflow
class OperationId(NewType): ...     # 只属于 Agent Session 内调用
class DispatchId(NewType): ...      # 只属于 Agent inbound event(webhook/timer)

# API 强类型
async def get_run(run_id: RunId) -> Run: ...              # 编译期防混淆
async def get_operation(op_id: OperationId) -> Operation: ...
async def get_dispatch(disp_id: DispatchId) -> Dispatch: ...
```

**为什么强制**:
- Run、Operation、Dispatch 有不同生命周期 / 计费 / 持久化策略
- Hermes 的"delegate vs cron vs background"区分([CMP-3/H-ORCH-3](../v5/compired_0619_3.md))与 Flue 一致
- 类型级区分胜过文档约定

---

## 五、何时选 Workflow 何时选 Agent

### 5.1 决策表

| 任务特征 | 选 Workflow | 选 Agent |
|---------|-----------|---------|
| 步骤数已知 | ✅ | ❌ |
| 步骤顺序固定 | ✅ | ❌ |
| 中间需 deterministic gate | ✅ | ❌ |
| 需要 SLA 保证 | ✅ | ❌ |
| 需开放推理 | ❌ | ✅ |
| 步骤数不可预测 | ❌ | ✅ |
| 任务空间开放 | ❌ | ✅ |
| 需课程学习 / 涌现 | ❌ | ✅ |

### 5.2 Anthropic 官方建议(原文 [CMP-1/§3.4](../v5/compired_0619.md))

> "When more complexity is warranted, **workflows offer predictability and consistency** for well-defined tasks, whereas **agents are the better option when flexibility and model-driven decision-making are needed at scale**."

### 5.3 v6 默认偏好

**v6 默认推 Workflow** —— 除非任务确实开放(满足 §5.1 表右列任一)。原因:
- Workflow 更可观察、可计费、可 SLA
- Agent 是 v5 独立价值,但成本高、不可预测
- Anthropic 官方"start with workflow, escalate to agent"

---

## 六、Agent ↔ Workflow 互相嵌套

### 6.1 Workflow 中嵌 Agent

```python
async def run(ctx: RunContext, input):
    # 步骤 1:代码逻辑
    data = await fetch_data(input)
    
    # 步骤 2:嵌入 agent 做开放推理
    harness = await ctx.init(triage_agent)
    diagnosis = await harness.session("triage").prompt(
        f"Diagnose: {data}",
        schema=Diagnosis,
    )
    
    # 步骤 3:回到代码逻辑
    return finalize(diagnosis)
```

### 6.2 Agent 中嵌 Workflow

```python
# Agent 的某个 action 是 "subgoal = run a workflow"
class WorkflowSubgoalAction(Action):
    type = ActionType.SUBGOAL
    workflow_name: str
    workflow_input: dict
    
async def executor_execute(self, action: Action) -> Observation:
    if isinstance(action, WorkflowSubgoalAction):
        wf = workflow_registry.get(action.workflow_name)
        result = await wf.run(ctx, action.workflow_input)
        return Observation(raw=result, interpretation=f"workflow {action.workflow_name} completed")
```

### 6.3 嵌套约束

**反递归原则**(借 Flue [CMP-4/F-TOOL-3]):
- Workflow 可嵌 Agent
- Agent 可嵌 Workflow
- **Agent 可嵌 Agent(subagent),但子 agent 不能再嵌 agent**(反递归)
- Workflow 可嵌 Workflow,但 `max_workflow_depth = 3`(防失控)

---

## 七、Workflow 的 Durability

### 7.1 设计(借 Flue Durability + Hermes Cron)

```python
@dataclass(frozen=True)
class DurabilitySettings:
    max_attempts: int = 3
    timeout_ms: int = 60_000
    retry_backoff_ms: int = 5_000
    retry_jitter_ms: int = 1_000

class DurableWorkflow:
    """workflow 可以是 durable:
    - 每步 commit
    - 失败可 resume
    - 超过 max_attempts 进入 failed 状态
    """
    durability: DurabilitySettings
    
    async def run_with_durability(self, ctx: RunContext, input):
        for attempt in range(self.durability.max_attempts):
            try:
                return await self.run(ctx, input)
            except TransientError as e:
                await sleep_with_backoff(self.durability, attempt)
        raise WorkflowMaxAttemptsExceededError(...)
```

### 7.2 Durable vs in-turn 区分(借 Hermes)

来自 [CMP-3/H-ORCH-3](../v5/compired_0619_3.md):
> "delegate_task is NOT durable. For long-running work that must outlive the current turn, use cronjob or terminal(background=True) instead."

v6 同样:
- `session.prompt()` / `session.task()`:**in-turn**,parent wait child
- `harness.dispatch()`:**durable**,异步,有 dispatch_id
- `cron job`:**scheduled durable**,详见 §08

---

## 八、设计决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Workflow / Agent | 只一种 / 两种平行 / Workflow 为主 | **两种 first-class 平行** | Anthropic 官方区分 |
| Workflow 默认推荐? | Agent / Workflow | **Workflow** | predictability + SLA |
| 嵌套规则 | 无限嵌套 / 禁止 / 有限 | **有限**(agent 1 级 sub,workflow 3 级) | Hermes/Flue 生产经验 |
| Replan 上限 | 次数 / 时间 / cost | **cost(budget 驱动)** | I-6 cost-aware |
| 4 级层次留不留 | 留 / 平 / 减少 | **留**(Agent 范式内) | v5 独立价值 |
| Durability | always / never / opt-in | **opt-in**(Durability settings) | 兼顾灵活与可控 |

---

> 下一篇:[04_context_memory.md](./04_context_memory.md) — Context 管理 + Belief + MemoryProvider
