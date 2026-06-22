"""v7 OpenTelemetry Tracer 封装。"""

from __future__ import annotations

from typing import Any


def setup_telemetry(
    service_name: str = "v7",
    service_version: str = "7.0.0",
    otlp_endpoint: str | None = None,
) -> None:
    """初始化 OpenTelemetry(Tracer + Meter)。"""
    from opentelemetry import metrics, trace
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    resource = Resource.create(
        {
            "service.name": service_name,
            "service.version": service_version,
        }
    )

    tracer_provider = TracerProvider(resource=resource)
    if otlp_endpoint:
        tracer_provider.add_span_processor(
            BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True))
        )
    trace.set_tracer_provider(tracer_provider)

    if otlp_endpoint:
        reader = PeriodicExportingMetricReader(
            OTLPMetricExporter(endpoint=otlp_endpoint, insecure=True),
            export_interval_millis=10_000,
        )
        meter_provider = MeterProvider(resource=resource, metric_readers=[reader])
        metrics.set_meter_provider(meter_provider)


def get_tracer(name: str) -> Any:
    """获取 tracer 实例。"""
    from opentelemetry import trace

    return trace.get_tracer(name)


def get_meter(name: str) -> Any:
    """获取 meter 实例。"""
    from opentelemetry import metrics

    return metrics.get_meter(name)


__all__ = ["setup_telemetry", "get_tracer", "get_meter"]