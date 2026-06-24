"""v7 metrics — Prometheus metrics via the official ``prometheus_client``.

The metrics are exposed through the FastAPI ``/metrics`` endpoint in the
standard Prometheus exposition format, so the existing ``ServiceMonitor``
(``ops/prometheus/servicemonitor.yaml``) can scrape the application
without any extra sidecar or port.

Naming follows Prometheus best practice:
- Counter name ends with ``_total``
- Histogram name ends with ``_seconds`` / ``_bytes``
- Gauge has a descriptive noun

OpenTelemetry tracing is configured separately via
``v7_infra.observability.setup_telemetry`` and is independent of these
metrics — the two systems are not mixed.
"""

from __future__ import annotations

import os
import time
from typing import Any

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)


# ---------------------------------------------------------------------------
# Histogram bucket boundaries
# ---------------------------------------------------------------------------
# The SLO is P99 < 30s for HTTP request duration.  prometheus_client's
# default Histogram buckets stop at 10s, so a 25s regression lands in the
# +Inf bucket and histogram_quantile(0.99, ...) returns 10s — the SLO is
# unenforceable.  We define explicit buckets covering 0 → 60s with fine
# granularity around the 30s threshold so the SLO is computed correctly.

HTTP_DURATION_BUCKETS_SECONDS: tuple[float, ...] = (
    0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5,
    1.0, 2.5, 5.0, 10.0, 20.0, 30.0, 45.0, 60.0,
)

# Kernel loop / action duration (sub-second SLO territory)
LOOP_DURATION_BUCKETS_SECONDS: tuple[float, ...] = (
    0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0,
)


# ---------------------------------------------------------------------------
# Module-level state
# ---------------------------------------------------------------------------
_registry: CollectorRegistry = CollectorRegistry()
_metrics: dict[str, Any] = {}
_process_start_time_s: float = time.time()


# ---------------------------------------------------------------------------
# Initialization
# ---------------------------------------------------------------------------
def setup_metrics(
    registry: CollectorRegistry | None = None,
    process_start_time: float | None = None,
) -> CollectorRegistry:
    """Initialise the metric registry and create all instruments.

    Idempotent: calling twice returns the same registry.  Tests may pass
    their own ``CollectorRegistry`` to keep metric state isolated.
    """
    global _registry, _metrics, _process_start_time_s

    if registry is not None:
        _registry = registry

    if process_start_time is not None:
        _process_start_time_s = process_time_to_walltime(process_start_time)

    if not _metrics:
        _metrics = _create_all(_registry)

    # The start-time gauge is set once at startup and is static thereafter,
    # but the ApplicationStart event can be re-emitted (e.g. on hot reload)
    # so we set it here idempotently.
    _metrics["start_time_seconds"].set(_process_start_time_s)

    return _registry


def process_time_to_walltime(t: float) -> float:
    """Return ``t`` unchanged — exposed for tests that want a fixed value."""
    return t


def get_registry() -> CollectorRegistry:
    """Return the registry used by the ``/metrics`` endpoint."""
    return _registry


def get_metrics() -> dict[str, Any]:
    """Return the dict of all created metric instruments.

    Callers observe metrics via the standard ``prometheus_client`` API,
    e.g. ``metrics["http_requests_total"].labels(status="200").inc()`` for
    labelled counters, or ``metrics["http_request_duration"].labels(...).observe(0.012)``
    for histograms.  When a metric is created with no labels, ``.labels(...)``
    is implicit — see the call-site examples in the docstrings.
    """
    return _metrics


# ---------------------------------------------------------------------------
# Metric factory
# ---------------------------------------------------------------------------
def _create_all(registry: CollectorRegistry) -> dict[str, Any]:
    """Create all v7 metric instruments in ``registry``."""
    return {
        # --- Counters (require `_total` suffix) ---
        # Use ``labels()`` to attach status/endpoint/method dimensions at
        # observation time:
        #     http_requests_total.labels(status="200", endpoint="/v1/run", method="POST").inc()
        "http_requests_total": Counter(
            "v7_http_requests_total",
            "Total HTTP requests, labelled by status, endpoint, method",
            ["status", "endpoint", "method"],
            registry=registry,
        ),
        "llm_tokens_total": Counter(
            "v7_llm_tokens_total",
            "Total LLM tokens consumed, labelled by model",
            ["model"],
            registry=registry,
        ),
        "llm_cost_usd_total": Counter(
            "v7_llm_cost_usd_total",
            "Cumulative LLM cost in USD, labelled by model",
            ["model"],
            registry=registry,
        ),
        "tool_invocations_total": Counter(
            "v7_tool_invocations_total",
            "Total tool invocations",
            ["tool", "outcome"],
            registry=registry,
        ),
        "deadlock_detections_total": Counter(
            "v7_deadlock_detections_total",
            "Total deadlocks detected (T-3)",
            ["agent_id"],
            registry=registry,
        ),
        "supervisor_interventions_total": Counter(
            "v7_supervisor_interventions_total",
            "Total supervisor interventions",
            ["reason"],
            registry=registry,
        ),
        "invariant_violations_total": Counter(
            "v7_invariant_violations_total",
            "Total I-1 ~ I-12 invariant violations",
            ["invariant_id"],
            registry=registry,
        ),
        "channel_messages_total": Counter(
            "v7_channel_messages_total",
            "Messages sent through channels",
            ["channel", "direction"],
            registry=registry,
        ),
        "goal_status_total": Counter(
            "v7_goal_status_total",
            "Goal status transitions",
            ["from_status", "to_status"],
            registry=registry,
        ),
        # --- Histograms (require `_seconds` / `_bytes` suffix) ---
        # Buckets are set explicitly to cover the SLO range.
        "kernel_loop_duration": Histogram(
            "v7_kernel_loop_duration_seconds",
            "KernelLoop cycle duration in seconds",
            ["loop_state"],
            buckets=LOOP_DURATION_BUCKETS_SECONDS,
            registry=registry,
        ),
        "action_duration": Histogram(
            "v7_action_duration_seconds",
            "Action execution duration in seconds",
            ["action_type", "outcome"],
            buckets=LOOP_DURATION_BUCKETS_SECONDS,
            registry=registry,
        ),
        "http_request_duration": Histogram(
            "v7_http_request_duration_seconds",
            "HTTP request duration in seconds, labelled by endpoint/method/status",
            ["endpoint", "method", "status"],
            buckets=HTTP_DURATION_BUCKETS_SECONDS,
            registry=registry,
        ),
        # --- Gauges ---
        "cost_today_usd": Gauge(
            "v7_cost_today_usd",
            "Today's cost in USD — the application resets this at midnight UTC",
            registry=registry,
        ),
        "active_sessions": Gauge(
            "v7_active_sessions",
            "Number of active sessions",
            registry=registry,
        ),
        "cache_hit_rate": Gauge(
            "v7_cache_hit_rate",
            "Cache hit rate in [0, 1]",
            registry=registry,
        ),
        "cpu_usage_percent": Gauge(
            "v7_cpu_usage_percent",
            "CPU usage percent",
            registry=registry,
        ),
        "memory_usage_percent": Gauge(
            "v7_memory_usage_percent",
            "Memory usage percent",
            registry=registry,
        ),
        "start_time_seconds": Gauge(
            "v7_start_time_seconds",
            "Process start time in Unix epoch seconds",
            registry=registry,
        ),
    }


# ---------------------------------------------------------------------------
# Exposition helpers
# ---------------------------------------------------------------------------
def render_metrics() -> tuple[bytes, str]:
    """Return the current snapshot of the metric registry as ``(body, content_type)``.

    Suitable for use in a FastAPI route:
        @app.get("/metrics")
        def metrics():
            body, ctype = render_metrics()
            return Response(content=body, media_type=ctype)
    """
    return generate_latest(_registry), CONTENT_TYPE_LATEST


# ---------------------------------------------------------------------------
# Module initialisation
# ---------------------------------------------------------------------------
# Eager-init at import time so the registry is never empty.  The start time
# is captured at import; tests that need a fixed value should call
# ``setup_metrics(process_start_time=...)``.
setup_metrics()


__all__ = [
    "HTTP_DURATION_BUCKETS_SECONDS",
    "LOOP_DURATION_BUCKETS_SECONDS",
    "setup_metrics",
    "get_registry",
    "get_metrics",
    "render_metrics",
    "process_time_to_walltime",
]
