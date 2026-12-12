import logging
import os
import shutil
import tempfile
import time
import urllib.request
import uuid
from datetime import datetime

from celery.app.task import Context
from celery.exceptions import SoftTimeLimitExceeded

from celery_app import app
from config import settings
from database import SessionLocal
from models.job import Job
from services.captions import generate_captions
from services.tts import generate_speech
from services.video import VideoGenerator

logger = logging.getLogger(__name__)
generator = VideoGenerator(output_dir=settings.OUTPUT_DIR)

# Avatar image URLs (GitHub avatars for placeholder avatars)
AVATAR_URLS = {
    "business_woman": "https://avatars.githubusercontent.com/u/1?size=512",
    "business_man": "https://avatars.githubusercontent.com/u/2?size=512",
    "casual_woman": "https://avatars.githubusercontent.com/u/3?size=512",
    "casual_man": "https://avatars.githubusercontent.com/u/4?size=512",
}


def download_avatar(avatar_id):
    """Download avatar image to temp file."""
    avatar_image_url = AVATAR_URLS.get(avatar_id, "https://avatars.githubusercontent.com/u/1?size=512")
    temp_img = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    urllib.request.urlretrieve(avatar_image_url, temp_img.name)
    logger.info(f"Downloaded avatar image to {temp_img.name}")
    return temp_img.name


@app.task(bind=True)
def generate_video(
    self,
    job_id: str,
    script: str,
    avatar_id: str = "business_woman",
    voice_id: str = "en-US-GuyNeural",
    music_id: str | None = None,
    music_volume: float | None = None,
    music_path: str | None = None,
    segments: list[dict] | None = None,
    brand_kit: dict | None = None,
    captions: bool = False,
) -> dict:
    """
    Generate a video from text script. Supports multi-segment with transitions.

    Args:
        job_id: ID of the persistent job to update
        script: The text content to speak (used if segments=None)
        avatar_id: ID of avatar to use (used if segments=None)
        voice_id: edge-tts voice ID (used if segments=None)
        music_id: Optional ID of music track from library
        music_volume: Optional volume multiplier (0.0-1.0)
        music_path: Optional direct path to background music (legacy)
        segments: Optional list of segment dicts {avatar, voice, script, music?}
        brand_kit: Optional brand kit configuration
        captions: If True, auto-generate caption overlay from speech recognition

    Returns:
        dict with video_path
    """
    self.update_state(state="processing")

    # Update persistent job to processing
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = "processing"
            job.progress = 20.0
            job.updated_at = datetime.utcnow()
            db.commit()
    except Exception as e:
        logger.warning(f"Failed to update job status: {e}")
        db.rollback()
    finally:
        db.close()

    # Download music track if specified by ID
    if music_id:
        logger.info(f"Downloading music track: {music_id}")
        from services.music import download_track
        music_path = download_track(music_id, output_dir=tempfile.mkdtemp())
    elif music_path is None and segments:
        # Check if segments specify music
        music_path = segments[0].get('music')

    if segments:
        logger.info(f"Generating multi-segment video with {len(segments)} segments")
        segment_progress = 1.0 / len(segments)
    else:
        logger.info("Generating video from text script")

    temp_dir = tempfile.mkdtemp()
    temp_img_file = None
    segment_videos = []
    try:
        if segments:
            # Multi-segment: generate each segment then concatenate
            for i, seg in enumerate(segments):
                logger.info(f"Segment {i}: avatar={seg.get('avatar')}, voice={seg.get('voice')}...")
                seg_avatar = seg.get('avatar', avatar_id)
                seg_voice = seg.get('voice', voice_id)
                seg_script = seg.get('script', '')
                seg_music = seg.get('music', music_path)

                # Download avatar
                if temp_img_file is None or seg_avatar != avatar_id:
                    if temp_img_file and os.path.exists(temp_img_file):
                        os.remove(temp_img_file)
                    temp_img_file = download_avatar(seg_avatar)

                # Generate audio for this segment
                seg_audio = generate_speech(
                    text=seg_script,
                    voice=seg_voice,
                    output_path=temp_dir,
                )
                logger.info(f"  segment [{i}] audio generated")

                # Generate segment captions if enabled
                seg_captions = None
                if captions:
                    logger.info(f"  generating captions for segment [{i}]")
                    seg_captions = generate_captions(seg_audio)

                # Generate video for this segment
                logger.info(f"  generating segment {i} video...")
                video_path, seg_duration = generator.create_video(
                    script=seg_script,
                    voice_path=seg_audio,
                    avatar_image=temp_img_file,
                    music_path=seg_music,
                    brand_kit=brand_kit,
                    captions=seg_captions,
                )
                segment_videos.append(video_path)
                logger.info(f"  segment [{i}] video done: {video_path} ({seg_duration:.1f}s)")

            # Concatenate all segment videos
            if len(segment_videos) > 1:
                logger.info(f"Concatenating {len(segment_videos)} segment videos...")
                video_path = generator.concatenate_videos(segment_videos)
                # Clean up intermediate segment videos
                for vid in segment_videos:
                    try:
                        os.remove(vid)
                    except:
                        pass
                logger.info(f"Multi-segment video complete: {video_path}")
            else:
                video_path = segment_videos[0]

            # Use first segment's avatar/voice for metadata
            avatar_id = segments[0].get('avatar', avatar_id)
            voice_id = segments[0].get('voice', voice_id)

        else:
            # Single script (legacy behavior)
            # Generate TTS audio
            voice_path = generate_speech(
                text=script,
                voice=voice_id,
                output_path=temp_dir,
            )
            logger.info(f"TTS audio generated: {voice_path}")

            # Download avatar image
            temp_img_file = download_avatar(avatar_id)

            # Generate captions if enabled
            captions_data = None
            if captions:
                logger.info("Generating auto-captions from speech...")
                captions_data = generate_captions(voice_path)
                logger.info(f"Generated {len(captions_data)} caption segments")

            # Create video from avatar image and audio
            if music_volume is not None and music_volume < 0.01:
                # No music (user wants silence)
                video_path, duration = generator.create_video(
                    script=script,
                    voice_path=voice_path,
                    avatar_image=temp_img_file,
                    captions=captions_data,
                    brand_kit=brand_kit,
                )
            elif music_path and music_volume is not None:
                video_path, duration = generator.create_video(
                    script=script,
                    voice_path=voice_path,
                    avatar_image=temp_img_file,
                    music_path=music_path,
                    music_volume=music_volume,
                    captions=captions_data,
                    brand_kit=brand_kit,
                )
            else:
                video_path, duration = generator.create_video(
                    script=script,
                    voice_path=voice_path,
                    avatar_image=temp_img_file,
                    music_path=music_path,
                    captions=captions_data,
                    brand_kit=brand_kit,
                )
            logger.info(f"Video generated: {video_path} ({duration:.1f}s)")

            # Clean up temp audio
            try:
                os.remove(voice_path)
            except:
                pass

        # Clean up temp avatar image
        if temp_img_file and os.path.exists(temp_img_file):
            try:
                os.remove(temp_img_file)
            except:
                pass

        # Update job status to completed
        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = "completed"
                job.progress = 100.0
                job.download_url = f"/api/videos/{job_id}/download"
                job.updated_at = datetime.utcnow()
                db.commit()
        except Exception as e:
            logger.warning(f"Failed to update job status to completed: {e}")
            db.rollback()
        finally:
            db.close()

        return {
            "video_path": video_path,
            "avatar_id": avatar_id,
            "voice_id": voice_id,
        }

    finally:
        # Clean up temp dir
        try:
            import shutil
            shutil.rmtree(temp_dir)
        except:
            pass