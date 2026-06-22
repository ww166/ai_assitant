# 140 · Codex CLI 能力矩阵 v7

> 基于 OpenAI Codex CLI 官方仓库的真实能力清单 + GitHub Issues 已知问题,映射到 v7。

**参考来源**:
- https://github.com/openai/codex(README)
- https://raw.githubusercontent.com/openai/codex/main/docs/(官方文档)
- https://api.github.com/repos/openai/codex/issues(实时 Issues)

---

## 一、Codex CLI 核心能力

### 1.1 部署面

来源:https://github.com/openai/codex README

| 部署面 | 平台 | 说明 |
|--------|------|------|
| **Codex CLI** | macOS/Linux/Windows | 本地 terminal CLI(Rust) |
| **Codex IDE** | VS Code/Cursor/Windsurf | IDE 扩展 |
| **Codex App** | macOS/Windows | Desktop App |
| **Codex Web** | 浏览器 | 云端 |
| **GitHub Action** | GitHub | PR review |

**v7 映射**:
- ✅ Codex CLI → v7 CLI
- ⚠️ Codex IDE / App → P2 Blueprint
- ✅ Codex Web → v7 HTTP channel
- ⚠️ GitHub Action → P1 MCP github

### 1.2 系统要求

来源:https://raw.githubusercontent.com/openai/codex/main/docs/install.md

| 要求 | 详情 |
|------|------|
| OS | macOS 12+, Ubuntu 20.04+/Debian 10+, Windows 11(WSL2) |
| Git | 2.23+ (可选,用于 PR helpers) |
| RAM | 4 GB minimum,8 GB recommended |

**v7 映射**:相同 + 容器化部署选项

### 1.3 安装方式

来源:Codex README

```bash
# macOS/Linux
curl -fsSL https://chatgpt.com/codex/install.sh | sh

# Windows PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"

# npm
npm install -g @openai/codex

# Homebrew
brew install --cask codex

# Direct binary(从 GitHub Release)
# 各平台:codex-aarch64-apple-darwin.tar.gz 等
```

**v7 映射**:相同 + 多种安装方式(详见 [94_OPERATIONS.md](./94_OPERATIONS.md))

---

## 二、Codex 核心能力

### 2.1 TUI(终端 UI)

来源:Codex 是 Rust 写的 TUI 应用,有交互式界面。

**Codex TUI 特性**:
- 实时对话界面
- 流式响应
- 工具调用可视化
- 文件 diff 显示
- 审批界面

**v7 映射**:v7 CLI 同样提供 TUI(基于 Textual/Prompt Toolkit),完整功能 + 自定义主题

### 2.2 Approval Modes(审批模式)

来源:https://raw.githubusercontent.com/openai/codex/main/docs/sandbox.md(引用 docs)

**Codex 3 种 Approval Modes**:
- **Suggest**(默认):只建议,不执行
- **Auto Edit**:自动批准文件编辑
- **Full Auto**:全自动(沙箱内)

**v7 映射**(详见 [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md)):

| Codex Mode | v7 Mode | 行为 |
|-----------|---------|------|
| Suggest | `v7 suggest` | 只建议 + 等待确认 |
| Auto Edit | `v7 auto-edit` | 自动文件编辑,其他询问 |
| Full Auto | `v7 auto` | 沙箱内全自动 |
| - | `v7 bypass`(v7 扩展) | 完全跳过权限(危险,需显式) |

### 2.3 Sandbox(沙箱)

来源:https://raw.githubusercontent.com/openai/codex/main/docs/sandbox.md(指向 docs/security)

Codex Sandbox:
- 操作系统级 sandbox(macOS seatbelt / Linux Landlock)
- 网络隔离
- 文件系统隔离

**v7 映射**:v7 Sandbox Adapter(详见 [62_SANDBOX.md](./62_SANDBOX.md))支持更多 backend:
- Docker
- Firecracker
- gVisor
- WASM
- E2B
- Daytone
- ...

### 2.4 Exec Policy(执行策略)

来源:https://raw.githubusercontent.com/openai/codex/main/docs/execpolicy.md

Codex 支持 `execpolicy.toml` 文件定义执行规则。

**Codex 示例**:
```toml
# .codex/execpolicy.toml
[[rule]]
prefix = "git status"
decision = "allow"

[[rule]]
prefix = "rm"
decision = "forbidden"
```

**v7 映射**:v7 Policy Engine(详见 [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md))更强大:
- 通配符匹配
- 上下文敏感(用户/路径/时间)
- 多级响应(allow/deny/warn/log)
- 与 Safety + Security + Reliability 集成

### 2.5 AGENTS.md

来源:https://raw.githubusercontent.com/openai/codex/main/docs/agents_md.md

**Codex 标准**:必须支持 AGENTS.md 项目级配置文件。

**v7 完整兼容**(详见 [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md)):
- 自动加载 AGENTS.md
- 与 CLAUDE.md merge
- 转 v7 Constraint

### 2.6 Skills

来源:https://raw.githubusercontent.com/openai/codex/main/docs/skills.md

**Codex Skills**:v7 通过 agentskills.io 兼容(详见 [51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md))。

### 2.7 Slash Commands

来源:https://raw.githubusercontent.com/openai/codex/main/docs/slash_commands.md

Codex 内置 slash commands。v7 自定义 slash commands 兼容。

### 2.8 Authentication

来源:https://raw.githubusercontent.com/openai/codex/main/docs/authentication.md

**Codex Auth**:
- ChatGPT 登录(Plus/Pro/Business/Edu/Enterprise)
- API key
- 高级配置(可选)

**v7 映射**:v7 兼容 OpenAI provider(通过 LiteLLM)+ ChatGPT OAuth。

### 2.9 Non-interactive Mode

来源:https://raw.githubusercontent.com/openai/codex/main/docs/exec.md

```bash
codex exec "explain this codebase to me"
```

**v7 映射**:v7 同:

```bash
v7 run "explain this codebase to me"
# 或
v7 exec "..."
```

### 2.10 Configuration

来源:https://raw.githubusercontent.com/openai/codex/main/docs/config.md + example-config.md

Codex 使用 `config.toml`,支持:
- `model` / `model_provider`
- `approval_mode`
- `sandbox_mode`
- `disable_sandbox`
- `mcp_servers`(MCP servers)
- 等等

**v7 映射**:v7 `config.yaml`(详见 [61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md)):
- 兼容 toml → yaml 转换(可自动)
- v7 字段更丰富(profile / supervisor / cost)

### 2.11 Hooks / Lifecycle Hooks

来源:Codex `config.md` - "Lifecycle hooks"

Codex 支持:
- `allow_managed_hooks_only`(强制 managed hooks)
- SessionStart / SessionEnd
- PreToolUse / PostToolUse
- Stop / Notification

**v7 映射**:完全兼容(详见 [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md))+ 35 个事件。

---

## 三、Codex 配置示例(真实数据)

### 3.1 完整 config.toml 示例

来源:https://raw.githubusercontent.com/openai/codex/main/docs/example-config.md + 文档引用

```toml
# ~/.codex/config.toml 或项目根 .codex/config.toml

# Model 配置
model = "gpt-5-codex"                              # 或 "gpt-5-codex-mini"
model_provider = "openai"                           # 或其他

# Approval mode
approval_mode = "suggest"                           # "suggest" | "auto-edit" | "full-auto"

# Sandbox
sandbox_mode = "workspace-write"                     # "read-only" | "workspace-write" | "danger-full-access"
disable_sandbox = false                              # 危险:设为 true 完全无沙箱

# Working directory
cwd = "/Users/me/projects/myapp"

# Notifications
notify = ["desktop"]                                  # ["desktop"] | ["sound"] | []

# Reasoning effort
model_reasoning_effort = "medium"                     # "minimal" | "low" | "medium" | "high"

# History
history = {
    persistence = "save-all",                         # "save-all" | "none"
    max_size = 1000,
}

# MCP servers
[mcp_servers.filesystem]
type = "stdio"
command = "npx"
args = ["-y", "@modelcontextprotocol/server-filesystem", "/Users/me/projects"]
```

### 3.2 Codex Approval 决策表

| Sandbox | Approval | Result |
|---------|----------|--------|
| read-only | suggest | Reject(只读不允许写) |
| workspace-write | suggest | Confirm + run in sandbox |
| workspace-write | auto-edit | Auto-approve edit, confirm others |
| workspace-write | full-auto | Auto-approve all |
| danger-full-access | suggest | Confirm + no sandbox |
| danger-full-access | full-auto | Auto-approve + no sandbox(危险) |

---

## 四、Codex 已知问题(来自 GitHub Issues,实时)

来源:https://api.github.com/repos/openai/codex/issues?state=all&per_page=20&sort=created&direction=desc

### 4.1 性能与资源问题

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #29369 | build_reqwest_client() 每次请求新建连接池 | 性能 / 网络 | v7 HTTP Client Pool 复用 |
| #29368 | TUI 在 await stall 时冻结(input/rendering dead, Esc 不响应) | 可靠性 | v7 TUI 异步 + 心跳 + 超时控制 |
| #29367 | optimize thread resume and fork | 性能 | v7 Resume 优化(详见 [15_TASK_LIFECYCLE.md](./15_TASK_LIFECYCLE.md)) |

### 4.2 状态与生命周期

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #29370 | Blocked goal does not transition back to active when user resumes | 状态管理 | v7 状态机严格转换 |
| #29363 | Cron worktree automations cannot discover Codex session/worktree creation | 集成 | v7 WorktreeCreate hook + Cron 集成 |

### 4.3 平台兼容性

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #29366 | Codex Desktop Windows: chats created from a saved project still show as "No chats" | UI | v7 unified inbox + persistent state |
| #29365 | Windows Desktop regression: apply_patch.bat calls inaccessible WindowsApps codex.exe | 安装 | v7 多平台统一安装 |
| #29364 | can't use codex in app browser | 集成 | v7 HTTP + WebSocket 完整支持 |
| #29361 | Codex Desktop crashes on resume: sends unsupported thread_tools feature | 兼容性 | v7 Capability 协商 + 优雅降级 |

### 4.4 模型与版本

| Issue # | 标题 | 影响 | v7 解决方案 |
|---------|------|------|-------------|
| #29362 | GPT 5.5 is the model selected but usage shows a lot of GPT 5.4 | 模型 | v7 Model Adapter + Capability 协商 |

### 4.5 v7 整体解决方案

针对 Codex 所有已知问题,v7 通过以下机制根本性解决:

```python
class V7SolutionsToCodexIssues:
    """v7 对 Codex 已知问题的解决方案。"""
    
    PERFORMANCE = {
        'http_pool_per_request': 'Connection pooling + keep-alive',
        'tui_freeze': 'Async TUI + heartbeat + timeout',
        'thread_resume': 'Optimized checkpoint resume',
    }
    
    STATE = {
        'goal_state_machine': 'Strict state chart + transition validation',
        'worktree_integration': 'Hook-based worktree + cron',
    }
    
    COMPATIBILITY = {
        'windows_install': 'Multi-platform unified installer',
        'browser_app': 'Native HTTP + WebSocket channels',
        'feature_negotiation': 'Capability negotiation with graceful degradation',
    }
    
    MODEL = {
        'model_routing': 'Model Router + capability detection',
    }
```

---

## 五、Codex → v7 完整能力映射

### 5.1 总览

| Codex 能力 | v7 实现 | 文档 |
|----------|---------|------|
| TUI | ✅ v7 TUI | - |
| Approval Modes(3) | ✅ v7 4 modes | [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) |
| Sandbox | ✅ 12 backend | [62_SANDBOX.md](./62_SANDBOX.md) |
| Exec Policy | ✅ v7 Policy Engine | [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) |
| AGENTS.md | ✅ 完整兼容 | [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) |
| Skills | ✅ 兼容 | [51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md) |
| Slash Commands | ✅ 兼容 | [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) |
| Auth(ChatGPT/API key) | ✅ 兼容 | [61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md) |
| Non-interactive | ✅ v7 exec | - |
| Config | ✅ 兼容 | [61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md) |
| MCP Servers | ✅ 兼容 | [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md) |
| Lifecycle Hooks | ✅ 兼容 + 扩展 | [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md) |
| History Persistence | ✅ | [40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) |
| Reasoning Effort | ✅ | [60_PROMPT_SYSTEM.md](./60_PROMPT_SYSTEM.md) |
| Notify(Desktop/Sound) | ✅ 17 channels | [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) |
| IDE 集成(VS Code/Cursor) | ⚠️ P2 Blueprint | - |
| Desktop App | ⚠️ P2 Blueprint | - |
| Web | ✅ | [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) |
| GitHub Action | ⚠️ P1 | - |

### 5.2 v7 严格大于 Codex 的能力

| 维度 | Codex | v7 |
|------|-------|-----|
| Sandbox backend | OS-native(seatbelt/Landlock) | **12 backend(Docker/Firecracker/gVisor/WASM/E2B...)** |
| 监督 | 无 | **Monitor-Actor Supervisor** |
| 自反思 | 隐式 | **元认知 + 反理性化** |
| 死锁检测 | 无 | **WFG + 银行家 + T-3** |
| 竞争解决 | 无 | **优先级继承 + T-4** |
| 多 Agent | 无 | **CNP + Auction + Consensus** |
| 形式化需求 | 无 | **Constraint Graph + I-8/I-12** |
| PMP | 无 | **WBS/RACI/Risk/Change first-class** |
| 7 形式化定理 | 无 | **T-1 ~ T-7** |
| 12 不变量 | 无 | **可机器验证** |
| Channel 数 | 有限 | **17 channel** |
| Hook 事件 | ~6 | **35 事件 + 6 类型 + Chain** |

---

## 六、v7 完整兼容 Codex

### 6.1 兼容性策略

```bash
# 1. 导入 Codex 配置
$ v7 import-codex /path/to/codex-project

Detected:
  - config.toml
  - AGENTS.md
  - .codex/execpolicy.toml
  - .codex/mcp_servers.toml

Converting to v7:
  - config.toml → .v7/settings.yaml
  - AGENTS.md → Constraint
  - execpolicy.toml → Policy rules
  - mcp_servers.toml → MCP Client config

Done. v7 project ready.
Run: v7 run
```

### 6.2 命令映射

| Codex 命令 | v7 命令 | 说明 |
|----------|---------|------|
| `codex` | `v7 run` | 启动 interactive session |
| `codex exec "..."` | `v7 exec "..."` | Non-interactive |
| `codex login` | `v7 auth login` | 登录 |
| `codex mcp add` | `v7 mcp add` | 添加 MCP server |
| `codex resume` | `v7 resume` | 恢复 session |

### 6.3 兼容层

```python
class CodexCompatibilityLayer:
    """v7 Codex 兼容层。"""
    
    async def translate_config(
        self,
        codex_config_toml: dict,
    ) -> dict:
        """Codex config.toml → v7 settings.yaml。"""
        
        v7_config = {}
        
        # Model
        v7_config['model'] = {
            'primary': codex_config_toml.get('model'),
            'provider': codex_config_toml.get('model_provider'),
        }
        
        # Approval mode
        approval_mode_map = {
            'suggest': 'suggest',
            'auto-edit': 'auto_edit',
            'full-auto': 'auto',
        }
        v7_config['approval_mode'] = approval_mode_map.get(
            codex_config_toml.get('approval_mode'),
            'suggest',
        )
        
        # Sandbox mode
        sandbox_map = {
            'read-only': 'read_only',
            'workspace-write': 'workspace_write',
            'danger-full-access': 'danger_full',
        }
        v7_config['sandbox'] = {
            'mode': sandbox_map.get(codex_config_toml.get('sandbox_mode')),
        }
        
        # MCP servers
        v7_config['mcp_servers'] = codex_config_toml.get('mcp_servers', {})
        
        # History
        v7_config['memory'] = {
            'persistence': codex_config_toml.get('history', {}).get('persistence', 'save-all'),
        }
        
        return v7_config
```

---

## 七、v7 必须达到的能力(完整列表)

### 7.1 必须 100% 覆盖 Codex

| 能力 | 优先级 | 文档 |
|------|--------|------|
| TUI(交互式) | P0 | - |
| 3 种 Approval Modes | P0 | [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) |
| Sandbox(workspace-write 等) | P0 | [62_SANDBOX.md](./62_SANDBOX.md) |
| Exec Policy(.toml) | P0 | [81_SAFETY_ENGINEERING.md](./81_SAFETY_ENGINEERING.md) |
| AGENTS.md | P0 | [132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) |
| Non-interactive exec | P0 | - |
| Config.toml 兼容 | P0 | [61_HARNESS_ENGINEERING.md](./61_HARNESS_ENGINEERING.md) |
| MCP Servers | P0 | [52_MCP_INTEGRATION.md](./52_MCP_INTEGRATION.md) |
| Lifecycle Hooks | P0 | [133_HOOKS_COMPATIBILITY.md](./133_HOOKS_COMPATIBILITY.md) |
| History Persistence | P0 | [40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) |
| Reasoning Effort 配置 | P0 | [60_PROMPT_SYSTEM.md](./60_PROMPT_SYSTEM.md) |
| Auth(ChatGPT/API key) | P0 | - |
| Slash Commands | P0 | [92_HUMAN_CHANNELS.md](./92_HUMAN_CHANNELS.md) |
| Skills | P0 | [51_SKILL_SYSTEM.md](./51_SKILL_SYSTEM.md) |

### 7.2 必须超越 Codex

| 能力 | v7 超越点 |
|------|----------|
| Sandbox backend | 12 种(Codex 仅 OS-native) |
| 多 Agent | 6 机制(Codex 无) |
| 监督 | Supervisor 强制(Codex 无) |
| 自反思 | 元认知循环(Codex 无) |
| 形式化 | 12 不变量 + 7 定理(Codex 无) |
| 死锁/竞争 | 算法保证(Codex 无) |
| 跨 session | Belief Store + Identity(Codex 有限) |
| Channel | 17 种(Codex 有限) |
| Hook | 35 事件(Codex ~6) |
| 错误处理 | 50+ 类(Codex 有限) |
| Project Management | WBS/RACI(Codex 无) |
| Safety | SafetyCheck + Multi-layer(Codex 有限) |

---

## 八、案例研究

### 8.1 案例:Codex 项目迁移到 v7

```
原 Codex 项目:
/home/dev/codex-project/
├── config.toml
├── AGENTS.md
└── .codex/
    ├── execpolicy.toml
    └── mcp_servers/
        └── github.toml

迁移后:
/home/dev/codex-project/
├── AGENTS.md(保持)
├── CLAUDE.md(自动生成)
├── .v7/
│   ├── settings.yaml(从 config.toml)
│   ├── policies/
│   │   └── exec.yaml(从 execpolicy.toml)
│   ├── mcp_servers.yaml(从 mcp_servers/)
│   └── profiles/
│       └── default.yaml
```

### 8.2 案例:Approval Mode 对比

```
Codex 流程:
1. codex run "deploy"
2. Codex 检测 → approval_mode = suggest
3. 显示:"Approve deploy? [Y/n]"
4. 用户 Y → 执行

v7 流程:
1. v7 run "deploy"
2. v7 Policy Engine 评估
3. 检查 I-11 (production access → critical)
4. Supervisor 介入
5. 显示:"Production write requires approval + reason"
6. 用户批准 + Supervisor 验证 → 执行
7. 记录到 audit log

v7 更安全 + 更可审计
```

---

## 九、与其他不变量集成

| 不变量 | Codex 兼容 关系 |
|--------|---------------|
| I-7 Structured Errors | Codex error → V7Error |
| I-4 Cache Sacred | 兼容 Codex prompt cache |
| I-6 OTel | Codex call 自动 emit span |
| I-11 Race-safe | Codex concurrent → Priority Inheritance |

---

## 十、反思

**反思 1**:Codex 的 Rust TUI 优势
- 性能好
- v7 TUI 用 Python 可能有性能差距
- 缓解:v7 TUI 异步化 + caching

**反思 2**:Codex 的 OS-native sandbox
- 更轻量
- v7 用 Docker 更重但更通用

**反思 3**:Codex 简洁哲学
- Codex 配置文件较少
- v7 配置丰富,但提供 wizard

**反思 4**:ChatGPT 集成
- Codex 默认登录 ChatGPT
- v7 默认 Anthropic,OpenAI 可选

---

> **下一篇**:[150_V7_VS_CLAUDE_CODE_VS_CODEX.md](./150_V7_VS_CLAUDE_CODE_VS_CODEX.md) — v7 vs Claude Code vs Codex 综合对比