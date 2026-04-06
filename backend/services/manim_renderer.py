import asyncio
import logging
import os
import shutil
from pathlib import Path
from typing import Optional

from config import PROJECT_ROOT

logger = logging.getLogger(__name__)

QUALITY_MAP = {
    "low": "-ql",
    "medium": "-qm",
    "high": "-qh",
    "production": "-qp",
}


async def render_local(
    code: str,
    scene_name: str,
    output_dir: Path,
    quality: str = "medium",
    expected_duration: float | None = None,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    script_path = output_dir / "animation.py"
    script_path.write_text(code, encoding="utf-8")

    quality_flag = QUALITY_MAP.get(quality, "-qm")
    venv_manim = PROJECT_ROOT / ".venv" / "bin" / "manim"
    manim_cmd = str(venv_manim) if venv_manim.exists() else "manim"
    if not shutil.which(manim_cmd):
        raise RuntimeError(
            "Manim is not installed. Install the `manim` package in the backend environment before rendering."
        )

    env = os.environ.copy()
    venv_path = PROJECT_ROOT / ".venv"
    if venv_path.exists():
        env["VIRTUAL_ENV"] = str(venv_path)
        env["PATH"] = f"{venv_path / 'bin'}:{env.get('PATH', '')}"

    cmd = [
        manim_cmd,
        "render",
        quality_flag,
        "--format",
        "mp4",
        "--media_dir",
        str(output_dir / "media"),
        str(script_path),
        scene_name,
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        combined = "\n".join(
            part for part in [stdout.decode(errors="replace"), stderr.decode(errors="replace")] if part.strip()
        )
        error_log = output_dir / "render_error.log"
        error_log.write_text(combined, encoding="utf-8")
        logger.warning("Manim render failed for %s: %s", scene_name, combined[:500])
        raise RuntimeError(
            "Manim render failed. Check the generated code and render logs.\n\n"
            f"{_trim_render_error(combined)}"
        )

    video = _find_output(output_dir, scene_name)
    if not video:
        raise RuntimeError("Manim finished without producing an MP4 output")

    final = output_dir / f"{scene_name}.mp4"
    if video != final:
        shutil.copy2(video, final)
    return final


def _find_output(directory: Path, scene_name: str) -> Optional[Path]:
    for mp4 in directory.rglob(f"{scene_name}.mp4"):
        return mp4
    for mp4 in directory.rglob("*.mp4"):
        if scene_name.lower() in mp4.stem.lower():
            return mp4
    return None


def _trim_render_error(text: str, max_lines: int = 20) -> str:
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "No stderr output was captured from Manim."
    return "\n".join(lines[-max_lines:])
