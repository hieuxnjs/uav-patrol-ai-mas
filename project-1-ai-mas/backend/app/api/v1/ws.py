from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.observability.events import event_bus

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/tasks/{task_id}")
async def task_events_ws(websocket: WebSocket, task_id: str):
    await event_bus.connect(task_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await event_bus.disconnect(task_id, websocket)
