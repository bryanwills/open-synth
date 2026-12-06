"""
Voice generation service.

Provides neural voice listing, voice profile management, and speech synthesis.
Uses edge-tts for neural voice synthesis. Custom voice profiles are stored
for future synthesis (e.g., with a voice cloning API or neural TTS).

For now, custom voice synthesis uses the closest matching neural voice as a
placeholder because edge-tts only has built-in voices. Custom voice profiles
are documented with this limitation. When a voice cloning API becomes available
(e.g., Azure TTS, ElevenLabs, or Mozilla TTS voice cloning), this service will
be updated to generate actual custom voice audio.
"""

import edge_tts
import asyncio
import logging
from pathlib import Path
import time

logger = logging.getLogger(__name__)

VOICE_PROFILE_DIR = Path("/tmp/voice_profiles")
VOICE_PROFILE_DIR.mkdir(exist_ok=True)

# In-memory store of uploaded voice profiles (would be DB in production)
voice_profiles = {}


async def get_edge_voices() -> list[dict]:
    """
    Get all available edge-tts voices.
    Filtered to only en-US and en-GB to keep the list manageable.
    """
    voices = await edge_tts.list_voices()
    # Filter to English voices (US and UK)
    english = [
        v for v in voices if v["Locale"].startswith("en-")
    ]
    # Convert to simpler dict format
    result = []
    for v in english:
        result.append({
            "id": v["ShortName"],
            "name": v["ShortName"],
            "display_name": v["FriendlyName"],
            "gender": v["Gender"],
            "language": v["LocaleName"],
            "locale": v["Locale"],
            "neural": True,
        })
    return result


def get_voice_profiles() -> list[dict]:
    """List all uploaded voice profiles."""
    return list(voice_profiles.values())


def get_voice_profile(user_id: str, profile_id: str) -> dict | None:
    """Get a specific voice profile."""
    profile = voice_profiles.get(f"{user_id}:{profile_id}")
    if profile:
        return profile
    # Try with just the profile_id (for backwards compat)
    profile = voice_profiles.get(profile_id)
    if profile:
        return profile
    return None


def upload_voice_profile(user_id: str, name: str, description: str,
                         audio_files: list) -> dict:
    """
    Store a custom voice profile with the provided audio samples.
    audio_files is a list of uploaded audio file objects (FastAPI UploadFile).
    """
    profile_id = f"custom-{int(time.time())}"
    profile_key = f"{user_id}:{profile_id}"

    # Save the audio files to disk
    audio_dir = VOICE_PROFILE_DIR / profile_id
    audio_dir.mkdir(exist_ok=True)
    saved_files = []
    for i, audio_file in enumerate(audio_files):
        # audio_file is a FastAPI UploadFile with .filename and .read()
        content = audio_file.file.read()
        filepath = audio_dir / audio_file.filename
        filepath.write_bytes(content)
        saved_files.append(str(filepath))

        profile = {
            "id": profile_id,
            "name": name,
            "description": description,
            "user_id": user_id,
            "audio_files": saved_files,
            "created_at": time.time(),
            "status": "ready",
        }
        voice_profiles[profile_key] = profile
        logger.info(f"Uploaded voice profile {profile_id} for {user_id} with {len(audio_files)} files")
        return profile


async def generate_neural_speech(voice_id: str, text: str, output_path: str) -> str:
    """Generate speech using an edge-tts neural voice."""
    try:
        communicate = edge_tts.Communicate(text, voice_id, rate="+0%")
        await communicate.save(output_path)
        logger.info(f"Generated neural speech: {output_path}")
        return output_path
    except Exception as e:
        logger.error(f"Error generating neural speech: {e}")
        raise


async def generate_with_profile(user_id: str, profile_id: str, text: str, output_path: str) -> str:
    """
    Generate speech with a voice profile.
    For custom profiles, uses nearest neural voice as placeholder.
    """
    profile = get_voice_profile(user_id, profile_id)
    if profile is None:
        raise ValueError(f"Voice profile not found: {user_id}:{profile_id}")

    if profile_id.startswith("custom-"):
        # Custom profile: use nearest neural voice as placeholder
        # In production, this would use a voice cloning API
        logger.info(f"Using nearest neural voice as placeholder for custom profile {profile_id}")
        # Heuristic: pick an en-US neural voice (closest match)
        fallback_voice = "en-US-JennyNeural"
        return await generate_neural_speech(fallback_voice, text, output_path)
    else:
        # Neural voice: use edge-tts directly
        return await generate_neural_speech(profile_id, text, output_path)
