import logging
from pathlib import Path

from config import settings
from services import ffmpeg as ffmpeg_service
from services import tts

logger = logging.getLogger(__name__)


async def generate_audio(
    narration_text: str,
    output_path: Path,
    voice: str | None = None,
    provider: str | None = None,
) -> dict:
    """Generate TTS audio from narration text and measure exact duration.

    Returns dict with: output_path, duration_seconds, provider, file_size_bytes
    """
    result = await tts.generate_speech(
        text=narration_text,
        output_path=output_path,
        voice=voice or settings.tts_voice,
        provider=provider or settings.tts_provider,
    )

    # Measure exact duration with ffprobe
    duration = await ffmpeg_service.get_duration(output_path)
    result["duration_seconds"] = duration

    logger.info(f"Audio generated: {duration:.2f}s, {result.get('file_size_bytes', 0)} bytes")
    return result
