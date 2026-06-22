# 130 · Claude Code 能力矩阵 v7

> 基于 Claude Code 官方文档的真实能力清单,映射到 v7 设计。

**参考来源**:
- https://github.com/anthropics/claude-code(README)
- https://docs.claude.com/(官方文档)
- https://code.claude.com/docs/en/overview
- https://code.claude.com/docs/en/memory(CLAUDE.md + Auto memory)
- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/tools-reference
- GitHub Issues(实时)

---

## 一、Claude Code 核心能力(真实数据)

### 1.1 部署面

来源:https://code.claude.com/docs/en/overview

| 部署面 | 平台 | 说明 |
|--------|------|------|
| **Terminal CLI** | macOS/Linux/Windows | 完整功能 CLI |
| **VS Code 扩展** | VS Code/Cursor | 内联 diff、@-mentions、plan review |
| **Desktop App** | macOS/Windows | 多 session、调度任务、cloud sessions |
| **Web** | 浏览器 | claude.ai/code,无需本地设置 |
| **JetBrains** | IntelliJ/PyCharm/WebStorm | 交互式 diff、context sharing |
| **@claude on GitHub** | GitHub | PR 评论、issue 响应 |

**v7 映射**:
- ✅ Terminal CLI → v7/cli
- ✅ Web → v7/http + WebSocket channel
- ⚠️ VS Code / JetBrains 集成 → P2(Blueprint ecosystem)
- ⚠️ Desktop App → P2(原生 GUI)
- ⚠️ GitHub Bot → P1(MCP github server)

### 1.2 安装方式

来源:https://github.com/anthropics/claude-code README

```bash
# macOS/Linux (Native Install, Recommended)
curl -fsSL https://claude.ai/install.sh | bash

# macOS/Linux (Homebrew)
brew install --cask claude-code          # stable
brew install --cask claude-code@latest   # latest

# Windows PowerShell
irm https://claude.ai/install.ps1 | iex

# Windows CMD
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd

# WinGet (Windows)
winget install Anthropic.ClaudeCode

# Linux package managers (apt, dnf, apk)
```

**v7 映射**:
- ✅ 提供 v7 install.sh(类 Unix)
- ✅ 提供 v7 install.ps1(Windows)
- ✅ 提供 Homebrew formula
- ⚠️ apt/dnf/apk 包 → P1

---

## 二、Claude Code 工具集(完整)

### 2.1 7 个核心工具(对齐 Claude Code)

来源:https://code.claude.com/docs/en/tools-reference

| 工具 | 描述 | v7 实现 |
|------|------|---------|
| **Read** | 读取文件 | `v7/tools/read.py`(详细见 [131_CLAUDE_CODE_TOOLS.md](./131_CLAUDE_CODE_TOOLS.md)) |
| **Write** | 写文件 | `v7/tools/write.py` |
| **Edit** | 编辑文件(string replace) | `v7/tools/edit.py` |
| **Bash** | 执行 shell 命令 | `v7/tools/bash.py` + Sandbox |
| **Grep** | 内容搜索 | `v7/tools/grep.py` + ripgrep |
| **Glob** | 文件模式匹配 | `v7/tools/glob.py` |
| **Task** | 启动 subagent | `v7/tools/task.py`(详见 [31_DELEGATION.md](./31_DELEGATION.md)) |

### 2.2 v7 扩展工具

| 工具 | 描述 | 来源 |
|------|------|------|
| **WebFetch** | HTTP GET + markdown | v7 扩展 |
| **WebSearch** | 搜索引擎查询 | v7 扩展 |
| **NotebookEdit** | Jupyter notebook 编辑 | v7 扩展 |
| **TodoWrite** | 任务清单管理 | v7 集成 |
| **Skill** | 加载 skill | v7 集成(借 agentskills.io) |
| **MCP** | 调用 MCP server | v7 集成(借 [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md)) |

### 2.3 工具调用特性

来源:Claude Code 文档 + v7 设计

| 特性 | Claude Code | v7 |
|------|-------------|-----|
| 并行 tool 调用 | ✅ | ✅ |
| 串行依赖追踪 | ✅(隐式) | ✅(显式 DAG) |
| Tool 超时 | ✅(默认 30s) | ✅(可配置) |
| Tool 权限 | ✅(allow/deny/ask) | ✅(更细粒度,详见 [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md)) |
| Tool 重试 | ✅(自动) | ✅(可配置 retry strategy) |
| Tool 输出截断 | ✅ | ✅(MAX_OUTPUT_SIZE) |
| Tool 结果缓存 | 部分 | ✅(L1/L2/L3 cache) |
| Tool sandbox | 部分 | ✅(Docker/Firecracker) |
| MCP 集成 | ✅ | ✅ first-class |

---

## 三、Claude Code 高级能力

### 3.1 CLAUDE.md + Auto Memory

来源:https://code.claude.com/docs/en/memory

| 特性 | Claude Code | v7 |
|------|-------------|-----|
| **CLAUDE.md 层级** | Managed / User / Project / Local | ✅ 兼容 v7 AGENTS.md + CLAUDE.md |
| **路径加载** | 目录树向上 | ✅ v7 同 |
| **延迟加载** | 访问子目录时加载 | ✅ v7 同 |
| **.claude/rules/** | 路径作用域规则 | ✅ v7 兼容 |
| **Auto memory** | Claude 自动记笔记 | ✅ v7 Belief Store + Reflection |
| **Subagent memory** | Subagent 独立 memory | ✅ v7 每个 Profile 独立 Belief Store |
| **@imports** | `@path/to/file` 语法 | ✅ v7 兼容 |
| **CLAUDE.local.md** | gitignore,本地覆盖 | ✅ v7 .v7/local/ 兼容 |
| **init 命令** | `/init` 自动生成 CLAUDE.md | ✅ v7 `v7 init` 类似 |

**v7 增强**:
- v7 Belief 是 Bayesian + provenance(user/agent/system)
- v7 Constraint 是 first-class,I-12 强制传播
- v7 强制需求工程 5 阶段流水线(不只 free-form)

### 3.2 Subagents(完整)

来源:https://code.claude.com/docs/en/sub-agents

| 内置 Subagent | Model | Tools | Purpose |
|--------------|-------|-------|---------|
| **Explore** | Haiku | 只读 | 文件发现、代码搜索 |
| **Plan** | 继承 | 只读 | 代码库研究 |
| **General-purpose** | 继承 | 全部 | 复杂多步任务 |
| **statusline-setup** | Sonnet | - | 状态行配置 |
| **claude-code-guide** | Haiku | - | Claude Code 文档查询 |

**Subagent 配置字段**:
- name, description(关键,Claude 据此决定何时调用)
- prompt(system prompt)
- tools(可用工具列表)
- model(Sonnet/Haiku/Opus/继承)
- permissions(权限)
- hooks(生命周期事件)
- skills(可用 skill)
- 颜色(UI 标识)
- scope(personal/project/managed/CLI)

**Subagent Scope 优先级**:
1. Managed settings(最高)
2. `--agents` CLI flag
3. `.claude/agents/`(project)
4. `~/.claude/agents/`(personal)
5. Plugin's `agents/`(最低)

**v7 映射**(全部支持 + 增强):
- ✅ 内置 5 个 + v7 自定义(explore, plan, security-auditor, debugger 等)
- ✅ 全部配置字段
- ✅ 5 级 Scope
- ✅ **额外**:Supervisor 强制挂载(哲学 11)
- ✅ **额外**:反递归限制(借 Flue F-TOOL-3)
- ✅ **额外**:Persistent memory 跨 Profile 共享(可选)
- ✅ **额外**:A2A 协议暴露为 A2A server(详见 [53_A2A_INTEGRATION.md](./53_A2A_INTEGRATION.md))

### 3.3 Skills(完整)

来源:https://code.claude.com/docs/en/skills

| 特性 | Claude Code | v7 |
|------|-------------|-----|
| **标准** | [agentskills.io](https://agentskills.io) | ✅ 完全兼容 |
| **目录结构** | `<name>/SKILL.md` + 可选资源 | ✅ 完全兼容 |
| **Frontmatter** | YAML,description 必填 | ✅ 兼容 + 扩展 |
| **Bundled skills** | `/code-review`, `/batch`, `/debug`, `/loop` | ✅ v7 内置 |
| **Skill 类型** | Reference / Task | ✅ v7 兼容 |
| **Context fork** | `context: fork` | ✅ v7 兼容 |
| **Dynamic context** | `` !`command` `` | ✅ v7 兼容 |
| **禁用自动调用** | `disable-model-invocation: true` | ✅ v7 兼容 |
| **嵌套 skills** | 子目录自动发现 | ✅ v7 兼容 |
| **Live change** | 实时检测文件变更 | ✅ v7 兼容 |
| **Monorepo scoping** | 路径限定 skill | ✅ v7 兼容 |
| **Plugin 打包** | skills 在 plugin 中 | ✅ v7 兼容 |
| **自动调用** | description 触发 | ✅ v7 兼容 |
| **直接调用** | `/skill-name` | ✅ v7 兼容 |

**v7 增强**(详见 [51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md)):
- ✅ 用户创建 skill 自动 pinned(不可被 curator 修改)
- ✅ Anti-pattern skill(从失败中提取)
- ✅ Skill A/B testing
- ✅ Skill 合并 / 拆分
- ✅ 反理性化检测(详见 [71_SELF_REFLECTION.md](./71_SELF_REFLECTION.md))

### 3.4 Hooks(完整)

来源:https://code.claude.com/docs/en/hooks

**v7 Hook 事件**(完整支持):

| Claude Code 事件 | 何时触发 | v7 实现 |
|----------------|---------|---------|
| `SessionStart` | Session 开始/恢复 | ✅ v7 同 |
| `Setup` | `--init-only` 模式 | ✅ v7 init |
| `UserPromptSubmit` | 提示提交后 | ✅ v7 同 |
| `UserPromptExpansion` | 命令展开 | ✅ v7 slash command |
| `PreToolUse` | 工具执行前 | ✅ v7 Supervisor + Policy |
| `PermissionRequest` | 权限对话框 | ✅ v7 User Approval |
| `PermissionDenied` | 自动模式拒绝 | ✅ v7 Permission |
| `PostToolUse` | 工具执行成功 | ✅ v7 同 |
| `PostToolUseFailure` | 工具执行失败 | ✅ v7 Error Handling |
| `PostToolBatch` | 批量工具完成后 | ✅ v7 Batch Operation |
| `Notification` | 发送通知 | ✅ v7 Notification |
| `MessageDisplay` | 消息显示时 | ✅ v7 Channel |
| `SubagentStart` | Subagent 启动 | ✅ v7 Delegation |
| `SubagentStop` | Subagent 结束 | ✅ v7 Result Return |
| `TaskCreated` | Task 创建 | ✅ v7 Task Lifecycle |
| `TaskCompleted` | Task 完成 | ✅ v7 同 |
| `Stop` | 响应结束 | ✅ v7 同 |
| `StopFailure` | API 错误终止 | ✅ v7 Error Reporting |
| `TeammateIdle` | Agent team teammate idle | ✅ v7 Supervisor |
| `InstructionsLoaded` | CLAUDE.md 加载 | ✅ v7 Constraint Loading |
| `ConfigChange` | 配置文件变更 | ✅ v7 Profile Update |
| `CwdChanged` | 工作目录变更 | ✅ v7 Sandbox Reconfigure |
| `FileChanged` | 文件监视 | ✅ v7 Live Reload |
| `WorktreeCreate` | Worktree 创建 | ✅ v7 Git Worktree |
| `WorktreeRemove` | Worktree 移除 | ✅ v7 同 |
| `PreCompact` | Compaction 前 | ✅ v7 同 |
| `PostCompact` | Compaction 后 | ✅ v7 Constraint Preservation |
| `Elicitation` | MCP 请求用户输入 | ✅ v7 MCP |
| `ElicitationResult` | 用户响应后 | ✅ v7 同 |
| `SessionEnd` | Session 终止 | ✅ v7 同 |

**v7 Hook 类型**(全部支持):
- `command`:shell 命令
- `http`:HTTP endpoint
- `prompt`:LLM prompt

**v7 Hook 增强**:
- ✅ **更细粒度决策**:allow / deny / escalate / modify / redact
- ✅ **Structured output**(JSON Schema 校验)
- ✅ **Async hooks**(后台执行)
- ✅ **Hook chain**(多个 hook 串联)
- ✅ **Conditional hooks**(基于 context)
- ✅ **Hook versioning**

### 3.5 Plugins(完整)

来源:https://github.com/anthropics/claude-code/tree/main/plugins

**v7 已实现的 plugins 等价**(详见 [93_BLUEPRINT_ECOSYSTEM.md](./93_BLUEPRINT_ECOSYSTEM.md)):

| Claude Code Plugin | v7 等价 |
|-------------------|---------|
| `agent-sdk-dev` | v7 Blueprint: agent-development |
| `claude-opus-4-5-migration` | v7 Blueprint: model-migration |
| `code-review` | ✅ v7 内置(`code-review` subagent) |
| `commit-commands` | v7 Blueprint: git-workflow |
| `explanatory-output-style` | v7 SessionStart hook |
| `feature-dev` | v7 Blueprint: feature-development |
| `frontend-design` | v7 Blueprint: frontend-design |
| `hookify` | v7 Blueprint: hook-builder |
| `learning-output-style` | v7 SessionStart hook |
| `plugin-dev` | v7 Blueprint: plugin-dev |
| `pr-review-toolkit` | v7 内置(6 个 subagent) |
| `ralph-wiggum` | v7 Blueprint: autonomous-loop |
| `security-guidance` | v7 内置(`security-guidance` hook) |

**v7 Blueprint 优于 Claude Code Plugin 的地方**:
- ✅ Agent-native delivery(markdown → AI coding agent 编辑)
- ✅ 4 种 kind(sandbox/channel/persistence/tooling)
- ✅ 签名验证(防篡改)
- ✅ Frontmatter JSON + Markdown body(更结构化)
- ✅ 与 Flue 兼容(共享生态)

### 3.6 Permission Modes

来源:Claude Code 文档

| Mode | 描述 | v7 实现 |
|------|------|---------|
| **Default** | 标准权限检查 | ✅ v7 DefaultPolicy |
| **Accept Edits** | 自动接受文件编辑 | ✅ v7 AutoApproveEditPolicy |
| **Plan** | 只读模式,先分析后执行 | ✅ v7 PlanMode |
| **Bypass Permissions** | 完全跳过权限 | ✅ v7 BypassMode(需显式启用) |
| **Auto** | 自动决定 | ✅ v7 AutoDecision |

**v7 增强**:
- ✅ 5 级权限粒度(read / local_write / remote_write / irreversible)
- ✅ 基于属性的权限(ABAC)
- ✅ 临时提权(带自动过期)
- ✅ 权限审计 + 撤销

### 3.7 Plan Mode(完整)

来源:Claude Code 文档

Claude Code Plan Mode:
1. 用户进入 plan mode
2. Plan subagent 研究代码库(read-only)
3. 主线程保持只读
4. Claude 呈现计划
5. 用户批准 / 修改 / 拒绝
6. 退出 plan mode → 开始执行

**v7 Plan Mode**(详见 [30_AGENT_PARADIGMS.md](./30_AGENT_PARADIGMS.md) + [14_TASK_MODELING.md](./14_TASK_MODELING.md)):
- ✅ Plan subagent(read-only profile)
- ✅ Plan Approval Gate(必须用户批准)
- ✅ Plan 修订(PlanReviseAction)
- ✅ Plan → Task DAG 自动转换

**v7 增强**:
- ✅ **形式化 Plan**(TaskML)
- ✅ **DAG 依赖**(非线性)
- ✅ **Critical Path 计算**(CPM)
- ✅ **Plan 影响分析**(影响哪些 Belief/Constraint)

### 3.8 Session Resume

来源:Claude Code 文档

Claude Code 支持 `--continue` 和 `--resume <session-id>` 来恢复之前的 session。

**v7 Session Resume**(详见 [22_RUNTIME_HIERARCHY.md](./22_RUNTIME_HIERARCHY.md) + [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md)):
- ✅ Session state 持久化(Belief / Skill / Constraint)
- ✅ Checkpoint 机制
- ✅ Resume from checkpoint
- ✅ 跨 channel 恢复

**v7 增强**:
- ✅ Multi-device resume
- ✅ Resume from cloud(Desktop / Web)
- ✅ Resume with intent continuation

### 3.9 Worktree Isolation

来源:Claude Code 文档

Claude Code 支持 `--worktree` flag 在独立 git worktree 中运行。

**v7 Worktree**(详见 [94_OPERATIONS.md](./94_OPERATIONS.md)):
- ✅ Git worktree 集成
- ✅ Subagent 默认 worktree 隔离
- ✅ Worktree 自动清理
- ✅ Worktree state preservation

**v7 Hook WorktreeCreate / WorktreeRemove**(全部支持)

### 3.10 Background Agents

来源:Claude Code 文档

Claude Code 支持 background agents(异步 subagent)。

**v7 Background Agents**(详见 [32_KANBAN.md](./32_KANBAN.md)):
- ✅ Kanban 异步任务队列
- ✅ Dispatch + cron
- ✅ 多 agent 并行 + 同步
- ✅ Durable,跨 session

**v7 增强**:
- ✅ **Contract Net**(任务分配)
- ✅ **Auction**(资源竞争)
- ✅ **Consensus**(决策一致)

### 3.11 Agent Teams

来源:Claude Code 文档

Claude Code 支持 agent teams(多 agent 协作)。

**v7 Agent Teams**(详见 [39_SUPERVISION.md](./39_SUPERVISION.md) + 多 Agent 文档):
- ✅ 6 种多 Agent 机制(Delegate / Kanban / Cron / CNP / Auction / Consensus)
- ✅ Supervisor pattern
- ✅ Form 化协议(死锁/竞争/共识)
- ✅ A2A 协议暴露

### 3.12 Slash Commands

来源:Claude Code 文档

Claude Code 有大量内置 slash command:`/help`, `/compact`, `/init`, `/review`, `/pr-review`, `/security-review` 等。

**v7 Slash Commands**(详见 [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md)):
- ✅ 自定义 slash command 机制
- ✅ 内置: `/v7 help`, `/v7 status`, `/v7 cost`, `/v7 metrics`
- ✅ 与 Skill 系统集成

### 3.13 Settings

来源:Claude Code 文档

Claude Code 使用 `.claude/settings.json` 配置。

**v7 Settings**(详见 [61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md)):
- ✅ `.v7/settings.json`(兼容)
- ✅ `.v7/profiles/*.yaml`
- ✅ `.env`(secret only)
- ✅ 配置 wizard

---

## 四、Claude Code 已知问题(来自 GitHub Issues,实时)

来源:https://api.github.com/repos/anthropics/claude-code/issues

### 4.1 性能与资源问题

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #69935 | Multiple shell snapshot processes 100% CPU | 性能 / 电池 | v7 资源限制 + Sandbox PID 隔离 |
| #69933 | Duplicate workflow paste 浪费 tokens | 成本 | v7 Cache + 去重 |
| #69931 | Claude Max weekly usage 消耗过快 | 成本 | v7 Cost Budget 强制 + Model Router |
| #69921 | Model wastes excessive tokens in reasoning | 成本 | v7 Prompt 优化 + Cache + 简化模型选择 |
| #69915 | 反复启动 background agents 无确认 | 成本 / 失败 | v7 CNP 显式授权 + Task Lifecycle Gate |

### 4.2 模型行为问题

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #69923 | Opus 4.8 confabulates tool/agent state in long sessions | 可靠性 | v7 Belief Store + Bayesian 更新 |
| #69922 | Agent emits malformed tool-call delimiters | 可靠性 | v7 Tool Schema 严格校验 |
| #69927 | Lone UTF-16 surrogate bricks session with 400 error | 崩溃 | v7 Input Sanitizer + Output Repairer |

### 4.3 UI / UX 问题

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #69934 | Routines list 显示 normalized task id | UI | v7 Routines 显示 human-readable label |
| #69930 | (空标题) | - | - |

### 4.4 集成问题

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #69929 | /plugin Disable/Enable toggle targets wrong key | 配置错误 | v7 Blueprint 严格 scope |
| #69928 | dyld Symbol not found on macOS 13.x | 安装 | v7 多平台二进制 |
| #69917 | MCP OAuth aborts on path mismatch | 集成 | v7 MCP 严格 capability 协商 |
| #69932 | Spurious warning for Homebrew | UX | v7 安装检测更稳健 |

### 4.5 v7 整体解决方案

针对 Claude Code 所有已知问题,v7 通过以下机制根本性解决:

```python
class V7SolutionsToClaudeCodeIssues:
    """v7 对 Claude Code 已知问题的解决方案。"""
    
    PERFORMANCE = {
        'cpu_overload': 'Resource Limits + Sandbox PID 隔离',
        'token_waste': 'I-4 Cache Sacred + Dedup',
        'budget_exceeded': 'Budget Enforcement + Model Routing',
    }
    
    RELIABILITY = {
        'hallucination': 'Bayesian Belief + I-12 + 反理性化',
        'malformed_tool_call': 'Tool Schema 严格验证',
        'unicode_brick': 'Input Sanitizer + LLM Output Repairer',
    }
    
    UX = {
        'confusing_ui': 'Human-readable labels',
        'plugin_quirks': 'Strict Scope + Validation',
    }
    
    INTEGRATION = {
        'mcp_oauth': 'Capability Negotiation + Auto-retry',
        'cross_platform': 'Multi-binary builds',
    }
```

---

## 五、Claude Code → v7 完整能力映射

### 5.1 总览

| Claude Code 能力 | v7 实现 | 文档 |
|----------------|---------|------|
| 7 个 core tools | ✅ 完整 + 增强 | [131_CLAUDE_CODE_TOOLS.md](./131_CLAUDE_CODE_TOOLS.md) |
| CLAUDE.md + Auto memory | ✅ 兼容 + Constraint 强制 | [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) |
| Subagents(5 内置 + 自定义) | ✅ 完整 + Supervisor 强制 | [31_DELEGATION.md](./31_DELEGATION.md) + [39_SUPERVISION.md](./39_SUPERVISION.md) |
| Skills(agentskills.io) | ✅ 完整 + Curator | [51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md) |
| Hooks(27 个事件) | ✅ 完整 + 增强 | [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md) |
| Plugins | ✅ Blueprint 等价 + 更强 | [93_BLUEPRINT_ECOSYSTEM.md](./93_BLUEPRINT_ECOSYSTEM.md) |
| Permission Modes | ✅ 5 级 + ABAC | [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) |
| Plan Mode | ✅ Plan → Task DAG | [14_TASK_MODELING.md](./14_TASK_MODELING.md) |
| Session Resume | ✅ Multi-device | [22_RUNTIME_HIERARCHY.md](./22_RUNTIME_HIERARCHY.md) |
| Worktree Isolation | ✅ WorktreeCreate/Remove hooks | [94_OPERATIONS.md](./94_OPERATIONS.md) |
| Background Agents | ✅ Kanban + Cron + CNP | [32_KANBAN.md](./32_KANBAN.md) |
| Agent Teams | ✅ 6 种机制 + Consensus | [36_CONSENSUS.md](./36_CONSENSUS.md) |
| Slash Commands | ✅ Custom + Built-in | [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) |
| Settings | ✅ 兼容 + Profile | [61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md) |
| MCP Integration | ✅ First-class | [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md) |
| Desktop App | ⚠️ P2 Blueprint | - |
| IDE Extensions | ⚠️ P2 Blueprint | - |
| @claude on GitHub | ⚠️ P1 MCP github | - |

### 5.2 v7 严格大于 Claude Code 的能力

| 维度 | Claude Code | v7 |
|------|-------------|-----|
| 哲学 | 隐式 | **12 条哲学 + 7 定理** |
| 不变量 | 隐式 | **12 条(可机器验证)** |
| 需求工程 | 自由文本 | **形式化 Constraint Graph** |
| 约束保留 | 不可靠 | **I-12 强制传播** |
| 多 Agent | Delegate + Background | **6 机制 + 形式化协议** |
| 死锁检测 | 无 | **WFG + 银行家 + T-3** |
| 竞争解决 | 无 | **优先级继承 + T-4** |
| 监督者 | 无 | **Monitor-Actor + 哲学 11** |
| 自反思 | 表面 | **元认知 + 反理性化** |
| PMP | 无 | **WBS/RACI/Risk/Change first-class** |
| 测试 | 单元 + E2E | **+ Behavior Contract + Chaos** |
| 形式化定理 | 0 | **7 定理** |

### 5.3 v7 与 Claude Code 兼容性策略

v7 提供**完整兼容层**,用户可以:

```bash
# 1. 导入 Claude Code 项目
v7 import-claude-code-project /path/to/project

# 2. 自动转换 CLAUDE.md → AGENTS.md + Constraint
# 3. 转换 .claude/settings.json → .v7/settings.yaml
# 4. 转换 subagents → v7 profile
# 5. 转换 skills → v7 skill(完全兼容)
# 6. 转换 hooks → v7 hook(扩展)
```

详见 [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) + [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md)。

---

## 六、v7 必须达到的能力(完整列表)

### 6.1 必须 100% 覆盖

| 能力 | 优先级 | 文档 |
|------|--------|------|
| Read / Write / Edit / Bash / Grep / Glob / Task 7 个 core tools | P0 | [131_CLAUDE_CODE_TOOLS.md](./131_CLAUDE_CODE_TOOLS.md) |
| CLAUDE.md(4 级 scope) | P0 | [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) |
| AGENTS.md(import) | P0 | 同上 |
| Subagents(5 内置 + 自定义) | P0 | [31_DELEGATION.md](./31_DELEGATION.md) |
| Skills(agentskills.io 兼容) | P0 | [51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md) |
| 27 个 Hook 事件 | P0 | [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md) |
| Permission system | P0 | [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) |
| MCP first-class | P0 | [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md) |
| Session Resume | P0 | [22_RUNTIME_HIERARCHY.md](./22_RUNTIME_HIERARCHY.md) |
| Plan Mode | P0 | [30_AGENT_PARADIGMS.md](./30_AGENT_PARADIGMS.md) |
| Worktree Isolation | P0 | [94_OPERATIONS.md](./94_OPERATIONS.md) |
| Slash Commands | P0 | [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) |
| Cost Tracking | P0 | [91_COST_OPTIMIZATION.md](./91_COST_OPTIMIZATION.md) |
| Caching(I-4) | P0 | [60_PROMPT_SYSTEM.md](./60_PROMPT_SYSTEM.md) |

### 6.2 必须超越

| 能力 | v7 超越点 |
|------|----------|
| 形式化需求工程 | Constraint Graph + I-12 |
| 多 Agent 协议 | CNP + Auction + Consensus |
| 监督 | Monitor-Actor + 5 类 Check |
| 自反思 | 元认知 + 反理性化 |
| 死锁/竞争 | 形式化算法 |
| 测试 | Behavior Contract + Chaos |
| PMP | WBS/RACI/Risk/Change |
| 安全 | ABAC + Secret Manager + IAM |

### 6.3 应该但 P2

| 能力 | 备注 |
|------|------|
| Desktop App | 原生 GUI,需要 GTK/Qt |
| IDE 扩展 | VS Code/JetBrains |
| GitHub Bot | @claude on GitHub PR |
| Cloud Sessions | 需要云基础设施 |

---

## 七、反思

**反思 1**:Claude Code 的成熟优势
- 大量真实用户使用
- 实战经验沉淀
- v7 必须吸取而非丢弃

**反思 2**:v7 优于 Claude Code 的关键
- 不是"更多功能",而是"更可靠"
- 形式化 > 经验式
- 监督者独立 > self-eval
- 自反思非表演

**反思 3**:兼容性 vs 改进
- 100% 兼容 Claude Code 数据格式(CLAUDE.md / AGENTS.md / settings.json / skills)
- 但运行机制用 v7(更可靠)
- 平滑迁移路径

**反思 4**:用户教育
- Claude Code 用户已习惯其工作流
- v7 提供相同命令 + 解释差异
- 文档对比表

---

> **下一篇**:[131_CLAUDE_CODE_TOOLS.md](./131_CLAUDE_CODE_TOOLS.md) — Claude Code 工具集 v7 镜像