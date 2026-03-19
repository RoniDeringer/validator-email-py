from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_env: str
    llm_mode: str  # off|reply|classify|both
    log_level: str

    openai_api_key: str | None
    openai_base_url: str
    openai_model: str
    openai_timeout_s: float

    max_upload_mb: int


def _load_dotenv_if_present() -> None:
    """Load .env from project root (optional)."""
    try:
        from dotenv import load_dotenv  # type: ignore
    except Exception:
        return

    root = Path(__file__).resolve().parents[1]
    env_path = root / ".env"
    if env_path.exists():
        load_dotenv(env_path)


def load_settings() -> Settings:
    _load_dotenv_if_present()

    app_env = os.getenv("APP_ENV", "dev").strip()
    llm_mode = os.getenv("LLM_MODE", "both").strip().lower()

    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
        log_level = "INFO"

    openai_api_key = os.getenv("OPENAI_API_KEY")
    if openai_api_key:
        openai_api_key = openai_api_key.strip()
    if not openai_api_key:
        openai_api_key = None

    openai_base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com").strip().rstrip("/")
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    try:
        openai_timeout_s = float(os.getenv("OPENAI_TIMEOUT_S", "20"))
    except ValueError:
        openai_timeout_s = 20.0

    try:
        max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "10"))
    except ValueError:
        max_upload_mb = 10

    # Se não tem chave, LLM fica off automaticamente.
    if openai_api_key is None:
        llm_mode = "off"

    if llm_mode not in {"off", "reply", "classify", "both"}:
        llm_mode = "off"

    return Settings(
        app_env=app_env,
        llm_mode=llm_mode,
        log_level=log_level,
        openai_api_key=openai_api_key,
        openai_base_url=openai_base_url,
        openai_model=openai_model,
        openai_timeout_s=openai_timeout_s,
        max_upload_mb=max_upload_mb,
    )
