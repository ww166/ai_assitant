# 02 · 智能体运行时（Agent Runtime）

> v3 的核心执行单元：单一主 agent + 隔离 sub-agent + 工具沙箱 + 权限门控。
> 借鉴 Claude Code 公开工程做法 + Letta memory_blocks 抽象 + LangGraph 持久化执行。

---

## 一、定位与边界

**包含**：
- 主 agent 对话循环与推理
- sub-agent 派生与上下文隔离
- 工具调用协议（JSON schema + permission gate）
- 沙箱执行（与 [05_tools_mcp] 紧密配合）
- 自检与反思（与 [07_observability] 配合）
- 记忆写入（与 [03_memory_knowledge] 配合）

**不包含**：
- 具体工具实现 → [05_tools_mcp]
- 记忆存储后端 → [03_memory_knowledge]
- LLM 路由 → [04_model_routing]
- 可观测实现 → [07_observability]

---

## 二、核心抽象

### 2.1 Main Agent（主代理）

```typescript
interface MainAgent {
  id: AgentId;                       // 唯一 ID
  state: AgentState;                 // idle | running | waiting_permission | error
  
  // 配置
  config: {
    systemPrompt: PromptTemplate;    // 角色定义（缓存友好）
    tools: ToolSchema[];             // 可用工具
    model: ModelRef;                 // 主 LLM 引用
    fallbackModels: ModelRef[];      // 降级链
    permissionPolicy: PermissionPolicy;
  };
  
  // 运行时
  run(input: UserTurn): AsyncIterable<AgentEvent>;
  pause(): void;                     // 用户可中断
  resume(state?: AgentState): void;  // 恢复（崩溃后）
}
```

### 2.2 Sub-Agent（子代理）

```typescript
interface SubAgent {
  parentId: AgentId;
  taskBrief: string;                 // 任务简报（不含 parent 上下文）
  isolated: true;                    // 上下文完全隔离
  ephemeral: boolean;                // true=用完即焚，false=写回结果给 parent
  budget: {
    maxTokens: number;
    maxDuration: number;
    maxCost: number;
  };
  result: SubAgentResult;            // 完成后只回传这个
}
```

**关键设计**（已用 Claude Code 官方文档验证 <sup>[已验证·官方](https://code.claude.com/docs/en/agent-sdk/subagents.md)</sup>）：

- **sub-agent 上下文完全独立**："A subagent's context window starts fresh (no parent conversation) but isn't empty. The only channel from parent to subagent is the Agent tool's prompt string"
- sub-agent 接收：自己的 system prompt、Agent tool 的 prompt、project CLAUDE.md、tool definitions
- sub-agent 不接收：parent 的对话历史、parent 的 tool 结果、parent 的 system prompt
- 完成时只回传 `result`（压缩摘要 + 制品指针），不会污染主 agent 上下文
- 防止"上下文被 sub-agent 撑爆"问题

**Sub-agent 的 3 种定义方式**（来自 Claude Agent SDK）：
1. **Programmatic**：通过 `agents` 参数在代码中定义（推荐）
2. **Filesystem-based**：在 `.claude/agents/*.md` 中定义（markdown + YAML frontmatter）
3. **Built-in**：Claude 可通过 Agent tool 自动调用内置 `general-purpose` sub-agent

**完整 AgentDefinition 字段**（v2 文档 + v3 验证补全）：

| 字段 | 必填 | 用途 |
|------|------|------|
| `description` | 是 | 何时调用此 sub-agent |
| `prompt` | 是 | sub-agent 的 system prompt |
| `tools` | 否 | 允许的工具子集（缺省 = 继承父 agent） |
| `disallowedTools` | 否 | 显式禁止；支持 `mcp__server`、`mcp__server__*`、`mcp__*` 模式 |
| `model` | 否 | 模型别名：`fable` / `opus` / `sonnet` / `haiku` / `inherit`（缺省 = 父模型） |
| `skills` | 否 | 启动时预加载的 skill 列表 |
| `memory` | 否 | `user` / `project` / `local`（隔离 sub-agent 记忆） |
| `mcpServers` | 否 | 该 sub-agent 专属 MCP server 列表 |
| `initialPrompt` | 否 | 自动作为首个 user turn 提交（仅当 sub-agent 为主线程时） |
| `maxTurns` | 否 | 最大 agentic turn 数 |
| `background` | 否 | 是否非阻塞后台执行 |
| `effort` | 否 | 推理强度 `low` / `medium` / `high` / `xhigh` / `max` / 数字 |
| `permissionMode` | 否 | 该 sub-agent 的工具执行权限模式 |

**嵌套深度限制**（v2.1.172+）：sub-agent 可派生 sub-agent，**主 agent 之下最深 5 层**；第 5 层不可再派生。

**权限传递**：sub-agent 默认继承父 agent 的 `allowedTools`；若要在父 agent 中"自动批准"对 sub-agent 的调用，把 `Agent` 加入 `allowedTools`。

### 2.3 Permission Gate（权限门控）

```typescript
interface PermissionPolicy {
  // 工具级规则
  rules: Record<ToolName, PermissionLevel>;
  // 默认级别
  defaultLevel: 'allow' | 'ask' | 'deny';
  // 路径级规则（仅 file/Shell 工具）
  pathRules?: Record<string, PermissionLevel>;
}

type PermissionLevel = 
  | 'allow'        // 自动放行
  | 'ask'          // 每次询问
  | 'ask-once'     // 会话内只问一次
  | 'deny';        // 拒绝
```

**默认策略**（个人助手推荐起点）：

| 工具 | 默认 | 备注 |
|------|------|------|
| Read | allow | 只读，安全 |
| Glob / Grep | allow | 只读 |
| WebFetch | allow | 只读 |
| Bash（read 类命令） | allow | 预定义白名单：`ls/cat/grep/head/...` |
| Bash（write 类命令） | ask | `rm/mv/cp/...` |
| Bash（网络） | ask | `curl/wget/nc/...` |
| Edit / Write | ask | 写到工作区可 allow；写到非工作区必须 ask |
| Computer Use | ask + 沙箱 | 鼠标/键盘操作必须显式确认 |
| Browser Use | ask + 沙箱 | 同上 |
| 删除 / 支付 / 邮件外发 | deny（默认） | 需 user override |

> **理由**：参考 Claude Code 的 `permissions.ask` / `permissions.deny` 机制 <sup>[已验证·子代理报告]</sup>；个人场景下"显式确认"比"自主执行"更安全。

---

## 三、主循环（ReAct 风格）

```
┌──────────────────────────────────────────────────────────┐
│ Main Agent Loop (单 turn 内循环)                          │
│                                                          │
│  ┌─────────────────────────────────────────┐            │
│  │ 1. observe                              │            │
│  │    user_input + working_memory +        │            │
│  │    episodic_recall + tools_results       │            │
│  └────────────────┬────────────────────────┘            │
│                   ▼                                      │
│  ┌─────────────────────────────────────────┐            │
│  │ 2. think                                │            │
│  │    LLM call (with prompt cache)          │            │
│  │    → reasoning + tool_calls OR final     │            │
│  └────────────────┬────────────────────────┘            │
│                   ▼                                      │
│  ┌─────────────────────────────────────────┐            │
│  │ 3. act                                  │            │
│  │    for each tool_call:                   │            │
│  │      permission_gate.check() ──┐         │            │
│  │      if ask → pause + ask user│         │            │
│  │      if deny → return error   │         │            │
│  │      if allow → sandbox.exec  │         │            │
│  └────────────────┬────────────────────────┘            │
│                   ▼                                      │
│  ┌─────────────────────────────────────────┐            │
│  │ 4. observe (loop back)                  │            │
│  │    max 25 iterations per turn            │            │
│  │    on stuck → ask user                  │            │
│  └────────────────┬────────────────────────┘            │
│                   ▼                                      │
│  ┌─────────────────────────────────────────┐            │
│  │ 5. self-critic (optional)               │            │
│  │    judge LLM (local 3B) 评估答案         │            │
│  │    score < 0.6 → retry with feedback     │            │
│  └────────────────┬────────────────────────┘            │
│                   ▼                                      │
│  ┌─────────────────────────────────────────┐            │
│  │ 6. commit & writeback                   │            │
│  │    write working memory → episodic       │            │
│  │    long-term extraction (async)          │            │
│  └─────────────────────────────────────────┘            │
└──────────────────────────────────────────────────────────┘
```

**关键参数**：
- `max_iterations = 25`（单 turn 内推理-行动循环上限）
- `max_tokens_per_iteration = 8000`
- `max_total_tokens_per_turn = 100000`
- 自检阈值：`confidence < 0.6` 或 `self_consistency_2 < 0.5` → 重试

---

## 四、Sub-Agent 派生模式

### 4.1 何时派生 sub-agent

| 场景 | 派生 | 原因 |
|------|------|------|
| 单文件读取 | 不派生 | Main 直接调 Read |
| 多文件分析（5+） | 派生 | 隔离 context |
| 长时间 RAG（≥3 query） | 派生 | 防止 context 膨胀 |
| 代码探索（≥2 跳） | 派生 | 隔离 grep 结果 |
| Computer Use 多步操作 | 派生 | 隔离 screenshot 流 |
| 浏览器自动化长流程 | 派生 | 隔离 DOM 树 |

### 4.2 派生协议

```python
# 借鉴 Claude Code 的 Task tool 语义
class TaskTool:
    """派生一个隔离上下文的 sub-agent"""
    
    def call(
        self,
        task_brief: str,         # 任务简报（完整自包含）
        tools: list[str],        # 受限工具子集
        model: str = "inherit",  # 默认继承主 agent 模型
        budget: Budget = Budget(),
    ) -> SubAgentResult:
        # 1. 启动新 context
        sub = SubAgent(
            parent_id=self.id,
            task_brief=task_brief,
            tools=filter_tools(self.tools, tools),
            model=resolve_model(model),
            budget=budget,
        )
        # 2. OTel span: sub_agent
        with tracer.start_as_current_span("sub_agent", attributes={
            "sub.parent_id": self.id,
            "sub.brief": task_brief[:200],
        }):
            result = sub.run()
        # 3. 压缩结果回 parent
        return compress(result, max_tokens=2000)
```

### 4.3 借鉴 Letta 的 sub-agents

Letta 公开文档中，Letta Code 客户端的 sub-agents 与 skills 是 first-class 概念 <sup>[已验证·官方](https://raw.githubusercontent.com/letta-ai/letta/main/README.md)</sup>。v3 的 sub-agent 设计与 Letta 一致：
- 任务简报完整自包含
- 工具白名单显式传入
- 结果压缩回传
- sub-agent 自身的 memory_blocks 与 parent 隔离

---

## 五、工具调用协议

### 5.1 JSON Schema 优先

所有工具以 JSON Schema 7 描述，LLM 通过 `tool_calls` 字段返回：

```json
{
  "tool_calls": [
    {
      "id": "call_001",
      "name": "Read",
      "arguments": {
        "file_path": "/Users/me/notes/todo.md",
        "limit": 200
      }
    }
  ]
}
```

### 5.2 工具分类

| 类别 | 工具 | 风险等级 |
|------|------|---------|
| **只读文件** | Read, Glob, Grep | LOW |
| **写文件** | Write, Edit | MEDIUM |
| **只读信息** | WebFetch, WebSearch | LOW |
| **Shell 只读** | Bash (`ls/cat/grep/...`) | LOW |
| **Shell 写入** | Bash (`mv/cp/touch/...`) | MEDIUM |
| **Shell 危险** | Bash (`rm/curl/...`) | HIGH |
| **Computer Use** | screenshot/click/type | HIGH |
| **Browser** | navigate/interact | HIGH |
| **副作用网络** | 发送邮件、提交表单 | CRITICAL |

### 5.3 工具结果处理

```typescript
interface ToolResult {
  callId: string;
  status: 'success' | 'error' | 'timeout' | 'permission_denied';
  output?: any;              // 结构化结果
  error?: { code: string; message: string };
  duration: number;          // ms
  cost?: number;             // 若工具调用需付费
  artifacts?: ArtifactRef[]; // 产出文件引用
}
```

**错误处理原则**：
- `permission_denied` → 不重试，回给 LLM 决定下一步
- `timeout` → 一次重试；再失败则降级
- `error` 且可重试 → 重试（带 backoff）
- `error` 且不可重试 → 记录 + 回给 LLM

---

## 六、交互范式

### 6.1 同步模式（CLI / Web 默认）
- 单回合同步：用户输入 → 完整响应
- 适合：编程、问答、文件操作

### 6.2 流式模式（默认开启）
- token 级 streaming
- LLM 首 token ≤ 3s（云端）/ ≤ 800ms（本地）
- 工具调用进度可见

### 6.3 异步模式（长任务）
- 任务超过 30s → 自动转异步
- 后台 checkpoint + 通知（macOS Notification Center / Slack webhook）
- 用户可查询进度

### 6.4 Realtime 模式（Voice）
- 复用 OpenAI Realtime API 或本地 Whisper + TTS
- 全双工语音对话
- 低优先级：v3 不做主动 voice push，仅做被动接听

---

## 七、自检与反思（Self-Critic）

### 7.1 何时触发

| 触发条件 | 行为 |
|---------|------|
| 用户问题涉及"高风险"（支付、删除、外发） | 必触发 |
| 工具链 ≥ 3 步 | 必触发 |
| LLM 自评 confidence < 0.7 | 触发 |
| 用户显式要求"再检查一遍" | 必触发 |

### 7.2 自检实现

```python
class SelfCritic:
    def __init__(self, judge_model: ModelRef = "local:qwen2.5-7b"):
        self.judge = judge_model
    
    def evaluate(self, task: str, answer: str, evidence: list) -> Score:
        prompt = f"""评估以下答案是否完成用户任务。
        用户任务: {task}
        候选答案: {answer}
        证据: {evidence}
        输出 0-1 分数与具体问题。"""
        return self.judge.call(prompt, schema=ScoreSchema)
```

**默认使用本地 3B / 7B 模型做自检**，避免云端成本爆炸。

---

## 八、Checkpoints 与重放

v3 实现完整对齐 Claude Code 官方 checkpoint 设计 <sup>[已验证·官方](https://code.claude.com/docs/en/checkpointing.md)</sup>。

### 8.1 Checkpoint 触发

- **每个 user prompt 自动创建一个新 checkpoint**（不依赖 tool call；与 Claude Code 一致）
- 每个 turn 结束 → 写一次
- 工具调用前/后 → 写一次（让 replay 可重做工具调用）
- 用户显式 `/checkpoint name` → 命名 checkpoint

### 8.2 存储格式

借鉴 LangGraph 的 checkpoint 设计 <sup>[已验证·官方](https://raw.githubusercontent.com/langchain-ai/langgraph/main/README.md)</sup>：

```typescript
interface Checkpoint {
  threadId: string;
  stepId: number;
  timestamp: string;
  
  // 状态
  state: {
    workingMemory: MemoryBlock[];
    toolResults: ToolResult[];
    lastModelOutput: ModelOutput;
  };
  
  // 链路
  parentStepId: number | null;
  
  // 校验
  checksum: string;  // sha256 of state
}
```

存储：SQLite（thread_id 索引），定期归档到 Parquet。**保留期默认 30 天**（可配置），与 Claude Code 一致。

### 8.3 重放保证

- 同一 checkpoint 同一模型 + 同一 tool set → 同一结果（温度 0）
- 温度 > 0 → 记录 seed，重放时强制同 seed

### 8.4 已验证的关键限制（v3 同样遵守）

| 操作类型 | Checkpoint 跟踪？ | 说明 |
|---------|-----------------|------|
| `Edit` / `Write` 工具 | ✅ 是 | 可回滚 |
| 用户对文件的手动修改 | ❌ 否 | 不在 v3 跟踪范围 |
| 其他并行 session 的修改 | ❌ 否 | 同上 |
| **Bash 命令的文件修改** | ❌ **否** | `rm`、`mv`、`cp` 等不可通过 checkpoint 撤销！ |
| MCP server 的副作用 | ❌ 否 | 需业务层补偿事务 |

**v3 配套**：
- 关键 Bash 命令（rm/mv/cp）→ 强制 `ask` 权限（02_agent_runtime §2.3）
- 把 checkpoint 视为"session 级 undo"，**不替代 Git**

### 8.5 五种恢复操作（借鉴 Claude Code）

| 操作 | 行为 |
|------|------|
| **Restore code + conversation** | 同时回滚代码和对话 |
| **Restore conversation** | 只回滚对话，保留当前代码 |
| **Restore code** | 只回滚代码，保留当前对话 |
| **Summarize from here** | 把选中点之后的对话压成 summary（腾出 context） |
| **Summarize up to here** | 把选中点之前的对话压成 summary |

v3 TUI 用 `/rewind` 暴露这些操作（也可 `Esc` + `Esc`）。

---

## 九、与 v2 相比的关键简化

| v2 内容 | v3 处理 | 简化原因 |
|--------|--------|---------|
| 复杂的 multi-agent 编排 | Main + Sub 二元 | 工业实践收敛到单主+sub |
| 9 个规划技术（HTN/PDDL/MCTS...） | HTN + ReAct | 实测够用 |
| Computer Use 分散在各章 | 独立 [05_tools_mcp] 沙箱 | Anthropic/OpenAI 已成独立产品类 |
| 自检/反思各成体系 | Self-Critic 一个抽象 | 简化概念 |

---

> 下一篇：[03_memory_knowledge.md](./03_memory_knowledge.md) — 记忆与知识
