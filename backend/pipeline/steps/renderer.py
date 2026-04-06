import logging
from pathlib import Path

from services import ffmpeg as ffmpeg_service
from services.manim_renderer import render_local

logger = logging.getLogger(__name__)


async def render_animation(
    code: str,
    scene_name: str,
    output_dir: Path,
    quality: str = "medium",
    expected_duration: float | None = None,
) -> dict:
    """Render Manim animation and validate output duration.

    Returns dict with: video_path, duration_seconds
    """
    video_path = await render_local(code, scene_name, output_dir, quality, expected_duration)

    duration = await ffmpeg_service.get_duration(video_path)
    logger.info(f"Rendered video: {duration:.2f}s (expected: {expected_duration}s)")

    result = {
        "video_path": str(video_path),
        "duration_seconds": duration,
    }

    if expected_duration and duration < expected_duration * 0.3:
        logger.warning(
            f"Video too short ({duration:.1f}s vs expected {expected_duration:.1f}s)"
        )
        result["warning"] = "Video significantly shorter than expected"

    return result
