# 05 · 智能体组合（Agent Composition）

> v5 的智能体**不是"工具"**——是**有特定职能的角色**。智能体通过组合涌现复杂能力。
> 借鉴 Unix "small tools + composition" 哲学 + Voyager 的 3 大组件 <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>。

---

## 一、为什么"智能体"必须"专"

### 1.1 v3 的问题：单 agent 多角色

v3 的 Main Agent **同时**做：
- 理解意图
- 规划任务
- 决策
- 执行工具
- 反思
- 写记忆
- 处理权限

每次 LLM 调用都要在 context 里同时管所有这些事 → **认知过载**。

### 1.2 Unix 哲学：单一职责

> "Write programs that do one thing and do it well." — Doug McIlroy

| Unix 程序 | v5 智能体 |
|---------|----------|
| `cat` | 文件读取器（只读） |
| `grep` | 模式匹配器（只过滤） |
| `sort` | 排序器（只排序） |
| `wc` | 计数（只数） |
| ... 组合 → 任何复杂管道 | ... 组合 → 任何复杂任务 |

**v5 智能体 = Unix 程序**：每个只做一件事，多个组合做复杂事。

---

## 二、5 个原生角色（v5 core roles）

```
                    ┌──────────────┐
                    │  Human Agent │  人类（特权角色）
                    │  (root)      │
                    └──────┬───────┘
                           │
       ┌───────────────────┼───────────────────┐
       │                   │                   │
       ▼                   ▼                   ▼
  ┌─────────┐         ┌─────────┐         ┌─────────┐
  │ Planner │ ──────> │ Executor│ ──────> │  Tools  │
  │ (规划)  │  plan   │ (执行)  │  action │  (工具)  │
  └────┬────┘         └─────────┘         └─────────┘
       │                     ▲
       │                     │ observation
       │                     │
       ▼                     │
  ┌─────────┐         ┌──────┴──────┐
  │ Critic  │ ──────> │  Learner   │  (学习)
  │ (评估)  │  value  │            │
  └─────────┘         └─────────────┘
```

### 2.1 Planner（规划器）

**职责**：把 Goal 转化为 Plan。

**输入**：goal + beliefs + history
**输出**：plan（或 replan）

**实现选项**（可替换）：
- HTN 方法库优先（v5 §3.3）
- LLM fallback（v5 §3.3.3）
- 模板（针对常见任务）

**禁止**：
- ❌ 不直接执行 action
- ❌ 不修改 belief
- ❌ 不调用工具

### 2.2 Executor（执行器）

**职责**：执行 plan 中的 action，生成 observation。

**输入**：action
**输出**：observation（含 success/failure、raw output）

**实现选项**：
- LLM 解释（理解 action 的语义意图）
- 工具调用（实际执行）
- 自动 retry 简单失败
- 沙箱（v3 §5 的所有安全约束）

**禁止**：
- ❌ 不决定"接下来做什么"
- ❌ 不修改 plan（除非是 trivial 修复）
- ❌ 不评估 goal 完成度

### 2.3 Critic（评估器）

**职责**：评估当前 state 的效用，生成 recommendation。

**输入**：state（goal + plan + beliefs + history）
**输出**：value（含 recommendation: continue / replan / escalate / abandon）

**实现选项**：
- LLM-as-judge（用 LLM 评估）
- Rule-based（针对结构化任务）
- Hybrid

**禁止**：
- ❌ 不执行 action
- ❌ 不修改 state（只读）
- ❌ 不主动发起任务

### 2.4 Learner（学习器）

**职责**：从 history 中提取 skill、reflection、belief 更新。

**输入**：episodes / failures / success trajectories
**输出**：new skill、new reflection、belief update

**实现选项**：
- LLM 提炼（Voyager 风格）
- 统计（reflection effectiveness tracking）
- 离线后台（不阻塞主循环）

**禁止**：
- ❌ 不干预当前执行
- ❌ 不发起任务
- ❌ 不修改当前 state（只追加到历史）

### 2.5 Human Agent（人类）

**职责**：所有其他角色 + 永久 veto 权。

**Unix 类比**：root。

**能力**：
- 查看所有消息（可观察）
- 编辑任何 state（可写）
- 暂停 / 恢复 / 接管（可控制）
- 否定任何决策（可 override）

**约束**：
- 人类应该"最小特权"——只干预需要的部分
- 系统默认独立运行，人类是 fallback

---

## 三、组合模式（Composition Patterns）

### 3.1 流水线（Pipeline，最常用）

```
Planner → Executor → Learner（异步）→ Belief Store 更新
   ↑                       ↓
   └────── Critic 评估 ←────┘
```

**例子**：清理下载文件夹
1. Planner 接收 goal
2. Planner 输出 plan（含 5 步 actions）
3. Executor 逐个执行 actions
4. 每个 action 后 Learner 更新 belief
5. Critic 评估 utility
6. Planner 看到 observation 后可调整 plan
7. 全部完成 → 写 episode

### 3.2 并行（Parallel）

```
                    ┌─→ Executor A ─┐
Planner ──plan─────┼─→ Executor B ─┼─→ Aggregator
                    └─→ Executor C ─┘
```

**适用**：
- Plan 的 DAG 有并行分支
- 多个独立 sub-investigation
- 投票（多个 critic 评估）

### 3.3 递归（Recursive / Hierarchical）

```
Planner (高层)
   ↓
subgoal: "分解任务"
   ↓
Planner (中层，处理分解后的子任务)
   ↓
subgoal: "执行子任务"
   ↓
Planner (低层，处理原子动作)
   ↓
Executor
```

**关键**：**同一个 Planner 角色**递归使用——但**实例不同**（不同 context、不同 memory view）。

### 3.4 反馈循环（Feedback Loop）

```
Planner → Executor → Critic
   ↑                    │
   └──── replan ───────┘
         (if value.recommendation == "replan")
```

**适用**：
- Critic 评估发现严重偏差
- 需要实时调整

### 3.5 选举（Voting）

```
Plan: 任务 X
   ↓
3 个 Planner 生成不同 plan
   ↓
Critic 投票选最好
   ↓
执行选中的 plan
```

**适用**：
- 关键任务（高 cost of error）
- 任务有多种合理路径

---

## 四、组合规则（v5 Composition Rules）

### 4.1 R1: 单一职责

每个智能体**只做一件事**。如果发现一个智能体有多个不相关职责，**必须**拆分。

### 4.2 R2: 无状态

智能体是**纯函数** `state → output`（**除了 Learner 是异步后台**）。状态在 message bus，**不**在智能体内部。

### 4.3 R3: 显式接口

每个智能体有明确的 input message types + output message types。**禁止**接受任意消息。

### 4.4 R4: 可替换

任何智能体的实现可以替换（不同 LLM、不同 prompt、不同算法），**只要** interface 一致。这是 v5 与硬编码 agent 的关键区别。

### 4.5 R5: 学习只异步

Learner 智能体**只**在后台运行，**不**阻塞主循环。这保证主循环的实时性。

### 4.6 R6: 人类不默认

人类 Agent **不**是默认组件。系统默认独立运行，人类是可选的 fallback / oversight。

---

## 五、消息流（具体协议）

### 5.1 完整的一次 goal 执行

```
T+0:  Human 发送 goal.create
      → bus.publish({type: 'goal.create', ...})

T+1:  Planner 订阅 goal.create
      → 查 belief, method library
      → bus.publish({type: 'plan.create', plan: {...}})

T+2:  Executor 订阅 plan.create
      → 取第一个 action
      → bus.publish({type: 'action.request', action: {...}})

T+3:  Permission Gate（如果需要）订阅 action.request
      → bus.publish({type: 'action.grant'})

T+4:  Executor 真正执行
      → bus.publish({type: 'action.execute'})
      → 工具返回
      → bus.publish({type: 'action.complete', result: {...}})

T+5:  Executor 解释结果
      → bus.publish({type: 'observation.report', obs: {...}})

T+6:  Planner 收到 observation
      → 更新 plan (mark step done)
      → 决定下一步
      → bus.publish({type: 'action.request', ...}) 或 goal.achieve

T+7:  Learner（异步）收到 observation
      → 提取 belief update
      → bus.publish({type: 'belief.assert'})

T+8:  Critic 周期评估
      → bus.publish({type: 'value.evaluate', value: {...}})
```

### 5.2 失败处理流

```
action 失败
  ↓
executor 发送 action.complete(status='failed')
  ↓
Planner 看到 → 检查 retry budget
  ├─ 还有 budget → 重新发 action.request（同一 action）
  └─ 超过 budget → 发送 plan.update (标记 step failed)
                   ↓
                   Critic 评估
                   ├─ 局部失败 → Planner 继续（跳过此 step）
                   ├─ 严重失败 → Planner 触发 replan
                   └─ 不可恢复 → 发送 human.request
```

---

## 六、智能体实现选择

### 6.1 Planner 的实现

```python
# v5/agents/planner.py
class HTNFirstPlanner:
    def __init__(self, method_lib: MethodLibrary, llm: LLM):
        self.methods = method_lib
        self.llm = llm
    
    async def plan(self, goal: Goal, beliefs: Belief[], history: Episode[]) -> Plan:
        # 1. 检索匹配的方法
        method = self.methods.find(goal, beliefs)
        if method:
            return method.decompose(goal)
        
        # 2. LLM fallback
        return await self.llm_plan(goal, beliefs, history)
    
    async def llm_plan(self, goal, beliefs, history):
        context = self.build_context(goal, beliefs, history)
        response = await self.llm.call(
            prompt=PLANNER_PROMPT,
            schema=PlanSchema,
            context=context,
        )
        return Plan.from_llm_response(response)
```

### 6.2 Critic 的实现

```python
# v5/agents/critic.py
class LLMCritic:
    def __init__(self, llm: LLM, threshold: float = 0.5):
        self.llm = llm
        self.threshold = threshold
    
    async def evaluate(self, state: KernelState) -> Value:
        context = self.build_state_summary(state)
        response = await self.llm.call(
            prompt=CRITIC_PROMPT,
            schema=ValueSchema,
            context=context,
        )
        return Value.from_llm_response(response)
    
    def should_replan(self, value: Value) -> bool:
        return value.utility < self.threshold or value.recommendation == "replan"
```

### 6.3 Executor 的实现

```python
# v5/agents/executor.py
class SandboxedExecutor:
    def __init__(self, sandbox: Sandbox, llm: LLM, tools: ToolRegistry):
        self.sandbox = sandbox
        self.llm = llm
        self.tools = tools
    
    async def execute(self, action: Action) -> Observation:
        # 1. 风险检查
        if action.riskLevel == 'irreversible':
            return Observation(denied=True, reason="permanent denial")
        
        # 2. 沙箱内执行
        raw = await self.sandbox.run(action, timeout=action.timeout)
        
        # 3. 解释
        interpretation = await self.llm.call(
            prompt=INTERPRET_PROMPT,
            input=raw,
            expected=action.specification.expected,
        )
        
        # 4. 验证
        verification = self.verify(action, raw, interpretation)
        
        return Observation(
            raw=raw,
            interpretation=interpretation,
            matchedExpectation=verification.passed,
            discrepancy=verification.reason,
        )
```

---

## 七、智能体 vs 工具：v5 的关键区分

v3 把"agent"和"tool"混在一起——其实它们**不同**：

| 维度 | 智能体 | 工具 |
|------|--------|------|
| 决策 | 有（基于 LLM 推理） | 无（确定行为） |
| 输出 | 不可预测 | 确定 |
| 风险 | 不可预测 | 可分析 |
| 调用 | 通过 message bus | 通过 Executor |
| 状态 | 有 (belief access) | 无 |
| 学习 | 是（写入 belief） | 否 |

**v5 严格区分**：
- 工具：`ls`、`cat`、`WebFetch`（确定行为，无 LLM）
- 智能体：Planner、Executor、Critic、Learner（基于 LLM 决策）
- **LLM 调用只在智能体中，工具不调用 LLM**

这让：
- 工具可独立测试
- 智能体决策可独立审计
- 工具失效不会污染智能体

---

## 八、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 智能体数量 | 1 Main + N Sub | 4 内核角色 + N 应用角色 |
| 智能体职责 | 混合（多任务） | 单一职责 |
| 智能体间通信 | LangGraph graph | 消息总线 |
| 状态共享 | working memory | 通过 message bus |
| 智能体可替换 | 难 | 易（接口一致） |
| 智能体 vs 工具 | 混淆 | 严格区分 |
| 人类 Agent | 否 | 是（root） |

---

> 下一篇：[06_learning_emergence.md](./06_learning_emergence.md) — 学习循环与涌现
