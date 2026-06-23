"""v7 Multi-Agent 协议子包。"""

from v7_services.multiagent.consensus import (
    ConsensusManager,
    ConsensusResult,
    DecisionRecord,
    LogEntry,
)
from v7_services.multiagent.contract_net import (
    Bid,
    ContractNetManager,
    SelectionCriterion,
    TaskAnnouncement,
    TaskSpec,
)
from v7_services.multiagent.deadlock import BankerAlgorithm, DeadlockDetector

__all__ = [
    # CNP
    "TaskSpec",
    "TaskAnnouncement",
    "Bid",
    "SelectionCriterion",
    "ContractNetManager",
    # Consensus
    "LogEntry",
    "DecisionRecord",
    "ConsensusResult",
    "ConsensusManager",
    # Deadlock
    "DeadlockDetector",
    "BankerAlgorithm",
]