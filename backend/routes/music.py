"""
Music routes - list available music tracks for video generation.
"""
from fastapi import APIRouter
from services.music import available_tracks, get_track

router = APIRouter()


@router.get("/music")
async def list_music():
    """List all available music tracks."""
    return available_tracks()


@router.get("/music/{track_id}")
async def get_music_track(track_id: str):
    """Get a specific music track by ID."""
    track = get_track(track_id)
    if not track:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Music track '{track_id}' not found")
    return track
