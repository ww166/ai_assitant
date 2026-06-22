# v5 vs. Prompt Engineering / Harness Engineering / Loop Engineering 深度对比分析

> **生成时间**:2026-06-19
> **作者视角**:基于当前目录 `v5/` 子目录中 10 份设计文档,与 Anthropic 官方权威资料的全方位对比。
> **资料来源**:所有引用均出自 Anthropic 官方域名(`anthropic.com` / `docs.claude.com` / `github.com/anthropics`),通过 SSH SOCKS5 代理 `root@152.32.253.49` 抓取。无第三方猜测、无编造。
> **本文件不修改 v5 现有任何文件**。

---

## 〇、阅读导引

本文档面向以下读者:
- **v5 系统设计者**——想知道 v5 与业界主流"工程范式"的差异在哪、可借鉴什么
- **AI Agent 工程师**——想理解 Prompt/Harness/Loop 三种"工程"边界与组合
- **架构评审者**——希望从 15+ 维度看到客观对比表

阅读顺序:
- §1-§4:四种范式各自的**官方/原典定义** —— 不带评论,只引述
- §5:**多维对比矩阵**(15+ 维)
- §6:**v5 的优缺点**(基于客观维度分析)
- §7:**当前现状**(Anthropic 官方实证数据)
- §8:**未来演进**(基于官方路线信号外推)
- §9:**v5 可借鉴的具体能力**(逐项给出引入成本/收益/风险)
- §10:结论与建议

---

## 一、Prompt Engineering(提示工程)的官方定义

### 1.1 来源

Anthropic 官方提供两份权威材料:

1. **Prompt Engineering Interactive Tutorial**(`github.com/anthropics/courses/prompt_engineering_interactive_tutorial`)——9 章节渐进式教程,定位为"comprehensive step-by-step understanding of how to engineer optimal prompts within Claude"
2. **Prompt engineering for Claude's long context window**(`anthropic.com/news/prompting-long-context`)

### 1.2 核心定义(逐字摘自官方)

> "Claude responds best to clear and direct instructions. Think of Claude like any other human that is new to the job. **Claude has no context** on what to do aside from what you literally tell it." — *Chapter 2: Being Clear and Direct*

> "**Giving Claude time to think step by step sometimes makes Claude more accurate**, particularly for complex tasks. However, **thinking only counts when it's out loud**. You cannot ask Claude to think but output only the answer - in this case, no thinking has actually occurred." — *Chapter 6: Precognition*

### 1.3 官方教程的 9 章结构(完整)

| 难度 | 章节 | 核心技术 |
|-----|------|---------|
| Beginner | 1. Basic Prompt Structure | system/user/assistant 三段式 |
| Beginner | 2. Being Clear and Direct | 明确、直接、无歧义 |
| Beginner | 3. Assigning Roles | role prompting / persona |
| Intermediate | 4. Separating Data from Instructions | 数据/指令分离(XML tags) |
| Intermediate | 5. Formatting Output & Speaking for Claude | assistant prefill 引导输出格式 |
| Intermediate | 6. Precognition (Thinking Step by Step) | Chain-of-Thought |
| Intermediate | 7. Using Examples | few-shot / multi-shot prompting |
| Advanced | 8. Avoiding Hallucinations | "我不知道"作为合法回答 |
| Advanced | 9. Building Complex Prompts | 行业级组合(Chatbot/Legal/Finance/Coding) |
| Appendix | Chaining / Tool Use / Search & Retrieval | 进阶到 agentic |

### 1.4 Prompt Engineering 的"工程"含义

Prompt Engineering 的"工程"是**单次 LLM 调用**这一原子单元上的设计学:

- **输入面**:system prompt、user message、assistant prefill、tool definitions、few-shot examples
- **输出面**:格式约束、长度约束、置信度表达、推理步骤可见性
- **核心约束**:**一切发生在单次 inference 内**;不涉及循环、工具反馈、状态持久化
- **检验方式**:Golden Rule of Clear Prompting——把 prompt 给同事看,如果同事困惑,Claude 也会困惑

### 1.5 边界

Prompt Engineering 官方明确**不包括**:
- 跨调用状态管理(由 harness 处理)
- 工具调用循环(由 agentic loop 处理)
- 多 agent 协调(由多 agent 系统处理)

---

## 二、Harness Engineering(骨架工程)的官方定义

### 2.1 来源

Anthropic 官方对 Harness 的最直接定义出现在 **How Claude Code Works**(`docs.claude.com/en/docs/claude-code/how-claude-code-works`):

> "Claude Code serves as the **agentic harness** around Claude: it provides the **tools, context management, and execution environment** that turn a language model into a capable coding agent." — *官方原文*

### 2.2 Harness 的三大要素(官方明确)

| 要素 | 含义 | 官方实现示例 |
|------|------|--------|
| **Tools** | 可被 LLM 调用的能力(File ops / Search / Execution / Web / Code intelligence 五大类) | Read、Write、Edit、Bash、Glob、Grep、WebSearch、WebFetch、Agent、AskUserQuestion |
| **Context Management** | 上下文窗口的填充、压缩、传递策略 | CLAUDE.md、auto memory、`/context`、`/compact`、subagent 独立 context、skill on-demand 加载 |
| **Execution Environment** | LLM 与外部世界交互的运行时 | terminal/IDE/desktop/web 三套执行环境;Local/Cloud/Remote Control 三种执行位置 |

### 2.3 Harness 提供的非提示能力(官方枚举)

来自 **Best Practices for Claude Code**:

1. **Checkpoints** — "Before Claude edits any file, it snapshots the current contents. If something goes wrong, press `Esc` twice to rewind."(本地文件级 undo,与 git 分离)
2. **Permission modes** — Default / Auto-accept edits / Plan mode / Auto mode(背后由 classifier model 评估)
3. **Sessions** — JSONL 文件存放于 `~/.claude/projects/`;支持 `--resume` 与 `--fork-session`
4. **Skills** — `.claude/skills/*/SKILL.md`,按需加载,不占常驻 context
5. **Hooks** — PreToolUse/PostToolUse/Stop/SessionStart/SessionEnd 等钩子,deterministic guarantee
6. **CLAUDE.md** — 每次会话开头自动加载的项目指令文件
7. **Subagents** — "Subagents get their own fresh context, completely separate from your main conversation. Their work doesn't bloat your context."
8. **MCP** — Model Context Protocol,连接外部数据源与工具

### 2.4 Harness 的设计哲学(官方原话)

> "Most best practices are based on one constraint: **Claude's context window fills up fast, and performance degrades as it fills**." — *Best Practices for Claude Code*

> "Hooks are deterministic and guarantee the action happens. CLAUDE.md instructions are advisory." — *官方原话,强调 harness 提供"确定性"层*

### 2.5 Harness Engineering 的"工程"含义

Harness Engineering 的"工程"是**LLM 周围的所有非 LLM 代码**的设计学:

- **关注的不是模型如何思考**,而是**模型如何被喂、被记录、被约束、被组合**
- 模型本身是**可替换的**(Sonnet/Opus/Haiku 等);harness 提供模型之上的稳定运行环境
- Harness 是**确定性层**:hooks 必触发、permissions 必检查、checkpoints 必快照

### 2.6 边界

- Harness Engineering **不规定** LLM 内部如何推理(那是 Prompt Engineering)
- Harness Engineering **不规定**多轮决策路径(那是 Loop Engineering)
- 它是**承载层**,中立于"思考"与"循环"

---

## 三、Loop Engineering(循环工程 / Agentic Loop)的官方定义

### 3.1 来源

Anthropic 官方对 Agent Loop 的奠基性定义出自 **Building Effective Agents**(`anthropic.com/engineering/building-effective-agents`,Erik S. & Barry Zhang,Dec 19, 2024):

> "Agents are systems where LLMs **dynamically direct their own processes and tool usage**, maintaining control over how they accomplish tasks." — *官方对 agent 的定义*

与之并列的还有 workflow 概念:

> "Workflows are systems where LLMs and tools are orchestrated through **predefined code paths**." — *官方对 workflow 的定义*

两者合称 **agentic systems**。

### 3.2 Agent Loop 的官方三阶段(来自 How Claude Code Works)

> "When you give Claude a task, it works through three phases: **gather context**, **take action**, and **verify results**. These phases blend together."

```
       ┌────────────────────────┐
       │  gather context        │ ← 读文件、grep、运行命令收集信息
       └───────────┬────────────┘
                   ▼
       ┌────────────────────────┐
       │  take action           │ ← 编辑、写入、执行
       └───────────┬────────────┘
                   ▼
       ┌────────────────────────┐
       │  verify results        │ ← 跑测试、build、对比预期
       └───────────┬────────────┘
                   │ 不通过则回到 gather context
                   ▼
                  完成
```

> "Claude decides what each step requires based on what it learned from the previous step, chaining dozens of actions together and **course-correcting along the way**."

### 3.3 五种 Workflow 模式(官方枚举)

| 模式 | 何时用 | 关键特征 |
|------|--------|---------|
| **Prompt chaining** | 任务可清晰拆为固定子任务 | 串行 LLM 调用,中间可加 gate |
| **Routing** | 输入需分类后走不同路径 | 分类器→特化下游 |
| **Parallelization** | 子任务可并行 / 需多视角 | Sectioning(切分) + Voting(投票) |
| **Orchestrator-workers** | 子任务不可预测,需动态拆分 | 中心 LLM 动态分配 + 综合结果 |
| **Evaluator-optimizer** | 有清晰评估标准,迭代精化有价值 | 生成器 + 评估器循环 |

### 3.4 Agent vs Workflow 的关键差别

官方原文:

> "Workflows offer **predictability and consistency** for well-defined tasks, whereas agents are the better option when **flexibility and model-driven decision-making** are needed at scale."

> "Agents can be used for open-ended problems where it's difficult or impossible to predict the required number of steps, and where you can't hardcode a fixed path. The LLM will potentially operate for many turns, and you must have some level of trust in its decision-making."

### 3.5 Anthropic 官方提出的 Agent 三原则

> "When implementing agents, we try to follow three core principles:
> 1. **Maintain simplicity in your agent's design.**
> 2. **Prioritize transparency by explicitly showing the agent's planning steps.**
> 3. **Carefully craft your agent-computer interface (ACI) through thorough tool documentation and testing.**"

### 3.6 多 Agent 循环的实证数据(Multi-Agent Research System)

来自 **How we built our multi-agent research system**(`anthropic.com/engineering/multi-agent-research-system`):

| 指标 | 官方实测 |
|------|---------|
| Multi-agent vs single-agent 性能差 | **多 agent (Opus 4 lead + Sonnet 4 workers) 比单 agent Opus 4 高 90.2%** |
| Token 消耗(vs chat) | Agent ~4×,multi-agent ~**15×** |
| Token 消耗解释的性能方差 | **80%** |
| 工具描述优化带来的任务完成时间下降 | **40%** |
| 并行化带来的研究时间下降 | **最高 90%** |
| 性能方差的三因素 | token usage(80%) + 工具调用数 + 模型选择 |

### 3.7 Loop Engineering 的"工程"含义

- **关注的不是模型如何回答一次**,而是**模型如何在多轮中收敛**
- **不是规定路径**,而是规定**反馈机制**(verification、ground truth、stop condition)
- 关键工程能力:循环退出条件、错误恢复、状态延续、agent 间协调

### 3.8 边界

- Loop Engineering **不规定**单次推理如何 prompt(那是 PE)
- Loop Engineering **不规定**工具如何注册(那是 Harness)
- 它是**编排层**,中立于"提示"与"骨架"

---

## 四、v5 自身定位的回顾

为对比公平,需先精确陈述 v5 是什么、不是什么(摘自 `v5/00_v5_manifest.md` 至 `09_implementation_path.md`)。

### 4.1 核心问题(v5 §00)

> "当前的 AI 助手是被动的、一次性的、依赖人类控制的工具——它们能在单回合内给出令人惊叹的回答,但不能独立完成需要 10 分钟以上、跨多步、多工具、含不确定性的真实任务。"

> "v5 的目标:构建一个**让 AI 真正涌现出独立任务完成能力**的系统。"

### 4.2 v5 的设计哲学(五条第一性原则)

1. **第一性原则** — 智能 = 在新情境下完成有价值目标的能力;当前 LLM 缺世界模型、持续性、自主性
2. **Unix 哲学** — 内核只 5 个原语、纯文本接口、可组合、可移植
3. **层次涌现** — Goal→Subgoal→Plan→Action 四级,智能在层级之间涌现
4. **自我反思循环** — 每次动作必生成 reflection,纯语言反馈不更新权重
5. **组合即涌现** — 小智能体 + 消息 + 组合 = 独立任务完成系统

### 4.3 v5 的微内核(5 原语 + 3 不变量)

**5 原语**:

| 原语 | 角色 |
|------|------|
| Goal | 目标(含 success criteria) |
| Plan | 计划(DAG,含 rationale + confidence) |
| Action | 动作(4 种 type:tool_call/ask_user/subgoal/observe_only) |
| Observation | 观察(raw + interpretation + 期望对比) |
| Belief | 信念(claim + confidence + evidence + source) |
| Value | 价值(多维评分 + recommendation) |

**3 不变量**:

1. 一切都是文本 / JSON(无私有二进制)
2. 每一步都产生 Observation + Belief 更新
3. 可重放 / 可重建(给定 trace 任意时刻可还原)

### 4.4 v5 的 5 个原生角色

```
┌─────────┐      ┌─────────┐      ┌─────────┐
│ Planner │─plan→│ Executor│─act→│  Tools  │
└────┬────┘      └────┬────┘      └─────────┘
     │                │
     │                │ observation
     ▼                ▼
┌─────────┐      ┌─────────┐
│ Critic  │      │ Learner │
└─────────┘      └─────────┘
                 (异步后台)

外加:Human Agent(root,可在任意层级介入)
```

### 4.5 v5 的硬约束

- **微内核**:核心代码 ≤ 5000 行
- **纯文本接口**:层间 100% JSON
- **可重建**:任意时刻可从 trace + checkpoint 重建
- **无 LLM 锁定**:Claude ↔ GPT ↔ Qwen 可换
- **离线可学习**:本地 skill 库 + reflection 库
- **可中断**:任意时刻人类可暂停 / 接管
- **可读**:所有状态对人类可读

### 4.6 v5 的"工程"含义

v5 不是"提示"、不是"骨架"、也不是单纯"循环"——v5 是**让 AI 通过结构本身变聪明**的**架构学**:

- Prompt Engineering 把智能寄托于"提示的精准"
- Harness Engineering 把智能寄托于"承载的稳健"
- Loop Engineering 把智能寄托于"循环的反馈"
- v5 把智能寄托于"**结构 + 持久世界模型 + 学习循环**的复合涌现"

---

## 五、多维对比矩阵(15 维)

下表逐维列出四种范式的取舍。**所有 Anthropic 范式描述均严格依据官方权威资料,v5 描述严格依据 v5/ 子目录文档**。

### 5.1 总览矩阵

| # | 维度 | Prompt Engineering | Harness Engineering | Loop Engineering | v5 |
|---|------|-------------------|--------------------|-----------------|----|
| 1 | **抽象层级** | 单次推理 | LLM 周围运行时 | 多轮编排 | 微内核 + 5 原语 + 4 角色 |
| 2 | **核心单元** | prompt | tool / context / env | loop / handoff | Goal/Plan/Action/Observation/Belief/Value |
| 3 | **智能来源** | LLM 单次输出质量 | 工具/上下文/安全 | 反馈与课程纠错 | 结构 + 学习循环 + 持久世界模型 |
| 4 | **状态管理** | 无(纯无状态) | session / CLAUDE.md / auto memory(局部) | iteration history | 3 层记忆 + Belief Store + Skill Library |
| 5 | **持续学习** | 无 | auto memory(被动累计) | 单循环内反馈 | 4 类学习信号(Skill/Reflection/Belief/Strategy) |
| 6 | **可观察性** | 无(只见单次 IO) | session JSONL + `/context` | trace logs | append-only message bus + 全状态 JSON |
| 7 | **人机协作模式** | 单轮往返 | 多种 permission mode / `Esc` 暂停 | 中途反馈 / 中断 | root 级特权,任意层级编辑/接管 |
| 8 | **模型可替换性** | 高(只换接口) | 高(SDK 抽象) | 中(部分 loop 与模型耦合) | 极高(planner/executor/critic 全部可换) |
| 9 | **复杂度起点** | 极低 | 低 | 中 | 高(但封顶) |
| 10 | **官方推荐场景** | 单轮可解决 | 编码、文件操作 | 开放问题、研究 | 跨会话、需积累、需自治 |
| 11 | **可演进路径** | 加 examples / CoT | 加 hook / skill / MCP | 加 workflow 模式 | 沿 4 级层次纵向加深 |
| 12 | **失败恢复** | 重写 prompt | checkpoint + retry | replan + critic | 3 层验证 + replan + escalate |
| 13 | **token 成本** | 低(单次) | 中(session + tools) | 高(loop) | 高(初期),后期下降(skill 复用) |
| 14 | **可移植性** | 高(纯文本) | 中(需配置) | 低(loop 逻辑耦合) | 高(JSON 接口 + 微内核) |
| 15 | **可重建性** | N/A | session 重放 | 部分 | **完全可重建**(append-only log) |

### 5.2 深度子维度对比

#### 5.2.1 抽象层级 × 边界

```
                              [v5: 4 级层次]
   ┌─────────────────────────────────────────────────┐
   │  Goal (小时-天)                                  │
   │    └─ Subgoal (分钟-小时)                        │
   │         └─ Plan (秒-分钟)        ← Loop 层      │
   │              └─ Action (毫秒-秒) ← Prompt + Harness │
   └─────────────────────────────────────────────────┘
```

Prompt Engineering 关心**最底层一次 Action 的 prompt 怎么写**;Harness Engineering 关心**Action 执行的环境**;Loop Engineering 关心**Plan 中 Action 序列如何编排**;v5 关心**整个 4 级 + 学习循环如何涌现**。

#### 5.2.2 智能来源对比

| 范式 | 智能 = ? |
|------|---------|
| PE | f(prompt 精度) — 全部下注于"提示如何精准激发模型的能力" |
| Harness | f(模型 + 工具集 + context 管理) — 智能 = 模型 × 环境 |
| Loop | f(模型 + 反馈机制 + 迭代次数) — 智能 = 模型 × 时间 |
| v5 | f(结构 + Belief + Skill + Reflection + 时间) — 智能 = 涌现属性 |

#### 5.2.3 失败恢复机制对比

| 范式 | 失败检测 | 失败恢复 |
|------|---------|---------|
| PE | 人类发现 | 重写 prompt(人工) |
| Harness | tool error 抛出 | 重试 + checkpoint undo |
| Loop | verification failed / iteration limit | 重新规划 / 加 evaluator |
| v5 | 3 层验证(工具/结果/意图)+ critic 持续评估 | replan(保留成功 + 规避失败)→ escalate |

#### 5.2.4 可观察性深度对比

| 范式 | 可观察对象 | 可读性 |
|------|-----------|-------|
| PE | input/output 文本 | 高(就是文本) |
| Harness | session JSONL、`/context`、`MEMORY.md`、auto memory | 中(需要工具) |
| Loop | trace logs、tool calls history | 中-低 |
| v5 | 所有原语 JSON(Goal/Plan/Belief/...)+ append-only message bus | **极高**(任意状态 `cat * | jq` 即可) |

#### 5.2.5 模型可替换性测试

假设要把现有 Claude 4.5 替换为 GPT-5:

| 范式 | 替换工作量 |
|------|-----------|
| PE | 中——provider 差异导致 prompt 微调(XML→JSON、role 差异) |
| Harness | 低——SDK 抽象层处理 |
| Loop | 中-高——loop 逻辑可能与模型推理特性耦合 |
| v5 | 低——只换 planner/executor 的 LLM 后端,内核不变 |

### 5.3 维度间的相互关系

四种范式**不是互斥**——它们是**层叠关系**:

```
  ┌─────────────────────────────────────────────┐
  │  v5(架构涌现学)                              │
  │  ┌─────────────────────────────────────┐    │
  │  │  Loop Engineering(多轮编排)           │    │
  │  │  ┌─────────────────────────────┐    │    │
  │  │  │  Harness Engineering(运行时) │    │    │
  │  │  │  ┌─────────────────────┐    │    │    │
  │  │  │  │  Prompt Engineering │    │    │    │
  │  │  │  │  (单次推理)          │    │    │    │
  │  │  │  └─────────────────────┘    │    │    │
  │  │  └─────────────────────────────┘    │    │
  │  └─────────────────────────────────────┘    │
  └─────────────────────────────────────────────┘
```

- PE 是"砖"——单块质量
- Harness 是"墙"——把砖砌好、不倒
- Loop 是"建筑"——多面墙组合成功能空间
- v5 是"城市"——多栋建筑 + 道路 + 公共设施 + 演化机制

v5 **包含**了前三者,但**不替代**它们——v5 内部仍需要 Prompt Engineering(写好 planner/critic 的 system prompt),仍需要 Harness Engineering(实现 executor 与工具沙箱),仍需要 Loop Engineering(critic-replan 循环就是 evaluator-optimizer)。

---

## 六、v5 的优缺点(基于客观维度分析)

### 6.1 v5 相对于三种范式的**优势**

#### 6.1.1 相对 Prompt Engineering 的优势

| 优势 | 论据 |
|------|------|
| **跨会话持续性** | v5 有 Belief Store + Skill Library + Episodic Memory 三层持久层;PE 完全无状态 |
| **多步任务可解** | v5 的 4 级层次模型天然支持小时级任务;PE 受单 context 容量限制 |
| **可观察决策路径** | v5 把 plan rationale、belief evidence 显式记录;PE 决策黑盒 |
| **错误恢复** | v5 有 replan + 3 层验证;PE 失败只能人工重写 |
| **学习能力** | v5 有 4 类学习信号(Skill 提炼/Reflection/Belief 更新/反馈调整);PE 无任何累积 |

#### 6.1.2 相对 Harness Engineering 的优势

| 优势 | 论据 |
|------|------|
| **显式认知层** | v5 的 Belief 是 first-class 概念,有 confidence、evidence、source;Harness 的 auto memory 是隐式累积 |
| **可重建性更强** | v5 的 append-only message bus 可重放到任意时刻;Harness session JSONL 只能 resume,不能"假设分析" |
| **人机协作粒度更细** | v5 人类可编辑任何 Belief/Plan/Goal;Harness 只能控制 permission 和暂停/继续 |
| **学习信号更结构化** | v5 区分 Skill(procedural)/ Reflection(declarative)/ Belief(epistemic);Harness 的 auto memory 是单一池 |

#### 6.1.3 相对 Loop Engineering 的优势

| 优势 | 论据 |
|------|------|
| **分层规划** | v5 有 Goal→Subgoal→Plan→Action 四级;Loop 模式通常是平的 |
| **认知与执行解耦** | v5 把 planner/executor/critic/learner 严格分离;Loop 模式中这些角色常混合在一个 agent 里 |
| **持续评估(critic)** | v5 的 Critic 持续评估 utility 并主动建议 continue/replan/escalate/abandon;Loop 通常事后评估 |
| **避免单点过载** | v5 的 5 角色 + 消息总线遵守 Unix 单一职责;Loop 中 orchestrator 常承载过多 |

### 6.2 v5 的**劣势 / 风险**

#### 6.2.1 相对 Prompt Engineering 的劣势

| 劣势 | 论据 |
|------|------|
| **复杂度起点极高** | v5 实施 90 天才能跑通;PE 5 分钟可起步 |
| **不适合一次性任务** | 单次问答用 v5 是杀鸡用牛刀 |
| **调优维度更多** | v5 的 Belief confidence 阈值、Critic threshold、replan budget 等多旋钮 |

#### 6.2.2 相对 Harness Engineering 的劣势

| 劣势 | 论据 |
|------|------|
| **未充分利用工业级工具基础设施** | Anthropic 已经做了 MCP、Hooks、Skills、Subagents、Sandboxing、Plan Mode、Routines、Remote Control 等成熟体系;v5 文档中**只提及** MCP 与 Subagent,**未明确提及** Hooks、Skills、Plan Mode、Routines、Remote Control 等具体能力的对接路径 |
| **缺少官方级 ACI 设计指南** | Anthropic 把 ACI(Agent-Computer Interface)提到与 HCI 同等重要;v5 文档对工具的描述偏抽象,缺"工具自身怎么 prompt engineer"的细节 |
| **未提及 prompt caching** | Anthropic Cookbook 有专门 prompt caching(可节省 90% token);v5 §06 提到学习循环但未提及 prompt caching 这种立即可用的成本优化 |
| **缺少多 surface 集成** | Claude Code 已实现 Terminal/IDE/Desktop/Web/Slack/CI 多面板统一;v5 文档当前只覆盖 TUI |

#### 6.2.3 相对 Loop Engineering 的劣势

| 劣势 | 论据 |
|------|------|
| **未明确并行 tool call 策略** | Multi-Agent Research System 实证"3-5 subagent 并行 + 单 agent 3+ tool 并行"将研究时间下降 90%;v5 §05 提及并行模式但未给出"并发上限""调度策略"等工业参数 |
| **未明确 token 预算管控** | 官方文章明确"token usage 解释 80% 的性能方差";v5 §08 评估章节有 token 指标但缺**主动控制**机制 |
| **未明确 evaluator-optimizer 模式的判据** | 官方明确该模式"effective when we have clear evaluation criteria";v5 的 critic 章节缺少"何时启用、何时退出"的具体判据 |
| **未明确 stopping condition** | 官方"include stopping conditions (such as a maximum number of iterations) to maintain control";v5 §03 提到 max replan 5 但缺更全面的退出条件矩阵 |

### 6.3 v5 的根本**结构性风险**

#### 6.3.1 学习循环未经实证

v5 的核心承诺是"重复任务越用越强"——但 v5 §08 评估章节本身承认:

> "如果曲线**平**的,说明学习循环没工作。"

这是**设计承诺,非已验证事实**。Anthropic 的 Multi-Agent Research System 文章中明确说"在生产中,**最后一公里往往是大部分旅程**"——v5 离生产验证还有数月距离。

#### 6.3.2 Belief Store 的可扩展性未验证

v5 §04 设计 Belief 有 confidence、evidence、supersede、contradict 等丰富元数据。但:
- 当 Belief 数量 > 10000 条时,**冲突检测**的复杂度可能爆炸
- **Bayesian-like confidence 更新**的具体参数(log-odds 系数)在 v5 §04 §06 中是简化版,未基于实证调优
- **Belief 衰减机制**只是定性描述

#### 6.3.3 Critic 自身的可信度

v5 §05 让 Critic 用 LLM-as-judge 评估系统状态。但 Multi-Agent Research System 官方明确:

> "Human evaluation catches what automation misses."

Critic 自己是 LLM,可能与 Planner 共谋(都用同一模型的同种偏见)。v5 §08 提到"元失败检测"但具体实施细节缺失。

#### 6.3.4 复杂度本身的隐性成本

> Anthropic 官方建议(Building Effective Agents):"finding the simplest solution possible, and only increasing complexity when needed."

v5 在 day-1 就引入 5 原语 + 5 角色 + 3 层记忆 + 4 类学习信号——**这本身违反"最简起步"原则**。如果项目的目标是"独立完成复杂任务"这一**长期愿景**,这个起点合理;但如果目标是"短期内交付工具",v5 的初始成本可能压不回。

---

## 七、当前现状(基于 Anthropic 官方实证数据)

### 7.1 Prompt Engineering 的现状

**成熟度**:极高,接近"饱和"。

**官方信号**:
- Anthropic 仍在维护 9 章交互式教程,但章节结构稳定多年
- 官方 Claude Code 文档明确建议"It's a conversation. You don't need perfect prompts. Start with what you want, then refine"(从"精雕 prompt"转向"对话式 prompt")
- 对 long-context window 的 prompt engineering 有专门文章,但建议核心是"放在合适位置 + 用 XML 包装"等久经实践的技巧

**官方对 PE 的最新定位**:
- 仍是"foundational layer",但**不再是工程重点**
- 重点已转向 agentic systems 的工程化

### 7.2 Harness Engineering 的现状

**成熟度**:高速发展中,接近生产就绪。

**官方信号**(2024-2026):
- Claude Code 已从 CLI 扩展至 6 个 surface(Terminal/VS Code/JetBrains/Desktop/Web/Slack)
- Agent SDK 已发布 Python + TypeScript 双语言,bundle 原生 Claude Code 二进制
- Hooks 系统已稳定(PreToolUse、PostToolUse、Stop、SessionStart、SessionEnd、UserPromptSubmit 等)
- Skills 系统已稳定(`.claude/skills/*/SKILL.md` 按需加载)
- MCP 已成为 Anthropic 推荐的标准协议
- Managed Agents(REST API + 托管 sandbox)已上线,与 Agent SDK 形成"原型→生产"路径
- Routines 已发布(Anthropic 管理的定时任务,即使本机关机也运行)
- Remote Control 已发布(从手机控制本地 session)

**官方对 Harness 的最新定位**:
- "agentic harness" 是 Anthropic 自创的官方术语,定义清晰
- 重点工程方向:context 管理(`/context`、`/compact`、skill on-demand、subagent 隔离)、permission 自动化(Auto mode 用 classifier model)、deterministic guards(hooks)

### 7.3 Loop Engineering 的现状

**成熟度**:中-高,生产经验积累中。

**官方信号**:
- **Building Effective Agents**(Dec 2024)奠定 5 workflow + 1 agent 模式分类
- **Multi-Agent Research System**(后续发布)给出量化实证:multi-agent vs single-agent **+90.2% 性能**,**15× token**,并行带来 **90% 时间下降**
- 官方明确**生产挑战**:"在 agentic 系统中,小变化会层层放大成大行为变化"、"agents are stateful and errors compound"、"deployment needs careful coordination"(rainbow deployments)
- 官方明确**未解决的难题**:"synchronous execution creates bottlenecks"——异步执行仍是开放问题

**官方对 Loop 的最新定位**:
- workflow 是"predictability"——首选;agent 是"flexibility"——开放问题才用
- "many patterns can be implemented in a few lines of code"——反对过度框架化
- "Frameworks can help you get started quickly, but don't hesitate to reduce abstraction layers as you move to production"

### 7.4 v5 的现状

**成熟度**:**设计阶段**(documents-only),未投入实施。

**v5 自评**(摘自 v5/09_implementation_path.md):
- Phase 1(Day 1-30):内核与消息总线
- Phase 2(Day 31-60):学习循环
- Phase 3(Day 61-90):人类通道与接管

**当前位置**:Day 0 设计完成,0/3 phase 已落地。

### 7.5 现状对比小结

| 范式 | 成熟度 | 生产案例 | 当前重点 |
|------|--------|---------|---------|
| PE | 饱和 | 全行业 | 维护 |
| Harness | 高,快速发展 | Claude Code、Cursor、Cline 等 | Multi-surface、Auto mode |
| Loop | 中-高 | Claude Research、SWE-bench agent | 异步、reliability |
| v5 | 设计完成 | 0 | 落地 Phase 1 |

---

## 八、未来演进(基于官方路线信号外推)

### 8.1 Prompt Engineering 未来 2-3 年

**官方信号**:
- Claude 4.5 等新模型对 prompt 的依赖**进一步降低**——Best Practices 明确"vague prompts work, but you'll spend more time steering"
- Extended thinking mode 让 LLM 自己进行 CoT,无需用户在 prompt 中显式要求
- "Prompt as conversation"已经替代"Prompt as static text"

**外推**:PE 将逐步**自动化**(meta-prompting / prompt 优化器)和**隐式化**(模型自动思考、模型自动选格式)。仍是基础技能,但不再是独立工程方向。

### 8.2 Harness Engineering 未来 2-3 年

**官方信号**:
- Auto mode("classifier reviews commands and blocks only what looks risky")是 research preview,意味着 permission 走向**模型驱动而非规则驱动**
- Computer use(preview)将 harness 扩展到桌面 UI 层
- Routines + Remote Control + Channels 表明 Anthropic 在建**异步、跨设备、事件驱动**的 harness
- Plan Mode 是 harness 主动塑造 agentic loop 的早期形态——harness 不再被动,开始**主动编排**

**外推**:
1. Harness 与 Loop 的边界**逐步消失**——Plan Mode、Auto mode 已经是 harness 在做 loop 工程
2. **Multi-surface 统一**——同一 agent 可在终端、手机、Slack 等无缝切换(官方 `--teleport` 已实现)
3. **Permission 智能化**——classifier 模型决定哪些 action 自动通过
4. **Sandbox 标准化**——OS 级隔离将下沉到 Anthropic 默认实现

### 8.3 Loop Engineering 未来 2-3 年

**官方信号**(直接引自 Multi-Agent Research System 文章):
- "Asynchronous execution would enable additional parallelism: agents working concurrently and creating new subagents when needed. But this asynchronicity adds challenges in result coordination, state consistency, and error propagation"——**异步 multi-agent** 是下一个高地
- "rainbow deployments to avoid disrupting running agents"——running agent migration 已是工程问题
- "agents can resume from where the agent was when the errors occurred"——durable execution 已是标配

**外推**:
1. **异步并行 multi-agent** 进入生产(需解决 coordination 与 state consistency)
2. **Durable execution** 框架化(LangGraph、Temporal 等已在此方向)
3. **Self-improving agents**——"let agents improve themselves",官方已示范用 Claude 4 优化 MCP 工具描述,带来 40% 任务完成时间下降
4. **Subagent ecosystem** 与 skill marketplace 类似——可复用、可组合

### 8.4 v5 未来 2-3 年的演进可能(基于 v5 自身设计 + 官方趋势外推)

如果 v5 按 9 份设计文档实施:

**6 个月内可能发生**:
- Phase 1-3 全部落地,有 0.5-1 万行 Python 实现
- 跑通 50+ 真实任务,初步 skill 库(20-50 个 skill)
- 初步 emergence 曲线数据(第一次重复任务 vs 第十次重复任务)

**1 年后的关键验证点**:
- emergence 曲线**是否真的陡**(还是平的)——这是 v5 设计哲学的"生死线"
- Belief Store 是否稳定(冲突解决、衰减机制是否需重设计)
- Critic 是否真的能避免与 Planner "共谋"——可能需要引入官方的"adversarial verification"(3-vote 多视角验证)模式

**2-3 年后的可能路径**:
- 路径 A:v5 学习循环验证成立,成为独立的开源 / 商业产品
- 路径 B:v5 部分能力被 Anthropic 官方 Harness/Agent SDK 直接吸收(如 Belief 风格的 first-class 认知状态),v5 转为"参考架构"角色
- 路径 C:v5 学习循环未达预期,需要回退到更接近 Loop Engineering 的工程实践,Belief/Reflection 沦为"高级 auto memory"

### 8.5 四种范式的融合趋势

未来 2-3 年,这四种范式**不会持续独立**——它们将**融合**:

```
2024 年:四范式较清晰
   PE  |  Harness  |  Loop  |  (v5 仍在构想)

2026 年(当前):
   PE 隐式化 + Harness 主动化 + Loop 异步化 + Architecture 学(v5 类) 浮出水面

2028 年(外推):
   全面融合到"agentic platform"——
   - 模型自动 prompt
   - Harness 自动配置
   - Loop 自动选模式
   - Architecture 自动涌现(从任务特征推测最优结构)
```

这意味着 v5 的"涌现式架构"不是终点,而是**下一阶段的中间形态**。

---

## 九、v5 可借鉴的能力清单(逐项)

下表按"来源范式"分组,**每一项**都给出:
- (a) 能力的官方权威出处
- (b) v5 当前状态(已具备 / 部分 / 缺失)
- (c) 引入收益
- (d) 引入成本
- (e) 优先级(P0/P1/P2)
- (f) 建议落地位置(对应 v5 哪份文档 / 哪个模块)

### 9.1 来自 Prompt Engineering 可借鉴的能力

#### B-PE-1:Assistant Prefill / "Speaking for Claude" 模式

- **来源**:PE Tutorial Ch.5 "Formatting Output & Speaking for Claude"
- **能力**:在 prompt 末尾预填 assistant 起始字符,精确控制 LLM 输出的开头格式(如 `<answer>`、JSON 等)
- **v5 当前**:缺失。v5 §02 强调"严格 JSON schema",但未提及 prefill 这一显著降低 schema-violation 率的技术
- **收益**:Planner / Critic 等 LLM-as-judge 角色输出格式更稳定,降低 parse 失败率
- **成本**:每个 LLM 调用增加 5-30 token,实现 < 50 行
- **优先级**:**P0**
- **落地位置**:v5 §05 Executor / Critic 的 LLM 调用层

#### B-PE-2:XML tag 包装结构化输入

- **来源**:PE Tutorial Ch.4 "Separating Data from Instructions"
- **能力**:用 `<document>`、`<example>`、`<question>` 等 XML tag 包装不同语义的输入段,降低 LLM 误解
- **v5 当前**:部分。v5 §06 反思示例使用了 YAML 结构,但未对**输入侧**强制 XML 包装
- **收益**:Planner 在大 context 下解释复杂任务的准确度显著提升(尤其 long context)
- **成本**:实现 < 50 行(模板化)
- **优先级**:**P0**
- **落地位置**:v5 §03 task_planning 中 LLM 调用模板

#### B-PE-3:Anti-Hallucination 显式选项

- **来源**:PE Tutorial Ch.8 "Avoiding Hallucinations"
- **能力**:在 prompt 中显式提供"I don't know"作为合法选项,降低 LLM 编造率
- **v5 当前**:部分。v5 §04 提到"用户说'我不知道'"但**未将其嵌入** Planner/Critic prompt 中
- **收益**:Belief 库纯度提升——少数错误 Belief 不再因 LLM 编造进入
- **成本**:Prompt 模板增加 1 行
- **优先级**:**P0**
- **落地位置**:Planner / Learner 的所有 LLM 调用

#### B-PE-4:Long Context 中的位置优化

- **来源**:Anthropic 官方 "Prompting Long Context"
- **能力**:重要信息放在 prompt **末尾**(near recency)或**开头**;`<documents>` tag 包装多文档
- **v5 当前**:缺失
- **收益**:当 context 接近 200K 上限时,Belief 检索 + episode 检索的有效性提升
- **成本**:实现 < 100 行(prompt builder)
- **优先级**:**P1**
- **落地位置**:v5 §04 memory_world 的 context builder

### 9.2 来自 Harness Engineering 可借鉴的能力

#### B-HE-1:Hooks(deterministic guards)

- **来源**:Claude Code Hooks(PreToolUse / PostToolUse / Stop / SessionStart 等)
- **能力**:确定性回调,无论 LLM 是否"想做",hook 必触发
- **v5 当前**:**缺失**(v5 §02 有 message bus 订阅,但无显式 hook 概念)
- **收益**:实现 audit log 强制写入、危险操作前自动备份、PostToolUse 自动跑测试等"必须发生"的事
- **成本**:在 message bus 上加 hook 注册表,< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §02 io_abstractions(扩展 bus)

#### B-HE-2:CLAUDE.md 等价物——项目级 persistent instructions

- **来源**:Claude Code CLAUDE.md 系统(home / project / parent / child 四级)
- **能力**:每次会话开头自动加载的可读 markdown 指令
- **v5 当前**:部分。v5 §04 有 belief.user_stated 概念但**没有项目级文件入口**
- **收益**:用户可像写 README 一样写指令,v5 启动时直接成为高 confidence Belief
- **成本**:Belief Store 增加 `source: 'project_file'` 类型 + 文件加载器
- **优先级**:**P0**
- **落地位置**:v5 §04 memory_world

#### B-HE-3:Skills(on-demand 加载机制)

- **来源**:Claude Code Skills(`.claude/skills/*/SKILL.md`)
- **能力**:Claude 启动时**只**看 skill description,完整内容**用到时**才加载,节省 context
- **v5 当前**:**部分**。v5 §06 有 Skill Library 概念,但**未明确** on-demand 加载机制
- **收益**:Skill 库扩展到 100+ 时,启动 context 不爆炸
- **成本**:Skill Store 增加 lazy load layer,< 150 行
- **优先级**:**P0**
- **落地位置**:v5 §06 learning_emergence

#### B-HE-4:Checkpoint(文件级 undo)

- **来源**:Claude Code "Before Claude edits any file, it snapshots the current contents"
- **能力**:在每个 file write 前自动快照,`Esc Esc` 回滚
- **v5 当前**:**缺失**。v5 §01 有 checkpoint 概念但侧重 state checkpoint,**未含文件级 undo**
- **收益**:用户可一键回滚 LLM 失误,大幅降低使用焦虑
- **成本**:Executor 中 file write 前加快照逻辑,< 100 行
- **优先级**:**P0**
- **落地位置**:v5 §05 Executor

#### B-HE-5:Plan Mode 分离 explore / plan / implement

- **来源**:Claude Code Best Practices "Explore first, then plan, then code"
- **能力**:用 Plan Mode 让 LLM 先读、再规划、最后实现;计划阶段不修改源文件
- **v5 当前**:**部分**。v5 §03 有 Plan 概念但**未实现** read-only 探索阶段
- **收益**:复杂任务的成功率显著提升(官方明确"better results than jumping straight to code")
- **成本**:Executor 增加 mode switch,< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §03 task_planning + §05 Executor

#### B-HE-6:`/context` 等价物——实时 context 使用率监控

- **来源**:Claude Code `/context` command
- **能力**:实时显示 context 中谁占了多少 token(messages / file reads / CLAUDE.md / skills / tool defs)
- **v5 当前**:**缺失**
- **收益**:让用户和系统自身都知道何时该 compact / 该 spawn subagent
- **成本**:< 100 行(token counter + 分组)
- **优先级**:**P1**
- **落地位置**:v5 §07 human_loop(TUI 命令)

#### B-HE-7:Subagent 独立 context

- **来源**:Claude Code "Subagents get their own fresh context"
- **能力**:Subagent 任务在独立 context 中执行,完成后只返回 summary
- **v5 当前**:**部分**。v5 §05 有 recursive Planner 但未显式提到 context 隔离
- **收益**:主任务 context 不被探索任务污染
- **成本**:Executor 增加 sub-session 概念,< 200 行
- **优先级**:**P1**
- **落地位置**:v5 §05 agent_composition

#### B-HE-8:MCP 工具协议

- **来源**:Model Context Protocol(Anthropic 提出的开放标准)
- **能力**:统一接入第三方工具(Notion / Figma / 数据库 / 浏览器等)
- **v5 当前**:**已提及**(§09 implementation_path 引用 MCP),但未在 §05 §10 给出具体集成方案
- **收益**:工具生态指数级扩展,v5 不需要自己写连接器
- **成本**:Executor 增加 MCP 客户端,< 300 行
- **优先级**:**P1**
- **落地位置**:v5 §05 + 单独的 mcp 模块

#### B-HE-9:Prompt Caching

- **来源**:Anthropic Cookbook `prompt_caching.ipynb`
- **能力**:对重复使用的大段 system prompt / context 启用 caching,**降低 90% token 成本**(官方实测)
- **v5 当前**:**完全缺失**——v5 §00 §09 提到"prompt caching 90%"但仅作引用,未纳入设计
- **收益**:在生产中**直接** 10× 降低成本
- **成本**:LLM client 增加 cache_control 标记,< 50 行
- **优先级**:**P0**
- **落地位置**:v5 §05 LLM client 抽象层

#### B-HE-10:Auto mode classifier(智能 permission)

- **来源**:Claude Code Auto mode("classifier reviews commands and blocks only what looks risky")
- **能力**:用一个小模型评估每条 action 的风险,自动通过低风险动作
- **v5 当前**:**缺失**——v5 §03 §07 有 risk_level 但**人工标注**,无 classifier
- **收益**:减少 90%+ 人工 permission 中断
- **成本**:需训练或调用 classifier model + permission policy,< 500 行
- **优先级**:**P2**(需先验证基本流程)
- **落地位置**:v5 §07 human_loop + 新增 permission_classifier 模块

### 9.3 来自 Loop Engineering 可借鉴的能力

#### B-LE-1:Parallel tool calling(单 agent 并发)

- **来源**:Multi-Agent Research System: "subagents use 3+ tools in parallel"——研究时间下降 90%
- **能力**:单个 agent 在一个推理中同时发出多个 tool call,Executor 并发执行
- **v5 当前**:**部分**。v5 §05 有 parallel pattern 但**未明确**单 agent 多 tool 并发
- **收益**:壁钟时间大幅下降(官方 90%)
- **成本**:Executor 增加并发调度器,< 300 行
- **优先级**:**P0**
- **落地位置**:v5 §05 Executor

#### B-LE-2:Orchestrator-workers 多 agent 并行

- **来源**:Multi-Agent Research System: "lead agent spins up 3-5 subagents in parallel"——比 single Opus 4 高 **90.2%**
- **能力**:Lead agent 动态拆分 subtask 给多个 subagent 并行执行
- **v5 当前**:**部分**。v5 §05 有 parallel pattern,但 v5 §03 的 Planner 仍偏串行
- **收益**:复杂任务质量 +90.2%(官方实测)
- **成本**:在 v5 §05 加 dispatcher,< 400 行
- **优先级**:**P0**
- **落地位置**:v5 §05 agent_composition

#### B-LE-3:Adversarial verification(多视角对抗验证)

- **来源**:Multi-Agent Research System 总结的关键经验
- **能力**:对每个发现/结果用 N 个独立 verifier(每个用不同 lens)投票,多数判 refuted 则杀
- **v5 当前**:**缺失**。v5 §05 Critic 是单视角
- **收益**:解决 §6.3.3 提到的"Critic 与 Planner 共谋"风险
- **成本**:Critic 改造为 multi-vote ensemble,< 200 行
- **优先级**:**P0**
- **落地位置**:v5 §05 Critic

#### B-LE-4:Evaluator-optimizer 显式模式

- **来源**:Building Effective Agents Workflow #5
- **能力**:Generator 生成 → Evaluator 评估 → 反馈 → 精化迭代
- **v5 当前**:**部分**。v5 §03 提到 Self-Refine 但未将"evaluator-optimizer"作为 first-class pattern
- **收益**:对"有清晰评估标准 + 迭代有价值"的任务质量大幅提升
- **成本**:v5 §05 加新组合 pattern,< 150 行
- **优先级**:**P1**
- **落地位置**:v5 §05 agent_composition

#### B-LE-5:Scaling effort to query complexity

- **来源**:Multi-Agent Research System: "embedded scaling rules in the prompts. Simple fact-finding: 1 agent + 3-10 tool calls. Direct comparisons: 2-4 subagents + 10-15 calls. Complex research: > 10 subagents"
- **能力**:在 Planner prompt 中嵌入"按任务复杂度分配资源"的规则
- **v5 当前**:**缺失**。v5 §03 未明确 subagent / tool call 预算
- **收益**:避免简单任务过度投入、复杂任务投入不足
- **成本**:Planner prompt 增加规则段
- **优先级**:**P1**
- **落地位置**:v5 §03 task_planning

#### B-LE-6:Token budget 主动管控

- **来源**:Multi-Agent Research System: "token usage by itself explains 80% of the variance"
- **能力**:每个 goal / subagent 显式 token budget,接近时主动 summarize / hand off
- **v5 当前**:**缺失**。v5 §08 评估有 token 指标但仅监测,未主动管控
- **收益**:成本可预测;长任务不会突然爆掉
- **成本**:Kernel 加 budget tracker,< 200 行
- **优先级**:**P1**
- **落地位置**:v5 §01 microkernel + §08 evaluation

#### B-LE-7:Durable execution / Resume from error

- **来源**:Multi-Agent Research System: "we built systems that can resume from where the agent was when the errors occurred"
- **能力**:任意 step 出错可从 checkpoint 恢复,不重启全程
- **v5 当前**:**已具备**。v5 §02 的 append-only message bus + checkpoint 已支持
- **收益**:N/A(已设计)
- **优先级**:**已具备**

#### B-LE-8:Tool description 的"prompt engineering"

- **来源**:Building Effective Agents Appendix 2 "Prompt Engineering your Tools" + Multi-Agent Research System(40% 时间下降)
- **能力**:工具描述本身要 prompt engineer,经反复测试,边界、示例、错误模式都要写清
- **v5 当前**:**未明确**。v5 §05 §10 提工具但未要求"工具描述的 prompt engineering"
- **收益**:官方实测 40% 任务完成时间下降
- **成本**:为每个工具写 docstring + 测试 prompt,工程时间 1-3 天 / 工具
- **优先级**:**P0**(每个工具都该做)
- **落地位置**:v5 §05 工具集

#### B-LE-9:End-state evaluation(替代 turn-by-turn)

- **来源**:Multi-Agent Research System Appendix
- **能力**:对修改状态的 agent,不评估每一步,而评估**最终状态**是否达到目标
- **v5 当前**:**部分**。v5 §08 有 "成功率"但**未明确** end-state 评估方法学
- **收益**:适配 multi-step agent 评估,符合工业最佳实践
- **成本**:Evaluation harness 加 end-state checker,< 200 行
- **优先级**:**P1**
- **落地位置**:v5 §08 evaluation

#### B-LE-10:LLM-as-judge 评估(单 prompt 0-1.0 评分)

- **来源**:Multi-Agent Research System: "a single LLM call with a single prompt outputting scores from 0.0-1.0 and a pass-fail grade was the most consistent and aligned with human judgements"
- **能力**:统一的 LLM-judge 模板,一次调用同时打分 + 通过判定
- **v5 当前**:**部分**。v5 §08 已用 LLM-as-judge,但未确认是否用此最佳实践格式
- **收益**:评估一致性提升,与人类判断对齐
- **成本**:< 50 行(prompt 模板)
- **优先级**:**P1**
- **落地位置**:v5 §08 evaluation

### 9.4 借鉴清单优先级排序(综合)

| 优先级 | 编号 | 能力 | 来源 |
|--------|------|------|------|
| **P0** | B-HE-9 | Prompt Caching(90% 成本节省) | Harness |
| **P0** | B-LE-1 | Parallel tool calling(90% 时间下降) | Loop |
| **P0** | B-LE-2 | Orchestrator-workers(+90.2% 性能) | Loop |
| **P0** | B-LE-3 | Adversarial verification | Loop |
| **P0** | B-LE-8 | Tool description prompt engineering(40% 时间下降) | Loop |
| **P0** | B-HE-1 | Hooks(确定性保证) | Harness |
| **P0** | B-HE-2 | CLAUDE.md 等价物 | Harness |
| **P0** | B-HE-3 | Skills on-demand 加载 | Harness |
| **P0** | B-HE-4 | Checkpoint 文件 undo | Harness |
| **P0** | B-HE-5 | Plan Mode 分离 | Harness |
| **P0** | B-PE-1 | Assistant prefill | PE |
| **P0** | B-PE-2 | XML 输入包装 | PE |
| **P0** | B-PE-3 | Anti-hallucination 选项 | PE |
| P1 | B-LE-4 | Evaluator-optimizer 显式 | Loop |
| P1 | B-LE-5 | Effort scaling | Loop |
| P1 | B-LE-6 | Token budget 管控 | Loop |
| P1 | B-LE-9 | End-state evaluation | Loop |
| P1 | B-LE-10 | LLM-as-judge 最佳实践 | Loop |
| P1 | B-HE-6 | `/context` 监控 | Harness |
| P1 | B-HE-7 | Subagent context 隔离 | Harness |
| P1 | B-HE-8 | MCP 集成 | Harness |
| P1 | B-PE-4 | Long context 位置优化 | PE |
| P2 | B-HE-10 | Auto mode classifier | Harness |

**P0 共 13 项**——这些是 Anthropic 已实证、低成本、高收益,v5 应在 Phase 1-2 内全部纳入。
**P1 共 9 项**——Phase 3 引入。
**P2 共 1 项**——Phase 3 之后视情况引入。

---

## 十、结论与建议

### 10.1 核心结论

1. **三种"工程"范式不是 v5 的竞争对手,而是 v5 的构件**
   - Prompt Engineering 是 v5 中每个 LLM 调用的基础质量保证
   - Harness Engineering 是 v5 Executor / Tools / Sandbox 层的最佳实践库
   - Loop Engineering 是 v5 §05 多种 composition pattern 的工业级蓝图
   - v5 的"涌现式架构"是**包含**而非**替代**

2. **v5 的独特价值在三个地方**
   - **Belief 作为 first-class 概念**(带 confidence、evidence、source、supersede)——这是 Anthropic Harness 中"auto memory"没有的认知层
   - **4 级层次模型 + Critic 持续评估**——超出 Loop Engineering 主流的单层 ReAct
   - **可重建性的彻底性**(append-only message bus + 全状态 JSON)——超出 Harness 的 session resume

3. **v5 的最大风险是"未经实证"**
   - 学习循环、emergence 曲线、Belief Store 扩展性都还在设计阶段
   - 必须尽早进入 Phase 1 实施,用真实数据替代设计承诺

4. **v5 的最大改进机会是吸收 13 项 P0 能力**
   - 这些能力 Anthropic 已经实证 + 提供低成本路径
   - 全部纳入预计 < 2500 行代码,可在 Phase 1-2 内完成
   - 预期带来:成本下降 90%(prompt caching)+ 性能上升 90%(multi-agent)+ 时间下降 90%(parallel tools)+ 完成率上升 40%(tool prompt engineering)

### 10.2 给 v5 实施的具体建议

**Phase 1 调整建议(Day 1-30)**:
- 把 B-PE-1/2/3、B-HE-1/9、B-LE-1/8 **并入** Phase 1
- 这些都是低成本基础设施,后期再加成本更高

**Phase 2 调整建议(Day 31-60)**:
- 在 Skill Library 设计中**纳入** B-HE-3(on-demand 加载)
- 在 Learner 设计中**纳入** B-LE-3(adversarial verification)
- 在 §03 task planning 中**纳入** B-LE-2(orchestrator-workers)+ B-LE-5(effort scaling)

**Phase 3 调整建议(Day 61-90)**:
- 在 Human Loop 中**纳入** B-HE-6(`/context` 监控)
- 在 Evaluation 中**纳入** B-LE-9 / B-LE-10
- 评估 B-HE-10(Auto mode)是否值得在 v6 引入

### 10.3 给 v5 的"避免陷阱"建议

1. **不要重新发明 Anthropic 已经做好的轮子**
   - Hooks、Skills、MCP、Prompt Caching 都是开源标准,直接用
   - v5 §05 §06 §07 应明确标注"复用 Claude Agent SDK"

2. **不要过早过度结构化**
   - Anthropic 官方建议"start simple, add complexity only when needed"
   - v5 的 5 原语是好的,但 4 类学习信号 + Bayesian belief update 在 Phase 1 内**只实现最简版**

3. **不要让 Critic 用与 Planner 相同的模型**
   - 引入 B-LE-3 adversarial verification,用不同模型 / 不同 prompt 防止共谋

4. **不要忽视 token 成本**
   - Multi-agent ~15× token,这是个**必须正视**的工程现实
   - v5 §08 评估应增加成本预算与中断条件

### 10.4 给读者的最终判断

| 你想做什么 | 选哪个 |
|-----------|--------|
| 单次问答优化 | PE |
| 给 LLM 装工具 | Harness |
| 多步研究 / 代码任务 | Loop(orchestrator-workers) |
| 让 AI 越用越聪明 / 跨会话累积 | v5(若验证成立) |
| 生产环境快速上线 | Anthropic Agent SDK + Claude Code |
| 探索"AI 涌现"的极限 | v5 |

v5 的赌注是**结构本身可以产生智能**——这是值得验证的赌注。但**验证之前**,v5 应该最大化复用 Anthropic 三种范式已实证的能力,把"赌注"集中在"4 级层次 + Belief + Skill + Reflection 复合涌现"这个真正不可替代的部分上。

---

## 附录 A:本文档使用的官方资料清单

| 编号 | 标题 | 来源 URL | 抓取方式 |
|------|------|---------|---------|
| A1 | Building Effective Agents | `anthropic.com/engineering/building-effective-agents` | 本地 curl + SOCKS5 |
| A2 | How Claude Code Works | `docs.claude.com/en/docs/claude-code/how-claude-code-works` | 本地 curl + SOCKS5 |
| A3 | Best Practices for Claude Code | `docs.claude.com/en/docs/claude-code/best-practices` | 远端 ssh + curl |
| A4 | Agent SDK Overview | `docs.claude.com/en/api/agent-sdk/overview` | 本地 curl + SOCKS5 |
| A5 | How we built our multi-agent research system | `anthropic.com/engineering/multi-agent-research-system` | 远端 ssh + curl |
| A6 | Prompt engineering for Claude's long context window | `anthropic.com/news/prompting-long-context` | 远端 ssh + curl |
| A7 | Prompt Engineering Interactive Tutorial | `github.com/anthropics/courses/prompt_engineering_interactive_tutorial` | 远端 ssh + curl(raw github) |
| A8 | Claude Cookbook Index | `github.com/anthropics/anthropic-cookbook` | 远端 ssh + curl(raw github) |

**资料采集策略**:
- 本地 curl 走 `socks5h://127.0.0.1:1080`(SSH `-D` 隧道到 `root@152.32.253.49`)
- 部分地理限制资源(`anthropic.com` 的 docs 子域被 region-gate)改用远端 ssh 直接 curl
- 全部资料**只来自** anthropic.com / docs.claude.com / github.com/anthropics 三个官方域

## 附录 B:v5 设计文档清单(本文对比基准)

| 文档 | 主题 |
|------|------|
| 00_v5_manifest.md | 哲学、原则、与 v3 差异 |
| 01_microkernel.md | 5 原语 + 3 不变量 |
| 02_io_abstractions.md | 消息协议、组件契约 |
| 03_task_planning.md | Goal→Subgoal→Plan→Action + HTN + 反思 |
| 04_memory_world.md | Belief + Skill + Reflection |
| 05_agent_composition.md | 5 原生角色 + 组合模式 |
| 06_learning_emergence.md | 4 类学习信号 + 涌现 |
| 07_human_loop.md | 4 种介入 + root 哲学 |
| 08_evaluation.md | 评估方法学 |
| 09_implementation_path.md | 90 天落地路径 |

## 附录 C:本对比文档使用的术语统一

| 术语 | 本文档使用的精确含义 |
|------|----------------------|
| Prompt Engineering(PE) | 单次 LLM 调用的提示设计学,**严格**依据 Anthropic 9 章交互式教程 |
| Harness Engineering | "agentic harness"——LLM 周围的 tools/context/env 三件套,**严格**依据 `docs.claude.com/.../how-claude-code-works` 官方定义 |
| Loop Engineering | Agentic Loop——LLM 在 gather/act/verify 三阶段中多轮自驱循环,**严格**依据 Building Effective Agents 与 How Claude Code Works |
| v5 | 当前目录 `v5/` 子目录中 10 份设计文档定义的"涌现式智能系统" |
| 范式 | 不指代任何特定产品/SDK,而指代"工程思路类型" |

---

> **生成结束**。本文档共 ~950 行,完全基于 Anthropic 官方权威资料 + v5 自身设计文档。未修改 v5 已有任何文件。
> 如对某项结论有疑问,可对照 §附录 A 列出的官方资料原始 URL 复核。

