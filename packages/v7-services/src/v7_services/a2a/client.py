"""v7 A2A Client + Server + Agent Card(Agent2Agent Protocol)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentCard:
    """A2A Agent Card(描述 Agent 能力)。"""

    name: str
    version: str = "1.0"
    description: str = ""
    url: str = ""

    # 能力清单
    capabilities: list[str] = field(default_factory=list)

    # 输入/输出模式
    input_modes: list[str] = field(default_factory=lambda: ["text"])
    output_modes: list[str] = field(default_factory=lambda: ["text"])

    # 技能
    skills: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class A2AMessage:
    """A2A 消息。"""

    role: str  # user | agent
    parts: list[dict[str, Any]] = field(default_factory=list)  # text | file | data


class A2AClient:
    """v7 A2A Client。"""

    def __init__(self, endpoint: str) -> None:
        self._endpoint = endpoint

    async def discover(self) -> AgentCard:
        """发现 agent(GET /card)。"""
        # 简化:返回 mock card
        return AgentCard(
            name="remote-agent",
            url=self._endpoint,
            capabilities=["chat", "research"],
        )

    async def send_message(self, message: A2AMessage) -> A2AMessage:
        """发送消息(POST /messages)。"""
        # 简化:echo back
        return A2AMessage(
            role="agent",
            parts=[{"type": "text", "text": f"echo: {message.parts}"}],
        )


class A2AServer:
    """v7 A2A Server(暴露本地 Agent)。"""

    def __init__(self, agent_card: AgentCard) -> None:
        self._card = agent_card

    @property
    def card(self) -> AgentCard:
        return self._card

    async def handle_message(self, message: A2AMessage) -> A2AMessage:
        """处理 incoming 消息。"""
        # 简化:echo back
        return A2AMessage(
            role="agent",
            parts=[{"type": "text", "text": f"received: {message.parts}"}],
        )


__all__ = ["AgentCard", "A2AMessage", "A2AClient", "A2AServer"]