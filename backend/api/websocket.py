from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from utils.streaming import ws_manager
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/validation/{project_id}")
async def validation_websocket(websocket: WebSocket, project_id: str):
    """WebSocket endpoint for real-time agent progress streaming."""
    await ws_manager.connect(project_id, websocket)
    try:
        # Send connection confirmation
        import json
        await websocket.send_text(json.dumps({
            "type": "connected",
            "project_id": project_id,
            "message": "Connected to VORA validation stream"
        }))
        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            # Respond to ping
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        ws_manager.disconnect(project_id, websocket)
        logger.info(f"WS disconnected for project {project_id}")
    except Exception as e:
        logger.error(f"WS error: {e}")
        ws_manager.disconnect(project_id, websocket)
