import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse

from jobs.websocket import manager as ws_manager
from pipeline.manager import STEP_ORDER, PipelineManager
from schemas import JobCreate, JobListOut, JobOut, StepOutputOut, StepRegenerateRequest
from store import JobRecord, store

router = APIRouter()


async def _get_job_or_404(job_id: str) -> JobRecord:
    job = await store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("", response_model=JobOut, status_code=201)
async def create_job(body: JobCreate):
    return await store.create_job(
        topic=body.topic,
        target_audience=body.target_audience,
        duration_minutes=body.duration_minutes,
        quality=body.quality,
    )


@router.get("", response_model=list[JobListOut])
async def list_jobs():
    return await store.list_jobs()


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: str):
    return await _get_job_or_404(job_id)


@router.delete("/{job_id}", status_code=204)
async def delete_job(job_id: str):
    await _get_job_or_404(job_id)
    await store.delete_job(job_id)


@router.post("/{job_id}/steps/{step_name}/run", response_model=StepOutputOut)
async def run_step(job_id: str, step_name: str):
    if step_name not in STEP_ORDER:
        raise HTTPException(status_code=400, detail=f"Invalid step: {step_name}")

    job = await _get_job_or_404(job_id)
    idx = STEP_ORDER.index(step_name)
    if idx > 0:
        prev_step = STEP_ORDER[idx - 1]
        allowed_prev_statuses = ["completed", "approved"]
        if step_name == "audio":
            allowed_prev_statuses = ["approved"]

        previous = await store.get_latest_step(job_id, prev_step)
        if previous is None or previous.status not in allowed_prev_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Previous step '{prev_step}' must be {'/'.join(allowed_prev_statuses)} first",
            )

    pm = PipelineManager(store, ws_manager.get_sender(job_id))
    return await pm.run_step(job, step_name)


@router.post("/{job_id}/steps/{step_name}/approve", response_model=StepOutputOut)
async def approve_step(job_id: str, step_name: str):
    await _get_job_or_404(job_id)
    step = await store.get_latest_step(job_id, step_name)
    if not step:
        raise HTTPException(status_code=404, detail="Step output not found")
    if step.status != "completed":
        raise HTTPException(status_code=400, detail=f"Step status is '{step.status}', not 'completed'")

    approved = await store.approve_step(job_id, step_name)
    await ws_manager.get_sender(job_id)({"event": "step_approved", "step": step_name})
    return approved


@router.post("/{job_id}/steps/{step_name}/regenerate", response_model=StepOutputOut)
async def regenerate_step(job_id: str, step_name: str, body: StepRegenerateRequest):
    if step_name not in STEP_ORDER:
        raise HTTPException(status_code=400, detail=f"Invalid step: {step_name}")

    job = await _get_job_or_404(job_id)
    pm = PipelineManager(store, ws_manager.get_sender(job_id))
    return await pm.run_step(
        job,
        step_name,
        feedback=body.feedback,
        edited_content=body.edited_content,
    )


def _resolve_job_file(job_id: str, file_path: str) -> Path | None:
    from config import settings

    work_root = Path(settings.work_dir).resolve()
    output_root = Path(settings.output_dir).resolve()

    work_candidate = (work_root / job_id / file_path).resolve()
    if work_candidate.exists() and work_root / job_id in work_candidate.parents:
        return work_candidate

    output_candidate = (output_root / file_path).resolve()
    if output_candidate.exists() and output_root in output_candidate.parents:
        return output_candidate

    return None


@router.get("/{job_id}/files/{file_path:path}")
async def get_file(job_id: str, file_path: str, request: Request):
    await _get_job_or_404(job_id)
    resolved = _resolve_job_file(job_id, file_path)
    if resolved is None:
        raise HTTPException(status_code=404, detail="File not found")

    file_size = resolved.stat().st_size
    content_type = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
    range_header = request.headers.get("range")

    if not range_header:
        return FileResponse(
            str(resolved),
            media_type=content_type,
            headers={"Accept-Ranges": "bytes", "Content-Length": str(file_size)},
        )

    range_spec = range_header.replace("bytes=", "")
    range_start_str, range_end_str = range_spec.split("-", 1)
    range_start = int(range_start_str) if range_start_str else 0
    range_end = int(range_end_str) if range_end_str else file_size - 1
    range_end = min(range_end, file_size - 1)
    content_length = range_end - range_start + 1

    def iter_file():
        with open(resolved, "rb") as f:
            f.seek(range_start)
            remaining = content_length
            while remaining > 0:
                chunk = f.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    return StreamingResponse(
        iter_file(),
        status_code=206,
        media_type=content_type,
        headers={
            "Content-Range": f"bytes {range_start}-{range_end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
        },
    )
