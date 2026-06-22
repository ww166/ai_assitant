"""v7 Graph Store Adapter 接口 + NetworkX 实现。"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class GraphStore(Protocol):
    """v7 图存储接口(用于 Knowledge Graph / Constraint Graph)。"""

    async def add_node(self, node_id: str, properties: dict[str, Any] | None = None) -> None:
        ...

    async def add_edge(
        self,
        source: str,
        target: str,
        relation: str,
        properties: dict[str, Any] | None = None,
    ) -> None:
        ...

    async def get_node(self, node_id: str) -> dict[str, Any] | None:
        ...

    async def get_neighbors(self, node_id: str, relation: str | None = None) -> list[str]:
        ...

    async def find_path(self, source: str, target: str) -> list[str] | None:
        ...

    async def detect_cycles(self) -> list[list[str]]:
        ...

    async def delete_node(self, node_id: str) -> bool:
        ...

    async def delete_edge(self, source: str, target: str, relation: str) -> bool:
        ...

    async def count_nodes(self) -> int:
        ...

    async def count_edges(self) -> int:
        ...


class NetworkXGraphStore(GraphStore):
    """NetworkX 图存储(适合开发/测试,生产用 Neo4j)。"""

    def __init__(self) -> None:
        import networkx as nx

        self._graph: nx.MultiDiGraph = nx.MultiDiGraph()

    async def add_node(self, node_id: str, properties: dict[str, Any] | None = None) -> None:
        self._graph.add_node(node_id, **(properties or {}))

    async def add_edge(
        self,
        source: str,
        target: str,
        relation: str,
        properties: dict[str, Any] | None = None,
    ) -> None:
        self._graph.add_edge(source, target, key=relation, **(properties or {}))

    async def get_node(self, node_id: str) -> dict[str, Any] | None:
        if node_id not in self._graph:
            return None
        return dict(self._graph.nodes[node_id])

    async def get_neighbors(self, node_id: str, relation: str | None = None) -> list[str]:
        if node_id not in self._graph:
            return []
        if relation is None:
            return list(self._graph.successors(node_id))
        return [
            tgt
            for _, tgt, key in self._graph.out_edges(node_id, keys=True)
            if key == relation
        ]

    async def find_path(self, source: str, target: str) -> list[str] | None:
        import networkx as nx

        try:
            return list(nx.shortest_path(self._graph, source, target))
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    async def detect_cycles(self) -> list[list[str]]:
        import networkx as nx

        return [list(cycle) for cycle in nx.simple_cycles(self._graph)]

    async def delete_node(self, node_id: str) -> bool:
        if node_id in self._graph:
            self._graph.remove_node(node_id)
            return True
        return False

    async def delete_edge(self, source: str, target: str, relation: str) -> bool:
        if self._graph.has_edge(source, target, key=relation):
            self._graph.remove_edge(source, target, key=relation)
            return True
        return False

    async def count_nodes(self) -> int:
        return self._graph.number_of_nodes()

    async def count_edges(self) -> int:
        return self._graph.number_of_edges()


__all__ = [
    "GraphStore",
    "NetworkXGraphStore",
]