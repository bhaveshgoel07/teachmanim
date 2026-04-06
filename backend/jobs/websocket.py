import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections per job."""

    def __init__(self):
        self.active: dict[str, list[WebSocket]] = {}

    async def connect(self, job_id: str, ws: WebSocket):
        await ws.accept()
        self.active.setdefault(job_id, []).append(ws)

    def disconnect(self, job_id: str, ws: WebSocket):
        if job_id in self.active:
            self.active[job_id] = [w for w in self.active[job_id] if w is not ws]
            if not self.active[job_id]:
                del self.active[job_id]

    async def send_to_job(self, job_id: str, data: dict):
        for ws in self.active.get(job_id, []):
            try:
                await ws.send_json(data)
            except Exception:
                pass

    def get_sender(self, job_id: str):
        """Return an async callable for PipelineManager."""
        async def _send(data: dict):
            await self.send_to_job(job_id, data)
        return _send


manager = ConnectionManager()


@router.websocket("/ws/jobs/{job_id}")
async def ws_endpoint(ws: WebSocket, job_id: str):
    await manager.connect(job_id, ws)
    try:
        while True:
            # Keep connection alive; client can send pings
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(job_id, ws)
