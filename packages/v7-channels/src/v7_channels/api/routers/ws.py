"""WebSocket router — /v1/ws/{room}。"""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from v7_channels.api.deps import StateDep

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/ws", tags=["websocket"])


@router.websocket("/{room}")
async def ws_room(websocket: WebSocket, room: str, state: StateDep) -> None:
    """WebSocket 房间:按 room 订阅事件子集(goal / belief / hook / all)。"""
    await websocket.accept()
    queue = state.broker.subscribe()
    try:
        await websocket.send_json(
            {
                "type": "welcome",
                "room": room,
                "sequence": state.broker.sequence,
            }
        )
        while True:
            # 异步从 queue 拉事件 + 从 ws 读控制消息
            # 用 asyncio.wait + first_completed pattern
            import asyncio

            read_task = asyncio.create_task(websocket.receive_text())
            event_task = asyncio.create_task(queue.get())
            done, pending = await asyncio.wait(
                {read_task, event_task}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
            for task in done:
                try:
                    if task is read_task:
                        msg = task.result()
                        # 处理客户端发来的控制消息(暂停 / 续跑 / 覆写等)
                        try:
                            data = json.loads(msg)
                            await _handle_client_message(websocket, data, state, room)
                        except json.JSONDecodeError:
                            await websocket.send_json(
                                {"type": "error", "error": "invalid json"}
                            )
                    else:
                        event = task.result()
                        # 房间过滤
                        if room == "all" or event.type.value.startswith(f"{room}."):
                            await websocket.send_json(
                                {
                                    "type": event.type.value,
                                    "sequence": event.sequence,
                                    "timestamp": event.timestamp.isoformat() + "Z",
                                    **event.payload,
                                }
                            )
                except WebSocketDisconnect:
                    raise
                except Exception as e:  # noqa: BLE001
                    logger.warning("ws_room error: %s", e)
    except WebSocketDisconnect:
        pass
    finally:
        state.broker.unsubscribe(queue)


async def _handle_client_message(websocket: WebSocket, data: dict, state, room: str) -> None:
    """处理 ws 客户端发来的控制消息。"""
    action = data.get("action")
    if action == "ping":
        await websocket.send_json({"type": "pong", "ts": data.get("ts")})
    elif action == "set_room":
        # 房间切换通过新连接实现(关闭旧的,开新的)
        await websocket.send_json({"type": "info", "message": "room switch requires new connection"})
    elif action == "trigger_hook":
        # 客户端可触发 hook fire(测试)
        from v7_shared.terminology import HookEventId
        try:
            event = HookEventId(data["event"])
        except (KeyError, ValueError):
            await websocket.send_json({"type": "error", "error": "invalid event"})
            return
        results = await state.hook_registry.trigger(
            event, input_data=data.get("payload", {}), actor=data.get("actor", "ws")
        )
        await websocket.send_json(
            {"type": "hook.fire.result", "count": len(results), "results": [
                {"success": r.success, "error": r.error} for r in results
            ]}
        )
    else:
        await websocket.send_json({"type": "error", "error": f"unknown action {action!r}"})
