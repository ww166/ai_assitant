"""Memory router — /v1/memory/{L0..L5}/* 全部端点。直接调 v7-cognition.memory 六层。"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from v7_channels.api.deps import CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import ApiResponse, MemoryAddRequest, MemoryItemResponse, PaginatedResponse
from v7_core.primitives import BeliefSource
from v7_cognition.memory import MemoryLayerId, MemoryItem, make_memory_item
from v7_shared.terminology import SSEEventType

router = APIRouter(prefix="/v1/memory", tags=["memory"])


def _validate_layer(layer: str) -> str:
    if layer not in {l.value for l in MemoryLayerId}:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid layer {layer!r}; must be one of {[l.value for l in MemoryLayerId]}",
        )
    return layer


@router.get("/layers", response_model=ApiResponse[dict])
async def list_layers(state: StateDep, _: CurrentUserDep) -> ApiResponse[dict]:
    """六层概览:每层 item 数 + TTL。"""
    return ApiResponse(
        data={
            layer_id: {
                "name": mem_layer.layer_name,
                "item_count": len(mem_layer.items),
                "by_type": {k: len(v) for k, v in mem_layer.by_type.items()},
            }
            for layer_id, mem_layer in state.memory_layers.items()
        }
    )


@router.get("/{layer}", response_model=PaginatedResponse[MemoryItemResponse])
async def list_items(
    layer: str,
    state: StateDep,
    _: CurrentUserDep,
    keyword: str = "",
    limit: int = 50,
    offset: int = 0,
) -> PaginatedResponse[MemoryItemResponse]:
    layer = _validate_layer(layer)
    mem = state.get_memory_layer(layer)
    if mem is None:
        raise HTTPException(status_code=404, detail=f"Layer {layer!r} not initialised")
    if keyword:
        items = await mem.search(keyword, max_results=limit + offset)
    else:
        items = mem.items[offset : offset + limit]
    sliced = items[offset : offset + limit]
    return PaginatedResponse(
        items=[
            MemoryItemResponse(
                id=it.id,
                layer=it.layer,
                content=it.content,
                summary=it.summary,
                importance=it.importance,
                created_at=it.created_at,
                tags=list(it.tags),
            )
            for it in sliced
        ],
        total=len(items),
        limit=limit,
        offset=offset,
        has_more=offset + len(sliced) < len(items),
    )


@router.post("/{layer}", response_model=ApiResponse[MemoryItemResponse], status_code=201)
async def add_item(
    layer: str,
    req: MemoryAddRequest,
    state: StateDep,
    user: Annotated[object, require_permission("write:memory")],
) -> ApiResponse[MemoryItemResponse]:
    layer = _validate_layer(layer)
    mem = state.get_memory_layer(layer)
    if mem is None:
        raise HTTPException(status_code=404, detail=f"Layer {layer!r} not initialised")
    expires = None
    if req.ttl_hours is not None:
        expires = datetime.utcnow() + timedelta(hours=req.ttl_hours)
    item = make_memory_item(
        content=req.content, layer=layer, source_kind="user_stated", importance=req.importance
    )
    item.tags = list(req.tags)
    item.expires_at = expires
    await mem.add(item)
    state.broker.publish(
        SSEEventType.MEMORY_ADDED,
        {
            "layer": layer,
            "item_id": item.id,
            "content_preview": req.content[:80],
            "actor": user.user_id,  # type: ignore[attr-defined]
        },
    )
    return ApiResponse(
        data=MemoryItemResponse(
            id=item.id,
            layer=item.layer,
            content=item.content,
            summary=item.summary,
            importance=item.importance,
            created_at=item.created_at,
            tags=list(item.tags),
        )
    )


@router.post("/{layer}/archive_expired", response_model=ApiResponse[list[str]])
async def archive_expired(
    layer: str, state: StateDep, _: Annotated[object, require_permission("write:memory")]
) -> ApiResponse[list[str]]:
    layer = _validate_layer(layer)
    mem = state.get_memory_layer(layer)
    if mem is None:
        raise HTTPException(status_code=404, detail=f"Layer {layer!r} not initialised")
    archived = await mem.archive_expired()
    state.broker.publish(
        SSEEventType.MEMORY_ARCHIVED,
        {"layer": layer, "count": len(archived)},
    )
    return ApiResponse(data=[it.id for it in archived])
