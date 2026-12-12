"""
Video generation job model.

Stores job metadata and status in PostgreSQL for persistence across
worker restarts and process boundaries.
"""

from sqlalchemy import (
    Column,
    String,
    DateTime,
    Text,
    JSON,
    Float,
)
from sqlalchemy.sql import func

from database import Base


class Job(Base):
    """A single video generation job."""

    __tablename__ = "jobs"

    id = Column(
        String(64),
        primary_key=True,
        unique=True,
        nullable=False,
        index=True,
    )
    celery_task_id = Column(String(128), index=True, nullable=False)
    script = Column(Text, default=None)
    avatar_id = Column(String(32), default="business_woman")
    voice_id = Column(String(64), default="en-US-GuyNeural")
    music_id = Column(String(32), default=None)
    # Which app created this job (e.g., "mealforge")
    app_id = Column(String(64), default=None)
    status = Column(
        String(64),
        default="pending",
        nullable=False,
        index=True,
    )
    progress = Column(Float, default=0.0)
    download_url = Column(String(512), default=None)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    # Optional: store error detail if the job fails
    error = Column(Text, default=None)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "celery_task_id": self.celery_task_id,
            "script": self.script,
            "avatar_id": self.avatar_id,
            "voice_id": self.voice_id,
            "music_id": self.music_id,
            "app_id": self.app_id,
            "status": self.status,
            "progress": self.progress,
            "download_url": self.download_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "error": self.error,
        }
