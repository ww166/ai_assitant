# 06 · 工具与 Skill 系统

> v6 工具集与 **Anthropic Claude Code 对齐**(借 Flue F-TOOL-1)。
> Skill 格式与 **agentskills.io / Flue / Hermes** 兼容(借 H-LEARN-7 / SKILL.md import)。
> 加新能力遵循 **Footprint Ladder 6 级**(借 Hermes H-PHIL-2)。

---

## 一、Footprint Ladder(加新能力的决策梯)

来自 Hermes AGENTS.md [CMP-3/§1.7](../v5/compired_0619_3.md)。**v6 强制 PR 评审遵守**。

| 阶 | 选项 | 何时选 |
|----|------|------|
| 1 | **Extend existing code** | 已有功能的微变体 |
| 2 | **CLI 命令 + skill** | 可表达为 shell 的配置 / 状态管理 |
| 3 | **Service-gated tool**(`check_fn`) | 需要 structured params,**只在前置配置时出现** |
| 4 | **Plugin** | Third-party / niche,**不在 core 中** |
| 5 | **MCP server**(catalog) | 真要做工具,但非 core 基础 |
| 6 | **新 core tool** | 必须、广泛、不可达;**最后手段** |

**核心 tool 的 cost**:每加 1 个 core tool,**它出现在每次 API call 上**,token 成本 × 对话数 × 次数。这是 Hermes/Flue 都把核心 tool 限制在 6-7 个的原因。

---

## 二、v6 Core Tool(精挑细选,7 个)

完全对齐 Anthropic Claude Code / Flue [CMP-4/§1.6](../v5/compired_0619_4.md):

| Tool | 职责 | 上限值 |
|------|------|--------|
| **Read** | 读文件,带行号 | `MAX_READ_LINES=2000` / `MAX_READ_BYTES=50KB` |
| **Write** | 创建新文件 | 无内容上限,但 `MAX_WRITE_BYTES=1MB` 防误写 |
| **Edit** | 精确替换 | `old_string` 必须唯一,默认单次替换 |
| **Bash** | 执行 shell 命令 | `MAX_OUTPUT_BYTES=50KB`(超出截断) |
| **Grep** | 内容搜索(regex) | `MAX_GREP_MATCHES=100` / `MAX_GREP_LINE_LENGTH=500` |
| **Glob** | 文件名搜索 | `MAX_GLOB_RESULTS=1000` |
| **Task** | Subagent 委派 | 详见 §08 + 反递归 |

**v5 §05 §10 提到 Read / Write / Bash 等抽象** —— v6 把这变成**首要工具集**(借 Claude Code 范式)。

### 2.1 上限值都是 cache-safe 工程值

来自 Flue `agent.ts` 实测。**v6 直接采用**,因为:
- 来源:Anthropic Claude Code 实际运行经验
- 与 Claude Code 的 prompt engineering 投入对齐
- 已经被生产验证

### 2.2 工具内部走 V6Fs

工具不直接调 SandboxAdapter;走 `V6Fs`([05_sandbox_runtime.md](./05_sandbox_runtime.md) §10):

```python
# v6/tools/read.py
@tool(name="Read")
async def read_tool(
    env: ToolEnv,
    file_path: str,
    offset: int = 0,
    limit: int = MAX_READ_LINES,
) -> ToolResult:
    if not file_path.startswith('/'):
        raise V6Error(
            "file_path must be absolute",
            code='TOOL_INVALID_PATH',
            details={'file_path': file_path},
        )
    content = await env.fs.read(file_path)
    lines = content.decode('utf-8', errors='replace').splitlines()
    lines = lines[offset:offset + limit]
    return ToolResult.success(format_with_line_numbers(lines))
```

**关键纪律**(借 Flue):
- 总是 absolute path(Anthropic SWE-bench 经验:相对路径让 LLM 出错率上升)
- 行号格式化(`123→content`),方便 LLM 引用 line:N

---

## 三、Service-gated Tools(借 Hermes H-CFG-3)

```python
# v6/tools/github.py
@tool(
    name="GitHubPullRequest",
    check_fn=lambda env: env.config.get('github_token') is not None,
)
async def github_pr_tool(env, repo, title, body) -> ToolResult:
    ...
```

**关键**:`check_fn` 返回 False 时,工具**不出现在 LLM 工具列表中**。这避免:
- 未配置 GitHub 的用户的 system prompt 不包含 GitHub tool 描述
- 不消耗 token

详见 Footprint Ladder 阶 3。

---

## 四、Plugin 系统(借 Hermes [CMP-3/H-LEARN-6](../v5/compired_0619_3.md))

### 4.1 Plugin 接口

```python
# v6/plugins/types.py
class V6Plugin(Protocol):
    name: str
    version: str
    
    async def register(self, ctx: PluginContext) -> None:
        """注册时调用,plugin 可:
        - 注册新 tool: ctx.register_tool(...)
        - 注册新 CLI: ctx.register_cli_command(...)
        - 注册 lifecycle hook
        """

@dataclass
class PluginContext:
    register_tool: Callable
    register_cli_command: Callable
    hook_registry: HookRegistry
    config: PluginConfig
```

### 4.2 Lifecycle Hooks(借 Hermes 6 个 hook)

```python
class HookType(str, Enum):
    PRE_TOOL_CALL = 'pre_tool_call'
    POST_TOOL_CALL = 'post_tool_call'
    PRE_LLM_CALL = 'pre_llm_call'
    POST_LLM_CALL = 'post_llm_call'
    ON_SESSION_START = 'on_session_start'
    ON_SESSION_END = 'on_session_end'
    # v6 新增
    PRE_COMPACTION = 'pre_compaction'
    POST_COMPACTION = 'post_compaction'
    ON_BELIEF_UPDATE = 'on_belief_update'
    ON_BUDGET_THRESHOLD = 'on_budget_threshold'  # 80% / 90% / 100%
```

### 4.3 Plugin 发现

来自 3 个位置(借 Hermes):
- `~/.v6/plugins/`(用户安装)
- `./.v6/plugins/`(项目)
- pip entry points(`v6.plugins`)

### 4.4 Plugin 不能修改 core(借 Hermes [CMP-3/§1.4](../v5/compired_0619_3.md))

> "plugins MUST NOT modify core files. If a plugin needs a capability the framework doesn't expose, expand the generic plugin surface (new hook, new ctx method) — never hardcode plugin-specific logic into core."

**v6 同此** —— plugin 仅通过 ctx 注册 / hook 介入。

---

## 五、Skill 系统

### 5.1 SKILL.md 格式(详见 [04/§6.1](./04_context_memory.md))

兼容:
- **agentskills.io**(主)
- Flue `SKILL.md with { type: 'skill' }` 格式
- Hermes SKILL.md
- Anthropic Skills 标准

### 5.2 Skill 加载策略(I-4 cache-safe)

```yaml
# config.yaml
skills:
  always_on:           # L1:进 system prompt(byte-stable)
    - core/code-review
    - core/security-check
  model_invocable:     # L2:description 进 system prompt,内容 on-demand
    - github/triage
    - github/verify
  manual_only:         # L3:只能 /skill 触发,完全不进 system
    - dangerous/db-migrate
```

### 5.3 Skill 内容加载

```python
class SkillLoader:
    async def get_skill_descriptions(self, level: SkillLevel) -> list[SkillDescription]:
        """启动时调,返回 description(进 system prompt 的部分)。"""
    
    async def load_skill_content(self, skill_id: str) -> SkillContent:
        """L2/L3 触发时调,加载完整内容。"""
```

### 5.4 Skill 元数据 → Belief

来自 [04/§7](./04_context_memory.md):**Skill 加载时,其 frontmatter 可衍生为 Belief**:

```python
async def skill_to_beliefs(skill: Skill) -> list[Belief]:
    # 例如 SKILL.md frontmatter: applicable_when: "user mentions GitHub PR"
    return [
        Belief(
            claim=f"Skill `{skill.name}` is applicable when {skill.applicable_when}",
            confidence=0.8,
            source='external_doc',
            provenance='system',
            pinned=False,
        )
    ]
```

---

## 六、Curator(详见 [04/§6.2](./04_context_memory.md))

v6 复用 Hermes Curator 设计:
- 后台周期性
- agent-only provenance
- pinned 免疫
- 永不删除,只 archive
- backup + rollback

---

## 七、MCP first-class

借 Flue [CMP-4/F-TOOL-4](../v5/compired_0619_4.md) + Anthropic 官方协议。

### 7.1 v6 MCP 客户端

```python
# v6/mcp/client.py
class MCPClient:
    async def connect(self, server_spec: MCPServerSpec) -> MCPSession: ...
    async def list_tools(self, session: MCPSession) -> list[MCPTool]: ...
    async def call_tool(self, session, tool_name, params) -> MCPResult: ...
```

### 7.2 配置

```yaml
# config.yaml
mcp:
  servers:
    playwright:
      command: npx
      args: ["@playwright/mcp@latest"]
    custom:
      url: ws://localhost:8080/mcp
```

### 7.3 MCP 工具在 v6 中的呈现

MCP 工具**自动**作为 service-gated tool 加入(check_fn = "MCP server connected")。这避免:
- 未连 MCP 时 system prompt 不含 MCP 工具描述
- 与 §3 Service-gated 一致

### 7.4 Token 高效:Tool Search

借 Anthropic 官方 "tool search"([CMP-1/§7.2](../v5/compired_0619.md) Anthropic Best Practices):
- MCP tool definitions **deferred 加载**
- 启动时只有 tool name 进 system prompt
- LLM 通过 `ToolSearch` 工具按需获取具体 schema

```python
@tool(name="ToolSearch")
async def tool_search(env: ToolEnv, query: str) -> ToolResult:
    """Fetch full schema definitions for deferred MCP tools."""
    schemas = await env.mcp_registry.search(query)
    return ToolResult.success(schemas)
```

---

## 八、Tool 边界值与 Cache 一致性

### 8.1 工具描述的 byte 稳定性

```python
# 每个 tool 在 register 时,其 description 文本固化
@tool(name="Read", description=READ_TOOL_DESCRIPTION)
async def read_tool(...): ...

# READ_TOOL_DESCRIPTION 是常量 — 升级时改,但不能在 session 内改
```

### 8.2 Schema 版本化

如果 tool schema 升级,**新版本是新 tool name**:
- `Read` v1 → 升级 → `Read` v2 不可向后(改名 `ReadWithBlame`)
- 同 session 内 tool schema 永不变

---

## 九、Subagent / Task 工具(详见 §08)

```python
@tool(
    name="Task",
    description=TASK_TOOL_DESCRIPTION,
)
async def task_tool(
    env: ToolEnv,
    prompt: str,
    description: str | None = None,
    agent: str = "default-worker",        # 引用 agent profile
    cwd: str | None = None,
    attachments: list[AttachmentRef] | None = None,
) -> ToolResult:
    """delegate 到 subagent。
    
    反递归:subagent 不能再调 Task 工具(必须 leaf role)。
    """
    # ... 详见 §08 ...
```

---

## 十、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Core tool 数 | 5 / 7 / 10 / 20 | **7**(Read/Write/Edit/Bash/Grep/Glob/Task) | 与 Claude Code/Flue 对齐 |
| 是否做"Bash 替代品"如 `RunPython` | 单独 / 用 Bash | **用 Bash**(Footprint 阶 1) | 已有 |
| MCP 工具 | 默认全开 / 默认 deferred | **默认 deferred**(Anthropic 推荐) | I-4 + cost |
| Plugin 修改 core | 允许 / 禁止 | **禁止** | Hermes 经验 |
| 工具上限值来源 | 自定 / 借 Flue | **借 Flue** | 已被生产验证 |
| Skill 格式 | 自创 / 兼容标准 | **兼容 agentskills.io + Flue + Hermes** | 生态 |
| Skill 加载 | 全 always-on / on-demand / 三级 | **三级**(L1/L2/L3) | 见 §5.2 |

---

> 下一篇:[07_learning_loop.md](./07_learning_loop.md) — 学习闭环(4 类学习信号)
