# 09 · 实施路径（Implementation Path）

> v5 文档体系完成。**实施**阶段不属于"设计"——但简要路线图帮助落地。

---

## 一、v5 文档地图

```
v5/
├── 00_v5_manifest.md          哲学、原则、与 v3 的差异
├── 01_microkernel.md          5 原语 + 3 不变量
├── 02_io_abstractions.md      消息协议 + 组件契约
├── 03_task_planning.md        Goal→Subgoal→Plan→Action + HTN + 反思
├── 04_memory_world.md         Belief + Skill + Reflection
├── 05_agent_composition.md    5 原生角色 + 组合模式
├── 06_learning_emergence.md   4 类学习信号 + 涌现
├── 07_human_loop.md           4 种介入 + root 哲学
├── 08_evaluation.md           评估方法学
└── 09_implementation_path.md  本文
```

**总计 10 份**（含本文），与 v3 文档数相同，但**每份的认知密度更高**。

---

## 二、90 天落地路线

### Phase 1：内核与消息总线（Day 1-30）

**目标**：跑通最简 v5 内核——能接收 goal、规划、执行、观察、生成 episode。

**任务**：
1. 实现 5 原语（Goal/Plan/Action/Observation/Belief/Value）的 Python dataclass
2. 实现消息总线（`bus.py`，< 100 行）
3. 实现最小 Planner（HTN 方法库 + LLM fallback）
4. 实现最小 Executor（沙箱 + 工具调用）
5. 实现最小 Critic（LLM-as-judge）
6. 实现 Belief Store（SQLite）
7. 实现 Episode Store（SQLite + LanceDB）
8. 跑通 5 个真实任务（文件管理类）

**成功标准**：
- 完成 goal 成功率 ≥ 80%（人工评估）
- 所有 message log 在 `~/.v5/log/`
- 所有 state 在 `~/.v5/state/`

### Phase 2：学习循环（Day 31-60）

**目标**：让系统开始学习——skill 自动提取、reflection 存储与检索、belief 更新。

**任务**：
1. 实现 Learner 智能体（异步）
2. 实现 Skill 提取流程（成功 goal → skill）
3. 实现 Reflection 提取流程（失败 goal → reflection）
4. 实现 Skill Library（`~/.v5/skills/*.yaml`，人类可编辑）
5. 实现 Skill 检索与推荐
6. 实现 Belief 冲突检测
7. 实现 Reflection effectiveness 跟踪
8. 跑 50+ 个任务，积累初始 skill 库

**成功标准**：
- 重复任务完成时间下降 30%
- Skill 库 ≥ 20 个 skill
- Reflection 命中率 ≥ 50%

### Phase 3：人类通道与接管（Day 61-90）

**目标**：完善人类在环——任意层级介入、编辑、接管。

**任务**：
1. 实现 Human Agent
2. 实现 TUI（基于 Textual）
3. 实现 `v5 pause / resume / edit / assume-control` 命令
4. 实现 Belief 编辑 UI
5. 实现 Plan 可视化
6. 实现 Skill 编辑器
7. 实现完整 audit log（所有 human + AI 行为）
8. 实现 Undo（5 分钟内任意 edit）

**成功标准**：
- 人类可在任意层级介入不影响系统
- 人类编辑状态后系统自然恢复
- 接管模式与 AI 模式无差别

---

## 三、关键技术决策（已确定）

| 决策 | 选择 | 理由 |
|------|------|------|
| **语言** | Python | LLM 生态最丰富 |
| **存储** | SQLite + LanceDB | 单机、无外部依赖 |
| **LLM 接入** | LiteLLM | 多 provider 统一 |
| **本地推理** | Ollama | 简单、性能好 |
| **CLI** | Textual | 现代 TUI、Python 集成 |
| **配置** | YAML | 人类可读、git 友好 |
| **消息格式** | JSON Lines | 纯文本、可追加 |
| **Schema 验证** | Pydantic v2 | Python 生态、与 LiteLLM 一致 |
| **沙箱** | Docker | 跨平台、与 v3 一致 |

---

## 四、与 v3 的关键实施差异

| 维度 | v3 | v5 |
|------|----|----|
| 第一周目标 | 接入 LiteLLM + Ollama | 实现 5 原语 + 消息总线 |
| 第二周目标 | 简单 agent loop | HTN Planner + Executor + Critic |
| 第三周目标 | Permission Gate | Belief Store + Episode Store |
| 第四周目标 | RAG 基础 | Learner + Skill 提取 + Reflection |
| 复杂度峰值 | 工具注册表 | 消息总线 + 组件契约 |
| 人类 UI | TUI 命令 | TUI + 可视化 Plan/Belief |

---

## 五、何时用 v3 vs v5

**用 v3 的场景**：
- 只是想给 LLM 装工具（"Claude 帮我做 X"）
- 单回合、明确任务
- 不需要学习、不需要持久化
- 想要"开箱即用"

**用 v5 的场景**：
- 想让 AI 独立完成复杂任务
- 多步、跨会话、有不确定性
- 想要系统随时间变强
- 愿意前期投入设计

**v5 与 v3 关系**：v5 **不**否定 v3——v3 是 v5 的"工程实现"（具体 executor、工具、沙箱都可以从 v3 借鉴）。v5 是"涌现条件"。

---

## 六、风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|------|------|------|------|
| 消息总线成为瓶颈 | 低 | 中 | append-only log，足够快 |
| Belief 库爆炸 | 中 | 低 | 自动去重 + 衰减 |
| Skill 库爆炸 | 中 | 低 | 自动去重 + 优先级排序 |
| 人类接管过于频繁 | 中 | 中 | 让系统先尝试自适应恢复 |
| 学习曲线不够陡 | 中 | 高 | 关注 emergence metric，调整提炼阈值 |
| LLM 升级破坏接口 | 低 | 中 | 接口稳定 + LiteLLM 抽象 |

---

## 七、参考开源项目

v5 的设计借鉴下列项目（已验证为真实存在）：

| 项目 | 借鉴 | URL |
|------|------|-----|
| **Claude Code** | Main agent + sub-agent + tools 模式 | github.com/anthropics/claude-code |
| **Letta (MemGPT)** | 分层记忆 + skill 库 + sub-agent | github.com/letta-ai/letta |
| **LangGraph** | StateGraph + checkpoint + durable execution | github.com/langchain-ai/langgraph |
| **OpenAI Agents SDK** | Handoffs + guardrails | github.com/openai/openai-agents-python |
| **Voyager** | 自动课程 + skill library + 迭代自验证 | github.com/MineDojo/Voyager |
| **Reflexion** | Linguistic feedback + episodic memory | github.com/noahshinn/reflexion |
| **Langfuse** | LLM 可观测性 | github.com/langfuse/langfuse |
| **LiteLLM** | 多 provider 路由 | github.com/BerriAI/litellm |
| **Ollama** | 本地 LLM | github.com/ollama/ollama |
| **Anthropic Cookbook** | Prompt caching 90% 节省 | github.com/anthropics/anthropic-cookbook |

---

## 八、v5 的核心信念（一句话总结）

> **当前 LLM 是聪明的工人；v5 是让工人变聪明的车间。**
> 
> 工人变聪明需要 4 件事：明确的"做什么"（Goal）、可以试错的环境（Sandbox）、能记住的笔记（Belief + Reflection）、能积累的技艺（Skill）。v5 提供这 4 件事——其余让涌现发生。

---

> 回到 [00_v5_manifest.md](./00_v5_manifest.md) — v5 宣言
