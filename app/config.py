import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./event_agent.db")
    agent_backend: str = os.getenv("AGENT_BACKEND", "mock").lower()

    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    boat_api_key: str = os.getenv("BOAT_API_KEY", "")
    boat_base_url: str = os.getenv("BOAT_BASE_URL", "https://boat.dev/api/v1")

    anchor_api_key: str = os.getenv("ANCHOR_API_KEY", "")
    anchor_base_url: str = os.getenv("ANCHOR_BASE_URL", "https://api.anchorbrowser.io/v1")


settings = Settings()
