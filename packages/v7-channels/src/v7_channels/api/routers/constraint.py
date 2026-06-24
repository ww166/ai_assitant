"""Constraint router — /v1/constraint/*。直接调 v7-cognition.constraint.ConstraintGraph。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException

from v7_channels.api.deps import CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import (
    ApiResponse,
    ConstraintEdgeResponse,
    ConstraintGraphResponse,
    ConstraintResponse,
)
from v7_core.primitives import Constraint
from v7_shared.ids import ConstraintId
from v7_shared.terminology import ConstraintEdgeRelation, SSEEventType

router = APIRouter(prefix="/v1/constraint", tags=["constraint"])


@router.get("/graph", response_model=ApiResponse[ConstraintGraphResponse])
async def get_graph(
    state: StateDep, _: CurrentUserDep
) -> ApiResponse[ConstraintGraphResponse]:
    graph = state.constraint_graph
    nodes: list[ConstraintResponse] = []
    for c in graph._nodes.values():  # noqa: SLF001 (introspection for read-only)
        nodes.append(
            ConstraintResponse(
                id=c.id,
                predicate=c.description,  # Constraint 模型字段是 description
                scope=c.scope.value,
                state=c.state.value,
            )
        )
    edges: list[ConstraintEdgeResponse] = []
    for rel in ConstraintEdgeRelation:
        rel_edges = graph._edges.get(rel, {})  # noqa: SLF001
        for src, targets in rel_edges.items():
            for tgt in targets:
                edges.append(
                    ConstraintEdgeResponse(
                        source=src,
                        target=tgt,
                        relation=rel.value,
                    )
                )
    return ApiResponse(
        data=ConstraintGraphResponse(nodes=nodes, edges=edges)
    )


@router.get("/{constraint_id}", response_model=ApiResponse[ConstraintResponse])
async def get_constraint(
    constraint_id: str, state: StateDep, _: CurrentUserDep
) -> ApiResponse[ConstraintResponse]:
    c = await state.constraint_graph.get_node(constraint_id)  # type: ignore[arg-type]
    if c is None:
        raise HTTPException(status_code=404, detail=f"Constraint {constraint_id} not found")
    return ApiResponse(
        data=ConstraintResponse(
            id=c.id,
            predicate=c.description,
            scope=c.scope.value,
            state=c.state.value,
        )
    )


@router.post("", response_model=ApiResponse[ConstraintResponse], status_code=201)
async def add_constraint(
    predicate: str,
    state: StateDep,
    user: Annotated[object, require_permission("write:constraint")],
    scope: str = "session",
) -> ApiResponse[ConstraintResponse]:
    from v7_core.primitives import ConstraintScope, ConstraintState, ConstraintType

    c = Constraint(
        id=ConstraintId(f"cnst_{__import__('v7_shared').ids.generate_id('cnst')}"),
        description=predicate,  # Constraint uses `description`, not `predicate`
        type=ConstraintType.FUNCTIONAL,
        scope=ConstraintScope(scope),
        state=ConstraintState.ACTIVE,
    )
    await state.constraint_graph.add_node(c)
    state.audit("constraint.add", {"constraint_id": c.id, "predicate": predicate, "actor": user.user_id})  # type: ignore[attr-defined]
    return ApiResponse(
        data=ConstraintResponse(
            id=c.id, predicate=predicate, scope=scope, state="active"
        )
    )


@router.post("/edge", response_model=ApiResponse[None], status_code=201)
async def add_edge(
    source: str,
    target: str,
    relation: ConstraintEdgeRelation,
    state: StateDep,
    user: Annotated[object, require_permission("write:constraint")],
) -> ApiResponse[None]:
    await state.constraint_graph.add_edge(
        ConstraintId(source), ConstraintId(target), relation
    )
    state.audit(
        "constraint.edge.add",
        {"source": source, "target": target, "relation": relation.value, "actor": user.user_id},  # type: ignore[attr-defined]
    )
    state.broker.publish(
        SSEEventType.CONSTRAINT_VIOLATED if relation == ConstraintEdgeRelation.CONFLICTS_WITH else SSEEventType.CONSTRAINT_DRIFT,
        {"source": source, "target": target, "relation": relation.value, "actor": user.user_id},  # type: ignore[attr-defined]
    )
    return ApiResponse()


@router.get("/drift/recent", response_model=ApiResponse[list[dict]])
async def recent_drift(
    state: StateDep, _: CurrentUserDep, limit: int = 50
) -> ApiResponse[list[dict]]:
    """最近 drift 事件(从 audit log 过滤)。"""
    drift = [
        entry
        for entry in reversed(state.audit_log)
        if entry.get("action") in ("constraint.edge.add", "constraint.violation")
    ][:limit]
    return ApiResponse(data=drift)
