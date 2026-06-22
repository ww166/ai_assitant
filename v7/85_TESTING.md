# 85 · Testing v7

> v7 Testing = 单元 + 集成 + E2E + 混沌 + Behavior Contract。

---

## 一、测试金字塔

```
        /\
       /E2E\         慢,贵,少
      /------\
     /集成测试 \      中
    /----------\
   /  单元测试   \    快,便宜,多
  /--------------\
```

---

## 二、单元测试

### 2.1 8 原语测试

```python
def test_goal_creation():
    goal = Goal(
        id=GoalId(ulid()),
        description='Test',
        success_criteria=[Criterion(description='test passes')],
        priority=0.8,
        workflow_or_agent='agent',
    )
    
    assert goal.id is not None
    assert goal.priority == 0.8
    assert goal.status == GoalStatus.PENDING

def test_belief_bayesian_update():
    belief = Belief(
        claim='test',
        confidence=0.5,
        source=BeliefSource(kind='inferred'),
    )
    
    updated = bayesian_update(
        belief,
        Observation(raw='supporting evidence', confidence=0.9),
        likelihood_ratio=10.0,
    )
    
    assert updated.confidence > belief.confidence
    assert updated.confidence < 1.0

def test_constraint_state_machine():
    constraint = Constraint(
        id=ConstraintId(ulid()),
        type=ConstraintType.PREFERENCE,
        scope=ConstraintScope.SESSION,
        state=ConstraintState.DECLARED,
        source=ConstraintSource(kind='user_stated'),
        provenance='user',
    )
    
    # Transition DECLARED → ACTIVE
    engine.transition(constraint, ConstraintState.ACTIVE, 'test')
    assert constraint.state == ConstraintState.ACTIVE
    
    # ACTIVE → VIOLATED → RESOLVED
    engine.transition(constraint, ConstraintState.VIOLATED, 'test')
    assert constraint.state == ConstraintState.VIOLATED
    
    engine.transition(constraint, ConstraintState.RESOLVED, 'test')
    assert constraint.state == ConstraintState.RESOLVED
```

### 2.2 Kernel 测试

```python
@pytest.mark.asyncio
async def test_kernel_loop_basic():
    state = create_test_state()
    
    final_state = await kernel_loop_v7(
        state=state,
        planner=MockPlanner(actions=[mock_action('test')]),
        executor=MockExecutor(result=mock_observation('success')),
        critic=MockCritic(value=mock_value(recommendation='continue')),
    )
    
    assert final_state.task.status == TaskStatus.COMPLETED

@pytest.mark.asyncio
async def test_kernel_loop_invariant_violation():
    state = create_test_state_with_invariant_violation()
    
    with pytest.raises(InvariantViolationError):
        await kernel_loop_v7(state=state, ...)
```

---

## 三、集成测试

### 3.1 Adapter 集成

```python
@pytest.mark.asyncio
async def test_persistence_adapter_sqlite():
    adapter = SQLitePersistence('sqlite:///:memory:')
    await adapter.setup()
    
    # 测试 CRUD
    belief = Belief(claim='test', confidence=0.5, source=BeliefSource(kind='inferred'))
    await adapter.save_belief(belief)
    
    retrieved = await adapter.get_belief(belief.id)
    assert retrieved.claim == 'test'
    assert retrieved.confidence == 0.5

@pytest.mark.asyncio
async def test_vector_store_integration():
    store = QdrantVectorStore('http://localhost:6333', collection='test')
    
    embedding = [0.1] * 768
    await store.add(id='test', embedding=embedding, metadata={'kind': 'belief'})
    
    results = await store.search(query_embedding=embedding, k=1)
    assert len(results) == 1
    assert results[0].id == 'test'
```

### 3.2 端到端测试

```python
@pytest.mark.asyncio
async def test_e2e_task_completion():
    """端到端:用户提问 → 完成。"""
    
    harness = await create_test_harness()
    
    # 用户提问
    session = await harness.create_session('e2e-test')
    operation = await session.prompt(
        "Write a Python function to compute fibonacci numbers",
    )
    
    # 验证
    assert operation.success
    assert 'def fibonacci' in operation.output
    assert 'return' in operation.output
    
    # 执行输出
    exec_observation = await session.prompt(
        f"Test this code:\n{operation.output}",
    )
    
    assert 'tests pass' in exec_observation.output or 'success' in exec_observation.output
```

---

## 四、Behavior Contract 测试(借 Flue)

### 4.1 反模式:Snapshot Test

```python
# ❌ 反模式:快照测试
def test_report_with_snapshot(snapshot):
    result = generate_report()
    snapshot.assert_match(result)
```

### 4.2 推荐:Behavior Contract

```python
def test_report_has_required_fields():
    report = generate_report()
    
    # 通过观察方法
    assert report.has_field('total_revenue')
    assert report.get_field('total_revenue') > 0
    
    # Behavior invariants
    assert report.total_revenue == sum(report.line_items)
    assert report.tax_rate in (0.0, 0.05, 0.1)
```

---

## 五、错误测试

### 5.1 错误类型 + structured details

```python
def test_iteration_budget_exhausted():
    """测试 iteration budget exhausted 错误。"""
    
    with pytest.raises(IterationBudgetExhaustedError) as exc:
        kernel_loop(state_with_zero_iter_budget, ...)
    
    # 断言 class(不是 message)
    assert isinstance(exc.value, IterationBudgetExhaustedError)
    
    # 断言 structured details
    assert exc.value.code == 'BUDGET_ITERATION_EXHAUSTED'
    assert exc.value.details['budget_remaining'] == 0
    
    # ❌ 不要:断言 message
    # assert "iteration budget" in str(exc.value)
```

### 5.2 错误恢复测试

```python
def test_transient_error_retry():
    """测试 transient 错误自动重试。"""
    
    call_count = 0
    
    def flaky_call(*args):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise LLMTimeoutError('timeout')
        return 'success'
    
    result = await recover_with_retry(flaky_call, max_retries=3)
    
    assert result == 'success'
    assert call_count == 3

def test_permanent_error_no_retry():
    """测试 permanent 错误不重试。"""
    
    call_count = 0
    
    def always_fail(*args):
        nonlocal call_count
        call_count += 1
        raise PermissionDeniedError('denied')
    
    with pytest.raises(PermissionDeniedError):
        await recover_with_retry(always_fail, max_retries=3)
    
    assert call_count == 1                        # 没重试
```

---

## 六、性能测试

### 6.1 Benchmark

```python
@pytest.mark.benchmark
def test_compaction_latency(benchmark):
    """测试 compaction 延迟。"""
    
    messages = [create_test_message() for _ in range(100)]
    
    result = benchmark(compact, messages)
    
    # 断言 < 100ms
    assert result.stats.mean < 0.1

@pytest.mark.benchmark
def test_constraint_propagation_latency(benchmark):
    """测试 constraint propagation 延迟。"""
    
    state = create_test_state_with_many_constraints()
    
    result = benchmark(propagate_constraints, state)
    
    # 断言 < 50ms
    assert result.stats.mean < 0.05
```

### 6.2 Cache Hit Rate

```python
@pytest.mark.benchmark
def test_cache_hit_rate():
    """测试 cache hit rate。"""
    
    session = create_test_session()
    
    # 10 次相同 LLM call
    for _ in range(10):
        await session.prompt('same question')
    
    # 9/10 应 cache hit
    metrics = await session.metrics()
    assert metrics.cache_hit_rate >= 0.9
```

---

## 七、混沌测试

```python
@pytest.mark.chaos
@pytest.mark.asyncio
async def test_llm_failure_recovery():
    """测试 LLM 失败恢复。"""
    
    # 模拟 LLM 失败
    with mock.patch('llm.generate', side_effect=LLMTimeoutError('timeout')):
        # 系统应自动降级
        session = await create_test_session()
        result = await session.prompt('test')
    
    # 应降级到 fallback model
    assert result.used_fallback_model
    assert result.success

@pytest.mark.chaos
@pytest.mark.asyncio
async def test_database_failure_recovery():
    """测试数据库失败恢复。"""
    
    # 模拟数据库不可用
    with mock.patch('persistence.save', side_effect=DatabaseError('down')):
        session = await create_test_session()
        
        # 系统应缓存 + 重试
        with pytest.raises(DatabaseError):
            await session.prompt('test')
        
        # 检查 retry log
        log = await session.get_retry_log()
        assert len(log) > 0
```

---

## 八、Mock 与 Fixture

### 8.1 LLM Mock

```python
class MockLLM:
    """v7 LLM Mock(测试用)。"""
    
    def __init__(self, responses: list[str] = None):
        self.responses = responses or ['mock response']
        self.call_count = 0
    
    async def generate(
        self,
        prompt: str,
        schema: type | None = None,
        **kwargs,
    ) -> Any:
        """模拟 LLM 调用。"""
        
        response = self.responses[self.call_count % len(self.responses)]
        self.call_count += 1
        
        if schema:
            # 返回 mock schema instance
            return schema.model_validate_json(response)
        
        return response

@pytest.fixture
def mock_llm():
    return MockLLM(responses=[
        '{"action": "test_action", "args": {}}',
        '{"success": true}',
    ])
```

### 8.2 Fixture

```python
@pytest.fixture
async def test_harness():
    """测试用 harness。"""
    
    harness = await HarnessFactory.create_test_harness()
    
    yield harness
    
    await harness.shutdown()

@pytest.fixture
async def test_session(test_harness):
    """测试用 session。"""
    
    session = await test_harness.create_session('test-session')
    yield session
    await session.close()

@pytest.fixture
async def populated_memory(test_harness):
    """预填充 memory。"""
    
    # 添加 test belief
    belief = Belief(claim='test belief', confidence=0.8, source=BeliefSource(kind='test'))
    await test_harness.memory.belief_store.add(belief)
    
    yield test_harness.memory
```

---

## 九、测试覆盖率

### 9.1 覆盖率目标

| 层级 | 目标 |
|------|------|
| Kernel | ≥ 95% |
| Primitives | ≥ 95% |
| Adapter | ≥ 85% |
| Plugins | ≥ 80% |
| Tools | ≥ 85% |
| 集成 | ≥ 70% |
| E2E | ≥ 50%(关键路径) |

### 9.2 覆盖率检查

```python
# pyproject.toml
[tool.coverage.run]
source = ['v7']
omit = ['*/tests/*', '*/migrations/*']

[tool.coverage.report]
fail_under = 85
show_missing = true
exclude_lines = [
    'pragma: no cover',
    'raise NotImplementedError',
    'if __name__ == .__main__.:',
]
```

---

## 十、CI/CD 集成

### 10.1 GitHub Actions

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: pytest --cov=v7 --cov-report=xml --cov-fail-under=85
      - uses: codecov/codecov-action@v3
        with:
          file: coverage.xml
```

### 10.2 预提交 Hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: pytest
        name: pytest
        entry: pytest tests/unit
        language: system
        pass_filenames: false
        always_run: true
```

---

## 十一、案例研究

### 11.1 案例:5 级校验测试

```python
def test_level_1_linter():
    code = 'def foo(): return 1'
    result = await l1_code_test_check(Artifact(content=code, type='python'))
    
    assert result.success

def test_level_2_behavior_contract():
    contract = BehaviorContract(
        preconditions=[BooleanConstraint(variable='x', operator='>', value=0)],
        postconditions=[BooleanConstraint(variable='result', operator='==', value=2)],
    )
    
    # 1. Setup
    x = 1
    # 2. Execute
    result = x * 2
    # 3. Verify
    valid = l2_behavior_check(contract, x=x, result=result)
    
    assert valid.success

def test_level_4_business_kpi():
    task_result = await complete_payment_task()
    kpi = await l4_business_outcome_check(task_result)
    
    assert kpi.kpis['response_time'] < 200          # < 200ms
```

### 11.2 案例:Learning Test

```python
@pytest.mark.asyncio
async def test_skill_extraction_from_success():
    episode = create_success_episode()
    
    extractor = SkillExtractor(skill_library)
    skill = await extractor.extract_from_success(episode)
    
    assert skill is not None
    assert skill.evidence                   # 必有证据
    assert skill.lifecycle == SkillLifecycle.EXPERIMENTAL

@pytest.mark.asyncio
async def test_skill_curator_promotion():
    skill = create_skill(uses=100, failures=2, lifecycle='experimental')
    
    curator = SkillCurator(library)
    actions = await curator.review_cycle()
    
    assert any(a.action == 'promote' for a in actions)
```

---

## 十二、与其他不变量集成

| 不变量 | Testing 关系 |
|--------|-------------|
| I-7 Structured Errors | 测试断言 class + details |
| I-3 Replayable | 测试可重放 |

---

## 十三、反思

**反思 1**:测试覆盖目标
- 100% 难达且不必要
- v7 关键路径 ≥ 95%

**反思 2**:LLM 测试挑战
- LLM 输出不确定
- v7 用 mock + behavior contract

**反思 3**:E2E 慢
- 真实测试慢
- v7 用分层

**反思 4**:混沌测试风险
- 可能影响生产
- v7 隔离环境跑

---

> **下一篇**:[91_COST_OPTIMIZATION.md](./91_COST_OPTIMIZATION.md) — Cost Optimization