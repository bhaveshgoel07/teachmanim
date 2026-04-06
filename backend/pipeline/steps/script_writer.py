import logging
from typing import Optional

from prompts import render_prompt
from services import llm

logger = logging.getLogger(__name__)

def _block(label: str, value: Optional[str]) -> str:
    if not value:
        return ""
    return f"{label}:\n{value.strip()}\n\n"


async def plan_concept(
    topic: str,
    target_audience: str,
    duration_minutes: float,
    feedback: Optional[str] = None,
    previous_plan: Optional[str] = None,
) -> str:
    prompt = render_prompt(
        "script_plan",
        topic=topic,
        target_audience=target_audience,
        duration_minutes=duration_minutes,
        previous_plan_block=_block("Previous concept plan", previous_plan),
        feedback_block=_block("Revision request", feedback),
    )
    return await llm.generate_text(prompt, max_tokens=1024, temperature=0.7)


async def generate_narration(
    topic: str,
    concept_plan: str,
    target_audience: str,
    duration_seconds: int,
    feedback: Optional[str] = None,
    previous_narration: Optional[str] = None,
) -> str:
    word_count = int(duration_seconds * 2.5)  # ~150 wpm
    prompt = render_prompt(
        "script_narration",
        topic=topic,
        concept_plan=concept_plan,
        target_audience=target_audience,
        duration_seconds=duration_seconds,
        word_count=word_count,
        previous_narration_block=_block("Previous narration", previous_narration),
        feedback_block=_block("Revision request", feedback),
    )
    raw = await llm.generate_text(prompt, max_tokens=512, temperature=0.6)
    return _clean_narration(raw)


def _clean_narration(text: str) -> str:
    cleaned = text.strip()
    for prefix in ("Narration Script:", "Script:", "Narration:", "Text:"):
        if cleaned.lower().startswith(prefix.lower()):
            cleaned = cleaned[len(prefix):].strip()
            break
    cleaned = cleaned.lstrip("\n").strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned
