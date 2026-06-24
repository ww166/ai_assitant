"""Cost router — /v1/cost/*。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from v7_channels.api.deps import CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import ApiResponse, CostRecordRequest, CostResponse

router = APIRouter(prefix="/v1/cost", tags=["cost"])


@router.get("", response_model=ApiResponse[CostResponse])
async def get_cost(state: StateDep, _: CurrentUserDep) -> ApiResponse[CostResponse]:
    return ApiResponse(
        data=CostResponse(
            today_usd=state.cost_today_usd,
            budget_usd=state.cost_budget_usd,
            consumed_percent=state.cost_today_usd / state.cost_budget_usd * 100,
            by_model=dict(state.cost_by_model),
        )
    )


@router.post("/record", response_model=ApiResponse[CostResponse])
async def record_cost(
    state: StateDep,
    user: Annotated[object, require_permission("write:cost")],
    model: str = Query(..., min_length=1),
    usd: float = Query(..., ge=0.0),
    req: CostRecordRequest | None = None,
) -> ApiResponse[CostResponse]:
    """POST /v1/cost/record — 记录 LLM 成本(支持 body JSON 或 query params)。"""
    if req is not None:
        m, u = req.model, req.usd
    else:
        m, u = model, usd
    state.record_cost(m, u)
    state.audit("cost.record", {"model": m, "usd": u, "actor": user.user_id})  # type: ignore[attr-defined]
    return ApiResponse(
        data=CostResponse(
            today_usd=state.cost_today_usd,
            budget_usd=state.cost_budget_usd,
            consumed_percent=state.cost_today_usd / state.cost_budget_usd * 100,
            by_model=dict(state.cost_by_model),
        )
    )


@router.post("/reset", response_model=ApiResponse[None])
async def reset_daily_cost(
    state: StateDep, _: Annotated[object, require_permission("admin")],
) -> ApiResponse[None]:
    """每日 UTC 00:00 重置(测试 / cron 调用)。"""
    state.cost_today_usd = 0.0
    state.cost_by_model.clear()
    state.audit("cost.reset", {})
    return ApiResponse()
