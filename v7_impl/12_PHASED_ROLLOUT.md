# v7 12 月分阶段上线计划(Phased Rollout)

> **文档版本**: 1.0
> **生成日期**: 2026-06-23
> **目标**: 把 [11_IMPLEMENTATION_TASKS.md](./11_IMPLEMENTATION_TASKS.md) 中 145 个原子任务组织为可发布的 7 个 Phase、12 个月节奏
> **关键原则**: 每个 Phase 必须有可演示的"工作切片",而不是"完成度不明的中间状态"

---

## 〇、阅读指南

### 0.1 与 11 任务文档的关系

- **11_IMPLEMENTATION_TASKS.md**:原子级任务清单,145 个任务,每个 30 分钟
- **12_PHASED_ROLLOUT.md(本文件)**:把这些任务组装成 7 个 Phase,每个 Phase 2-4 周,有明确的 Demo、验收、回滚

### 0.2 时间窗口约定

```
Week 1-2   = Phase 0 基础设施         (基础脚手架)
Week 3-6   = Phase 1 Kernel + 原语
Week 7-10  = Phase 2 认知 + 约束图
Week 11-16 = Phase 3 任务 + 多 Agent
Week 17-22 = Phase 4 Memory + MCP/A2A
Week 23-28 = Phase 5 Learning + Quality + PMP
Week 29-36 = Phase 6 Ops + Channels + Delivery
Week 37-48 = Phase 7 优化 + 生态 + 文档 + 培训(可选)
```

---

## 一、Phase 总览

| Phase | 周 | 主要交付物 | 可演示特性 | 风险等级 |
|-------|----|----------|----------|---------|
| 0 | 1-2 | monorepo + CI/CD + 10 包骨架 | `uv run v7 --version` | 低 |
| 1 | 3-6 | Kernel + 8 原语 + Supervisor | Mock agent 跑通主循环 | 中 |
| 2 | 7-10 | 6 层记忆 + Constraint Graph + I-12 | 写 1 个 goal,看 drift 检测 | 中 |
| 3 | 11-16 | 任务编排 + 6 多 Agent 协议 | CNP/Auction/Consensus demo | 高 |
| 4 | 17-22 | Memory + MCP/A2A + Tools + Skills | 接入 1 个 MCP server 跑通 | 中 |
| 5 | 23-28 | Learning + Quality + PMP + Security | 5 级校验流水线 + Devil's Advocate | 中 |
| 6 | 29-36 | Channels + CLI + Dashboard + Deploy | 50 任务基准 + Chaos test | 高 |
| 7 | 37-48 | 优化 + 生态 + 培训 + 文档 | v7.0.0 GA 发布 | 低 |

---

## 二、Phase 0:基础设施(Week 1-2)

**Slogan**:"项目能跑起来。"

### 2.1 任务范围

[11_IMPLEMENTATION_TASKS.md §1](./11_IMPLEMENTATION_TASKS.md) 全部 30 个任务:
- V7-SHARED-P0-001 ~ V7-SHARED-P0-009(9 个)
- V7-INFRA-P0-010 ~ V7-INFRA-P0-022(13 个,含 Persistence 4 个 + Sandbox 2 个 + Vector/Graph/Secrets/Observability 7 个)
- V7-TESTING-P0-023 ~ V7-TESTING-P0-026(4 个)
- V7-CI-P0-027 ~ V7-CI-P0-030(4 个)

### 2.2 验收标准

| 类别 | 标准 |
|------|------|
| **构建** | `uv sync` 无错,`uv.lock` 提交 |
| **包** | 10 个 workspace 成员包全部 scaffolded,各自 py.typed 标记 |
| **测试** | `pytest tests/unit -m unit` 全通过,InMemoryPersistence 覆盖率 100% |
| **CI** | `.github/workflows/ci.yml` lint + unit 阶段全绿 |
| **容器** | `docker build -f docker/Dockerfile .` 成功 |
| **文档** | README.md 包含 Quick Start |

### 2.3 Demo(Week 2 末)

```bash
# 1. 克隆并构建
git clone https://github.com/v7-org/v7.git
cd v7 && uv sync

# 2. 跑测试
uv run pytest packages/v7-infra/tests/unit -v

# 3. 构建镜像
docker build -f docker/Dockerfile -t v7:dev .

# 4. 验证 CLI 入口
docker run --rm v7:dev --version
# 预期:v7, version 7.0.0
```

### 2.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚策略 |
|------|------|------|---------|
| Pydantic v2 与某些库不兼容 | Adapter 集成失败 | 锁定次版本 `~=2.10` | 退回 pydantic v1(临时) |
| uv workspace 配置错误 | 子包互不可见 | 跟随官方 uv 文档 | 退回 pip + path install |
| Docker 镜像过大(> 2GB) | CI 慢 | 多阶段构建,剥离 .venv build deps | 接受慢但功能完整 |

### 2.5 Exit Criteria(进入 Phase 1)

- [ ] 10 个包全部可独立 `pytest`
- [ ] CI 主流程 ≤ 10 分钟
- [ ] Docker 镜像 ≤ 1.5GB
- [ ] README 完整,新工程师可在 30 分钟内跑通 Quick Start

---

## 三、Phase 1:Kernel + 8 原语(Week 3-6)

**Slogan**:"微内核循环能跑通一次 happy path。"

### 3.1 任务范围

[11_IMPLEMENTATION_TASKS.md §2](./11_IMPLEMENTATION_TASKS.md) 全部 24 个任务:
- V7-CORE-P1-031 ~ V7-CORE-P1-039(8 原语)
- V7-CORE-P1-040 ~ V7-CORE-P1-042(KernelState + Invariants + Checkpoint)
- V7-CORE-P1-043 ~ V7-CORE-P1-047(5 级 Runtime + Supervisor)
- V7-CORE-P1-048 ~ V7-CORE-P1-052(Planner/Executor/Critic/Policy/Loop)
- V7-CORE-P1-053 ~ V7-CORE-P1-054(V7Message Protocol)

### 3.2 验收标准

| 类别 | 标准 |
|------|------|
| **核心** | KernelLoop 主循环代码 ≤ 250 行 |
| **原语** | 8 原语 Pydantic schema + 测试 100% 覆盖 |
| **不变量** | I-1 ~ I-12 全部断言函数 + 测试 |
| **Runtime** | Agent/Instance/Harness/Session/Operation/Turn 全部 Pydantic |
| **Supervisor** | 5 类 Check(invariant/cost/progress/quality/safety)全部可独立测试 |
| **Cache** | I-4 测试中 100% 命中,system prompt 字节稳定 |
| **Mock Loop** | Mock agent 跑 10 步不出错,最终 status=completed |

### 3.3 Demo(Week 6 末)

```python
# examples/phase1_demo.py
"""Phase 1 Demo:跑通 1 个 mock agent 的完整循环。"""
import asyncio
from v7_core import Goal, Criterion, KernelLoop, KernelState
from v7_core.kernel import MockPlanner, MockExecutor, MockCritic, MockPolicyEngine
from v7_core.runtime import InMemorySupervisor
from v7_core.kernel.checkpoint import InMemoryCheckpointStore
from v7_cognition.belief import InMemoryBeliefStore
from v7_cognition.constraint import InMemoryConstraintStore


async def main():
    goal = Goal(
        id="goal_demo_001",
        description="Hello world from v7",
        success_criteria=[Criterion(description="returns 'hello world'")],
    )

    kernel = KernelLoop(
        planner=MockPlanner(),
        executor=MockExecutor(),
        critic=MockCritic(),
        supervisor=InMemorySupervisor(checks=["invariant", "cost"]),
        policy_engine=MockPolicyEngine(allow_all=True),
        belief_store=InMemoryBeliefStore(),
        constraint_store=InMemoryConstraintStore(),
        checkpoint_store=InMemoryCheckpointStore(),
        config=HarnessConfig(),
    )

    state = KernelState(goal=goal)
    final = await kernel.run(state)

    print(f"status: {final.status}")
    print(f"iterations: {final.iterations_used}")
    print(f"cost_usd: {final.cost_so_far_usd}")
    assert final.status == "completed"


if __name__ == "__main__":
    asyncio.run(main())
```

### 3.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚 |
|------|------|------|------|
| Supervisor 与 Planner 职责混淆 | state 被多方修改 | Supervisor 只读,ViolationResponse 通过专门 channel | 拆出独立 Supervisor package |
| Invariant 检查函数过多性能开销 | 主循环变慢 | lazy 检查,只在 transition 时 | 降低检查频率 |
| Kernel 主循环 > 250 行 | 不可读 | 抽 helper 函数到 `loop_helpers.py` | 接受更长但加注释 |

### 3.5 Exit Criteria

- [ ] `examples/phase1_demo.py` 跑通
- [ ] 8 原语 schema 通过 strict mode 测试
- [ ] I-4 cache 命中测试 100%
- [ ] KernelLoop 代码 ≤ 250 行(用 `wc -l packages/v7-core/src/v7_core/kernel/loop.py`)
- [ ] v7-core 测试覆盖率 ≥ 95%

---

## 四、Phase 2:认知层 + 约束图(Week 7-10)

**Slogan**:"形式化需求工程 + I-12 强制传播。"

### 4.1 任务范围

[11_IMPLEMENTATION_TASKS.md §3](./11_IMPLEMENTATION_TASKS.md) 全部 20 个任务:
- V7-COGNITION-P2-055 ~ V7-COGNITION-P2-060(6 层记忆 + Extractor/Rationalizer/Integrator/Archiver)
- V7-COGNITION-P2-061 ~ V7-COGNITION-P2-063(Context Engineering)
- V7-COGNITION-P2-064 ~ V7-COGNITION-P2-067(Constraint Graph + Drift + Propagator + State Machine)
- V7-COGNITION-P2-068 ~ V7-COGNITION-P2-070(Belief Store)
- V7-COGNITION-P2-071 ~ V7-COGNITION-P2-073(Intent 3 层)
- V7-COGNITION-P2-074(KG)

### 4.2 验收标准

| 类别 | 标准 |
|------|------|
| **记忆** | L0-L5 6 层全部实现,Extraction 流水线工作 |
| **Context** | 4 级压缩(截断/摘要/抽取/分块)跑通 |
| **Constraint** | 4 种边(depends_on/implies/conflicts_with/refines/supersedes) |
| **Drift** | T-2 算法 < 100ms on 1000 constraints |
| **I-12** | belief 更新触发 dependent constraint 重评 |
| **Belief** | Bayesian update + decay + contradiction |
| **Intent** | 3 层(语义/语用/对话)实现 + 测试 |
| **KG** | triplet CRUD on NetworkX + Neo4j(可选) |

### 4.3 Demo(Week 10 末)

```python
# examples/phase2_demo.py
"""Phase 2 Demo:形式化需求工程 + I-12 传播。"""
import asyncio
from v7_cognition.memory import (
    ConversationLayer, SessionLayer, ProjectLayer,
    IndividualLayer, Extractor, Rationalizer,
)
from v7_cognition.constraint import (
    ConstraintGraph, DriftDetector, ConstraintPropagator,
)
from v7_cognition.belief import BeliefStore, bayesian_update


async def main():
    # 1. 模拟用户对话
    conv = ConversationLayer()
    await conv.add("user", "我偏好用 Python 写后端")

    # 2. Extractor 提取 belief
    extractor = Extractor()
    beliefs = await extractor.extract(conv)

    # 3. 添加 constraint
    graph = ConstraintGraph()
    await graph.add_node(beliefs[0])
    await graph.add_node(Constraint(
        description="Code must use Python",
        type=ConstraintType.FUNCTIONAL,
    ))
    await graph.add_edge(beliefs[0].id, constraint.id, "implies")

    # 4. Drift detection
    new_constraint = Constraint(description="Use Rust instead", ...)
    drift = await DriftDetector(graph).detect(new_constraint)
    assert len(drift.violations) > 0  # 应检测到矛盾

    # 5. I-12 传播
    belief = await BeliefStore().get(beliefs[0].id)
    belief.confidence = 0.95
    events = await ConstraintPropagator(graph).propagate(
        BeliefChange(target_id=belief.id, kind="updated")
    )
    assert len(events) > 0  # 依赖 constraint 应被重评

    print("Phase 2 Demo OK")


asyncio.run(main())
```

### 4.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚 |
|------|------|------|------|
| Drift detection 性能不达标 | 系统响应慢 | 索引 + caching + lazy | 限制 graph 节点数 |
| Compressor 4 级实现难 | context 质量差 | 简化:截断 + 摘要(2 级足够) | 退到只实现截断 + 摘要 |
| Intent 3 层准确率低 | 误解用户 | LLM-as-judge + 反馈 | 用规则 + 简单 LLM prompt |

### 4.5 Exit Criteria

- [ ] Drift detection benchmark < 100ms
- [ ] 6 层记忆全部 persistence 验证
- [ ] I-12 传播可视化演示
- [ ] Bayesian update property test 100 examples 通过
- [ ] v7-cognition 测试覆盖率 ≥ 95%

---

## 五、Phase 3:任务编排 + 多 Agent 协议(Week 11-16)

**Slogan**:"形式化多 Agent 协议 + 任务生命周期。"

### 5.1 任务范围

[11_IMPLEMENTATION_TASKS.md §4](./11_IMPLEMENTATION_TASKS.md) 全部 19 个任务:
- V7-SERVICES-P3-075 ~ V7-SERVICES-P3-079(Orchestrator + 5 Task Types)
- V7-SERVICES-P3-080 ~ V7-SERVICES-P3-088(9 个多 Agent 协议)
- V7-SERVICES-P3-089 ~ V7-SERVICES-P3-091(35 Hooks)
- V7-SERVICES-P3-092 ~ V7-SERVICES-P3-093(Lifecycle + Liveness)

### 5.2 验收标准

| 类别 | 标准 |
|------|------|
| **Task Orchestration** | 5 种 Task 全部跑通(S/OT/C/H/D) |
| **Multi-Agent** | CNP 6 阶段 / Auction / Consensus / Deadlock / Race / Supervisor 全部实现 |
| **Hook** | 35 事件定义 + 6 类型 executor |
| **Lifecycle** | 14 状态 Petri Net + Liveness Monitor |

### 5.3 Demo(Week 16 末)

```python
# examples/phase3_demo.py
"""Phase 3 Demo:CNP + Consensus + Deadlock 检测。"""
import asyncio
from v7_services.multiagent import (
    ContractNetManager, ConsensusManager, DeadlockDetector,
)


async def cnp_demo():
    cnp = ContractNetManager(agent_id="orch")
    announcement = await cnp.announce(
        task_spec={"description": "compute sum"},
        required_capabilities=["python"],
        target_contractors=["worker_1", "worker_2", "worker_3"],
    )
    bids = await cnp.collect_bids(announcement, timeout=5)
    winner = await cnp.select_winner(announcement, bids)
    print(f"CNP winner: {winner.contractor_id}")


async def consensus_demo():
    consensus = ConsensusManager(
        agent_id="node_1",
        peers=["node_2", "node_3", "node_4", "node_5"],
    )
    result = await consensus.propose(
        decision=DecisionRecord(action="continue"),
        timeout_seconds=10,
    )
    assert result.committed


async def deadlock_demo():
    detector = DeadlockDetector()
    # 模拟 3 个 agent 等资源
    detector.add_wait("A", "B", "R1")
    detector.add_wait("B", "C", "R2")
    detector.add_wait("C", "A", "R3")
    cycles = detector.detect()
    assert len(cycles) == 1


asyncio.run(cnp_demo())
asyncio.run(consensus_demo())
asyncio.run(deadlock_demo())
```

### 5.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚 |
|------|------|------|------|
| CNP 慢(LLM bid) | 编排卡顿 | 限制 bid 数 + 异步 + caching | 简化:仅 cost-based 选择 |
| Consensus leader 选举死循环 | 永久挂起 | 加 timeout + random backoff | 退回单 leader 模式 |
| WFG 误报 | 误杀合法并发 | 时间窗口 + 假阳性容忍 | 调高检测阈值 |
| 35 Hook 事件过多 | 测试爆炸 | 按类别分组测试 | 简化为 15 核心事件 |

### 5.5 Exit Criteria

- [ ] CNP 6 阶段 functional test 通过
- [ ] 5 agent Consensus 达成
- [ ] WFG 检测 benchmark O(V+E)
- [ ] 35 Hook 事件全部注册
- [ ] v7-services 测试覆盖率 ≥ 85%

---

## 六、Phase 4:Memory + MCP/A2A(Week 17-22)

**Slogan**:"MCP/A2A first-class 集成 + 工具生态。"

### 6.1 任务范围

[11_IMPLEMENTATION_TASKS.md §5](./11_IMPLEMENTATION_TASKS.md) 全部 17 个任务:
- V7-COGNITION-P4-094 ~ V7-COGNITION-P4-095(Vector + Embedding)
- V7-AGENTS-P4-096 ~ V7-AGENTS-P4-099(Profile/Workflow/Subagent/Prompt)
- V7-SERVICES-P4-100 ~ V7-SERVICES-P4-108(MCP × 3 + A2A × 3 + Skill + Tools × 2)
- V7-CORE-P4-109 ~ V7-CORE-P4-110(Prompt System + Harness 12-factor)

### 6.2 验收标准

| 类别 | 标准 |
|------|------|
| **Vector-backed** | BeliefStore 语义搜索 < 50ms |
| **Agents** | 5 Workflow 范式 + 5 内置 Subagent Profile |
| **MCP** | Client + Server + Manager,3 个 server 集成测试 |
| **A2A** | Client + Server + Agent Card + Capability 协商 |
| **Skills** | agentskills.io 兼容加载 |
| **Tools** | 5 内置工具 + 权限系统 |
| **Prompt** | 组件化 + Cache(系统 prompt 字节稳定) |
| **Cache** | 单 session cache hit rate ≥ 90% |

### 6.3 Demo(Week 22 末)

```python
# examples/phase4_demo.py
"""Phase 4 Demo:MCP + A2A + Cache 命中。"""
import asyncio
from v7_services.mcp import MCPManager
from v7_services.a2a import A2AServer, AgentCard
from v7_agents import AgentProfile
from v7_core.prompt import PromptBuilder


async def mcp_demo():
    manager = MCPManager()
    # 连接 3 个 MCP server
    await manager.connect("filesystem", "stdio://mcp-fs")
    await manager.connect("github", "stdio://mcp-github")
    await manager.connect("web", "http://localhost:8765")

    # 调用工具
    files = await manager.call("filesystem", "list_dir", {"path": "/tmp"})
    print(f"Files: {files}")


async def a2a_demo():
    server = A2AServer(agent_card=AgentCard(
        name="v7_agent",
        version="7.0.0",
        capabilities=["research", "code_review"],
    ))
    await server.start(host="localhost", port=8765)


async def cache_demo():
    builder = PromptBuilder()
    p1 = await builder.build(system="You are a helper", user="hello")
    p2 = await builder.build(system="You are a helper", user="hello again")
    assert p1.system_hash == p2.system_hash  # I-4 Cache Sacred


asyncio.run(mcp_demo())
asyncio.run(a2a_demo())
asyncio.run(cache_demo())
```

### 6.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚 |
|------|------|------|------|
| MCP SDK API 变化 | 集成失败 | 锁版本 + 适配层 | 仅 stdio transport |
| A2A 协议不稳定 | 互操作差 | capability 协商 | 仅自洽模式 |
| Cache hit rate 不达标 | 成本高 | 调整 anchor 位置 + 强制压缩 | 降低目标到 80% |
| Tool 权限过严 | 用户体验差 | 风险等级自动评估 | 默认 allow,日志审计 |

### 6.5 Exit Criteria

- [ ] 3 个 MCP server 集成测试通过
- [ ] 2 个 A2A server 集成测试通过
- [ ] 5 内置工具 100% 覆盖
- [ ] Cache hit rate ≥ 90% (1k request test)
- [ ] v7-agents 测试覆盖率 ≥ 95%

---

## 七、Phase 5:Learning + Quality + PMP(Week 23-28)

**Slogan**:"元认知 + 5 级校验 + PMP first-class。"

### 7.1 任务范围

[11_IMPLEMENTATION_TASKS.md §6](./11_IMPLEMENTATION_TASKS.md) 全部 13 个任务:
- V7-SERVICES-P5-111 ~ V7-SERVICES-P5-115(Safety/Security/Quality)
- V7-SERVICES-P5-116 ~ V7-SERVICES-P5-118(PMP × 3)
- V7-COGNITION-P5-119 ~ V7-COGNITION-P5-123(Learning × 5)

### 7.2 验收标准

| 类别 | 标准 |
|------|------|
| **Policy** | OPA-style 规则引擎 |
| **Safety** | Moderator + PII(7 模式)+ Injection(9 模式) |
| **Security** | IAM(RBAC+ABAC)+ Secret + Audit(append-only+签名) |
| **5-Level Validation** | Schema/Policy/Invariant/Acceptance/Cross 全部跑通 |
| **PMP** | WBS + RACI + Risk Register(Monte Carlo)+ Change Control |
| **Learning** | Reflection(必 file:line 证据)+ Devil's Advocate + 4 类信号 + Curator + Evolution |

### 7.3 Demo(Week 28 末)

```python
# examples/phase5_demo.py
"""Phase 5 Demo:5 级校验 + Devil's Advocate + PMP Risk Register。"""
import asyncio
from v7_services.quality import FiveLevelValidation
from v7_cognition.learning import ReflectionEngine, DevilsAdvocate
from v7_services.pmp import RiskRegister, MonteCarloSimulator


async def validation_demo():
    validator = FiveLevelValidation()
    result = await validator.validate(
        output={"answer": "42", "confidence": 0.95},
        spec={"type": "object", "required": ["answer"]},
        goal_id="goal_demo",
    )
    assert result.passed


async def devil_demo():
    advocate = DevilsAdvocate()
    # 用独立 LLM 实例挑战既有 reflection
    challenge = await advocate.challenge(
        reflection="We've decided to use NoSQL because it's faster",
        evidence=["file://src/db.py:42"],
    )
    print(f"Devil's Advocate counter: {challenge}")


async def risk_demo():
    register = RiskRegister()
    register.add("R1", "LLM rate limit", p=0.7, i=0.7)
    register.add("R2", "DB outage", p=0.2, i=0.9)
    simulator = MonteCarloSimulator(register, iterations=10000)
    dist = simulator.simulate()
    print(f"Project expected: ${dist.mean:.0f}, P90: ${dist.p90:.0f}")


asyncio.run(validation_demo())
asyncio.run(devil_demo())
asyncio.run(risk_demo())
```

### 7.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚 |
|------|------|------|------|
| Devil's Advocate LLM 成本高 | 预算超 | 节流 + 只对关键 reflection 触发 | 退到规则启发式 |
| 5 级校验过严 | 通过率低 | 调阈值 + bypass 通道 | 临时降为 3 级 |
| Monte Carlo 10000 次太慢 | 反馈迟缓 | 1000 次 + 抽样 | 简化概率模型 |

### 7.5 Exit Criteria

- [ ] 4 类学习信号采集工作
- [ ] Reflection 必有 file:line 证据
- [ ] 5 级校验流水线通过 50 个测试用例
- [ ] PMP 12 原则映射文档完整
- [ ] Devil's Advocate 独立 LLM 实例验证

---

## 八、Phase 6:Ops + Channels + Delivery(Week 29-36)

**Slogan**:"可发布 v7.0.0 + 50 任务基准。"

### 8.1 任务范围

[11_IMPLEMENTATION_TASKS.md §7](./11_IMPLEMENTATION_TASKS.md) 全部 18 个任务:
- V7-CHANNELS-P6-124 ~ V7-CHANNELS-P6-127(17 Channels)
- V7-CLI-P6-128 ~ V7-CLI-P6-130(CLI + TUI)
- V7-CHANNELS-P6-131 ~ V7-CHANNELS-P6-132(HTTP + Dashboard)
- V7-SERVICES-P6-133 ~ V7-SERVICES-P6-135(Resilience × 3)
- V7-SERVICES-P6-136 ~ V7-SERVICES-P6-137(Cost + Blueprint)
- V7-TESTING-P6-138 ~ V7-TESTING-P6-141(基准 + E2E + Chaos + Formal)

### 8.2 验收标准

| 类别 | 标准 |
|------|------|
| **Channels** | 17 通道全部接入,Gateway 路由正确 |
| **CLI** | 12 子命令可用,TUI(Textual)工作 |
| **HTTP** | FastAPI 服务 + OpenAPI 文档 + Dashboard |
| **Resilience** | FMEA + Fallback + Recovery + DR + Chaos 跑通 |
| **Cost** | Cost tracker + 优化建议 |
| **Blueprint** | Ecosystem + Gossip sync |
| **Benchmark** | 50 任务 vs Claude Code +30% |
| **E2E** | Playwright 覆盖 CLI/TUI/Dashboard |
| **Chaos** | 网络分区/Redis 失败/LLM 超时均恢复 |
| **Formal** | 7 定理全部验证(property-based) |

### 8.3 Demo(Week 36 末)

```bash
# 1. 部署到 staging
./scripts/release.sh v7.0.0-rc.1 staging

# 2. 跑 50 任务基准
uv run v7 benchmark --suite 50-tasks --output benchmark.json

# 3. 跑 Chaos 测试
uv run pytest tests/chaos -m chaos -v

# 4. 跑形式化定理
uv run pytest tests/formal -v

# 5. 验证 HTTP API
curl https://api-staging.v7.example.com/health/ready
```

```python
# examples/phase6_demo.py
"""Phase 6 Demo:全栈集成。"""
import asyncio
from v7.app import create_app  # FastAPI app
from v7_channels import Gateway


async def full_stack():
    # 1. 启动 Gateway
    gateway = Gateway(channels=["cli", "http", "websocket", "slack", "telegram"])
    await gateway.start()

    # 2. 处理 1 个多通道请求
    await gateway.route(
        channel="slack",
        message="用 Python 写一个 hello world",
        user="alice",
    )

    # 3. 验证 50 任务基准
    report = await run_50_task_benchmark()
    assert report.completion_rate > 0.95  # vs Claude Code 裸 +30%

    # 4. Chaos:kill redis
    await chaos.kill_redis()
    report = await run_50_task_benchmark()
    assert report.completion_rate > 0.80  # 韧性降级

    print("Phase 6 Full Stack OK")


asyncio.run(full_stack())
```

### 8.4 风险与回滚

| 风险 | 影响 | 缓解 | 回滚 |
|------|------|------|------|
| 50 任务基准不达标 | 发布延迟 | 调优化点 + 启用 fallback | 推迟 GA,继续 P6 |
| Chaos test 失败 | 韧性差 | 补 fallback 路径 | 标注 partial resilience |
| 17 通道某几个不可用 | 用户体验 | 优先级排序,核心 4 个必通 | 拆分发布 |

### 8.5 Exit Criteria

- [ ] 50 任务基准 +30% vs Claude Code 裸
- [ ] 第 10 次重复任务耗时 -40%
- [ ] Chaos test 通过
- [ ] RPO ≤ 1h, RTO ≤ 4h
- [ ] 7 形式化定理全部验证
- [ ] FastAPI + Dashboard 公开演示
- [ ] 17 通道至少 8 个生产可用

---

## 九、Phase 7:优化 + 生态 + GA(Week 37-48,可选)

**Slogan**:"v7.0.0 GA + 文档/培训/社区。"

### 9.1 任务范围(可选 Phase)

- 性能优化(Speculative decoding, async batching)
- 文档完善(API reference + tutorial + cookbook)
- 培训材料(视频 + workshop + certification)
- 社区建设(GitHub discussions + Discord)
- Blueprint Marketplace
- 第三方集成(Claude/GPT/Gemini provider 完整支持)

### 9.2 GA 发布清单

- [ ] v7.0.0 tag
- [ ] Docker 镜像 `ghcr.io/v7-org/v7:7.0.0`
- [ ] Helm chart 发布
- [ ] 文档站点 v7.dev 上线
- [ ] CHANGELOG 完整
- [ ] Migration guide from v6
- [ ] 公告(blog + HN + Reddit + Twitter)

---

## 十、关键里程碑(汇总)

| Week | Milestone | 验证方式 |
|------|-----------|---------|
| 2 | 10 包骨架 + CI 绿 | `pytest packages/*/tests/unit` 通过 |
| 6 | Kernel Loop 跑通 mock | `examples/phase1_demo.py` 输出 "completed" |
| 10 | Drift detection 工作 | `examples/phase2_demo.py` violations > 0 |
| 16 | CNP + Consensus + Deadlock demo | 3 个 demo 同时通过 |
| 22 | MCP + A2A 集成 | 连接 3 个 server 不出错 |
| 28 | 5 级校验 + Devil's Advocate | 50 个测试用例通过 |
| 36 | 50 任务基准 + Chaos | benchmark.json + chaos test pass |
| 48 | v7.0.0 GA | tag + Docker + docs |

---

## 十一、风险登记册(Rollout 级)

| # | 风险 | P | I | 应对 |
|---|------|---|---|------|
| RR1 | AI Coding Agent 一次请求未完成 | 0.5 | 0.4 | 任务粒度拆小到 30 min |
| RR2 | 形式化定理验证失败 | 0.3 | 0.9 | 改 property-based 替代 |
| RR3 | 团队对 Supervisor 模式不熟 | 0.4 | 0.6 | 加 2 个 walk-through session |
| RR4 | MCP/A2A 协议不稳定 | 0.5 | 0.5 | capability 协商 + 适配层 |
| RR5 | Cache hit rate 难达 90% | 0.6 | 0.4 | 调整 anchor 位置 + 强制压缩 |
| RR6 | LLM 推理慢导致 CNP/Consensus 慢 | 0.6 | 0.6 | 简化协议 + 异步 + caching |
| RR7 | 50 任务基准不达标 | 0.4 | 0.8 | 延迟 GA,加 Phase 7 |
| RR8 | 第三方依赖(Renovate PR)冲突 | 0.5 | 0.3 | 锁定次版本 + 手动 review |
| RR9 | 测试覆盖率难达 95% | 0.5 | 0.5 | 排除 main 入口 + 文档 |
| RR10 | 用户期望管理(过承诺) | 0.6 | 0.7 | 早期 demo + 反馈循环 |

---

## 十二、关键决策回顾

### 12.1 已决策(来自 00_README.md)

| 决策 | 选择 |
|------|------|
| 语言 | Python 3.11+ |
| Schema | Pydantic v2 |
| 异步 | asyncio |
| LLM 适配 | LiteLLM |
| Vector DB | Qdrant + pgvector |
| Graph DB | Neo4j(生产)+ NetworkX(测试) |
| Persistence | SQLite + PostgreSQL |
| Cache | Redis + L1 内存 |
| OTel | OpenTelemetry |
| TUI | Textual |
| CLI | Typer |
| 测试 | pytest + pytest-asyncio + hypothesis |
| Linting | ruff + mypy strict |

### 12.2 待决策(本文件新引入)

| 决策 | 选项 | 倾向 | 决定时间 |
|------|------|------|---------|
| Skill 存储 | DB / 文件 | 文件(简单) | Phase 4 中 |
| CNP 消息总线 | Redis / 内存 | 内存(初期) | Phase 3 中 |
| Cost 优化策略 | 模型路由 / caching | 两者 | Phase 6 中 |
| Blueprint 共享 | Gossip / 中央注册 | Gossip(去中心) | Phase 6 中 |
| Channel 默认启用 | 8 个 / 全部 | 8 个核心 | Phase 6 初 |

---

## 十三、关键路径(Critical Path)

```
Phase 0(基础设施)
  └→ Phase 1(Kernel + 原语)              [最长]
       └→ Phase 2(认知层)
            └→ Phase 3(任务 + 多 Agent)  [次长]
                 └→ Phase 4(MCP/A2A)
                      └→ Phase 5(Quality + PMP)
                           └→ Phase 6(Channels + Deploy)
                                └→ Phase 7(GA)
```

**关键路径总长**:36 周(Phase 0-6)+ 12 周(Phase 7 可选)= 48 周(12 月)

**并行机会**:
- Phase 2 与 Phase 3 可部分并行(认知层与多 Agent 独立)
- Phase 4 与 Phase 5 可部分并行(MCP 集成与 PMP)

---

## 十四、Phase 退出失败应对

如果 Phase N 未达成 Exit Criteria:

1. **不进入 Phase N+1**
2. **记录 BLOCKED 任务**
3. **分两支**:
   - 修复路径:花 1 周重试
   - 简化路径:调整 Exit Criteria,简化范围

示例:
- Phase 1 失败:Kernel Loop > 250 行 → 重构 helper 或放宽到 300 行
- Phase 3 失败:Consensus demo 不稳定 → 退回单 leader 简化版

---

## 十五、Phase 6 → GA 转换

当 Phase 6 Exit Criteria 全部满足:

```bash
# 1. 完整 e2e 跑一遍
./scripts/full_e2e.sh

# 2. 创建 release 分支
git checkout -b release/7.0.0
git tag v7.0.0

# 3. 构建生产镜像
docker buildx build --platform linux/amd64,linux/arm64 \
  -t ghcr.io/v7-org/v7:7.0.0 -t ghcr.io/v7-org/v7:latest --push .

# 4. 部署 staging → prod
./scripts/deploy.sh staging
./scripts/deploy.sh prod --manual-approval

# 5. 验证 prod 健康
curl https://api.v7.example.com/health/ready

# 6. 发布公告
./scripts/announce.sh --channels "blog,hn,reddit,twitter"
```

---

## 十六、回滚总策略

### 16.1 单 Phase 回滚

每个 Phase 结束时有 baseline(commit hash + Docker tag)。如果 Phase N+1 发现 Phase N 有根本性错误:

```bash
git checkout <phase-N-baseline-tag>
docker build -t v7:rollback-<N> -f docker/Dockerfile .
./scripts/deploy.sh prod --image v7:rollback-<N>
```

### 16.2 全局回滚

保留 v6 作为 fallback。v7.0.0 至少 1 个月内可一键回滚到 v6.x。

---

## 十七、术语速查

| 缩写 | 全称 |
|------|------|
| GA | General Availability |
| RC | Release Candidate |
| E2E | End-to-End |
| CNP | Contract Net Protocol |
| OTel | OpenTelemetry |
| LLM | Large Language Model |
| MCP | Model Context Protocol |
| A2A | Agent2Agent |
| P0/P1/P2 | 优先级(0=critical, 1=important, 2=nice) |

---

## 十八、参考时间表(Gantt 风格)

```
Week  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36
─────────────────────────────────────────────────────────────────────────────────────────────────────────────
P0    ████████
P1          ████████████
P2                       ████████████
P3                                     ████████████████████
P4                                                       ████████████████████
P5                                                                           ████████████████████
P6                                                                                             ████████████████████
```

---

> **下一步**: 开始执行 Phase 0 任务,从 [11_IMPLEMENTATION_TASKS.md §1](./11_IMPLEMENTATION_TASKS.md) V7-SHARED-P0-001 开始。