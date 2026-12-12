"""
Voice generation API routes.
Endpoints for listing neural/custom voices, uploading voice profiles,
and synthesizing speech.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Request, Depends
from fastapi.responses import FileResponse
import asyncio
import tempfile
import os
import logging

from services.voice_generation import (
    get_edge_voices,
    get_voice_profiles,
    upload_voice_profile,
    generate_neural_speech,
    generate_with_profile,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voices")


@router.get("/neural")
async def list_neural_voices():
    """List available neural TTS voices from edge-tts."""
    try:
        voices = await get_edge_voices()
        return voices
    except Exception as e:
        logger.error(f"Failed to list edge-tts voices: {e}")
        raise HTTPException(status_code=502, detail=f"Voice listing failed: {e}")


@router.get("/custom")
def list_custom_voices(user_id: str = "default"):
    """List uploaded custom voice profiles."""
    return get_voice_profiles()


@router.get("/list")
async def list_all_voices(user_id: str = "default"):
    """List both neural and custom voices."""
    neural_voices = await get_edge_voices()
    custom_voices = get_voice_profiles()
    return {
        "neural": neural_voices,
        "custom": custom_voices,
    }


@router.get("/{voice_id}")
async def get_voice_info(voice_id: str, user_id: str = "default"):
    """Get voice info (either neural or custom)."""
    # Check if it's a custom voice profile
    profile = upload_voice_profile.get_voice_profile(user_id, voice_id)
    if profile:
        return profile
    # Otherwise, assume it's a neural voice - return basic info
    # (We trust that the ID is valid if it came from the neural list)
    return {
        "id": voice_id,
        "neural": True,
    }


def get_default_user():
    """Placeholder authentication that returns a default user ID."""
    return "default"


@router.post("/upload")
async def upload_voice(
    name: str = Form(...),
    description: str = Form(""),
    audio_files: list[UploadFile] = File(...),
    user_id: str = Depends(get_default_user),
):
    """Upload a custom voice profile with audio samples."""
    if len(audio_files) < 1:
        raise HTTPException(status_code=422, detail="At least one audio file is required")

    try:
        profile = upload_voice_profile(
            user_id=user_id,
            name=name,
            description=description,
            audio_files=audio_files,
        )
        return {"voice_id": profile.id, "name": name, "description": description}
    except Exception as e:
        logger.error(f"Failed to upload voice profile: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {e}")


@router.post("/synthesize")
async def synthesize_speech(request: Request):
    """Synthesize speech with a neural or custom voice profile."""
    body = await request.json()
    voice_id = body.get("voice_id")
    text = body.get("text")

    if not voice_id or not text:
        raise HTTPException(status_code=422, detail="voice_id and text are required")

    # Generate with edge-tts
    try:
        temp_file = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        temp_path = temp_file.name
        temp_file.close()

        # Generate speech using the voice ID
        result = await edge_tts.generate_speech(text, voice_id)

        # Save to file
        with open(temp_path, "wb") as f:
            async for chunk in result:
                f.write(chunk)

        return FileResponse(
            temp_path,
            media_type="audio/mpeg",
            filename=f"speech_{voice_id}.mp3"
        )

    except Exception as e:
        logger.error(f"Speech synthesis failed: {e}")
        raise HTTPException(status_code=502, detail=f"Speech synthesis failed: {e}")


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps({"endpoint": "voice_generation", "message": "This module provides voice-related endpoints"}))
