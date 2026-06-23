"""v7 Session + Operation + Turn + Harness。"""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from v7_shared.ids import (
    OperationId,
    SessionId,
    TurnId,
    generate_id,
)


class Operation(BaseModel):
    """v7 Operation(单次 LLM/Tool 调用)。"""

    model_config = ConfigDict(extra="forbid")

    id: OperationId = Field(default_factory=lambda: OperationId(generate_id("op")))
    kind: str  # llm_call | tool_call | mcp_call | a2a_message
    target: str  # 模型名 / 工具名

    started_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    finished_at: datetime | None = None

    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    duration_ms: int = 0

    span_id: str | None = None


class Turn(BaseModel):
    """v7 Turn(单次 user → assistant 交互)。"""

    model_config = ConfigDict(extra="forbid")

    id: TurnId = Field(default_factory=lambda: TurnId(generate_id("turn")))
    session_id: SessionId

    user_input: str = ""
    assistant_output: str = ""

    operations: list[Operation] = Field(default_factory=list)

    started_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    finished_at: datetime | None = None

    status: str = "running"  # running | completed | failed | cancelled


class Session(BaseModel):
    """v7 Session(用户会话,持有 system prompt hash 用于 I-4 Cache Sacred)。"""

    model_config = ConfigDict(extra="forbid")

    id: SessionId = Field(default_factory=lambda: SessionId(generate_id("session")))
    user_id: str | None = None
    channel: str = "cli"

    # System prompt hash(I-4 校验)
    system_prompt: str = ""
    system_prompt_hash: str = ""

    turns: list[Turn] = Field(default_factory=list)

    started_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    ended_at: datetime | None = None

    status: str = "active"  # active | paused | ended

    def set_system_prompt(self, prompt: str) -> None:
        """设置 system prompt + 计算 hash。"""
        self.system_prompt = prompt
        self.system_prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()


class Harness(BaseModel):
    """v7 Harness(运行时环境容器,装配所有 Adapter)。

    注:Harness 是配置对象,实际装配在 KernelLoop 构造时完成。
    """

    model_config = ConfigDict(extra="forbid")

    name: str = "default"
    version: str = "7.0.0"

    enabled_channels: list[str] = Field(default_factory=lambda: ["cli"])
    enabled_adapters: list[str] = Field(default_factory=list)

    supervisor_enabled: bool = True
    supervisor_checks: list[str] = Field(
        default_factory=lambda: ["invariant", "cost", "progress", "quality", "safety"]
    )

    started_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    metadata: dict[str, Any] = Field(default_factory=dict)


__all__ = ["Operation", "Turn", "Session", "Harness"]