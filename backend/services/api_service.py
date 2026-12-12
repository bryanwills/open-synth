"""
API service layer for external app integration.
Provides API key management and programmatic access.
"""
import hashlib
import logging
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import Column, String, DateTime, Boolean, Integer, text
from sqlalchemy.orm import Session, declarative_base

from database import SessionLocal, get_db

logger = logging.getLogger(__name__)

Base = declarative_base()


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(String(36), primary_key=True, default=lambda: secrets.token_urlsafe(16))
    name = Column(String(255), nullable=False)
    key = Column(String(64), unique=True, nullable=False)
    app_id = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    max_requests = Column(Integer, nullable=True)
    requests_count = Column(Integer, default=0)


def init_api_keys_db():
    """Initialize the API keys table."""
    Base.metadata.create_all(bind=SessionLocal().get_bind(), tables=[ApiKey.__table__])


def validate_api_key(key: str) -> Optional[dict]:
    """Validate an API key and return app info."""
    db = SessionLocal()
    try:
        api_key = db.query(ApiKey).filter(
            ApiKey.key == key, ApiKey.is_active == True
        ).first()

        if not api_key:
            return None

        if api_key.max_requests and api_key.requests_count >= api_key.max_requests:
            return None

        # Update usage
        api_key.last_used_at = datetime.utcnow()
        api_key.requests_count = (api_key.requests_count or 0) + 1
        db.commit()

        return {
            "name": api_key.name,
            "app_id": api_key.app_id,
            "key_id": api_key.id
        }
    finally:
        db.close()


def create_api_key(name: str, app_id: str, max_requests: Optional[int] = None) -> dict:
    """Create a new API key."""
    key = secrets.token_urlsafe(32)

    db = SessionLocal()
    try:
        api_key = ApiKey(
            name=name,
            key=key,
            app_id=app_id,
            max_requests=max_requests
        )
        db.add(api_key)
        db.commit()

        return {
            "id": api_key.id,
            "name": api_key.name,
            "key": key,
            "app_id": api_key.app_id,
            "created_at": api_key.created_at.isoformat()
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating API key: {e}")
        raise
    finally:
        db.close()


def list_api_keys(app_id: Optional[str] = None) -> list:
    """List API keys, optionally filtered by app_id."""
    db = SessionLocal()
    try:
        query = db.query(ApiKey)
        if app_id:
            query = query.filter(ApiKey.app_id == app_id)

        keys = query.all()
        return [{
            "id": k.id,
            "name": k.name,
            "key_prefix": k.key[:8] + "...",
            "app_id": k.app_id,
            "is_active": k.is_active,
            "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None
        } for k in keys]
    finally:
        db.close()


def revoke_api_key(key_id: str) -> bool:
    """Revoke an API key."""
    db = SessionLocal()
    try:
        key = db.query(ApiKey).filter(ApiKey.id == key_id).first()
        if key:
            key.is_active = False
            db.commit()
            return True
        return False
    finally:
        db.close()


# FastAPI router for key management
router = APIRouter(prefix="/api-keys", tags=["api-keys"])


from fastapi import Body
@router.post("/create")
async def create_key_endpoint(
    name: str = Body(...),
    app_id: str = Body(...),
    max_requests: Optional[int] = Body(None)
) -> dict:
    """Create new API key."""
    return create_api_key(name, app_id, max_requests)


@router.get("/list")
async def list_keys_endpoint(app_id: Optional[str] = None,
                             db: Session = Depends(get_db)) -> list:
    """List all API keys."""
    return list_api_keys(app_id)


@router.post("/revoke/{key_id}")
async def revoke_key_endpoint(key_id: str, db: Session = Depends(get_db)) -> dict:
    """Revoke an API key."""
    success = revoke_api_key(key_id)
    return {"success": success}


@router.get("/validate/{key}")
async def validate_key_endpoint(key: str) -> dict:
    """Validate an API key."""
    info = validate_api_key(key)
    return {"valid": info is not None, "info": info}
