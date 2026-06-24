"""Admin router — /v1/admin/*。审计 log + 健康快照 + 重置。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from v7_channels.api.deps import StateDep, require_permission
from v7_channels.api.schemas import ApiResponse

router = APIRouter(prefix="/v1/admin", tags=["admin"])


@router.get("/audit", response_model=ApiResponse[list[dict]])
async def audit_log(
    state: StateDep,
    _: Annotated[object, require_permission("read:*")],
    action: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
) -> ApiResponse[list[dict]]:
    """最近 audit log entries(可按 action 过滤)。"""
    entries = state.audit_log
    if action:
        entries = [e for e in entries if e.get("action") == action]
    return ApiResponse(data=list(reversed(entries))[:limit])


@router.get("/health/snapshot", response_model=ApiResponse[dict])
async def health_snapshot(
    state: StateDep, _: Annotated[object, require_permission("read:*")]
) -> ApiResponse[dict]:
    return ApiResponse(data=state.health_snapshot())


@router.post("/reset", response_model=ApiResponse[dict])
async def reset_state(
    state: StateDep, _: Annotated[object, require_permission("admin:*")]
) -> ApiResponse[dict]:
    """重置整个 app state(测试用,生产禁止)。"""
    from v7_shared.app_state import reset_app_state
    reset_app_state()
    return ApiResponse(data={"status": "reset"})
