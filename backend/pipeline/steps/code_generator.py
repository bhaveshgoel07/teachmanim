import ast
import logging
import re
from typing import Optional

from prompts import render_prompt
from services import llm

logger = logging.getLogger(__name__)

UNSAFE_PATTERNS = [
    (r"\bSVGMobject\b", "SVGMobject is unavailable — use basic shapes instead"),
    (r"\bImageMobject\b", "ImageMobject requires external files — use shapes/text instead"),
    (r"\bBarChart\b", "BarChart has version issues — build charts from Rectangle groups"),
    (r"\bTable\b\(", "Table has version issues — build tables from VGroup/Rectangle"),
    (r'\.get_graph_label\b', "get_graph_label is removed — use Text().next_to() for graph labels"),
    (r'\.add_coordinates\b', "add_coordinates is removed — build tick labels manually"),
]


async def generate_manim_code(
    topic: str,
    concept_plan: str,
    narration_text: str,
    duration_seconds: float,
    max_retries: int = 4,
    previous_code: Optional[str] = None,
    previous_error: Optional[str] = None,
    revision_feedback: Optional[str] = None,
) -> str:
    code = previous_code
    error = previous_error

    for attempt in range(max_retries):
        logger.info("Code generation attempt %d/%d", attempt + 1, max_retries)

        if code and revision_feedback:
            prompt = render_prompt(
                "manim_revision",
                previous_code=code,
                feedback=revision_feedback,
                topic=topic,
                concept_plan=concept_plan,
                narration_text=narration_text,
                duration_seconds=duration_seconds,
            )
        elif code and error:
            prompt = render_prompt(
                "manim_repair",
                previous_code=code,
                error_message=error,
                topic=topic,
                concept_plan=concept_plan,
                duration_seconds=duration_seconds,
            )
        else:
            prompt = render_prompt(
                "manim_code",
                topic=topic,
                concept_plan=concept_plan,
                narration_text=narration_text,
                duration_seconds=duration_seconds,
                feedback_block=_feedback_block(revision_feedback),
            )

        raw = await llm.generate_code(prompt, max_tokens=4096, temperature=0.25)
        code = _extract_python(raw)
        revision_feedback = None

        syntax_err = _validate_syntax(code)
        if syntax_err:
            logger.warning("Syntax error: %s", syntax_err)
            error = f"Syntax Error:\n{syntax_err}"
            continue

        if not _has_scene_class(code):
            logger.warning("No Scene class found")
            error = (
                "The code does not contain a Scene class. "
                "Create a class named GenScene inheriting from MovingCameraScene."
            )
            continue

        scene_name = extract_scene_name(code)
        if scene_name != "GenScene":
            code = _rename_scene_class(code, scene_name, "GenScene")

        unsafe = _check_unsafe_patterns(code)
        if unsafe:
            logger.warning("Unsafe pattern detected: %s", unsafe)
            error = unsafe
            continue

        quality_err = _validate_scene_quality(code)
        if quality_err:
            logger.warning("Low-quality scene: %s", quality_err)
            error = quality_err
            continue

        import_err = _validate_imports(code)
        if import_err:
            logger.warning("Import issue: %s", import_err)
            error = import_err
            continue

        logger.info("Valid code generated on attempt %d", attempt + 1)
        return code

    raise RuntimeError(f"Failed to generate valid Manim code after {max_retries} attempts")


def _feedback_block(feedback: Optional[str]) -> str:
    if not feedback:
        return ""
    return f"Human guidance:\n{feedback.strip()}\n"


def extract_scene_name(code: str) -> str:
    patterns = [
        r"class\s+(\w+)\s*\(\s*\w*Scene\s*\)",
        r"class\s+(\w+)\s*\(",
    ]
    for p in patterns:
        m = re.search(p, code)
        if m:
            return m.group(1)
    return "GenScene"


def _rename_scene_class(code: str, old_name: str, new_name: str) -> str:
    return re.sub(
        rf"\bclass\s+{re.escape(old_name)}\b",
        f"class {new_name}",
        code,
        count=1,
    )


def _extract_python(text: str) -> str:
    if "```python" in text:
        start = text.find("```python") + 9
        end = text.find("```", start)
        return text[start: len(text) if end == -1 else end].strip()
    if "```" in text:
        start = text.find("```") + 3
        end = text.find("```", start)
        return text[start: len(text) if end == -1 else end].strip()
    return text.strip()


def _validate_syntax(code: str) -> Optional[str]:
    try:
        ast.parse(code)
        return None
    except SyntaxError as e:
        return f"Line {e.lineno}: {e.msg}"


def _has_scene_class(code: str) -> bool:
    if re.search(r"class\s+\w+\s*\(\s*\w*Scene\s*\)", code):
        return True
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    if isinstance(base, ast.Name) and "Scene" in base.id:
                        return True
    except Exception:
        pass
    return False


def _check_unsafe_patterns(code: str) -> Optional[str]:
    for pattern, message in UNSAFE_PATTERNS:
        if re.search(pattern, code):
            return message
    return None


def _validate_imports(code: str) -> Optional[str]:
    if not re.search(r"from\s+manim\s+import", code):
        return "Missing 'from manim import *' — add it at the top of the file."
    return None


def _validate_scene_quality(code: str) -> Optional[str]:
    play_count = len(re.findall(r"\bself\.play\s*\(", code))
    if play_count < 3:
        return (
            "The scene has only {0} self.play() calls — too static. "
            "Add at least 5 animation beats using self.play() to teach the topic "
            "step by step."
        ).format(play_count)

    if "background_color = WHITE" not in code and "background_color=WHITE" not in code:
        return "Set self.camera.background_color = WHITE at the start of construct()."

    if re.search(r'font_size\s*=', code):
        mathtex_with_fontsize = re.search(r'(MathTex|Tex)\s*\([^)]*font_size\s*=', code)
        if mathtex_with_fontsize:
            return (
                "Do not pass font_size= to MathTex or Tex — it causes a TypeError. "
                "Use .scale() instead."
            )

    return None
