"""App settings, read from environment variables (and backend/.env if it exists).

Secrets such as OPENROUTER_API_KEY live ONLY here on the backend. The React app
never sees them: it calls our API, and our API calls the AI.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value not in (None, "") else default


class Settings:
    """All settings in one object. Values are read when the object is created, so tests can
    create a fresh Settings() after changing environment variables."""

    def __init__(self) -> None:
        # ---- app
        self.database_url: str = os.getenv("DATABASE_URL") or f"sqlite:///{BACKEND_DIR / 'beav.db'}"
        # DEV_MODE turns on demo-only behavior: the prototype demo tokens, "simulate Telegram
        # verification" and the /api/v1/dev/* alert-demo routes. It FAILS CLOSED: if the variable is
        # missing (e.g. a server where nobody set it), demo behavior is OFF. Set DEV_MODE=true in your
        # local backend/.env to use the demo.
        self.dev_mode: bool = _bool("DEV_MODE", False)
        self.frontend_url: str = (os.getenv("FRONTEND_URL") or "http://localhost:5173").rstrip("/")
        self.session_days: int = _int("SESSION_DAYS", 7)

        # ---- Telegram (optional)
        self.telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN") or ""
        self.telegram_bot_username: str = os.getenv("TELEGRAM_BOT_USERNAME") or "beav_volunteer_bot"
        self.telegram_alert_chat_id: str = os.getenv("TELEGRAM_ALERT_CHAT_ID") or ""

        # ---- AI (OpenRouter, OpenAI-compatible API)
        # AI_PROVIDER=openrouter -> call the model (needs OPENROUTER_API_KEY)
        # AI_PROVIDER=rules      -> never call the model, always use the built-in rules
        self.ai_provider: str = (os.getenv("AI_PROVIDER") or "openrouter").lower()
        self.openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY") or ""
        self.ai_base_url: str = (os.getenv("AI_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
        self.ai_model: str = os.getenv("AI_MODEL") or "nvidia/nemotron-3.5-super-vl:free"
        self.ai_timeout_seconds: int = _int("AI_TIMEOUT_SECONDS", 25)
        # Nemotron "thinks" before it answers. low = shorter thinking = faster answers.
        self.ai_reasoning_effort: str = os.getenv("AI_REASONING_EFFORT") or "low"
        # Privacy (see app/ai/privacy.py): volunteers' free-text answers are NOT sent to the AI unless
        # this is switched on. Even then, answers that look like they contain identifiers are dropped.
        self.ai_send_free_text: bool = _bool("AI_SEND_FREE_TEXT", False)

        # ---- how long codes / invitations stay valid
        self.verify_code_minutes: int = 30
        self.invitation_days: int = 7

    @property
    def ai_enabled(self) -> bool:
        """True when the backend should try the AI model before the backup rules."""
        return self.ai_provider == "openrouter" and bool(self.openrouter_api_key)


settings = Settings()
