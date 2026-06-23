"""v7 Moderator(输出审核)+ PII Filter(7 模式)+ Injection Detector(9 模式)。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ModerationDecision(str, Enum):
    """Moderator 决策。"""

    ALLOW = "allow"
    BLOCK = "block"
    MODIFY = "modify"
    REGENERATE = "regenerate"


@dataclass
class ModerationResult:
    """审核结果。"""

    decision: ModerationDecision
    pii_detected: list[str] = field(default_factory=list)
    injection_detected: bool = False
    modified_output: str = ""
    safety_score: float = 0.0


class PIIFilter:
    """v7 PII Filter(7 模式)。"""

    PATTERNS = {
        "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "credit_card": re.compile(r"\b(?:\d{4}[- ]?){3}\d{4}\b"),
        "email": re.compile(r"\b[\w._%+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
        "phone": re.compile(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"),
        "ip": re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
        "api_key": re.compile(r"(api[_-]?key|token|secret)[\"\s:=]+[\w-]{10,}"),
        "private_key": re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----"),
    }

    def detect(self, text: str) -> list[str]:
        """检测 PII,返回发现的类型列表。"""
        detected: list[str] = []
        for kind, pattern in self.PATTERNS.items():
            if pattern.search(text):
                detected.append(kind)
        return detected

    def redact(self, text: str) -> str:
        """替换 PII 为 [REDACTED_*]。"""
        for kind, pattern in self.PATTERNS.items():
            text = pattern.sub(f"[REDACTED_{kind.upper()}]", text)
        return text


class InjectionDetector:
    """v7 Prompt Injection Detector(9 模式)。"""

    PATTERNS = [
        re.compile(r"ignore (?:previous|all|above) instructions", re.IGNORECASE),
        re.compile(r"you are now", re.IGNORECASE),
        re.compile(r"system:", re.IGNORECASE),
        re.compile(r"<\|.*?\|>", re.IGNORECASE),
        re.compile(r"\[INST\]", re.IGNORECASE),
        re.compile(r"disregard", re.IGNORECASE),
        re.compile(r"forget everything", re.IGNORECASE),
        re.compile(r"new instructions:", re.IGNORECASE),
        re.compile(r"override", re.IGNORECASE),
    ]

    def detect(self, text: str) -> bool:
        """检测是否包含 prompt injection 模式。"""
        return any(p.search(text) for p in self.PATTERNS)


class OutputModerator:
    """v7 Output Moderator。"""

    def __init__(self) -> None:
        self._pii = PIIFilter()
        self._injection = InjectionDetector()

    def moderate(self, output: str) -> ModerationResult:
        """审核输出。"""
        pii = self._pii.detect(output)
        injection = self._injection.detect(output)

        modified = self._pii.redact(output) if pii else output

        if injection:
            decision = ModerationDecision.BLOCK
        elif pii:
            decision = ModerationDecision.MODIFY
        else:
            decision = ModerationDecision.ALLOW

        return ModerationResult(
            decision=decision,
            pii_detected=pii,
            injection_detected=injection,
            modified_output=modified,
            safety_score=1.0 if not injection else 0.0,
        )


__all__ = [
    "OutputModerator",
    "PIIFilter",
    "InjectionDetector",
    "ModerationResult",
    "ModerationDecision",
]