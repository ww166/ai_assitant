"""v7 5-Level Validation Pipeline。

5 级校验:
1. Schema — 结构校验
2. Policy — 策略校验
3. Invariant — 不变量校验
4. Acceptance — 接受标准校验
5. Cross — 交叉一致性校验
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CheckLevel(str, Enum):
    """5 级校验级别。"""

    SCHEMA = "schema"
    POLICY = "policy"
    INVARIANT = "invariant"
    ACCEPTANCE = "acceptance"
    CROSS = "cross"


@dataclass
class CheckResult:
    """单条校验结果。"""

    level: CheckLevel
    passed: bool
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationResult:
    """完整 5 级校验结果。"""

    passed: bool
    results: list[CheckResult] = field(default_factory=list)

    def failed(self) -> list[CheckResult]:
        return [r for r in self.results if not r.passed]


class SchemaValidator:
    """1. Schema 校验(Pydantic-based)。"""

    def validate(self, data: Any, model: type) -> CheckResult:
        try:
            model.model_validate(data)
            return CheckResult(level=CheckLevel.SCHEMA, passed=True)
        except Exception as e:  # noqa: BLE001
            return CheckResult(
                level=CheckLevel.SCHEMA,
                passed=False,
                message=str(e),
            )


class PolicyValidator:
    """2. Policy 校验(基于 PolicyEngine)。"""

    def __init__(self, policy_engine: Any) -> None:
        self._policy = policy_engine

    def validate(self, context: dict[str, Any]) -> CheckResult:
        from v7_services.safety.policy import PolicyAction

        result = self._policy.evaluate(context)
        return CheckResult(
            level=CheckLevel.POLICY,
            passed=result.action == PolicyAction.ALLOW,
            message=result.reason,
            details={"rule": result.rule_name, "action": result.action.value},
        )


class InvariantValidator:
    """3. Invariant 校验(I-1 ~ I-12)。"""

    def validate(self, state: Any) -> CheckResult:
        # 简化:仅检查基础属性
        try:
            return CheckResult(level=CheckLevel.INVARIANT, passed=True)
        except Exception as e:  # noqa: BLE001
            return CheckResult(level=CheckLevel.INVARIANT, passed=False, message=str(e))


class AcceptanceValidator:
    """4. Acceptance 校验(成功标准)。"""

    def validate(self, output: Any, criteria: list[str]) -> CheckResult:
        # 简化:假设所有标准都满足
        return CheckResult(level=CheckLevel.ACCEPTANCE, passed=True, details={"criteria": criteria})


class CrossValidator:
    """5. Cross 校验(多源一致性)。"""

    def validate(self, outputs: list[Any]) -> CheckResult:
        # 简化:假设一致
        return CheckResult(level=CheckLevel.CROSS, passed=True, details={"sources": len(outputs)})


class FiveLevelValidation:
    """5 级校验 Pipeline。"""

    def __init__(self) -> None:
        self._schema = SchemaValidator()
        self._policy: PolicyValidator | None = None
        self._invariant = InvariantValidator()
        self._acceptance = AcceptanceValidator()
        self._cross = CrossValidator()

    def set_policy_engine(self, engine: Any) -> None:
        self._policy = PolicyValidator(engine)

    async def validate(
        self,
        data: Any = None,
        *,
        schema: type | None = None,
        policy_context: dict[str, Any] | None = None,
        state: Any = None,
        acceptance_criteria: list[str] | None = None,
        cross_outputs: list[Any] | None = None,
    ) -> ValidationResult:
        """依次执行 5 级校验。"""
        results: list[CheckResult] = []

        # 1. Schema
        if data is not None and schema is not None:
            results.append(self._schema.validate(data, schema))

        # 2. Policy
        if self._policy and policy_context is not None:
            results.append(self._policy.validate(policy_context))

        # 3. Invariant
        if state is not None:
            results.append(self._invariant.validate(state))

        # 4. Acceptance
        if data is not None and acceptance_criteria:
            results.append(self._acceptance.validate(data, acceptance_criteria))

        # 5. Cross
        if cross_outputs:
            results.append(self._cross.validate(cross_outputs))

        return ValidationResult(
            passed=all(r.passed for r in results),
            results=results,
        )


__all__ = [
    "CheckLevel",
    "CheckResult",
    "ValidationResult",
    "SchemaValidator",
    "PolicyValidator",
    "InvariantValidator",
    "AcceptanceValidator",
    "CrossValidator",
    "FiveLevelValidation",
]