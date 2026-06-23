"""v7-cognition 综合测试(Memory + Constraint + Belief + Intent)。"""

from __future__ import annotations

import pytest

from v7_cognition.belief import BeliefStore, bayesian_update, is_contradicting
from v7_cognition.constraint import (
    ConstraintGraph,
    ConstraintPropagator,
    DriftDetector,
    EdgeRelation,
)
from v7_cognition.intent import IntentCategory, IntentParser, Sentiment
from v7_cognition.memory import (
    L0Conversation,
    L1Session,
    L2Project,
    L3Individual,
    L4Company,
    L5Domain,
    MemoryExtractor,
    MemoryLayerId,
    make_memory_item,
)
from v7_core.primitives import (
    Belief,
    BeliefSource,
    Constraint,
    ConstraintType,
    Observation,
)
from v7_shared.ids import generate_id


# =========================================================================
# Memory Layers
# =========================================================================

class TestMemoryLayers:
    """6 层记忆测试。"""

    @pytest.mark.asyncio
    async def test_l0_conversation(self) -> None:
        """L0 会话层。"""
        layer = L0Conversation()
        assert layer.layer_id == MemoryLayerId.L0_CONVERSATION
        item = make_memory_item("hello", "L0")
        await layer.add(item)
        assert len(layer.items) == 1

    @pytest.mark.asyncio
    async def test_all_6_layers(self) -> None:
        """6 层全部可创建。"""
        layers = [
            L0Conversation(),
            L1Session(),
            L2Project(),
            L3Individual(),
            L4Company(),
            L5Domain(),
        ]
        assert len(layers) == 6
        assert all(layer.layer_id is not None for layer in layers)

    @pytest.mark.asyncio
    async def test_layer_search(self) -> None:
        """关键词搜索。"""
        layer = L0Conversation()
        await layer.add(make_memory_item("Python is great", "L0"))
        await layer.add(make_memory_item("Rust is fast", "L0"))
        results = await layer.search("python")
        assert len(results) == 1
        assert "Python" in results[0].content

    @pytest.mark.asyncio
    async def test_layer_archive_expired(self) -> None:
        """归档过期 items。"""
        from datetime import datetime, timedelta

        layer = L0Conversation()
        item = make_memory_item("old", "L0")
        item.expires_at = datetime.utcnow() - timedelta(days=1)
        await layer.add(item)
        expired = await layer.archive_expired()
        assert len(expired) == 1
        assert len(layer.items) == 0

    @pytest.mark.asyncio
    async def test_layer_decay_importance(self) -> None:
        """importance 衰减。"""
        layer = L0Conversation()
        item = make_memory_item("test", "L0", importance=1.0)
        await layer.add(item)
        # 1 年后
        from datetime import timedelta

        item.last_access_at = item.last_access_at - timedelta(days=365)
        decayed = await layer.decay_importance(item)
        assert decayed.importance < 1.0


class TestMemoryExtractor:
    """Memory Extractor 测试。"""

    @pytest.mark.asyncio
    async def test_extract_preference_to_l3(self) -> None:
        """偏好类提取到 L3。"""
        extractor = MemoryExtractor()
        items = await extractor.extract("I prefer Python for backend")
        assert items[0].layer == "L3"
        assert items[0].importance >= 0.7

    @pytest.mark.asyncio
    async def test_extract_fact_to_default(self) -> None:
        """事实类提取到默认层。"""
        extractor = MemoryExtractor()
        items = await extractor.extract("Python is a programming language")
        assert items[0].layer == "L0"


# =========================================================================
# Constraint Graph
# =========================================================================

class TestConstraintGraph:
    """ConstraintGraph 测试。"""

    @pytest.mark.asyncio
    async def test_add_node(self) -> None:
        g = ConstraintGraph()
        c = Constraint(id=generate_id("constraint"), description="x")
        await g.add_node(c)
        assert g.node_count == 1

    @pytest.mark.asyncio
    async def test_add_edge(self) -> None:
        g = ConstraintGraph()
        a = Constraint(id=generate_id("constraint"), description="a")
        b = Constraint(id=generate_id("constraint"), description="b")
        await g.add_node(a)
        await g.add_node(b)
        await g.add_edge(a.id, b.id, EdgeRelation.DEPENDS_ON)
        assert g.edge_count == 1
        deps = await g.depends_on(a.id)
        assert b.id in deps

    @pytest.mark.asyncio
    async def test_four_relations(self) -> None:
        """4 种边关系。"""
        g = ConstraintGraph()
        for _ in range(5):
            c = Constraint(id=generate_id("constraint"), description="x")
            await g.add_node(c)

        edges = [
            (EdgeRelation.DEPENDS_ON, "d"),
            (EdgeRelation.IMPLIES, "i"),
            (EdgeRelation.CONFLICTS_WITH, "c"),
            (EdgeRelation.REFINES, "r"),
            (EdgeRelation.SUPERSEDES, "s"),
        ]
        nodes = list(g._nodes.keys())  # type: ignore[attr-defined]
        for i, (rel, _) in enumerate(edges):
            await g.add_edge(nodes[i], nodes[(i + 1) % len(nodes)], rel)
        assert g.edge_count == 5

    @pytest.mark.asyncio
    async def test_conflicts_with_bidirectional(self) -> None:
        """conflicts_with 双向。"""
        g = ConstraintGraph()
        a = Constraint(id=generate_id("constraint"), description="a")
        b = Constraint(id=generate_id("constraint"), description="b")
        await g.add_node(a)
        await g.add_node(b)
        await g.add_edge(a.id, b.id, EdgeRelation.CONFLICTS_WITH)
        conflicts_a = await g.conflicts_with(a.id)
        conflicts_b = await g.conflicts_with(b.id)
        assert b.id in conflicts_a
        assert a.id in conflicts_b


class TestDriftDetector:
    """DriftDetector 测试。"""

    @pytest.mark.asyncio
    async def test_detect_contradiction(self) -> None:
        g = ConstraintGraph()
        existing = Constraint(
            id=generate_id("constraint"),
            description="always use Python for code",
            type=ConstraintType.NON_FUNCTIONAL,
        )
        await g.add_node(existing)

        detector = DriftDetector(g)
        new = Constraint(
            id=generate_id("constraint"),
            description="never use Python for code",
            type=ConstraintType.NON_FUNCTIONAL,
        )
        violations = await detector.detect(new)
        assert len(violations) >= 1
        assert any(v.kind == "contradiction" for v in violations)


class TestConstraintPropagator:
    """Propagator 测试(I-12)。"""

    @pytest.mark.asyncio
    async def test_propagate_to_dependents(self) -> None:
        g = ConstraintGraph()
        a = Constraint(id=generate_id("constraint"), description="a")
        b = Constraint(id=generate_id("constraint"), description="b")
        await g.add_node(a)
        await g.add_node(b)
        await g.add_edge(b.id, a.id, EdgeRelation.DEPENDS_ON)

        propagator = ConstraintPropagator(g)
        events = await propagator.propagate(a.id)
        assert len(events) >= 1
        # b 依赖 a,a 更新后 b 应被触发
        assert any(e.constraint_id == b.id for e in events)


# =========================================================================
# Bayesian Belief
# =========================================================================

class TestBayesian:
    """Bayesian 更新测试。"""

    def test_positive_evidence_increases_confidence(self) -> None:
        b = Belief(
            id=generate_id("belief"),
            claim="x",
            confidence=0.5,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        obs = Observation(
            id=generate_id("obs"),
            action_id=generate_id("action"),
            plan_step_id="s1",
            raw="supportive evidence",
            confidence=0.9,
        )
        updated = bayesian_update(b, obs, likelihood_ratio=10.0)
        assert updated.confidence > 0.5

    def test_negative_evidence_decreases_confidence(self) -> None:
        b = Belief(
            id=generate_id("belief"),
            claim="x",
            confidence=0.5,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        obs = Observation(
            id=generate_id("obs"),
            action_id=generate_id("action"),
            plan_step_id="s1",
            raw="contradicting",
            confidence=0.9,
        )
        updated = bayesian_update(b, obs, likelihood_ratio=0.1)
        assert updated.confidence < 0.5

    def test_confidence_bounded(self) -> None:
        """confidence 永远在 [0.001, 0.999]。"""
        for lr in [0.001, 100.0, 1e10, 1e-10]:
            b = Belief(
                id=generate_id("belief"),
                claim="x",
                confidence=0.5,
                source=BeliefSource(kind="user_stated"),
                provenance="user",
            )
            obs = Observation(
                id=generate_id("obs"),
                action_id=generate_id("action"),
                plan_step_id="s1",
                raw="x",
            )
            updated = bayesian_update(b, obs, lr)
            assert 0.001 <= updated.confidence <= 0.999

    def test_contradiction_detection(self) -> None:
        b1 = Belief(
            id=generate_id("belief"),
            claim="Python is the best language",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        b2 = Belief(
            id=generate_id("belief"),
            claim="Python is never the best language",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        assert is_contradicting(b1, b2)


class TestBeliefStore:
    """BeliefStore 测试。"""

    @pytest.mark.asyncio
    async def test_add_and_get(self) -> None:
        store = BeliefStore()
        b = Belief(
            id=generate_id("belief"),
            claim="x",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        await store.add(b)
        loaded = await store.get(b.id)
        assert loaded is not None

    @pytest.mark.asyncio
    async def test_bayesian_update_via_store(self) -> None:
        store = BeliefStore()
        b = Belief(
            id=generate_id("belief"),
            claim="x",
            confidence=0.5,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        await store.add(b)
        obs = Observation(
            id=generate_id("obs"),
            action_id=generate_id("action"),
            plan_step_id="s1",
            raw="x",
        )
        updated = await store.update(b.id, obs, likelihood_ratio=10.0)
        assert updated.confidence > 0.5

    @pytest.mark.asyncio
    async def test_search_by_keyword(self) -> None:
        store = BeliefStore()
        b1 = Belief(
            id=generate_id("belief"),
            claim="Python is great",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        b2 = Belief(
            id=generate_id("belief"),
            claim="Rust is fast",
            confidence=0.8,
            source=BeliefSource(kind="user_stated"),
            provenance="user",
        )
        await store.add(b1)
        await store.add(b2)
        results = await store.search_by_keyword("python")
        assert len(results) == 1
        assert "Python" in results[0].claim


# =========================================================================
# Intent Parser
# =========================================================================

class TestIntentParser:
    """Intent Parser 测试。"""

    def test_command_intent(self) -> None:
        parser = IntentParser()
        i = parser.parse("Please write a hello world function")
        assert i.category == IntentCategory.COMMAND

    def test_query_intent(self) -> None:
        parser = IntentParser()
        i = parser.parse("What is Python?")
        assert i.category == IntentCategory.QUERY

    def test_positive_sentiment(self) -> None:
        parser = IntentParser()
        i = parser.parse("Thanks, that's great!")
        assert i.sentiment == Sentiment.POSITIVE

    def test_negative_sentiment(self) -> None:
        parser = IntentParser()
        i = parser.parse("This is bad and broken")
        assert i.sentiment == Sentiment.NEGATIVE

    def test_frustrated_sentiment(self) -> None:
        parser = IntentParser()
        i = parser.parse("Why is this still useless?")
        assert i.sentiment == Sentiment.FRUSTRATED

    def test_neutral_sentiment(self) -> None:
        parser = IntentParser()
        i = parser.parse("hello world")
        assert i.sentiment == Sentiment.NEUTRAL