"""v7 PolicyEngine(Safety 策略)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PolicyAction(str, Enum):
    """Policy 决策。"""

    ALLOW = "allow"
    DENY = "deny"
    MODIFY = "modify"
    ESCALATE = "escalate"


@dataclass
class PolicyRule:
    """单条 Policy 规则。"""

    name: str
    condition: str  # 简化:expression 字符串
    action: PolicyAction
    reason: str = ""


@dataclass
class PolicyEvaluation:
    """Policy 评估结果。"""

    action: PolicyAction
    rule_name: str | None = None
    reason: str = ""
    modified_input: Any = None


class PolicyEngine:
    """v7 PolicyEngine(规则引擎)。"""

    def __init__(self) -> None:
        self._rules: list[PolicyRule] = []

    def add_rule(self, rule: PolicyRule) -> None:
        """添加规则。"""
        self._rules.append(rule)

    def evaluate(self, context: dict[str, Any]) -> PolicyEvaluation:
        """评估 context,返回首个匹配的 rule 决策。"""
        for rule in self._rules:
            # 简化:condition 字符串直接用 eval(生产环境应使用 OPA-style 安全求值)
            try:
                if eval(rule.condition, {"context": context}):  # noqa: S307
                    return PolicyEvaluation(
                        action=rule.action,
                        rule_name=rule.name,
                        reason=rule.reason,
                    )
            except Exception:  # noqa: BLE001
                continue
        return PolicyEvaluation(action=PolicyAction.ALLOW)


__all__ = ["PolicyEngine", "PolicyRule", "PolicyAction", "PolicyEvaluation"]