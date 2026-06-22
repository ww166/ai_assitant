# v7 实现任务拆分(小步快跑)

> **文档版本**: 1.0
> **生成日期**: 2026-06-23
> **对应设计**: v7/README.md(80+ 篇) + v7_impl/00~10
> **核心承诺**: 每个任务都能在一次 AI 请求中完成,完成后立即 git 提交

---

## 〇、阅读指南

### 0.1 这份文档是什么

这是 v7 落地的"原子级任务清单"。每一个任务:

- **规模**: 30 分钟以内人工完成 / 一次 AI 请求完成
- **可验证**: 单元测试通过 + ruff/mypy 通过 + 自检清单完成
- **可回滚**: 单个 commit 可 revert
- **可提交**: 任务完成后 `git commit` 即视为 Phase 进度推进

### 0.2 任务编号规则

```
V7-<LAYER>-<PHASE>-<SEQ>

LAYER:  SHARED | CORE | AGENTS | COGNITION | SERVICES | INFRA | CHANNELS | CLI
PHASE:  P0 | P1 | P2 | P3 | P4 | P5 | P6
SEQ:    三位序号(从 001 开始)

示例:
V7-CORE-P1-001  = 第 1 阶段,v7-core 包,任务 1
V7-SERVICES-P3-014 = 第 3 阶段,v7-services 包,任务 14
```

### 0.3 任务状态机

```
PENDING → IN_PROGRESS → TESTS_FAIL → TESTS_PASS → COMMITTED → VERIFIED
                                                              ↘ BLOCKED
```

### 0.4 单任务完成检查表(AI 必走)

```markdown
## 单任务执行 Checklist
- [ ] 1. 读上下文(本任务卡 + 相关设计文档)
- [ ] 2. 写失败测试(test_<module>.py,先红)
- [ ] 3. 实现功能(让测试转绿)
- [ ] 4. ruff check 通过
- [ ] 5. ruff format 一致
- [ ] 6. mypy --strict 通过
- [ ] 7. pytest tests/unit 通过
- [ ] 8. 覆盖率 ≥ 该任务阈值
- [ ] 9. 二次核验(自己重读代码,对照设计)
- [ ] 10. git commit(Conventional Commits)
- [ ] 11. push 到当前 feature 分支
```

### 0.5 任务粒度参考

| 类型 | 行数 | 时间 | 文件数 | 测试数 |
|------|------|------|--------|--------|
| 数据类 Pydantic schema | 30-100 | 10 min | 1 | 1-2 |
| 纯函数(如贝叶斯更新) | 30-80 | 15 min | 1 | 3-5 |
| Adapter Protocol | 30-60 | 15 min | 1 | 2-3 |
| Adapter 实现 | 100-300 | 30 min | 1-2 | 5-8 |
| 复杂算法(WFG/银行家) | 100-200 | 30 min | 1 | 6-10 |
| 协议完整实现(CNP) | 200-400 | 60 min(分 2 个任务) | 2 | 8-12 |

---

## 一、Phase 0:基础设施与项目骨架(Week 1-2)

**目标**:monorepo + CI/CD + 文档体系 + 100% 准备度。

### 1.1 v7-shared 横切基础

#### V7-SHARED-P0-001 — pyproject 与 uv workspace

```yaml
依赖: 无
预估: 15 min
文件:
  - pyproject.toml
  - uv.lock(自动)
  - .python-version
  - .gitignore
  - .gitattributes
```

**步骤**:
1. 创建 monorepo 根 `pyproject.toml`,声明 `[tool.uv.workspace]`,含 10 个子包占位
2. 创建 `.python-version`(3.11)
3. 创建 `.gitignore`(`__pycache__` `.venv` `coverage/` 等)
4. 运行 `uv sync`,确认 lock 生成
5. 验证:`uv run python -c "print(1+1)"` 通过

**验收**:
- `uv lock` 无错
- `tree -L 2 packages/` 输出符合 v7_impl/02 规范

**Commit**: `chore(workspace): bootstrap uv workspace with 10 member packages`

---

#### V7-SHARED-P0-002 — v7_shared 包骨架

```yaml
依赖: V7-SHARED-P0-001
预估: 20 min
文件:
  - packages/v7-shared/pyproject.toml
  - packages/v7-shared/src/v7_shared/__init__.py
  - packages/v7-shared/src/v7_shared/_version.py
  - packages/v7-shared/src/v7_shared/py.typed
  - packages/v7-shared/tests/unit/__init__.py
  - packages/v7-shared/tests/conftest.py
```

**步骤**:
1. 在 `packages/v7-shared/pyproject.toml` 声明 `name = "v7-shared"`、`dependencies = ["pydantic>=2.10", "ulid-py>=1.1", "structlog>=24.4"]`
2. 创建 `_version.py`:`__version__ = "7.0.0"`
3. `py.typed` 空文件,标记 PEP 561
4. 写第一个空测试 `tests/unit/test_imports.py::test_package_importable`
5. `uv sync` 后 `pytest packages/v7-shared/tests/`

**Commit**: `feat(shared): scaffold v7-shared package skeleton`

---

#### V7-SHARED-P0-003 — IDs 类型与生成器

```yaml
依赖: V7-SHARED-P0-002
预估: 20 min
文件:
  - packages/v7-shared/src/v7_shared/ids.py
  - packages/v7-shared/tests/unit/test_ids.py
```

**步骤**:
1. 在 `ids.py` 定义 NewType:GoalId, PlanId, ActionId, ObservationId, BeliefId, ValueId, RequestId, ConstraintId, ContractId, SessionId, AgentInstanceId, OperationId, TurnId, TaskId, ComponentId, ChannelId, SandboxId
2. 实现 `generate_id(prefix: str = "") -> str`,使用 `ulid-py`
3. 写测试:每个 ID 类型可生成、`generate_id("goal")` 以 `goal_` 开头、ULID 单调递增、不同 prefix 区分

**验收**:覆盖率 100%

**Commit**: `feat(shared): add typed IDs and ULID generator`

---

#### V7-SHARED-P0-004 — V7Error 基类

```yaml
依赖: V7-SHARED-P0-003
预估: 25 min
文件:
  - packages/v7-shared/src/v7_shared/errors.py
  - packages/v7-shared/tests/unit/test_errors.py
```

**步骤**:
1. `class V7Error(ABC, Exception)`,含 code/severity/retryable 三个 class 属性
2. `__init__(message, *, details=None, dev=None)` 保留异常链
3. `to_dict()` 序列化方法
4. 写 3 个具体子类:`GoalNotFoundError`, `IterationBudgetExhaustedError`, `InvariantViolationError`
5. 测试:`to_dict()` 字段完整、`code` 唯一、可以 `raise from` 链

**Commit**: `feat(shared): add V7Error base class with structured fields`

---

#### V7-SHARED-P0-005 — 50+ V7Error 子类

```yaml
依赖: V7-SHARED-P0-004
预估: 60 min(可拆 2 子任务)
文件:
  - packages/v7-shared/src/v7_shared/errors_catalog.py
```

**步骤**:把 v7/25_STRUCTURED_ERRORS.md 50+ 错误全部按子类实现。每个:
```python
class XxxError(V7Error):
    code = "XXX_YYY"
    severity = "warning"
    retryable = False
```

分类:
- Goal/Task: GOAL_NOT_FOUND, GOAL_ABANDONED, TASK_INVALID, TASK_DEADLOCK, TASK_TIMEOUT
- Budget: BUDGET_ITERATION_EXHAUSTED, BUDGET_TOKEN_EXHAUSTED, BUDGET_COST_EXHAUSTED, BUDGET_WALL_CLOCK
- Invariant: INVARIANT_VIOLATION + 12 个 I-1 ~ I-12 子类
- Cache: I4_CACHE_VIOLATION
- LLM: LLM_RATE_LIMIT, LLM_CONTEXT_OVERFLOW, LLM_AUTH_FAILED, LLM_MODEL_DOWN, LLM_REFUSAL
- Resource: RESOURCE_NOT_FOUND, RESOURCE_LOCKED, RESOURCE_EXHAUSTED
- Permission: PERMISSION_DENIED, PERMISSION_REQUIRED
- Schema: SCHEMA_INVALID
- Multi-Agent: CNP_NO_BIDS, CNP_TIMEOUT, CONSENSUS_FAILED
- Supervisor: SUPERVISOR_VIOLATION
- Safety: SAFETY_BLOCKED, SAFETY_EMERGENCY_STOP
- Tool: TOOL_NOT_FOUND, TOOL_TIMEOUT, TOOL_EXECUTION_FAILED, TOOL_SANDBOX_ESCAPE
- Channel: CHANNEL_DISCONNECTED, CHANNEL_TIMEOUT, CHANNEL_INVALID_MESSAGE
- 其他: CONFIG_INVALID, PLUGIN_NOT_FOUND, RATE_LIMITED, RETRY_EXHAUSTED, SERIALIZATION_FAILED, TIMEOUT, UNKNOWN

每个错误 5 行代码,按类别分组,写一个测试确保 code 不重复。

**Commit**: `feat(shared): add complete V7Error catalog (50+ classes)`

---

#### V7-SHARED-P0-006 — Config 加载(BaseSettings)

```yaml
依赖: V7-SHARED-P0-005
预估: 30 min
文件:
  - packages/v7-shared/src/v7_shared/config.py
  - packages/v7-shared/tests/unit/test_config.py
```

**步骤**:
1. `HarnessConfig(BaseSettings)`,env_prefix="V7_"
2. 字段见 v7_impl/03 §9.1(模型、持久化、内存、沙箱、通道、Supervisor、成本、安全、可观测)
3. 测试:从环境变量覆盖、从 .env 文件加载、字段类型校验
4. 边界:cost_budget_per_session_usd ≥ 0,enabled_channels 列表

**Commit**: `feat(shared): add HarnessConfig with BaseSettings and env loading`

---

#### V7-SHARED-P0-007 — 结构化日志(structlog)

```yaml
依赖: V7-SHARED-P0-006
预估: 25 min
文件:
  - packages/v7-shared/src/v7_shared/logging.py
  - packages/v7-shared/tests/unit/test_logging.py
```

**步骤**:
1. `configure_logging(level)`:structlog 链式 processor
2. `get_logger(name) -> BoundLogger`
3. 测试:输出为 JSON、含 timestamp/level/trace_id/log_event
4. 不吞异常,propagate=True

**Commit**: `feat(shared): add structlog configuration with JSON output`

---

#### V7-SHARED-P0-008 — 时间与 ID 工具

```yaml
依赖: V7-SHARED-P0-007
预估: 15 min
文件:
  - packages/v7-shared/src/v7_shared/time.py
  - packages/v7-shared/tests/unit/test_time.py
```

**步骤**:
1. `utcnow() -> datetime`(统一时区)
2. `parse_iso(s)`、`format_iso(dt)`
3. 测试:round-trip 一致、时区统一

**Commit**: `feat(shared): add time utilities (utcnow, iso) `

---

#### V7-SHARED-P0-009 — Pydantic 通用验证器

```yaml
依赖: V7-SHARED-P0-008
预估: 20 min
文件:
  - packages/v7-shared/src/v7_shared/validation.py
```

**步骤**:
1. `NonEmptyStr`、`ULIDStr`、`USDSafe`(防溢出)等 constrained types
2. 测试:边界值生效、错误信息清晰

**Commit**: `feat(shared): add common Pydantic constrained types`

---

### 1.2 v7-infra Persistence Adapter

#### V7-INFRA-P0-010 — PersistenceAdapter Protocol

```yaml
依赖: V7-SHARED-P0-009
预估: 30 min
文件:
  - packages/v7-infra/pyproject.toml
  - packages/v7-infra/src/v7_infra/__init__.py
  - packages/v7-infra/src/v7_infra/persistence/__init__.py
  - packages/v7-infra/src/v7_infra/persistence/adapter.py
  - packages/v7-infra/tests/unit/persistence/__init__.py
  - packages/v7-infra/tests/unit/persistence/test_adapter.py
```

**步骤**:
1. 创建 `v7-infra` 包(workspace member)
2. `class PersistenceAdapter(Protocol)`:setup/save/load/delete/query/transaction/health_check
3. 协议用 `@runtime_checkable`
4. 测试:mock 一个 PersistenceAdapter,确保 isinstance 生效

**Commit**: `feat(infra): define PersistenceAdapter protocol`

---

#### V7-INFRA-P0-011 — InMemoryPersistence(测试用)

```yaml
依赖: V7-INFRA-P0-010
预估: 30 min
文件:
  - packages/v7-infra/src/v7_infra/persistence/memory.py
  - packages/v7-infra/tests/unit/persistence/test_memory.py
```

**步骤**:
1. `class InMemoryPersistence`,用 `dict[str, Any]` + `asyncio.Lock`
2. 实现全部协议方法
3. 测试:并发安全(save/load/delete)、health_check=True、truncate_all

**验收**:覆盖率 100%

**Commit**: `feat(infra): add InMemoryPersistence for tests`

---

#### V7-INFRA-P0-012 — SQLitePersistence

```yaml
依赖: V7-INFRA-P0-011
预估: 60 min
文件:
  - packages/v7-infra/src/v7_infra/persistence/sqlite.py
  - packages/v7-infra/tests/unit/persistence/test_sqlite.py
```

**步骤**:
1. 用 `aiosqlite` + WAL 模式
2. save/load/delete 直接走 key-value 表
3. query 走 SQL
4. transaction 走 async context manager
5. 测试:基本 CRUD、并发、事务回滚

**Commit**: `feat(infra): add SQLitePersistence with aiosqlite`

---

#### V7-INFRA-P0-013 — PostgreSQLPersistence + Alembic

```yaml
依赖: V7-INFRA-P0-012
预估: 90 min(可拆 2 子任务)
文件:
  - packages/v7-infra/src/v7_infra/persistence/postgres.py
  - packages/v7-infra/alembic.ini
  - packages/v7-infra/migrations/env.py
  - packages/v7-infra/migrations/versions/0001_initial.py
```

**步骤**:
1. `class PostgresPersistence`,基于 SQLAlchemy 2.0 async
2. 表:`v7_kv`(key TEXT PRIMARY KEY, value JSONB, created_at TIMESTAMPTZ)
3. Alembic 初始化
4. 测试:需要 docker postgres,可选(mark `@pytest.mark.integration`)

**Commit**: `feat(infra): add PostgreSQLPersistence with Alembic migrations`

---

#### V7-INFRA-P0-014 — RedisPersistence(可选)

```yaml
依赖: V7-INFRA-P0-013
预估: 40 min
文件:
  - packages/v7-infra/src/v7_infra/persistence/redis.py
```

**步骤**:redis[hiredis] 客户端,SET/GET/DEL 即可,query 用 SCAN

**Commit**: `feat(infra): add RedisPersistence`

---

### 1.3 v7-infra Sandbox Adapter

#### V7-INFRA-P0-015 — SandboxAdapter Protocol + LocalSandbox

```yaml
依赖: V7-INFRA-P0-014
预估: 60 min
文件:
  - packages/v7-infra/src/v7_infra/sandbox/adapter.py
  - packages/v7-infra/src/v7_infra/sandbox/local.py
```

**步骤**:
1. Protocol(create/execute/upload/download/snapshot/destroy)
2. LocalSandbox:subprocess + temp dir,用于开发/测试
3. 测试:基础命令、超时、文件 I/O

**Commit**: `feat(infra): add SandboxAdapter and LocalSandbox`

---

#### V7-INFRA-P0-016 — DockerSandbox

```yaml
依赖: V7-INFRA-P0-015
预估: 90 min
文件:
  - packages/v7-infra/src/v7_infra/sandbox/docker.py
```

**步骤**:
1. 基于 `docker>=7.1` SDK
2. 6 层防御:drop_capabilities/no_new_privileges/seccomp/namespace/cgroups/Apparmor
3. 测试需要 docker daemon

**Commit**: `feat(infra): add DockerSandbox with 6-layer defense`

---

### 1.4 v7-infra Vector/Graph/Secrets/Observability

#### V7-INFRA-P0-017 — VectorStore Protocol + InMemory

```yaml
依赖: V7-INFRA-P0-016
预估: 40 min
文件:
  - packages/v7-infra/src/v7_infra/vector/adapter.py
  - packages/v7-infra/src/v7_infra/vector/memory.py
```

**步骤**:Protocol(add/search/delete/update) + 内存版(brute force + numpy)

**Commit**: `feat(infra): add VectorStore protocol and InMemoryVectorStore`

---

#### V7-INFRA-P0-018 — QdrantVectorStore

```yaml
依赖: V7-INFRA-P0-017
预估: 60 min
文件:
  - packages/v7-infra/src/v7_infra/vector/qdrant.py
```

**Commit**: `feat(infra): add QdrantVectorStore`

---

#### V7-INFRA-P0-019 — GraphStore Protocol + NetworkX

```yaml
依赖: V7-INFRA-P0-018
预估: 60 min
文件:
  - packages/v7-infra/src/v7_infra/graph/adapter.py
  - packages/v7-infra/src/v7_infra/graph/memory.py
```

**Commit**: `feat(infra): add GraphStore protocol and NetworkX implementation`

---

#### V7-INFRA-P0-020 — Neo4jGraphStore

```yaml
依赖: V7-INFRA-P0-019
预估: 60 min
文件:
  - packages/v7-infra/src/v7_infra/graph/neo4j.py
```

**Commit**: `feat(infra): add Neo4jGraphStore`

---

#### V7-INFRA-P0-021 — SecretManager + EnvBackend

```yaml
依赖: V7-INFRA-P0-020
预估: 40 min
文件:
  - packages/v7-infra/src/v7_infra/secrets/manager.py
  - packages/v7-infra/src/v7_infra/secrets/env.py
```

**Commit**: `feat(infra): add SecretManager with environment backend`

---

#### V7-INFRA-P0-022 — OTel Tracer/Metrics/Logger 封装

```yaml
依赖: V7-INFRA-P0-021
预估: 60 min
文件:
  - packages/v7-infra/src/v7_infra/observability/tracer.py
  - packages/v7-infra/src/v7_infra/observability/metrics.py
  - packages/v7-infra/src/v7_infra/observability/logger.py
  - packages/v7-infra/src/v7_infra/observability/health.py
```

**Commit**: `feat(infra): add OpenTelemetry tracer/metrics/logger wrappers`

---

### 1.5 v7-testing 测试工具包

#### V7-TESTING-P0-023 — 测试工具包骨架

```yaml
依赖: V7-INFRA-P0-022
预估: 30 min
文件:
  - packages/v7-testing/pyproject.toml
  - packages/v7-testing/src/v7_testing/__init__.py
```

**Commit**: `chore(testing): scaffold v7-testing package`

---

#### V7-TESTING-P0-024 — MockLLMClient

```yaml
依赖: V7-TESTING-P0-023
预估: 30 min
文件:
  - packages/v7-testing/src/v7_testing/mocks/llm.py
```

**步骤**:支持预设响应列表、按输入模式匹配、记录调用、模拟延迟

**Commit**: `feat(testing): add MockLLMClient with response queue`

---

#### V7-TESTING-P0-025 — Factories(make_belief/make_goal/make_constraint)

```yaml
依赖: V7-TESTING-P0-024
预估: 30 min
文件:
  - packages/v7-testing/src/v7_testing/factories.py
```

**Commit**: `feat(testing): add factories for Belief/Goal/Constraint`

---

#### V7-TESTING-P0-026 — 自定义断言

```yaml
依赖: V7-TESTING-P0-025
预估: 20 min
文件:
  - packages/v7-testing/src/v7_testing/assertions.py
```

**步骤**:`assert_belief_valid`, `assert_invariant_satisfied`, `assert_kernel_state_consistent`

**Commit**: `feat(testing): add v7-specific assertions`

---

### 1.6 CI/CD

#### V7-CI-P0-027 — GitHub Actions 主 CI

```yaml
依赖: V7-TESTING-P0-026
预估: 40 min
文件:
  - .github/workflows/ci.yml
```

**步骤**:见 v7_impl/07 §2.1(lint → unit → functional → e2e → security)

**Commit**: `ci: add main GitHub Actions workflow`

---

#### V7-CI-P0-028 — Pre-commit 配置

```yaml
依赖: V7-CI-P0-027
预估: 20 min
文件:
  - .pre-commit-config.yaml
```

**Commit**: `ci: add pre-commit hooks (ruff + mypy + pytest-fast)`

---

#### V7-CI-P0-029 — Dockerfile

```yaml
依赖: V7-CI-P0-028
预估: 30 min
文件:
  - docker/Dockerfile
  - docker/docker-compose.dev.yml
```

**Commit**: `build: add multi-stage Dockerfile and dev compose`

---

#### V7-CI-P0-030 — Makefile + 脚本

```yaml
依赖: V7-CI-P0-029
预估: 15 min
文件:
  - Makefile
  - scripts/lint.sh
  - scripts/test.sh
  - scripts/coverage.sh
```

**Commit**: `chore: add Makefile and convenience scripts`

---

**Phase 0 完成度检查**:
- [ ] 10 个包全部创建
- [ ] CI 主流程可运行(lint + unit)
- [ ] Dockerfile 构建成功
- [ ] README.md 包含快速开始

---

## 二、Phase 1:Kernel + 8 原语(Week 3-6)

**目标**:v7 微内核 + 8 原语 + Supervisor + 5 级 Runtime 可运行。

### 2.1 v7-core 原语(Pydantic schema)

#### V7-CORE-P1-031 — Goal 原语

```yaml
依赖: V7-SHARED-P0-009
预估: 30 min
文件:
  - packages/v7-core/pyproject.toml
  - packages/v7-core/src/v7_core/__init__.py
  - packages/v7-core/src/v7_core/primitives/__init__.py
  - packages/v7-core/src/v7_core/primitives/goal.py
  - packages/v7-core/tests/unit/primitives/__init__.py
  - packages/v7-core/tests/unit/primitives/test_goal.py
```

**步骤**:完整实现 v7_impl/03 §2.1(GoalStatus enum + Criterion + Goal BaseModel)

**验收**:
- 验证 description min_length=1
- success_criteria min_length=1
- cost_budget_usd ge=0
- 测试覆盖率 100%

**Commit**: `feat(core): add Goal primitive with status enum and criteria`

---

#### V7-CORE-P1-032 — Plan 原语

```yaml
依赖: V7-CORE-P1-031
预估: 45 min
文件:
  - packages/v7-core/src/v7_core/primitives/plan.py
  - packages/v7-core/tests/unit/primitives/test_plan.py
```

**Commit**: `feat(core): add Plan primitive with DAG steps and PlanStepStatus`

---

#### V7-CORE-P1-033 — Action 原语

```yaml
依赖: V7-CORE-P1-032
预估: 30 min
文件:
  - packages/v7-core/src/v7_core/primitives/action.py
```

**Commit**: `feat(core): add Action primitive with RiskLevel and ActionStatus`

---

#### V7-CORE-P1-034 — Observation 原语

```yaml
依赖: V7-CORE-P1-033
预估: 25 min
文件:
  - packages/v7-core/src/v7_core/primitives/observation.py
```

**Commit**: `feat(core): add Observation primitive with confidence and belief_updates`

---

#### V7-CORE-P1-035 — Belief 原语

```yaml
依赖: V7-CORE-P1-034
预估: 40 min
文件:
  - packages/v7-core/src/v7_core/primitives/belief.py
```

**Commit**: `feat(core): add Belief primitive with Bayesian confidence and provenance`

---

#### V7-CORE-P1-036 — Value 原语

```yaml
依赖: V7-CORE-P1-035
预估: 25 min
文件:
  - packages/v7-core/src/v7_core/primitives/value.py
```

**Commit**: `feat(core): add Value primitive for critic evaluation`

---

#### V7-CORE-P1-037 — Request 原语

```yaml
依赖: V7-CORE-P1-036
预估: 20 min
文件:
  - packages/v7-core/src/v7_core/primitives/request.py
```

**Commit**: `feat(core): add Request primitive`

---

#### V7-CORE-P1-038 — Constraint 原语

```yaml
依赖: V7-CORE-P1-037
预估: 50 min
文件:
  - packages/v7-core/src/v7_core/primitives/constraint.py
```

**Commit**: `feat(core): add Constraint primitive with formal spec and lifecycle state`

---

#### V7-CORE-P1-039 — Contract 原语

```yaml
依赖: V7-CORE-P1-038
预估: 35 min
文件:
  - packages/v7-core/src/v7_core/primitives/contract.py
```

**Commit**: `feat(core): add Contract primitive for multi-agent commitments`

---

### 2.2 v7-core KernelState + Invariants

#### V7-CORE-P1-040 — KernelState

```yaml
依赖: V7-CORE-P1-039
预估: 30 min
文件:
  - packages/v7-core/src/v7_core/kernel/__init__.py
  - packages/v7-core/src/v7_core/kernel/state.py
```

**Commit**: `feat(core): add KernelState aggregate root`

---

#### V7-CORE-P1-041 — Invariants I-1 ~ I-12 检查函数

```yaml
依赖: V7-CORE-P1-040
预估: 90 min(可拆 3 子任务,每个 4 个 invariant)
文件:
  - packages/v7-core/src/v7_core/kernel/invariants.py
  - packages/v7-core/tests/unit/kernel/test_invariants.py
```

**步骤**:
1. I-1 assert_i1_text_only(阻止 bytes)
2. I-2 assert_i2_observation_exists
3. I-3 assert_i3_replayable(有 checkpoint)
4. I-4 assert_i4_cache_safe(system prompt hash + alternation)
5. I-5 assert_i5_adapter_protocol
6. I-6 assert_i6_otel_traced(每个 operation 有 span)
7. I-7 assert_i7_structured_error
8. I-8 assert_i8_requirement_consistent
9. I-9 assert_i9_task_liveness
10. I-10 assert_i10_deadlock_free
11. I-11 assert_i11_race_safe
12. I-12 assert_i12_propagation_triggered

每个 5-10 行实现 + 3-5 个测试(happy + sad path + property)

**Commit**: `feat(core): add all 12 invariant assertion functions with tests`

---

#### V7-CORE-P1-042 — Checkpoint 存储(append-only)

```yaml
依赖: V7-CORE-P1-041
预估: 40 min
文件:
  - packages/v7-core/src/v7_core/kernel/checkpoint.py
  - packages/v7-core/tests/unit/kernel/test_checkpoint.py
```

**步骤**:用 InMemoryPersistence(测试) + Protocol 抽象;append-only 设计,每个 checkpoint 是 immutable snapshot

**Commit**: `feat(core): add append-only Checkpoint store (I-3)`

---

### 2.3 v7-core 5 级 Runtime

#### V7-CORE-P1-043 — Operation + Turn

```yaml
依赖: V7-CORE-P1-042
预估: 30 min
文件:
  - packages/v7-core/src/v7_core/runtime/operation.py
  - packages/v7-core/src/v7_core/runtime/turn.py
```

**Commit**: `feat(core): add Operation and Turn runtime levels`

---

#### V7-CORE-P1-044 — Session

```yaml
依赖: V7-CORE-P1-043
预估: 30 min
文件:
  - packages/v7-core/src/v7_core/runtime/session.py
```

**Commit**: `feat(core): add Session with system prompt cache hash`

---

#### V7-CORE-P1-045 — Agent + AgentInstance

```yaml
依赖: V7-CORE-P1-044
预估: 40 min
文件:
  - packages/v7-core/src/v7_core/runtime/agent.py
  - packages/v7-core/src/v7_core/runtime/instance.py
```

**Commit**: `feat(core): add Agent module and AgentInstance (ULID runtime)`

---

#### V7-CORE-P1-046 — Harness

```yaml
依赖: V7-CORE-P1-045
预估: 45 min
文件:
  - packages/v7-core/src/v7_core/runtime/harness.py
```

**步骤**:Harness 装配所有 Adapter(Dependency Injection)

**Commit**: `feat(core): add Harness (DI container)`

---

#### V7-CORE-P1-047 — Supervisor(5 类 Check)

```yaml
依赖: V7-CORE-P1-046
预估: 90 min
文件:
  - packages/v7-core/src/v7_core/runtime/supervisor.py
  - packages/v7-core/tests/unit/runtime/test_supervisor.py
```

**步骤**:5 类 Check:
1. invariant — 调用 I-1 ~ I-12 检查
2. cost — 单次/累计预算
3. progress — 进度推进(time-since-last-action)
4. quality — LLM-as-judge 或启发式
5. safety — PolicyEngine 拒绝或风险等级

返回 ViolationResponse(pause/replan/rollback/abort)

**Commit**: `feat(core): add Supervisor with 5 check types (philosophy 11)`

---

### 2.4 v7-core 主循环

#### V7-CORE-P1-048 — Planner 接口 + MockPlanner

```yaml
依赖: V7-CORE-P1-047
预估: 40 min
文件:
  - packages/v7-core/src/v7_core/kernel/planner.py
  - packages/v7-core/tests/unit/kernel/test_planner.py
```

**Commit**: `feat(core): add Planner protocol and MockPlanner`

---

#### V7-CORE-P1-049 — Executor 接口 + MockExecutor

```yaml
依赖: V7-CORE-P1-048
预估: 35 min
文件:
  - packages/v7-core/src/v7_core/kernel/executor.py
```

**Commit**: `feat(core): add Executor protocol and MockExecutor`

---

#### V7-CORE-P1-050 — Critic 接口 + MockCritic

```yaml
依赖: V7-CORE-P1-049
预估: 25 min
文件:
  - packages/v7-core/src/v7_core/kernel/critic.py
```

**Commit**: `feat(core): add Critic protocol and MockCritic`

---

#### V7-CORE-P1-051 — PolicyEngine

```yaml
依赖: V7-CORE-P1-050
预估: 50 min
文件:
  - packages/v7-core/src/v7_core/kernel/policy.py
```

**步骤**:基于 RiskLevel + Goal.scope 的规则引擎

**Commit**: `feat(core): add PolicyEngine with risk-based rules`

---

#### V7-CORE-P1-052 — KernelLoop 主循环(≤ 250 行)

```yaml
依赖: V7-CORE-P1-051
预估: 90 min
文件:
  - packages/v7-core/src/v7_core/kernel/loop.py
  - packages/v7-core/tests/unit/kernel/test_loop.py
  - packages/v7-core/tests/functional/test_kernel_full_cycle.py
```

**步骤**:完整实现 v7_impl/03 §2.7 的 11 个 Phase:
1. Supervisor monitor
2. Invariant check
3. Critic evaluate
4. Planner next_action
5. Policy check
6. Execute
7. Belief update(Bayesian)
8. Constraint propagate(I-12)
9. Checkpoint(I-3)
10. Learner notify
11. 完成判断

**验收**:
- 主循环代码 ≤ 250 行
- 测试覆盖率 100%
- 功能测试完整跑通 happy path
- 一个 mock agent 跑 10 步不出错

**Commit**: `feat(core): add KernelLoop main cycle (≤250 lines)`

---

### 2.5 v7-core Protocol 层

#### V7-CORE-P1-053 — V7Message Protocol + MessageType(50+)

```yaml
依赖: V7-CORE-P1-052
预估: 60 min
文件:
  - packages/v7-core/src/v7_core/protocol/messages.py
```

**Commit**: `feat(core): add V7Message protocol with 50+ MessageTypes`

---

#### V7-CORE-P1-054 — V7 Message Bus(In-process)

```yaml
依赖: V7-CORE-P1-053
预估: 50 min
文件:
  - packages/v7-core/src/v7_core/protocol/v7mp.py
```

**Commit**: `feat(core): add in-process V7 Message Bus`

---

**Phase 1 完成度检查**:
- [ ] KernelLoop 跑通 happy path
- [ ] 8 原语全部 schema + test
- [ ] Supervisor 5 类 Check 全部实现
- [ ] 12 条不变量全部断言函数 + 测试
- [ ] I-4 cache sacred 测试中 100% 命中
- [ ] Kernel 主循环代码 ≤ 250 行

---

## 三、Phase 2:认知层 + 约束图 + I-12(Week 7-10)

### 3.1 v7-cognition Memory 6 层

#### V7-COGNITION-P2-055 — MemoryLayer 抽象

```yaml
依赖: V7-CORE-P1-054
预估: 30 min
文件:
  - packages/v7-cognition/pyproject.toml
  - packages/v7-cognition/src/v7_cognition/__init__.py
  - packages/v7-cognition/src/v7_cognition/memory/layer.py
```

**Commit**: `feat(cognition): scaffold v7-cognition and MemoryLayer abstract`

---

#### V7-COGNITION-P2-056 — MemoryItem + L0 Conversation

```yaml
依赖: V7-COGNITION-P2-055
预估: 45 min
文件:
  - packages/v7-cognition/src/v7_cognition/memory/item.py
  - packages/v7-cognition/src/v7_cognition/memory/l0_conversation.py
```

**Commit**: `feat(cognition): add MemoryItem and L0 Conversation layer`

---

#### V7-COGNITION-P2-057 — L1 Session + L2 Project

```yaml
依赖: V7-COGNITION-P2-056
预估: 50 min
文件:
  - packages/v7-cognition/src/v7_cognition/memory/l1_session.py
  - packages/v7-cognition/src/v7_cognition/memory/l2_project.py
```

**Commit**: `feat(cognition): add L1 Session and L2 Project layers`

---

#### V7-COGNITION-P2-058 — L3 Individual + L4 Company + L5 Domain

```yaml
依赖: V7-COGNITION-P2-057
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/memory/l3_individual.py
  - packages/v7-cognition/src/v7_cognition/memory/l4_company.py
  - packages/v7-cognition/src/v7_cognition/memory/l5_domain.py
```

**Commit**: `feat(cognition): add L3/L4/L5 memory layers`

---

#### V7-COGNITION-P2-059 — Extractor + Rationalizer + Integrator

```yaml
依赖: V7-COGNITION-P2-058
预估: 90 min
文件:
  - packages/v7-cognition/src/v7_cognition/memory/extractor.py
  - packages/v7-cognition/src/v7_cognition/memory/rationalizer.py
  - packages/v7-cognition/src/v7_cognition/memory/integrator.py
```

**Commit**: `feat(cognition): add memory extraction pipeline (Extractor/Rationalizer/Integrator)`

---

#### V7-COGNITION-P2-060 — Archiver(衰减/归档)

```yaml
依赖: V7-COGNITION-P2-059
预估: 40 min
文件:
  - packages/v7-cognition/src/v7_cognition/memory/archiver.py
```

**Commit**: `feat(cognition): add Archiver with exponential/linear decay strategies`

---

### 3.2 v7-cognition Context Engineering

#### V7-COGNITION-P2-061 — ContextEngineer

```yaml
依赖: V7-COGNITION-P2-060
预估: 50 min
文件:
  - packages/v7-cognition/src/v7_cognition/context/engineer.py
```

**Commit**: `feat(cognition): add ContextEngineer for window composition`

---

#### V7-COGNITION-P2-062 — Compressor(4 级:截断/摘要/抽取/分块)

```yaml
依赖: V7-COGNITION-P2-061
预估: 90 min
文件:
  - packages/v7-cognition/src/v7_cognition/context/compressor.py
```

**Commit**: `feat(cognition): add 4-level Compressor (truncation/summary/extraction/chunking)`

---

#### V7-COGNITION-P2-063 — Reference + Loader(按需加载)

```yaml
依赖: V7-COGNITION-P2-062
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/context/reference.py
  - packages/v7-cognition/src/v7_cognition/context/loader.py
```

**Commit**: `feat(cognition): add Reference and Loader for on-demand loading`

---

### 3.3 v7-cognition Constraint Graph(I-8 + I-12)

#### V7-COGNITION-P2-064 — ConstraintGraph(节点 + 4 种边)

```yaml
依赖: V7-COGNITION-P2-063
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/constraint/graph.py
```

**步骤**:add_node/add_edge(depends_on/implies/conflicts_with/refines/supersedes),基于 InMemoryGraphStore

**Commit**: `feat(cognition): add ConstraintGraph with 4 edge relations`

---

#### V7-COGNITION-P2-065 — DriftDetector(T-2 算法)

```yaml
依赖: V7-COGNITION-P2-064
预估: 70 min
文件:
  - packages/v7-cognition/src/v7_cognition/constraint/drift_detector.py
```

**步骤**:
1. BFS/DFS 找相关约束
2. 形式化矛盾检查(formal spec)
3. 返回 ConstraintViolation 列表
4. 性能:< 100ms for 1000 constraints

**Commit**: `feat(cognition): add DriftDetector (T-2 algorithm)`

---

#### V7-COGNITION-P2-066 — Propagator(I-12)

```yaml
依赖: V7-COGNITION-P2-065
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/constraint/propagator.py
```

**步骤**:BeliefChange 触发 → 找依赖 → 重评 → PropagationEvent

**Commit**: `feat(cognition): add ConstraintPropagator (I-12)`

---

#### V7-COGNITION-P2-067 — Interaction Constraint State Machine

```yaml
依赖: V7-COGNITION-P2-066
预估: 70 min
文件:
  - packages/v7-cognition/src/v7_cognition/constraint/state_machine.py
```

**步骤**:实现 6 个状态(DECLARED/ACTIVE/INACTIVE/VIOLATED/RESOLVED/EXPIRED/SUPERSEDED)转换

**Commit**: `feat(cognition): add Interaction Constraint State Machine`

---

### 3.4 v7-cognition Belief Store

#### V7-COGNITION-P2-068 — Bayesian Update 函数

```yaml
依赖: V7-COGNITION-P2-067
预估: 40 min
文件:
  - packages/v7-cognition/src/v7_cognition/belief/bayesian.py
```

**步骤**:`def bayesian_update(belief, observation, likelihood_ratio) -> Belief`,property test 保证 confidence ∈ [0, 1]

**Commit**: `feat(cognition): add Bayesian update with property-based tests`

---

#### V7-COGNITION-P2-069 — BeliefStore + Decay

```yaml
依赖: V7-COGNITION-P2-068
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/belief/store.py
  - packages/v7-cognition/src/v7_cognition/belief/decay.py
```

**Commit**: `feat(cognition): add BeliefStore with add/update/decay`

---

#### V7-COGNITION-P2-070 — Contradiction 检测

```yaml
依赖: V7-COGNITION-P2-069
预估: 40 min
文件:
  - packages/v7-cognition/src/v7_cognition/belief/contradiction.py
```

**Commit**: `feat(cognition): add Belief contradiction detector`

---

### 3.5 v7-cognition Intent Understanding

#### V7-COGNITION-P2-071 — Intent Parser(语义层)

```yaml
依赖: V7-COGNITION-P2-070
预估: 50 min
文件:
  - packages/v7-cognition/src/v7_cognition/intent/parser.py
```

**Commit**: `feat(cognition): add Intent Parser (semantic layer)`

---

#### V7-COGNITION-P2-072 — Intent Analyzer(语用层)

```yaml
依赖: V7-COGNITION-P2-071
预估: 40 min
文件:
  - packages/v7-cognition/src/v7_cognition/intent/analyzer.py
```

**Commit**: `feat(cognition): add Intent Analyzer (pragmatic layer)`

---

#### V7-COGNITION-P2-073 — Intent Reasoner(对话层)

```yaml
依赖: V7-COGNITION-P2-072
预估: 50 min
文件:
  - packages/v7-cognition/src/v7_cognition/intent/reasoner.py
```

**Commit**: `feat(cognition): add Intent Reasoner (dialogue layer)`

---

### 3.6 v7-cognition Knowledge Graph

#### V7-COGNITION-P2-074 — KG Operations(triplet/entity/relation)

```yaml
依赖: V7-COGNITION-P2-073
预估: 70 min
文件:
  - packages/v7-cognition/src/v7_cognition/knowledge/kg.py
```

**Commit**: `feat(cognition): add Knowledge Graph operations on top of GraphStore`

---

**Phase 2 完成度检查**:
- [ ] Constraint Graph 4 种边工作
- [ ] Drift detection < 100ms
- [ ] I-12 propagation 触发正确
- [ ] 6 层记忆全部实现
- [ ] 贝叶斯更新 property test 通过
- [ ] 5 阶段需求工程流水线跑通

---

## 四、Phase 3:任务编排 + 多 Agent 协议(Week 11-16)

### 4.1 v7-services Orchestration

#### V7-SERVICES-P3-075 — Orchestrator

```yaml
依赖: V7-COGNITION-P2-074
预估: 80 min
文件:
  - packages/v7-services/pyproject.toml
  - packages/v7-services/src/v7_services/orchestration/orchestrator.py
```

**Commit**: `feat(services): scaffold v7-services and V7TaskOrchestrator`

---

#### V7-SERVICES-P3-076 — Scheduler(Cron + Interval)

```yaml
依赖: V7-SERVICES-P3-075
预估: 60 min
文件:
  - packages/v7-services/src/v7_services/orchestration/scheduler.py
```

**Commit**: `feat(services): add Scheduler with croniter`

---

#### V7-SERVICES-P3-077 — Executor(Durable execution)

```yaml
依赖: V7-SERVICES-P3-076
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/orchestration/executor.py
```

**Commit**: `feat(services): add durable Executor with checkpoint-based retry`

---

#### V7-SERVICES-P3-078 — Conditions + History(Event Sourcing)

```yaml
依赖: V7-SERVICES-P3-077
预估: 60 min
文件:
  - packages/v7-services/src/v7_services/orchestration/conditions.py
  - packages/v7-services/src/v7_services/orchestration/history.py
```

**Commit**: `feat(services): add Conditions engine and Event-Sourced history`

---

#### V7-SERVICES-P3-079 — 5 Task Types(Scheduled/OneTime/Conditional/Hook/Dependent)

```yaml
依赖: V7-SERVICES-P3-078
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/orchestration/tasks/scheduled.py
  - packages/v7-services/src/v7_services/orchestration/tasks/one_time.py
  - packages/v7-services/src/v7_services/orchestration/tasks/conditional.py
  - packages/v7-services/src/v7_services/orchestration/tasks/hook_triggered.py
  - packages/v7-services/src/v7_services/orchestration/tasks/dependent.py
```

**Commit**: `feat(services): add 5 task types (Scheduled/OneTime/Conditional/Hook/Dependent)`

---

### 4.2 v7-services Multi-Agent 协议

#### V7-SERVICES-P3-080 — Delegate(同步 in-turn)

```yaml
依赖: V7-SERVICES-P3-079
预估: 50 min
文件:
  - packages/v7-services/src/v7_services/multiagent/delegate.py
```

**Commit**: `feat(multiagent): add Delegate (sync in-turn)`

---

#### V7-SERVICES-P3-081 — Kanban(异步 durable)

```yaml
依赖: V7-SERVICES-P3-080
预估: 60 min
文件:
  - packages/v7-services/src/v7_services/multiagent/kanban.py
```

**Commit**: `feat(multiagent): add Kanban (async durable)`

---

#### V7-SERVICES-P3-082 — Cron(定时调度)

```yaml
依赖: V7-SERVICES-P3-081
预估: 40 min
文件:
  - packages/v7-services/src/v7_services/multiagent/cron.py
```

**Commit**: `feat(multiagent): add Cron`

---

#### V7-SERVICES-P3-083 — CNP(Smith 1980,完整 6 阶段)

```yaml
依赖: V7-SERVICES-P3-082
预估: 120 min(分 2 子任务:task 083a announce/bid/award;083b execute/report/verify)
文件:
  - packages/v7-services/src/v7_services/multiagent/contract_net.py
  - packages/v7-services/tests/functional/test_cnp_workflow.py
```

**步骤**:完整实现 v7_impl/03 §5.1 的 6 阶段
1. announce
2. bid
3. award
4. execute
5. report
6. verify

**Commit**: `feat(multiagent): add Contract Net Protocol (Smith 1980)`

---

#### V7-SERVICES-P3-084 — Auction(Vickrey + Combinatorial)

```yaml
依赖: V7-SERVICES-P3-083
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/multiagent/auction.py
```

**Commit**: `feat(multiagent): add Vickrey + Combinatorial Auction`

---

#### V7-SERVICES-P3-085 — Consensus(Raft-inspired)

```yaml
依赖: V7-SERVICES-P3-084
预估: 120 min
文件:
  - packages/v7-services/src/v7_services/multiagent/consensus.py
```

**Commit**: `feat(multiagent): add Raft-inspired Consensus (T-7)`

---

#### V7-SERVICES-P3-086 — Deadlock Detection(WFG + Banker's)

```yaml
依赖: V7-SERVICES-P3-085
预估: 100 min
文件:
  - packages/v7-services/src/v7_services/multiagent/deadlock.py
```

**步骤**:WFG O(V+E) 检测 + Dijkstra 银行家预防 + Wound-Wait 恢复

**Commit**: `feat(multiagent): add Deadlock Detection (T-3 + Banker's)`

---

#### V7-SERVICES-P3-087 — Race Resolution(Priority Inheritance)

```yaml
依赖: V7-SERVICES-P3-086
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/multiagent/race.py
```

**Commit**: `feat(multiagent): add Priority Inheritance (T-4)`

---

#### V7-SERVICES-P3-088 — Supervisor Pattern(Monitor-Actor)

```yaml
依赖: V7-SERVICES-P3-087
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/multiagent/supervisor.py
```

**Commit**: `feat(multiagent): add Monitor-Actor Supervisor Pattern`

---

### 4.3 v7-services Hooks(35 事件)

#### V7-SERVICES-P3-089 — 35 Hook 事件定义

```yaml
依赖: V7-SERVICES-P3-088
预估: 40 min
文件:
  - packages/v7-services/src/v7_services/hooks/events.py
```

**Commit**: `feat(hooks): define 35 hook events aligned with Claude Code`

---

#### V7-SERVICES-P3-090 — Hook Registry + Executor(6 种类型)

```yaml
依赖: V7-SERVICES-P3-089
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/hooks/registry.py
  - packages/v7-services/src/v7_services/hooks/executor.py
```

**步骤**:HookType: command/http/prompt/python/webhook/agent

**Commit**: `feat(hooks): add Hook Registry and 6-type Executor`

---

#### V7-SERVICES-P3-091 — 内置 Hooks(security/auto_format/auto_commit)

```yaml
依赖: V7-SERVICES-P3-090
预估: 50 min
文件:
  - packages/v7-services/src/v7_services/hooks/builtin/security.py
  - packages/v7-services/src/v7_services/hooks/builtin/auto_format.py
  - packages/v7-services/src/v7_services/hooks/builtin/auto_commit.py
```

**Commit**: `feat(hooks): add built-in hooks (security/format/commit)`

---

### 4.4 v7-services Task Lifecycle

#### V7-SERVICES-P3-092 — 14 State Petri Net(对应 v7/15_TASK_LIFECYCLE)

```yaml
依赖: V7-SERVICES-P3-091
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/lifecycle/state_machine.py
```

**Commit**: `feat(lifecycle): add 14-state Petri Net for Task Lifecycle`

---

#### V7-SERVICES-P3-093 — Liveness Monitor(I-9)

```yaml
依赖: V7-SERVICES-P3-092
预估: 50 min
文件:
  - packages/v7-services/src/v7_services/lifecycle/liveness.py
```

**Commit**: `feat(lifecycle): add Liveness Monitor (I-9)`

---

**Phase 3 完成度检查**:
- [ ] CNP 6 阶段跑通(集成测试)
- [ ] Auction 2 种形式跑通
- [ ] Consensus 5 agent 达成
- [ ] WFG 死锁检测 < 100ms
- [ ] Priority Inheritance 限制 inversion
- [ ] 35 Hook 事件全部注册
- [ ] 14 状态转换正确

---

## 五、Phase 4:Memory + Tools + MCP/A2A(Week 17-22)

### 5.1 v7-cognition Vector & Graph 接入

#### V7-COGNITION-P4-094 — Vector-backed BeliefStore

```yaml
依赖: V7-COGNITION-P2-074
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/belief/vector_store.py
```

**Commit**: `feat(cognition): add Vector-backed BeliefStore with semantic search`

---

#### V7-COGNITION-P4-095 — Embedding Adapter

```yaml
依赖: V7-COGNITION-P4-094
预估: 50 min
文件:
  - packages/v7-cognition/src/v7_cognition/memory/embedding.py
```

**Commit**: `feat(cognition): add Embedding adapter (Voyage/OpenAI)`

---

### 5.2 v7-agents Agent Profiles

#### V7-AGENTS-P4-096 — AgentProfile + Executor

```yaml
依赖: V7-COGNITION-P4-095
预估: 60 min
文件:
  - packages/v7-agents/pyproject.toml
  - packages/v7-agents/src/v7_agents/__init__.py
  - packages/v7-agents/src/v7_agents/profile.py
  - packages/v7-agents/src/v7_agents/executor.py
```

**Commit**: `feat(agents): scaffold v7-agents with Profile and Executor`

---

#### V7-AGENTS-P4-097 — Workflow 5 种范式

```yaml
依赖: V7-AGENTS-P4-096
预估: 100 min
文件:
  - packages/v7-agents/src/v7_agents/workflow.py
```

**步骤**:Prompt Chain / Routing / Parallel / Orchestrator-Worker / Evaluator-Optimizer(参考 Anthropic Building Effective Agents)

**Commit**: `feat(agents): add 5 Workflow paradigms (Anthropic-aligned)`

---

#### V7-AGENTS-P4-098 — 5 Subagent 内置

```yaml
依赖: V7-AGENTS-P4-097
预估: 90 min
文件:
  - packages/v7-agents/src/v7_agents/subagents/manager.py
  - packages/v7-agents/profiles/explore.yaml
  - packages/v7-agents/profiles/plan.yaml
  - packages/v7-agents/profiles/code-reviewer.yaml
  - packages/v7-agents/profiles/debugger.yaml
  - packages/v7-agents/profiles/security-auditor.yaml
```

**Commit**: `feat(agents): add 5 built-in subagent profiles`

---

#### V7-AGENTS-P4-099 — System Prompt 组件化 + Cache

```yaml
依赖: V7-AGENTS-P4-098
预估: 80 min
文件:
  - packages/v7-agents/src/v7_agents/prompts/system_prompts.py
```

**Commit**: `feat(agents): add composable system prompts with cache anchors`

---

### 5.3 v7-services MCP

#### V7-SERVICES-P4-100 — MCP Client(基于官方 SDK)

```yaml
依赖: V7-AGENTS-P4-099
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/mcp/client.py
```

**Commit**: `feat(mcp): add MCP Client with tool/resource/prompt primitives`

---

#### V7-SERVICES-P4-101 — MCP Server(暴露 v7 能力)

```yaml
依赖: V7-SERVICES-P4-100
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/mcp/server.py
```

**Commit**: `feat(mcp): add MCP Server exposing v7 capabilities`

---

#### V7-SERVICES-P4-102 — MCP Manager(白名单 + 沙箱)

```yaml
依赖: V7-SERVICES-P4-101
预估: 60 min
文件:
  - packages/v7-services/src/v7_services/mcp/manager.py
```

**Commit**: `feat(mcp): add MCP Manager with whitelist and sandbox`

---

### 5.4 v7-services A2A

#### V7-SERVICES-P4-103 — A2A Client

```yaml
依赖: V7-SERVICES-P4-102
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/a2a/client.py
```

**Commit**: `feat(a2a): add A2A Client`

---

#### V7-SERVICES-P4-104 — A2A Server(Agent Card)

```yaml
依赖: V7-SERVICES-P4-103
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/a2a/server.py
  - packages/v7-services/src/v7_services/a2a/agent_card.py
```

**Commit**: `feat(a2a): add A2A Server with Agent Card`

---

#### V7-SERVICES-P4-105 — A2A Capability 协商

```yaml
依赖: V7-SERVICES-P4-104
预估: 50 min
文件:
  - packages/v7-services/src/v7_services/a2a/capability.py
```

**Commit**: `feat(a2a): add Capability negotiation`

---

### 5.5 v7-services Skills(agentskills.io)

#### V7-SERVICES-P4-106 — Skill System(加载 + 验证 + 执行)

```yaml
依赖: V7-SERVICES-P4-105
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/skills/loader.py
  - packages/v7-services/src/v7_services/skills/validator.py
  - packages/v7-services/src/v7_services/skills/executor.py
```

**Commit**: `feat(skills): add agentskills.io-compatible Skill system`

---

### 5.6 v7-services Tools

#### V7-SERVICES-P4-107 — Tool System(注册 + 调用 + 权限)

```yaml
依赖: V7-SERVICES-P4-106
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/tools/registry.py
  - packages/v7-services/src/v7_services/tools/invoker.py
  - packages/v7-services/src/v7_services/tools/permissions.py
```

**Commit**: `feat(tools): add Tool System with permission gating`

---

#### V7-SERVICES-P4-108 — 内置 Tool(Bash/Read/Write/Edit/WebFetch)

```yaml
依赖: V7-SERVICES-P4-107
预估: 100 min
文件:
  - packages/v7-services/src/v7_services/tools/builtin/bash.py
  - packages/v7-services/src/v7_services/tools/builtin/read.py
  - packages/v7-services/src/v7_services/tools/builtin/write.py
  - packages/v7-services/src/v7_services/tools/builtin/edit.py
  - packages/v7-services/src/v7_services/tools/builtin/web_fetch.py
```

**Commit**: `feat(tools): add 5 built-in tools (Bash/Read/Write/Edit/WebFetch)`

---

### 5.7 Harness 升级

#### V7-CORE-P4-109 — Prompt System(组件 + Cache)

```yaml
依赖: V7-SERVICES-P4-108
预估: 80 min
文件:
  - packages/v7-core/src/v7_core/prompt/__init__.py
  - packages/v7-core/src/v7_core/prompt/builder.py
  - packages/v7-core/src/v7_core/prompt/cache.py
```

**Commit**: `feat(core): add Prompt System with cache anchor management (I-4)`

---

#### V7-CORE-P4-110 — Harness 12-factor

```yaml
依赖: V7-CORE-P4-109
预估: 80 min
文件:
  - packages/v7-core/src/v7_core/harness_12factor.py
```

**Commit**: `feat(core): add Harness 12-factor compliance checks`

---

**Phase 4 完成度检查**:
- [ ] 6 层记忆持久化 + 检索
- [ ] Vector-backed BeliefStore 语义搜索 < 50ms
- [ ] MCP 与至少 3 个 server 集成(测试)
- [ ] A2A 与至少 2 个 server 集成
- [ ] Cache hit rate ≥ 90%
- [ ] Sandbox 3 backend 切换零代码改动
- [ ] 5 个内置 Tool + 5 个 Profile 工作

---

## 六、Phase 5:Learning + Quality + PMP(Week 23-28)

### 6.1 v7-services Safety/Security/Quality

#### V7-SERVICES-P5-111 — PolicyEngine(完整版)

```yaml
依赖: V7-CORE-P4-110
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/safety/policy.py
```

**Commit**: `feat(safety): add PolicyEngine with OPA-style rules`

---

#### V7-SERVICES-P5-112 — Moderator + PII Filter

```yaml
依赖: V7-SERVICES-P5-111
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/safety/moderator.py
  - packages/v7-services/src/v7_services/safety/pii_filter.py
```

**Commit**: `feat(safety): add Moderator and PII Filter (7 patterns)`

---

#### V7-SERVICES-P5-113 — Injection Detector(9 模式)

```yaml
依赖: V7-SERVICES-P5-112
预估: 70 min
文件:
  - packages/v7-services/src/v7_services/safety/injection_detector.py
```

**Commit**: `feat(safety): add Prompt Injection Detector (9 patterns)`

---

#### V7-SERVICES-P5-114 — IAM + Secret + Audit

```yaml
依赖: V7-SERVICES-P5-113
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/security/iam.py
  - packages/v7-services/src/v7_services/security/secret_manager.py
  - packages/v7-services/src/v7_services/security/audit.py
```

**Commit**: `feat(security): add IAM, SecretManager, AuditLog`

---

#### V7-SERVICES-P5-115 — 5-Level Validation(Schema/Policy/Invariant/Acceptance/Cross)

```yaml
依赖: V7-SERVICES-P5-114
预估: 90 min
文件:
  - packages/v7-services/src/v7_services/quality/five_level_check.py
```

**Commit**: `feat(quality): add 5-Level Validation pipeline`

---

### 6.2 v7-services PMP

#### V7-SERVICES-P5-116 — WBS + RACI

```yaml
依赖: V7-SERVICES-P5-115
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/pmp/wbs.py
  - packages/v7-services/src/v7_services/pmp/raci.py
```

**Commit**: `feat(pmp): add WBS and RACI`

---

#### V7-SERVICES-P5-117 — Risk Register + Monte Carlo

```yaml
依赖: V7-SERVICES-P5-116
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/pmp/risk_register.py
  - packages/v7-services/src/v7_services/pmp/monte_carlo.py
```

**Commit**: `feat(pmp): add Risk Register with Monte Carlo simulation`

---

#### V7-SERVICES-P5-118 — Change Control + Baseline

```yaml
依赖: V7-SERVICES-P5-117
预估: 70 min
文件:
  - packages/v7-services/src/v7_services/pmp/change_control.py
```

**Commit**: `feat(pmp): add Change Control with baselines`

---

### 6.3 v7-cognition Learning Loop

#### V7-COGNITION-P5-119 — Reflection Engine(元认知循环)

```yaml
依赖: V7-SERVICES-P5-118
预估: 90 min
文件:
  - packages/v7-cognition/src/v7_cognition/learning/reflection.py
```

**Commit**: `feat(learning): add Reflection Engine (Monitoring/Evaluation/Planning/Adjustment)`

---

#### V7-COGNITION-P5-120 — Devil's Advocate(反理性化)

```yaml
依赖: V7-COGNITION-P5-119
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/learning/devils_advocate.py
```

**Commit**: `feat(learning): add Devil's Advocate for anti-rationalization`

---

#### V7-COGNITION-P5-121 — 4 类信号(Effective/Novel/Harmful/Insight)

```yaml
依赖: V7-COGNITION-P5-120
预估: 70 min
文件:
  - packages/v7-cognition/src/v7_cognition/learning/signals.py
```

**Commit**: `feat(learning): add 4 signal types (Effective/Novel/Harmful/Insight)`

---

#### V7-COGNITION-P5-122 — Skill Curator(治理)

```yaml
依赖: V7-COGNITION-P5-121
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/learning/curator.py
```

**Commit**: `feat(learning): add Skill Curator with policy-based governance`

---

#### V7-COGNITION-P5-123 — Skill Evolution(基于 effectiveness)

```yaml
依赖: V7-COGNITION-P5-122
预估: 60 min
文件:
  - packages/v7-cognition/src/v7_cognition/learning/skill_evolution.py
```

**Commit**: `feat(learning): add Skill Evolution with effectiveness tracking`

---

**Phase 5 完成度检查**:
- [ ] 4 类学习信号工作
- [ ] Reflection 必有 file:line 证据
- [ ] 5 级校验流水线跑通
- [ ] PMP 12 原则映射
- [ ] Change Control 流程完整
- [ ] Devil's Advocate 独立 LLM 实例

---

## 七、Phase 6:Operations + Channels + Delivery(Week 29-36)

### 7.1 v7-channels 17 通道

#### V7-CHANNELS-P6-124 — ChannelAdapter Protocol + Gateway

```yaml
依赖: V7-COGNITION-P5-123
预估: 60 min
文件:
  - packages/v7-channels/pyproject.toml
  - packages/v7-channels/src/v7_channels/__init__.py
  - packages/v7-channels/src/v7_channels/adapter.py
  - packages/v7-channels/src/v7_channels/gateway.py
  - packages/v7-channels/src/v7_channels/session_router.py
```

**Commit**: `feat(channels): scaffold v7-channels with Gateway`

---

#### V7-CHANNELS-P6-125 — CLI/HTTP/WebSocket/SSE Channel

```yaml
依赖: V7-CHANNELS-P6-124
预估: 90 min
文件:
  - packages/v7-channels/src/v7_channels/cli_channel.py
  - packages/v7-channels/src/v7_channels/http_channel.py
  - packages/v7-channels/src/v7_channels/websocket_channel.py
  - packages/v7-channels/src/v7_channels/sse_channel.py
```

**Commit**: `feat(channels): add CLI/HTTP/WebSocket/SSE channels`

---

#### V7-CHANNELS-P6-126 — Slack/Discord/Telegram/Email Channel

```yaml
依赖: V7-CHANNELS-P6-125
预估: 100 min
文件:
  - packages/v7-channels/src/v7_channels/slack_channel.py
  - packages/v7-channels/src/v7_channels/discord_channel.py
  - packages/v7-channels/src/v7_channels/telegram_channel.py
  - packages/v7-channels/src/v7_channels/email_channel.py
```

**Commit**: `feat(channels): add Slack/Discord/Telegram/Email channels`

---

#### V7-CHANNELS-P6-127 — Voice/Web/微信/钉钉(可选)

```yaml
依赖: V7-CHANNELS-P6-126
预估: 120 min(按需)
文件: ...
```

**Commit**: `feat(channels): add optional channels (voice/web/wechat/dingtalk)`

---

### 7.2 v7-cli CLI/TUI

#### V7-CLI-P6-128 — v7-cli 骨架(Typer)

```yaml
依赖: V7-CHANNELS-P6-127
预估: 50 min
文件:
  - packages/v7-cli/pyproject.toml
  - packages/v7-cli/src/v7_cli/__init__.py
  - packages/v7-cli/src/v7_cli/main.py
```

**Commit**: `feat(cli): scaffold v7-cli with Typer`

---

#### V7-CLI-P6-129 — 12 个子命令(run/exec/chat/init/import/status/logs/config/mcp/skills/blueprints/auth)

```yaml
依赖: V7-CLI-P6-128
预估: 90 min
文件:
  - packages/v7-cli/src/v7_cli/commands/{run,exec,chat,init,import_cc,import_codex,status,logs,config,mcp,skills,blueprints,auth}.py
```

**Commit**: `feat(cli): add 12 subcommands`

---

#### V7-CLI-P6-130 — TUI(Textual)

```yaml
依赖: V7-CLI-P6-129
预估: 100 min
文件:
  - packages/v7-cli/src/v7_cli/tui/app.py
  - packages/v7-cli/src/v7_cli/tui/screens/{chat,status,tasks,logs}.py
  - packages/v7-cli/src/v7_cli/tui/widgets.py
```

**Commit**: `feat(cli): add TUI with Textual (chat/status/tasks/logs)`

---

### 7.3 v7-app HTTP API

#### V7-CHANNELS-P6-131 — FastAPI HTTP Server

```yaml
依赖: V7-CLI-P6-130
预估: 80 min
文件:
  - packages/v7-channels/src/v7_channels/http/server.py
  - packages/v7-channels/src/v7_channels/http/routes.py
```

**Commit**: `feat(http): add FastAPI server with OpenAPI`

---

#### V7-CHANNELS-P6-132 — Dashboard API

```yaml
依赖: V7-CHANNELS-P6-131
预估: 60 min
文件:
  - packages/v7-channels/src/v7_channels/http/dashboard.py
```

**Commit**: `feat(http): add Dashboard API endpoints`

---

### 7.4 v7-services Resilience

#### V7-SERVICES-P6-133 — Failure Modes(FMEA)

```yaml
依赖: V7-CHANNELS-P6-132
预估: 60 min
文件:
  - packages/v7-services/src/v7_services/resilience/failure_modes.py
```

**Commit**: `feat(resilience): add FMEA-based Failure Modes catalog`

---

#### V7-SERVICES-P6-134 — Fallback + Recovery

```yaml
依赖: V7-SERVICES-P6-133
预估: 70 min
文件:
  - packages/v7-services/src/v7_services/resilience/fallback.py
  - packages/v7-services/src/v7_services/resilience/recovery.py
```

**Commit**: `feat(resilience): add Fallback and Recovery strategies`

---

#### V7-SERVICES-P6-135 — Disaster Recovery + Chaos

```yaml
依赖: V7-SERVICES-P6-134
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/resilience/disaster_recovery.py
  - packages/v7-services/src/v7_services/resilience/chaos.py
```

**Commit**: `feat(resilience): add DR plan and Chaos Engineering harness`

---

### 7.5 v7-services Cost Optimization + Blueprints

#### V7-SERVICES-P6-136 — Cost Tracker

```yaml
依赖: V7-SERVICES-P6-135
预估: 70 min
文件:
  - packages/v7-services/src/v7_services/cost/tracker.py
  - packages/v7-services/src/v7_services/cost/optimizer.py
```

**Commit**: `feat(cost): add Cost Tracker and Optimizer`

---

#### V7-SERVICES-P6-137 — Blueprint Ecosystem

```yaml
依赖: V7-SERVICES-P6-136
预估: 80 min
文件:
  - packages/v7-services/src/v7_services/blueprints/registry.py
  - packages/v7-services/src/v7_services/blueprints/gossip.py
```

**Commit**: `feat(blueprints): add Blueprint Ecosystem with Gossip sync`

---

### 7.6 集成测试 + 端到端

#### V7-TESTING-P6-138 — 50 任务基准测试

```yaml
依赖: V7-SERVICES-P6-137
预估: 90 min
文件:
  - packages/v7-benchmarks/scenarios/50_tasks.json
  - packages/v7-benchmarks/scenarios/learning_curve.json
```

**Commit**: `test(bench): add 50-task benchmark suite and learning curve scenarios`

---

#### V7-TESTING-P6-139 — E2E CLI 测试(Playwright)

```yaml
依赖: V7-TESTING-P6-138
预估: 90 min
文件:
  - tests/e2e/test_cli_workflow.py
  - tests/e2e/test_tui.py
  - tests/e2e/test_dashboard.py
```

**Commit**: `test(e2e): add CLI/TUI/Dashboard E2E tests (Playwright)`

---

#### V7-TESTING-P6-140 — Chaos Test(月度)

```yaml
依赖: V7-TESTING-P6-139
预估: 60 min
文件:
  - tests/chaos/test_network_partition.py
  - tests/chaos/test_redis_failure.py
  - tests/chaos/test_llm_timeout.py
```

**Commit**: `test(chaos): add monthly chaos scenarios`

---

#### V7-TESTING-P6-141 — 形式化定理验证(7 个)

```yaml
依赖: V7-TESTING-P6-140
预估: 120 min
文件:
  - tests/formal/test_t1_cognitive_boundedness.py
  - tests/formal/test_t2_drift_detection.py
  - tests/formal/test_t3_deadlock.py
  - tests/formal/test_t4_priority_inheritance.py
  - tests/formal/test_t5_cache_sacred.py
  - tests/formal/test_t6_compaction.py
  - tests/formal/test_t7_consensus_liveness.py
```

**Commit**: `test(formal): add verification for all 7 formal theorems`

---

**Phase 6 完成度检查**:
- [ ] 17 Channel 全部接入
- [ ] TUI + Dashboard + CLI 全部可用
- [ ] 50 任务基准 vs Claude Code +30%
- [ ] 第 10 次重复任务耗时 -40%
- [ ] Chaos test 通过
- [ ] RPO ≤ 1h, RTO ≤ 4h
- [ ] 7 形式化定理全部验证

---

## 八、跨阶段主题任务

### 8.1 文档与示例

#### V7-DOC-X-142 — API 自动生成(MkDocs)

```yaml
依赖: V7-CORE-P1-054
预估: 60 min
文件:
  - mkdocs.yml
  - docs/api/*.md
```

**Commit**: `docs(api): enable mkdocstrings for auto API docs`

---

#### V7-DOC-X-143 — 用户教程(10 篇)

```yaml
依赖: V7-DOC-X-142
预估: 100 min
文件: docs/tutorials/*.md
```

**Commit**: `docs(tutorials): add 10 getting-started tutorials`

---

### 8.2 性能与基准

#### V7-PERF-X-144 — 基准测试套件

```yaml
依赖: V7-CORE-P4-110
预估: 90 min
文件:
  - packages/v7-benchmarks/src/v7_benchmarks/{kernel,memory,context,multiagent}_bench.py
```

**Commit**: `test(bench): add comprehensive benchmark suite`

---

### 8.3 监控与可观测性集成

#### V7-OBS-X-145 — Prometheus 指标 + Grafana Dashboard

```yaml
依赖: V7-INFRA-P0-022
预估: 80 min
文件:
  - ops/grafana/dashboards/*.json
  - ops/prometheus/alerts.yml
```

**Commit**: `ops(observability): add Grafana dashboards and Prometheus alerts`

---

## 九、任务统计

### 9.1 总任务数

| Phase | 任务数 | 估计总时间 |
|-------|--------|-----------|
| Phase 0 | 30 | ~14h |
| Phase 1 | 24 | ~18h |
| Phase 2 | 20 | ~16h |
| Phase 3 | 19 | ~17h |
| Phase 4 | 17 | ~14h |
| Phase 5 | 13 | ~12h |
| Phase 6 | 18 | ~16h |
| 跨阶段 | 4 | ~6h |
| **总计** | **145** | **~113h** |

> AI 完成时间约为人工的 3-5 倍压缩,实际 AI 执行 ~25-35 小时(连续运行)。

### 9.2 任务类型分布

| 类型 | 数量 | 占比 |
|------|------|------|
| 数据类/Schema | 18 | 12% |
| 算法/纯函数 | 22 | 15% |
| Adapter/Protocol | 25 | 17% |
| 协议/集成 | 20 | 14% |
| 测试/基准 | 14 | 10% |
| 文档/CI/工具 | 12 | 8% |
| 其他(集成/Sprint) | 34 | 24% |

### 9.3 风险任务(需要重点关注)

| 任务 | 风险 | 缓解 |
|------|------|------|
| V7-CORE-P1-052 | 主循环代码难压缩到 250 行 | 拆分 helper,严控逻辑 |
| V7-COGNITION-P2-065 | Drift detection < 100ms 性能 | caching + lazy + 索引 |
| V7-SERVICES-P3-085 | Consensus 复杂度高 | 简化 Raft(单 leader + term) |
| V7-COGNITION-P2-062 | Compressor 4 级实现难 | 用 LiteLLM + 简单 prompt |
| V7-TESTING-P6-141 | 形式化定理验证 | 改为经验性 property test |

---

## 十、任务执行协议(AI Coding Agent 必读)

### 10.1 单任务 11 步法

```yaml
step_1_read_context:
  必须读:
    - 本任务卡(本文件对应章节)
    - 相关设计文档(v7/xx_xxx.md)
    - 关联任务卡(前置任务)
  产出:理解本任务的输入、输出、约束

step_2_red_test:
  先写 test_xxx.py
  运行 pytest 必须失败
  覆盖率 0%(只有新测试)

step_3_implement:
  编写 src/xxx.py
  让所有测试通过
  代码 ≤ 估计行数

step_4_lint:
  uv run ruff check .
  uv run ruff format --check .
  全部 0 error

step_5_type_check:
  uv run mypy packages/ --strict --ignore-missing-imports
  0 error

step_6_unit_test:
  uv run pytest tests/unit -x
  全部通过
  覆盖率 ≥ 任务阈值

step_7_coverage_check:
  uv run pytest --cov=packages --cov-fail-under=95
  必须 ≥ 95%

step_8_double_verify:
  AI 自查:
    - 是否符合设计文档?
    - 是否符合 v7 哲学?
    - 是否满足 12 条不变量?
    - 是否有 magic number/print/全局状态?
    - 是否类型完整?
    - 是否有 docstring?

step_9_commit:
  git add -A
  git commit -m "<type>(<scope>): <subject>"
  格式必须 Conventional Commits

step_10_push:
  git push origin <current-branch>

step_11_update_plan:
  在本文件标记该任务为 COMPLETED
  更新 progress.md 或 next-plan 文件
```

### 10.2 任务失败协议

```yaml
attempt_1:
  行动: 读错误、定位根因、定向修复
  禁止: 重写整个文件

attempt_2:
  行动: 同一错误?换方法(不同工具/不同库)
  禁止: 重复相同操作

attempt_3:
  行动: 反思假设、查阅文档、考虑改方案
  禁止: 简单重复

after_3_fails:
  行动: 标记 BLOCKED、记录到 progress.md、告知用户
  禁止: 长时间静默重试
```

### 10.3 任务分支协议

```yaml
main_branch:
  仅受保护、code review 后 merge

feature_branch_per_phase:
  feat/phase-N
  每个 Phase 一个分支

feature_branch_per_task:
  feat/task-XXX
  可选,粒度细时使用

merge_to_phase:
  任务完成后 PR → feat/phase-N
  Phase 完成后 PR → main
```

### 10.4 任务粒度再次强调

| ✅ 可在一次请求完成 | ❌ 需拆分 |
|-------------------|----------|
| 单一 Pydantic 模型 + 测试 | 整个子系统重构 |
| 单一算法 + property test | 跨包集成 |
| 单一 Adapter Protocol + 1 个实现 | 完整多 Agent 协议 |
| 单一 Hook 事件 + executor | 完整 CI 流水线 |

**判断标准**:任务执行后,单元测试可通过,git 可提交,即视为成功。

### 10.5 完成定义(DoD)

- [ ] 代码写完(符合编码规范)
- [ ] 单元测试通过(覆盖率 ≥ 阈值)
- [ ] ruff + mypy 通过
- [ ] 二次核验自查通过
- [ ] git commit + push
- [ ] 当前 Phase 进度文档更新
- [ ] 无 TODO/FIXME 遗留(允许文档型 TODO)

---

## 十一、关键不变量贯穿检查

每个任务的二次核验必须回答:

| 不变量 | 任务自检问题 |
|--------|-------------|
| I-1 全文本接口 | 是否所有 I/O 都是 JSON/Markdown? |
| I-2 必有 Observation | Action 后是否产生 Observation? |
| I-3 可重放 | 是否 append-only 写入? |
| I-4 Cache Sacred | system prompt 是否字节稳定? |
| I-5 全 Adapter 化 | 是否走 Protocol 接口? |
| I-6 OTel | 关键路径是否有 span? |
| I-7 结构化错误 | 异常是否是 V7Error 子类? |
| I-8 Requirement Consistency | 是否有 constraint 检查? |
| I-9 Task Liveness | 任务有超时吗? |
| I-10 Deadlock-free | 共享资源是否序列化? |
| I-11 Race-safe | 并发原语是否正确? |
| I-12 Constraint Propagation | belief 更新是否触发 constraint? |

---

## 十二、术语速查

| 缩写 | 全称 |
|------|------|
| WFG | Wait-For Graph |
| CNP | Contract Net Protocol |
| OTel | OpenTelemetry |
| OPA | Open Policy Agent |
| ORM | Object-Relational Mapping |
| DI | Dependency Injection |
| SLA | Service-Level Agreement |
| SLO | Service-Level Objective |
| RPO | Recovery Point Objective |
| RTO | Recovery Time Objective |
| SBOM | Software Bill of Materials |
| CVE | Common Vulnerabilities and Exposures |
| FMEA | Failure Modes and Effects Analysis |
| NIAH | Needle in a Haystack |

---

## 十三、进度追踪

每次任务完成后,在本文档追加记录(简洁):

```markdown
| 任务 ID | 完成日期 | Commit Hash | 备注 |
|---------|---------|-------------|------|
| V7-SHARED-P0-001 | 2026-06-23 | abc1234 | 一次性通过 |
| V7-SHARED-P0-002 | 2026-06-23 | def5678 | 二次修复 conftest |
| ... | ... | ... | ... |
```

更详细的进度(成功/失败/笔记)记录到 `progress.md`。

---

> **下一步**: 阅读 [12_PHASED_ROLLOUT.md](./12_PHASED_ROLLOUT.md) 了解 12 月分阶段上线计划。