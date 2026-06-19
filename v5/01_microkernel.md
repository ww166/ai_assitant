# 01 · 微内核（Microkernel）

> v5 的绝对核心：**5 个原语** + **3 条不变量**。
> 一切（agent、记忆、规划、工具、学习）都建立在这 5 个原语之上。
> 类比 Unix 内核：文件、进程、管道——整个系统建立在这 3 个概念之上。

---

## 一、为什么必须是微内核

### 1.1 借鉴：Tanenbaum-Torvalds 之争（1992）

1992 年，Andrew Tanenbaum（Minix 操作系统教授，著《现代操作系统》）与 Linus Torvalds（Linux 作者）在 Usenet 公开辩论：

- **Tanenbaum 主张微内核**：内核**只**做最基本的事（IPC、调度、虚拟地址），其他（文件系统、设备驱动、网络栈）都在用户态作为服务进程
- **Torvalds 主张宏内核**：所有事都在内核里，效率高
- **历史结果**：Linux 宏内核赢了通用计算；但 **QNX、seL4、L4 系列微内核**在嵌入式、航空、军事领域是绝对主流

> 来源：[Wikipedia: Microkernel](https://en.wikipedia.org/wiki/Microkernel) [已验证·官方]

### 1.2 对 v5 的启示

AI 系统的"内核"——核心循环——比 Linux 内核变化更频繁：
- 模型每 3-6 个月升级一次（Claude 4 → 4.5 → 4.6）
- 工具集每月都在变（MCP server 不断新增）
- 用户的"任务"千变万化

如果内核耦合了"Claude 怎么调用"或"Ollama 怎么接入"，每次升级都要改内核，**不可接受**。

**v5 决策**：采用**微内核**——内核只包含 5 个抽象原语，所有具体实现（Claude 接入、工具实现、记忆后端）在用户态。

---

## 二、5 个原语（绝对最小集）

```
              ┌─────────────────────┐
              │       GOAL          │  目标
              │   (what & why)      │  "完成 X 因为 Y"
              └──────────┬──────────┘
                         │ generate
              ┌──────────▼──────────┐
              │       PLAN          │  计划
              │   (how)             │  "步骤 1, 2, 3..."
              └──────────┬──────────┘
                         │ decompose
              ┌──────────▼──────────┐
              │      ACTION         │  动作
              │   (do)              │  调用工具/询问用户
              └──────────┬──────────┘
                         │ produce
              ┌──────────▼──────────┐
              │    OBSERVATION      │  观察
              │   (what happened)   │  "工具返回了 X"
              └──────────┬──────────┘
                         │ update
              ┌──────────▼──────────┐
              │      BELIEF         │  信念
              │   (what's true)     │  世界模型更新
              └──────────┬──────────┘
                         │ evaluate
              ┌──────────▼──────────┐
              │      VALUE          │  价值
              │   (how good)        │  评分 / 效用函数
              └─────────────────────┘
```

### 2.1 GOAL（目标）

```typescript
interface Goal {
  id: GoalId;                          // 唯一 ID
  description: string;                 // 人类语言描述（"清理下载文件夹"）
  successCriteria: Criterion[];        // 验收标准
  priority: number;                    // 0-1
  parentGoalId?: GoalId;               // 父目标（子目标）
  status: 'pending' | 'active' | 'achieved' | 'failed' | 'abandoned';
  createdAt: ISODate;
  // 上下文（从世界模型注入）
  context?: { beliefSnapshot: BeliefId };
}
```

**关键约束**：
- Goal **必须**有 success criteria（否则无法判断完成）
- Goal **可以**嵌套（subgoal）
- Goal 是**纯文本+结构化**，可读、可修改

### 2.2 PLAN（计划）

```typescript
interface Plan {
  id: PlanId;
  goalId: GoalId;
  // 层次结构
  steps: PlanStep[];                   // 可包含子 plan
  graph: PlanGraph;                    // 依赖图（DAG）
  // 资源
  estimatedCost: { tokens: number; dollars: number; time: number };
  // 反思
  rationale: string;                    // "为什么这样规划"
  confidence: number;                  // 0-1
  // 状态
  status: 'drafted' | 'executing' | 'completed' | 'replanning';
}
```

**关键约束**：
- Plan **是** DAG，不强制线性
- Plan **包含** rationale（"为什么"），便于反思时检查
- Plan **可重规划**（replan）：执行中发现偏差时重做

### 2.3 ACTION（动作）

```typescript
interface Action {
  id: ActionId;
  planId: PlanId;
  type: ActionType;                    // 'tool_call' | 'ask_user' | 'subgoal' | 'observe_only'
  specification: any;                   // 工具调用参数 / 用户问题 / 子目标描述
  // 风险标注
  riskLevel: 'read' | 'local_write' | 'remote' | 'irreversible';
  // 执行
  status: 'pending' | 'awaiting_permission' | 'running' | 'succeeded' | 'failed' | 'denied';
  // 时间
  startedAt?: ISODate;
  finishedAt?: ISODate;
}
```

**关键约束**：
- Action **可分** 4 个 type，对应不同执行路径
- Action **必须**有 riskLevel（驱动权限门控）
- Action **有**完整时间线（用于反思和审计）

### 2.4 OBSERVATION（观察）

```typescript
interface Observation {
  id: ObservationId;
  actionId: ActionId;
  // 原始数据
  raw: any;                            // 工具返回 / 用户回答
  // 解释（LLM 生成）
  interpretation: string;              // "这意味着..."
  // 与期望对比
  matchedExpectation: boolean;
  discrepancy?: string;
  // 副作用记录
  sideEffects: SideEffect[];
  // 时间
  timestamp: ISODate;
}
```

**关键约束**：
- Observation **分** raw 和 interpretation（分离"事实"与"理解"）
- Observation **必须**对比期望（驱动反思）
- Observation **记录**副作用（让世界模型准确）

### 2.5 BELIEF（信念）

```typescript
interface Belief {
  id: BeliefId;
  // 内容（事实陈述）
  claim: string;                       // "用户偏好中文回复"
  // 元数据
  confidence: number;                  // 0-1（不是 1.0 的都不绝对）
  source: 'user' | 'observation' | 'inference' | 'external';
  evidenceRefs: string[];              // 支撑这个信念的观察 ID
  // 时效
  createdAt: ISODate;
  expiresAt?: ISODate;
  // 关系
  contradicts?: BeliefId[];            // 与哪些信念冲突
  supersedes?: BeliefId[];             // 取代了哪些
}
```

**关键约束**：
- Belief **永远**带 confidence（**不**用布尔）
- Belief **永远**带 evidence（可追溯）
- Belief **可以**失效（expiresAt）
- Belief **可以**冲突（contradicts）—— 系统应处理而不回避

### 2.6 VALUE（价值）

```typescript
interface Value {
  id: ValueId;
  // 评分维度
  dimensions: {
    progress: number;                  // 0-1，goal 完成度
    confidence: number;                // 0-1，达成确定性
    cost: number;                      // 实际花费
    risk: number;                      // 0-1，失败概率
    alignment: number;                 // 0-1，与用户意图匹配
  };
  // 复合分
  utility: number;                     // 加权后的总效用
  // 决策建议
  recommendation: 'continue' | 'replan' | 'escalate' | 'abandon';
  reason: string;
}
```

**关键约束**：
- Value **是**多维度评分，**不是**单一标量
- Value **生成**可执行建议（continue / replan / escalate / abandon）
- Value **驱动**下一次决策（replanning 触发、用户升级触发）

---

## 三、3 条不变量（绝对不能破坏）

### 3.1 不变量 1：一切都是文本/JSON

```python
# 所有原语都是纯数据
goal: dict = {...}      # JSON serializable
plan: dict = {...}
action: dict = {...}
observation: dict = {...}
belief: dict = {...}
value: dict = {...}

# 没有"隐藏状态"——任何子系统的内部状态必须可序列化
# 引用 Eric Raymond: "Text is the universal interface" (TAOUP)
```

**意义**：
- 任何状态都可读、可编辑、可传输
- 任何子系统崩溃，重启后可从文本恢复
- 人类可直接 `cat belief.json | jq` 查看当前世界模型

### 3.2 不变量 2：每一步都产生 Observation + Belief 更新

```python
# 任何 Action 之后，必须：
def after_action(action: Action) -> None:
    obs = observe(action)                    # 客观数据
    update_beliefs(obs)                      # 更新世界模型
    log(obs)                                 # 永久记录
    if obs.discrepancy:
        replan_or_reflect()                  # 触发反思
```

**意义**：
- 没有"只执行不观察"的盲动作
- 世界模型永远在演化
- 失败可恢复

### 3.3 不变量 3：可重放 / 可重建

```python
# 给定 trace + checkpoint，可重建任何时刻的完整状态
def rebuild_state(checkpoint_id: str) -> State:
    # 1. 加载 checkpoint
    cp = load_checkpoint(checkpoint_id)
    # 2. 重放 trace 中所有 observation
    for obs in cp.observations:
        update_beliefs(obs)              # 纯函数式
    # 3. 重建 plan
    plan = reconstruct_plan(cp.actions)
    return State(plan=plan, beliefs=beliefs)
```

**意义**：
- 不需要保留运行时内存，重启即可
- 可以离线"重放"过去任务用于学习
- 可以"假设分析"（如果当时选了不同 action，会怎样）

---

## 四、内核循环（100 行内）

```python
# v5_kernel.py —— 整个内核 100 行内
from dataclasses import dataclass
from typing import Any

@dataclass
class KernelState:
    goal: Goal
    plan: Plan
    beliefs: list[Belief]
    history: list[Observation]
    checkpoint_id: str

def kernel_loop(state: KernelState, planner, executor, critic) -> KernelState:
    """
    v5 微内核主循环。每一步循环 = 1 次 plan-act-observe-reflect。
    """
    while not goal_achieved(state.goal, state.beliefs):
        # 1. 评估现状
        value = critic.evaluate(state)
        if value.recommendation == "abandon":
            return mark_failed(state, value.reason)
        
        # 2. 规划下一个动作（可能更新 plan）
        state.plan = planner.next_action(state.goal, state.plan, state.beliefs, state.history)
        if not state.plan.steps:
            state.plan = planner.replan(state.goal, state.beliefs, value)
        
        # 3. 取下一个 action
        action = state.plan.next_pending()
        if action is None:
            break
        
        # 4. 执行
        observation = executor.execute(action)
        state.history.append(observation)
        
        # 5. 更新信念（关键步骤）
        state.beliefs = update_beliefs(state.beliefs, observation)
        
        # 6. 写 checkpoint
        state.checkpoint_id = save_checkpoint(state)
    
    return state
```

**关键**：
- 内核**只**协调 4 个角色（planner / executor / critic + learner）
- 内核**不**知道任何具体模型、工具、记忆实现
- 100 行内可读完

---

## 五、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 核心抽象 | Main Agent + Sub-Agent | Goal / Plan / Action / Observation / Belief / Value（5 原语） |
| 状态 | Working memory in SQLite | 全部纯文本/JSON，可读可改 |
| 决策中心 | LLM 单次推理 | 4 角色循环（planner / executor / critic / learner） |
| 智能来源 | LLM 本身的输出 | 结构 + 学习循环 + 持久世界模型 |
| 模型变更影响 | 中（要改 agent 配置） | 低（内核不变，只换 planner/executor） |
| 人类干预 | Permission Gate（被动） | 任何层级可暂停/检查/修改 |
| 可读性 | 中（需要理解 agent 抽象） | 高（所有状态是文本/JSON） |

---

## 六、v5 不做的事

- **不实现**具体的 LLM 接入（那是 executor 的事）
- **不实现**具体的工具（那是 action 规范的事）
- **不实现**记忆后端（那是 belief 存储的事）
- **不实现**学习算法（那是 learner 的事）

**内核只做 1 件事**：把 Goal 变成 Value。中间的 4 步循环由 4 个角色（planner/executor/critic/learner）完成，他们的具体实现是用户态的，可以替换。

---

> 下一篇：[02_io_abstractions.md](./02_io_abstractions.md) — IO 抽象：层间协议
