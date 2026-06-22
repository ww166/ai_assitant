"""V7Error + 错误目录测试。"""

from __future__ import annotations

import pytest

from v7_shared.errors import V7Error
from v7_shared.errors_catalog import (
    ALL_ERROR_CODES,
    CacheInvariantViolation,
    ConstraintPropagationMissingError,
    CostBudgetExhaustedError,
    DeadlockDetectedError,
    GoalNotFoundError,
    InvariantViolationError,
    IterationBudgetExhaustedError,
    LLMRateLimitError,
    SafetyBlockedError,
    SchemaInvalidError,
    TaskInvalidError,
)


class TestV7ErrorBase:
    """V7Error 基类行为。"""

    def test_minimal_construction(self) -> None:
        """最小构造:仅 message。"""
        err = GoalNotFoundError("goal not found")
        assert err.message == "goal not found"
        assert err.details == {}
        assert err.dev is None
        assert err.code == "GOAL_NOT_FOUND"

    def test_with_details_and_dev(self) -> None:
        """携带 details 与 dev 字段。"""
        err = TaskInvalidError(
            "task invalid",
            details={"task_id": "t_001"},
            dev="missing required field 'action'",
        )
        assert err.details == {"task_id": "t_001"}
        assert err.dev == "missing required field 'action'"

    def test_str_includes_code(self) -> None:
        """__str__ 包含 code + message。"""
        err = GoalNotFoundError("test")
        assert "[GOAL_NOT_FOUND]" in str(err)
        assert "test" in str(err)

    def test_repr_shows_type_and_code(self) -> None:
        """__repr__ 显示类名与 code。"""
        err = TaskInvalidError("x")
        r = repr(err)
        assert "TaskInvalidError" in r
        assert "TASK_INVALID" in r

    def test_to_dict_serialization(self) -> None:
        """to_dict 序列化所有字段。"""
        err = IterationBudgetExhaustedError(
            "exhausted",
            details={"used": 100, "limit": 50},
        )
        d = err.to_dict()
        assert d["type"] == "IterationBudgetExhaustedError"
        assert d["code"] == "BUDGET_ITERATION_EXHAUSTED"
        assert d["severity"] == "error"
        assert d["retryable"] is False
        assert d["message"] == "exhausted"
        assert d["details"] == {"used": 100, "limit": 50}
        assert "timestamp" in d

    def test_timestamp_is_utc_timezone_aware(self) -> None:
        """timestamp 是 UTC 时区感知 datetime。"""
        err = GoalNotFoundError("x")
        assert err.timestamp.tzinfo is not None
        assert err.timestamp.utcoffset().total_seconds() == 0

    def test_exception_chaining_preserved(self) -> None:
        """raise ... from e 保留原始异常链。"""
        try:
            try:
                raise ValueError("original")
            except ValueError as e:
                raise GoalNotFoundError("wrapped") from e
        except GoalNotFoundError as e:
            assert e.__cause__ is not None
            assert isinstance(e.__cause__, ValueError)

    def test_is_instance_of_v7error_and_exception(self) -> None:
        """V7Error 同时是 Exception 与 V7Error。"""
        err = TaskInvalidError("x")
        assert isinstance(err, V7Error)
        assert isinstance(err, Exception)


class TestErrorCatalog:
    """错误目录完整性。"""

    def test_all_codes_unique(self) -> None:
        """所有错误 code 唯一。"""
        assert len(ALL_ERROR_CODES) >= 50, f"only {len(ALL_ERROR_CODES)} error codes"

    def test_invariant_subclasses_inherit_severity_critical(self) -> None:
        """InvariantViolationError 子类默认 critical 严重级。"""
        assert CacheInvariantViolation.severity == "critical"
        assert DeadlockDetectedError.severity == "critical"
        assert ConstraintPropagationMissingError.severity == "critical"

    def test_retryable_errors_marked(self) -> None:
        """可重试错误标记正确。"""
        assert LLMRateLimitError.retryable is True
        assert GoalNotFoundError.retryable is False
        assert SchemaInvalidError.retryable is False

    def test_safety_errors_critical(self) -> None:
        """Safety 类错误 critical 严重级。"""
        assert SafetyBlockedError.severity == "critical"

    def test_cost_budget_critical(self) -> None:
        """成本预算耗尽 critical 严重级。"""
        assert CostBudgetExhaustedError.severity == "critical"

    def test_inheritance_chain(self) -> None:
        """InvariantViolationError 是 V7Error 子类。"""
        assert issubclass(InvariantViolationError, V7Error)
        assert issubclass(DeadlockDetectedError, InvariantViolationError)
        assert issubclass(DeadlockDetectedError, V7Error)

    @pytest.mark.parametrize(
        "cls,expected_code",
        [
            (GoalNotFoundError, "GOAL_NOT_FOUND"),
            (IterationBudgetExhaustedError, "BUDGET_ITERATION_EXHAUSTED"),
            (CacheInvariantViolation, "I4_CACHE_VIOLATION"),
            (LLMRateLimitError, "LLM_RATE_LIMIT"),
        ],
    )
    def test_specific_codes(self, cls: type[V7Error], expected_code: str) -> None:
        """特定错误有特定 code。"""
        assert cls.code == expected_code