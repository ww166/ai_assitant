"""Goal / Plan / Observation router — /v1/goal/* 全部端点。

所有方法直接调 ``v7-core.primitives`` 真实 Pydantic 模型 + AppState 持久化,
不 mock。
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from v7_channels.api.deps import CurrentUser, CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import (
    ApiResponse,
    GoalEventResponse,
    GoalResponse,
    GoalSubmitRequest,
    PaginatedResponse,
)
from v7_shared.terminology import GoalStatus, SSEEventType

router = APIRouter(prefix="/v1/goal", tags=["goal"])


def _to_response(goal, state) -> GoalResponse:
    return GoalResponse(
        id=goal.id,
        description=goal.description,
        status=goal.status,
        priority=goal.priority,
        cost_budget_usd=goal.cost_budget_usd,
        cost_used_usd=state.cost_today_usd,
        tags=goal.tags,
        created_at=goal.created_at,
        started_at=goal.started_at,
        completed_at=goal.completed_at,
        created_by=goal.created_by,
        current_phase=state.goal_phase.get(goal.id),
        observation_count=len(state.goal_observations.get(goal.id, [])),
    )


@router.post("", response_model=ApiResponse[GoalResponse], status_code=status.HTTP_202_ACCEPTED)
async def submit_goal(
    state: StateDep,
    user: Annotated[CurrentUser, require_permission("write:goal")],
    req: GoalSubmitRequest | None = None,
    description: str = Query(default=""),
    cost_budget_usd: float | None = Query(default=None),
    priority: float = Query(default=0.5),
    tags: list[str] | None = Query(default=None),
) -> ApiResponse[GoalResponse]:
    """POST /v1/goal — 提交新 Goal(支持 body JSON 或 query params)。"""
    if req is not None:
        desc = req.description
        budget = req.cost_budget_usd
        prio = req.priority
        tg = req.tags
    else:
        desc = description
        budget = cost_budget_usd
        prio = priority
        tg = tags or []
    if not desc:
        raise HTTPException(status_code=400, detail="description required")
    goal = state.submit_goal(
        description=desc,
        cost_budget_usd=budget,
        priority=prio,
        tags=tg,
        actor=user.user_id,  # type: ignore[attr-defined]
    )
    return ApiResponse(data=_to_response(goal, state))


@router.get("", response_model=PaginatedResponse[GoalResponse])
async def list_goals(
    state: StateDep,
    _: CurrentUserDep,
    status_filter: GoalStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> PaginatedResponse[GoalResponse]:
    """GET /v1/goal — 分页列 Goal。"""
    goals = state.list_goals(status=status_filter.value if status_filter else None, limit=limit, offset=offset)
    total = len(state.goals)
    return PaginatedResponse(
        items=[_to_response(g, state) for g in goals],
        total=total,
        limit=limit,
        offset=offset,
        has_more=offset + len(goals) < total,
    )


@router.get("/{goal_id}", response_model=ApiResponse[GoalResponse])
async def get_goal(goal_id: str, state: StateDep, _: CurrentUserDep) -> ApiResponse[GoalResponse]:
    goal = state.get_goal(goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")
    return ApiResponse(data=_to_response(goal, state))


@router.post("/{goal_id}/pause", response_model=ApiResponse[None])
async def pause_goal(
    goal_id: str,
    state: StateDep,
    user: Annotated[object, require_permission("write:goal")],
    reason: str = Query(default=""),
) -> ApiResponse[None]:
    state.pause_goal(goal_id, reason=reason)
    return ApiResponse()


@router.post("/{goal_id}/resume", response_model=ApiResponse[None])
async def resume_goal(
    goal_id: str,
    state: StateDep,
    _: Annotated[object, require_permission("write:goal")],
) -> ApiResponse[None]:
    state.resume_goal(goal_id)
    return ApiResponse()


@router.post("/{goal_id}/cancel", response_model=ApiResponse[None])
async def cancel_goal(
    goal_id: str,
    state: StateDep,
    user: Annotated[object, require_permission("write:goal")],
    reason: str = Query(default=""),
) -> ApiResponse[None]:
    state.cancel_goal(goal_id, reason=reason or f"cancelled by {user.user_id}")  # type: ignore[attr-defined]
    return ApiResponse()


@router.post("/{goal_id}/complete", response_model=ApiResponse[None])
async def complete_goal(
    goal_id: str,
    state: StateDep,
    _: Annotated[object, require_permission("write:goal")],
    success: bool = Query(default=True),
) -> ApiResponse[None]:
    state.complete_goal(goal_id, success=success)
    return ApiResponse()


@router.post("/{goal_id}/phase", response_model=ApiResponse[None])
async def set_phase(
    goal_id: str,
    state: StateDep,
    _: Annotated[object, require_permission("write:goal")],
    phase: str = Query(...),
    note: str = Query(default=""),
) -> ApiResponse[None]:
    """模拟 KernelLoop 推进 — 真实 v7-core 接管时,此端点由 KernelLoop 自动调用。"""
    from v7_shared.terminology import KernelPhase

    try:
        phase_enum = KernelPhase(phase)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid phase {phase!r}") from e
    state.update_goal_phase(goal_id, phase_enum.value, observation={"note": note})
    return ApiResponse()


@router.get("/{goal_id}/observations", response_model=ApiResponse[list[dict]])
async def list_observations(
    goal_id: str, state: StateDep, _: CurrentUserDep
) -> ApiResponse[list[dict]]:
    return ApiResponse(data=state.goal_observations.get(goal_id, []))


@router.get("/{goal_id}/events", response_model=ApiResponse[list[GoalEventResponse]])
async def list_events(
    goal_id: str, state: StateDep, _: CurrentUserDep
) -> ApiResponse[list[GoalEventResponse]]:
    return ApiResponse(
        data=[
            GoalEventResponse(
                type=e.type,
                timestamp=e.timestamp,
                sequence=e.sequence,
                goal_id=goal_id,
                payload=e.payload,
            )
            for e in state.goal_events.get(goal_id, [])
        ]
    )
