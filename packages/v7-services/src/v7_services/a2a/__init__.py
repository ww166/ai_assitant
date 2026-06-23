"""v7 A2A 子包。"""

from v7_services.a2a.capability import CapabilityNegotiator
from v7_services.a2a.client import A2AClient, A2AMessage, A2AServer, AgentCard

__all__ = [
    "AgentCard",
    "A2AMessage",
    "A2AClient",
    "A2AServer",
    "CapabilityNegotiator",
]