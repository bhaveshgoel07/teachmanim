from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from jobs.router import router as jobs_router
from jobs.websocket import router as ws_router

app = FastAPI(title="NeuroAnim API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=settings.output_dir), name="outputs")
app.include_router(jobs_router, prefix="/api/jobs", tags=["jobs"])
app.include_router(ws_router, tags=["websocket"])


@app.get("/api/health")
async def health():
    return {"status": "ok", "mode": "in-memory"}
