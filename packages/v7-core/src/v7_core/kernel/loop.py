"""v7 KernelLoop — 微内核主循环(目标 ≤ 250 行)。

主循环 = 单次 plan → act → observe → supervise → reflect 周期。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from v7_core.kernel.checkpoint import CheckpointStore
from v7_core.kernel.planner import (
    Critic,
    Executor,
    Planner,
    PolicyEngine,
    SimplePolicyEngine,
)
from v7_core.kernel.state import KernelState
from v7_core.primitives import (
    Belief,
    Observation,
)
from v7_core.runtime.supervisor import Supervisor
from v7_shared.errors import V7Error


class KernelLoop:
    """v7 微内核主循环。

    11 个 Phase(简化):
    1. Supervisor 监控
    2. Invariant 检查(I-3 replayable)
    3. Critic 评估
    4. Planner 决策
    5. Policy 检查
    6. 执行
    7. Belief 更新(Bayesian)
    8. Constraint 传播(I-12)
    9. Checkpoint(I-3)
    10. Iteration bookkeeping
    11. 完成判断
    """

    def __init__(
        self,
        planner: Planner,
        executor: Executor,
        critic: Critic,
        *,
        policy_engine: PolicyEngine | None = None,
        supervisor: Supervisor | None = None,
        checkpoint_store: CheckpointStore | None = None,
        max_iterations: int = 50,
    ) -> None:
        self._planner = planner
        self._executor = executor
        self._critic = critic
        self._policy = policy_engine or SimplePolicyEngine()
        self._supervisor = supervisor or Supervisor()
        self._checkpoints = checkpoint_store
        self._max_iterations = max_iterations

    async def run(self, state: KernelState) -> KernelState:
        """主循环:执行 Goal 直到完成 / 失败 / 预算耗尽。"""
        if state.goal.status == "pending":
            state.goal.status = "active"  # type: ignore[assignment]
            state.goal.started_at = datetime.utcnow()

        while state.status == "running" and state.iterations_used < self._max_iterations:
            state.updated_at = datetime.utcnow()

            # Phase 1: Supervisor 监控
            violation = await self._supervisor.monitor(state)
            if violation:
                state.supervisor_observations.append(violation.model_dump())
                if violation.action.value == "abort":
                    state.status = "failed"
                    break
                if violation.action.value == "rollback":
                    state.iterations_used = 0  # 简化回滚
                    continue

            # Phase 2: Invariant 检查(I-3)
            if state.iterations_used > 0 and state.last_checkpoint_id is None:
                state.status = "failed"
                state.error = V7Error("I-3 violated: no checkpoint")
                break

            # Phase 3: Critic 评估
            await self._critic.evaluate(state)

            # Phase 4: Planner 决策
            action = await self._planner.next_action(state)
            if action is None:
                # 尝试 replan
                new_plan = await self._planner.replan(state)
                if new_plan is None or not new_plan.steps:
                    state.status = "completed"
                    break
                state.plan_id = new_plan.id
                continue

            # Phase 5: Policy 检查
            if not await self._policy.allow(action, state):
                await self._policy.escalate(action, state)
                continue

            # Phase 6: 执行
            observation = await self._executor.execute(action)
            state.observations.append(observation)
            state.completed_actions.append(action)
            state.cost_so_far_usd += action.cost_usd or 0.0

            # Phase 7: Belief 更新(Bayesian 简化)
            if state.beliefs:
                state.beliefs = await self._update_beliefs(state.beliefs, observation)

            # Phase 8: Constraint 传播(I-12)
            if observation.affected_constraints:
                state.active_constraints = await self._propagate_constraints(
                    state.active_constraints, observation
                )

            # Phase 9: Checkpoint(I-3)
            if self._checkpoints is not None:
                state.last_checkpoint_id = await self._checkpoints.save(state)

            # Phase 10: Iteration bookkeeping
            state.iterations_used += 1

            # Phase 11: Goal 完成判断
            if self._goal_achieved(state):
                state.goal.status = "achieved"  # type: ignore[assignment]
                state.goal.completed_at = datetime.utcnow()
                state.status = "completed"
                break

        # 完成
        if state.iterations_used >= self._max_iterations and state.status == "running":
            state.status = "failed"
            state.error = V7Error(f"max iterations {self._max_iterations} exceeded")

        if state.goal.completed_at is None and state.status == "completed":
            state.goal.completed_at = datetime.utcnow()

        return state

    def _goal_achieved(self, state: KernelState) -> bool:
        """判断 Goal 是否达成(基于成功标准)。"""
        # 简化:completed_actions 数量 >= 1 即视为达成(单步 goal)
        return len(state.completed_actions) >= 1

    async def _update_beliefs(
        self,
        beliefs: list[Belief],
        observation: Observation,
    ) -> list[Belief]:
        """Bayesian 更新(简化版)。"""
        updated = []
        for b in beliefs:
            # 简化:positive observation 增加 confidence
            if observation.confidence > 0.5 and b.claim in observation.interpretation:
                new_conf = min(1.0, b.confidence + 0.1)
                b.confidence = new_conf
                b.evidence_refs.append(observation.id)
            updated.append(b)
        return updated

    async def _propagate_constraints(
        self,
        constraints: list[Any],
        observation: Observation,
    ) -> list[Any]:
        """I-12 constraint 传播(简化版)。"""
        # 简化:触发 affected_constraints 重评,这里仅记录事件
        return constraints


__all__ = ["KernelLoop"]