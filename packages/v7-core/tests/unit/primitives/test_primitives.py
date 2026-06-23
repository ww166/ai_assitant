"""8 原语 + Contract 测试。"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from v7_core.primitives import (
    Action,
    ActionStatus,
    ActionType,
    Belief,
    BeliefSource,
    Constraint,
    ConstraintScope,
    ConstraintState,
    ConstraintType,
    Contract,
    ContractStatus,
    Criterion,
    Goal,
    GoalStatus,
    Observation,
    Plan,
    PlanStep,
    PlanStepStatus,
    Request,
    RequestStatus,
    RiskLevel,
    Value,
    ValueRecommendation,
)
from v7_shared.ids import generate_id


# =========================================================================
# Goal
# =========================================================================

class TestGoal:
    """Goal 原语测试。"""

    def test_minimal_goal(self) -> None:
        """最小 Goal。"""
        g = Goal(
            id=generate_id("goal"),
            description="test goal",
            success_criteria=[Criterion(description="done")],
        )
        assert g.status == GoalStatus.PENDING
        assert g.priority == 0.5

    def test_invalid_confidence_priority_raises(self) -> None:
        """priority 越界报错。"""
        with pytest.raises(ValidationError):
            Goal(
                id=generate_id("goal"),
                description="x",
                success_criteria=[Criterion(description="x")],
                priority=2.0,
            )

    def test_empty_success_criteria_raises(self) -> None:
        """空 success_criteria 报错。"""
        with pytest.raises(ValidationError):
            Goal(
                id=generate_id("goal"),
                description="x",
                success_criteria=[],
            )

    def test_budget_exhaustion(self) -> None:
        """预算耗尽检查。"""
        g = Goal(
            id=generate_id("goal"),
            description="x",
            success_criteria=[Criterion(description="x")],
            cost_budget_usd=10.0,
            iteration_budget=5,
        )
        assert g.is_budget_exhausted(used_cost=5.0, used_iterations=3) is False
        assert g.is_budget_exhausted(used_cost=10.0, used_iterations=3) is True
        assert g.is_budget_exhausted(used_cost=5.0, used_iterations=5) is True


# =========================================================================
# Plan
# =========================================================================

class TestPlan:
    """Plan + PlanStep 测试。"""

    def _make_step(self, sid: str, deps: list[str] | None = None) -> PlanStep:
        return PlanStep(
            id=sid,
            plan_id="plan_1",
            name=f"step-{sid}",
            description=f"description {sid}",
            depends_on=deps or [],
        )

    def test_minimal_plan(self) -> None:
        """最小 Plan。"""
        p = Plan(
            id="plan_1",
            goal_id=generate_id("goal"),
            steps=[self._make_step("s1")],
            description="test plan",
        )
        assert p.status == "drafted"
        assert len(p.ready_steps()) == 1

    def test_ready_steps_with_dependencies(self) -> None:
        """DAG 依赖。"""
        s1 = self._make_step("s1")
        s2 = self._make_step("s2", deps=["s1"])
        s3 = self._make_step("s3", deps=["s1", "s2"])
        p = Plan(
            id="plan_1",
            goal_id=generate_id("goal"),
            steps=[s1, s2, s3],
            description="",
        )
        # 初始只有 s1 ready
        assert [s.id for s in p.ready_steps()] == ["s1"]

    def test_ready_steps_after_completion(self) -> None:
        """完成 s1 后 s2 ready。"""
        s1 = self._make_step("s1")
        s2 = self._make_step("s2", deps=["s1"])
        s1.status = PlanStepStatus.COMPLETED
        p = Plan(
            id="plan_1",
            goal_id=generate_id("goal"),
            steps=[s1, s2],
            description="",
        )
        assert [s.id for s in p.ready_steps()] == ["s2"]


# =========================================================================
# Action
# =========================================================================

class TestAction:
    """Action 测试。"""

    def test_action_default_status(self) -> None:
        """默认 PENDING。"""
        a = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=generate_id("goal"),
            type=ActionType.TOOL_CALL,
            specification={"tool": "Read"},
            risk_level=RiskLevel.READ,
        )
        assert a.status == ActionStatus.PENDING

    def test_action_with_cost(self) -> None:
        """带 cost + tokens。"""
        a = Action(
            id=generate_id("action"),
            plan_step_id="s1",
            goal_id=generate_id("goal"),
            type=ActionType.TOOL_CALL,
            specification={"tool": "Bash"},
            risk_level=RiskLevel.LOCAL_WRITE,
            cost_usd=0.05,
            tokens_in=100,
            tokens_out=200,
        )
        assert a.cost_usd == 0.05
        assert a.tokens_in == 100


# =========================================================================
# Observation
# =========================================================================

class TestObservation:
    """Observation 测试(I-2:每 Action 必有 Observation)。"""

    def test_minimal_observation(self) -> None:
        obs = Observation(
            id=generate_id("obs"),
            action_id=generate_id("action"),
            plan_step_id="s1",
            raw="result",
            interpretation="ok",
        )
        assert obs.confidence == 1.0
        assert obs.matched_expectation is True

    def test_observation_with_belief_updates(self) -> None:
        """带 belief_updates(I-12 触发点)。"""
        obs = Observation(
            id=generate_id("obs"),
            action_id=generate_id("action"),
            plan_step_id="s1",
            raw="x",
            belief_updates=[generate_id("belief")],
            affected_constraints=[generate_id("constraint")],
        )
        assert len(obs.belief_updates) == 1
        assert len(obs.affected_constraints) == 1


# =========================================================================
# Belief
# =========================================================================

class TestBelief:
    """Belief 测试(Bayesian confidence + provenance)。"""

    def test_minimal_belief(self) -> None:
        b = Belief(
            id=generate_id("belief"),
            claim="Python is great",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        assert b.confidence == 0.8
        assert b.provenance == "user"

    def test_invalid_confidence_raises(self) -> None:
        with pytest.raises(ValidationError):
            Belief(
                id=generate_id("belief"),
                claim="x",
                confidence=1.5,  # > 1
                source=BeliefSource(kind="user_stated"),
                provenance="user",
            )

    def test_contradiction_chain(self) -> None:
        """矛盾链。"""
        b1 = Belief(
            id=generate_id("belief"),
            claim="Python",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
            contradicted_by=[generate_id("belief")],
        )
        assert len(b1.contradicted_by) == 1


# =========================================================================
# Value
# =========================================================================

class TestValue:
    """Value 测试(Critic 评估)。"""

    def test_value_creation(self) -> None:
        v = Value(
            id=generate_id("value"),
            metric="progress",
            score=0.5,
            confidence=0.9,
            recommendation=ValueRecommendation.CONTINUE,
        )
        assert v.score == 0.5
        assert v.recommendation == ValueRecommendation.CONTINUE

    def test_value_score_range(self) -> None:
        with pytest.raises(ValidationError):
            Value(
                id=generate_id("value"),
                metric="x",
                score=2.0,  # out of [-1, 1]
            )


# =========================================================================
# Request
# =========================================================================

class TestRequest:
    """Request 测试。"""

    def test_minimal_request(self) -> None:
        r = Request(
            id=generate_id("request"),
            session_id=generate_id("session"),
            raw_text="hello",
        )
        assert r.status == RequestStatus.PENDING
        assert r.channel == "cli"

    def test_empty_text_raises(self) -> None:
        with pytest.raises(ValidationError):
            Request(
                id=generate_id("request"),
                session_id=generate_id("session"),
                raw_text="",
            )


# =========================================================================
# Constraint
# =========================================================================

class TestConstraint:
    """Constraint 测试。"""

    def test_minimal_constraint(self) -> None:
        c = Constraint(
            id=generate_id("constraint"),
            description="Must use Python",
        )
        assert c.state == ConstraintState.DECLARED
        assert c.type == ConstraintType.NON_FUNCTIONAL

    def test_safety_constraint(self) -> None:
        """Safety 类型。"""
        c = Constraint(
            id=generate_id("constraint"),
            description="no destructive ops",
            type=ConstraintType.SAFETY,
            scope=ConstraintScope.GLOBAL,
        )
        assert c.type == ConstraintType.SAFETY
        assert c.scope == ConstraintScope.GLOBAL

    def test_constraint_dependency_chain(self) -> None:
        c1 = Constraint(
            id=generate_id("constraint"),
            description="c1",
            depends_on=[generate_id("constraint")],
        )
        assert len(c1.depends_on) == 1


# =========================================================================
# Contract
# =========================================================================

class TestContract:
    """Contract 测试(多 Agent 承诺)。"""

    def test_contract_proposed_default(self) -> None:
        c = Contract(
            id=generate_id("contract"),
            issuer=generate_id("agent"),
            contractor=generate_id("agent"),
            task_description="write tests",
        )
        assert c.status == ContractStatus.PROPOSED

    def test_contract_accepted_transition(self) -> None:
        """Contract 状态转换。"""
        c = Contract(
            id=generate_id("contract"),
            issuer=generate_id("agent"),
            contractor=generate_id("agent"),
            task_description="x",
        )
        c.status = ContractStatus.ACCEPTED
        c.accepted_at = c.created_at
        assert c.status == ContractStatus.ACCEPTED