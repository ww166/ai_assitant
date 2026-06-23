"""v7 6 层记忆实现。"""

from __future__ import annotations

from datetime import datetime

from v7_cognition.memory.layer import MemoryItem, MemoryLayer, MemoryLayerId
from v7_shared.ids import generate_id
from v7_core.primitives import BeliefSource


class InMemoryMemoryLayer(MemoryLayer):
    """进程内通用记忆层实现(L0-L5 共享)。"""

    async def add(self, item: MemoryItem) -> None:
        """添加 + 自动维护索引。"""
        self.items.append(item)
        # 索引(简化:按 source kind 分组)
        kind = item.source.kind
        self.by_type.setdefault(kind, set()).add(item.id)
        self.by_recency.append(item.id)

    async def search(
        self,
        query: str,
        max_results: int = 10,
    ) -> list[MemoryItem]:
        """简单关键词匹配。"""
        if not query:
            return self.items[:max_results]
        results = []
        for item in self.items:
            if query.lower() in item.content.lower():
                results.append(item)
                if len(results) >= max_results:
                    break
        return results

    async def archive_expired(self) -> list[MemoryItem]:
        """归档过期 items。"""
        now = datetime.utcnow()
        expired = []
        active = []
        for item in self.items:
            if item.expires_at is not None and item.expires_at < now:
                expired.append(item)
            else:
                active.append(item)
        self.items = active
        return expired


class L0Conversation(InMemoryMemoryLayer):
    """L0:Conversation(当前对话,短期)。"""

    def __init__(self) -> None:
        super().__init__(
            layer_id=MemoryLayerId.L0_CONVERSATION,
            layer_name="Conversation",
        )


class L1Session(InMemoryMemoryLayer):
    """L1:Session(当前 session,中期)。"""

    def __init__(self) -> None:
        super().__init__(
            layer_id=MemoryLayerId.L1_SESSION,
            layer_name="Session",
        )


class L2Project(InMemoryMemoryLayer):
    """L2:Project(项目级,长期)。"""

    def __init__(self) -> None:
        super().__init__(
            layer_id=MemoryLayerId.L2_PROJECT,
            layer_name="Project",
        )


class L3Individual(InMemoryMemoryLayer):
    """L3:Individual(用户个人偏好,长期)。"""

    def __init__(self) -> None:
        super().__init__(
            layer_id=MemoryLayerId.L3_INDIVIDUAL,
            layer_name="Individual",
        )


class L4Company(InMemoryMemoryLayer):
    """L4:Company(企业级,长期)。"""

    def __init__(self) -> None:
        super().__init__(
            layer_id=MemoryLayerId.L4_COMPANY,
            layer_name="Company",
        )


class L5Domain(InMemoryMemoryLayer):
    """L5:Domain(领域知识,长期)。"""

    def __init__(self) -> None:
        super().__init__(
            layer_id=MemoryLayerId.L5_DOMAIN,
            layer_name="Domain",
        )


def make_memory_item(
    content: str,
    layer: str = "L0",
    *,
    source_kind: str = "user_stated",
    importance: float = 0.5,
) -> MemoryItem:
    """工厂:快速创建 memory item。"""
    return MemoryItem(
        id=generate_id("mem"),
        layer=layer,
        content=content,
        source=BeliefSource(kind=source_kind),
        importance=importance,
    )


__all__ = [
    "InMemoryMemoryLayer",
    "L0Conversation",
    "L1Session",
    "L2Project",
    "L3Individual",
    "L4Company",
    "L5Domain",
    "make_memory_item",
]