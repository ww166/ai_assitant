"""v7 Supervisor(Monitor-Actor 模式 + 5 类 Check)。

哲学 11:监督者不可缺。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_core.kernel.state import KernelState


class ViolationAction(str, Enum):
    """Supervisor 检测到违规时的响应。"""

    CONTINUE = "continue"
    PAUSE = "pause"
    REPLAN = "replan"
    ROLLBACK = "rollback"
    ABORT = "abort"


class Violation(BaseModel):
    """Supervisor 违规记录。"""

    model_config = ConfigDict(extra="forbid")

    kind: str  # invariant | cost | progress | quality | safety
    severity: str  # info | warning | error | critical
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    action: ViolationAction = ViolationAction.CONTINUE


class Check(ABC):
    """单类 Check 抽象。"""

    kind: str = ""

    @abstractmethod
    async def check(self, state: KernelState) -> Violation | None:
        """执行检查,返回 Violation 或 None。"""
        ...


class InvariantCheck(Check):
    """I-1 ~ I-12 不变量检查。"""
    kind = "invariant"

    async def check(self, state: KernelState) -> Violation | None:
        if state.iterations_used > 0 and state.last_checkpoint_id is None:
            return Violation(
                kind="invariant",
                severity="critical",
                message="no checkpoint after iteration",
                action=ViolationAction.ROLLBACK,
            )
        return None


class CostCheck(Check):
    """成本预算检查。"""
    kind = "cost"

    def __init__(self, max_cost_usd: float = 100.0) -> None:
        self.max_cost_usd = max_cost_usd

    async def check(self, state: KernelState) -> Violation | None:
        if state.cost_so_far_usd >= self.max_cost_usd:
            return Violation(
                kind="cost",
                severity="critical",
                message=f"cost {state.cost_so_far_usd} >= {self.max_cost_usd}",
                action=ViolationAction.ABORT,
            )
        if state.cost_so_far_usd >= 0.8 * self.max_cost_usd:
            return Violation(
                kind="cost",
                severity="warning",
                message=f"cost {state.cost_so_far_usd} approaching limit",
                action=ViolationAction.PAUSE,
            )
        return None


class ProgressCheck(Check):
    """进度检查(I-9 liveness)。"""
    kind = "progress"

    async def check(self, state: KernelState) -> Violation | None:
        if state.iterations_used > 100 and state.goal.status == "pending":
            return Violation(
                kind="progress",
                severity="warning",
                message="goal still pending after 100 iterations",
                action=ViolationAction.REPLAN,
            )
        return None


class QualityCheck(Check):
    """质量检查(简化版)。"""
    kind = "quality"

    async def check(self, state: KernelState) -> Violation | None:
        # 简化:若有 observation 但 confidence < 0.3 视为质量低
        if state.observations:
            last = state.observations[-1]
            if last.confidence < 0.3:
                return Violation(
                    kind="quality",
                    severity="warning",
                    message=f"low confidence observation: {last.confidence}",
                    action=ViolationAction.REPLAN,
                )
        return None


class SafetyCheck(Check):
    """安全检查(简化版)。"""
    kind = "safety"

    async def check(self, state: KernelState) -> Violation | None:
        # 简化:检测 safety constraint 违反
        for c in state.active_constraints:
            if c.type == "safety" and c.state == "violated":
                return Violation(
                    kind="safety",
                    severity="critical",
                    message=f"safety constraint violated: {c.description}",
                    action=ViolationAction.ABORT,
                )
        return None


class Supervisor:
    """v7 Supervisor(组合多个 Check)。

    用法:
        sup = Supervisor(checks=[InvariantCheck(), CostCheck(50.0)])
        violation = await sup.monitor(state)
        if violation:
            handle(violation)
    """

    def __init__(self, checks: list[Check] | None = None) -> None:
        self._checks: list[Check] = checks or [
            InvariantCheck(),
            CostCheck(),
            ProgressCheck(),
            QualityCheck(),
            SafetyCheck(),
        ]

    def add_check(self, check: Check) -> None:
        """添加 Check。"""
        self._checks.append(check)

    async def monitor(self, state: KernelState) -> Violation | None:
        """执行所有 Check,返回最严重的违规。"""
        priority = {"info": 0, "warning": 1, "error": 2, "critical": 3}
        worst: Violation | None = None
        for check in self._checks:
            v = await check.check(state)
            if v is None:
                continue
            if worst is None or priority.get(v.severity, 0) > priority.get(worst.severity, 0):
                worst = v
        return worst


__all__ = [
    "Check",
    "Violation",
    "ViolationAction",
    "InvariantCheck",
    "CostCheck",
    "ProgressCheck",
    "QualityCheck",
    "SafetyCheck",
    "Supervisor",
]