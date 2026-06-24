# 09 · 测试策略

> v7 一共 **412+ 单测 + 7 个形式化属性测试 + 4 类混沌场景 + 4 个 k6 压测脚本**。
> 这一章讲清楚它们各自管什么、什么时候跑。

---

## 测试金字塔

```
                  ┌──────────────┐
                  │  Chaos       │  scripts/chaos_test.sh  (生产集群)
                  │  (4 类)      │  需要 chaos-mesh + k8s
                  └──────┬───────┘
              ┌───────────┴────────────┐
              │  Load (k6)             │  ops/k6/  (压测)
              │  4 脚本 + runner        │
              └───────────┬────────────┘
        ┌──────────────────┴──────────────────┐
        │  Formal (Hypothesis 属性测试)        │  tests/formal/  T-1~T-7
        │  7 个核心定理                        │
        └──────────────────┬──────────────────┘
   ┌───────────────────────┴───────────────────────┐
   │  Unit (pytest)                                │  packages/*/tests/unit/
   │  412+ 测试,~80% 行覆盖                         │  门槛 80%
   └───────────────────────────────────────────────┘
```

## 1. 单元测试 (Unit)

```bash
# 全跑
make test-unit

# 单包
uv run pytest packages/v7-core/tests/unit -v

# 单文件
uv run pytest packages/v7-core/tests/unit/test_invariants.py -v

# 关键词
uv run pytest packages/v7-core/tests/unit -k "deadlock" -v
```

**约定**:
- 文件名 `test_<module>.py`
- 函数名 `test_<behavior>_<expected>`
- 用 `pytest.mark.parametrize` 覆盖多个输入
- 用 `pytest.fixture` 共享 setup,放在 `conftest.py`
- 慢测试加 `@pytest.mark.slow`,默认 `make test-unit` 排除

**Mock 工具**:
- LLM:`v7-testing.MockLLM`(用 `v7_testing.factory.llm_response(...)` 生成假响应)
- 持久化:`v7-testing.InMemoryPersistence`
- 随机数:`v7-shared.time.fake_clock` 冻结时间
- 网络:`respx`(httpx mock)

**覆盖率门槛**:`make coverage` 报 `--cov-fail-under=80`,低于 80% CI 失败。

## 2. 形式化属性测试 (Formal)

`tests/formal/` 目录在仓库根,7 个文件对应 T-1 ~ T-7:

| 测试 | 验证 | 文件 |
|---|---|---|
| T-1 | KernelLoop 终止性 | `test_T1_termination.py` |
| T-2 | Constraint Drift 检测完备 | `test_T2_drift.py` |
| T-3 | WFG 死锁检测 0 漏报 | `test_T3_deadlock.py` |
| T-4 | Belief confidence ∈ [0.001, 0.999] | `test_T4_belief.py` |
| T-5 | Cost 计量不超预算 | `test_T5_cost.py` |
| T-6 | Constraint 传播幂等 | `test_T6_propagation.py` |
| T-7 | Raft 多数派 commit | `test_T7_consensus.py` |

跑法:

```bash
uv run pytest tests/formal -v
```

**原理**:Hypothesis 随机生成 1000+ 输入,断言不变量永远成立。比手写单测覆盖率高 10x。

**加一个新 T-8**:
1. `tests/formal/test_T8_my_thing.py`
2. 用 `@given(st.integers(), st.text(), ...)` 声明策略
3. 写 `@invariant` 装饰的断言
4. 跑 `uv run pytest tests/formal/test_T8_my_thing.py -v --hypothesis-seed=0`

## 3. 混沌测试 (Chaos)

`scripts/chaos_test.sh` 4 类场景,需要 chaos-mesh 已经在目标集群装好:

| 场景 | 命令 | 验证 |
|---|---|---|
| 网络分区 | `bash scripts/chaos_test.sh partition` | 30s 分区,服务仍响应 |
| Pod Kill | `bash scripts/chaos_test.sh podkill` | 删一个 pod,看自愈 |
| CPU 压测 | `bash scripts/chaos_test.sh cpu` | 80% CPU 60s,HPA 扩容 |
| LLM 失败 | `bash scripts/chaos_test.sh llm` | 切断 api.anthropic.com,fallback 触发 |
| 全跑 | `bash scripts/chaos_test.sh all` | 4 个依次跑 |

详见 [15 · 混沌工程](15-chaos-engineering.md)。

## 4. 负载测试 (k6)

`ops/k6/` 4 个脚本:

| 脚本 | 场景 | 目标 |
|---|---|---|
| `goals-execution.js` | 持续提交 Goal | 验证 throughput |
| `health-check.js` | 高频 ping | 验证 latency baseline |
| `mixed-load.js` | 混合 read/write | 模拟真实流量 |
| `spike-test.js` | 突发峰值 | 验证 HPA |

`run-load-tests.sh` 是 wrapper,详细见 [16 · 负载测试](16-load-testing.md)。

## CI 流水线(假设)

`make test` 在 PR 触发,4 步全过才合并:

```
[1/4] ruff check .           # 风格
[1/4] ruff format --check .  # 格式
[2/4] mypy strict             # 类型(3 个包)
[3/4] pytest -m unit          # 单测
[4/4] pytest --cov-fail-under=80  # 覆盖率
```

`.pre-commit-config.yaml` 让 commit 时自动跑前两步。

## 调试技巧

### "我新加的测试不跑"

- 检查文件是否在 `packages/<pkg>/tests/unit/` 下
- 检查函数名是否以 `test_` 开头
- 检查 `pytest.ini` / `pyproject.toml [tool.pytest.ini_options]` 里的 `testpaths` / `python_files`

### "测试间相互污染"

- 共享 fixture 用 `scope="session"`
- 持久化 / Belief Store 用 function-scoped fixture,每个测试一个干净实例
- 时间用 `v7-shared.time.fake_clock`

### "单测过但集成失败"

- 看 `packages/v7-testing/CHANGELOG.md` 是否有新的 mock helper
- 检查有没有用真实网络/HTTP(应 mock)
- 跑 `make test-all`(包含 `@pytest.mark.integration` 的测试)

### "覆盖率掉到 80% 以下"

```bash
make coverage
open htmlcov/index.html
# 红 = 未覆盖
# 加测试 → 重新 make coverage
```

CI 不会 merge 掉覆盖率的 PR。

## 写测试的 5 条规则

1. **一个 test_ 函数只测一个行为**。不要 `test_create_and_update_and_delete`。
2. **断言要可读**。`assert user.name == "alice"` 比 `assert user.name.startswith("ali")` 易懂。
3. **失败信息要可定位**。pytest 的 `assert` 自动给 diff,自己写 try/except 反而差。
4. **不要 sleep**。用 `await asyncio.sleep(0)` 让出事件循环,或 mock 时钟。
5. **Hypothesis 比循环好**。遇到 Pydantic model / 数值边界,先想能不能用 `@given`。
