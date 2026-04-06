import asyncio
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


async def get_duration(file_path: str | Path) -> float:
    """Get duration of a media file in seconds using ffprobe."""
    proc = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(file_path),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    data = json.loads(stdout)
    return float(data["format"]["duration"])


async def sync_merge(
    video_path: str | Path,
    audio_path: str | Path,
    output_path: str | Path,
) -> str:
    """Merge video and audio with proper sync handling.

    If video is shorter than audio: freeze last frame to match audio.
    If video is longer than audio: trim video to audio length.
    Never uses -shortest (which silently truncates).
    """
    video_dur = await get_duration(video_path)
    audio_dur = await get_duration(audio_path)
    output = str(output_path)

    logger.info(f"Sync merge: video={video_dur:.2f}s, audio={audio_dur:.2f}s")

    if video_dur < audio_dur - 0.5:
        # Video too short — freeze last frame to fill gap
        logger.info("Video shorter than audio — using tpad to freeze last frame")
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-vf", f"tpad=stop_mode=clone:stop_duration={audio_dur - video_dur:.2f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v", "-map", "1:a",
            output,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
    elif video_dur > audio_dur + 0.5:
        # Video longer — trim to audio length
        logger.info("Video longer than audio — trimming video")
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-t", f"{audio_dur:.2f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v", "-map", "1:a",
            output,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
    else:
        # Close enough — simple merge
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v", "-map", "1:a",
            output,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )

    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg merge failed: {stderr.decode()}")

    logger.info(f"Merged output: {output}")
    return output
