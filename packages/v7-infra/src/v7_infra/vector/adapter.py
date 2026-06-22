"""v7 Vector Store Adapter 接口 + InMemory 实现。"""

from __future__ import annotations

import asyncio
import math
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class VectorStore(Protocol):
    """v7 向量存储接口。"""

    async def add(self, id: str, embedding: list[float], metadata: dict[str, Any] | None = None) -> None:
        ...

    async def search(
        self,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
    ) -> list["VectorHit"]:
        ...

    async def delete(self, id: str) -> bool:
        ...

    async def update(
        self,
        id: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        ...

    async def count(self) -> int:
        ...


class VectorHit:
    """向量检索结果。"""

    def __init__(self, id: str, score: float, metadata: dict[str, Any]) -> None:
        self.id = id
        self.score = score
        self.metadata = metadata

    def __repr__(self) -> str:
        return f"VectorHit(id={self.id!r}, score={self.score:.4f})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, VectorHit):
            return NotImplemented
        return self.id == other.id and math.isclose(self.score, other.score)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """计算余弦相似度。"""
    if len(a) != len(b):
        raise ValueError(f"dimension mismatch: {len(a)} vs {len(b)}")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryVectorStore(VectorStore):
    """进程内向量存储(线性扫描,适合 < 10k 向量)。"""

    def __init__(self) -> None:
        self._vectors: dict[str, list[float]] = {}
        self._metadata: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def add(self, id: str, embedding: list[float], metadata: dict[str, Any] | None = None) -> None:
        async with self._lock:
            self._vectors[id] = list(embedding)
            self._metadata[id] = metadata or {}

    async def search(
        self,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
    ) -> list[VectorHit]:
        async with self._lock:
            items = list(self._vectors.items())

        # 应用 filter
        if filter:
            items = [
                (vid, vec)
                for vid, vec in items
                if all(self._metadata.get(vid, {}).get(k) == v for k, v in filter.items())
            ]

        scored = [
            (vid, _cosine_similarity(query_embedding, vec))
            for vid, vec in items
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return [
            VectorHit(id=vid, score=score, metadata=self._metadata.get(vid, {}))
            for vid, score in scored[:k]
        ]

    async def delete(self, id: str) -> bool:
        async with self._lock:
            if id in self._vectors:
                del self._vectors[id]
                self._metadata.pop(id, None)
                return True
            return False

    async def update(
        self,
        id: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        async with self._lock:
            if id not in self._vectors:
                return False
            self._vectors[id] = list(embedding)
            if metadata is not None:
                self._metadata[id] = metadata
            return True

    async def count(self) -> int:
        async with self._lock:
            return len(self._vectors)


__all__ = [
    "VectorStore",
    "VectorHit",
    "InMemoryVectorStore",
    "_cosine_similarity",
]