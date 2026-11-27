import asyncio
import json
import logging
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, project_id: str, websocket: WebSocket):
        await websocket.accept()
        if project_id not in self.active_connections:
            self.active_connections[project_id] = set()
        self.active_connections[project_id].add(websocket)
        logger.info(f"WS connected for project {project_id}")

    def disconnect(self, project_id: str, websocket: WebSocket):
        if project_id in self.active_connections:
            self.active_connections[project_id].discard(websocket)
            if not self.active_connections[project_id]:
                del self.active_connections[project_id]

    async def broadcast(self, project_id: str, event: dict):
        if project_id not in self.active_connections:
            return
        dead = set()
        for ws in self.active_connections[project_id]:
            try:
                await ws.send_text(json.dumps(event))
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.active_connections[project_id].discard(ws)


ws_manager = ConnectionManager()


async def stream_agent_event(project_id: str, agent: str, status: str, message: str = "", data: dict = None):
    """Helper to stream a structured agent event."""
    from datetime import datetime
    event = {
        "type": "agent_progress",
        "project_id": project_id,
        "agent": agent,
        "status": status,
        "message": message,
        "data": data or {},
        "timestamp": datetime.now().isoformat()
    }
    await ws_manager.broadcast(project_id, event)
