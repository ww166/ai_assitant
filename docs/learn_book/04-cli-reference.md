# 04 · CLI 完全手册

> 入口:`packages/v7-cli/src/v7_cli/main.py`(用 Typer 构建)
> 命令实现:`packages/v7-cli/src/v7_cli/commands/extra.py`
> 顶层的 `run / chat / status / serve` 在 `main.py`,其余子命令走 `extra.py` 里的函数,通过 `app.command(name=...)` 注册。

---

## 总览

```bash
uv run v7 --help
# Usage: v7 [OPTIONS] COMMAND [ARGS]...
#
# Commands:
#   run          运行一个 Goal
#   chat         交互式 chat
#   status       显示 v7 状态
#   serve        启动 v7 HTTP server
#   init         初始化 v7 工作目录
#   logs         查看 v7 日志
#   config       查看/修改配置
#   skills       Skill 管理
#   mcp          MCP server 管理
#   auth         认证管理
#   blueprints   Blueprint 管理
#   import-cc    导入 Claude Code 配置
#   exec         执行代码片段
```

下面按"用得最多的先后"逐个说。

---

## `v7 run` — 跑一个 Goal

```bash
uv run v7 run --goal "把 README 翻译成英文" --budget 2.0
```

| 选项 | 默认 | 说明 |
|---|---|---|
| `--goal` / `-g` | 必填 | Goal 描述 |
| `--model` / `-m` | `anthropic/claude-sonnet-4-6` | 模型(走 LiteLLM 命名约定) |
| `--budget` / `-b` | `10.0` | 单 Goal 成本上限(USD) |

**实现**:`main.py:39-48`,目前是 echo stub,完整实现在 `v7-core/kernel/runner.py`(本手册不展开)。

## `v7 chat` — 交互式会话

```bash
uv run v7 chat                  # 交互模式
uv run v7 chat --no-interactive  # 一次性 stdin/stdout
```

**实现**:`main.py:51-56`,目前 stub。

## `v7 status`

```bash
uv run v7 status
# Version: 7.0.0
# Packages: 10/10
# Tests: 394+
# Status: healthy
```

**实现**:`main.py:59-66`,数字是硬编码;真实状态以 `helm/v7/values.yaml` 部署的实例为准。

## `v7 serve` — 启动 HTTP 服务

```bash
uv run v7 serve --host 0.0.0.0 --port 8080
```

| 选项 | 默认 | 说明 |
|---|---|---|
| `--host` | `0.0.0.0` | 监听地址 |
| `--port` | `8080` | 监听端口 |

**实现**:`main.py:69-81`,内部用 `uvicorn.run(create_app(), ...)` 起 FastAPI。

`create_app()` 来自 `packages/v7-channels/src/v7_channels/http_server.py`,暴露的 endpoint:

| 路径 | 方法 | 作用 |
|---|---|---|
| `/health/live` | GET | 存活探针(K8s livenessProbe) |
| `/health/ready` | GET | 就绪探针(K8s readinessProbe) |
| `/v1/run` | POST | 提交一个 Goal |
| `/v1/goals/{goal_id}` | GET | 查询 Goal 状态 |
| `/v1/metrics` | GET | JSON 仪表盘数据(给前端) |
| `/metrics` | GET | Prometheus exposition 格式 |

**端口约定**(来自 `helm/v7/values.yaml`):
- `service.port: 8080` — HTTP API
- `service.metricsPort: 9090` — Prometheus 抓取
- `service.healthPort: 8081` — 健康探针

容器内三个端口都开,生产里 Service 也会暴露这 3 个 named port,见 [11 · Helm 部署](11-helm-deployment.md)。

## `v7 init` — 初始化工作目录

```bash
uv run v7 init
uv run v7 init --path ./my-project --profile general-purpose
```

**实现**:`commands/extra.py:10-44`,在目标目录下创建:

```
.v7/
├── settings.json     # 配置(primary/fallback 模型、persistence、hooks)
├── skills/           # Skill 集合目录
│   └── README.md
└── blueprints/       # Blueprint 模板目录
```

生成的 `settings.json` 字段:

```json
{
  "version": "7.0.0",
  "profile": "general-purpose",
  "model": {
    "primary": "anthropic/claude-sonnet-4-6",
    "fallback": "anthropic/claude-haiku-4-5"
  },
  "memory": {"backend": "v7-local"},
  "persistence": {"backend": "sqlite", "path": ".v7/db.sqlite"},
  "hooks": {
    "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo pre-tool"}]}]
  }
}
```

**改 model**:`v7 config --set model.primary --value "anthropic/claude-opus-4-8"`

## `v7 logs` — 看日志

```bash
uv run v7 logs --lines 100
uv run v7 logs --follow    # tail
```

读 `.v7/v7.log`,见 `commands/extra.py:47-66`。生产环境用 `kubectl logs`。

## `v7 config` — 配置管理

```bash
uv run v7 config --show                                # 打印整个 settings.json
uv run v7 config --set model.primary --value "anthropic/claude-haiku-4-5"   # 改字段
```

**实现**:`commands/extra.py:68-97`,只支持一层 `.` 路径(比如 `model.primary`)。深层嵌套需要编辑 `.v7/settings.json` 本身。

## `v7 skills` — Skill 管理

```bash
uv run v7 skills list
uv run v7 skills add <name> --from <path>
uv run v7 skills remove <name>
```

**实现**:`commands/extra.py:100-123`。

## `v7 mcp` — MCP server 管理

```bash
uv run v7 mcp list
uv run v7 mcp start <server-name>
uv run v7 mcp stop <server-name>
```

**实现**:`commands/extra.py:126-152`。MCP server 注册表在 `packages/v7-services/src/v7_services/mcp/manager.py`。

## `v7 auth` — 认证管理

```bash
uv run v7 auth login
uv run v7 auth logout
uv run v7 auth status
```

**实现**:`commands/extra.py:155-181`。

## `v7 blueprints` — Blueprint 模板

```bash
uv run v7 blueprints list
uv run v7 blueprints apply <blueprint-name>
uv run v7 blueprints create <name>
```

**实现**:`commands/extra.py:184-205`。

## `v7 import-cc` — 导入 Claude Code 配置

```bash
uv run v7 import-cc --source ~/.claude --target ./.v7
```

**实现**:`commands/extra.py:208-238`,从 Claude Code 的 `~/.claude/` 目录导入 Skill、MCP server 配置、hooks 到 `.v7/`。

## `v7 exec` — 执行代码片段

```bash
uv run v7 exec --code "print(1+1)"
uv run v7 exec --file script.py
```

**实现**:`commands/extra.py:241-260`。

---

## 退出码

| 退出码 | 含义 |
|---|---|
| 0 | 成功 |
| 1 | 通用错误(看 stderr) |
| 64 | 用法错误(Typer 自动) |
| 65 | 数据错误 |
| 66 | 不能打开输入 |
| 73 | 不能创建输出 |
| 78 | 配置错误(比如未 `v7 init`) |
| 130 | Ctrl+C |

## 把 v7 当 SDK 嵌入你自己的 Python 代码

不需要走 CLI,直接 import 即可:

```python
from v7_cli import app                # Typer app
from v7_channels import create_app    # FastAPI app
from v7_core.runtime import KernelRuntime
from v7_cognition.memory import SixLayerMemory
from v7_services.orchestration import TaskScheduler
```

详细 API 见各包 `src/v7_*/__init__.py` 的 `__all__`。
