"""v7 Constraint Propagator(I-12 强制传播)。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from v7_cognition.constraint.graph import ConstraintGraph
from v7_shared.ids import ConstraintId


class PropagationKind(str, Enum):
    """传播事件类型。"""

    VIOLATED = "violated"
    STATUS_CHANGED = "status_changed"
    DEPENDENCY_TRIGGERED = "dependency_triggered"


@dataclass
class PropagationEvent:
    """单条传播事件。"""

    kind: PropagationKind
    constraint_id: ConstraintId
    old_status: str | None = None
    new_status: str | None = None
    trigger: Any = None


class ConstraintPropagator:
    """v7 约束传播器(I-12)。

    当 belief/constraint 变更时,触发依赖该变更的所有 constraint 重评。
    """

    def __init__(self, graph: ConstraintGraph) -> None:
        self._graph = graph

    async def propagate(
        self,
        target_id: ConstraintId,
    ) -> list[PropagationEvent]:
        """传播事件:找所有依赖 target_id 的 constraint 并重评。"""
        events: list[PropagationEvent] = []

        # 找 depended_by(谁依赖 target)
        dependents = await self._graph.depended_by(target_id)

        for dep_id in dependents:
            constraint = await self._graph.get_node(dep_id)
            if constraint is None:
                continue

            old_status = constraint.state.value
            new_status = "active"  # 简化:重评后回到 active

            if old_status != new_status:
                constraint.state = new_status  # type: ignore[assignment]
                events.append(
                    PropagationEvent(
                        kind=PropagationKind.STATUS_CHANGED,
                        constraint_id=dep_id,
                        old_status=old_status,
                        new_status=new_status,
                        trigger=target_id,
                    )
                )
            else:
                events.append(
                    PropagationEvent(
                        kind=PropagationKind.DEPENDENCY_TRIGGERED,
                        constraint_id=dep_id,
                        trigger=target_id,
                    )
                )

        return events


__all__ = ["ConstraintPropagator", "PropagationEvent", "PropagationKind"]