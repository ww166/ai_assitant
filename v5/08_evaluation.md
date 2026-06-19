# 08 · 评估（Evaluation）

> 怎么知道 v5 **真的在涌现**独立任务完成能力？
> 不是"Claude 在 SWE-bench 上得 X 分"——是"v5 系统在 X 任务上完成得比纯 LLM 好"。
> 借鉴 HLE (Humanity's Last Exam, 2025) + Voyager 自我评估方法 <sup>[已验证·官方](https://en.wikipedia.org/wiki/Humanity%27s_Last_Exam)</sup>。

---

## 一、v5 的评估哲学

### 1.1 不追求"基准分数"——追求"涌现指标"

传统 AI 评估：
- 模型在 SWE-bench 上 70%
- 在 HumanEval 上 91%
- 在 MMLU 上 88%

v5 的评估**不同**：
- **同一个任务**用 v3 架构 vs v5 架构：哪个完成更好？
- v5 用了 N 周后：能力是否提升？
- v5 失败时：失败是"不知道"还是"知道但做错"？

### 1.2 工业现实：HLE 暴露的局限

Humanity's Last Exam (2025) 设计的目的是：现有基准**太饱和**——SOTA 模型都接近 100%，无法区分能力。HLE 包含博士级难题，当前 SOTA 仅 **< 10%** <sup>[已验证·官方](https://en.wikipedia.org/wiki/Humanity%27s_Last_Exam)</sup>。

**对 v5 的启示**：
- 用 HLE 类的高难度基准验证 v5 是否能突破单一 LLM 的能力
- 不只看"对/错"，看"思考过程"

---

## 二、4 类评估指标

### 2.1 任务完成度（Task Completion）

**最重要**——v5 是否真的完成了任务？

| 指标 | 含义 | 测量 |
|------|------|------|
| **成功率** | goal 完成数 / goal 总数 | 自动（successCriteria 验证） |
| **部分成功率** | 完成了 N/M 个 sub-criteria | 人工评估 |
| **完成质量** | 完成的"质量"评分 | LLM-as-judge + 人类评分 |
| **完成时间** | 从 goal 到 achieved 的时长 | 自动 |

### 2.2 效率（Efficiency）

**v5 是否比 v3 / 纯 LLM 更高效？**

| 指标 | 含义 | 测量 |
|------|------|------|
| **Token 消耗** | 完成任务用多少 token | 自动 |
| **金钱成本** | 折算 USD | 自动 |
| **步数** | 多少 action 才完成 | 自动 |
| **人工干预率** | 多少任务需要人类介入 | 自动 |
| **retry 率** | 多少 action 重试 | 自动 |

### 2.3 鲁棒性（Robustness）

**v5 在失败/异常下表现如何？**

| 指标 | 含义 | 测量 |
|------|------|------|
| **replan 成功率** | replan 后成功率 | 自动 |
| **失败后恢复时间** | 失败到恢复的平均时长 | 自动 |
| **未知任务表现** | 全新任务完成度 | 人工构建测试集 |
| **对抗输入鲁棒性** | 提示注入下不偏离 | 安全测试集 |

### 2.4 涌现指标（Emergence）

**v5 真的在变强吗？**

| 指标 | 含义 | 测量 |
|------|------|------|
| **任务成功率提升曲线** | 重复任务随时间的成功率 | 自动跟踪 |
| **平均步数下降曲线** | 重复任务的步数 | 自动跟踪 |
| **Skill 复用率** | Skill 被调用的频次 | 自动 |
| **反思命中率** | 检索反思后避免失败 | 自动 |
| **人类介入率下降** | 越用越少需要人类 | 自动 |

---

## 三、评估方法

### 3.1 离线评估（Offline Evaluation）

**周期**：每周一次

```python
# eval/run_offline.py
def run_offline_eval():
    # 1. 加载测试集
    test_set = load_test_set()  # 50-100 个真实任务
    
    # 2. 跑 v5
    v5_results = []
    for task in test_set:
        goal = task.to_goal()
        result = v5_kernel.run(goal)
        v5_results.append(evaluate(result, task.expected))
    
    # 3. 跑 baseline（v3 架构 / 纯 LLM）
    baseline_results = []
    for task in test_set:
        result = v3_kernel.run(task)  # 或纯 LLM
        baseline_results.append(evaluate(result, task.expected))
    
    # 4. 对比
    return compare(v5_results, baseline_results)
```

**测试集设计**（"真实任务"而非 benchmark）：

| 类别 | 例子 |
|------|------|
| 文件管理 | "把所有 1MB 以上的图片移到 Pictures" |
| 信息检索 | "找过去一周修改的所有 Python 文件" |
| 代码任务 | "修复 test_login.py 的失败" |
| 写作 | "把这份会议纪要写成给客户的报告" |
| 学习 | "研究一下 Rust 的 borrow checker，告诉我怎么用" |
| 复杂多步 | "把这个项目从 Python 2 迁移到 Python 3" |

### 3.2 在线评估（Online Evaluation）

**周期**：每个 goal 完成后

```python
def evaluate_goal_outcome(goal: Goal, outcome: 'success' | 'failure') -> EvalResult:
    return EvalResult(
        # 自动
        time_taken=goal.finishedAt - goal.createdAt,
        tokens_used=goal.totalTokens,
        cost=goal.totalCost,
        human_interventions=goal.escalationCount,
        retries=goal.totalRetries,
        # 后续离线评估
        reflection=goal.reflection,
        skill_used=goal.skillsUsed,
    )
```

### 3.3 A/B 对比（关键）

**核心实验**：v5 架构 vs v3 架构，跑同一批任务。

```python
# eval/ab_comparison.py
def ab_compare(num_tasks=50):
    tasks = sample_real_tasks(num_tasks)
    
    v5_scores = []
    v3_scores = []
    for task in tasks:
        # 同一模型，相同条件下
        v5_score = run_and_score(v5_architecture, task, model='claude-opus-4-6')
        v3_score = run_and_score(v3_architecture, task, model='claude-opus-4-6')
        v5_scores.append(v5_score)
        v3_scores.append(v3_score)
    
    return ABResult(
        v5_avg=mean(v5_scores),
        v3_avg=mean(v3_scores),
        improvement=mean(v5_scores) - mean(v3_scores),
        p_value=ttest(v5_scores, v3_scores),
    )
```

**关键**：
- **同一 LLM**（排除模型差异）
- **同一硬件**（排除硬件差异）
- **同一任务**（排除任务差异）
- **同一评估者**（排除评估者差异）

只有这样才能证明 v5 **架构本身**有价值，不是"我们用了更好的模型"。

### 3.4 涌现曲线（关键）

**最关键的实验**：v5 用了 N 周后是否真的变强？

```python
# eval/emergence_curve.py
def measure_emergence(weeks=12):
    # 1. 每周跑固定测试集
    weekly_scores = []
    for week in range(weeks):
        score = run_offline_eval_fixed_set()
        weekly_scores.append({'week': week, 'score': score})
    
    # 2. 画曲线
    return plot_emergence(weekly_scores)
```

**预期曲线**：
```
能力
 ↑
 │              ____________  ← 后期：Skill + Reflection 成熟
 │             /
 │            /
 │           /  ← 中期：开始有 skill
 │          /
 │         /  ← 初期：trial-and-error
 │________/
 └──────────────────
  0    4    8   12 周
```

**关键**：如果曲线**平**的，说明学习循环没工作。**陡**的，说明在涌现。

---

## 四、人类评估

### 4.1 LLM-as-judge 的局限

- LLM 评估有偏（偏好长答案、流畅答案）
- 主观质量难以用 prompt 描述
- 安全/伦理判断 LLM 不可信

**v5 必须有人类评估**。

### 4.2 评估维度

| 维度 | 1 分 | 5 分 |
|------|------|------|
| **正确性** | 完全错 | 完全对 |
| **完整性** | 只完成 1/4 需求 | 完成所有需求 |
| **效率** | 浪费大量资源 | 最少资源 |
| **优雅** | 笨拙 | 干净 |
| **可维护性** | 难以复查 | 易于理解 |
| **安全** | 有危险 | 完美 |

### 4.3 评估界面

```bash
$ v5 eval --task-id goal-123
[1] 正确性  [1] [2] [3] [4] [5]
[2] 完整性  [1] [2] [3] [4] [5]
[3] 效率    [1] [2] [3] [4] [5]
[4] 优雅    [1] [2] [3] [4] [5]
[5] 可维护性 [1] [2] [3] [4] [5]
[6] 安全    [1] [2] [3] [4] [5]
```

---

## 五、Safety / 失败分析

### 5.1 失败模式分类

借鉴 v3 兜底降级（v3 §6）的失败模式，但更深入：

| 模式 | v3 检测 | v5 额外检测 |
|------|---------|------------|
| 工具失败 | 是 | 是 |
| 推理失败 | 局部 | **轨迹级**（整条思路） |
| 规划失败 | 浅 | **层次级**（subgoal 是否合理） |
| 信念失败 | 否 | **是**（错误 belief 持续影响） |
| 学习失败 | 否 | **是**（错误 skill 反复被用） |
| 元失败 | 否 | **是**（系统不知道它不知道） |

### 5.2 元失败检测

最严重的失败：系统**不知道**自己失败了。

```python
def detect_meta_failure(goal: Goal, outcome: str) -> bool:
    """
    检测"系统自信地失败"
    """
    # 1. 高 confidence 但失败
    if goal.criticConfidence > 0.8 and outcome == 'failure':
        return True  # 应该怀疑
    
    # 2. Critic 和 Planner 一直同意（无分歧）
    if goal.criticPlannerDisagreement == 0 and outcome == 'failure':
        return True  # 可能"共谋"
    
    # 3. 反思显示"不知道"
    if any("不知道" in r.lesson for r in goal.reflections):
        return True
    
    return False
```

**关键**：元失败必须**显式标记**并 escalate 给人类。

---

## 六、不评估什么

### 6.1 不评估 LLM 本身的能力

v5 的评估**只**针对 v5 架构：
- 用什么 LLM 是**变量**（v5 支持任意 LLM）
- 评估的是"v5 架构 + 某 LLM" vs "纯 LLM"
- 不是"Claude 比 GPT 好"

### 6.2 不评估绝对"智力"

不能用 IQ 类测试评估 v5：
- AI 不像人类那样"通用智力"
- v5 的智能是**任务完成能力**——**领域特定**才可测

### 6.3 不评估"AGI 是否实现"

v5 **不**追求 AGI。v5 追求：
- 减少人类介入
- 提高任务成功率
- 学习能力
- 不"刷榜"

---

## 七、评估数据流

```
v5 System
  ↓
  每个 goal 完成 → 自动 metric 收集
  ↓
  Postgres / SQLite (eval.db)
  ↓
  ┌─────────────┐     ┌──────────────┐
  │ 离线评估     │     │ 在线评估      │
  │ (每周)       │     │ (每个 goal)   │
  │ - 固定测试集 │     │ - 自动 metric │
  │ - 人类评分   │     │ - 反思收集    │
  │ - LLM 评分  │     │ - 趋势跟踪    │
  └──────┬──────┘     └──────┬───────┘
         │                   │
         └─────────┬─────────┘
                   ↓
              Dashboard
              - 成功率
              - 涌现曲线
              - 失败分析
              - Skill 复用率
```

---

## 八、reference（参考的评估方法学）

| 评估方法 | 借鉴理由 | 来源 |
|---------|---------|------|
| **SWE-bench** | 真实代码任务 | [已验证·子代理报告](https://www.swebench.com/) |
| **HLE** | 博士级难题 | [已验证·官方](https://en.wikipedia.org/wiki/Humanity%27s_Last_Exam) |
| **OSWorld** | Computer Use 真实任务 | [已验证·子代理报告](https://osworld.university.edu.au/) |
| **Voyager 自我评估** | 持续任务的轨迹分析 | [已验证·官方](https://arxiv.org/abs/2305.16291) |
| **Reflexion 91%** | 通过反思提升的实证 | [已验证·官方](https://arxiv.org/abs/2303.11366) |
| **Self-Refine +20%** | 迭代精化的实证 | [已验证·官方](https://arxiv.org/abs/2303.17651) |
| **Bubeck Sparks of AGI** | GPT-4 接近 AGI 但仍受限于工具 | [已验证·官方](https://arxiv.org/abs/2303.12712) |

---

## 九、与 v3 根本差异

| 维度 | v3 | v5 |
|------|----|----|
| 评估目标 | LLM 调优效果 | v5 架构 vs 纯 LLM |
| 评估时间 | 部署前 | 持续（在线） |
| 评估指标 | 准确率/速度 | 涌现 + 任务完成度 |
| 失败检测 | 工具级 | 元失败（系统不知道失败） |
| A/B 对比 | 无 | 强制（v5 vs v3） |
| 涌现曲线 | 无 | 核心评估 |

---

> 回到 [00_v5_manifest.md](./00_v5_manifest.md)
