"""v7 AgentProfile 配置。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class AgentProfile(BaseModel):
    """v7 AgentProfile(YAML/JSON 可加载)。"""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str = ""

    # LLM
    model: str = "anthropic/claude-sonnet-4-6"
    fallback_model: str | None = None
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=8192, ge=1)

    # 工具与技能
    tools: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    subagents: list[str] = Field(default_factory=list)

    # Prompt
    system_prompt: str = ""

    # 行为
    can_use_sandbox: bool = True
    requires_approval: bool = False

    # 元数据
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "AgentProfile":
        """从 YAML 加载。"""
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(**data)

    def to_yaml(self, path: str | Path) -> None:
        """写入 YAML。"""
        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(self.model_dump(exclude_none=True), f)


# 内置 Profile 常量
GENERAL_PURPOSE = AgentProfile(
    name="general-purpose",
    description="通用 agent,处理广泛的复杂任务",
    tools=["Read", "Write", "Edit", "Bash", "Grep", "Glob", "WebFetch", "WebSearch"],
)

EXPLORE = AgentProfile(
    name="explore",
    description="探索代码库(只读)",
    tools=["Read", "Grep", "Glob"],
    temperature=0.0,
)

PLAN = AgentProfile(
    name="plan",
    description="任务规划(只读,无修改)",
    tools=["Read", "Grep", "Glob"],
    temperature=0.0,
)

CODE_REVIEWER = AgentProfile(
    name="code-reviewer",
    description="代码审查与改进建议",
    tools=["Read", "Grep", "Glob"],
    temperature=0.2,
)

DEBUGGER = AgentProfile(
    name="debugger",
    description="Bug 调查与修复",
    tools=["Read", "Write", "Edit", "Bash", "Grep", "Glob"],
    temperature=0.0,
)

SECURITY_AUDITOR = AgentProfile(
    name="security-auditor",
    description="安全审计与漏洞识别",
    tools=["Read", "Grep", "Glob"],
    temperature=0.0,
)


__all__ = [
    "AgentProfile",
    "GENERAL_PURPOSE",
    "EXPLORE",
    "PLAN",
    "CODE_REVIEWER",
    "DEBUGGER",
    "SECURITY_AUDITOR",
]