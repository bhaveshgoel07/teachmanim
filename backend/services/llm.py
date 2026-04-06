import asyncio
import json
import logging
import re
import socket
import time
from urllib import error, request
from typing import Optional

from config import settings

logger = logging.getLogger(__name__)


async def generate_text(prompt: str, max_tokens: int = 1024, temperature: float = 0.7, model: Optional[str] = None) -> str:
    if settings.mock_generations:
        return _mock_text_response(prompt)
    return await _generate_live_text(
        prompt=prompt,
        max_tokens=max_tokens,
        temperature=temperature,
        model=model or settings.llm_text_model,
        json_mode="Return a valid JSON object" in prompt,
    )


async def generate_code(prompt: str, max_tokens: int = 2048, temperature: float = 0.3, model: Optional[str] = None) -> str:
    if settings.mock_generations:
        return _mock_code_response(prompt)
    return await _generate_live_text(
        prompt=prompt,
        max_tokens=max_tokens,
        temperature=temperature,
        model=model or settings.llm_code_model,
    )


async def _generate_live_text(
    prompt: str,
    max_tokens: int,
    temperature: float,
    model: str,
    json_mode: bool = False,
) -> str:
    if not settings.huggingface_api_key:
        raise RuntimeError("HUGGINGFACE_API_KEY is required when MOCK_GENERATIONS is false")

    payload: dict[str, object] = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt,
                    }
                ],
            }
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    return await asyncio.to_thread(
        _post_chat_completion,
        payload,
        timeout_seconds=settings.llm_request_timeout_seconds,
        max_retries=settings.llm_max_retries,
        retry_backoff_seconds=settings.llm_retry_backoff_seconds,
    )


def _post_chat_completion(
    payload: dict[str, object],
    timeout_seconds: int,
    max_retries: int,
    retry_backoff_seconds: float,
) -> str:
    endpoint = f"{settings.llm_api_base.rstrip('/')}/chat/completions"
    request_body = json.dumps(payload).encode("utf-8")
    attempts = max_retries + 1

    for attempt in range(attempts):
        req = request.Request(
            endpoint,
            data=request_body,
            headers={
                "Authorization": f"Bearer {settings.huggingface_api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=timeout_seconds) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return _extract_response_text(body)
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if attempt < max_retries and _should_retry_http_status(exc.code):
                _sleep_before_retry(attempt, max_retries, retry_backoff_seconds, f"HTTP {exc.code}")
                continue
            logger.error("LLM request failed with HTTP %s: %s", exc.code, detail[:500])
            raise RuntimeError(f"LLM request failed with HTTP {exc.code}: {detail[:500]}") from exc
        except (error.URLError, TimeoutError, socket.timeout) as exc:
            reason = _describe_network_error(exc)
            if attempt < max_retries and _is_retryable_network_error(exc):
                _sleep_before_retry(attempt, max_retries, retry_backoff_seconds, reason)
                continue
            logger.error("LLM request failed: %s", reason)
            raise RuntimeError(f"LLM request failed: {reason}") from exc

    raise RuntimeError("LLM request failed after retrying")


def _sleep_before_retry(attempt: int, max_retries: int, retry_backoff_seconds: float, reason: str) -> None:
    delay = retry_backoff_seconds * (2 ** attempt)
    logger.warning(
        "Retrying LLM request after attempt %s/%s due to %s; sleeping %.1fs",
        attempt + 1,
        max_retries + 1,
        reason,
        delay,
    )
    time.sleep(delay)


def _should_retry_http_status(status_code: int) -> bool:
    return status_code in (408, 429) or status_code >= 500


def _is_retryable_network_error(exc: Exception) -> bool:
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return True
    if isinstance(exc, error.URLError):
        return isinstance(exc.reason, (TimeoutError, socket.timeout))
    return False


def _describe_network_error(exc: Exception) -> str:
    if isinstance(exc, error.URLError):
        return str(exc.reason)
    return str(exc)


def _extract_response_text(body: dict[str, object]) -> str:
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise RuntimeError("LLM response did not include any choices")

    message = choices[0].get("message", {})
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        text_parts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        combined = "".join(text_parts).strip()
        if combined:
            return combined

    raise RuntimeError("LLM response did not include text content")


def _extract(prompt: str, label: str, fallback: str = "") -> str:
    match = re.search(rf"{re.escape(label)}:\s*(.+)", prompt)
    return match.group(1).strip() if match else fallback


def _mock_text_response(prompt: str) -> str:
    topic = _extract(prompt, "Topic", "the topic")
    audience = _extract(prompt, "Audience", "general")

    if "Return a valid JSON object" in prompt:
        return (
            "{\n"
            f'  "learning_objectives": ["Explain the core idea behind {topic}", "Connect the visuals to the concept in plain language"],\n'
            f'  "visual_metaphors": ["Use simple shapes to represent {topic}", "Show one transformation that makes the idea intuitive"],\n'
            '  "scene_flow": [\n'
            '    {\n'
            '      "timestamp": "0:00-0:20",\n'
            f'      "action": "Introduce {topic} with a title card and one anchor visual.",\n'
            f'      "voiceover": "Set up what {topic} means and why it matters."\n'
            "    },\n"
            '    {\n'
            '      "timestamp": "0:20-0:50",\n'
            '      "action": "Break the idea into two simple visual steps and highlight the key change.",\n'
            '      "voiceover": "Walk through the mechanism in plain language."\n'
            "    },\n"
            '    {\n'
            '      "timestamp": "0:50-1:10",\n'
            '      "action": "Summarize the takeaway with a clean comparison layout.",\n'
            '      "voiceover": "Reinforce the main intuition and next thing to remember."\n'
            "    }\n"
            "  ],\n"
            f'  "estimated_educational_value": "A concise walkthrough of {topic} tuned for {audience} learners."\n'
            "}"
        )

    duration_match = re.search(r"Approximate target word count:\s*(\d+)", prompt)
    word_count = int(duration_match.group(1)) if duration_match else 120
    sentences = [
        f"Let us build an intuition for {topic}.",
        f"For a {audience} audience, we will keep the explanation concrete and visual.",
        f"First we identify the key moving parts behind {topic}.",
        "Then we compare the starting state to the transformed state.",
        "That contrast makes the rule easier to remember.",
        "By the end, the viewer should see both the pattern and the reason it works.",
    ]
    text = " ".join(sentences)
    words = text.split()
    if len(words) < word_count:
        filler = f" This example keeps circling back to the core idea of {topic} so each visual beat supports the explanation."
        while len(words) < word_count:
            words.extend(filler.split())
    return " ".join(words[:word_count]).strip()


def _mock_code_response(prompt: str) -> str:
    topic = _extract(prompt, "Topic", "Topic").replace('"', '\\"')
    return f"""from manim import *


class GenScene(MovingCameraScene):
    def construct(self):
        self.camera.background_color = WHITE

        title = Text("{topic}", font_size=40, color=BLACK)
        subtitle = Text("Teaching preview", font_size=24, color=GRAY_B).next_to(title, DOWN, buff=0.25)
        divider = Line(LEFT * 5, RIGHT * 5, color=GRAY_C).next_to(subtitle, DOWN, buff=0.4)

        cards = VGroup(*[
            RoundedRectangle(width=3.4, height=1.9, corner_radius=0.18, color=color, fill_color=color, fill_opacity=0.08)
            for color in (BLUE_D, TEAL_D, GOLD_D)
        ]).arrange(RIGHT, buff=0.45).shift(DOWN * 1.2)
        labels = VGroup(
            Text("Idea", font_size=26, color=BLACK).move_to(cards[0]),
            Text("Process", font_size=26, color=BLACK).move_to(cards[1]),
            Text("Takeaway", font_size=26, color=BLACK).move_to(cards[2]),
        )
        arrows = VGroup(
            Arrow(cards[0].get_right(), cards[1].get_left(), buff=0.12, color=GRAY_B),
            Arrow(cards[1].get_right(), cards[2].get_left(), buff=0.12, color=GRAY_B),
        )
        summary = Text(
            "Explain the topic with one clean visual chain.",
            font_size=26,
            color=BLACK,
        ).next_to(cards, DOWN, buff=0.75)

        self.play(FadeIn(title, shift=UP * 0.3), FadeIn(subtitle, shift=UP * 0.2), run_time=1.1)
        self.play(Create(divider), run_time=0.5)
        self.wait(0.2)
        self.play(LaggedStart(*[DrawBorderThenFill(card) for card in cards], lag_ratio=0.15), run_time=1.4)
        self.play(LaggedStart(*[Write(label) for label in labels], lag_ratio=0.12), run_time=1.0)
        self.play(LaggedStart(*[GrowArrow(arrow) for arrow in arrows], lag_ratio=0.15), run_time=0.9)
        self.wait(0.3)
        self.play(Write(summary), run_time=1.1)
        self.play(Indicate(cards[1], color=TEAL_D), run_time=0.8)
        self.wait(1.2)
"""
