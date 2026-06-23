"""v7 Bayesian Belief 更新 + Decay + Contradiction。"""

from __future__ import annotations

import math
from datetime import datetime

from v7_core.primitives import Belief, Observation


def bayesian_update(
    belief: Belief,
    observation: Observation,
    likelihood_ratio: float,
) -> Belief:
    """Bayesian 更新 belief 的 confidence。

    Args:
        belief: 当前 belief。
        observation: 新 observation。
        likelihood_ratio: P(obs | belief_true) / P(obs | belief_false)
            > 1 表示支持 belief,< 1 表示反对。

    Returns:
        更新后的 belief(新 confidence ∈ [0, 1])。

    数学:
        posterior_odds = prior_odds * likelihood_ratio
        posterior_prob = posterior_odds / (1 + posterior_odds)
    """
    prior_odds = belief.confidence / (1 - belief.confidence)
    posterior_odds = prior_odds * likelihood_ratio
    new_confidence = posterior_odds / (1 + posterior_odds)

    # 边界保护
    new_confidence = max(0.001, min(0.999, new_confidence))

    belief.confidence = new_confidence
    belief.last_confirmed_at = datetime.utcnow()
    if observation.id not in belief.evidence_refs:
        belief.evidence_refs.append(observation.id)
    return belief


def bayesian_decay(belief: Belief, elapsed_seconds: float) -> Belief:
    """按指数衰减 confidence(默认 decay_rate 来自 belief.decay_rate)。"""
    if belief.pinned:
        return belief
    factor = math.exp(-belief.decay_rate * elapsed_seconds / 86400)
    belief.confidence = max(0.0, belief.confidence * factor)
    return belief


def is_contradicting(b1: Belief, b2: Belief) -> bool:
    """简化判定 2 个 belief 是否矛盾。

    生产环境应使用 LLM-as-judge 或形式化推理。
    """
    # 完全相同的 claim 视为非矛盾(同义改写)
    if b1.claim.strip().lower() == b2.claim.strip().lower():
        return False

    negation_words = {"not", "no", "never", "don't", "avoid"}
    w1 = set(b1.claim.lower().split())
    w2 = set(b2.claim.lower().split())
    n1 = bool(w1 & negation_words)
    n2 = bool(w2 & negation_words)
    if n1 != n2:
        # 一方否定,另一方不否定
        common = w1 & w2
        if len(common) >= 2:
            return True
    return False


__all__ = ["bayesian_update", "bayesian_decay", "is_contradicting"]