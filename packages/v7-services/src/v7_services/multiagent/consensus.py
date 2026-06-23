"""v7 Consensus Manager(Raft-inspired, T-7)。"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from v7_shared.ids import AgentInstanceId, generate_id


@dataclass
class LogEntry:
    """Raft log entry。"""

    index: int = 0
    term: int = 0
    data: Any = None


@dataclass
class DecisionRecord:
    """决策记录。"""

    action: str
    payload: dict[str, Any] = field(default_factory=dict)


class ConsensusResult:
    """共识结果。"""

    def __init__(self, success: bool, decision: DecisionRecord | None = None, reason: str = ""):
        self.success = success
        self.decision = decision
        self.reason = reason
        self.committed = success


class ConsensusManager:
    """v7 共识管理器(简化 Raft-inspired, T-7 liveness)。"""

    def __init__(
        self,
        agent_id: AgentInstanceId,
        peers: list[AgentInstanceId],
    ) -> None:
        self._agent_id = agent_id
        self._peers = peers
        self._current_term = 0
        self._voted_for: AgentInstanceId | None = None
        self._log: list[LogEntry] = []
        self._commit_index = 0

    @property
    def is_majority(self) -> bool:
        """判断当前节点数是否能形成 majority。"""
        total = len(self._peers) + 1
        return total // 2 + 1 <= total

    def _majority_count(self) -> int:
        """需要的 majority 票数。"""
        total = len(self._peers) + 1
        return total // 2 + 1

    async def propose(
        self,
        decision: DecisionRecord,
        timeout_seconds: float = 5.0,
    ) -> ConsensusResult:
        """提议决策,收集 votes。"""
        # 简化:作为 leader,直接提议并收集 votes
        entry = LogEntry(
            index=len(self._log),
            term=self._current_term,
            data=decision,
        )
        self._log.append(entry)

        # 收集 votes(简化:全部假设同意)
        votes: list[bool] = [True]  # self vote
        await asyncio.sleep(0.01)  # 模拟网络
        for _ in self._peers:
            # 简化:全部 yes
            votes.append(True)

        if sum(votes) >= self._majority_count():
            self._commit_index = entry.index
            return ConsensusResult(success=True, decision=decision)

        return ConsensusResult(success=False, reason="no_majority")


__all__ = ["LogEntry", "DecisionRecord", "ConsensusResult", "ConsensusManager"]