"""WebSocket para estado de ejecucion en tiempo real."""

from __future__ import annotations

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

ACTIVE_CONNECTIONS: dict[str, list[WebSocket]] = {}


@router.websocket("/ws/execution/{run_id}")
async def execution_status(websocket: WebSocket, run_id: str):
    await websocket.accept()
    ACTIVE_CONNECTIONS.setdefault(run_id, []).append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(json.dumps({"status": "ack", "data": data}))
    except WebSocketDisconnect:
        ACTIVE_CONNECTIONS.setdefault(run_id, []).remove(websocket)


async def broadcast_status(run_id: str, status: dict):
    for ws in ACTIVE_CONNECTIONS.get(run_id, []):
        try:
            await ws.send_text(json.dumps(status, default=str))
        except Exception:
            pass
