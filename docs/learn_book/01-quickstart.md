# 01 · 快速开始

> 5 分钟内,从 `git clone` 到跑通一个 Goal。

---

## 0. 前置依赖

仓库根目录的 `pyproject.toml` 显式要求 `requires-python = ">=3.11,<3.14"`,所有 workspace 成员都使用 `uv` 管理依赖。

```bash
# 必须有
python3 --version    # >= 3.11
uv --version         # 任意最新即可
git --version

# 可选(部署时才有)
kubectl version --client
helm version
kustomize version
```

> 安装 `uv`:`curl -LsSf https://astral.sh/uv/install.sh | sh`(参见 `README.md` 第 26 行)。

## 1. 克隆与同步

```bash
git clone <repo-url> v7
cd v7

# 同步所有 workspace 包(约 30s)
uv sync
```

`uv sync` 会自动:
- 创建 `.venv/`(本仓库已 checkin 一份,可直接复用)
- 安装所有 10 个 workspace 成员及其依赖
- 注册 `v7` console script(对应 `pyproject.toml` [project.scripts])

**为什么不用 `pip install -r requirements.txt`?** 因为仓库是 **uv monorepo**(`pyproject.toml` 中 `[tool.uv.workspace]` 列了 10 个成员),`uv` 才能正确处理 workspace 内部的 `v7-shared >= 7.0.0` 引用,`pip` 会把每个包都从 PyPI 拉一遍。

## 2. 跑一遍"健康检查四件套"

仓库根目录的 `Makefile` 第 1 行已经把这四件事打包成 `test` 目标,先跑一次确保本地环境干净:

```bash
# 等价于手动跑下面这 4 条
make test

# 或拆开看每一步的输出
make lint           # ruff check + ruff format --check
make type-check     # mypy strict(只对 v7-shared / v7-infra / v7-testing)
make test-unit      # pytest packages/*/tests/unit -m unit
make coverage       # 同上 + 覆盖率,要求 >= 80%
```

或者直接跑 `bash scripts/test.sh`(`scripts/test.sh` 第 7-21 行就是上述 4 步的串行版)。

> **注意**:`Makefile` 的 `type-check` 目标目前只覆盖 3 个包(`v7-shared`、`v7-infra`、`v7-testing`),这是因为 `mypy` 在 `v7-core` 等含 Pydantic 重度泛型的包上还需要分阶段开启,见 [06 · 运行时内核](06-runtime-internals.md) 的"为什么不是全包 strict"。

## 3. 看一眼 v7 状态

CLI 入口在 `packages/v7-cli/src/v7_cli/main.py`,所有子命令通过 `app.command(...)` 注册。

```bash
# 当前 v7 状态(健康度 / 版本 / 包 / 测试数)
uv run v7 status
#   v7 Status:
#     Version: 7.0.0
#     Packages: 10/10
#     Tests: 394+
#     Status: healthy

# 看完整帮助
uv run v7 --help
```

## 4. 初始化一个工作目录

`v7 init` 在当前目录创建 `.v7/`(配置文件 + skills 目录 + blueprints 目录),这是 v7 运行时读写 SQLite / 日志 / Skill 集合的根:

```bash
mkdir demo && cd demo
uv run v7 init --path . --profile general-purpose
# Initialized v7 in ./.v7/
# Created: settings.json, skills/, blueprints/

ls -la .v7/
# settings.json  skills/  blueprints/
```

`settings.json` 内容由 `commands/extra.py::init` 生成(第 21-33 行),可以编辑:
- `model.primary` / `model.fallback` —— 替换成你自己的 LLM 模型
- `persistence.path` —— SQLite 文件位置
- `hooks.PreToolUse` —— PreToolUse Hook 链,默认带一个 echo 例子

## 5. 跑第一个 Goal

```bash
# 启动 HTTP server(后台)
uv run v7 serve --host 127.0.0.1 --port 8080 &
sleep 3

# 看健康探针
curl -s http://127.0.0.1:8080/health/live | jq
curl -s http://127.0.0.1:8080/health/ready | jq

# 跑一个 Goal
uv run v7 run --goal "写一个 Python 快速排序" --budget 1.0
# Running goal: 写一个 Python 快速排序
# Model: anthropic/claude-sonnet-4-6
# Budget: $1.0
```

或者直接走 HTTP API:

```bash
curl -s -X POST http://127.0.0.1:8080/v1/run \
  -H 'content-type: application/json' \
  -d '{"description": "demo goal"}' | jq
# { "status": "accepted", "goal_id": "goal_demo_001" }

curl -s http://127.0.0.1:8080/v1/goals/goal_demo_001 | jq
# { "goal_id": "goal_demo_001", "status": "completed" }
```

## 6. 看 Prometheus 指标

Helm chart 的 `values.yaml` 在端口 `9090`(`service.metricsPort`)暴露 `/metrics`,本地可以直接 curl:

```bash
curl -s http://127.0.0.1:9090/metrics | head -20
# # HELP v7_http_requests_total Total HTTP requests, labelled by status, endpoint, method
# # TYPE v7_http_requests_total counter
# # HELP v7_llm_tokens_total Total LLM tokens consumed, labelled by model
# # TYPE v7_llm_tokens_total counter
# ...
```

> 完整的指标列表(20+ 个)见 [13 · 可观测性](13-observability.md)。所有指标在 `packages/v7-channels/src/v7_channels/metrics.py` 注册,Histogram bucket 显式覆盖 0~60s,所以 P99 30s 的 SLO 是可测的。

## 7. 跑混沌实验(可选)

```bash
# 需要先有 k8s 集群 + chaos-mesh
export V7_ENDPOINT=https://v7.example.com
bash scripts/chaos_test.sh partition    # 单跑网络分区场景
bash scripts/chaos_test.sh all         # 跑全部 4 个场景
```

详见 [15 · 混沌工程](15-chaos-engineering.md)。

## 5 分钟流程图

```
git clone ──► uv sync ──► make test ──► uv run v7 status
                                              │
                       ┌──────────────────────┼──────────────────────┐
                       ▼                      ▼                      ▼
                 uv run v7 init        uv run v7 serve         uv run v7 run
                 (创建 .v7/)           (HTTP server)           (单次 Goal)
                                              │
                                              ▼
                                    curl :9090/metrics
                                    (Prometheus exposition)
```

## 必看文件清单

| 文件 | 用途 |
|---|---|
| `Makefile` | 5 个核心 target:test / lint / type-check / coverage / run |
| `pyproject.toml` | uv workspace 入口,看 [tool.uv.workspace] 了解 10 个成员 |
| `README.md` | 一句话定义 + 项目结构图 |
| `PROGRESS.md` | 7 个 Phase 的完成度 |
| `CHANGELOG.md` | 版本历史 |
| `scripts/test.sh` | 一键测试脚本(等价于 `make test`) |
| `packages/v7-cli/src/v7_cli/main.py` | CLI 入口,所有子命令 |
