"""Belief router — /v1/belief/* 全部端点。直接调 v7-cognition.belief.BeliefStore。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException

from v7_channels.api.deps import CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import ApiResponse, BeliefOverrideRequest, BeliefResponse, PaginatedResponse
from v7_core.primitives import Belief, BeliefSource
from v7_shared.ids import BeliefId
from v7_shared.terminology import SSEEventType
from v7_shared.time import format_iso

router = APIRouter(prefix="/v1/belief", tags=["belief"])


def _to_response(b: Belief) -> BeliefResponse:
    return BeliefResponse(
        id=b.id,
        claim=b.claim,
        confidence=b.confidence,
        source_kind=b.source.kind,
        created_at=b.created_at,
        last_confirmed_at=b.last_confirmed_at,
        contradicted_by=list(b.contradicted_by),
    )


@router.get("", response_model=PaginatedResponse[BeliefResponse])
async def list_beliefs(
    state: StateDep,
    _: CurrentUserDep,
    keyword: str = "",
    limit: int = 100,
    offset: int = 0,
) -> PaginatedResponse[BeliefResponse]:
    beliefs = await state.list_beliefs(keyword=keyword)
    sliced = beliefs[offset : offset + limit]
    return PaginatedResponse(
        items=[_to_response(b) for b in sliced],
        total=len(beliefs),
        limit=limit,
        offset=offset,
        has_more=offset + len(sliced) < len(beliefs),
    )


@router.get("/{belief_id}", response_model=ApiResponse[BeliefResponse])
async def get_belief(
    belief_id: str, state: StateDep, _: CurrentUserDep
) -> ApiResponse[BeliefResponse]:
    b = await state.get_belief(belief_id)
    if b is None:
        raise HTTPException(status_code=404, detail=f"Belief {belief_id} not found")
    return ApiResponse(data=_to_response(b))


@router.post("", response_model=ApiResponse[BeliefResponse], status_code=201)
async def add_belief(
    claim: str,
    state: StateDep,
    user: Annotated[object, require_permission("write:belief")],
    confidence: float = 0.5,
    source_kind: str = "user_stated",
) -> ApiResponse[BeliefResponse]:
    belief = Belief(
        id=BeliefId(f"bel_{__import__('v7_shared').ids.generate_id('bel')}"),
        claim=claim,
        confidence=confidence,
        source=BeliefSource(kind=source_kind, confidence=confidence, speaker="user"),
        provenance="user",
    )
    await state.belief_store.add(belief)
    state.broker.publish(
        SSEEventType.BELIEF_UPDATED,
        {"belief_id": belief.id, "claim": claim, "confidence": confidence, "actor": user.user_id},  # type: ignore[attr-defined]
    )
    return ApiResponse(data=_to_response(belief))


@router.post("/{belief_id}/override", response_model=ApiResponse[BeliefResponse])
async def override_belief(
    belief_id: str,
    req: BeliefOverrideRequest,
    state: StateDep,
    user: Annotated[object, require_permission("write:belief")],
) -> ApiResponse[BeliefResponse]:
    """高级用户:强制 set confidence,带 reason 写 audit。"""
    b = await state.get_belief(belief_id)
    if b is None:
        raise HTTPException(status_code=404, detail=f"Belief {belief_id} not found")
    old = b.confidence
    b.confidence = req.confidence  # type: ignore[misc]
    state.audit(
        "belief.override",
        {
            "belief_id": belief_id,
            "old_confidence": old,
            "new_confidence": req.confidence,
            "reason": req.reason,
            "actor": user.user_id,  # type: ignore[attr-defined]
        },
    )
    state.broker.publish(
        SSEEventType.BELIEF_UPDATED,
        {"belief_id": belief_id, "old": old, "new": req.confidence, "actor": user.user_id},  # type: ignore[attr-defined]
    )
    return ApiResponse(data=_to_response(b))


@router.get("/stats/summary", response_model=ApiResponse[dict])
async def belief_stats(state: StateDep, _: CurrentUserDep) -> ApiResponse[dict]:
    """Belief Store 统计:总数、平均 confidence、矛盾对数。"""
    beliefs = await state.belief_store.all_beliefs()
    if not beliefs:
        return ApiResponse(data={"count": 0, "avg_confidence": 0.0, "contradictions": 0})
    avg = sum(b.confidence for b in beliefs) / len(beliefs)
    contra = sum(len(b.contradicted_by) for b in beliefs)
    return ApiResponse(
        data={
            "count": len(beliefs),
            "avg_confidence": avg,
            "contradictions": contra // 2,  # each pair counted twice
            "low_confidence_count": sum(1 for b in beliefs if b.confidence < 0.5),
        }
    )
