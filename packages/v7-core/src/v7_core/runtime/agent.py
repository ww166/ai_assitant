"""v7 Agent + AgentInstance。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import AgentInstanceId, generate_id


class Agent(BaseModel):
    """v7 Agent 定义(可复用配置 + 代码模块)。

    Agent vs AgentInstance:
    - Agent:静态定义(profile、模型、工具、Skill 集合)
    - AgentInstance:运行时实例(ULID 标识,有状态)
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    profile: str  # general-purpose | explore | plan | code-reviewer | debugger | security-auditor
    model: str = "anthropic/claude-sonnet-4-6"
    fallback_model: str | None = None

    tools: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    subagents: list[str] = Field(default_factory=list)

    system_prompt: str = ""
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=8192, ge=1)

    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentInstance(BaseModel):
    """v7 AgentInstance(运行时实例,有 ULID + 状态)。"""

    model_config = ConfigDict(extra="forbid")

    id: AgentInstanceId = Field(default_factory=lambda: AgentInstanceId(generate_id("agent")))
    agent_name: str

    # 状态
    status: str = "created"  # created | running | paused | stopped | error
    current_goal_id: str | None = None
    current_session_id: str | None = None

    # 时间
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    started_at: datetime | None = None
    stopped_at: datetime | None = None

    # 运行时状态
    iterations: int = Field(default=0, ge=0)
    cost_so_far_usd: float = Field(default=0.0, ge=0.0)

    # 状态数据
    metadata: dict[str, Any] = Field(default_factory=dict)


__all__ = ["Agent", "AgentInstance"]