# 06 · 运行时内核

> 路径:`packages/v7-core/src/v7_core/`
> 核心三件:8 原语 / 11 阶段主循环 / 12 条不变量 / Supervisor

---

## 8 个原语

来自 `v7-core/primitives/`,每一个都是 Pydantic v2 BaseModel:

| 原语 | 作用 | 典型字段 |
|---|---|---|
| **Goal** | 顶层意图 | `id`, `description`, `constraints`, `success_criteria` |
| **Plan** | 目标分解 | `goal_id`, `steps[]`, `priority` |
| **PlanStep** | 计划一步 | `id`, `action`, `preconditions`, `expected_observation` |
| **Action** | 可执行动作 | `id`, `tool`, `args`, `timeout_s` |
| **Observation** | 动作结果 | `id`, `action_id`, `result`, `error` |
| **Belief** | 主观置信 | `id`, `claim`, `confidence` ∈ [0.001, 0.999] |
| **Value** | 标量度量(成本/质量/时间) | `name`, `amount`, `unit` |
| **Request** | 跨 Agent 协议消息 | `protocol`, `sender`, `recipient`, `payload` |
| **Constraint** | 硬约束(供 I-12 传播) | `predicate`, `severity` |

> "8 原语"在文档里有时被算成 9 个(`Request` / `Constraint` / `Contract` 也算),以 `primitives/` 目录里实际文件数为准。

## 11 阶段主循环

`v7-core/kernel/loop.py` 是 KernelLoop,约 150 行(注释里写 ≤ 250 行,实际 ~150)。每轮按顺序执行:

```
Supervisor → Invariant → Critic → Planner → Policy →
Execute → Belief → Constraint → Checkpoint → Bookkeeping → Done
```

| 阶段 | 做什么 | 出错时 |
|---|---|---|
| **Supervisor** | 5 类 Check:Invariant / Cost / Progress / Quality / Safety | ViolationAction:Continue / Pause / Replan / Rollback / Abort |
| **Invariant** | 跑 12 条 I-N | 任何一条失败 → Abort |
| **Critic** | 上一步 Observation 的合理性检查 | 不合理 → Replan |
| **Planner** | 把 Goal 拆 Plan / 把 Plan 拆 Step | 不可行 → Escalate 到 Replan |
| **Policy** | 鉴权 / Rate Limit / Cost Gate | 拒绝 → Abort |
| **Execute** | 调 Action 调 Tool | 超时 / 异常 → Retry / 标记 Observation 失败 |
| **Belief** | 更新 Bayesian Belief(成功 → +evidence,失败 → -evidence) | 置信跌破阈值 → Replan |
| **Constraint** | I-12 强制传播,任何新 Observation 都要重检 Constraint Graph | 冲突 → Replan |
| **Checkpoint** | 持久化状态到 v7-infra/persistence | 失败 → 整体 Abort(写不下去就别跑) |
| **Bookkeeping** | 更新 6 层记忆 + Cost Counter + Audit Log | 失败只 warning |
| **Done** | 满足 success_criteria → 返回 | 满足不了 → 进下一轮 |

## 12 条不变量 (I-1 ~ I-12)

`v7-core/kernel/invariants.py`,每一条都是一个布尔函数,在每轮循环必跑。

| ID | 名字 | 内容 |
|---|---|---|
| I-1 | 全文本接口 | 所有跨 Agent 通信都是文本(JSON),无二进制 |
| I-2 | 必有 Observation | 每个 Action 都必须有对应的 Observation(成功/失败/超时) |
| I-3 | 可重放 | KernelLoop 给定初始状态 + Goal 必须能重放出相同 Plan |
| I-4 | Cache Sacred | 缓存命中后必须等效于原操作,不允许差异化 |
| I-5 | 全 Adapter 化 | 所有外部依赖都走 v7-infra adapter,不能直接 import 第三方 SDK |
| I-6 | OTel 自动追踪 | 每个 KernelLoop 周期都被 OTel span 包裹 |
| I-7 | 结构化错误 | 所有异常都是 `V7Error` 子类(见 v7-shared/errors.py) |
| I-8 | Requirement Consistency | Goal 的 success_criteria 在每个 PlanStep 里都对应一条规则 |
| I-9 | Task Liveness | Lifecycle Monitor 周期性 ping,超时则 abort(避免挂起) |
| I-10 | Deadlock-free | WFG(Wait-For Graph)检测 + Banker's Algorithm 兜底 |
| I-11 | Race-safe | 任何写共享状态前必须拿锁,锁有超时 |
| I-12 | Constraint Propagation | 新 Observation 必须触发 Constraint Graph 重算 |

> **形式化验证**:`tests/formal/` 下的 7 个属性测试(T-1 ~ T-7)对应其中最难证明的几条,跑 `pytest tests/formal -v`。

## Supervisor(哲学 11 的 Monitor-Actor 模式)

`v7-core/supervisor/checks/` 5 个文件对应 5 类 Check:

```
checks/
├── invariant.py     # 复用 kernel/invariants.py
├── cost.py          # 看 v7-services/cost
├── progress.py      # 看 Planner 是否在前进(避免循环)
├── quality.py       # 5-Level Validation 短链
└── safety.py        # PolicyEngine + PII Filter
```

每条 Check 返回 `(ok: bool, action: ViolationAction, reason: str)`,KernelLoop 根据 `action` 决定下一步:

| ViolationAction | 含义 |
|---|---|
| Continue | 警告但继续 |
| Pause | 暂停,等用户确认 |
| Replan | 调 Planner 重新拆解 |
| Rollback | 回滚到上一个 Checkpoint |
| Abort | 立刻终止 |

## KernelRuntime

`v7-core/runtime/runtime.py` 是 KernelLoop 的执行器,负责:
- 维护 Goal → Plan → PlanStep 的有向无环图
- 调度并行 PlanStep(用 asyncio.gather,失败立即 cancel 其余)
- 维护 Belief Store 句柄
- 把每轮结果 emit 给 Hook 系统(见 [08 · 多 Agent 协议](08-multi-agent-protocols.md))

## 加一个新原语

1. 在 `packages/v7-core/src/v7_core/primitives/` 新建 `my_primitive.py`
2. 继承 `BaseModel`,所有字段加 `Field(...)` + 类型
3. 加 Pydantic validator(至少一个 `model_validator`)
4. 在 `primitives/__init__.py` `__all__` 里 export
5. 在 `kernel/loop.py` 加一个 stage(必要时)
6. 写测试 `packages/v7-core/tests/unit/primitives/test_my_primitive.py`
7. 跑 `uv run pytest packages/v7-core/tests/unit -k my_primitive -v`

## 加一条新不变量

1. 在 `kernel/invariants.py` 加 `def invariant_I_13_my_thing(state, ctx) -> tuple[bool, str]`
2. 在 `INVARIANTS` 列表里 append
3. 如果是性能敏感的,加一个 `pytest.mark.fast` 标记
4. 在 `tests/formal/test_T*.py` 加一个属性测试
5. 跑 `uv run pytest packages/v7-core/tests/unit -k "invariant or T8" -v`
6. 更新 `v7/15_INVARIANTS.md` 设计文档

## "为什么 `make type-check` 只跑 3 个包"

`Makefile` 第 33-34 行:

```make
type-check:
    uv run mypy packages/v7-shared/src packages/v7-infra/src packages/v7-testing/src
```

原因:`v7-core` 用了大量 Pydantic 泛型,`v7-cognition` / `v7-services` 用了高阶 type hints,完整 strict mypy 在大模型/Agent 场景下 false positive 太多,目前分阶段开启。当下策略:

- **strict**:`v7-shared` / `v7-infra` / `v7-testing`(基础,无 Agent 概念)
- **lenient**:`v7-core` / `v7-cognition` / `v7-services` / `v7-agents` / `v7-channels` / `v7-cli`
- **none**:`v7-benchmarks`(smoke)

要把 strict 推到更多包,先把每个包的 `pyproject.toml [tool.mypy]` 改成 `strict = true`,然后 `make type-check` 报什么修什么,别批量 `ignore`。
