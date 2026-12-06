import logging
import os
from celery_app import app
from services.tts import generate_speech
from services.video import VideoGenerator
from config import settings

logger = logging.getLogger(__name__)
generator = VideoGenerator(output_dir=settings.OUTPUT_DIR)

# Avatar image URLs (GitHub avatars for placeholder avatars)
AVATAR_URLS = {
    "business_woman": "https://avatars.githubusercontent.com/u/1?size=512",
    "business_man": "https://avatars.githubusercontent.com/u/2?size=512",
    "casual_woman": "https://avatars.githubusercontent.com/u/3?size=512",
    "casual_man": "https://avatars.githubusercontent.com/u/4?size=512",
}


@app.task(bind=True)
def generate_video(
    self,
    script: str,
    avatar_id: str = "business_woman",
    voice_id: str = "en-US-GuyNeural",
    music_path: str | None = None,
) -> dict:
    """
    Generate a video from text script.

    Args:
        script: The text content to speak
        avatar_id: ID of avatar to use
        voice_id: edge-tts voice ID
        music_path: Optional path to background music

    Returns:
        dict with video_path and duration
    """
    self.update_state(state="processing")
    logger.info("Generating video from text script")

    # Generate TTS audio from script
    voice_path = generate_speech(
        text=script,
        voice=voice_id,
        output_path="/tmp",
    )

    # Get avatar image URL, download to temp file, and pass that to video generator
    avatar_image_url = AVATAR_URLS.get(avatar_id, "https://avatars.githubusercontent.com/u/1?size=512")
    import tempfile
    import urllib.request
    temp_img = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    urllib.request.urlretrieve(avatar_image_url, temp_img.name)
    logger.info(f"Downloaded avatar image to {temp_img.name}")
    
    # Create video from avatar image and audio
    video_path, duration = generator.create_video(
        script=script,
        voice_path=voice_path,
        avatar_image=temp_img.name,
        music_path=music_path,
    )
    
    # Clean up temp avatar image
    if os.path.exists(temp_img.name):
        os.remove(temp_img.name)

    # Clean up temp files
    try:
        os.remove(voice_path)
    except Exception:
        pass

    return {
        "video_path": video_path,
        "duration": duration,
        "avatar_id": avatar_id,
        "voice_id": voice_id,
    }