from __future__ import annotations

import os
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # Server
    API_HOST: str = os.environ.get("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.environ.get("API_PORT", "8000"))
    DEBUG: bool = os.environ.get("DEBUG", "1") == "1"
    API_PREFIX: str = "/api"

    # Database
    DATABASE_URL: str = os.environ.get(
        "DATABASE_URL",
        "postgresql://bryanwills@localhost:5432/videostudio",
    )

    # Redis (job queue)
    REDIS_URL: str = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    # Auth
    JWT_SECRET: str = os.environ.get("JWT_SECRET", "dev-secret")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    SUPERUSER_EMAIL: str = os.environ.get("SUPERUSER_EMAIL", "user@example.com")
    SUPERUSER_PASSWORD: str = os.environ.get("SUPERUSER_PASSWORD", "password123")

    # CORS
    CORS_ORIGIN: str = os.environ.get("CORS_ORIGIN", "http://localhost:3000")
    CORS_ORIGINS: list[str] = [CORS_ORIGIN]

    # Video generation
    VIDEO_WORKER_CONCURRENCY: int = int(
        os.environ.get("VIDEO_WORKER_CONCURRENCY", "2")
    )
    OUTPUT_DIR: str = os.environ.get("OUTPUT_DIR", "/tmp/videos")
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret")

    # AI services
    ANTHROPIC_API_KEY: Optional[str] = os.environ.get("ANTHROPIC_API_KEY")

    # Avatar presets (used in routes/api.py)
    AVATAR_PRESETS: list[dict] = [
        {"name": "Professional Woman", "id": "pro_woman"},
        {"name": "Business Man", "id": "business_man"},
        {"name": "Creator Female", "id": "creator_female"},
        {"name": "Teacher Male", "id": "teacher_male"},
    ]

    # Voice options (edge-tts voice IDs)
    VOICES: list[dict] = [
        {
            "id": "en-US-AriaNeural",
            "name": "Microsoft - Aria (Female, English-US)",
            "gender": "female",
        },
        {
            "id": "en-US-GuyNeural",
            "name": "Microsoft - Guy (Male, English-US)",
            "gender": "male",
        },
    ]

    class Config:
        env_file = ".env"


settings = Settings()
