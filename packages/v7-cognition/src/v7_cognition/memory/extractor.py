"""v7 Memory Extractor(自动提取记忆)。"""

from __future__ import annotations

import re

from v7_cognition.memory.layer import MemoryItem
from v7_cognition.memory.layers import make_memory_item


class MemoryExtractor:
    """从对话/文本中提取 memory items(简化版)。

    实际生产应使用 LLM-based extraction,这里用规则:
    - 偏好类("I prefer X"): L3
    - 事实类("X is Y"): L0
    - 任务类: L1
    """

    # 简单模式
    PATTERNS = {
        "preference": re.compile(
            r"\b(i (?:prefer|like|love|hate)|my favorite|i always)\b",
            re.IGNORECASE,
        ),
        "fact": re.compile(
            r"\b(is|are|was|were)\s+(?:a|an|the)?\s*",
            re.IGNORECASE,
        ),
    }

    async def extract(
        self,
        text: str,
        *,
        target_layer: str = "L0",
    ) -> list[MemoryItem]:
        """从文本提取。"""
        items: list[MemoryItem] = []

        # 偏好 → L3
        if self.PATTERNS["preference"].search(text):
            items.append(
                make_memory_item(
                    content=text.strip(),
                    layer="L3",
                    source_kind="user_stated",
                    importance=0.8,  # 偏好重要性高
                )
            )
        # 事实 → L0
        elif self.PATTERNS["fact"].search(text):
            items.append(
                make_memory_item(
                    content=text.strip(),
                    layer=target_layer,
                    source_kind="user_stated",
                    importance=0.5,
                )
            )
        else:
            # 默认 → L0
            items.append(
                make_memory_item(
                    content=text.strip(),
                    layer=target_layer,
                    source_kind="user_stated",
                    importance=0.3,
                )
            )

        return items


__all__ = ["MemoryExtractor"]