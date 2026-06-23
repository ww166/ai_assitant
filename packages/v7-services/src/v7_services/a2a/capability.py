"""v7 A2A Capability 协商。"""

from __future__ import annotations

from v7_services.a2a.client import AgentCard


class CapabilityNegotiator:
    """A2A Capability 协商器。

    当两个 Agent 通信前,协商双方能力(对齐 capabilities + skills)。
    """

    def __init__(self, local_card: AgentCard) -> None:
        self._local_card = local_card

    def negotiate(self, remote_card: AgentCard) -> dict:
        """协商:返回 shared capabilities + missing。"""
        local_caps = set(self._local_card.capabilities)
        remote_caps = set(remote_card.capabilities)
        shared = local_caps & remote_caps
        return {
            "shared": sorted(shared),
            "local_only": sorted(local_caps - remote_caps),
            "remote_only": sorted(remote_caps - local_caps),
            "intersect_ratio": len(shared) / max(len(local_caps | remote_caps), 1),
        }

    def can_delegate(self, remote_card: AgentCard, required_capability: str) -> bool:
        """远程 agent 能否处理特定 capability。"""
        return required_capability in remote_card.capabilities


__all__ = ["CapabilityNegotiator"]