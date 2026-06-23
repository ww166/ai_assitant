"""v7 Contract Net Protocol(Smith 1980)。"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from v7_shared.ids import AgentInstanceId, generate_id


@dataclass
class TaskSpec:
    """任务规范。"""

    description: str
    required_capabilities: list[str] = field(default_factory=list)
    deadline: datetime | None = None
    estimated_cost_usd: float = 0.0


@dataclass
class TaskAnnouncement:
    """CNP 公告。"""

    id: str = field(default_factory=lambda: generate_id("ann"))
    task_spec: TaskSpec = field(default_factory=lambda: TaskSpec(description=""))
    required_capabilities: list[str] = field(default_factory=list)
    bid_deadline: datetime = field(default_factory=lambda: datetime.utcnow())
    completion_deadline: datetime | None = None
    issuer: AgentInstanceId | None = None


@dataclass
class Bid:
    """投标。"""

    id: str = field(default_factory=lambda: generate_id("bid"))
    announcement_id: str = ""
    contractor_id: AgentInstanceId = None  # type: ignore[assignment]
    estimated_cost_usd: float = 0.0
    estimated_duration_seconds: int = 0
    confidence: float = 0.5
    approach_summary: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.utcnow())


@dataclass
class SelectionCriterion:
    """评分标准。"""

    name: str  # cost | speed | quality
    weight: float = 1.0


class ContractNetManager:
    """v7 CNP Manager(Smith 1980 6 阶段)。"""

    def __init__(self, agent_id: AgentInstanceId) -> None:
        self._agent_id = agent_id
        self._bids: dict[str, list[Bid]] = {}
        self._lock = asyncio.Lock()

    async def announce(
        self,
        task_spec: TaskSpec,
        required_capabilities: list[str] | None = None,
        bid_timeout_seconds: int = 60,
        completion_deadline: datetime | None = None,
    ) -> TaskAnnouncement:
        """阶段 1:发布公告。"""
        from datetime import timedelta

        announcement = TaskAnnouncement(
            task_spec=task_spec,
            required_capabilities=required_capabilities or [],
            bid_deadline=datetime.utcnow() + timedelta(seconds=bid_timeout_seconds),
            completion_deadline=completion_deadline,
            issuer=self._agent_id,
        )
        async with self._lock:
            self._bids[announcement.id] = []
        return announcement

    async def submit_bid(
        self,
        announcement_id: str,
        contractor_id: AgentInstanceId,
        estimated_cost_usd: float,
        estimated_duration_seconds: int,
        confidence: float,
        approach_summary: str = "",
    ) -> Bid:
        """阶段 2:投标。"""
        bid = Bid(
            announcement_id=announcement_id,
            contractor_id=contractor_id,
            estimated_cost_usd=estimated_cost_usd,
            estimated_duration_seconds=estimated_duration_seconds,
            confidence=confidence,
            approach_summary=approach_summary,
        )
        async with self._lock:
            if announcement_id in self._bids:
                self._bids[announcement_id].append(bid)
        return bid

    async def collect_bids(
        self,
        announcement_id: str,
        timeout_seconds: float = 5.0,
    ) -> list[Bid]:
        """阶段 3:收集投标(简化:立即返回所有已收集的)。"""
        await asyncio.sleep(min(timeout_seconds, 0.1))  # 让其他 bidder 有机会
        async with self._lock:
            return list(self._bids.get(announcement_id, []))

    async def select_winner(
        self,
        announcement_id: str,
        criteria: list[SelectionCriterion] | None = None,
    ) -> Bid | None:
        """阶段 4:选最优投标。"""
        bids = await self.collect_bids(announcement_id, timeout_seconds=0)
        if not bids:
            return None

        crit = criteria or [
            SelectionCriterion("cost", 0.3),
            SelectionCriterion("speed", 0.3),
            SelectionCriterion("quality", 0.4),
        ]

        scored: list[tuple[float, Bid]] = []
        for bid in bids:
            score = self._compute_score(bid, crit)
            scored.append((score, bid))

        scored.sort(reverse=True)
        return scored[0][1]

    def _compute_score(self, bid: Bid, criteria: list[SelectionCriterion]) -> float:
        """综合评分。"""
        total = 0.0
        total_weight = 0.0
        for c in criteria:
            if c.name == "cost":
                score = max(0.0, 1.0 - min(bid.estimated_cost_usd / 10.0, 1.0))
            elif c.name == "speed":
                score = max(0.0, 1.0 - min(bid.estimated_duration_seconds / 3600.0, 1.0))
            elif c.name == "quality":
                score = bid.confidence
            else:
                score = 0.5
            total += c.weight * score
            total_weight += c.weight
        return total / total_weight if total_weight > 0 else 0.0


__all__ = [
    "TaskSpec",
    "TaskAnnouncement",
    "Bid",
    "SelectionCriterion",
    "ContractNetManager",
]