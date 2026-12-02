from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class TaskEventBus:
    """In-memory WebSocket pub/sub hub per task_id for realtime progress events (Section 10.2)."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, task_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[task_id].add(websocket)

    async def disconnect(self, task_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections[task_id].discard(websocket)

    async def publish(
        self,
        task_id: str,
        event: str,
        agent: str = "",
        status: str = "info",
        artifact_id: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "event": event,
            "task_id": task_id,
            "agent": agent,
            "status": status,
            "artifact_id": artifact_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if extra:
            payload.update(extra)

        async with self._lock:
            sockets = list(self._connections.get(task_id, ()))

        for ws in sockets:
            try:
                await ws.send_json(payload)
            except Exception:
                await self.disconnect(task_id, ws)


event_bus = TaskEventBus()
