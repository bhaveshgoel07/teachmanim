import os
from pathlib import Path

from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parent


class Settings(BaseSettings):
    mock_generations: bool = True
    huggingface_api_key: str = ""
    elevenlabs_api_key: str = ""
    llm_api_base: str = "https://router.huggingface.co/v1"
    llm_text_model: str = "Qwen/Qwen3.5-122B-A10B:novita"
    llm_code_model: str = "Qwen/Qwen3.5-122B-A10B:novita"
    llm_request_timeout_seconds: int = 300
    llm_max_retries: int = 2
    llm_retry_backoff_seconds: float = 2.0
    tts_provider: str = "edge-tts"
    tts_voice: str = "aria"
    output_dir: str = str(PROJECT_ROOT / "outputs")
    work_dir: str = str(PROJECT_ROOT / "work")
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    model_config = {"env_file": str(PROJECT_ROOT / ".env"), "extra": "ignore"}


settings = Settings()

os.makedirs(settings.output_dir, exist_ok=True)
os.makedirs(settings.work_dir, exist_ok=True)
