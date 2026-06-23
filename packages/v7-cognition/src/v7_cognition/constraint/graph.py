"""v7 Constraint Graph(节点 + 4 种边关系)。"""

from __future__ import annotations

from enum import Enum

from v7_core.primitives import Constraint
from v7_shared.ids import ConstraintId


class EdgeRelation(str, Enum):
    """约束图 4 种边关系。"""

    DEPENDS_ON = "depends_on"
    IMPLIES = "implies"
    CONFLICTS_WITH = "conflicts_with"
    REFINES = "refines"
    SUPERSEDES = "supersedes"


class ConstraintGraph:
    """v7 约束图(I-8 + I-12)。

    节点:Constraint
    边:4 种关系(depends_on / implies / conflicts_with / refines)
    """

    def __init__(self) -> None:
        self._nodes: dict[ConstraintId, Constraint] = {}
        self._edges: dict[EdgeRelation, dict[ConstraintId, set[ConstraintId]]] = {
            rel: {} for rel in EdgeRelation
        }

    async def add_node(self, constraint: Constraint) -> None:
        """添加节点。"""
        self._nodes[constraint.id] = constraint

    async def add_edge(
        self,
        source_id: ConstraintId,
        target_id: ConstraintId,
        relation: EdgeRelation | str,
    ) -> None:
        """添加边。"""
        if isinstance(relation, str):
            relation = EdgeRelation(relation)
        self._edges[relation].setdefault(source_id, set()).add(target_id)

    async def get_node(self, constraint_id: ConstraintId) -> Constraint | None:
        return self._nodes.get(constraint_id)

    async def get_neighbors(
        self,
        constraint_id: ConstraintId,
        relation: EdgeRelation | None = None,
    ) -> list[ConstraintId]:
        """获取邻居(可按关系过滤)。"""
        if relation is not None:
            return list(self._edges[relation].get(constraint_id, set()))
        # 全部关系
        result: set[ConstraintId] = set()
        for edges in self._edges.values():
            result.update(edges.get(constraint_id, set()))
        return list(result)

    async def depends_on(self, constraint_id: ConstraintId) -> list[ConstraintId]:
        """获取依赖的目标(传入参数:该 constraint 依赖什么)。"""
        return list(self._edges[EdgeRelation.DEPENDS_ON].get(constraint_id, set()))

    async def depended_by(self, constraint_id: ConstraintId) -> list[ConstraintId]:
        """反向依赖(谁依赖此 constraint)。"""
        result: set[ConstraintId] = set()
        for source_id, targets in self._edges[EdgeRelation.DEPENDS_ON].items():
            if constraint_id in targets:
                result.add(source_id)
        return list(result)

    async def conflicts_with(self, constraint_id: ConstraintId) -> list[ConstraintId]:
        """获取与该 constraint 矛盾的所有 constraint。"""
        result: set[ConstraintId] = set()
        # 双向
        result.update(self._edges[EdgeRelation.CONFLICTS_WITH].get(constraint_id, set()))
        for source_id, targets in self._edges[EdgeRelation.CONFLICTS_WITH].items():
            if constraint_id in targets:
                result.add(source_id)
        return list(result)

    async def detect_cycle(self) -> list[list[ConstraintId]]:
        """检测依赖环(简化 DFS)。"""
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[ConstraintId, int] = {}
        cycles: list[list[ConstraintId]] = []

        def dfs(node: ConstraintId, path: list[ConstraintId]) -> None:
            color[node] = GRAY
            path.append(node)
            for neighbor in self._edges[EdgeRelation.DEPENDS_ON].get(node, set()):
                if color.get(neighbor) == GRAY:
                    cycles.append(path[path.index(neighbor):] + [neighbor])
                elif color.get(neighbor, WHITE) == WHITE:
                    dfs(neighbor, path)
            path.pop()
            color[node] = BLACK

        for n in self._nodes:
            if color.get(n, WHITE) == WHITE:
                dfs(n, [])
        return cycles

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return sum(len(s) for edges in self._edges.values() for s in edges.values())


__all__ = ["ConstraintGraph", "EdgeRelation"]