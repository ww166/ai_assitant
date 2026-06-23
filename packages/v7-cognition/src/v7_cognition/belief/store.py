"""v7 BeliefStore(add / update / decay / contradiction)。"""

from __future__ import annotations


from v7_cognition.belief.bayesian import bayesian_decay, bayesian_update, is_contradicting
from v7_core.primitives import Belief, Observation
from v7_shared.ids import BeliefId


class BeliefStore:
    """v7 Belief Store(Bayesian + Decay + Contradiction)。"""

    def __init__(self) -> None:
        self._beliefs: dict[BeliefId, Belief] = {}

    async def add(self, belief: Belief) -> Belief:
        """添加 belief + 检测矛盾。"""
        # 检测与现有 beliefs 的矛盾
        for existing in self._beliefs.values():
            if existing.id == belief.id:
                continue
            if is_contradicting(belief, existing):
                belief.contradicted_by.append(existing.id)
                existing.contradicted_by.append(belief.id)

        self._beliefs[belief.id] = belief
        return belief

    async def get(self, belief_id: BeliefId) -> Belief | None:
        return self._beliefs.get(belief_id)

    async def update(
        self,
        belief_id: BeliefId,
        observation: Observation,
        likelihood_ratio: float = 2.0,
    ) -> Belief:
        """Bayesian 更新。"""
        belief = self._beliefs[belief_id]
        return bayesian_update(belief, observation, likelihood_ratio)

    async def decay(self, belief_id: BeliefId, elapsed_seconds: float) -> Belief:
        """衰减 confidence。"""
        belief = self._beliefs[belief_id]
        return bayesian_decay(belief, elapsed_seconds)

    async def all_beliefs(self) -> list[Belief]:
        return list(self._beliefs.values())

    async def search_by_keyword(self, query: str) -> list[Belief]:
        """关键词搜索。"""
        if not query:
            return await self.all_beliefs()
        query_lower = query.lower()
        return [b for b in self._beliefs.values() if query_lower in b.claim.lower()]

    @property
    def size(self) -> int:
        return len(self._beliefs)


__all__ = ["BeliefStore"]