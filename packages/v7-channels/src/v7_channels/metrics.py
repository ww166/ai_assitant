"""v7 Prometheus 指标导出器(OpenTelemetry Prometheus Exporter)。

生产环境指标命名遵循 Prometheus best practice:
- counter with _total suffix
- histogram with _seconds/_bytes suffix
- gauge with descriptive name
"""

from __future__ import annotations

from opentelemetry import metrics
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.sdk.metrics import MeterProvider

# 初始化全局 MeterProvider(单例)
_meter: metrics.Meter | None = None


def get_meter() -> metrics.Meter:
    """获取全局 Meter(惰性初始化)。"""
    global _meter
    if _meter is None:
        # 简化:不挂 exporter,使用 NoOp reader(由用户在 lifespan 中启动 Prometheus)
        provider = MeterProvider()
        metrics.set_meter_provider(provider)
        _meter = metrics.get_meter("v7")
    return _meter


# 关键 Metrics
def create_metrics() -> dict[str, Any]:
    """创建所有 v7 metrics。"""
    meter = get_meter()
    return {
        # Counters
        "http_requests_total": meter.create_counter(
            "v7.http.requests",
            description="Total HTTP requests",
        ),
        "llm_tokens_total": meter.create_counter(
            "v7.llm.tokens",
            description="Total LLM tokens consumed",
        ),
        "tool_invocations_total": meter.create_counter(
            "v7.tool.invocations",
            description="Total tool invocations",
        ),
        "deadlock_detections_total": meter.create_counter(
            "v7.deadlock.detections",
            description="Total deadlocks detected (T-3)",
        ),
        "supervisor_interventions_total": meter.create_counter(
            "v7.supervisor.interventions",
            description="Total supervisor interventions",
        ),
        "invariant_violations_total": meter.create_counter(
            "v7.invariant.violations",
            description="Total I-1 ~ I-12 invariant violations",
        ),
        "channel_messages_total": meter.create_counter(
            "v7.channel.messages",
            description="Messages sent through channels",
        ),
        "goal_status_total": meter.create_counter(
            "v7.goal.status",
            description="Goal status transitions",
        ),
        # Histograms
        "kernel_loop_duration": meter.create_histogram(
            "v7.kernel.loop.duration",
            unit="s",
            description="KernelLoop cycle duration",
        ),
        "action_duration": meter.create_histogram(
            "v7.action.duration",
            unit="s",
            description="Action execution duration",
        ),
        "http_request_duration": meter.create_histogram(
            "v7.http.request.duration",
            unit="s",
            description="HTTP request duration",
        ),
        # Gauges
        "cost_today_usd": meter.create_up_down_counter(
            "v7.cost.today.usd",
            description="Today's cost in USD (cumulative)",
        ),
        "active_sessions": meter.create_up_down_counter(
            "v7.active.sessions",
            description="Number of active sessions",
        ),
        "cache_hit_rate": meter.create_gauge(
            "v7.cache.hit_rate",
            description="Cache hit rate [0, 1]",
        ),
        "cpu_usage_percent": meter.create_gauge(
            "v7.cpu.usage.percent",
            description="CPU usage percent",
        ),
        "memory_usage_percent": meter.create_gauge(
            "v7.memory.usage.percent",
            description="Memory usage percent",
        ),
    }


__all__ = ["get_meter", "create_metrics"]


# 修复 forward reference
from typing import Any  # noqa: E402
