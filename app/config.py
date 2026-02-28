"""
Application configuration. Read from environment variables with sensible defaults.
Copy .env.example to .env and fill in your API keys.
"""
from __future__ import annotations
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

class Config:
    # LLM provider: 'openai' or 'claude'
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "openai")

    # OpenAI settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Anthropic / Claude settings
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20251101")

    # Database
    DB_PATH: str = os.getenv("DB_PATH", str(BASE_DIR / "data" / "tax_helper.db"))

    # Active assessment year
    ASSESSMENT_YEAR: str = os.getenv("ASSESSMENT_YEAR", "AY2025-26")

    # Flask
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    @classmethod
    def get_api_key(cls) -> str:
        if cls.LLM_PROVIDER == "openai":
            return cls.OPENAI_API_KEY
        return cls.ANTHROPIC_API_KEY

    @classmethod
    def get_model(cls) -> str:
        if cls.LLM_PROVIDER == "openai":
            return cls.OPENAI_MODEL
        return cls.ANTHROPIC_MODEL
