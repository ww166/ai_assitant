# v7 依赖管理

> v7 项目的所有依赖、版本、固定策略、SBOM、安全审计。

---

## 一、Python 版本与基础

```toml
# pyproject.toml
[project]
name = "v7"
version = "7.0.0"
requires-python = ">=3.11,<3.14"

# 选择 3.11 的原因:
# - 3.12 稳定但生态适配中(部分库如 litellm 还在适配)
# - 3.13 太新,async/await 性能提升不明显
# - 3.11 稳定 + asyncio 改进 + tomllib 内置
```

---

## 二、核心依赖(Pinned)

### 2.1 v7-core 核心

```toml
dependencies = [
    # 类型 / Schema
    "pydantic>=2.10,<3.0",                     # v7 schema 强制
    "pydantic-settings>=2.6",                  # 配置加载
    "pydantic-extra-types>=2.10",
    
    # 异步
    "anyio>=4.6",
    "aiohttp>=3.11",                            # HTTP client(server)
    
    # ID
    "ulid-py>=1.1",                            # ULID
    
    # 日志
    "structlog>=24.4",
    
    # 时间
    "python-dateutil>=2.9",
    "pytz>=2024.2",
    
    # 数据结构
    "pyyaml>=6.0",
    "tomli>=2.2;python_version<='3.11'",
    "tomli-w>=0.4;python_version<='3.11'",
    
    # 加密 / 安全
    "cryptography>=44.0",                      # Fernet, Secret Manager
]
```

### 2.2 v7-infra Adapters

```toml
dependencies = [
    # 数据库
    "sqlalchemy[asyncio]>=2.0",                # SQLAlchemy 2.0
    "asyncpg>=0.30",                           # PostgreSQL async
    "aiosqlite>=0.20",                          # SQLite async
    "redis[hiredis]>=5.2",                     # Redis async
    "alembic>=1.14",                            # DB migration
    
    # Vector
    "qdrant-client>=1.12",                     # Qdrant
    "pgvector>=0.3",                           # pgvector (Postgres)
    
    # Graph
    "neo4j>=5.27",                            # Neo4j Python driver
    "networkx>=3.4",                            # 内存 KG(测试用)
    
    # Sandbox
    "docker>=7.1",                             # Docker SDK
    
    # Telemetry
    "opentelemetry-api>=1.29",
    "opentelemetry-sdk>=1.29",
    "opentelemetry-exporter-otlp>=1.29",
    "opentelemetry-exporter-prometheus>=0.51",
    "prometheus-client>=0.21",
    
    # LLM
    "litellm>=1.55",                            # 统一 LLM 接口(6+ providers)
    "tiktoken>=0.8",                            # Token 计数
    
    # Embedding
    "voyageai>=0.3",                            # Voyage(默认)
    
    # 重试
    "tenacity>=9.0",
]
```

### 2.3 v7-services(多 Agent + Hooks + PMP)

```toml
dependencies = [
    # Workflow
    "networkx>=3.4",                            # DAG
    "croniter>=5.0",                            # Cron 解析
    
    # Hooks
    "jsonschema>=4.23",                        # Hook JSON schema
    
    # 安全
    "pydantic[email]>=2.10",                  # Email validation
    "python-multipart>=0.0.20",                # Multipart upload
]
```

### 2.4 v7-channels(通道)

```toml
dependencies = [
    # CLI / TUI
    "typer>=0.15",                              # CLI 框架
    "rich>=13.9",                              # 终端美化
    "textual>=0.86",                            # TUI
    
    # HTTP
    "fastapi>=0.115",                           # HTTP API
    "uvicorn[standard]>=0.32",                  # ASGI server
    "websockets>=13.1",                          # WebSocket
    "sse-starlette>=2.1",                       # SSE
    
    # Slack
    "slack-sdk>=3.33",
    
    # Discord
    "discord-py>=2.4",
    
    # Telegram
    "python-telegram-bot>=21.10",
    
    # Email
    "aiosmtplib>=3.0",
    
    # MCP / A2A
    "mcp>=1.6",                                 # MCP SDK
]
```

### 2.5 v7-testing(测试)

```toml
[project.optional-dependencies]
testing = [
    "pytest>=8.3",
    "pytest-asyncio>=0.24",
    "pytest-cov>=6.0",
    "pytest-xdist>=3.6",                        # 并行测试
    "pytest-benchmark>=5.0",                    # 性能测试
    "hypothesis>=6.115",                        # Property-based testing
    "freezegun>=1.5",                            # 时间 mock
    "respx>=0.21",                              # HTTPX mock
    "factory-boy>=3.3",                          # Factory
    "faker>=30.0",                              # Fake 数据
    "moto>=5.0",                                # AWS mock
    "pytest-mock>=3.14",
    "pytest-timeout>=2.3",
    "pytest-asyncio-mode>=0.24",
    "syrupy>=4.8",                              # Snapshot(谨慎用)
    "dirty-equals>=0.9",                        # 严格相等
    "inline-snapshot>=0.20",                    # 内联 snapshot
]
```

### 2.6 v7-benchmarks(性能)

```toml
benchmarks = [
    "pytest-benchmark>=5.0",
    "py-spy>=0.8",
    "scalene>=1.5",
    "memray>=1.17",
]
```

### 2.7 开发工具

```toml
[dependency-groups]
dev = [
    "ruff>=0.8",                                # Linter + Formatter
    "mypy>=1.14",                                # Type checker(strict)
    "pre-commit>=4.0",
    "uv>=0.5",                                  # Package manager
    
    # Type stubs
    "types-PyYAML",
    "types-python-dateutil",
    "types-redis",
    "types-aiofiles",
]
```

---

## 三、依赖策略

### 3.1 版本固定

```toml
# 使用 ~= (compatible release) 固定次版本
"pydantic~=2.10",        # >= 2.10, < 2.11
"litellm~=1.55",         # >= 1.55, < 1.56

# 关键依赖用 >= (允许 minor 升级)
"aiohttp>=3.11",        # 接受新 minor
"sqlalchemy>=2.0",      # 接受 v2

# 测试依赖固定到测试时的版本
"pytest~=8.3",
```

### 3.2 依赖审查

每次 PR 必须:

1. ✅ `uv lock` 检查无变更
2. ✅ `pip-audit` 扫描漏洞
3. ✅ `deptry` 检查未声明依赖
4. ✅ Renovate 自动 PR(每周)

### 3.3 SBOM(Software Bill of Materials)

```bash
# 生成 SBOM
uv export --format cyclonedx-json > sbom.cdx.json

# 或
syft . -o spdx-json=sbom.spdx.json
```

---

## 四、安全审计

### 4.1 pip-audit

```yaml
# .github/workflows/security.yml
- name: Security Audit
  run: |
    pip install pip-audit
    pip-audit --strict --requirement pyproject.toml
```

### 4.2 OSV Scanner

```yaml
- name: OSV Scan
  uses: google/osv-scanner-action@v1
  with:
    scan-args: |-
      --lockfile=uv.lock
```

### 4.3 Bandit(代码静态扫描)

```yaml
- name: Bandit
  run: |
    bandit -r packages/ -f json -o bandit-report.json
```

---

## 五、镜像(可选)

### 5.1 Docker 基础镜像

```dockerfile
# docker/Dockerfile
FROM python:3.11-slim-bookworm AS base

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    curl \
    docker.io \
    && rm -rf /var/lib/apt/lists/*

# 创建用户
RUN useradd -m -u 1000 v7
USER v7
WORKDIR /home/v7

# 安装 uv
RUN pip install uv

# 复制项目
COPY --chown=v7:v7 . /home/v7
WORKDIR /home/v7

# 安装依赖
RUN uv sync --frozen

# 入口
ENTRYPOINT ["uv", "run", "v7"]
```

### 5.2 镜像变体

```
v7:7.0.0          # 标准
v7:7.0.0-slim    # 仅 Python(无 system deps)
v7:7.0.0-dev     # 开发(包含测试工具)
```

---

## 六、依赖关系图

```
v7-core (零依赖,仅 stdlib + pydantic)
    ↓
v7-shared (pydantic + structlog + ulid)
    ↓
v7-infra (sqlalchemy + redis + qdrant + docker + ...)
    ↓
v7-cognition (依赖 v7-infra + v7-shared)
    ↓
v7-agents (依赖 v7-cognition + v7-shared)
    ↓
v7-services (依赖 v7-cognition + v7-shared + 第三方)
    ↓
v7-channels (依赖 v7-services + v7-shared)
    ↓
v7-cli (依赖全部 + typer + textual)
```

---

## 七、安全响应

### 7.1 漏洞响应流程

```
1. Dependabot/Renovate 自动 PR
2. CI 测试通过
3. 安全扫描通过
4. Reviewer 批准
5. 自动 merge 到 main
6. 发布 patch 版本
```

### 7.2 CVE 响应时间

| 严重度 | 响应时间 |
|--------|---------|
| Critical | < 24 小时 |
| High | < 7 天 |
| Medium | < 30 天 |
| Low | 下一个 release |

---

## 八、第三方服务依赖

| 服务 | 用途 | 是否必需 |
|------|------|---------|
| Anthropic API | LLM(默认) | 否(可换) |
| OpenAI API | LLM(备选) | 否 |
| Voyage AI | Embedding | 否 |
| Qdrant | Vector DB | 否(可换) |
| Neo4j | Graph DB | 否 |
| Slack | Channel | 否 |
| GitHub | MCP / API | 否 |

所有第三方通过 Adapter 抽象,可替换。

---

> **下一步**: [05_CODING_STANDARDS.md](./05_CODING_STANDARDS.md)