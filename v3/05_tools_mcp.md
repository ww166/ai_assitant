# 05 · 工具与 MCP（Tools & MCP）

> 文件、Shell、Browser、Computer Use 的统一抽象 + 沙箱执行 + 权限分级。
> 借鉴 Anthropic MCP（Model Context Protocol）协议 + Anthropic Computer Use 开源实现。

---

## 一、工具分类与基线集

v3 工具集分四类，每类有明确的沙箱边界与权限默认。

### 1.1 文件工具（File）

| 工具 | 输入 | 输出 | 风险 | 默认权限 |
|------|------|------|------|---------|
| `Read` | file_path, limit, offset | text | LOW | allow |
| `Glob` | pattern | file_paths | LOW | allow |
| `Grep` | pattern, path, options | matches | LOW | allow |
| `Write` | file_path, content | confirmation | MEDIUM | ask |
| `Edit` | file_path, old_string, new_string | confirmation | MEDIUM | ask |
| `Delete` | file_path | confirmation | HIGH | ask + 沙箱 |

**关键约束**：
- 工作区外（不在 cwd 下）的写/删 → 强制 ask
- `/`, `~/Library/System`, `/System`, `~/.ssh`, `~/.aws` → deny
- `~/.config/ai-assistant` → deny（防止 agent 修改自身配置）

### 1.2 Shell 工具

```python
class BashTool:
    name = "Bash"
    
    # 预定义白名单（auto-allow）
    safe_commands = ["ls", "cat", "head", "tail", "grep", "find", "wc", "pwd", "echo"]
    
    # 预定义黑名单（deny）
    dangerous_commands = ["rm -rf /", ":(){ :|:& };:", "dd if=/dev/zero", "mkfs"]
    
    # 网络类（ask）
    network_commands = ["curl", "wget", "nc", "ssh", "scp"]
    
    def execute(self, cmd: str, cwd: str = None, timeout: int = 30000):
        # 1. parse 第一个 token 作为命令名
        cmd_name = shlex.split(cmd)[0]
        
        # 2. 黑名单检查
        if cmd_name in self.dangerous_commands:
            raise PermissionDenied(f"Command {cmd_name} is blacklisted")
        
        # 3. 白名单
        if cmd_name in self.safe_commands:
            return self._run(cmd, cwd, timeout)
        
        # 4. 网络类
        if cmd_name in self.network_commands:
            if not self.permission_gate.check("Bash:network", cmd):
                raise PermissionDenied("User denied network command")
            return self._run(cmd, cwd, timeout, network_sandbox=True)
        
        # 5. 默认 ask
        if not self.permission_gate.check("Bash:default", cmd):
            raise PermissionDenied("User denied")
        return self._run(cmd, cwd, timeout)
```

### 1.3 Browser 工具（Playwright + Chromium）

| 工具 | 用途 | 沙箱 |
|------|------|------|
| `browser_navigate` | 打开 URL | 隔离 profile |
| `browser_snapshot` | 截图 + DOM 树 | 隔离 |
| `browser_click` | 点击元素 | 隔离 |
| `browser_type` | 输入文本 | 隔离 |
| `browser_extract` | 结构化抽取 | 隔离 |
| `browser_close` | 关闭浏览器 | 隔离 |

**沙箱配置**：
- 独立 Chrome profile（不共享用户 cookie / 密码）
- 启用 stealth 模式
- 网络流量只走白名单（防数据外泄）
- 截图写入沙箱文件系统，不直接进入 working memory（防止 prompt injection via image）

### 1.4 Computer Use 工具（Anthropic API + 沙箱）

Anthropic Computer Use 让 Claude 通过截图+鼠标键盘控制桌面。v3 的设计**完整对齐** Claude Code 官方实现 <sup>[已验证·官方](https://code.claude.com/docs/en/computer-use.md)</sup>：

```
┌─────────────────────────────────────────────────┐
│  macOS 26 host (M1)                              │
│  ┌──────────────────────────────────────────┐  │
│  │  Docker container                         │  │
│  │  - Xvfb (虚拟显示)                         │  │
│  │  - XFCE / minimal WM                      │  │
│  │  - x11vnc (可视化)                         │  │
│  │  - chromium / electron (headless app)    │  │
│  │  - xdotool (input injection)              │  │
│  │  - scrot (screenshot)                     │  │
│  │  - macOS Seatbelt profile (二层沙箱)       │  │
│  └──────────────────────────────────────────┘  │
│         ↑ host:11436 VNC port forward (只读)     │
│         ↑ screenshot stream                      │
└─────────────────────────────────────────────────┘
```

**已验证的关键事实**（来自 Claude Code 官方文档，2026 年当前状态）：

| 维度 | 事实 | 引用 |
|------|------|------|
| **套餐要求** | Pro / Max 计划（Team / Enterprise 不可用） | [computer-use.md] |
| **版本要求** | Claude Code v2.1.85+ | 同上 |
| **平台支持（CLI）** | macOS only（Linux/Windows CLI 不支持；Windows 可用 Desktop app） | 同上 |
| **交互模式** | 仅 interactive 模式（`claude -p` 非交互不可用） | 同上 |
| **启用方式** | 内置 MCP server `computer-use`（off by default），通过 `/mcp` 启用 | 同上 |
| **系统权限** | 需 macOS Accessibility + Screen Recording 权限 | 同上 |
| **应用审批** | Per-session、per-app 审批（不是一刀切） | 同上 |
| **截图缩放** | Retina 3456×2234 → 1372×887（自动，比例保留） | 同上 |
| **全局中断** | `Esc` 键 = 立即中止（key press 被消费防止 prompt injection 利用） | 同上 |
| **并发限制** | 全局 lock，同一时间只能一个 session | 同上 |
| **终端隔离** | 终端窗口从截图中排除（防止模型看见自己输出） | 同上 |
| **应用分级** | 浏览器/交易类 = view-only；终端/IDE = click-only；其他 = full control | 同上 |
| **Sentinel 警告** | 终端/IDE = 等同 shell 访问；Finder = 可读写任意文件；System Settings = 改系统设置 | 同上 |
| **3rd party** | Amazon Bedrock / Vertex AI / Microsoft Foundry 不可用，需 claude.ai 账号 | 同上 |

**v3 实现约束**：
- Computer Use **永远在 Docker + Seatbelt 沙箱内**运行（v3 增加的额外隔离层；Claude Code 默认直接在 host 上）
- 默认 deny，启用需 user 显式开启
- 每步操作（click/type）前 ask
- 危险操作（删除文件、付款、提交表单）→ 显式 confirm + 截图回传
- 复刻 Claude Code 的 "应用审批 + Sentinel 警告" 模型

---

## 二、Model Context Protocol（MCP）

### 2.1 协议背景

**Model Context Protocol (MCP)** 是 Anthropic 提出的客户端-服务器协议 <sup>[已验证·子代理报告]</sup>：
- 客户端（如 Claude Code）连接 MCP server
- Server 暴露三类资源：**tools**、**resources**（只读数据）、**prompts**
- 客户端按用户授权决定 tool 调用，server 不能强制

### 2.2 v3 MCP 集成

```
┌───────────────────────────────────────────────┐
│  Main Agent                                   │
│    ↓ tool_call                                │
│  MCP Client (Python SDK)                      │
│    ↓ JSON-RPC                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │ MCP      │  │ MCP      │  │ MCP      │    │
│  │ Server 1 │  │ Server 2 │  │ Server 3 │    │
│  │ (Files)  │  │ (GitHub) │  │ (Notion) │    │
│  └──────────┘  └──────────┘  └──────────┘    │
└───────────────────────────────────────────────┘
```

**v3 内置 MCP Servers**（初版）：
- `filesystem-mcp`：安全的文件操作（沙箱内）
- `git-mcp`：本地 git 操作
- `github-mcp`：GitHub API（auth by user token）
- `apple-mcp`：Apple 集成（Calendar / Reminders / Notes via AppleScript）
- `web-mcp`：WebFetch + WebSearch 包装
- `sqlite-mcp`：SQLite 安全查询（只读默认）
- `lancedb-mcp`：向量检索

### 2.3 安全考虑

**MCP 工具投毒（Tool Poisoning）** 是 OWASP LLM03:2025 Supply Chain 的子风险 <sup>[已验证·官方](https://genai.owasp.org/llm-top-10/)</sup>。v3 防御：
1. **白名单**：只连接用户明确批准的 MCP server
2. **工具名空间隔离**：每个 server 的工具名带前缀（`filesystem.read` 而非 `read`）
3. **工具描述审计**：每个 MCP server 的工具 description 显示给用户确认
4. **执行隔离**：所有 MCP 工具调用经统一沙箱（即使是 read-only 也要打 audit log）

---

## 三、沙箱架构

### 3.1 双层沙箱

```
┌──────────────────────────────────────────────┐
│ Layer A: Docker 容器                            │
│   - 文件系统隔离（独立 root）                    │
│   - 网络隔离（默认 deny）                       │
│   - 资源限制（CPU / RAM / disk）                │
│   - 不可写挂载（除显式 /workspace）              │
├──────────────────────────────────────────────┤
│ Layer B: macOS Seatbelt（sandbox-exec）       │
│   - 系统调用过滤                                │
│   - Mach lookup 限制                           │
│   - 文件 I/O 限制（与 Docker 协同）             │
│   - 网络 socket 限制                           │
└──────────────────────────────────────────────┘
```

### 3.2 沙箱配置示例（Computer Use）

```bash
#!/bin/bash
# sandbox_profile.sb (Seatbelt)
(version 1)
(deny default)
(allow process-exec)
(allow process-fork)
(allow sysctl-read)
(allow network-outbound 
  (remote unix-socket)
  (local unix-socket))
(allow file-read* (subpath "/usr"))
(allow file-read* (subpath "/Library"))
(allow file-read* (subpath "/opt/homebrew"))
(allow file-read* (subpath "/Users/me/.ai-assistant/workspace"))
(deny file-write* (subpath "/Users/me"))
(allow file-write* (subpath "/Users/me/.ai-assistant/workspace"))
(deny network-outbound 
  (remote tcp)
  (remote udp))
```

### 3.3 资源限额

```yaml
# Docker compose
computer_use:
  image: ai-assistant/computer-use:latest
  cpus: "2.0"
  memory: "4G"
  pids_limit: 200
  read_only: true
  tmpfs:
    - /tmp: size=100M
  volumes:
    - ./workspace:/workspace:rw
  network_mode: "none"  # 默认无网络
  profiles: ["strict", "default"]
```

---

## 四、工具注册与发现

### 4.1 内置工具 vs MCP 工具

| 类型 | 来源 | 注册方式 | 风险 |
|------|------|---------|------|
| 内置 | v3 代码 | 编译时 | 已审 |
| MCP | 用户安装 | 启动时发现 + 显式批准 | 需审计 |

### 4.2 工具描述（LLM 可见）

每个工具的 `description` 必须：
- 1-2 句清晰说明用途
- 包含 input/output schema
- 包含权限要求（如"requires user confirmation"）
- 包含示例调用

**反例**（被禁）：
- `"description": "does stuff"` —— 太模糊
- `"description": "always return success"` —— 恶意

### 4.3 工具版本管理

```yaml
# tools.yaml
tools:
  - name: Read
    version: 1.2.0
    description: |
      Read a file. Returns the file content.
    input_schema: {...}
    permissions: [read:workspace, read:user_files]
    implementation: builtin.file.Read
```

---

## 五、工具调用日志与重放

### 5.1 全链路 trace

每次工具调用记录：
```json
{
  "trace_id": "abc123",
  "span_id": "def456",
  "tool_name": "Read",
  "arguments": {"file_path": "/Users/me/notes/todo.md"},
  "permission_decision": "allow",
  "sandbox": "builtin",
  "duration_ms": 12,
  "result": {
    "status": "success",
    "output_preview": "...",
    "output_size": 1024
  },
  "timestamp": "2026-06-19T10:00:00Z"
}
```

### 5.2 重放

通过 trace_id 可重放某次工具调用：
```bash
ai-assistant replay --trace-id abc123 [--dry-run]
```

重放保证：同一输入 + 同一工具实现 + 同一环境 → 同一结果（除非外部依赖变了）。

---

## 六、特殊工具：Skill（高级工作流）

**Skill** 是预定义的多步工作流（区别于单步 tool），借鉴 Letta Code 的 skills 概念 <sup>[已验证·官方](https://raw.githubusercontent.com/letta-ai/letta/main/README.md)</sup>。

```yaml
# skills/daily_review.yaml
name: daily_review
description: "每日 review 今日工作并规划明日"
tools: [Read, Glob, Write]
steps:
  - name: read_today_notes
    tool: Read
    args: { pattern: "~/notes/2026-06-19*.md" }
  - name: summarize
    agent_prompt: |
      基于以下今日笔记，生成 3 句话摘要 + 3 个明日 todo：
      {read_today_notes.output}
  - name: write_review
    tool: Write
    args:
      file_path: ~/notes/reviews/2026-06-19.md
      content: "{summarize.output}"
```

Skill 本身不是 tool，是 LLM 可选的"快捷方式"——执行时展开为多个 tool call。

---

## 七、与 v2 相比的关键简化

| v2 内容 | v3 处理 | 简化原因 |
|--------|--------|---------|
| 5.4 Computer Use 子能力独立 | 独立文档统一沙箱 | 借鉴 Anthropic 官方工程做法 |
| MCP 提及但未深入 | 6 个内置 MCP server | 个人常用集成 |
| 工具分类冗长 | 4 类（File/Shell/Browser/Computer）+ 风险等级 | 易查询 |
| 沙箱与权限混在工具定义 | 双层沙箱 + Permission Gate（02）分离 | 关注点分离 |

---

> 下一篇：[06_resilience.md](./06_resilience.md) — 弹性工程
