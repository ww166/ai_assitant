# v7 编码规范(工业级)

> 工业级代码质量要求。代码质量不是 nice-to-have,是 v7 必须的工程纪律。

---

## 一、设计原则

### 1.1 核心原则

| 原则 | 描述 | 违反后果 |
|------|------|---------|
| **单一职责** | 一个类/函数只做一件事 | PR 拒绝 |
| **开闭** | 对扩展开放,对修改关闭 | 重构 |
| **里氏替换** | 子类必须可替换父类 | 必须测试 |
| **接口隔离** | 接口最小化 | 必须拆分 |
| **依赖倒置** | 依赖抽象,非具体 | 必须重构 |
| **DRY** | 不重复代码 | 必须提取 |
| **YAGNI** | 不实现未需要功能 | 必须删除 |
| **KISS** | 简单优先 | 必须简化 |
| **组合优于继承** | 用组合而非继承 | 必须重构 |

### 1.2 反模式(禁止)

| 反模式 | 后果 |
|--------|------|
| ❌ 大文件(> 500 行) | 必须拆分 |
| ❌ 深嵌套(> 4 层) | 必须重构 |
| ❌ Magic numbers | 必须用常量 |
| ❌ `print()` 调试 | 必须用 logger |
| ❌ `except Exception:` | 必须具体异常 |
| ❌ `from typing import *` | 必须具体 |
| ❌ 全局可变状态 | 必须封装 |
| ❌ 循环导入 | 必须重构 |
| ❌ 函数 > 50 行 | 必须拆分 |
| ❌ 类 > 300 行 | 必须拆分 |
| ❌ 字典作为通用结构 | 必须用 Pydantic |
| ❌ `assert` 用于业务逻辑 | 必须用 raise |

---

## 二、Python 风格

### 2.1 行长度与格式

```python
# 行长度: 100 字符(非 79)
# 格式: ruff 默认(black 兼容)
# 引号: 双引号(包含单引号时用单引号)
# 缩进: 4 空格(非 Tab)
# 尾随逗号: 强制

# 好的
def calculate_total(
    items: list[Item],
    tax_rate: float = 0.0,
    *,
    discount: float = 0.0,
    currency: str = "USD",
) -> Money:
    """计算总价。"""
    ...


# 不好的
def calculate_total(items: list[Item], tax_rate: float = 0.0, discount: float = 0.0, currency: str = "USD"):
    ...
```

### 2.2 import 顺序

```python
# 1. 标准库(按字母)
import asyncio
import logging
from datetime import datetime
from typing import Any

# 2. 第三方库(按字母)
import aiohttp
import structlog
from pydantic import BaseModel, Field

# 3. 本地库(按字母)
from v7_core import Kernel, KernelState
from v7_shared import V7Error

# 4. 类型检查(必须放最后)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v7_services import Orchestrator
```

---

## 三、命名规范

### 3.1 文件 / 模块

```python
# 文件名: snake_case
kernel_loop.py
belief_store.py
contract_net.py

# 测试文件: test_<module>.py
test_kernel_loop.py
test_belief_store.py

# Fixture: conftest.py
```

### 3.2 类

```python
# 类名: PascalCase
class KernelLoop:
    pass

class BeliefStore:
    pass

# 抽象类
class AbstractMemoryLayer(ABC):
    pass

# 接口(Protocol)
class PersistenceAdapter(Protocol):
    pass

# 异常
class V7Error(Exception):
    pass

class CacheInvariantViolation(V7Error):
    pass

# Mixin
class LoggedMixin:
    pass
```

### 3.3 函数 / 方法

```python
# 函数名: snake_case
def update_belief():
    pass

def get_active_constraints() -> list[Constraint]:
    pass

# 异步函数: 无前缀(类型注解表明)
async def fetch_data() -> Data:        # ✓
async def async_fetch() -> Data:        # ✗

# 私有: _ 前缀
def _validate_internal():
    pass

# 类方法: cls
@classmethod
def from_id(cls, id: str) -> Self:
    return cls(id=id)

# 静态方法: 无 self/cls
@staticmethod
def is_valid_id(id: str) -> bool:
    return bool(re.match(r"^v7_[a-z0-9_]+$", id))
```

### 3.4 变量

```python
# 局部变量: snake_case
user_input = "hello"
cost_budget_usd = 50.0

# 全局常量: UPPER_SNAKE
MAX_TOKENS = 200_000
DEFAULT_CACHE_TTL = 300

# 类常量
class Const:
    MAX_RETRIES = 3
    DEFAULT_TIMEOUT = 30

# 私有变量: _ 前缀
self._internal_state = {}
```

### 3.5 类型

```python
# Type aliases
from typing import NewType

UserId = NewType("UserId", str)
GoalId = NewType("GoalId", str)

# Generic types
T = TypeVar("T")
K = TypeVar("K")
V = TypeVar("V")

# Protocols
from typing import Protocol

class Comparable(Protocol):
    def __lt__(self, other: Self) -> bool: ...
    def __eq__(self, other: object) -> bool: ...
```

---

## 四、类型注解(强制)

### 4.1 严格类型

```python
from typing import Any
from collections.abc import Iterable, Mapping, Sequence

# 所有公共函数必须有完整类型注解
def process_items(
    items: Sequence[Item],
    config: ProcessingConfig,
    *,
    parallel: bool = False,
    max_workers: int | None = None,
) -> list[ProcessedItem]:
    """处理 items。

    Args:
        items: 待处理项
        config: 处理配置
        parallel: 是否并行
        max_workers: 最大工作线程数

    Returns:
        处理后的项列表

    Raises:
        ProcessingError: 处理失败
    """
    ...


# 私有函数也必须有注解(便于测试和重构)
def _helper(data: dict[str, Any]) -> list[str]:
    ...


# 不允许使用 Any(除非绝对必要,且必须注释)
def parse(input: Any) -> dict:  # ✗
    ...

def parse(input: str | bytes) -> dict:  # ✓
    ...
```

### 4.2 泛型

```python
from typing import Generic, TypeVar

T = TypeVar("T")

class Repository(Generic[T]):
    """通用 Repository。"""
    
    async def get(self, id: str) -> T | None: ...
    async def save(self, entity: T) -> None: ...


# 使用
user_repo: Repository[User] = Repository()
goal_repo: Repository[Goal] = Repository()
```

### 4.3 协议(接口)

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class PersistenceAdapter(Protocol):
    """v7 Persistence Adapter 接口。"""
    
    async def setup(self) -> None: ...
    async def save(self, key: str, value: Any) -> None: ...
    async def load(self, key: str) -> Any | None: ...
```

---

## 五、文档字符串(强制)

### 5.1 Google 风格

```python
def fetch_user_profile(user_id: str, *, include_history: bool = False) -> UserProfile:
    """获取用户配置文件。

    根据用户 ID 从持久化层加载用户配置,可选包含历史记录。
    此函数会触发缓存加载,首次调用可能较慢。

    Args:
        user_id: 用户的唯一 ID(ULID 格式)
        include_history: 是否包含用户历史记录。默认 False。

    Returns:
        UserProfile 对象,包含用户的完整配置信息。

    Raises:
        UserNotFoundError: 用户不存在
        PersistenceError: 持久化层错误
        PermissionDeniedError: 无权限访问

    Example:
        >>> profile = fetch_user_profile("01HXYZ...")
        >>> profile.name
        'John Doe'
    """
    ...
```

### 5.2 模块级文档

```python
"""v7 Kernel Loop 模块。

v7 微内核主循环,负责协调 Planner、Executor、Critic、Supervisor。

实现 12 条不变量(I-1 ~ I-12),保证:
- I-1: 所有消息全文本(JSON)
- I-2: 每步必产生 Observation
- I-3: 可重放(append-only log)
- ...

Example:
    >>> state = KernelState(goal=goal)
    >>> final_state = await kernel_loop.run(state)
"""
```

### 5.3 类文档

```python
class BeliefStore:
    """v7 Belief Store(Bayesian + Decay)。

    该类实现贝叶斯信念更新、衰减、矛盾解决。

    Attributes:
        persistence: 持久化层
        vector_store: 向量存储
        config: 配置
    """
```

---

## 六、错误处理

### 6.1 必须用 V7Error

```python
# 好的: 具体 V7Error 子类
if user is None:
    raise UserNotFoundError(
        f"User not found: {user_id}",
        details={"user_id": user_id},
    )

# 不好的: 通用 Exception
if user is None:
    raise Exception(f"User not found: {user_id}")  # ✗

# 不好的: 字符串异常
raise "User not found"  # 语法错误
```

### 6.2 异常链

```python
try:
    result = await external_api.fetch()
except aiohttp.ClientError as e:
    raise ExternalAPIError(
        f"Failed to fetch from {url}",
        details={"url": url, "status": e.status},
    ) from e    # ← 必须用 `from e` 保留原始异常
```

### 6.3 不吞异常

```python
# 好的
try:
    result = risky_operation()
except SpecificError:
    raise  # 重新抛出

# 好的:处理后重新抛出
try:
    result = risky_operation()
except SpecificError as e:
    log.error(f"Failed: {e}")
    raise

# 不好的:吞掉
try:
    result = risky_operation()
except Exception:
    pass  # ✗ 错误!
```

---

## 七、Logging

### 7.1 结构化日志

```python
from v7_shared.logging import get_logger

log = get_logger(__name__)

# 好的
log.info("user_login", user_id=user_id, session_id=session_id)
log.error("operation_failed", error=str(e), action_id=action.id)

# 不好的: 字符串插值
log.info(f"User {user_id} logged in")  # ✗ 不结构化

# 不好的: print
print(f"Error: {e}")  # ✗
```

### 7.2 日志级别

| 级别 | 用途 |
|------|------|
| DEBUG | 详细调试信息 |
| INFO | 正常事件(操作开始/结束) |
| WARNING | 异常但可恢复 |
| ERROR | 失败但系统继续 |
| CRITICAL | 系统级失败 |

---

## 八、并发

### 8.1 异步最佳实践

```python
# 好的: 用 asyncio.gather 并行
results = await asyncio.gather(
    fetch_user(user_id_1),
    fetch_user(user_id_2),
    fetch_user(user_id_3),
)

# 好的: 用 TaskGroup(3.11+)
async with asyncio.TaskGroup() as tg:
    tg.create_task(fetch_user(1))
    tg.create_task(fetch_user(2))
    tg.create_task(fetch_user(3))

# 不好的: 串行 await
result1 = await fetch_user(1)  # ✗ 慢
result2 = await fetch_user(2)
result3 = await fetch_user(3)

# 不好的: 阻塞在 async 函数中
def handler():  # ✗ sync 函数中调用 async
    result = asyncio.run(fetch_user())  # 浪费 event loop
```

### 8.2 锁与并发原语

```python
import asyncio

# 共享状态用 asyncio.Lock
_lock = asyncio.Lock()

async def update_shared_state(key: str, value: Any) -> None:
    async with _lock:
        shared_state[key] = value
        await persist(shared_state)


# 不用 threading.Lock(除非 CPU-bound)
# 不用 multiprocessing(除非必须 CPU-bound)
```

---

## 九、安全

### 9.1 输入验证

```python
# 好的: 用 Pydantic
class UserInput(BaseModel):
    email: str = Field(pattern=r"^[\w.-]+@[\w.-]+\.\w+$")
    age: int = Field(ge=0, le=150)


def process_user(data: dict) -> None:
    validated = UserInput.model_validate(data)  # ✓ 自动验证
    ...


# 不好的: 手动验证
def process_user(data: dict) -> None:
    if not re.match(r"^[\w.-]+@[\w.-]+\.\w+$", data["email"]):
        raise ValueError("Invalid email")  # ✗ 重复
    ...
```

### 9.2 Secret 处理

```python
# 好的
from v7_shared.secrets import get_secret

api_key = await get_secret("ANTHROPIC_API_KEY")  # ✓ 加密存储

# 不好的: 硬编码
api_key = "sk-ant-xxxxx"  # ✗ 严禁

# 不好的: 日志泄露
log.info(f"Using API key: {api_key}")  # ✗ 严禁
```

### 9.3 SQL 注入

```python
# 好的: 参数化查询
async def get_user(user_id: str) -> User:
    result = await db.execute(
        "SELECT * FROM users WHERE id = :user_id",
        {"user_id": user_id},
    )

# 不好的: 字符串拼接
async def get_user(user_id: str) -> User:
    result = await db.execute(
        f"SELECT * FROM users WHERE id = '{user_id}'"  # ✗ SQL 注入风险
    )
```

---

## 十、测试规范

### 10.1 TDD 严格

```python
# 1. 先写测试
def test_update_belief_bayesian_positive_evidence():
    belief = Belief(claim="x", confidence=0.5, source=...)
    observation = Observation(raw="supports x", confidence=0.9, source=...)
    
    updated = update_belief(belief, observation, likelihood_ratio=10.0)
    
    assert updated.confidence > belief.confidence
    assert updated.evidence_refs == [observation.id]

# 2. 运行测试(应该失败)
# pytest tests/test_belief.py::test_update_belief_bayesian_positive_evidence

# 3. 实现功能
def update_belief(belief: Belief, observation: Observation, likelihood_ratio: float) -> Belief:
    # Bayesian update
    ...

# 4. 运行测试(应该通过)

# 5. 提交
git commit -m "feat(belief): add Bayesian update"
```

### 10.2 测试命名

```python
# Pattern: test_<unit>_<scenario>_<expected>

# 单元
def test_belief_creation():
    ...

def test_belief_creation_with_empty_claim_raises_error():
    ...

def test_belief_bayesian_update_with_strong_evidence_increases_confidence():
    ...

def test_belief_bayesian_update_with_negative_evidence_decreases_confidence():
    ...

def test_belist_decay_with_high_recency_factor():
    ...
```

### 10.3 Fixtures

```python
# tests/conftest.py
import pytest
from v7_testing import make_belief, make_goal, mock_llm

@pytest.fixture
def sample_belief():
    return make_belief(claim="test", confidence=0.5)

@pytest.fixture
def sample_goal():
    return make_goal(description="test goal")

@pytest.fixture
def mock_llm_client():
    return mock_llm(responses=[
        "test response 1",
        "test response 2",
    ])


# 在测试中使用
def test_something(sample_belief, mock_llm_client):
    result = do_something(sample_belief, mock_llm_client)
    assert result is not None
```

### 10.4 Property-Based Testing(Hypothesis)

```python
from hypothesis import given, strategies as st

@given(
    confidence=st.floats(min_value=0.0, max_value=1.0),
    likelihood=st.floats(min_value=0.01, max_value=100.0),
)
def test_belief_update_always_valid_confidence(confidence: float, likelihood: float):
    """任何输入下,confidence 必须在 [0, 1]。"""
    belief = Belief(claim="test", confidence=confidence, source=...)
    observation = Observation(raw="x", confidence=0.5, source=...)
    
    updated = bayesian_update(belief, observation, likelihood)
    
    assert 0.0 <= updated.confidence <= 1.0
```

---

## 十一、性能

### 11.1 算法复杂度

```python
# 好的: O(1) 或 O(log n)
def get_belief_by_id(belief_id: str) -> Belief | None:
    return self._index.get(belief_id)  # O(1)


# 不好的: O(n) 每次查询
def get_belief_by_id(belief_id: str) -> Belief | None:
    for belief in self.beliefs:
        if belief.id == belief_id:  # ✗ O(n)
            return belief
```

### 11.2 缓存

```python
from functools import lru_cache

@lru_cache(maxsize=1024)
def compute_expensive_metric(belief_id: str) -> float:
    """计算昂贵的指标(缓存)。"""
    ...
```

### 11.3 批处理

```python
# 好的: 批量
async def add_beliefs(beliefs: list[Belief]) -> None:
    await self._persistence.save_batch([(b.id, b) for b in beliefs])

# 不好的: 逐个
async def add_beliefs(beliefs: list[Belief]) -> None:
    for b in beliefs:
        await self._persistence.save(b.id, b)  # ✗ N 次 I/O
```

### 11.4 流式处理

```python
# 好的: 异步生成器
async def stream_beliefs() -> AsyncIterator[Belief]:
    async for belief in self._persistence.stream_all():
        yield belief


# 不好的: 全部加载到内存
async def get_all_beliefs() -> list[Belief]:
    return await self._persistence.load_all()  # ✗ 可能 OOM
```

---

## 十二、Git 提交规范

### 12.1 Conventional Commits

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type**:
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 仅文档
- `style`: 格式(不影响代码)
- `refactor`: 重构
- `perf`: 性能
- `test`: 测试
- `chore`: 杂项
- `ci`: CI/CD
- `build`: 构建系统
- `revert`: 回退

**Scope**: 模块名

**Subject**: 50 字符内,祈使句,小写开头,无句号

**Body**: 72 字符/行,解释 what 和 why

**Footer**: 引用 issue,标注 BREAKING CHANGE

### 12.2 提交示例

```
feat(kernel): add supervisor with 5 check types

Implement Monitor-Actor Supervisor pattern as per philosophy 11.
Each supervisor has 5 check types: invariant, cost, progress, quality, safety.

Refs: v7/39_SUPERVISION.md

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

### 12.3 Commit 频率

每完成一个原子任务后立即 commit:

```bash
# 完成后立刻提交
git add -A
git commit -m "feat(memory): add L0 conversation layer with extractor"
git push

# 禁止: 累积多个任务后一次性提交
```

---

## 十三、Pre-commit 配置

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
      - id: ruff-format
      
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.14.0
    hooks:
      - id: mypy
        additional_dependencies: [pydantic, types-all]
        args: [--strict, --ignore-missing-imports]
        
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-toml
      - id: check-merge-conflict
      - id: detect-private-key
      
  - repo: local
    hooks:
      - id: pytest-unit
        name: pytest-unit
        entry: uv run pytest tests/unit -x --tb=short
        language: system
        pass_filenames: false
        types: [python]
```

---

## 十四、代码审查清单

每个 PR 必须通过:

- [ ] **类型注解**: 所有函数 100% 类型注解
- [ ] **文档字符串**: 所有公共 API
- [ ] **测试覆盖**: Unit 95%+, Functional 85%+, UI 80%+
- [ ] **Ruff**: 通过 linting
- [ ] **Mypy**: strict 模式通过
- [ ] **不变式**: 12 条不变量检查通过
- [ ] **安全**: 无硬编码 secret,无 SQL 注入,无 XSS
- [ ] **性能**: 无明显 O(n²) 算法,无 N+1 查询
- [ ] **可观测**: 关键路径有 OTel span
- [ ] **错误处理**: 用 V7Error 子类
- [ ] **日志**: 结构化,无 print
- [ ] **Conventional Commits**: 格式正确
- [ ] **小步提交**: 单个原子任务

---

## 十五、anti-patterns 与警告

```python
# warnings.warn() vs raise
if not validated:
    warnings.warn("deprecated")  # 仅当继续执行有意义
    raise V7Error(...)  # 否则必须 raise

# type: ignore 必须注释理由
result = some_call()  # type: ignore[misc]  # TODO: fix in #123

# 不用 hasattr/getattr/setattr(用 Protocol)
if hasattr(obj, "method"):  # ✗
    obj.method()
    
# 用 Protocol 检查
def use_method(obj: HasMethod) -> None:
    obj.method()  # ✓ 类型保证存在
```

---

> **下一步**: [06_TESTING_STRATEGY.md](./06_TESTING_STRATEGY.md)