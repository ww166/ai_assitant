# v7 · Industrial-grade AI Agent System

> v7 = 形式化方法 + 工业级项目管理 + 形式化多 Agent 协议构建的 AI 任务执行系统

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](.python-version)
[![uv](https://img.shields.io/badge/uv-managed-blueviolet.svg)](https://github.com/astral-sh/uv)

## 一句话定义

**v7** 是一个基于形式化方法、工业级项目管理、形式化多 Agent 协议的工业级 AI Agent 系统,根本性解决需求理解偏差、约束遗忘、死锁、竞争、监督不足等结构性问题,具有可验证、可推理、可证明的特性。

## 设计文档

完整设计文档见 [`v7/`](./v7/) 目录(80+ 篇,20MB+)。

## 实现方案

完整的实现方案(架构 + 任务拆分 + 分阶段上线)见 [`v7_impl/`](./v7_impl/) 目录(13 篇)。

## 快速开始

### 1. 环境要求

- Python 3.11+
- [uv](https://github.com/astral-sh/uv)(Astral 出品的极速 Python 包管理器)

### 2. 安装

```bash
# 克隆仓库
git clone https://github.com/v7-org/v7.git
cd v7

# 同步依赖(自动安装所有 workspace 成员包)
uv sync
```

### 3. 验证

```bash
# 跑所有 workspace 的单元测试
uv run pytest packages/*/tests/unit -m unit

# 类型检查
uv run mypy packages/

# 代码风格
uv run ruff check .
uv run ruff format --check .
```

### 4. 第一个任务

参见 [`v7_impl/11_IMPLEMENTATION_TASKS.md`](./v7_impl/11_IMPLEMENTATION_TASKS.md) 从 **V7-SHARED-P0-001** 开始执行。

## 项目结构

```
v7/
├── packages/                    # Monorepo workspace(uv workspaces)
│   ├── v7-shared/              # 横切关注点(IDs/Errors/Config/Logging)
│   ├── v7-core/                # 微内核 + 8 原语 + Runtime + Supervisor
│   ├── v7-agents/              # Agent Profile + Workflow + Subagent
│   ├── v7-cognition/           # 6 层记忆 + Context + Constraint + Belief + Intent + KG
│   ├── v7-services/            # 任务编排 + 多 Agent 协议 + Hooks + PMP + Safety/Security/Quality
│   ├── v7-infra/               # 5 个 Adapter(Persistence/Sandbox/Vector/Graph/Secrets/Observability)
│   ├── v7-channels/            # 17 通道(CLI/HTTP/WebSocket/Slack/Telegram/...)
│   ├── v7-cli/                 # CLI/TUI 入口(Typer + Textual)
│   ├── v7-testing/             # 独立测试工具包
│   └── v7-benchmarks/          # 性能基准
├── v7/                          # 设计文档(80+ 篇,**已完成**)
├── v7_impl/                     # 实现方案(13 篇)
├── pyproject.toml               # uv workspace 配置
└── README.md                    # 本文件
```

## 核心能力

- **需求形式化**:Constraint Graph + I-12 强制传播 + T-2 漂移检测
- **12 条不变量**:I-1 ~ I-12,每个 kernel 步骤强制检查
- **8 原语**:Goal / Plan / Action / Observation / Belief / Value / Request / Constraint / Contract
- **6 层记忆**:L0 Conversation / L1 Session / L2 Project / L3 Individual / L4 Company / L5 Domain
- **35 Hook 事件**:对齐 Claude Code 兼容
- **6 多 Agent 协议**:Delegate / Kanban / Cron / CNP / Auction / Consensus
- **形式化算法**:WFG 死锁检测 + Banker's Algorithm + Priority Inheritance + Raft-inspired Consensus
- **5 级校验**:Schema / Policy / Invariant / Acceptance / Cross
- **PMP first-class**:WBS / RACI / Risk Register / Change Control
- **MCP/A2A first-class**:Anthropic MCP + Google A2A 完整集成
- **元认知循环**:Monitoring / Evaluation / Planning / Adjustment + Devil's Advocate 反理性化

## 许可证

Apache-2.0 — 详见 [LICENSE](./LICENSE)