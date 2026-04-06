import json
import logging
from pathlib import Path
from typing import Optional

from config import settings
from pipeline.steps import audio_generator, code_generator, renderer, script_writer, sync_merger
from schemas import WSMessage
from store import InMemoryJobStore, JobRecord, StepOutputRecord

logger = logging.getLogger(__name__)

STEP_ORDER = ["script", "code", "render", "audio", "merge"]


class PipelineManager:
    """Step-by-step orchestrator that pauses for user review between steps."""

    def __init__(self, store: InMemoryJobStore, ws_send=None):
        self.store = store
        self.ws_send = ws_send

    async def _emit(self, event: str, step: str = None, **kwargs):
        if self.ws_send:
            msg = WSMessage(event=event, step=step, **kwargs)
            await self.ws_send(msg.model_dump())

    async def _save_step(
        self,
        job_id: str,
        step_name: str,
        status: str,
        text_content: str = None,
        file_path: str = None,
        metadata: dict = None,
        attempt: int | None = None,
    ) -> StepOutputRecord:
        return await self.store.save_step(
            job_id=job_id,
            step_name=step_name,
            status=status,
            text_content=text_content,
            file_path=file_path,
            metadata_json=json.dumps(metadata) if metadata else None,
            attempt_number=attempt,
        )

    async def _update_job(self, job: JobRecord, **kwargs):
        await self.store.update_job(job, **kwargs)

    def _job_dir(self, job_id: str) -> Path:
        path = Path(settings.work_dir) / job_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    async def _reset_downstream(self, job: JobRecord, step_name: str):
        await self.store.reset_downstream(job, step_name, STEP_ORDER)

    async def run_step(self, job: JobRecord, step_name: str, **kwargs) -> StepOutputRecord:
        kwargs["prior_steps"] = {
            name: await self._get_latest_step(job.id, name)
            for name in STEP_ORDER
        }
        await self._reset_downstream(job, step_name)
        await self._update_job(job, status="running", current_step=step_name, error_message=None)
        await self._emit("step_started", step=step_name, message=f"Running {step_name}...")

        try:
            if step_name == "script":
                return await self._run_script(job, **kwargs)
            if step_name == "audio":
                return await self._run_audio(job, **kwargs)
            if step_name == "code":
                return await self._run_code(job, **kwargs)
            if step_name == "render":
                return await self._run_render(job, **kwargs)
            if step_name == "merge":
                return await self._run_merge(job, **kwargs)
            raise ValueError(f"Unknown step: {step_name}")
        except Exception as exc:
            logger.error("Step %s failed for job %s: %s", step_name, job.id, exc)
            step_out = await self._save_step(job.id, step_name, "failed", text_content=str(exc))
            await self._update_job(job, status="paused", error_message=str(exc))
            await self._emit("step_failed", step=step_name, message=str(exc))
            return step_out

    async def _get_latest_step(self, job_id: str, step_name: str) -> Optional[StepOutputRecord]:
        return await self.store.get_latest_step(job_id, step_name)

    async def _run_script(self, job: JobRecord, **kwargs) -> StepOutputRecord:
        previous = await self._get_latest_step(job.id, "script")
        previous_plan = None
        previous_narration = None
        if previous and previous.text_content:
            try:
                previous_data = json.loads(previous.text_content)
                previous_plan = previous_data.get("concept_plan")
                previous_narration = previous_data.get("narration")
            except json.JSONDecodeError:
                logger.warning("Could not decode previous script output for job %s", job.id)

        feedback = kwargs.get("feedback")

        await self._emit("progress", step="script", progress=0.1, message="Planning concept...")
        concept = await script_writer.plan_concept(
            job.topic,
            job.target_audience,
            job.duration_minutes,
            feedback=feedback,
            previous_plan=previous_plan,
        )

        await self._emit("progress", step="script", progress=0.5, message="Generating narration...")
        duration_secs = int(job.duration_minutes * 60)
        narration = kwargs.get("edited_content")
        if not narration:
            narration = await script_writer.generate_narration(
                job.topic,
                concept,
                job.target_audience,
                duration_secs,
                feedback=feedback,
                previous_narration=previous_narration,
            )

        combined = json.dumps({"concept_plan": concept, "narration": narration})
        step_out = await self._save_step(
            job.id,
            "script",
            "completed",
            text_content=combined,
            metadata={"concept_plan": concept},
        )
        await self._update_job(job, status="paused", current_step="script")
        await self._emit("awaiting_review", step="script", data={"concept_plan": concept, "narration": narration})
        return step_out

    async def _run_audio(self, job: JobRecord, **kwargs) -> StepOutputRecord:
        render_step = await self._get_latest_step(job.id, "render")
        if not render_step or render_step.status != "approved":
            raise RuntimeError("Render step must be approved before audio")

        script_step = await self._get_latest_step(job.id, "script")
        if not script_step or script_step.status not in ("completed", "approved"):
            raise RuntimeError("Script step must be completed before audio")

        data = json.loads(script_step.text_content)
        narration = kwargs.get("edited_content") or data["narration"]
        concept_plan = data["concept_plan"]
        feedback = kwargs.get("feedback")
        if feedback and not kwargs.get("edited_content"):
            narration = await script_writer.generate_narration(
                job.topic,
                concept_plan,
                job.target_audience,
                int(job.duration_minutes * 60),
                feedback=feedback,
                previous_narration=narration,
            )

        audio_path = self._job_dir(job.id) / "narration.mp3"
        await self._emit("progress", step="audio", progress=0.3, message="Generating TTS audio...")
        result = await audio_generator.generate_audio(narration, audio_path)

        step_out = await self._save_step(
            job.id,
            "audio",
            "completed",
            text_content=narration,
            file_path=str(audio_path),
            metadata=result,
        )
        await self._update_job(job, status="paused", current_step="audio")
        await self._emit(
            "awaiting_review",
            step="audio",
            data={"duration_seconds": result["duration_seconds"], "file_path": str(audio_path)},
        )
        return step_out

    async def _run_code(self, job: JobRecord, **kwargs) -> StepOutputRecord:
        script_step = await self._get_latest_step(job.id, "script")
        if not script_step or script_step.status not in ("completed", "approved"):
            raise RuntimeError("Script step must be completed before code")

        script_data = json.loads(script_step.text_content)
        concept_plan = script_data["concept_plan"]
        narration = script_data["narration"]
        duration = job.duration_minutes * 60

        await self._emit("progress", step="code", progress=0.3, message="Generating Manim code...")

        feedback = kwargs.get("feedback")
        prior_steps = kwargs.get("prior_steps") or {}
        previous_step = await self._get_latest_step(job.id, "code")
        previous_render = prior_steps.get("render")
        previous_error = None
        if previous_render and previous_render.status == "failed" and previous_render.text_content:
            previous_error = previous_render.text_content
        elif previous_step and previous_step.status == "failed" and previous_step.text_content:
            previous_error = previous_step.text_content
        previous_code = kwargs.get("edited_content") or (
            previous_step.text_content if previous_step and previous_step.text_content else None
        )

        code = await code_generator.generate_manim_code(
            topic=job.topic,
            concept_plan=concept_plan,
            narration_text=narration,
            duration_seconds=duration,
            previous_code=previous_code,
            previous_error=previous_error,
            revision_feedback=feedback,
        )

        step_out = await self._save_step(
            job.id,
            "code",
            "completed",
            text_content=code,
            metadata={"target_duration": duration},
        )
        await self._update_job(job, status="paused", current_step="code")
        await self._emit("awaiting_review", step="code", data={"code": code, "target_duration": duration})
        return step_out

    async def _run_render(self, job: JobRecord, **kwargs) -> StepOutputRecord:
        code_step = await self._get_latest_step(job.id, "code")
        if not code_step or code_step.status not in ("completed", "approved"):
            raise RuntimeError("Code step must be completed before render")

        code = kwargs.get("edited_content") or code_step.text_content
        scene_name = code_generator.extract_scene_name(code)
        render_dir = self._job_dir(job.id) / "render"
        expected_dur = job.duration_minutes * 60

        await self._emit("progress", step="render", progress=0.3, message="Rendering animation...")
        result = await renderer.render_animation(code, scene_name, render_dir, job.quality, expected_dur)

        step_out = await self._save_step(
            job.id,
            "render",
            "completed",
            file_path=result["video_path"],
            metadata=result,
        )
        await self._update_job(job, status="paused", current_step="render")
        await self._emit("awaiting_review", step="render", data=result)
        return step_out

    async def _run_merge(self, job: JobRecord, **kwargs) -> StepOutputRecord:
        del kwargs
        render_step = await self._get_latest_step(job.id, "render")
        audio_step = await self._get_latest_step(job.id, "audio")

        if not render_step or render_step.status not in ("completed", "approved"):
            raise RuntimeError("Render step must be completed/approved before merge")
        if not audio_step or audio_step.status not in ("completed", "approved"):
            raise RuntimeError("Audio step must be completed/approved before merge")

        video_path = Path(render_step.file_path)
        audio_path = Path(audio_step.file_path)
        output_name = f"{job.topic.replace(' ', '_')}_{job.id[:8]}.mp4"
        output_path = Path(settings.output_dir) / output_name

        await self._emit("progress", step="merge", progress=0.5, message="Merging audio and video...")
        result = await sync_merger.merge(video_path, audio_path, output_path)

        step_out = await self._save_step(
            job.id,
            "merge",
            "completed",
            file_path=result["output_path"],
            metadata=result,
        )
        await self._update_job(job, status="completed", current_step="merge", final_video_path=result["output_path"])
        await self._emit("job_completed", data={"video_url": f"/outputs/{output_name}"})
        return step_out
