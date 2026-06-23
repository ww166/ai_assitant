"""12 条不变量测试。"""

from __future__ import annotations

import pytest

from v7_core.kernel.invariants import (
    assert_i1_text_only,
    assert_i2_observation_exists,
    assert_i3_replayable,
    assert_i4_cache_safe,
    assert_i5_adapter_protocol,
    assert_i6_otel_traced,
    assert_i7_structured_error,
    assert_i8_requirement_consistent,
    assert_i9_task_live,
    assert_i10_deadlock_free,
    assert_i11_race_safe,
    assert_i12_propagation_triggered,
)
from v7_core.kernel.state import KernelState
from v7_core.primitives import (
    Criterion,
    Constraint,
    Goal,
    Observation,
)
from v7_shared.errors_catalog import (
    CacheInvariantViolation,
    ConstraintPropagationMissingError,
    DeadlockDetectedError,
    I1TextOnlyViolationError,
    I2ObservationMissingError,
    I3ReplayabilityViolationError,
    I5AdapterViolationError,
    I6OTelViolationError,
    I7StructuredErrorViolation,
    RaceConditionError,
    RequirementInconsistencyError,
    TaskLivenessViolationError,
)
from v7_shared.ids import generate_id


# =========================================================================
# I-1
# =========================================================================

class TestI1:
    def test_bytes_blocked(self) -> None:
        with pytest.raises(I1TextOnlyViolationError, match="bytes not allowed"):
            assert_i1_text_only(b"hello")

    def test_str_allowed(self) -> None:
        assert_i1_text_only("hello")  # no raise


# =========================================================================
# I-2
# =========================================================================

class TestI2:
    def test_no_observation_raises(self) -> None:
        obs = []
        with pytest.raises(I2ObservationMissingError):
            assert_i2_observation_exists("action_1", obs)

    def test_with_observation_passes(self) -> None:
        oid = generate_id("obs")
        aid = generate_id("action")
        obs = [Observation(id=oid, action_id=aid, plan_step_id="s1", raw="x")]
        assert_i2_observation_exists(aid, obs)


# =========================================================================
# I-3
# =========================================================================

class TestI3:
    def test_no_checkpoint_raises(self) -> None:
        state = _make_state()
        with pytest.raises(I3ReplayabilityViolationError):
            assert_i3_replayable(state)


def _make_state(checkpoint_id: str | None = None) -> KernelState:
    return KernelState(
        goal=Goal(
            id=generate_id("goal"),
            description="x",
            success_criteria=[Criterion(description="test")],
        ),
        last_checkpoint_id=checkpoint_id,
    )


# =========================================================================
# I-4
# =========================================================================

class TestI4:
    def test_first_message_must_be_system(self) -> None:
        msgs = [{"role": "user", "content": "hi"}]
        with pytest.raises(CacheInvariantViolation, match="first message must be system"):
            assert_i4_cache_safe(msgs)

    def test_alternation_violated(self) -> None:
        msgs = [
            {"role": "system", "content": "x"},
            {"role": "user", "content": "a"},
            {"role": "user", "content": "b"},  # consecutive
        ]
        with pytest.raises(CacheInvariantViolation, match="consecutive user"):
            assert_i4_cache_safe(msgs)

    def test_hash_consistency(self) -> None:
        msgs = [{"role": "system", "content": "test"}]
        h1 = assert_i4_cache_safe(msgs)
        h2 = assert_i4_cache_safe(msgs, expected_system_hash=h1)
        assert h1 == h2
        assert len(h1) == 64  # SHA-256 hex

    def test_hash_mismatch_raises(self) -> None:
        msgs = [{"role": "system", "content": "x"}]
        with pytest.raises(CacheInvariantViolation, match="hash changed"):
            assert_i4_cache_safe(msgs, expected_system_hash="wrong_hash")

    def test_alternation_ok(self) -> None:
        msgs = [
            {"role": "system", "content": "x"},
            {"role": "user", "content": "a"},
            {"role": "assistant", "content": "b"},
            {"role": "user", "content": "c"},
        ]
        assert_i4_cache_safe(msgs)  # no raise


# =========================================================================
# I-5
# =========================================================================

class TestI5:
    def test_missing_method_raises(self) -> None:
        class Incomplete:
            def setup(self) -> None:
                pass
            # missing save, load, delete

        with pytest.raises(I5AdapterViolationError, match="PersistenceAdapter"):
            assert_i5_adapter_protocol(Incomplete(), protocol_name="PersistenceAdapter")

    def test_complete_passes(self) -> None:
        class Complete:
            def setup(self) -> None:
                pass
            def save(self, k: str, v: object) -> None:
                pass
            def load(self, k: str) -> object | None:
                return None
            def delete(self, k: str) -> None:
                pass

        assert_i5_adapter_protocol(Complete(), protocol_name="PersistenceAdapter")


# =========================================================================
# I-6
# =========================================================================

class TestI6:
    def test_no_span_raises(self) -> None:
        with pytest.raises(I6OTelViolationError):
            assert_i6_otel_traced("op_1", span_id=None)

    def test_with_span_ok(self) -> None:
        assert_i6_otel_traced("op_1", span_id="abc123")


# =========================================================================
# I-7
# =========================================================================

class TestI7:
    def test_plain_exception_raises(self) -> None:
        with pytest.raises(I7StructuredErrorViolation):
            assert_i7_structured_error(ValueError("plain"))

    def test_v7_error_passes(self) -> None:
        from v7_shared.errors_catalog import GoalNotFoundError
        assert_i7_structured_error(GoalNotFoundError("test"))


# =========================================================================
# I-8
# =========================================================================

class TestI8:
    def test_duplicate_constraint_raises(self) -> None:
        cid = generate_id("constraint")
        c1 = Constraint(id=cid, description="x")
        c2 = Constraint(id=cid, description="y")
        with pytest.raises(RequirementInconsistencyError):
            assert_i8_requirement_consistent([c1, c2])

    def test_unique_constraints_ok(self) -> None:
        c1 = Constraint(id=generate_id("constraint"), description="x")
        c2 = Constraint(id=generate_id("constraint"), description="y")
        assert_i8_requirement_consistent([c1, c2])


# =========================================================================
# I-9
# =========================================================================

class TestI9:
    def test_idle_task_raises(self) -> None:
        from datetime import datetime, timedelta

        state = _make_state()
        state.started_at = datetime.utcnow() - timedelta(seconds=400)
        state.iterations_used = 0
        with pytest.raises(TaskLivenessViolationError):
            assert_i9_task_live(state, max_idle_seconds=300)

    def test_progressed_task_ok(self) -> None:
        from datetime import datetime, timedelta

        state = _make_state()
        state.started_at = datetime.utcnow() - timedelta(seconds=400)
        state.iterations_used = 1
        assert_i9_task_live(state, max_idle_seconds=300)


# =========================================================================
# I-10
# =========================================================================

class TestI10:
    def test_no_cycle_passes(self) -> None:
        wfg = {"A": ["B"], "B": ["C"], "C": []}
        assert_i10_deadlock_free(wfg)

    def test_cycle_raises(self) -> None:
        wfg = {"A": ["B"], "B": ["C"], "C": ["A"]}
        with pytest.raises(DeadlockDetectedError, match="cycle detected"):
            assert_i10_deadlock_free(wfg)

    def test_self_loop_detected(self) -> None:
        wfg = {"A": ["A"]}
        with pytest.raises(DeadlockDetectedError):
            assert_i10_deadlock_free(wfg)


# =========================================================================
# I-11
# =========================================================================

class TestI11:
    def test_single_holder_ok(self) -> None:
        assert_i11_race_safe({"R1": ["A"]})

    def test_multi_holder_raises(self) -> None:
        with pytest.raises(RaceConditionError, match="held by multiple"):
            assert_i11_race_safe({"R1": ["A", "B"]})

    def test_no_holders_ok(self) -> None:
        assert_i11_race_safe({"R1": [], "R2": []})

    def test_same_holder_multiple_acquires_ok(self) -> None:
        """同一 holder 多次 acquire 同一资源合法。"""
        assert_i11_race_safe({"R1": ["A", "A"]})


# =========================================================================
# I-12
# =========================================================================

class TestI12:
    def test_belief_updated_without_propagation_raises(self) -> None:
        with pytest.raises(ConstraintPropagationMissingError):
            assert_i12_propagation_triggered(belief_updated=True, propagation_invoked=False)

    def test_belief_updated_with_propagation_ok(self) -> None:
        assert_i12_propagation_triggered(belief_updated=True, propagation_invoked=True)

    def test_no_belief_update_ok(self) -> None:
        assert_i12_propagation_triggered(belief_updated=False, propagation_invoked=False)