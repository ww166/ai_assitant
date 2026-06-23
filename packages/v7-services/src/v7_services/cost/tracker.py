"""v7 Cost Tracker + Blueprint Ecosystem。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class CostRecord:
    """单条成本记录。"""

    timestamp: datetime
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    operation: str = ""


@dataclass
class CostTracker:
    """v7 成本追踪器。"""

    budget_per_session_usd: float = 10.0
    budget_per_goal_usd: float = 50.0
    _records: list[CostRecord] = field(default_factory=list)

    def record(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        cost_usd: float,
        operation: str = "",
    ) -> None:
        self._records.append(
            CostRecord(
                timestamp=datetime.utcnow(),
                model=model,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                cost_usd=cost_usd,
                operation=operation,
            )
        )

    def total_cost(self) -> float:
        return sum(r.cost_usd for r in self._records)

    def total_tokens(self) -> int:
        return sum(r.tokens_in + r.tokens_out for r in self._records)

    def cost_by_model(self) -> dict[str, float]:
        result: dict[str, float] = {}
        for r in self._records:
            result[r.model] = result.get(r.model, 0.0) + r.cost_usd
        return result

    def is_over_session_budget(self) -> bool:
        return self.total_cost() > self.budget_per_session_usd


@dataclass
class Blueprint:
    """v7 Blueprint(Flue 风格可分享模式)。"""

    name: str
    description: str
    version: str = "1.0.0"
    files: dict[str, str] = field(default_factory=dict)  # path -> content
    metadata: dict[str, str] = field(default_factory=dict)


class BlueprintRegistry:
    """v7 Blueprint 注册表。"""

    def __init__(self) -> None:
        self._blueprints: dict[str, Blueprint] = {}

    def register(self, blueprint: Blueprint) -> None:
        self._blueprints[blueprint.name] = blueprint

    def get(self, name: str) -> Blueprint | None:
        return self._blueprints.get(name)

    def list_blueprints(self) -> list[Blueprint]:
        return list(self._blueprints.values())

    def sync_gossip(self, peer_registry: "BlueprintRegistry") -> int:
        """Gossip 同步(从 peer 拉取未知 blueprints)。"""
        synced = 0
        for name, bp in peer_registry._blueprints.items():
            if name not in self._blueprints:
                self._blueprints[name] = bp
                synced += 1
        return synced


__all__ = ["CostRecord", "CostTracker", "Blueprint", "BlueprintRegistry"]