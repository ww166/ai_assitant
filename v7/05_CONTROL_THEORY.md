# 05 · 控制论(Control Theory)

> v7 借鉴控制论的核心思想(PID、卡尔曼滤波、反馈控制),构建 AI 系统的稳定运行机制。
> **核心命题**:任何控制系统都需要 feedback;AI agent 是控制系统,必须有 supervisor。

---

## 一、为什么 AI 需要控制论

### 1.1 LLM 的本质是"开环"系统

**开环系统**(Open-loop):输出不影响输入,无反馈。
- 纯 LLM 调用是开环:输入 prompt → 输出 response,response 不影响 prompt

**问题**:
- 错误无法纠正
- 漂移无法检测
- 目标无法保证达成

### 1.2 闭环系统(Closed-loop)

```
       ┌──────────────────────────┐
       ↓                          │
   Goal ──→ Controller ──→ Plant ─┤
                ↑               │
                │               ↓
                └─── Sensor ←─── Output
```

- Controller:决策器(v7 Kernel + Planner)
- Plant:被控对象(Sandbox + Tools)
- Sensor:观测器(v7 Observer + Belief Updater)
- Feedback:从 output 到 controller 的反馈

### 1.3 v7 作为闭环系统

v7 Kernel 主循环 = 闭环控制器:
```python
# v7 Kernel 闭环(详见 [23_EXECUTION_LOOP.md](./23_EXECUTION_LOOP.md))
while not goal_achieved:
    observation = sensor.observe(state)        # Sensor
    belief = update_belief(state, observation) # Estimator
    action = controller.decide(belief)         # Controller
    new_state = plant.execute(action)          # Plant
    state = new_state                          # Feedback
```

---

## 二、PID 控制器

### 2.1 PID 简介

PID(Proportional-Integral-Derivative)是最广泛应用的控制器:

```
u(t) = K_p · e(t) + K_i · ∫e(τ)dτ + K_d · de(t)/dt
```

- **P**(比例):基于当前误差
- **I**(积分):基于历史误差累积
- **D**(微分):基于误差变化率

### 2.2 v7 任务控制 PID

设:
- e(t) = 任务完成度误差(0 = 未完成, 1 = 完成)
- K_p, K_i, K_d = PID 参数

则 v7 任务控制器输出:
```
control_signal = K_p · e(t) + K_i · Σe(τ) + K_d · Δe(t)
```

control_signal 解释:
- 控制信号 > 阈值 → 加速(更多并行)
- 控制信号 < -阈值 → 减速(replan)
- 控制信号 ≈ 0 → 正常推进

### 2.3 应用:动态资源分配

| 任务状态 | PID 输出 | v7 行为 |
|---------|---------|---------|
| 进度落后 (e>0) | u 增加 | 增加并行 agent |
| 进度超前 (e<0) | u 减少 | 释放资源 |
| 进度停滞 (Δe=0,Σe 大) | u 大(积分饱和) | 触发 replan |

---

## 三、卡尔曼滤波(Kalman Filter)

### 3.1 为什么 v7 需要卡尔曼滤波

**问题**:v7 的"世界模型"(World Model / Belief)是不确定的;Observation 有噪声;LLM 输出有幻觉。

**解法**:用卡尔曼滤波融合预测和观测,得到最优估计。

### 3.2 卡尔曼滤波 5 方程

```
预测:
  x̂⁻ = F · x̂ + B · u          # 状态预测
  P⁻ = F · P · Fᵀ + Q          # 协方差预测

更新:
  y = z - H · x̂⁻                # 测量残差
  S = H · P⁻ · Hᵀ + R          # 残差协方差
  K = P⁻ · Hᵀ · S⁻¹              # 卡尔曼增益
  x̂ = x̂⁻ + K · y               # 状态更新
  P = (I - K · H) · P⁻           # 协方差更新
```

### 3.3 v7 Belief 更新映射

| 卡尔曼 | v7 |
|--------|-----|
| x̂ (状态) | Belief claim |
| P (协方差) | Belief confidence |
| F (转移) | 时间衰减 + 上下文变化 |
| z (测量) | Observation |
| H (观测) | Observation → Belief 映射函数 |
| Q (过程噪声) | LLM 推理不确定性 |
| R (测量噪声) | Observation 不确定性 |

**v7 Belief 更新算法**(Bayesian-like):
```python
def update_belief_kalman(belief, observation, q_noise=0.1, r_noise=0.05):
    # 预测:Belief 因时间衰减
    predicted_confidence = belief.confidence * decay(belief.last_confirmed_at)
    predicted_cov = belief.covariance + q_noise
    
    # 更新:融合 Observation
    residual = observation.confidence - belief.claim_match_score(observation)
    innovation = predicted_cov / (predicted_cov + r_noise)
    new_confidence = predicted_confidence + innovation * residual
    new_cov = (1 - innovation) * predicted_cov
    
    return Belief(
        claim=belief.claim,
        confidence=clamp(new_confidence, 0.0, 1.0),
        covariance=new_cov,
        evidence_refs=belief.evidence_refs + [observation.id],
        last_confirmed_at=now(),
    )
```

---

## 四、稳定性分析

### 4.1 控制系统稳定性

控制系统稳定当且仅当:系统响应有界。

**Lyapunov 稳定性定理**(1892):
- 若存在正定函数 V(x),使得 V̇(x) ≤ 0,则系统在原点稳定

### 4.2 v7 稳定性条件

设 V = task_progress(0 → 1),则:
- dV/dt > 0:任务推进(稳定)
- dV/dt < 0:任务回退(可能不稳定)
- dV/dt = 0 持续:停滞(触发 I-9 Task Liveness)

**v7 稳定性条件**:
- ∀ task: dV/dt ≥ 0 OR abandoned(Δt)
- 若 dV/dt < 0 持续 T_critical → 触发 supervisor 介入

---

## 五、鲁棒控制(Robust Control)

### 5.1 不确定环境下的控制

v7 Agent 在不确定环境(Sandbox 不可用 / LLM 超时 / Tool 失败)中执行,需要鲁棒控制。

**H∞ 控制**(Zames 1981):
- 最小化最坏情况下的性能损失
- 适合 v7 的"防御式"控制策略

### 5.2 v7 鲁棒策略

| 不确定性 | v7 应对 |
|---------|---------|
| LLM 超时 | Retry with backoff + fallback model |
| Tool 失败 | Alternative tool chain |
| Sandbox 不可用 | Sandbox failover |
| Goal 不清晰 | Clarification prompt + replan |
| Budget 超限 | Graceful degradation + report to user |

---

## 六、自适应控制(Adaptive Control)

### 6.1 为什么需要自适应

v7 Agent 在长任务中,环境变化大,固定参数控制器性能下降。

**MRAC**(Model Reference Adaptive Control, Whitaker 1958):
- 参考模型给出理想输出
- 实际输出与参考比较,调整控制器参数

### 6.2 v7 自适应机制

```
Reference Model(理想进度曲线)
        ↑
        │ 误差
        ↓
Actual Progress(实际 v7 进度)
        ↓
Parameter Adjustment(K_p, K_i, K_d 调整)
        ↓
Controller(PID)
```

**应用**:
- v7 Learning Loop 调整 Planner 参数
- Skill 进化调整 Skill Selection 权重
- Cost 优化调整 Model Selection

---

## 七、状态观测器(State Observer)

### 7.1 不可直接观测的状态

LLM 的"内部状态"(intent / confidence / reasoning)是 black box。

### 7.2 v7 状态观测器

借鉴 Luenberger Observer (1964):
```
x̂̇ = A·x̂ + B·u + L(y - C·x̂)
```
其中 L 是观测器增益。

**v7 实现**:
- Agent Profile 包含"诊断问题"(probe questions)
- 定期问 Agent:"你确定吗?为什么?"
- 用 response 反推 internal state

---

## 八、控制论与 v7 不变量

| 控制论概念 | v7 不变量 |
|-----------|----------|
| 稳定性 | I-9(Task Liveness) |
| 可观测性 | I-6(OTel + Cost-aware) |
| 可控性 | I-4(Cache Sacred + Compaction) |
| 鲁棒性 | [111_FALLBACK.md](./111_FALLBACK.md) |
| 自适应性 | [74_META_LEARNING.md](./74_META_LEARNING.md) |

---

## 九、反思

**反思 1**:控制论是否过度工程化?
- 简单任务确实不需要 PID,但 v7 定位是"复杂任务系统"
- PID + 卡尔曼只是工具,v7 按需选用

**反思 2**:LLM 输出能作为 Kalman 测量吗?
- LLM 输出有 hallucination / 偏见 / 不确定性
- 必须配合 confidence calibration + Supervisor
- 不是"真测量",是"软测量"(soft sensing)

**反思 3**:自适应是否会失控?
- 必须有 supervisor 上界(防止参数漂移)
- 必须有 learning budget(防止过度学习)

---

> **下一篇**:[06_DISTRIBUTED_SYSTEMS.md](./06_DISTRIBUTED_SYSTEMS.md) — CAP / FLP / 共识 / 矢量时钟