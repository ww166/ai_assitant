# 30 · Agent ⊥ Workflow 平行范式(继承 v6)

> 继承 v6 §03 + 增强:加入多 Agent 范式(Contract Net / Auction / Consensus)。

---

## 一、范式总览

```
v7 用户面对一个任务,先选范式:

任务可清晰拆为固定步骤?
├ 是 → Workflow(代码主导)
│      └─ 5 种 Anthropic 标准 pattern + v7 多 Agent Workflow
└ 否 → Agent(LLM 自主)
       └─ 4 级层次模型(v5/v6 继承) + v7 自反思

复杂任务需要多 Agent 协作?
├ 是 → Multi-Agent
│      └─ Delegate / Kanban / Cron / Contract Net / Auction / Consensus
└ 否 → 单 Agent 足够
```

---

## 二、Workflow 范式(继承 v6)

### 2.1 5 种 Anthropic 标准 Pattern

| Pattern | 适用 | v7 模块 |
|---------|------|---------|
| **Prompt Chaining** | 任务清晰拆为固定串行子任务 | `v7/workflow/chain.py` |
| **Routing** | 输入分类后走不同路径 | `v7/workflow/router.py` |
| **Parallelization** | Sectioning(切分)/ Voting(投票) | `v7/workflow/parallel.py` |
| **Orchestrator-Workers** | 子任务动态拆,中心 LLM 综合 | `v7/workflow/orchestrator.py` |
| **Evaluator-Optimizer** | 生成+反馈+精化迭代 | `v7/workflow/eval_opt.py` |

### 2.2 v7 新增:Multi-Agent Workflow

```python
# v7/workflow/multi_agent_research.py
@workflow
def multi_agent_research() -> Workflow:
    async def run(ctx: RunContext, input: ResearchInput) -> ResearchOutput:
        # 1. Orchestrator 拆任务
        subtasks = await ctx.harness.session('orchestrator').prompt(
            f"Decompose: {input.question}",
            schema=SubtasksList,
        )
        
        # 2. 多个 worker Agent 并行
        results = await asyncio.gather(*[
            ctx.init(research_worker).session(f'sub-{i}').prompt(st.prompt)
            for i, st in enumerate(subtasks)
        ])
        
        # 3. Consensus:多 worker 投票/仲裁(NEW v7)
        consensus_result = await consensus_aggregate(results, method='majority')
        
        # 4. Synthesizer 综合
        return await ctx.harness.session('synthesizer').prompt(
            f"Synthesize: {consensus_result}",
            schema=ResearchOutput,
        )
    
    return Workflow(name='multi_agent_research', run=run)
```

---

## 三、Agent 范式(继承 v6)

### 3.1 4 级认知层次(继承 v5)

```
Goal(小时-天) —— Human 输入,Meta-Controller 选
  └ Subgoal(分钟-小时)—— Planner 分解
       └ Plan(秒-分钟)—— Planner 规划
            └ Action(毫秒-秒)—— Executor 执行
```

### 3.2 v7 增强

- **5 原语 → 8 原语**:增加 Request/Constraint/Contract
- **Critic advisory → Critic + Supervisor**:v7 监督更结构化
- **HTN + LLM fallback**:v7 增加 v7 LLM 元认知 fallback

详见 [20_KERNEL_ARCHITECTURE.md](./20_KERNEL_ARCHITECTURE.md) + [23_EXECUTION_LOOP.md](./23_EXECUTION_LOOP.md)。

---

## 四、多 Agent 范式(v7 增强)

### 4.1 6 种多 Agent 协作机制

| 机制 | 同步 | Durable | 标识 | 适用 |
|------|------|---------|------|------|
| **Delegate** (v6 继承) | 同步 | ❌ | OperationId | 短任务 |
| **Kanban** (v6 继承) | 异步 | ✅ | KanbanTaskId | 长任务 |
| **Cron** (v6 继承) | 定时异步 | ✅ | DispatchId | 定时 |
| **Contract Net** (**v7 新增**) | 异步 | ✅ | ContractId | 任务分配 |
| **Auction** (**v7 新增**) | 异步 | ✅ | AuctionId | 资源竞争 |
| **Consensus** (**v7 新增**) | 同步/异步 | ✅ | ConsensusId | 决策 |

### 4.2 选择决策树

```
需要多 Agent?
├ 否 → 单 Agent
└ 是
   ├ 同步等结果? → Delegate
   ├ 长任务异步? → Kanban
   ├ 定时触发? → Cron
   ├ 任务分配? → Contract Net
   ├ 资源竞争? → Auction
   └ 决策冲突? → Consensus
```

---

## 五、何时选 Workflow 何时选 Agent

### 5.1 决策表(继承 v6)

| 任务特征 | Workflow | Agent |
|---------|----------|-------|
| 步骤数已知 | ✅ | ❌ |
| 步骤顺序固定 | ✅ | ❌ |
| 中间需 deterministic gate | ✅ | ❌ |
| 需要 SLA 保证 | ✅ | ❌ |
| 需开放推理 | ❌ | ✅ |
| 步骤数不可预测 | ❌ | ✅ |
| 任务空间开放 | ❌ | ✅ |

### 5.2 v7 默认偏好

继承 v6:**默认推 Workflow**,除非任务确实开放。

---

## 六、Agent ↔ Workflow 互相嵌套(继承 v6)

继承 v6 嵌套规则:
- Workflow 可嵌 Agent ✅
- Agent 可嵌 Workflow ✅
- **Agent 可嵌 Agent,但子 agent 不能再嵌 agent**(反递归)
- Workflow 可嵌 Workflow,但 `max_workflow_depth = 3`

---

## 七、Durability(继承 v6)

```python
@dataclass(frozen=True)
class DurabilitySettings:
    max_attempts: int = 3
    timeout_ms: int = 60_000
    retry_backoff_ms: int = 5_000
    retry_jitter_ms: int = 1_000
```

详见 [v6/03_agent_workflow.md §7](../v6/03_agent_workflow.md)。

---

## 八、v7 新增:Run / Operation / Dispatch / Supervision 类型级区分

```python
class RunId(NewType): ...
class OperationId(NewType): ...
class DispatchId(NewType): ...
class SupervisionId(NewType): ...    # v7 新增
```

每种 ID 是不同类型,API 强类型,编译期防混淆。

---

## 九、设计决策辩论

| 决策 | 备选 | v7 选择 | 理由 |
|------|------|---------|------|
| Workflow / Agent | 只一种 / 两种平行 / Workflow 为主 | **两种 first-class 平行** | Anthropic 官方 |
| 多 Agent 机制数 | 3 / 6 / 10 | **6**(v6 3 + v7 3) | 形式化协议 |
| 嵌套规则 | 无限 / 禁止 / 有限 | **有限**(agent 1 级 sub,workflow 3 级) | 生产经验 |
| Replan 上限 | 次数 / 时间 / cost | **cost(budget 驱动)** | I-6 |
| 4 级层次留不留 | 留 / 平 / 减少 | **留**(Agent 范式内) | v5 独立价值 |
| Durability | always / never / opt-in | **opt-in** | 灵活 |

---

## 十、反思

**反思 1**:范式数量
- v7 8 范式(vs v6 3),增加 167%
- 但每个范式独立,有清晰适用边界

**反思 2**:选择负担
- 用户需先判断范式
- v7 提供 auto-suggest + LLM 建议

**反思 3**:Multi-Agent 复杂度
- 6 种多 Agent 机制,用户可能混淆
- v7 用 LLM + heuristic 推荐

**反思 4**:形式化协议覆盖
- Contract Net / Auction / Consensus 是 v7 关键创新
- 详见 [34_CONTRACT_NET.md](./34_CONTRACT_NET.md) / [35_AUCTION.md](./35_AUCTION.md) / [36_CONSENSUS.md](./36_CONSENSUS.md)

---

> **下一篇**:[31_DELEGATION.md](./31_DELEGATION.md) — Delegate(同步 in-turn)
> 或直达多 Agent 形式化协议:[34_CONTRACT_NET.md](./34_CONTRACT_NET.md)