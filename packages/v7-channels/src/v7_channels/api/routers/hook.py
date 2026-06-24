"""Hook router — /v1/hook/*。直接调 v7-services.hooks.HookRegistry 真实 API。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException

from v7_channels.api.deps import CurrentUserDep, StateDep, require_permission
from v7_channels.api.schemas import (
    ApiResponse,
    HookEventInfo,
    HookResponse,
    HookSubscribeRequest,
    PaginatedResponse,
)
from v7_services.hooks import HookConfig
from v7_shared.terminology import (
    HOOK_EVENT_CATEGORY,
    HookEventId,
    SSEEventType,
)

router = APIRouter(prefix="/v1/hook", tags=["hook"])


@router.get("/events", response_model=PaginatedResponse[HookEventInfo])
async def list_events(_: CurrentUserDep) -> PaginatedResponse[HookEventInfo]:
    """38 Hook 事件全列表(从统一术语表生成)。"""
    items = [
        HookEventInfo(
            id=e,
            name=e.name,
            category=HOOK_EVENT_CATEGORY[e].value,
        )
        for e in HookEventId
    ]
    return PaginatedResponse(items=items, total=len(items), limit=len(items), offset=0, has_more=False)


@router.get("/subscriptions", response_model=ApiResponse[list[HookResponse]])
async def list_subscriptions(
    state: StateDep, _: CurrentUserDep
) -> ApiResponse[list[HookResponse]]:
    """所有已注册 hook 订阅(从 HookRegistry 真实读取)。"""
    items: list[HookResponse] = []
    # 反查 event:遍历 _hooks dict 找每个 HookConfig 对应的事件
    cfg_to_event: dict[int, str] = {}
    for event, hooks in state.hook_registry._hooks.items():  # noqa: SLF001
        for h in hooks:
            cfg_to_event[id(h)] = event
    for sub_id, (cfg, count, last_fired) in state.hook_registry._by_id.items():  # noqa: SLF001
        event = cfg_to_event.get(id(cfg), "unknown")
        items.append(
            HookResponse(
                id=sub_id,
                event=event,
                matcher=cfg.matcher,
                type=cfg.type,
                enabled=cfg.enabled,
                fire_count=count,
                last_fired_at=last_fired,
            )
        )
    return ApiResponse(data=items)


@router.post("/subscribe", response_model=ApiResponse[HookResponse], status_code=201)
async def subscribe(
    req: HookSubscribeRequest,
    state: StateDep,
    user: Annotated[object, require_permission("write:hook")],
) -> ApiResponse[HookResponse]:
    """注册新 hook 订阅(真实写入 HookRegistry)。"""
    cfg = HookConfig(
        type=req.type,
        command=req.command,
        url=req.url,
        code=req.code,
        prompt=req.prompt,
        webhook_url=req.webhook_url,
        agent_id=req.agent_id,
        timeout_seconds=req.timeout_seconds,
    )
    sub_id = state.hook_registry.register(
        req.event, cfg, matcher=req.matcher, actor=user.user_id  # type: ignore[attr-defined]
    )
    state.audit(
        "hook.subscribe",
        {
            "subscription_id": sub_id,
            "event": req.event.value,
            "type": req.type.value,
            "matcher": req.matcher,
            "actor": user.user_id,  # type: ignore[attr-defined]
        },
    )
    return ApiResponse(
        data=HookResponse(
            id=sub_id,
            event=req.event,
            matcher=req.matcher,
            type=req.type,
            fire_count=0,
            last_fired_at=None,
        )
    )


@router.post("/unsubscribe/{subscription_id}", response_model=ApiResponse[None])
async def unsubscribe(
    subscription_id: str,
    state: StateDep,
    user: Annotated[object, require_permission("write:hook")],
) -> ApiResponse[None]:
    """按 id 取消注册(真实从 HookRegistry 移除)。"""
    removed = state.hook_registry.unregister_by_id(subscription_id)
    if not removed:
        raise HTTPException(status_code=404, detail=f"Subscription {subscription_id} not found")
    state.audit(
        "hook.unsubscribe",
        {"subscription_id": subscription_id, "actor": user.user_id},  # type: ignore[attr-defined]
    )
    return ApiResponse()


@router.post("/fire", response_model=ApiResponse[dict])
async def fire(
    event: HookEventId,
    state: StateDep,
    user: Annotated[object, require_permission("write:hook")],
    payload: dict | None = None,
) -> ApiResponse[dict]:
    """手动 fire 事件(测试 + 模拟),真实触发所有匹配订阅。"""
    results = await state.hook_registry.trigger(
        event, input_data=payload or {}
    )
    state.audit(
        "hook.fire",
        {
            "event": event.value,
            "count": len(results),
            "actor": user.user_id,  # type: ignore[attr-defined]
        },
    )
    state.broker.publish(
        SSEEventType.HOOK_FIRED,
        {"event": event.value, "count": len(results), "actor": user.user_id},  # type: ignore[attr-defined]
    )
    return ApiResponse(
        data={
            "fired": len(results),
            "results": [
                {
                    "success": r.success,
                    "output": r.output,
                    "error": r.error,
                    "duration_ms": r.duration_ms,
                }
                for r in results
            ],
        }
    )


@router.get("/replay", response_model=ApiResponse[dict])
async def replay(
    state: StateDep, _: CurrentUserDep, event: HookEventId | None = None, limit: int = 50
) -> ApiResponse[dict]:
    """从 audit log 重放历史 hook fires(测试用)。"""
    fires = [
        e
        for e in reversed(state.audit_log)
        if e.get("action") == "hook.fire" and (event is None or e.get("event") == event.value)
    ][:limit]
    return ApiResponse(data={"count": len(fires), "fires": fires})
