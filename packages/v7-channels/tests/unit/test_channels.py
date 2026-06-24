"""v7-channels + v7-cli + v7-services(resilience/cost) + v7-benchmarks 综合测试。"""

from __future__ import annotations

import asyncio

import pytest

from v7_channels import (
    CLIChannel,
    Gateway,
    HTTPChannel,
    create_app,  # noqa: F401  (legacy app 来自 v7_channels.http_server)
)
from v7_channels.adapter import ChannelMessage
from v7_services.cost import (
    Blueprint,
    BlueprintRegistry,
    CostTracker,
)
from v7_services.resilience import (
    ChaosEngine,
    FallbackStrategy,
    FMEA,
    FMEAEntry,
    FailureMode,
    RecoveryPlan,
)


# =========================================================================
# Channels
# =========================================================================

class TestCLIChannel:
    @pytest.mark.asyncio
    async def test_connect_disconnect(self) -> None:
        ch = CLIChannel()
        await ch.connect()
        assert await ch.health_check() is True
        await ch.disconnect()
        assert await ch.health_check() is False

    @pytest.mark.asyncio
    async def test_send(self, capsys) -> None:
        ch = CLIChannel()
        await ch.connect()
        await ch.send(ChannelMessage(content="hello"))
        out = capsys.readouterr().out
        assert "hello" in out


class TestHTTPChannel:
    @pytest.mark.asyncio
    async def test_connect(self) -> None:
        ch = HTTPChannel()
        await ch.connect()
        assert await ch.health_check() is True

    @pytest.mark.asyncio
    async def test_send_and_receive(self) -> None:
        ch = HTTPChannel()
        await ch.connect()
        msg = ChannelMessage(content="test")
        await ch.send(msg)

        async def _receive():
            async for m in ch.receive():
                return m
                break  # noqa

        received = await asyncio.wait_for(_receive(), timeout=0.5)
        assert received.content == "test"


class TestGateway:
    def test_register_unregister(self) -> None:
        gw = Gateway()
        ch = CLIChannel()
        gw.register(ch, name="cli1")
        assert "cli1" in gw.list_channels()
        assert gw.unregister("cli1") is True

    def test_session_routing(self) -> None:
        gw = Gateway()
        gw.route_session("session_1", "cli")
        assert gw.get_session_channel("session_1") == "cli"

    @pytest.mark.asyncio
    async def test_route_unknown_channel_raises(self) -> None:
        gw = Gateway()
        with pytest.raises(ValueError, match="not registered"):
            await gw.route(ChannelMessage(content="x"), "nonexistent")


class TestFastAPIApp:
    def test_create_app(self) -> None:
        from v7_channels.http_server import create_legacy_app
        app = create_legacy_app()
        assert app.title == "v7 API (legacy)"
        assert app.version == "7.0.0"

    def test_health_endpoints(self) -> None:
        from fastapi.testclient import TestClient
        from v7_channels.http_server import create_legacy_app

        app = create_legacy_app()
        client = TestClient(app)

        live_resp = client.get("/health/live")
        assert live_resp.status_code == 200
        assert live_resp.json()["status"] == "alive"

        ready_resp = client.get("/health/ready")
        assert ready_resp.status_code == 200
        assert ready_resp.json()["status"] == "ready"

    def test_run_goal_endpoint(self) -> None:
        from fastapi.testclient import TestClient
        from v7_channels.http_server import create_legacy_app

        app = create_legacy_app()
        client = TestClient(app)
        resp = client.post("/v1/run", json={"description": "test goal"})
        assert resp.status_code == 200

    def test_run_goal_validation(self) -> None:
        from fastapi.testclient import TestClient
        from v7_channels.http_server import create_legacy_app

        app = create_legacy_app()
        client = TestClient(app)
        resp = client.post("/v1/run", json={})
        assert resp.status_code == 400


# =========================================================================
# Resilience
# =========================================================================

class TestFMEA:
    def test_compute_rpn(self) -> None:
        fmea = FMEA()
        entry = FMEAEntry(
            failure_mode=FailureMode.LLM_TIMEOUT,
            severity=8,
            occurrence=5,
            detectability=3,
            mitigation="fallback to haiku",
        )
        fmea.add(entry)
        assert entry.rpn == 120  # 8*5*3

    def test_high_risk_threshold(self) -> None:
        fmea = FMEA()
        fmea.add(FMEAEntry(FailureMode.LLM_TIMEOUT, severity=9, occurrence=8, detectability=9))
        fmea.add(FMEAEntry(FailureMode.REDIS_DOWN, severity=2, occurrence=2, detectability=2))
        high = fmea.high_risk(threshold=50)
        assert len(high) == 1


class TestFallbackStrategy:
    @pytest.mark.asyncio
    async def test_primary_succeeds(self) -> None:
        async def primary():
            return "primary_ok"

        fb = FallbackStrategy([lambda: "fb1", lambda: "fb2"])
        result = await fb.execute(primary)
        assert result == "primary_ok"

    @pytest.mark.asyncio
    async def test_fallback_used(self) -> None:
        async def primary():
            raise RuntimeError("primary failed")

        async def fb():
            return "fallback_ok"

        fb_strategy = FallbackStrategy([fb])
        result = await fb_strategy.execute(primary)
        assert result == "fallback_ok"

    @pytest.mark.asyncio
    async def test_all_fail_raises(self) -> None:
        async def primary():
            raise RuntimeError("p")

        async def fb1():
            raise RuntimeError("fb1")

        async def fb2():
            raise RuntimeError("fb2")

        fb_strategy = FallbackStrategy([fb1, fb2])
        with pytest.raises(RuntimeError):
            await fb_strategy.execute(primary)


class TestRecoveryPlan:
    def test_objectives_check_pass(self) -> None:
        plan = RecoveryPlan(name="x", rto_minutes=60, rpo_minutes=30)
        assert plan.check_objectives(actual_recovery_minutes=30, actual_data_loss_minutes=10)

    def test_objectives_check_fail(self) -> None:
        plan = RecoveryPlan(name="x", rto_minutes=60, rpo_minutes=30)
        assert not plan.check_objectives(actual_recovery_minutes=120, actual_data_loss_minutes=10)


class TestChaosEngine:
    @pytest.mark.asyncio
    async def test_network_partition(self) -> None:
        async def slow_service():
            await asyncio.sleep(2.0)
            return "ok"

        with pytest.raises(ConnectionError, match="network partition"):
            await ChaosEngine.inject_network_partition(slow_service, duration_seconds=0.1)

    @pytest.mark.asyncio
    async def test_random_failure(self) -> None:
        async def good_service():
            return "ok"

        # failure_rate=1.0 必失败
        with pytest.raises(RuntimeError, match="random failure"):
            await ChaosEngine.inject_random_failure(good_service, failure_rate=1.0)

    @pytest.mark.asyncio
    async def test_random_failure_zero_rate(self) -> None:
        async def good_service():
            return "ok"

        result = await ChaosEngine.inject_random_failure(good_service, failure_rate=0.0)
        assert result == "ok"


# =========================================================================
# Cost + Blueprints
# =========================================================================

class TestCostTracker:
    def test_record_and_total(self) -> None:
        tracker = CostTracker()
        tracker.record("claude-sonnet-4-6", 100, 200, 0.01)
        tracker.record("claude-sonnet-4-6", 50, 100, 0.005)
        assert tracker.total_cost() == pytest.approx(0.015)
        assert tracker.total_tokens() == 450

    def test_cost_by_model(self) -> None:
        tracker = CostTracker()
        tracker.record("claude-sonnet-4-6", 100, 200, 0.01)
        tracker.record("claude-haiku-4-5", 50, 100, 0.001)
        breakdown = tracker.cost_by_model()
        assert breakdown["claude-sonnet-4-6"] == pytest.approx(0.01)
        assert breakdown["claude-haiku-4-5"] == pytest.approx(0.001)

    def test_budget_check(self) -> None:
        tracker = CostTracker(budget_per_session_usd=1.0)
        tracker.record("m", 100, 100, 0.5)
        assert tracker.is_over_session_budget() is False
        tracker.record("m", 100, 100, 0.6)
        assert tracker.is_over_session_budget() is True


class TestBlueprintRegistry:
    def test_register_and_get(self) -> None:
        reg = BlueprintRegistry()
        bp = Blueprint(
            name="python_project",
            description="Standard Python project layout",
            files={"README.md": "# Project"},
        )
        reg.register(bp)
        assert reg.get("python_project") is bp

    def test_gossip_sync(self) -> None:
        reg1 = BlueprintRegistry()
        reg2 = BlueprintRegistry()
        reg1.register(Blueprint(name="x", description="x"))
        reg1.register(Blueprint(name="y", description="y"))
        reg2.register(Blueprint(name="x", description="x"))  # shared
        reg2.register(Blueprint(name="z", description="z"))  # new

        synced_count = reg2.sync_gossip(reg1)
        assert synced_count == 1  # y was synced
        # reg2 had x already, picked up y from reg1
        assert "y" in reg2._blueprints  # type: ignore[attr-defined]


# =========================================================================
# Benchmarks (smoke test)
# =========================================================================

class TestBenchmarks:
    def test_benchmarks_module_importable(self) -> None:
        import v7_benchmarks

        assert v7_benchmarks.__version__ == "7.0.0"