# 03 · 层次任务模型（Hierarchical Task Model）

> Goal → Subgoal → Plan → Action 的四级层次，借鉴 HTN 规划（Hierarchical Task Networks）+ Sutton Options Framework。
> 工业实践：Voyager 的 3 大组件（自动课程、技能库、迭代自验证）<sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>；Reflexion 通过反思达 91% HumanEval<sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>。

---

## 一、为什么必须分层

### 1.1 v3 的问题：单层 ReAct 的天花板

v3 用 ReAct（Reason + Act）循环，**单层**的：
```
think → act → observe → think → ...
```

问题：
- LLM 必须"在一次推理中"完成规划+执行+反思
- 任务跨 5 步以后，context 撑爆
- 失败后只能局部重试，无法重新规划全局
- 没有"用更长时间跨度思考"的能力

### 1.2 人类的做法：层次化

人类完成任务时**自然**分层：
- "做晚饭" → "买菜"+"做饭"+"摆桌"
- "买菜" → "列出清单"+"去超市"+"付款"
- "付款" → "排队"+"刷卡"+"签字"

每一层有自己的"时间跨度"和"决策粒度"。**这种层次化是人类智能的核心特征**。

### 1.3 工业实践：Options Framework

Sutton, Precup, Singh (1999) **Options Framework** <sup>[待引 arxiv]</sup>：
- 复杂行为由**有时间跨度的子策略（options）**组成
- 每个 option 内部是一个完整的 MDP
- Options 本身可被高层 controller 选择

**v5 借鉴**：Goal = option；Subgoal = sub-option；Plan = policy；Action = primitive。

---

## 二、4 级层次结构

```
                Level 0: GOAL
                  │   "完成 X"
                  │   时间跨度: 小时-天
                  │   决策者: Human + Meta-Controller
                  │
            ┌─────┴──────┐
            ▼            ▼
        Level 1: SUBGOAL       时间跨度: 分钟-小时
        "清理下载"   "整理文档"  决策者: Planner
            │
            ▼
        Level 2: PLAN          时间跨度: 秒-分钟
        steps: [...]           决策者: Planner (递归)
            │
            ▼
        Level 3: ACTION        时间跨度: 毫秒-秒
        tool_call/ask_user     决策者: Executor
```

### 2.1 Level 0: GOAL（目标）

```typescript
interface Goal {
  id: GoalId;
  description: string;                 // 人类语言
  successCriteria: Criterion[];        // 必须可验证
  context: BeliefSnapshot;             // 创建时的世界模型快照
  priority: number;
  // 层次
  parentGoalId?: GoalId;
  subGoalIds: GoalId[];
  // 时间
  deadline?: ISODate;
  createdAt: ISODate;
}
```

**关键约束**：
- **必须**有 success criteria（否则无法判断完成）
- success criteria **必须**可机器验证（不是"看着差不多"）
- Goal **可以**嵌套为树

**示例**：
```yaml
goal: "把下载文件夹按类型整理"
criteria:
  - "下载文件夹中无 .tmp 临时文件"
  - "图片集中在 Pictures/Downloads/ 子目录"
  - "文档集中在 Documents/Downloads/ 子目录"
```

### 2.2 Level 1: SUBGOAL（子目标）

Subgoal 是 Goal 的子集，但有不同的时间跨度和决策模型。

```typescript
interface SubGoal extends Goal {
  parentGoalId: GoalId;                // 必须有父
  decomposition: DecompositionMethod;  // 'htn' | 'linear' | 'auto'
  dependencies: GoalId[];              // 依赖的其他 subgoal
  // 评估
  estimatedValue: number;              // 完成此 subgoal 的预期价值
}
```

**生成方式**（由 planner）：
- **HTN 分解**：领域知识给出方法（"清理下载" → "扫描类型"+"移动文件"+"验证"）
- **LLM 分解**：让 LLM 自由分解
- **检索分解**：从 skill library 找相似案例

### 2.3 Level 2: PLAN（计划）

```typescript
interface Plan {
  id: PlanId;
  goalId: GoalId;                      // 关联的目标
  // 层次化结构
  steps: PlanStep[];                   // 可包含子 plan（递归）
  // 依赖图
  graph: PlanGraph;                    // DAG，不是线性列表
  // 资源
  estimatedCost: CostEstimate;
  // 反思
  rationale: string;                   // 为什么这样规划（**关键**）
  confidence: number;                  // 0-1
  // 状态
  status: 'drafted' | 'executing' | 'completed' | 'replanning';
  // 备选
  alternatives: Plan[];                // 备选方案
}
```

**关键约束**：
- Plan **必须**有 `rationale`（便于反思时检查"这个假设还成立吗"）
- Plan **必须**是 DAG（允许并行）
- Plan **可以**有备选（planner 一次生成多套，选 1 套执行）

### 2.4 Level 3: ACTION（动作）

```typescript
interface PlanStep {
  id: StepId;
  planId: PlanId;
  // 4 种 type
  type: 'tool_call' | 'ask_user' | 'subgoal' | 'observe_only';
  // 详细规范
  specification: any;                   // JSON
  // 风险
  riskLevel: 'read' | 'local_write' | 'remote' | 'irreversible';
  // 依赖
  dependsOn: StepId[];
  // 状态
  status: 'pending' | 'awaiting_permission' | 'running' | 'succeeded' | 'failed' | 'denied' | 'skipped';
  // 重试
  retryCount: number;
  maxRetries: number;
}
```

**4 种 type 的语义**：
- `tool_call`：调用工具（如 Bash, Read, WebFetch）
- `ask_user`：询问人类（不可恢复，必须等）
- `subgoal`：递归——这一步是另一个 subgoal
- `observe_only`：纯观察，不改变世界（如"读一下日志"）

---

## 三、HTN 分解（领域知识驱动的规划）

### 3.1 什么是 HTN

**Hierarchical Task Network** (Erol, Hendler, Nau 1994)：任务有**方法（methods）**定义如何分解为子任务。

```yaml
# v5/htn/methods/clean_downloads.yaml
name: clean_downloads
preconditions:
  - "downloads_dir_exists"
  - "no_pending_operations"
methods:
  - name: "by_type"
    conditions:
      - "files_have_extensions"
    decomposition:
      - subgoal: "scan_extensions"
      - subgoal: "group_files_by_type"
      - subgoal: "create_type_dirs"
      - subgoal: "move_files"
      - subgoal: "verify"
  
  - name: "by_date"
    conditions:
      - "user_prefers_date_organization"
    decomposition:
      - subgoal: "scan_dates"
      - subgoal: "group_by_year_month"
      ...
```

### 3.2 方法库（Method Library）

v5 启动时**预置**一些领域方法：
- 文件管理（整理/重命名/归档）
- 信息检索（搜索/筛选/汇总）
- 代码任务（生成/调试/重构）
- 写作任务（草稿/审阅/发布）
- 学习任务（解释/示例/练习）

**学习循环**会自动把成功执行轨迹提炼为新方法（v5 §6）。

### 3.3 fallback：LLM 自由分解

当方法库没有匹配时，planner 让 LLM 自由分解：

```python
def plan_goal(goal: Goal, method_lib: MethodLibrary) -> Plan:
    # 1. 查方法库
    methods = method_lib.find_matching(goal)
    if methods:
        return apply_method(goal, methods[0])
    
    # 2. fallback：LLM 分解
    decomposition = llm_call(
        prompt=f"将以下目标分解为可执行的子目标：{goal.description}\n"
              f"成功标准：{goal.successCriteria}",
        schema=DecompositionSchema,
    )
    return build_plan_from_llm(goal, decomposition)
```

**关键**：LLM **只**做规划层，**不**做执行层。即使 LLM 推理出错，下层执行器的沙箱仍守住安全。

---

## 四、迭代自验证（Iterative Self-Verification）

借鉴 Voyager 的"环境反馈+自验证"机制 <sup>[已验证·官方](https://arxiv.org/abs/2305.16291)</sup>。

### 4.1 每个 action 后必须验证

```python
def execute_with_verification(action: Action) -> Observation:
    # 1. 执行
    raw = executor.execute(action)
    
    # 2. 客观观察
    observation = interpret(raw, action.expected)
    
    # 3. 自我验证（LLM 检查）
    verification = llm_verify(
        task=action.specification,
        expected=action.expected_outcome,
        actual=observation.interpretation,
    )
    
    # 4. 不一致则触发 replan
    if not verification.passed:
        observation.discrepancy = verification.reason
        bus.publish(replan.request(reason=verification.reason))
    
    return observation
```

### 4.2 三层验证

| 层级 | 验证什么 | 谁验证 |
|------|---------|-------|
| **工具层** | 工具返回是否符合 schema | 自动化（无 LLM） |
| **结果层** | 结果是否匹配期望 | LLM verify |
| **意图层** | 是否真的推进了 goal | Critic（v5 §5） |

### 4.3 验证失败的恢复

```
Action 执行
  ↓
工具层验证失败（schema 错）→ 重试 + 报告
  ↓
结果层验证失败（结果不符）→ 重做 + 可能改变 plan
  ↓
意图层验证失败（不推进 goal）→ Replan 全局
```

**关键**：不只是一次验证失败就放弃。失败是学习信号。

---

## 五、Replanning（重规划）

### 5.1 何时触发

| 触发 | 来源 |
|------|------|
| Action 连续 3 次失败 | Executor |
| 验证严重不通过 | Verifier |
| 信念更新让原 plan 失效 | Learner |
| Critic 评估 utility 下降 | Critic |
| 人类主动中断 | Human |

### 5.2 重规划策略

```python
def replan(state: KernelState, reason: str) -> Plan:
    # 1. 保留成功步骤
    completed_actions = state.plan.steps.where(status='succeeded')
    
    # 2. 失败步骤归零 + 标记为已知失败
    failed_actions = state.plan.steps.where(status='failed')
    update_beliefs(failed_actions_to_beliefs(failed_actions))
    
    # 3. 重新规划剩余
    remaining_goal = extract_remaining(state.goal, completed_actions)
    
    # 4. 检索相似案例
    similar = skill_library.find_similar(remaining_goal)
    
    # 5. 用新方法重规划
    return plan_with_context(remaining_goal, similar, state.beliefs)
```

**关键**：重规划**不**丢历史，而是**复用**已完成的工作 + **避免**已知失败。

### 5.3 Replanning 抑制

避免无限重规划：
- max replan count per goal：5
- replan cost（必须带来 ≥ 0.1 utility 提升）
- 失败 N 次后 escalate to human

---

## 六、借鉴 Reflexion 的反思机制

Reflexion (Shinn et al, 2023) 证明：**纯语言反思**（不更新权重）就能让 LLM 显著提升 <sup>[已验证·官方](https://arxiv.org/abs/2303.11366)</sup>。

### 6.1 反思的内容

```yaml
reflection:
  what_happened: "执行了 X，得到 Y"
  expected: "期望得到 Z"
  discrepancy: "Y 和 Z 的差距是 ..."
  root_cause: |
    可能因为：a) ... b) ... c) ...
    最可能是：b
  lesson: |
    下次应该：先做 W，再做 X
    避免：直接做 X
  generalization: "这类问题通常应该 ..."  # 抽象为通用模式
```

### 6.2 反思的存储

- 每次执行完 → 必生成 reflection
- 写回 belief store（更新世界模型）
- 高价值反思 → 提炼为 skill（v5 §6）

### 6.3 反思的检索

下次遇到相似情况时，**先查反思库**：
- 检索相似失败的反思
- 检索相似成功的反思
- 作为 planner 的 context

---

## 七、借鉴 Self-Refine 的迭代精化

Self-Refine (Madaan et al, 2023) 证明：**同一 LLM 通过 generate-feedback-refine 迭代可平均提升 ~20%** <sup>[已验证·官方](https://arxiv.org/abs/2303.17651)</sup>。

### 7.1 v5 的"refine"循环

```python
def execute_with_refine(task: Task) -> Result:
    result = llm_generate(task)
    
    for round in range(max_rounds):
        feedback = llm_feedback(task, result)
        if feedback.is_satisfied:
            return result
        result = llm_refine(task, result, feedback)
    
    return result
```

**适用**：
- 写作任务（草稿 → 反馈 → 精化）
- 代码任务（实现 → review → 修复）
- 任何"输出可评分"的任务

### 7.2 与 v3 的差异

v3 的 ReAct 只能"think-act"循环；v5 增加"generate-feedback-refine"循环，让 LLM 有机会**自我批评和修正**。

---

## 八、任务管控（与 v3 的核心差异）

### 8.1 v3 的"管控"是 Permission Gate

v3 的过程管控本质是"工具调用前的权限检查"——**单点、被动、依赖 LLM 自觉**。

### 8.2 v5 的"管控"是 Critic 持续评估

```python
# v3: 工具调用前检查
if permission_gate.check(action):
    execute(action)

# v5: 持续评估 + 主动调整
while running:
    value = critic.evaluate(current_state)
    match value.recommendation:
        case "continue":     continue
        case "replan":       replan()
        case "escalate":     notify_human()
        case "abandon":      terminate_with_report()
```

**关键差异**：
- v3 是**事前**管控（被动）
- v5 是**事中**管控（主动）
- v3 是**单点**检查
- v5 是**持续**评估
- v3 失败时**通知人类**
- v5 失败时**先尝试自适应恢复**（replan），再 escalate

### 8.3 自动升级条件

```python
def should_escalate(state: KernelState) -> bool:
    return any([
        state.goal.priority > 0.9 and state.value.risk > 0.5,
        consecutive_failures(state) >= 3,
        time_exceeded(state) > state.goal.estimated_time * 2,
        user_requested_keywords(state.history),  # "help" / "stop" / etc
        critic_value < 0.2,
    ])
```

---

## 九、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 规划粒度 | 单层 ReAct | 4 级层次（Goal→Subgoal→Plan→Action） |
| 规划方法 | LLM 自由推理 | HTN 方法库 + LLM fallback |
| 失败恢复 | 单点重试 | Replan（保留成功 + 规避失败） |
| 验证 | 工具返回检查 | 3 层验证（工具/结果/意图） |
| 反思 | 自检 score | 显式 Reflection（结构化、存储、检索） |
| 管控 | Permission Gate | Critic 持续评估 + 自动升级 |

---

> 下一篇：[04_memory_world.md](./04_memory_world.md) — 世界模型与记忆
