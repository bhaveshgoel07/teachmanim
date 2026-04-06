import asyncio
import shutil
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import settings


def _utcnow() -> datetime:
    return datetime.utcnow()


@dataclass
class StepOutputRecord:
    id: int
    job_id: str
    step_name: str
    status: str
    text_content: Optional[str] = None
    file_path: Optional[str] = None
    metadata_json: Optional[str] = None
    attempt_number: int = 1
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class JobRecord:
    id: str
    topic: str
    target_audience: str
    duration_minutes: float
    quality: str
    status: str = "pending"
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    final_video_path: Optional[str] = None
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)
    step_outputs: list[StepOutputRecord] = field(default_factory=list)


class InMemoryJobStore:
    def __init__(self):
        self._jobs: dict[str, JobRecord] = {}
        self._next_step_id = 1
        self._lock = asyncio.Lock()

    async def create_job(
        self,
        topic: str,
        target_audience: str,
        duration_minutes: float,
        quality: str,
    ) -> JobRecord:
        async with self._lock:
            job = JobRecord(
                id=uuid.uuid4().hex,
                topic=topic,
                target_audience=target_audience,
                duration_minutes=duration_minutes,
                quality=quality,
            )
            self._jobs[job.id] = job
            return job

    async def list_jobs(self) -> list[JobRecord]:
        return sorted(self._jobs.values(), key=lambda job: job.created_at, reverse=True)

    async def get_job(self, job_id: str) -> Optional[JobRecord]:
        return self._jobs.get(job_id)

    async def delete_job(self, job_id: str) -> Optional[JobRecord]:
        async with self._lock:
            job = self._jobs.pop(job_id, None)
            if job is None:
                return None

            work_dir = Path(settings.work_dir) / job_id
            if work_dir.exists():
                shutil.rmtree(work_dir, ignore_errors=True)
            return job

    async def update_job(self, job: JobRecord, **kwargs) -> JobRecord:
        async with self._lock:
            for key, value in kwargs.items():
                setattr(job, key, value)
            job.updated_at = _utcnow()
            return job

    async def get_latest_step(self, job_id: str, step_name: str) -> Optional[StepOutputRecord]:
        job = self._jobs.get(job_id)
        if job is None:
            return None

        matches = [step for step in job.step_outputs if step.step_name == step_name]
        if not matches:
            return None
        return max(matches, key=lambda step: step.attempt_number)

    async def save_step(
        self,
        job_id: str,
        step_name: str,
        status: str,
        text_content: Optional[str] = None,
        file_path: Optional[str] = None,
        metadata_json: Optional[str] = None,
        attempt_number: Optional[int] = None,
    ) -> StepOutputRecord:
        async with self._lock:
            job = self._jobs[job_id]
            if attempt_number is None:
                latest = None
                matches = [step for step in job.step_outputs if step.step_name == step_name]
                if matches:
                    latest = max(matches, key=lambda step: step.attempt_number)
                attempt_number = 1 if latest is None else latest.attempt_number + 1

            step = StepOutputRecord(
                id=self._next_step_id,
                job_id=job_id,
                step_name=step_name,
                status=status,
                text_content=text_content,
                file_path=file_path,
                metadata_json=metadata_json,
                attempt_number=attempt_number,
            )
            self._next_step_id += 1
            job.step_outputs.append(step)
            job.updated_at = _utcnow()
            return step

    async def reset_downstream(self, job: JobRecord, step_name: str, step_order: list[str]) -> None:
        async with self._lock:
            idx = step_order.index(step_name)
            downstream = set(step_order[idx + 1 :])
            if downstream:
                job.step_outputs = [step for step in job.step_outputs if step.step_name not in downstream]
            job.final_video_path = None
            job.updated_at = _utcnow()

    async def approve_step(self, job_id: str, step_name: str) -> Optional[StepOutputRecord]:
        async with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None

            matches = [step for step in job.step_outputs if step.step_name == step_name]
            if not matches:
                return None

            step = max(matches, key=lambda item: item.attempt_number)
            step.status = "approved"
            job.updated_at = _utcnow()
            return step


store = InMemoryJobStore()
