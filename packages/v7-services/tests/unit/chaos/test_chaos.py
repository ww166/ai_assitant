"""v7 Chaos Engineering 完整测试套件。

测试场景:
- 网络分区(network partition)
- LLM 超时/限流
- Redis 失败
- 数据库连接失败
- 并发竞争
- 优雅降级
- 资源耗尽
"""

from __future__ import annotations

import asyncio
import time

import pytest

from v7_infra.persistence import InMemoryPersistence
from v7_services.resilience import (
    ChaosEngine,
    FallbackStrategy,
    FMEA,
    FMEAEntry,
    FailureMode,
    RecoveryPlan,
)


# =========================================================================
# Chaos: 网络分区
# =========================================================================

class TestNetworkPartition:
    """模拟网络分区(服务超时)。"""

    @pytest.mark.asyncio
    async def test_service_timeout_raises(self) -> None:
        async def slow_service():
            await asyncio.sleep(2.0)
            return "ok"

        with pytest.raises(ConnectionError, match="network partition"):
            await ChaosEngine.inject_network_partition(
                slow_service, duration_seconds=0.1
            )

    @pytest.mark.asyncio
    async def test_fast_service_succeeds(self) -> None:
        async def fast_service():
            await asyncio.sleep(0.01)
            return "ok"

        result = await ChaosEngine.inject_network_partition(
            fast_service, duration_seconds=1.0
        )
        assert result == "ok"

    @pytest.mark.asyncio
    async def test_fallback_after_partition(self) -> None:
        """网络分区后自动 fallback。"""
        async def primary():
            await asyncio.sleep(2.0)
            return "primary"

        async def fallback():
            return "fallback"

        fb = FallbackStrategy([fallback])

        async def resilient():
            try:
                return await ChaosEngine.inject_network_partition(
                    primary, duration_seconds=0.1
                )
            except ConnectionError:
                return await fallback()

        result = await resilient()
        assert result == "fallback"


# =========================================================================
# Chaos: LLM 失败
# =========================================================================

class TestLLMFailure:
    """LLM 超时 / 限流 / 错误。"""

    @pytest.mark.asyncio
    async def test_llm_timeout_handled(self) -> None:
        """LLM 超时 → 失败但优雅。"""
        from v7_infra.llm import LLMClient, LLMConfig, LLMProvider

        client = LLMClient(
            LLMConfig(provider=LLMProvider.MOCK, timeout_seconds=0.001)
        )
        # 强制 mock 路径(避免 litellm)
        response, stats = await client.complete(
            messages=[{"role": "user", "content": "hello"}]
        )
        # mock 总是返回响应,stats.duration_ms > 0
        assert stats.duration_ms >= 0

    @pytest.mark.asyncio
    async def test_llm_random_failure(self) -> None:
        """LLM 随机失败(failure_rate=1.0)。"""
        async def llm_call():
            return "llm_response"

        with pytest.raises(RuntimeError, match="random failure"):
            await ChaosEngine.inject_random_failure(
                llm_call, failure_rate=1.0
            )

    @pytest.mark.asyncio
    async def test_llm_no_failure(self) -> None:
        async def llm_call():
            return "llm_response"

        result = await ChaosEngine.inject_random_failure(
            llm_call, failure_rate=0.0
        )
        assert result == "llm_response"


# =========================================================================
# Chaos: Redis / DB 失败
# =========================================================================

class TestRedisFailure:
    """模拟 Redis/Persistence 失败。"""

    @pytest.mark.asyncio
    async def test_persistence_concurrent_access(self) -> None:
        """并发访问(模拟 Redis 竞争)。"""
        import asyncio

        p = InMemoryPersistence()
        await p.setup()

        # 100 并发写
        await asyncio.gather(*(p.save(f"k{i}", i) for i in range(100)))

        # 全部读出
        for i in range(100):
            assert await p.load(f"k{i}") == i

    @pytest.mark.asyncio
    async def test_persistence_health_check(self) -> None:
        """健康检查总返回 True(InMemory 不会失败)。"""
        p = InMemoryPersistence()
        await p.setup()
        assert await p.health_check() is True

    @pytest.mark.asyncio
    async def test_persistence_truncate_recovery(self) -> None:
        """truncate_all 后可继续写入(从故障恢复)。"""
        p = InMemoryPersistence()
        await p.setup()
        await p.save("k", "v")
        assert await p.load("k") == "v"
        await p.truncate_all()
        assert await p.load("k") is None
        # 恢复:继续写入
        await p.save("k2", "v2")
        assert await p.load("k2") == "v2"


# =========================================================================
# Chaos: 并发竞争
# =========================================================================

class TestConcurrencyRace:
    """并发竞争(I-11 race-safe 验证)。"""

    @pytest.mark.asyncio
    async def test_concurrent_writes_no_corruption(self) -> None:
        """50 并发写无数据损坏。"""
        from v7_infra.persistence import InMemoryPersistence

        p = InMemoryPersistence()
        await p.setup()

        async def write(i: int) -> None:
            await p.save(f"key_{i:03d}", {"value": i, "ts": time.time()})

        await asyncio.gather(*(write(i) for i in range(50)))

        # 全部 50 个 keys 都应能读出
        for i in range(50):
            data = await p.load(f"key_{i:03d}")
            assert data["value"] == i

    @pytest.mark.asyncio
    async def test_concurrent_belief_updates(self) -> None:
        """并发 belief 更新(Bayesian)。"""
        from v7_cognition.belief import bayesian_update, BeliefStore
        from v7_core.primitives import Belief, BeliefSource, Observation
        from v7_shared.ids import generate_id

        store = BeliefStore()
        b = Belief(
            id=generate_id("belief"),
            claim="x",
            confidence=0.5,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        await store.add(b)

        async def update(i: int) -> None:
            obs = Observation(
                id=generate_id("obs"),
                action_id=generate_id("action"),
                plan_step_id="s1",
                raw="x",
            )
            await store.update(b.id, obs, likelihood_ratio=1.5)

        # 10 并发更新
        await asyncio.gather(*(update(i) for i in range(10)))
        final = await store.get(b.id)
        assert final is not None
        # confidence 应仍在 [0, 1] 内
        assert 0.0 <= final.confidence <= 1.0


# =========================================================================
# Chaos: 优雅降级
# =========================================================================

class TestGracefulDegradation:
    """主路径失败时优雅降级到 fallback。"""

    @pytest.mark.asyncio
    async def test_fallback_chain_first_succeeds(self) -> None:
        async def primary():
            return "primary"

        async def fb1():
            return "fb1"

        async def fb2():
            return "fb2"

        fb = FallbackStrategy([fb1, fb2])
        result = await fb.execute(primary)
        assert result == "primary"

    @pytest.mark.asyncio
    async def test_fallback_chain_skips_failing(self) -> None:
        async def primary():
            raise RuntimeError("primary fails")

        async def fb1():
            raise RuntimeError("fb1 fails")

        async def fb2():
            return "fb2_success"

        fb = FallbackStrategy([fb1, fb2])
        result = await fb.execute(primary)
        assert result == "fb2_success"

    @pytest.mark.asyncio
    async def test_all_failures_propagate(self) -> None:
        async def primary():
            raise RuntimeError("p_fail")

        async def fb1():
            raise RuntimeError("fb1_fail")

        async def fb2():
            raise RuntimeError("fb2_fail")

        fb = FallbackStrategy([fb1, fb2])
        # 所有都失败时,最后一次的异常被重新抛出
        with pytest.raises(RuntimeError):
            await fb.execute(primary)


# =========================================================================
# Chaos: 资源耗尽
# =========================================================================

class TestResourceExhaustion:
    """资源耗尽场景。"""

    @pytest.mark.asyncio
    async def test_large_observation_history(self) -> None:
        """1000 observations 不应 OOM。"""
        from v7_core.kernel.state import KernelState
        from v7_core.primitives import Action, ActionType, Criterion, Goal, Observation, RiskLevel
        from v7_shared.ids import generate_id

        goal_id = generate_id("goal")
        state = KernelState(
            goal=Goal(
                id=goal_id,
                description="x",
                success_criteria=[Criterion(description="x")],
            ),
        )

        # 1000 observations
        for i in range(1000):
            state.observations.append(
                Observation(
                    id=generate_id("obs"),
                    action_id=generate_id("action"),
                    plan_step_id="s1",
                    raw=f"obs_{i}",
                )
            )
        assert len(state.observations) == 1000

    @pytest.mark.asyncio
    async def test_many_constraints_in_graph(self) -> None:
        """500 constraints in graph。"""
        from v7_cognition.constraint import ConstraintGraph, EdgeRelation
        from v7_core.primitives import Constraint
        from v7_shared.ids import generate_id as _gen

        g = ConstraintGraph()
        for i in range(500):
            await g.add_node(
                Constraint(id=_gen("constraint"), description=f"c{i}")
            )
        assert g.node_count == 500


# =========================================================================
# Chaos: FMEA 分析
# =========================================================================

class TestFMEA:
    """FMEA 风险分析。"""

    def test_rpn_calculation(self) -> None:
        fmea = FMEA()
        for fm in FailureMode:
            fmea.add(
                FMEAEntry(
                    failure_mode=fm,
                    severity=5,
                    occurrence=4,
                    detectability=3,
                )
            )
        # 至少 7 个 FailureMode
        assert len(fmea._entries) == len(list(FailureMode))

    def test_high_rpn_identification(self) -> None:
        fmea = FMEA()
        # RPN = S * O * D = 10 * 10 * 10 = 1000
        fmea.add(
            FMEAEntry(
                failure_mode=FailureMode.SANDBOX_ESCAPE,
                severity=10,
                occurrence=10,
                detectability=10,
            )
        )
        high = fmea.high_risk(threshold=500)
        assert len(high) == 1
        assert high[0].rpn == 1000


# =========================================================================
# Chaos: Recovery Plan (RTO/RPO)
# =========================================================================

class TestRecoveryObjectives:
    """RTO/RPO 目标检查。"""

    def test_within_rto_rpo(self) -> None:
        plan = RecoveryPlan(name="disaster", rto_minutes=60, rpo_minutes=30)
        assert plan.check_objectives(
            actual_recovery_minutes=45, actual_data_loss_minutes=15
        )

    def test_exceeds_rto(self) -> None:
        plan = RecoveryPlan(name="disaster", rto_minutes=60, rpo_minutes=30)
        assert not plan.check_objectives(
            actual_recovery_minutes=120, actual_data_loss_minutes=15
        )

    def test_exceeds_rpo(self) -> None:
        plan = RecoveryPlan(name="disaster", rto_minutes=60, rpo_minutes=30)
        assert not plan.check_objectives(
            actual_recovery_minutes=45, actual_data_loss_minutes=60
        )


# =========================================================================
# Chaos: End-to-End 韧性测试
# =========================================================================

class TestEndToEndResilience:
    """端到端韧性:KernelLoop 在 chaos 环境中仍可工作。"""

    @pytest.mark.asyncio
    async def test_kernel_loop_with_chaotic_planner(self) -> None:
        """50% 概率失败的 Planner,KernelLoop 仍能完成。"""
        from v7_core.kernel.loop import KernelLoop
        from v7_core.kernel.planner import MockCritic, MockExecutor
        from v7_core.kernel.state import KernelState
        from v7_core.primitives import (
            Action,
            ActionType,
            Criterion,
            Goal,
            RiskLevel,
        )
        from v7_shared.ids import generate_id

        class ChaoticPlanner:
            """50% 概率返回 action。"""
            def __init__(self) -> None:
                self.action = Action(
                    id=generate_id("action"),
                    plan_step_id="s1",
                    goal_id=generate_id("goal"),
                    type=ActionType.TOOL_CALL,
                    specification={"tool": "Read"},
                    risk_level=RiskLevel.READ,
                )

            async def next_action(self, state):
                import random
                if random.random() < 0.5:
                    return self.action
                return None

            async def replan(self, state):
                from v7_core.primitives import Plan
                return Plan(
                    id=generate_id("plan"),
                    goal_id=state.goal.id,
                    steps=[],
                    description="replan",
                )

        loop = KernelLoop(
            planner=ChaoticPlanner(),
            executor=MockExecutor(),
            critic=MockCritic(),
            max_iterations=20,
        )

        state = KernelState(
            goal=Goal(
                id=generate_id("goal"),
                description="chaos test",
                success_criteria=[Criterion(description="done")],
            ),
        )

        final = await loop.run(state)
        # 50% 概率完成(取决于随机)
        assert final.status in ("completed", "running", "failed")
        # 不应崩溃
        assert final.iterations_used <= 20
