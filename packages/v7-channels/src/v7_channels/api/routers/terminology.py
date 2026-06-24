"""GET /v1/terminology — 统一术语表(单一真相源)。"""

from __future__ import annotations

from fastapi import APIRouter, status

from v7_channels.api.schemas import ApiResponse, TerminologyResponse
from v7_shared.terminology import (
    ALL_CONSTRAINT_EDGES,
    ALL_DOMAINS,
    ALL_HOOK_EVENTS,
    ALL_HOOK_TYPES,
    ALL_INVARIANTS,
    ALL_KERNEL_PHASES,
    ALL_MEMORY_LAYERS,
    ALL_MULTIAGENT_PROTOCOLS,
    ALL_SSE_EVENTS,
    ConstraintEdgeRelation,
    CoreDomain,
    HOOK_EVENT_CATEGORY,
    HookEventId,
    InvariantId,
    KernelPhase,
    MemoryLayerId,
    MultiAgentProtocolId,
    Role,
)

router = APIRouter(prefix="/v1/terminology", tags=["terminology"])


@router.get("", response_model=ApiResponse[TerminologyResponse], status_code=status.HTTP_200_OK)
async def get_terminology() -> ApiResponse[TerminologyResponse]:
    """返回完整术语表(前端 SPA 启动时拉一次,作为常量来源)。"""
    return ApiResponse(
        data=TerminologyResponse(
            domains=[
                {"id": d.value, "name": d.display_name, "icon": d.icon, "route": d.route_prefix}
                for d in ALL_DOMAINS
            ],
            invariants=[
                {"id": i.value, "name": i.short_name}
                for i in ALL_INVARIANTS
            ],
            hook_events=[
                {
                    "id": e.value,
                    "name": e.name,
                    "category": HOOK_EVENT_CATEGORY[e].value,
                }
                for e in ALL_HOOK_EVENTS
            ],
            hook_types=[t.value for t in ALL_HOOK_TYPES],
            multiagent_protocols=[
                {"id": p.value, "name": p.display_name}
                for p in ALL_MULTIAGENT_PROTOCOLS
            ],
            memory_layers=[
                {"id": l.value, "name": l.display_name, "default_ttl_hours": l.default_ttl_hours}
                for l in ALL_MEMORY_LAYERS
            ],
            constraint_edges=[
                {"id": e.value, "name": e.display_name, "color": e.color}
                for e in ALL_CONSTRAINT_EDGES
            ],
            roles=[r.value for r in Role],
            kernel_phases=[
                {"id": p.value, "name": p.display_name, "order": p.order}
                for p in ALL_KERNEL_PHASES
            ],
            sse_events=[e.value for e in ALL_SSE_EVENTS],
        )
    )
