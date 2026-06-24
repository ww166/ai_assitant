"""SSE 实时事件流 router。"""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter, Query
from sse_starlette.sse import EventSourceResponse

from v7_channels.api.deps import StateDep
from v7_shared.app_state import StreamEvent
from v7_shared.terminology import SSEEventType

router = APIRouter(prefix="/v1/events", tags=["events"])


async def _event_stream(state, last_seq: int) -> AsyncIterator[dict]:
    """通用 SSE 流 — 推送所有 state 事件,自动从 last_seq 续传。"""
    queue = state.broker.subscribe()
    try:
        # 先 flush 错过的(events already published but client was offline)
        # 简化:实时事件流,不做 replay(由 /v1/admin/audit 提供)
        while True:
            try:
                event: StreamEvent = await asyncio.wait_for(queue.get(), timeout=15.0)
            except asyncio.TimeoutError:
                # 发送心跳保活
                yield {"event": "heartbeat", "data": json.dumps({"ts": "alive"})}
                continue
            if event.sequence <= last_seq:
                continue
            yield {
                "event": event.type.value,
                "id": str(event.sequence),
                "data": event.to_sse().split("data: ")[1].split("\n\n")[0],
            }
    finally:
        state.broker.unsubscribe(queue)


@router.get("/stream")
async def stream_all(
    state: StateDep, last_seq: int = Query(default=0, ge=0)
) -> EventSourceResponse:
    """GET /v1/events/stream — 全局事件流(SSE)。"""
    return EventSourceResponse(_event_stream(state, last_seq))


@router.get("/stream/goals")
async def stream_goals(
    state: StateDep, last_seq: int = Query(default=0, ge=0)
) -> EventSourceResponse:
    """GET /v1/events/stream/goals — 仅 Goal 相关事件。"""
    goal_events = {e.value for e in SSEEventType if e.value.startswith("goal.")}

    async def filtered() -> AsyncIterator[dict]:
        queue = state.broker.subscribe()
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                except asyncio.TimeoutError:
                    yield {"event": "heartbeat", "data": json.dumps({"ts": "alive"})}
                    continue
                if event.sequence <= last_seq:
                    continue
                if event.type.value not in goal_events:
                    continue
                yield {
                    "event": event.type.value,
                    "id": str(event.sequence),
                    "data": event.to_sse().split("data: ")[1].split("\n\n")[0],
                }
        finally:
            state.broker.unsubscribe(queue)

    return EventSourceResponse(filtered())


@router.get("/stream/belief")
async def stream_belief(state: StateDep) -> EventSourceResponse:
    belief_events = {e.value for e in SSEEventType if e.value.startswith("belief.")}
    return EventSourceResponse(_filtered_stream(state, belief_events))


@router.get("/stream/constraint")
async def stream_constraint(state: StateDep) -> EventSourceResponse:
    constraint_events = {e.value for e in SSEEventType if e.value.startswith("constraint.")}
    return EventSourceResponse(_filtered_stream(state, constraint_events))


@router.get("/stream/hook")
async def stream_hook(state: StateDep) -> EventSourceResponse:
    hook_events = {e.value for e in SSEEventType if e.value.startswith("hook.")}
    return EventSourceResponse(_filtered_stream(state, hook_events))


async def _filtered_stream(state, allowed: set[str]) -> AsyncIterator[dict]:
    queue = state.broker.subscribe()
    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15.0)
            except asyncio.TimeoutError:
                yield {"event": "heartbeat", "data": json.dumps({"ts": "alive"})}
                continue
            if event.type.value not in allowed:
                continue
            yield {
                "event": event.type.value,
                "id": str(event.sequence),
                "data": event.to_sse().split("data: ")[1].split("\n\n")[0],
            }
    finally:
        state.broker.unsubscribe(queue)
