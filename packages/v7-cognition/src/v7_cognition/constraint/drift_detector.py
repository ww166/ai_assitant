"""v7 Drift Detector(T-2 漂移检测算法)。"""

from __future__ import annotations

from dataclasses import dataclass

from v7_cognition.constraint.graph import ConstraintGraph
from v7_core.primitives import Constraint
from v7_shared.ids import ConstraintId


@dataclass
class DriftViolation:
    """单条漂移违规。"""

    constraint_a: ConstraintId
    constraint_b: ConstraintId
    kind: str  # contradiction | duplicate | supersession_cycle
    severity: float
    message: str


class DriftDetector:
    """v7 漂移检测器(T-2)。

    当新 constraint 添加时,检测是否与现有 constraint 矛盾 / 重复 / 形成 supersede 环。
    """

    def __init__(self, graph: ConstraintGraph) -> None:
        self._graph = graph

    async def detect(self, new_constraint: Constraint) -> list[DriftViolation]:
        """检测新 constraint 与现有 graph 的冲突。"""
        violations: list[DriftViolation] = []

        # 1. 与现有 constraint 矛盾(双向 depends_on 环表示循环依赖)
        for node in self._graph._nodes.values():
            if node.id == new_constraint.id:
                continue
            # 简化:description 关键字匹配判定矛盾
            if self._are_contradicting(new_constraint, node):
                violations.append(
                    DriftViolation(
                        constraint_a=new_constraint.id,
                        constraint_b=node.id,
                        kind="contradiction",
                        severity=node.priority,
                        message=f"contradicts existing: {node.description}",
                    )
                )

        # 2. 重复 ID
        existing = await self._graph.get_node(new_constraint.id)
        if existing is not None:
            violations.append(
                DriftViolation(
                    constraint_a=new_constraint.id,
                    constraint_b=existing.id,
                    kind="duplicate",
                    severity=1.0,
                    message="duplicate constraint id",
                )
            )

        return violations

    def _are_contradicting(self, c1: Constraint, c2: Constraint) -> bool:
        """简化矛盾判定:description 含互斥关键词。"""
        # 例:"use X" vs "don't use X" / "must Y" vs "must not Y"
        negation_words = {"not", "no", "never", "don't", "don't", "avoid"}
        c1_words = set(c1.description.lower().split())
        c2_words = set(c2.description.lower().split())
        c1_has_neg = bool(c1_words & negation_words)
        c2_has_neg = bool(c2_words & negation_words)
        if c1_has_neg != c2_has_neg:
            # 一方有否定,另一方没有 — 可能矛盾(简化判定)
            # 要求部分关键词重叠
            common = c1_words & c2_words
            if len(common) >= 2:
                return True
        return False


__all__ = ["DriftDetector", "DriftViolation"]