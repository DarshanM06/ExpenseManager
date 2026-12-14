import os
from pathlib import Path


def load_env(env_path: str = ".env") -> None:
    """Load key=value pairs from .env into os.environ without external dependencies."""
    path = Path(env_path)
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


load_env()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./expense_manager.db")
APP_SECRET_KEY = os.getenv("APP_SECRET_KEY", "change-me-in-production")
SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "spendwise_session")
SESSION_DURATION_DAYS = int(os.getenv("SESSION_DURATION_DAYS", "14"))

GROQ_API_URL = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_DEFAULT_MODEL = os.getenv("GROQ_DEFAULT_MODEL", "llama-3.3-70b-versatile")
