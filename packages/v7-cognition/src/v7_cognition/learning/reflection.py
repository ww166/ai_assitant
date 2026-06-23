"""v7 Learning 子包 — Reflection + Devil's Advocate + Signals + Curator。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class ReflectionLevel(str, Enum):
    """元认知层级(Flavell 1979)。"""

    MONITORING = "monitoring"
    EVALUATION = "evaluation"
    PLANNING = "planning"
    ADJUSTMENT = "adjustment"


@dataclass
class Reflection:
    """v7 Reflection(反思,必有 file:line 证据)。"""

    level: ReflectionLevel
    content: str
    evidence: list[str] = field(default_factory=list)  # file:line 引用
    timestamp: datetime = field(default_factory=lambda: datetime.utcnow())
    confidence: float = 0.5
    metadata: dict[str, Any] = field(default_factory=dict)

    def has_evidence(self) -> bool:
        """是否有 file:line 证据(反理性化保护)。"""
        return len(self.evidence) > 0


class ReflectionEngine:
    """v7 Reflection Engine(元认知循环)。"""

    async def monitor(self, state: Any) -> Reflection | None:
        """Monitoring:检测异常。"""
        return None

    async def evaluate(self, outcome: Any) -> Reflection | None:
        """Evaluation:评估结果。"""
        return None

    async def plan(self, gap: Any) -> Reflection | None:
        """Planning:填补差距。"""
        return None

    async def adjust(self, strategy: Any) -> Reflection | None:
        """Adjustment:调整策略。"""
        return None


@dataclass
class Challenge:
    """Devil's Advocate 挑战。"""

    original_claim: str
    counter_argument: str
    evidence: list[str] = field(default_factory=list)
    severity: float = 0.5


class DevilsAdvocate:
    """v7 Devil's Advocate(反理性化保护)。

    用独立 LLM 实例挑战既有 reflection,避免 confirmation bias。
    """

    def __init__(self, *, min_evidence: int = 1) -> None:
        self._min_evidence = min_evidence

    def challenge(
        self,
        reflection: Reflection,
    ) -> Challenge:
        """对 reflection 发起挑战。"""
        if not reflection.has_evidence():
            return Challenge(
                original_claim=reflection.content,
                counter_argument="Reflection lacks file:line evidence — request more.",
                severity=1.0,
            )
        if reflection.confidence < 0.5:
            return Challenge(
                original_claim=reflection.content,
                counter_argument=f"Confidence {reflection.confidence} < 0.5 — uncertain.",
                severity=0.7,
            )
        # 简化:基础 challenge
        return Challenge(
            original_claim=reflection.content,
            counter_argument="Are alternative hypotheses considered?",
            severity=0.3,
        )


class SignalKind(str, Enum):
    """4 类学习信号。"""

    EFFECTIVE = "effective"   # 有效
    NOVEL = "novel"           # 新颖
    HARMFUL = "harmful"       # 有害
    INSIGHT = "insight"       # 洞察


@dataclass
class LearningSignal:
    """单条学习信号。"""

    kind: SignalKind
    context: str
    effectiveness_score: float = 0.0
    timestamp: datetime = field(default_factory=lambda: datetime.utcnow())


class SkillCurator:
    """v7 Skill Curator(治理 + 政策)。"""

    def __init__(self, max_skills: int = 100) -> None:
        self._skills: dict[str, dict[str, Any]] = {}
        self._max = max_skills

    def add(
        self,
        skill_id: str,
        skill_data: dict[str, Any],
        effectiveness: float,
    ) -> bool:
        """添加 skill(超过 max 自动淘汰低 effectiveness)。"""
        skill_data["effectiveness"] = effectiveness
        skill_data["added_at"] = datetime.utcnow()
        self._skills[skill_id] = skill_data

        # 治理:超 max 时淘汰
        if len(self._skills) > self._max:
            sorted_skills = sorted(
                self._skills.items(),
                key=lambda kv: kv[1].get("effectiveness", 0),
            )
            to_remove = sorted_skills[: len(self._skills) - self._max]
            for sid, _ in to_remove:
                del self._skills[sid]
        return True

    def get(self, skill_id: str) -> dict[str, Any] | None:
        return self._skills.get(skill_id)

    def evolve_skill(self, skill_id: str, new_effectiveness: float) -> bool:
        """根据新 effectiveness 演化 skill。"""
        skill = self._skills.get(skill_id)
        if skill is None:
            return False
        old = skill.get("effectiveness", 0.5)
        # EMA 演化
        skill["effectiveness"] = 0.7 * old + 0.3 * new_effectiveness
        skill["last_evolved_at"] = datetime.utcnow()
        return True

    def top_skills(self, n: int = 10) -> list[tuple[str, dict[str, Any]]]:
        """返回 top N skills。"""
        sorted_skills = sorted(
            self._skills.items(),
            key=lambda kv: kv[1].get("effectiveness", 0),
            reverse=True,
        )
        return sorted_skills[:n]


__all__ = [
    "ReflectionLevel",
    "Reflection",
    "ReflectionEngine",
    "Challenge",
    "DevilsAdvocate",
    "SignalKind",
    "LearningSignal",
    "SkillCurator",
]