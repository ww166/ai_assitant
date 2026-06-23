"""v7 Skills(agentskills.io 兼容)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Skill:
    """v7 Skill 定义(agentskills.io 兼容)。"""

    name: str
    description: str
    instructions: str
    version: str = "1.0.0"

    # 元数据
    when_to_use: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)


class SkillRegistry:
    """v7 Skill Registry(加载 + 验证 + 索引)。"""

    def __init__(self) -> None:
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        """注册 skill。"""
        if not skill.name:
            raise ValueError("skill name required")
        if not skill.instructions:
            raise ValueError("skill instructions required")
        self._skills[skill.name] = skill

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def search(self, query: str) -> list[Skill]:
        """关键词搜索。"""
        if not query:
            return list(self._skills.values())
        q = query.lower()
        return [
            s for s in self._skills.values()
            if q in s.name.lower() or q in s.description.lower()
        ]

    def list_skills(self) -> list[Skill]:
        return list(self._skills.values())


__all__ = ["Skill", "SkillRegistry"]