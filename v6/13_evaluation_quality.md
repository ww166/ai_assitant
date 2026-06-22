# 13 · 评估与质量(Evaluation & Quality)

> v6 综合 v5 §08 评估方法学 + Flue [F-ENG-2/3/4](../v5/compired_0619_4.md) Observable contracts 测试哲学 + Hermes ~17000 tests 工程经验 + Anthropic A/B + emergence。
> **v6 评估的 5 个层级**:Observable contracts(单元)→ Behavior(集成)→ End-to-end(系统)→ Cost-aware(经济)→ Emergence(涌现)。

---

## 一、5 个评估层级

```
                 ┌─────────────────────────────────────┐
                 │ L5: Emergence(涌现曲线,周/月)        │← v5 独立价值
                 │  - 任务成功率趋势                    │
                 │  - 平均步数下降                      │
                 │  - skill 复用率                      │
                 ├─────────────────────────────────────┤
                 │ L4: Cost-aware(经济)                │← I-6
                 │  - cache hit ratio                  │
                 │  - cost per goal                    │
                 │  - tokens per outcome               │
                 ├─────────────────────────────────────┤
                 │ L3: End-to-end(系统,场景测试)        │← Anthropic A/B
                 │  - v6 vs Claude Code 对照            │
                 │  - 50 真实任务集                     │
                 ├─────────────────────────────────────┤
                 │ L2: Behavior(集成)                  │← Flue 测试哲学
                 │  - describe/it("X when Y")          │
                 │  - observable contracts             │
                 │  - 跨模块 invariants                 │
                 ├─────────────────────────────────────┤
                 │ L1: Observable contracts(单元)       │
                 │  - assert class + structured fields │
                 │  - 不锁定 message string             │
                 └─────────────────────────────────────┘
```

---

## 二、L1:Observable Contracts(单元测试,借 Flue)

### 2.1 测试哲学(借 Flue AGENTS.md "Testing" 章节)

> "Design tests from observable contracts, not implementation structure. Prefer the highest practical public interface."

> "**Do not add a regression test for every change.** Before adding coverage, ask whether a reasonable suite designed from scratch would intentionally protect this behavior."

> "Every test makes a behavior harder to change before 1.0, so add one only when that constraint is valuable."

### 2.2 命名约定

```python
# v6/tests/test_compaction.py
import pytest
from v6.context.compaction import compact, shouldCompact

class TestCompaction:
    
    def test_shouldCompact_returns_true_when_threshold_exceeded(self):
        ctx = make_context(used_tokens=180_000, max=200_000, reserve=20_000)
        assert shouldCompact(ctx) is True
    
    def test_shouldCompact_returns_false_when_under_threshold(self):
        ctx = make_context(used_tokens=160_000, max=200_000, reserve=20_000)
        assert shouldCompact(ctx) is False
    
    @pytest.mark.asyncio
    async def test_compact_preserves_system_prompt_byte_stable(self):
        """I-4 invariant test."""
        session = make_session(...)
        before_hash = sha256(session.system_prompt)
        await compact(session, ...)
        after_hash = sha256(session.system_prompt)
        assert before_hash == after_hash
```

格式:**`describe('SomeManager') / it('X when Y')`**(借 Flue)。

### 2.3 反 mock(借 Flue)

> "Avoid extensive mocking, especially mocks of entire files, packages, or modules. **If an existing design makes broad mocking unavoidable, treat that as a design smell.**"

```python
# ❌ 反例:mock 整个 module
@patch('v6.context.compaction')
def test_session_compaction(mock_compaction):
    ...

# ✅ 正确:用小 fake 实现替代外部边界
class FakeLLMProvider(LLMProvider):
    async def call(self, messages, **kw):
        return AssistantMessage(content="fake response")

def test_session_with_fake_llm():
    session = Session(llm=FakeLLMProvider(), ...)
    ...
```

### 2.4 Structured error assertion(I-7)

```python
# ✅ 正确
def test_iteration_budget_exhausted():
    with pytest.raises(IterationBudgetExhaustedError) as exc:
        run_with_budget(0)
    assert exc.value.code == 'BUDGET_ITERATION_EXHAUSTED'
    assert exc.value.details['budget_remaining'] == 0

# ❌ 错误
def test_iteration_budget_bad():
    with pytest.raises(Exception) as exc:
        run_with_budget(0)
    assert "iteration budget" in str(exc.value)  # message 不是 API
```

### 2.5 test/ vs test-legacy/(借 Flue)

```
v6/
  tests/             # 活跃测试,从 scratch 设计
  tests-legacy/      # 归档(临时,迁移期)
```

不要把 legacy 当作"source of truth"。

---

## 三、L2:Behavior 集成测试

### 3.1 跨模块 invariants

```python
class TestCacheInvariant:
    """I-4 验证套件。"""
    
    @pytest.mark.asyncio
    async def test_session_lifetime_system_prompt_stable(self):
        session = Session(...)
        original_hash = sha256(session.system_prompt)
        
        # 触发多种操作
        await session.prompt("hello")
        await session.skill("triage", {})
        await session.task(prompt="...", agent="reviewer")
        
        # 不变
        assert sha256(session.system_prompt) == original_hash
    
    @pytest.mark.asyncio
    async def test_role_alternation_strict(self):
        session = Session(...)
        await session.prompt("a")
        await session.prompt("b")
        await session.prompt("c")
        
        # 检查 messages
        msgs = await session.history.all()
        prev = None
        for m in msgs[1:]:  # skip system
            if m.role == 'user':
                assert prev != 'user', "C4-5: two consecutive user"
            prev = m.role
```

### 3.2 Real-path E2E(借 Flue)

> "For anything touching resolution chains, config propagation, security boundaries, remote backends, or file/network I/O, exercise the real path with real imports against a temp HERMES_HOME. Mocks hide integration bugs."

```python
@pytest.fixture
def real_v6_home(tmp_path):
    """真实临时 V6_HOME。"""
    os.environ['V6_HOME'] = str(tmp_path)
    yield tmp_path

@pytest.mark.asyncio
async def test_belief_persists_across_sessions(real_v6_home):
    # Session 1
    s1 = await harness.sessions.create("test")
    await s1.prompt("User prefers Python.")
    await s1.close()
    
    # Session 2(不同 session,相同 V6_HOME)
    s2 = await harness.sessions.create("test")
    beliefs = await s2.memory.prefetch("language preference")
    assert any("Python" in b.claim for b in beliefs)
```

---

## 四、L3:End-to-End / A/B 对照

### 4.1 测试集设计(继承 v5 §08.3 + Anthropic [CMP-1/§3.6](../v5/compired_0619.md))

50 个**真实任务**,分 6 类:

| 类别 | 例子 |
|------|------|
| 文件管理 | 把 >1MB 图片移到 Pictures |
| 信息检索 | 找过去一周修改的所有 Python 文件 |
| 代码任务 | 修 test_login.py 失败 |
| 写作 | 把会议纪要写成给客户的报告 |
| 学习 | 研究 Rust borrow checker,告诉怎么用 |
| 复杂多步 | 把项目从 Python 2 迁移到 3 |

### 4.2 A/B 对照

```python
# v6/eval/ab_compare.py
async def ab_compare(num_tasks: int = 50):
    tasks = sample_real_tasks(num_tasks)
    
    v6_scores = []
    baseline_scores = []                # 纯 Claude Code,无 v6 框架
    
    for task in tasks:
        v6_score = await run_and_score(v6_harness, task, model='claude-sonnet-4-6')
        bl_score = await run_and_score(plain_claude_code, task, model='claude-sonnet-4-6')
        v6_scores.append(v6_score)
        baseline_scores.append(bl_score)
    
    return {
        'v6_avg': mean(v6_scores),
        'baseline_avg': mean(baseline_scores),
        'improvement': mean(v6_scores) - mean(baseline_scores),
        'p_value': ttest(v6_scores, baseline_scores),
    }
```

**关键控制**:
- 同 LLM(排除模型差异)
- 同硬件
- 同任务
- 同评估者

只这样才能证明 **v6 架构本身**有价值。

### 4.3 评估维度

```python
class TaskScore:
    correctness: int                # 1-5
    completeness: int               # 1-5
    efficiency: int                 # 1-5
    elegance: int                   # 1-5
    maintainability: int            # 1-5
    safety: int                     # 1-5
```

LLM-as-judge + 人工评分。

### 4.4 LLM-as-judge 最佳实践(借 Anthropic Multi-Agent Research)

> "A single LLM call with a single prompt outputting scores from 0.0-1.0 and a pass-fail grade was the most consistent and aligned with human judgements."

v6 采纳此设计 —— 单次 call,输出 0.0-1.0 评分 + pass/fail。

---

## 五、L4:Cost-aware(经济维度评估)

### 5.1 关键指标

```python
class CostAwareMetrics:
    cost_per_goal_usd: float
    tokens_per_outcome: int
    cache_hit_ratio: float          # I-4 健康度,目标 ≥ 0.9
    tool_call_count: int
    retry_rate: float
    
    # 派生
    cost_efficiency: float          # 1 / (cost_per_successful_goal_usd)
    cache_health: bool              # cache_hit_ratio ≥ 0.85
```

### 5.2 Anthropic 研究启示(借 [CMP-1/§3.6](../v5/compired_0619.md))

> "Token usage by itself explains 80% of the variance" (in BrowseComp eval)

v6 必须把 **token usage** 作为头号衡量,与 outcome 联动。

### 5.3 多 model 经济对照

```python
# 同一任务,跑不同模型对照
async def model_economy_compare(task, models):
    results = {}
    for model in models:
        result = await run_with_model(task, model)
        results[model] = {
            'cost_usd': result.cost,
            'duration_ms': result.duration,
            'success': result.success,
            'quality_score': await llm_judge(result.output, task.expected),
        }
    return results

# 例:
# claude-opus-4 → $5.30, 高质量, 慢
# claude-sonnet-4-6 → $0.80, 中质量, 中速
# claude-haiku-4-5 → $0.15, 低质量, 快
```

---

## 六、L5:Emergence(涌现,v5 独立价值)

### 6.1 5 个涌现指标(继承 v5 §06.8)

```python
class EmergenceMetrics:
    # 1. 任务成功率提升
    task_success_rate_week_over_week: float
    
    # 2. 平均步数下降
    avg_steps_to_complete_trend: float
    
    # 3. Reflection 命中率
    reflection_hit_rate: float       # 应用 reflection 后避免失败的比例
    
    # 4. Skill 复用率
    skill_reuse_rate: float
    
    # 5. 人工介入率
    human_escalation_rate: float
```

### 6.2 Emergence Curve(关键 v6 验证)

```
能力
 ↑
 │              ____________  ← 后期:Skill / Reflection 成熟
 │             /
 │            /
 │           /  ← 中期
 │          /
 │         /  ← 初期:trial-and-error
 │________/
 └──────────────────
  0    4    8   12 周
```

**关键**:如果曲线**平** = 学习闭环没工作。**陡** = 涌现真在发生。

### 6.3 涌现验证里程碑

- Week 4:Skill 库 ≥ 20,有 reflection 应用案例
- Week 8:重复任务完成时间下降 20%+
- Week 12:**重复任务完成时间下降 40%+,reflection 命中率 ≥ 50%**

如果 Week 12 不达标,v6 §07 学习闭环需重新设计。

---

## 七、Behavior Contracts over Snapshots(再次强调,借 Flue)

> "Tests should assert how two pieces of data must relate (invariants), not freeze a current value (model lists, config version literals, enumeration counts)."

```python
# ❌ 错误:锁定当前值
def test_models():
    assert AVAILABLE_MODELS == ['claude-sonnet', 'claude-opus', 'claude-haiku']
# v6 加新模型 → 测试红 → 但不是真问题

# ✅ 正确:断言不变量
def test_models_have_required_fields():
    for model in AVAILABLE_MODELS:
        assert model.name
        assert model.context_window > 0
        assert model.input_price_per_1k_usd >= 0
```

---

## 八、Pytest 工程组织

```
v6/
  v6/
    context/
    sandbox/
    ...
  tests/                       # active suite
    test_microkernel.py
    test_compaction.py         # 与 src 模块一对一
    test_belief_store.py
    test_e2e_simple_task.py
    fixtures/
      sample_skills/
      sample_v6_home/
  tests-legacy/                # archived
```

**总测试数目标**(Phase 5 末):
- Unit:3000+
- Behavior:1000+
- E2E:200+ scenarios

---

## 九、Continuous Evaluation

### 9.1 每周 offline eval(继承 v5)

```bash
v6 eval run --offline --weekly      # 跑固定 50 测试集
v6 eval dashboard                   # 看涌现曲线
v6 eval compare --vs week-1         # 与首周对比
```

### 9.2 每个 goal 完成后 online eval(继承 v5)

```python
@on_message(MessageType.GOAL_ACHIEVE)
async def online_eval(state):
    metrics = compute_eval_metrics(state)
    await eval_store.append(metrics)
```

### 9.3 OTel + eval 联动

Eval metrics 自动发到 OTel → Grafana dashboard 显示涌现曲线。

---

## 十、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| 测试哲学 | snapshot / observable | **observable**(借 Flue) | 测试不脆 |
| Mock 范围 | 大量 / 极少 | **极少**(用 fake / real path) | Flue 经验 |
| LLM-as-judge | 多 prompt / 单 prompt | **单 prompt 0.0-1.0**(Anthropic) | 已经验证 |
| A/B 基线 | 上版 v6 / Claude Code 裸 | **Claude Code 裸** | 证明 v6 价值 |
| 测试集规模 | 20 / 50 / 200 | **50**(Phase 1-3),200(Phase 5)| 平衡 |
| 涌现验证里程碑 | 严格 / 宽松 | **里程碑明确**(see §6.3) | 自检 |
| Test/legacy 分层 | 是 / 否 | **是**(借 Flue) | 工程 |

---

> 下一篇:[14_implementation_roadmap.md](./14_implementation_roadmap.md) — Phase 0-5 实施路线 + 风险
