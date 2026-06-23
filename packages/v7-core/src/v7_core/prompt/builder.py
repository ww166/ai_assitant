"""v7 Prompt Builder(组件化 + I-4 Cache 锚点管理)。"""

from __future__ import annotations

import hashlib
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PromptComponent(BaseModel):
    """Prompt 组件(可组合)。"""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    content: str = ""
    order: int = 0
    cache_anchor: bool = True  # 是否作为 I-4 缓存锚点


class PromptBuilder:
    """v7 Prompt 组合器(管理 I-4 缓存锚点)。"""

    def __init__(self) -> None:
        self._components: list[PromptComponent] = []
        self._cache_keys: dict[str, str] = {}

    def add(self, component: PromptComponent) -> "PromptBuilder":
        """添加组件。"""
        self._components.append(component)
        self._components.sort(key=lambda c: c.order)
        return self

    def build(self) -> list[dict[str, Any]]:
        """构建 messages 列表。"""
        messages: list[dict[str, Any]] = []
        # 第一个 cache_anchor 组件作为 system role
        for i, c in enumerate(self._components):
            if i == 0 and c.cache_anchor:
                messages.append({"role": "system", "content": c.content})
                self._cache_keys["system"] = self._hash(c.content)
            else:
                messages.append({"role": "user", "content": c.content})
        return messages

    def get_cache_key(self, name: str = "system") -> str | None:
        """获取缓存 key(SHA-256)。"""
        return self._cache_keys.get(name)

    @staticmethod
    def _hash(content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()


__all__ = ["PromptComponent", "PromptBuilder"]