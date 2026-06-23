"""v7 MemoryLayer 抽象 + MemoryItem。"""

from __future__ import annotations

import abc
from datetime import datetime, timedelta
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import generate_id
from v7_core.primitives import BeliefSource


class MemoryLayerId(str, Enum):
    """v7 记忆层 ID。"""

    L0_CONVERSATION = "L0"
    L1_SESSION = "L1"
    L2_PROJECT = "L2"
    L3_INDIVIDUAL = "L3"
    L4_COMPANY = "L4"
    L5_DOMAIN = "L5"


class MemoryItem(BaseModel):
    """v7 记忆条目(跨层统一 schema)。"""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=lambda: generate_id("mem"))
    layer: str  # L0 | L1 | L2 | L3 | L4 | L5

    # 内容
    content: str = Field(min_length=1)
    summary: str = ""

    # 元数据
    source: BeliefSource
    entities: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    # 重要性
    importance: float = Field(default=0.5, ge=0.0, le=1.0)

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    last_access_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    expires_at: datetime | None = None

    # 链接
    related_items: list[str] = Field(default_factory=list)
    cross_layer_refs: dict[str, str] = Field(default_factory=dict)  # layer -> item_id


class MemoryLayer(BaseModel, abc.ABC):
    """v7 记忆层抽象。"""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    layer_id: MemoryLayerId
    layer_name: str

    # 存储
    items: list[MemoryItem] = Field(default_factory=list)

    # 索引
    by_type: dict[str, set[str]] = Field(default_factory=dict)
    by_recency: list[str] = Field(default_factory=list)

    # 衰减
    decay_rate: timedelta = Field(default_factory=lambda: timedelta(days=30))
    decay_strategy: Literal["exponential", "linear", "none"] = "exponential"

    @abc.abstractmethod
    async def add(self, item: MemoryItem) -> None:
        ...

    @abc.abstractmethod
    async def search(
        self,
        query: str,
        max_results: int = 10,
    ) -> list[MemoryItem]:
        ...

    @abc.abstractmethod
    async def archive_expired(self) -> list[MemoryItem]:
        ...

    async def decay_importance(self, item: MemoryItem) -> MemoryItem:
        """按策略衰减 importance。"""
        if self.decay_strategy == "none":
            return item
        elapsed = (datetime.utcnow() - item.last_access_at).total_seconds()
        decay_seconds = self.decay_rate.total_seconds()
        if self.decay_strategy == "exponential":
            import math
            factor = math.exp(-elapsed / decay_seconds)
        else:  # linear
            factor = max(0.0, 1.0 - elapsed / decay_seconds)
        item.importance *= factor
        return item


__all__ = ["MemoryLayerId", "MemoryItem", "MemoryLayer"]