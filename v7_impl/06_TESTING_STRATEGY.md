# v7 测试策略(95/85/80)

> v7 测试覆盖目标:Unit 95%+,Functional 85%+,UI 80%+。

---

## 一、测试金字塔

```
        /\
       /E2E\         ← 端到端(< 5%)
      /─────\           慢 + 贵
     /───────\
    /集成测试 \      ← 功能性测试(30%)
   /──────────\       中等速度
  /  单元测试   \    ← 单元测试(65%)
 /──────────────\     快 + 便宜
```

## 二、覆盖率要求

| 测试类型 | 覆盖率 | 执行速度 | 数量 |
|---------|--------|---------|------|
| Unit | ≥ 95% | < 1ms 每个 | 数千 |
| Functional | ≥ 85% | 1-100ms | 数百 |
| E2E | ≥ 80% UI 路径 | 1-30s | 数十 |
| Property-based | 自动覆盖 | varies | 每个类 1+ |
| Chaos | 关键路径 | varies | 月度 |

---

## 三、Unit 测试(95% 覆盖率)

### 3.1 原则

- ✅ **每个类** 至少一个 test_<class>.py
- ✅ **每个公共方法** 至少 1 个 happy path + 1 个 error path
- ✅ **每个边界条件** 都有测试
- ✅ **不依赖外部**(网络、DB、文件系统)
- ✅ **执行时间 < 1ms**

### 3.2 pytest 配置

```toml
# pyproject.toml
[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
pythonpath = ["src", "packages/*/src"]
addopts = [
    "-ra",
    "--strict-markers",
    "--strict-config",
    "--showlocals",
    "--tb=short",
    "--durations=10",
    "--cov=packages",
    "--cov-report=term-missing:skip-covered",
    "--cov-report=html:htmlcov",
    "--cov-report=xml:coverage.xml",
    "--cov-fail-under=95",
    "--asyncio-mode=auto",
]

markers = [
    "unit: Unit tests (fast, no I/O)",
    "functional: Functional tests (with real DB)",
    "integration: Cross-package tests",
    "e2e: End-to-end tests",
    "slow: Tests that take > 1 second",
    "property: Property-based tests (hypothesis)",
    "chaos: Chaos engineering tests",
    "benchmark: Performance benchmarks",
]
```

### 3.3 Unit 测试结构

```python
# tests/unit/test_belief.py
import pytest
from datetime import datetime
from v7_core import Belief, BeliefSource
from v7_cognition import bayesian_update, decay

class TestBeliefCreation:
    """Belief 创建测试。"""
    
    def test_create_belief_with_minimum_fields(self):
        belief = Belief(
            claim="test",
            confidence=0.5,
            source=BeliefSource(kind="user_stated"),
        )
        assert belief.id is not None
        assert belief.claim == "test"
        assert belief.confidence == 0.5
    
    def test_create_belief_with_invalid_confidence_raises(self):
        with pytest.raises(ValidationError):
            Belief(claim="x", confidence=2.0, source=...)  # > 1
    
    def test_create_belief_with_empty_claim_raises(self):
        with pytest.raises(ValidationError):
            Belief(claim="", confidence=0.5, source=...)


class TestBeliefUpdate:
    """Belief 更新测试。"""
    
    def test_bayesian_update_with_strong_positive_evidence(self):
        belief = Belief(claim="x", confidence=0.5, source=...)
        obs = Observation(raw="supports x", confidence=0.9, source=...)
        
        updated = bayesian_update(belief, obs, likelihood_ratio=10.0)
        
        assert updated.confidence > belief.confidence
        assert updated.confidence <= 0.999
        assert obs.id in updated.evidence_refs
    
    def test_bayesian_update_with_strong_negative_evidence(self):
        belief = Belief(claim="x", confidence=0.5, source=...)
        obs = Observation(raw="contradicts x", confidence=0.9, source=...)
        
        updated = bayesian_update(belief, obs, likelihood_ratio=0.1)
        
        assert updated.confidence < belief.confidence
        assert updated.confidence >= 0.001
    
    def test_bayesian_update_keeps_confidence_in_bounds(self):
        belief = Belief(claim="x", confidence=0.99, source=...)
        obs = Observation(raw="x", confidence=1.0, source=...)
        
        updated = bayesian_update(belief, obs, likelihood_ratio=100.0)
        
        assert 0.0 <= updated.confidence <= 1.0


class TestBeliefDecay:
    """Belief 衰减测试。"""
    
    def test_decay_with_zero_elapsed_no_change(self):
        belief = Belief(claim="x", confidence=0.8, ...)
        decayed = decay(belief, elapsed_seconds=0)
        assert decayed.confidence == 0.8
    
    def test_decay_reduces_confidence_over_time(self):
        belief = Belief(claim="x", confidence=0.8, ...)
        decayed = decay(belief, elapsed_seconds=86400)
        assert decayed.confidence < 0.8
    
    def test_pinned_belief_does_not_decay(self):
        belief = Belief(claim="x", confidence=0.8, pinned=True, ...)
        decayed = decay(belief, elapsed_seconds=86400 * 365)
        assert decayed.confidence == 0.8


class TestBeliefContradiction:
    """Belief 矛盾测试。"""
    
    def test_contradicting_beliefs_marked(self):
        b1 = Belief(claim="Python is best", confidence=0.8, ...)
        b2 = Belief(claim="Rust is better than Python", confidence=0.7, ...)
        
        # 检测矛盾
        is_contradiction = detect_contradiction(b1, b2)
        assert is_contradiction


# Property-based test
@pytest.mark.property
class TestBeliefInvariants:
    """Belief 不变式 property 测试。"""
    
    @given(
        confidence=st.floats(min_value=0.0, max_value=1.0),
        likelihood=st.floats(min_value=0.01, max_value=100.0),
    )
    def test_bayesian_update_preserves_bounds(self, confidence, likelihood):
        """任何输入下,confidence 必须在 [0, 1]。"""
        belief = Belief(claim="x", confidence=confidence, source=...)
        obs = Observation(raw="x", confidence=0.5, source=...)
        
        updated = bayesian_update(belief, obs, likelihood)
        
        assert 0.0 <= updated.confidence <= 1.0
```

### 3.4 Mock 模式

```python
# tests/unit/test_kernel.py
import pytest
from unittest.mock import AsyncMock

@pytest.fixture
def mock_planner():
    planner = AsyncMock()
    planner.next_action.return_value = Action(
        id="a_001",
        type=ActionType.TOOL_CALL,
        specification={"tool": "Read", "args": {"file": "x.py"}},
        risk_level=RiskLevel.READ,
    )
    return planner

@pytest.fixture
def mock_executor():
    executor = AsyncMock()
    executor.execute.return_value = Observation(
        id="o_001",
        action_id="a_001",
        raw="file content",
        interpretation="...",
    )
    return executor


@pytest.mark.asyncio
async def test_kernel_loop_completes_goal(mock_planner, mock_executor):
    kernel = KernelLoop(
        planner=mock_planner,
        executor=mock_executor,
        critic=AsyncMock(),
        supervisor=None,
        policy_engine=AsyncMock(allow=Mock(return_value=True)),
        belief_store=AsyncMock(),
        constraint_store=AsyncMock(),
        checkpoint_store=AsyncMock(save=AsyncMock(return_value="cp_001")),
    )
    
    state = KernelState(goal=Goal(description="test"))
    
    final_state = await kernel.run(state)
    
    assert final_state.status == "completed"
    assert mock_executor.execute.called
```

---

## 四、Functional 测试(85% 覆盖率)

### 4.1 原则

- ✅ 真实依赖(真实 SQLite,真实 Qdrant 容器)
- ✅ 跨模块集成
- ✅ 验证业务逻辑
- ✅ 隔离,但用真实 I/O

### 4.2 测试 fixtures

```python
# tests/functional/conftest.py
import pytest
import pytest_asyncio
from testcontainers.postgres import PostgresContainer
from testcontainers.redis import RedisContainer
from testcontainers.qdrant import QdrantContainer


@pytest.fixture(scope="session")
def postgres():
    with PostgresContainer("postgres:16-alpine") as pg:
        yield pg


@pytest.fixture(scope="session")
def redis():
    with RedisContainer("redis:7-alpine") as r:
        yield r


@pytest.fixture(scope="session")
def qdrant():
    with QdrantContainer("qdrant/qdrant:v1.12") as q:
        yield q


@pytest_asyncio.fixture
async def persistence(postgres):
    """真实 PostgreSQL 持久化。"""
    adapter = PostgresPersistence(postgres.get_connection_url())
    await adapter.setup()
    
    # 每个测试清空
    yield adapter
    
    await adapter.truncate_all()


@pytest_asyncio.fixture
async def belief_store(persistence):
    store = BeliefStore(persistence=persistence, vector_store=None)
    yield store
    await persistence.truncate_all()


@pytest_asyncio.fixture
async def llm_client():
    """Mock LLM(避免真实 API)。"""
    return MockLLMClient(responses=[
        '{"confidence": 0.8, "reason": "..."}',
    ])
```

### 4.3 Functional 测试示例

```python
# tests/functional/test_memory_extraction.py
import pytest

@pytest.mark.functional
@pytest.mark.asyncio
async def test_extraction_promotes_high_confidence_beliefs():
    """高 confidence belief 应被提取到 L3。"""
    # Setup
    conversation = ConversationMemory(messages=[
        Message(role="user", content="我偏好 Python"),
    ])
    extractor = MemoryExtractor()
    
    # Act
    extractions = await extractor.extract(conversation)
    
    # Assert
    user_extraction = next(
        e for e in extractions 
        if e.layer == MemoryLayer.L3_INDIVIDUAL
    )
    assert user_extraction.kind == "preference"
    assert user_extraction.confidence == 1.0
    assert user_extraction.pinned is True


@pytest.mark.functional
@pytest.mark.asyncio
async def test_drift_detection_contradicts_existing_constraint(belief_store):
    """新 constraint 与现有矛盾应被检测。"""
    # Setup: 已有约束
    existing = Constraint(
        description="Python tests must pass",
        type=ConstraintType.NON_FUNCTIONAL,
    )
    await belief_store.add_constraint(existing)
    
    # 新冲突约束
    new = Constraint(
        description="User prefers no tests",
        type=ConstraintType.PREFERENCE,
    )
    
    # Act
    drift = await detect_drift(belief_store, new)
    
    # Assert
    assert len(drift.violations) == 1
    assert drift.violations[0].kind == "contradiction"


@pytest.mark.functional
@pytest.mark.asyncio
async def test_constraint_propagation_triggers_dependent(persistence):
    """I-12: belief 更新应触发依赖 constraint 重评。"""
    # Setup
    constraint = Constraint(
        description="All Python code must have tests",
        depends_on=["belief:python_preferred"],
    )
    await persistence.save(f"constraint:{constraint.id}", 
                            constraint.model_dump_json())
    
    # Act: 更新 belief
    propagation_events = await propagate_constraints(
        ConstraintChange(
            target_id="belief:python_preferred",
            kind="updated",
        )
    )
    
    # Assert
    assert len(propagation_events) > 0
```

---

## 五、E2E / UI 测试(80% UI 覆盖率)

### 5.1 Playwright E2E

```python
# tests/e2e/test_cli_workflow.py
import pytest
from playwright.sync_api import Page

@pytest.mark.e2e
def test_cli_run_simple_task(page: Page):
    """测试 CLI 端到端流程。"""
    # 启动 v7 TUI
    page.goto("v7-tui://localhost:8765")
    
    # 输入任务
    page.fill('[data-testid="chat-input"]', "帮我写一个 hello world")
    page.click('[data-testid="send-button"]')
    
    # 等待响应
    page.wait_for_selector('[data-testid="assistant-message"]', timeout=30_000)
    
    # 验证
    message = page.text_content('[data-testid="assistant-message"]')
    assert "hello world" in message.lower()
    
    # 验证历史
    history = page.query_selector_all('[data-testid="history-item"]')
    assert len(history) >= 1


@pytest.mark.e2e
def test_web_dashboard_displays_metrics(page: Page):
    """测试 Web Dashboard。"""
    page.goto("http://localhost:8080")
    
    # 验证 metrics
    assert page.is_visible('[data-testid="metric-active-sessions"]')
    assert page.is_visible('[data-testid="metric-cache-hit-rate"]')
    assert page.is_visible('[data-testid="metric-cost-today"]')
    
    # 数值在合理范围
    hit_rate = page.text_content('[data-testid="metric-cache-hit-rate"]')
    assert "0.9" in hit_rate  # ≥ 90%
```

### 5.2 Textual TUI 测试

```python
# tests/e2e/test_tui.py
import pytest
from v7_cli.tui.app import V7App

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_tui_chat_flow():
    """测试 TUI 聊天流程。"""
    app = V7App(test_mode=True)
    async with app.run_test() as pilot:
        # 输入查询
        await pilot.press(*"写一个 Python hello world")
        await pilot.press("enter")
        
        # 等待响应
        await pilot.pause(2)
        
        # 验证输出
        chat_log = app.screen.query_one("ChatLog")
        assert any("hello" in str(msg).lower() for msg in chat_log.messages)
```

---

## 六、Property-Based Testing

### 6.1 不变量测试

```python
# tests/property/test_kernel_invariants.py
from hypothesis import given, strategies as st, settings

@given(st.text(min_size=1, max_size=1000))
@settings(max_examples=500)
def test_i1_text_only_violation_detection(text):
    """I-1: 所有消息必须是 JSON/Markdown,不是 bytes。"""
    # text is always str, never bytes
    assert_i1_text_only(text)  # 不应 raise


@given(
    confidence=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
)
@settings(max_examples=200)
def test_i2_confidence_always_valid(confidence):
    """I-2 类: confidence 永远在 [0, 1]。"""
    belief = Belief(claim="test", confidence=confidence, source=...)
    
    # Pydantic 自动校验
    assert 0.0 <= belief.confidence <= 1.0


@given(st.lists(st.floats(min_value=0.0, max_value=1.0, allow_nan=False), 
                min_size=1, max_size=100))
@settings(max_examples=100)
def test_compaction_preserves_facts(facts):
    """Compaction 必须保留至少 95% 事实。"""
    # Mock LLM summarizer
    summarizer = MockSummarizer(preserves_ratio=0.97)
    
    compressed = await summarizer.compress(facts)
    
    preserved = sum(1 for f in facts if is_in(f, compressed))
    assert preserved / len(facts) >= 0.95
```

---

## 七、覆盖率强制

### 7.1 CI 强制

```yaml
# .github/workflows/ci.yml
- name: Unit Test Coverage
  run: |
    pytest tests/unit \
      --cov=packages \
      --cov-report=xml \
      --cov-fail-under=95
  # CI 在覆盖率 < 95% 时失败
```

### 7.2 排除规则

最小化排除:

```toml
# pyproject.toml
[tool.coverage.run]
source = ["packages"]
omit = [
    "*/tests/*",
    "*/migrations/*",
    "*/__main__.py",
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "raise NotImplementedError",
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
    "@abstractmethod",
    "pass",
    "\\.\\.\\.",
]
```

---

## 八、测试运行

### 8.1 命令

```bash
# 单元测试(快)
make test-unit
# 或
pytest tests/unit -m unit -x

# 功能测试
make test-functional
# 或
pytest tests/functional -m functional

# E2E
make test-e2e
# 或
pytest tests/e2e -m e2e

# 全部
make test-all

# 覆盖率
make coverage

# 性能基准
make benchmark
```

### 8.2 Makefile

```makefile
# Makefile
.PHONY: test-unit test-functional test-e2e test-all coverage benchmark

test-unit:
	uv run pytest tests/unit -m unit --cov-fail-under=95

test-functional:
	uv run pytest tests/functional -m functional --cov-fail-under=85

test-e2e:
	uv run pytest tests/e2e -m e2e

test-all:
	uv run pytest tests/ --cov-fail-under=95

coverage:
	uv run pytest tests/ --cov=packages --cov-report=html
	@echo "Open htmlcov/index.html"

benchmark:
	uv run pytest tests/benchmarks -m benchmark --benchmark-only
```

---

## 九、测试数据管理

### 9.1 Fixture 集中管理

```python
# packages/v7-testing/src/v7_testing/fixtures.py
from v7_testing import make_belief, make_goal, make_constraint

def make_belief(**kwargs) -> Belief:
    """工厂: 创建 test belief。"""
    defaults = {
        "claim": "test belief",
        "confidence": 0.5,
        "source": BeliefSource(kind="user_stated"),
    }
    return Belief(**{**defaults, **kwargs})


def make_goal(**kwargs) -> Goal:
    """工厂: 创建 test goal。"""
    defaults = {
        "description": "test goal",
        "success_criteria": [Criterion(description="test passes")],
    }
    return Goal(**{**defaults, **kwargs})


def make_constraint(**kwargs) -> Constraint:
    defaults = {
        "description": "test constraint",
        "type": ConstraintType.NON_FUNCTIONAL,
    }
    return Constraint(**{**defaults, **kwargs})
```

### 9.2 测试数据库

```python
# tests/conftest.py
@pytest.fixture(autouse=True)
def reset_database(persistence):
    """每个测试自动清空。"""
    yield
    # Cleanup
    persistence.truncate_all()
```

---

## 十、CI 集成

### 10.1 PR 检查

```yaml
# .github/workflows/pr.yml
name: PR Checks

on: pull_request

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - uses: astral-sh/setup-uv@v1
      
      - name: Install
        run: uv sync --all-extras --dev
      
      - name: Lint
        run: |
          uv run ruff check .
          uv run ruff format --check .
          uv run mypy packages/ --strict
      
      - name: Unit Tests
        run: uv run pytest tests/unit -m unit --cov-fail-under=95
      
      - name: Functional Tests
        run: |
          docker compose -f docker/docker-compose.test.yml up -d
          uv run pytest tests/functional -m functional --cov-fail-under=85
          docker compose -f docker/docker-compose.test.yml down
      
      - name: Coverage Report
        uses: codecov/codecov-action@v4
        with:
          file: coverage.xml
          fail_ci_if_error: true
```

### 10.2 必需的 PR 状态

| Check | 必须通过 |
|-------|---------|
| Ruff lint | ✓ |
| Mypy strict | ✓ |
| Unit tests | ✓ |
| Unit coverage ≥ 95% | ✓ |
| Functional tests | ✓ |
| Functional coverage ≥ 85% | ✓ |
| Build OK | ✓ |
| Security audit | ✓ |

---

## 十一、测试反模式

### 11.1 禁止的反模式

| 反模式 | 替代 |
|--------|------|
| ❌ 测试私有方法 | 通过公共 API 测试 |
| ❌ Mock 一切 | 只 mock 外部依赖 |
| ❌ 测试实现细节 | 测试行为 |
| ❌ 共享可变状态 | 每个测试独立 |
| ❌ sleep(1) 等待 | 用 poll |
| ❌ `assert True` | 具体断言 |
| ❌ `try: ... except: pass` | 必须断言异常 |
| ❌ 没有断言的测试 | 删除 |
| ❌ 1000 行测试 | 拆分 |

### 11.2 好的测试特征

- ✅ **FIRST**: Fast / Independent / Repeatable / Self-validating / Timely
- ✅ **AAA**: Arrange / Act / Assert
- ✅ **Given/When/Then**(BDD 风格)
- ✅ 单一关注点
- ✅ 描述性名称
- ✅ 短(10-30 行)

---

> **下一步**: [07_CI_CD.md](./07_CI_CD.md)