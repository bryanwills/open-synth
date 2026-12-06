from pydantic import BaseModel
from pydantic_settings import BaseSettings
from pathlib import Path
import os

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Video Studio"
    DEBUG: bool = os.getenv("DEBUG", "1") == "1"
    API_PREFIX: str = "/api"

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/videostudio")

    # Redis (job queue)
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Auth
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-secret")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    SUPERUSER_EMAIL: str = os.getenv("SUPERUSER_EMAIL", "user@example.com")
    SUPERUSER_PASSWORD: str = os.getenv("SUPERUSER_PASSWORD", "password123")

    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000"]

    # Video generation
    VIDEO_WORKER_CONCURRENCY: int = 2
    OUTPUT_DIR: str = "/tmp/videos"

    # Avatar presets
    AVATAR_PRESETS: list = [
        {"name": "Professional Woman", "id": "pro_woman"},
        {"name": "Business Man", "id": "business_man"},
        {"name": "Creator Female", "id": "creator_female"},
        {"name": "Teacher Male", "id": "teacher_male"}
    ]

    # Voice options (edge-tts voice IDs)
    VOICES: list = [
        {"name": "Microsoft - Aria (Female, English-US)", "id": "en-US-AriaNeural", "gender": "female"},
        {"name": "Microsoft - Guy (Male, English-US)", "id": "en-US-GuyNeural", "gender": "male"}
    ]

    class Config:
        env_file = ".env"

settings = Settings()
