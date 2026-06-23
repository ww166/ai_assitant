"""v7 Planner / Executor / Critic / Policy 接口。"""

from __future__ import annotations

from abc import ABC, abstractmethod

from v7_core.kernel.state import KernelState
from v7_core.primitives import (
    Action,
    Observation,
    Plan,
    RiskLevel,
    Value,
)
from v7_shared.ids import generate_id


class Planner(ABC):
    """Planner 接口(根据 state 决策下一个 Action 或 replan)。"""

    @abstractmethod
    async def next_action(
        self,
        state: KernelState,
    ) -> Action | None:
        """决策下一个 Action(None 表示需要 replan)。"""
        ...

    @abstractmethod
    async def replan(
        self,
        state: KernelState,
    ) -> Plan | None:
        """重新规划。"""
        ...


class Executor(ABC):
    """Executor 接口(执行 Action → Observation)。"""

    @abstractmethod
    async def execute(self, action: Action) -> Observation:
        ...


class Critic(ABC):
    """Critic 接口(评估当前 state → Value,advisory)。"""

    @abstractmethod
    async def evaluate(self, state: KernelState) -> Value:
        ...


class PolicyEngine(ABC):
    """PolicyEngine 接口(决定 action 是否可执行)。"""

    @abstractmethod
    async def allow(self, action: Action, state: KernelState) -> bool:
        ...

    @abstractmethod
    async def escalate(self, action: Action, state: KernelState) -> None:
        """升级到人类审批。"""
        ...


class SimplePolicyEngine(PolicyEngine):
    """基于 RiskLevel 的策略引擎。

    - READ: 允许
    - LOCAL_WRITE: 允许
    - REMOTE_WRITE: 警告但不阻止
    - IRREVERSIBLE: 需要 escalate
    """

    async def allow(self, action: Action, state: KernelState) -> bool:
        """只阻止 irreversible 风险(且有反向操作 hook)。"""
        if action.risk_level != RiskLevel.IRREVERSIBLE:
            return True
        return bool(action.specification.get("approved"))

    async def escalate(self, action: Action, state: KernelState) -> None:
        """简化:记录到 supervisor_observations。"""
        state.supervisor_observations.append(
            {
                "kind": "policy_escalation",
                "action_id": action.id,
                "risk_level": action.risk_level.value,
                "timestamp": state.updated_at.isoformat(),
            }
        )


# ---------------------------------------------------------------------------
# Mock 实现(测试用)
# ---------------------------------------------------------------------------


class MockPlanner(Planner):
    """Mock Planner — 返回固定的 Action 序列。

    测试场景:每个 plan_step 触发一次 action,然后完成。
    """

    def __init__(self, actions: list[Action] | None = None) -> None:
        self._actions: list[Action] = list(actions or [])
        self._call_count = 0

    async def next_action(self, state: KernelState) -> Action | None:
        """返回下一个 Action 或 None(耗尽)。"""
        if self._call_count < len(self._actions):
            action = self._actions[self._call_count]
            self._call_count += 1
            return action
        return None

    async def replan(self, state: KernelState) -> Plan | None:
        """简单 replan:返回空 Plan。"""
        return Plan(
            id=generate_id("plan"),
            goal_id=state.goal.id,
            steps=[],
            description="mock replan",
        )


class MockExecutor(Executor):
    """Mock Executor — 总是成功,返回简单的 Observation。"""

    async def execute(self, action: Action) -> Observation:
        """执行并返回 Observation。"""
        return Observation(
            id=generate_id("obs"),
            action_id=action.id,
            plan_step_id=action.plan_step_id,
            raw=f"mock result for {action.id}",
            interpretation=f"action {action.id} executed successfully",
            confidence=1.0,
        )


class MockCritic(Critic):
    """Mock Critic — 总是返回 CONTINUE + 0.5 分。"""

    async def evaluate(self, state: KernelState) -> Value:
        return Value(
            id=generate_id("value"),
            metric="mock",
            score=0.5,
            confidence=0.8,
        )


__all__ = [
    "Planner",
    "Executor",
    "Critic",
    "PolicyEngine",
    "SimplePolicyEngine",
    "MockPlanner",
    "MockExecutor",
    "MockCritic",
]