"""
API service for external app integration.
Endpoints that other apps (e.g., MealForge) can use to generate videos.
"""
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from celery_app import app as celery_app
from config import settings
from routes.api import get_job_id
from services.api_service import validate_api_key
from database import SessionLocal, get_db
from models.job import Job
from workers.video import generate_video

logger = logging.getLogger(__name__)


def require_api_key(x_api_key: Optional[str] = Header(None)):
    """Authentication middleware requiring valid API key."""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key required")

    key_info = validate_api_key(x_api_key)
    if not key_info:
        raise HTTPException(status_code=403, detail="Invalid or expired API key")

    return key_info


router = APIRouter(prefix="/api/service", tags=["service"])


@router.post("/videos")
async def service_create_video(request: Request, api_info: dict = Depends(require_api_key)):
    """Create video generation job via service API."""
    payload = await request.json()

    if not payload.get("text"):
        raise HTTPException(status_code=400, detail="text is required")

    job_id = get_job_id()

    task = celery_app.send_task(
        "generate_video",
        args=[
            payload.get("text"),
            payload.get("voice", ""),
            payload.get("avatar", ""),
            payload.get("title", ""),
            payload.get("description", ""),
            payload.get("music"),
            payload.get("music_volume"),
            payload.get("captions"),
            payload.get("brand_colors"),
            payload.get("resolution"),
            payload.get("duration"),
            payload.get("language"),
            payload.get("accent")
        ],
        task_id=job_id,
        kwargs={"output_path": None}
    )

    db = SessionLocal()
    try:
        job = Job(
            id=job_id,
            celery_task_id=task.id,
            app_id=api_info.get("app_id"),
            script=payload.get("text"),
            avatar_id=payload.get("avatar", ""),
            voice_id=payload.get("voice", ""),
            music_id=payload.get("music"),
            status="pending",
            progress=0.0
        )
        db.add(job)
        db.commit()

        return {
            "job_id": job_id,
            "status": "pending",
            "estimated_duration": 120
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error saving job {job_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
    finally:
        db.close()


@router.get("/videos/{job_id}")
async def service_get_video(job_id: str, api_info: dict = Depends(require_api_key)):
    """Get video job status via service API."""
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Check actual Celery task status
        task = celery_app.AsyncResult(job.celery_task_id)
        state_map = {
            "PENDING": "pending",
            "STARTED": "processing",
            "SUCCESS": "completed",
            "FAILURE": "failed",
            "REVOKED": "revoked",
        }
        celery_status = state_map.get(task.state, task.state.lower())

        if celery_status == "completed" and job.status != "completed":
            try:
                result = task.get(timeout=2)
                job.download_url = f"/api/service/jobs/{job_id}/download"
                job.status = "completed"
                job.progress = 100.0
            except Exception as e:
                job.status = "failed"
                job.error = f"Error retrieving result: {e}"
            db.commit()
        elif celery_status in ("failed", "revoked") and job.status not in ("failed", "revoked"):
            job.status = celery_status
            try:
                result = task.get()
                if isinstance(result, dict) and result.get("error"):
                    job.error = result["error"]
            except Exception:
                job.error = job.error or "Job failed"
            db.commit()

        return {
            "id": job.id,
            "status": job.status,
            "progress": job.progress,
            "download_url": job.download_url,
            "app_id": job.app_id,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "error": job.error
        }
    finally:
        db.close()


@router.post("/jobs/{job_id}/revoke")
async def service_revoke_job(job_id: str, api_info: dict = Depends(require_api_key)):
    """Revoke/pause a video job via service API."""
    task = celery_app.AsyncResult(job_id)
    if task.state == "PENDING":
        task.revoke()

    # Update job status in DB
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = "revoked"
            db.commit()
    finally:
        db.close()

    return {"status": "revoked"}


@router.get("/jobs/{job_id}/download")
async def service_download_video(job_id: str, api_info: dict = Depends(require_api_key)):
    """Download generated video via service API."""
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found or not completed")

        # Build video path
        video_path = get_video_path(job_id)
        if not video_path or not os.path.exists(video_path):
            raise HTTPException(
                status_code=404,
                detail="Video file not found"
            )

        return FileResponse(video_path, filename=f"{job_id}.mp4")
    finally:
        db.close()


@router.get("/jobs")
async def service_list_jobs(
    status: Optional[str] = None,
    app_id: Optional[str] = None,
    api_info: dict = Depends(require_api_key)
):
    """List jobs via service API with optional filtering."""
    db = SessionLocal()
    try:
        query = db.query(Job)

        if app_id and api_info.get("app_id", "") != app_id:
            # Only allow apps to see their own jobs
            query = query.filter(Job.app_id == api_info["app_id"])

        if status:
            query = query.filter(Job.status == status)

        jobs = query.order_by(Job.created_at.desc()).all()
        return [{
            "id": j.id,
            "status": j.status,
            "app_id": j.app_id,
            "created_at": j.created_at.isoformat() if j.created_at else None
        } for j in jobs]
    finally:
        db.close()


def get_video_path(job_id: str) -> Optional[str]:
    """Get video file path for a job."""
    # Check various possible locations
    import os
    paths = [
        f"{settings.OUTPUT_DIR}/{job_id}.mp4",
        f"/tmp/videos/{job_id}.mp4",
        f"{os.path.dirname(__file__)}/../../assets/videos/{job_id}.mp4"
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return None


@router.get("/status")
async def service_status(api_info: dict = Depends(require_api_key)):
    """Health check for service API."""
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat()
    }