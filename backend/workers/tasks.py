from celery_app import app
import logging
import time

logger = logging.getLogger(__name__)


@app.task(name="generate_video")
def generate_video(script: str, avatar_id: str = "business_woman", voice_id: str = "en-US-GuyNeural") -> dict:
    """Generate video from text script using edge-tts and moviepy."""
    from services.tts import generate_speech
    from services.video import create_video as make_video
    
    logger.info(f"Generating video for script: {script[:50]}...")
    
    try:
        # Generate TTS audio
        voice_path = generate_speech(
            text=script,
            voice=voice_id,
            output_path="/tmp"
        )
        logger.info("TTS generation complete")
        
        # Create video with moviepy
        video_path = make_video(
            script=script,
            voice_path=voice_path,
            avatar_id=avatar_id,
            output_path="/tmp/videos"
        )
        logger.info("Video creation complete")
        
    except Exception as e:
        logger.exception(f"Error generating video: {e}")
        return {
            "status": "failed",
            "error": str(e),
        }
    
    video_obj = {
        "url": f"/tmp/videos/{script[:20].replace(' ', '_')}.webm",
        "duration": 33,
        "avatar": avatar_id,
        "voice": voice_id,
        "status": "completed",
    }
    
    logger.info("Video generated successfully")
    return video_obj