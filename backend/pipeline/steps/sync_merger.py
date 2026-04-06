import logging
from pathlib import Path

from services.ffmpeg import sync_merge

logger = logging.getLogger(__name__)


async def merge(video_path: Path, audio_path: Path, output_path: Path) -> dict:
    """Sync-aware merge of video and audio.

    Handles mismatched durations (freeze-frame or trim) instead of using -shortest.
    """
    output = await sync_merge(video_path, audio_path, output_path)
    return {"output_path": output}
