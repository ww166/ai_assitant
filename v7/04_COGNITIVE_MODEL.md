# 04 · 认知模型(Cognitive Model)

> v7 借鉴人类认知科学的成熟理论,为 AI 系统建立认知架构基础。
> 涵盖:**双过程理论**、**ACT-R**、**工作记忆**、**长期记忆**、**元认知**、**认知偏差**。

---

## 一、为什么 AI 需要认知模型

### 1.1 LLM 作为"系统1"的局限

Kahneman 双过程理论(2011, "Thinking, Fast and Slow"):
- **系统1**(System 1):快速、自动、情感、直觉、无意识
- **系统2**(System 2):慢速、刻意、逻辑、分析、有意识

**LLM 本质是系统1的强模仿者**:
- 训练时大量 exposure 让 LLM"内化"系统2推理,但推理时仍是 fast pattern matching
- 表现为:对熟悉任务反应快,对新颖任务容易出错
- 缺乏真正的"慢思考"

### 1.2 v7 的认知架构选择

| 认知功能 | LLM 能力 | v7 补充 |
|---------|---------|---------|
| 模式识别(系统1) | ✅ 强 | LLM 直接处理 |
| 逻辑推理(系统2) | ⚠️ 中等 | + Chain-of-Thought + Critic |
| 工作记忆 | ⚠️ 受 context window 限制 | + Belief Store + Compaction |
| 长期记忆 | ❌ 弱(无跨 session) | + MemoryProvider + Vector Store |
| 元认知 | ⚠️ 中等(易自欺) | + Self-Reflection + 反理性化保护 |
| 注意力控制 | ⚠️ 受 prompt 影响 | + Constraint Graph + Attention 引导 |
| 认知偏差检测 | ❌ 弱 | + Cognitive Bias Detector |

---

## 二、ACT-R 架构借鉴

### 2.1 ACT-R 简介

ACT-R(Anderson 1990, "The Adaptive Character of Thought")是认知科学主流架构:
- **Declarative Memory**:事实性知识
- **Procedural Memory**:技能/规则
- **Working Memory**:当前任务相关激活信息
- **Production System**:规则匹配 → 行动

### 2.2 v7 映射

| ACT-R 组件 | v7 工程组件 |
|-----------|-------------|
| Declarative Memory | Knowledge Graph + Vector Store |
| Procedural Memory | Skill Library |
| Working Memory | Session Context + Belief Store(L3) |
| Production System | Planner + Workflow |
| Activation | Belief.priority + relevance_score |
| Retrieval | MemoryProvider.prefetch(query) |

### 2.3 激活方程

ACT-R 激活方程(Anderson 2004):
```
A_i = ln(Σ t_j^(-d)) + Σ W_k · I_{jk}
```

其中:
- A_i = 元素 i 的激活
- t_j = 元素 j 距今时间
- d = 衰减常数
- W_k = 第 k 个 source 的权重
- I_{jk} = 第 k 个 source 对 j 的指示

**v7 应用**:
- Belief Store 检索时用激活式排序
- 越近越频繁引用的 Belief 排名越高
- 类似 ACT-R 的 spreading activation

---

## 三、认知偏差与缓解

### 3.1 LLM 的主要认知偏差

来自认知科学 + AI 研究:

| 偏差 | 描述 | LLM 表现 | v7 缓解 |
|------|------|---------|---------|
| **Anchoring** | 依赖首个信息 | 第一个 prompt 锚定后续回答 | Critic 多角度评估 |
| **Confirmation Bias** | 寻找支持性证据 | 不质疑自己的前提 | Devil's Advocate Role |
| **Availability Heuristic** | 依赖易回忆案例 | 训练数据常见模式优先 | 显式 Belieflist 检索 |
| **Framing Effect** | 受表述方式影响 | 不同措辞产生不同输出 | Standardized Prompt Format |
| **Sunk Cost Fallacy** | 坚持已投入方向 | 长链推理不回头 | Mandatory Replan 检查点 |
| **Overconfidence** | 高估自己正确性 | 表达过度自信 | Confidence Calibration |
| **Automation Bias** | 信任自动化 | agent 接受错误 tool 输出 | Mandatory Cross-Check |
| **Sycophancy** | 迎合用户 | 同意用户错误判断 | Independent Supervisor |
| **Hallucination** | 编造事实 | LLM 经典问题 | RAG + Source Citation |

### 3.2 反理性化保护(Rationalization Defense)

**问题**:LLM 经常"自圆其说",即事后给错误决策找合理解释。

**v7 方案**:
1. **元认知循环**(详见 [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md))
2. **强制"为什么"追问**:每个决策必须给出"如果不这样会怎样"
3. **Devil's Advocate Role**:另一个 Agent 专门反驳
4. **Counterfactual Analysis**:用 [v6/§02 what_if](../v6/02_protocol_io.md) 重新模拟
5. **Confidence Calibration**:每次输出附带 confidence + 不确定性区间

---

## 四、工作记忆管理

### 4.1 Miller 7±2 法则

George Miller (1956) "The Magical Number Seven, Plus or Minus Two":
- 人类工作记忆容量约 7±2 个 chunk
- LLM 类似(context window 内的"激活"信息)

### 4.2 v7 工作记忆设计

```python
@dataclass
class WorkingMemory:
    """v7 工作记忆,模仿 ACT-R + Miller 7±2。"""
    
    # 7±2 个 chunk 的活跃 Belief
    active_beliefs: list[Belief]            # 长度 ≤ 9
    
    # 当前 Goal + Plan
    current_goal: Goal
    current_plan: Plan
    
    # 当前 Operation 上下文
    current_operation: Operation | None
    
    # 当前 attention 焦点
    attention_focus: str
    
    # 元认知状态
    metacognitive_state: MetacognitiveState
```

**约束**:
- active_beliefs 数量 ≤ 9(Miller 上限)
- 超限触发 LLM 强制"consolidation"(类似人脑)
- attention_focus 由 Planner + User Steering 共同决定

---

## 五、长期记忆架构

### 5.1 L1-L5 层次(继承 v6 + 扩展)

```
L0: System Prompt(字节稳定,I-4)
L1: Session Context(Working Memory,容量限制)
L2: Compaction Summary(短期到中期,语义保留)
L3: Belief Store(中期,带 confidence 的 evidence 集合)
L4: Episodic Memory(中期,事件序列)
L5: World Model(长期,显式 Belief + Knowledge Graph)
```

### 5.2 各层特性

| 层 | 容量 | 持久 | 更新频率 | 检索方式 |
|----|------|------|---------|---------|
| L0 | ~5K tokens | ❌(重建) | 创建时固定 | 直接 |
| L1 | ~50K tokens | ❌ | 每次 Turn | LRU + relevance |
| L2 | ~20K tokens | ✅ | Compaction 时 | 最近 + summary |
| L3 | ~1M Beliefs | ✅ | 每次 Operation | 激活 + 索引 |
| L4 | ~10K episodes | ✅ | 每次 Goal 完成 | 时间 + 内容 |
| L5 | 无限 | ✅ | 持续 | Graph + Vector |

---

## 六、认知架构总览

```
                    用户输入
                       ↓
              ┌─────────────────┐
              │  Input Parser   │ ←─── NLP + 意图理解
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │ Requirement Eng │ ←─── 形式化需求图 [I-8, I-12]
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │   Planner       │ ←─── HTN + LLM fallback
              │  (System 2)     │
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │   Executor      │ ←─── 工具调用 + 动作执行
              │  (System 1)     │
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │   Observer      │ ←─── 结果收集 + Observation [I-2]
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │ Belief Updater  │ ←─── Bayesian 更新 + 冲突解决
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │  Supervisor     │ ←─── 独立监督 + 异常检测 [I-9]
              └─────────────────┘
                       ↓
              ┌─────────────────┐
              │ Meta-Cognition  │ ←─── 元认知循环 + 反理性化
              └─────────────────┘
                       ↓
                    决策输出
```

---

## 七、反思

**反思 1**:认知模型是"模仿"还是"借鉴"?
- v7 借鉴 ACT-R / 双过程理论,但 LLM 不是人脑
- 关键是:找到 LLM 的"等价机制"(如 Working Memory → context window)

**反思 2**:过度结构化是否会让 agent 失去灵活性?
- 风险:认知架构过死,LLM 创意被压制
- 缓解:Planner / Reflect 用 LLM(开放),Workflow / 死锁检测用形式化(保证)

**反思 3**:认知偏差检测能否真正生效?
- ⚠️ LLM 检测 LLM 的偏差是"用偏差检测偏差"
- 方案:用统计方法(频率异常)+ 形式化约束(逻辑矛盾)+ 独立 Supervisor

---

> **下一篇**:[05_CONTROL_THEORY.md](./05_CONTROL_THEORY.md) — PID + 卡尔曼滤波 + 反馈控制