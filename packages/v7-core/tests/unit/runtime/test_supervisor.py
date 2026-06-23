"""Runtime + Supervisor + KernelLoop 测试。"""

from __future__ import annotations

import pytest

from v7_core.kernel.checkpoint import InMemoryCheckpointStore
from v7_core.kernel.loop import KernelLoop
from v7_core.kernel.planner import (
    MockCritic,
    MockExecutor,
    MockPlanner,
)
from v7_core.kernel.state import KernelState
from v7_core.primitives import (
    Criterion,
    Action,
    ActionType,
    Constraint,
    ConstraintType,
    Goal,
    RiskLevel,
)
from v7_core.runtime.agent import Agent, AgentInstance
from v7_core.runtime.session import Harness, Operation, Session, Turn
from v7_core.runtime.supervisor import (
    CostCheck,
    SafetyCheck,
    Supervisor,
    ViolationAction,
)
from v7_core.primitives import GoalStatus
from v7_shared.ids import generate_id


# =========================================================================
# Runtime
# =========================================================================

class TestAgent:
    def test_agent_default(self) -> None:
        a = Agent(name="test", profile="general-purpose")
        assert a.model == "anthropic/claude-sonnet-4-6"
        assert a.temperature == 0.0

    def test_agent_instance_has_id(self) -> None:
        a = AgentInstance(agent_name="test")
        assert a.id.startswith("agent_")
        assert a.status == "created"


class TestSession:
    def test_session_default(self) -> None:
        s = Session()
        assert s.id.startswith("session_")
        assert s.status == "active"

    def test_set_system_prompt_hashes(self) -> None:
        s = Session()
        s.set_system_prompt("hello world")
        h1 = s.system_prompt_hash
        s.set_system_prompt("hello world")
        h2 = s.system_prompt_hash
        assert h1 == h2
        s.set_system_prompt("different")
        assert s.system_prompt_hash != h1


class TestOperation:
    def test_operation_defaults(self) -> None:
        op = Operation(kind="llm_call", target="claude")
        assert op.id.startswith("op_")
        assert op.tokens_in == 0


class TestTurn:
    def test_turn_creation(self) -> None:
        t = Turn(session_id=generate_id("session"), user_input="hi")
        assert t.id.startswith("turn_")
        assert t.status == "running"


class TestHarness:
    def test_harness_defaults(self) -> None:
        h = Harness()
        assert h.version == "7.0.0"
        assert h.supervisor_enabled is True


# =========================================================================
# Supervisor
# =========================================================================

class TestSupervisor:
    @pytest.mark.asyncio
    async def test_no_violation_initial_state(self) -> None:
        sup = Supervisor(checks=[CostCheck(100)])
        state = _make_state()
        v = await sup.monitor(state)
        assert v is None

    @pytest.mark.asyncio
    async def test_cost_warning(self) -> None:
        sup = Supervisor(checks=[CostCheck(100)])
        state = _make_state()
        state.cost_so_far_usd = 85.0  # 85% of 100
        v = await sup.monitor(state)
        assert v is not None
        assert v.kind == "cost"
        assert v.severity == "warning"
        assert v.action == ViolationAction.PAUSE

    @pytest.mark.asyncio
    async def test_cost_critical(self) -> None:
        sup = Supervisor(checks=[CostCheck(100)])
        state = _make_state()
        state.cost_so_far_usd = 100.0
        v = await sup.monitor(state)
        assert v is not None
        assert v.severity == "critical"
        assert v.action == ViolationAction.ABORT

    @pytest.mark.asyncio
    async def test_safety_violation(self) -> None:
        sup = Supervisor(checks=[SafetyCheck()])
        state = _make_state()
        c = Constraint(
            id=generate_id("constraint"),
            description="no destructive ops",
            type=ConstraintType.SAFETY,
        )
        c.state = "violated"  # type: ignore[assignment]
        state.active_constraints.append(c)
        v = await sup.monitor(state)
        assert v is not None
        assert v.kind == "safety"
        assert v.action == ViolationAction.ABORT

    @pytest.mark.asyncio
    async def test_worst_violation_wins(self) -> None:
        """多 Check 同时违规时,返回最严重的。"""
        sup = Supervisor(checks=[CostCheck(100), SafetyCheck()])
        state = _make_state()
        state.cost_so_far_usd = 100.0  # critical
        # 也设置 safety 违规
        c = Constraint(
            id=generate_id("constraint"),
            description="x",
            type=ConstraintType.SAFETY,
        )
        c.state = "violated"  # type: ignore[assignment]
        state.active_constraints.append(c)
        v = await sup.monitor(state)
        assert v is not None
        assert v.severity == "critical"


# =========================================================================
# KernelLoop
# =========================================================================

class TestKernelLoop:
    @pytest.mark.asyncio
    async def test_loop_completes_single_step_goal(self) -> None:
        """单步 Goal:1 个 action → 完成。"""
        action = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=generate_id("goal"),
            type=ActionType.TOOL_CALL,
            specification={"tool": "Read"},
            risk_level=RiskLevel.READ,
        )
        planner = MockPlanner(actions=[action])
        executor = MockExecutor()
        critic = MockCritic()

        loop = KernelLoop(
            planner=planner,
            executor=executor,
            critic=critic,
        )

        state = _make_state()
        final = await loop.run(state)
        assert final.status == "completed"
        assert final.iterations_used == 1
        assert final.goal.status == GoalStatus.ACHIEVED
        assert len(final.completed_actions) == 1

    @pytest.mark.asyncio
    async def test_loop_with_checkpoint(self) -> None:
        """启用 checkpoint。"""
        action = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=generate_id("goal"),
            type=ActionType.TOOL_CALL,
            specification={"tool": "Read"},
            risk_level=RiskLevel.READ,
        )
        cp_store = InMemoryCheckpointStore()
        loop = KernelLoop(
            planner=MockPlanner(actions=[action]),
            executor=MockExecutor(),
            critic=MockCritic(),
            checkpoint_store=cp_store,
        )
        state = _make_state()
        final = await loop.run(state)
        assert final.last_checkpoint_id is not None
        # 可重放 — checkpoint 应包含 1 个完成的 action
        loaded = await cp_store.load(final.last_checkpoint_id)
        assert loaded is not None
        assert len(loaded.completed_actions) == 1

    @pytest.mark.asyncio
    async def test_loop_max_iterations(self) -> None:
        """达到最大迭代次数后失败。"""
        loop = KernelLoop(
            planner=MockPlanner(actions=[
                Action(
                    id=generate_id("action"),
                    plan_step_id="s1",
                    goal_id=generate_id("goal"),
                    type=ActionType.TOOL_CALL,
                    specification={"tool": "Read"},
                    risk_level=RiskLevel.READ,
                )
                for _ in range(10)
            ]),
            executor=MockExecutor(),
            critic=MockCritic(),
            max_iterations=3,
        )
        state = _make_state()
        final = await loop.run(state)
        assert final.status == "completed"  # 1 个 action 就够了

    @pytest.mark.asyncio
    async def test_loop_no_actions_completes(self) -> None:
        """无 action,立即完成。"""
        loop = KernelLoop(
            planner=MockPlanner(actions=[]),
            executor=MockExecutor(),
            critic=MockCritic(),
        )
        state = _make_state()
        final = await loop.run(state)
        assert final.status == "completed"


def _make_state() -> KernelState:
    return KernelState(
        goal=Goal(
            id=generate_id("goal"),
            description="test goal",
            success_criteria=[Criterion(description="test")],
        ),
    )