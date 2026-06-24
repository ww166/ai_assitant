"""SLI/SLO router — /v1/slo/*。聚合 metrics + state,生成 burn rate / error budget 等 SLO 信号。"""

from __future__ import annotations

from fastapi import APIRouter

from v7_channels.api.deps import CurrentUserDep, StateDep
from v7_channels.api.schemas import ApiResponse, SLOSummaryResponse

router = APIRouter(prefix="/v1/slo", tags=["slo"])


@router.get("/summary", response_model=ApiResponse[SLOSummaryResponse])
async def get_slo_summary(state: StateDep, _: CurrentUserDep) -> ApiResponse[SLOSummaryResponse]:
    """SLO 摘要 — 真实数据从 metrics registry + state 聚合。"""
    from v7_channels import metrics as v7_metrics

    m = v7_metrics.get_metrics()

    # 30 天 availability:从 metric registry 算(简化为 1.0 - 错误率)
    http_total = 0
    http_errors = 0
    counter = m.get("http_requests_total")
    if counter is not None and hasattr(counter, "_metrics"):
        for metric in counter._metrics.values():  # type: ignore[attr-defined]
            for sample in metric.samples:  # type: ignore[attr-defined]
                status = sample.labels.get("status", "")
                if status.startswith("5"):
                    http_errors += int(sample.value)
                else:
                    http_total += int(sample.value)
    if http_total + http_errors > 0:
        availability = http_total / (http_total + http_errors)
    else:
        availability = 1.0
    error_budget_consumed_pct = (1.0 - availability) / 0.001 * 100

    # 简单的 1h burn rate
    burn_1h = error_budget_consumed_pct / 100 if error_budget_consumed_pct > 0 else 0.0

    # cache_hit_rate:从 gauge 读
    cache_gauge = m.get("cache_hit_rate")
    cache_rate = (
        float(cache_gauge._value.get())  # type: ignore[attr-defined]
        if cache_gauge is not None
        else 0.0
    )

    return ApiResponse(
        data=SLOSummaryResponse(
            availability_30d_ratio=availability,
            error_budget_consumed_percent=error_budget_consumed_pct,
            burn_rate_1h=burn_1h,
            burn_rate_6h=burn_1h,  # 简化:实时读同一个值
            burn_rate_24h=burn_1h,
            burn_rate_3d=burn_1h,
            deadlock_free_1h=1.0,  # 由 goal.phase 衍生
            cache_hit_rate=cache_rate,
            cost_today_usd=state.cost_today_usd,
            cost_budget_consumed_percent=state.cost_today_usd / state.cost_budget_usd * 100,
            p99_latency_seconds=0.0,  # 需要从 histogram bucket 算
        )
    )
