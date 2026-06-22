# 07 · 决策理论(Decision Theory)

> v7 在不确定性下的决策借鉴决策理论、博弈论、强化学习的成熟框架。

---

## 一、期望效用理论(Expected Utility Theory)

### 1.1 期望效用公式

Von Neumann & Morgenstern (1944):

```
EU(a) = Σ P(o|a) · U(o)
```

- a = 行动(Action)
- o = 结果(Outcome)
- P(o|a) = 行动 a 导致 o 的概率
- U(o) = 结果 o 的效用

**最优决策**:a* = argmax EU(a)

### 1.2 v7 决策应用

```python
@dataclass
class Decision:
    """v7 决策候选。"""
    action: Action
    expected_utility: float
    probability_success: float          # LLM 估计
    utility_if_success: float
    utility_if_failure: float
    
    def expected_utility(self) -> float:
        return (
            self.probability_success * self.utility_if_success +
            (1 - self.probability_success) * self.utility_if_failure
        )

def choose_action(candidates: list[Decision]) -> Action:
    return max(candidates, key=lambda d: d.expected_utility()).action
```

---

## 二、前景理论(Prospect Theory)

### 2.1 Kahneman & Tversky (1979)

**核心发现**:人类决策偏离期望效用,呈"损失厌恶 + 参照依赖"。

```
V(x) = {
    (x - x₀)^α           if x ≥ x₀   (收益区间)
    -λ · (x₀ - x)^β      if x < x₀   (损失区间)
}
```

- α ≈ 0.88(收益敏感性 < 1)
- β ≈ 0.88(损失敏感性 < 1)
- λ ≈ 2.25(损失厌恶系数,损失权重 > 收益)

### 2.2 v7 偏差应用

| 偏差 | 表现 | v7 缓解 |
|------|------|---------|
| 损失厌恶 | replan 阈值过低 | 显式 reframing |
| 锚定 | 受用户首个 idea 锚定 | 多 idea brainstorm |
| 过度自信 | 高估成功概率 | Calibration 训练 |
| 框架效应 | 措辞影响决策 | 标准化 prompt |

---

## 三、多臂赌博机(Multi-Armed Bandit)

### 3.1 问题定义

N 个 arm(选项),每个 arm 有未知收益分布,目标是最大化累计收益。

**exploration vs exploitation**:
- Exploration:尝试未知 arm
- Exploitation:用已知最优 arm

### 3.2 v7 应用:Tool/Skill Selection

- 每个 Tool/Skill 是"arm"
- 收益 = 任务完成度提升
- 用 UCB1 或 Thompson Sampling 选

```python
def ucb1_select(tools: list[ToolStats]) -> Tool:
    """UCB1 算法选 tool。"""
    total_pulls = sum(t.pulls for t in tools)
    
    def ucb(t: ToolStats) -> float:
        if t.pulls == 0:
            return float('inf')
        exploitation = t.mean_reward
        exploration = math.sqrt(2 * math.log(total_pulls) / t.pulls)
        return exploitation + exploration
    
    return max(tools, key=ucb)
```

---

## 四、马尔可夫决策过程(MDP)

### 4.1 MDP 五元组

⟨S, A, P, R, γ⟩:
- S = 状态集合
- A = 行动集合
- P(s'|s,a) = 转移概率
- R(s,a) = 奖励
- γ = 折扣因子

### 4.2 v7 Kernel 作为 MDP

- S = KernelState(含 Goal, Plan, Beliefs, History)
- A = Actions(工具调用 / Plan / Ask user)
- P = LLM 决策 + 环境响应(随机)
- R = success + cost - risk(用户定义)
- γ = 0.99(标准折扣)

**策略 π(a|s) = argmax E[Σ γ^t R(s_t, a_t)]**

LLM 作为 π,但有缺陷:
- 无法穷举所有 s
- 训练数据 bias

v7 改进:
- 用 Critic 估计 V(s)
- 用 Planner 改进 π
- 用 Learning Loop 训练

---

## 五、贝叶斯决策(Bayesian Decision Theory)

### 5.1 贝叶斯公式

```
P(θ|D) = P(D|θ) · P(θ) / P(D)
```

- θ = 假设(参数)
- D = 数据(观测)
- P(θ) = 先验
- P(D|θ) = 似然
- P(θ|D) = 后验

### 5.2 v7 Belief Store

```python
def update_belief_bayesian(
    belief: Belief,
    observation: Observation,
) -> Belief:
    """v7 Belief Bayesian 更新。"""
    # 先验 = 当前 confidence
    prior_odds = belief.confidence / (1 - belief.confidence)
    
    # 似然比 = observation 支持度
    likelihood_ratio = compute_likelihood_ratio(belief, observation)
    
    # 后验
    posterior_odds = prior_odds * likelihood_ratio
    posterior = posterior_odds / (1 + posterior_odds)
    
    return Belief(
        claim=belief.claim,
        confidence=posterior,
        evidence_refs=belief.evidence_refs + [observation.id],
        last_confirmed_at=now(),
    )
```

详见 [42_BELIEF_STORE.md](./42_BELIEF_STORE.md)。

---

## 六、信息价值(Value of Information)

### 6.1 VoI 定义

信息 I 的价值 = 获取 I 后决策改进的期望效用:

```
VoI(I) = E[max_a EU(a|I)] - max_a EU(a)
```

### 6.2 v7 应用:Clarification 决策

- 若 VoI(用户澄清) > cost(询问成本)→ 询问
- 否则 → 用默认值或 best guess

```python
def should_clarify(user_input: str, ambiguities: list[Ambiguity]) -> bool:
    """决定是否询问用户澄清。"""
    for amb in ambiguities:
        voi = compute_voi(amb, user_input)
        cost = clarification_cost(amb)
        if voi > cost:
            return True
    return False
```

---

## 七、博弈论(Game Theory)

### 7.1 合作 vs 竞争

多 Agent 系统中,Agent 可能是合作或竞争:

| 类型 | 描述 | 策略 |
|------|------|------|
| 合作(Cooperative) | 所有 Agent 共享目标 | 联合决策,Convex optimization |
| 非合作(Non-cooperative) | Agent 有独立目标 | Nash Equilibrium |
| 混合(Hybrid) | 部分共享,部分独立 | Mechanism Design |

### 7.2 v7 多 Agent 默认合作

- v7 多 Agent 默认 cooperative(共享 Goal)
- 但有 internal resource competition(资源竞争)
- 详见 [38_RACE_RESOLUTION.md](./38_RACE_RESOLUTION.md)

### 7.3 机制设计(Mechanism Design)

v7 设计 incentive-compatible 机制:
- Agent 诚实报告能力,获得匹配任务
- Agent 完成任务,获得 reward
- 不诚实 → 损失 > 收益

---

## 八、强化学习与 v7

### 8.1 v7 与 RL 关系

- v7 不是纯 RL(无大量 trial-and-error)
- 但借鉴 RL 的 reward shaping, policy gradient, exploration

### 8.2 Reward Shaping

```python
def shaped_reward(state, action, outcome) -> float:
    """v7 shaped reward,不是单一标量。"""
    return (
        outcome.success_score * 1.0 +           # 任务完成
        - outcome.cost_usd * 0.1 +              # 成本
        - outcome.risk_score * 0.5 +            # 风险
        + outcome.user_satisfaction * 0.3      # 用户满意度
    )
```

---

## 九、风险决策(Risk Decision)

### 9.1 风险与不确定性

Knight (1921) 区分:
- **风险**(Risk):已知概率分布
- **不确定性**(Uncertainty):未知概率分布

### 9.2 v7 风险框架

| 类型 | v7 处理 |
|------|---------|
| 已建模风险 | 用期望效用决策 |
| 部分建模 | 用贝叶斯 + 信息价值 |
| 完全未知 | 触发 supervisor + ask user |

详见 [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md)。

---

## 十、决策架构

### 10.1 v7 决策层

```
User Input
    ↓
[Intent Understanding] ←── 意图理解 [17_INTENT_UNDERSTANDING.md]
    ↓
[Requirement Engineering] ←── 需求解析 [10_REQUIREMENT_ENGINEERING.md]
    ↓
[Decision Engine] ←── 本章:效用 + 贝叶斯 + VoI
    ↓
[Planner] ←── HTN + LLM fallback
    ↓
[Executor]
```

### 10.2 决策 Engine 内部

```python
class DecisionEngine:
    """v7 决策引擎。"""
    
    def decide(self, candidates: list[Action], context: DecisionContext) -> Action:
        # 1. 期望效用排序
        sorted_actions = sorted(candidates, key=lambda a: a.expected_utility(), reverse=True)
        
        # 2. VoI 检查:是否需要更多信息
        if self.should_clarify(context):
            return Action.ASK_USER
        
        # 3. 风险检查:高风险动作需 supervisor 确认
        if sorted_actions[0].risk_level > RiskLevel.HIGH:
            return Action.SUPERVISOR_REVIEW
        
        # 4. 返回最优
        return sorted_actions[0]
```

---

## 十一、反思

**反思 1**:LLM 是否能做理性决策?
- 训练数据包含大量人类非理性决策
- LLM 可能继承这些偏差
- v7 必须显式校正(用 calibration + supervisor)

**反思 2**:效用函数 V 怎么定?
- 用户定义 + 系统辅助
- v7 不假设 V 已知,支持 learning V from feedback

**反思 3**:博弈论是否过度?
- v7 多 Agent 多数场景是合作(共享 Goal)
- 博弈论主要用在资源竞争 + 议价场景

---

> **下一篇**:[08_INVARIANTS.md](./08_INVARIANTS.md) — 12 条不变量详解