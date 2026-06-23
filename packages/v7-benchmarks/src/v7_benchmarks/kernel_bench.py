"""v7 Benchmarks — Kernel / Memory / Multi-Agent。"""

from __future__ import annotations

import time

import pytest


def test_kernel_loop_throughput(benchmark) -> None:
    """KernelLoop 主循环吞吐。"""
    from v7_core.kernel.loop import KernelLoop
    from v7_core.kernel.planner import MockCritic, MockExecutor, MockPlanner
    from v7_core.kernel.state import KernelState
    from v7_core.primitives import Action, ActionType, Goal, RiskLevel
    from v7_shared.ids import generate_id

    async def run():
        goal_id = generate_id("goal")
        action = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=goal_id,
            type=ActionType.TOOL_CALL,
            specification={"tool": "Read"},
            risk_level=RiskLevel.READ,
        )
        loop = KernelLoop(
            planner=MockPlanner(actions=[action]),
            executor=MockExecutor(),
            critic=MockCritic(),
        )
        state = KernelState(
            goal=Goal(
                id=goal_id,
                description="bench",
                success_criteria=[],
            ),
        )
        return await loop.run(state)

    # 同步包装(benchmark 需要 sync)
    import asyncio

    result = benchmark(lambda: asyncio.run(run()))
    assert result.status == "completed"


def test_constraint_graph_lookup(benchmark) -> None:
    """ConstraintGraph 邻居查询性能。"""
    from v7_cognition.constraint import ConstraintGraph, EdgeRelation
    from v7_core.primitives import Constraint
    from v7_shared.ids import generate_id

    g = ConstraintGraph()
    import asyncio

    async def setup():
        for i in range(100):
            c = Constraint(id=generate_id("constraint"), description=f"c{i}")
            await g.add_node(c)
        nodes = list(g._nodes.keys())  # type: ignore[attr-defined]
        for i in range(100):
            await g.add_edge(nodes[i], nodes[(i + 1) % 100], EdgeRelation.DEPENDS_ON)

    asyncio.run(setup())

    def lookup():
        return asyncio.run(g.depends_on(list(g._nodes.keys())[0]))  # type: ignore[attr-defined]

    result = benchmark(lookup)
    assert len(result) == 1