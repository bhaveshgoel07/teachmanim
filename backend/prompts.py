from pathlib import Path

from config import PROJECT_ROOT

PROMPTS_DIR = PROJECT_ROOT / "prompts"

_prompt_cache: dict[str, str] = {}


def load_prompt(name: str) -> str:
    if name not in _prompt_cache:
        path = PROMPTS_DIR / f"{name}.md"
        _prompt_cache[name] = path.read_text(encoding="utf-8").strip()
    return _prompt_cache[name]


def render_prompt(name: str, **kwargs) -> str:
    return load_prompt(name).format(**kwargs)
