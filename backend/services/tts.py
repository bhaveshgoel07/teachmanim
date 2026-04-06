import asyncio
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_EDGE_VOICE = "en-US-AriaNeural"

EDGE_VOICES = {
    "aria": "en-US-AriaNeural",
    "guy": "en-US-GuyNeural",
    "jenny": "en-US-JennyNeural",
    "davis": "en-US-DavisNeural",
    "sara": "en-US-SaraNeural",
    "tony": "en-US-TonyNeural",
    "nancy": "en-US-NancyNeural",
    "andrew": "en-US-AndrewNeural",
}


async def generate_edge_tts(text: str, output_path: Path, voice: str = DEFAULT_EDGE_VOICE) -> dict[str, Any]:
    resolved_voice = EDGE_VOICES.get(voice.lower(), voice)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import edge_tts

    communicate = edge_tts.Communicate(text, resolved_voice)
    await communicate.save(str(output_path))

    file_size = output_path.stat().st_size
    if file_size < 1000:
        raise RuntimeError(f"edge-tts produced suspiciously small file ({file_size} bytes)")

    return {
        "provider": "edge-tts",
        "voice": resolved_voice,
        "output_path": str(output_path),
        "file_size_bytes": file_size,
        "text_length": len(text),
    }


async def generate_silent_audio(text: str, output_path: Path) -> dict[str, Any]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    estimated_duration = max(3, int(len(text.split()) / 2.4))
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=24000:cl=mono",
        "-t",
        str(estimated_duration),
        "-q:a",
        "9",
        "-acodec",
        "libmp3lame",
        str(output_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"Fallback audio generation failed: {stderr.decode()}")

    return {
        "provider": "silent-ffmpeg",
        "voice": "silent",
        "output_path": str(output_path),
        "file_size_bytes": output_path.stat().st_size,
        "text_length": len(text),
    }


async def generate_speech(
    text: str,
    output_path: Path,
    voice: str = "aria",
    provider: str = "edge-tts",
) -> dict[str, Any]:
    if provider != "edge-tts":
        logger.warning("Unsupported TTS provider '%s'; falling back to edge-tts", provider)
    try:
        return await generate_edge_tts(text, output_path, voice)
    except Exception as exc:
        logger.warning("edge-tts unavailable or failed (%s); using silent fallback", exc)
        return await generate_silent_audio(text, output_path)
