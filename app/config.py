import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./event_agent.db")
    agent_backend: str = os.getenv("AGENT_BACKEND", "anchor").lower()

    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    anchor_api_key: str = os.getenv("ANCHOR_API_KEY", "")
    anchor_base_url: str = os.getenv("ANCHOR_BASE_URL", "https://api.anchorbrowser.io/v1")

    convex_url: str = os.getenv("CONVEX_URL", "")
    sentry_dsn: str = os.getenv("SENTRY_DSN", "")
    supermemory_api_key: str = os.getenv("SUPERMEMORY_API_KEY", "")
    treg_api_key: str = os.getenv("TREG_API_KEY", "")
    treg_base_url: str = os.getenv("TREG_BASE_URL", "https://api.treg.to/v1")


settings = Settings()
