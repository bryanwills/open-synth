import logging
import os
import shutil
import tempfile
from datetime import datetime
from urllib.request import urlretrieve

from moviepy import VideoClip, ImageClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip
import numpy as np

logger = logging.getLogger(__name__)


class VideoGenerator:
    def __init__(self, output_dir: str = "/tmp/videos"):
        self.output_dir = output_dir
        self.avatar_dir = "/opt/video-studio/backend/assets/avatars"
        self.music_dir = "/opt/video-studio/backend/assets/music"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)

    def create_video(
        self,
        script: str,
        voice_path: str,
        avatar_image: str | None = None,
        music_path: str | None = None,
        resolution: tuple[int, int] = (1920, 1080),
    ) -> tuple[str, float]:
        """
        Create an avatar video from text and voice.

        Avatar images are still; text is overlaid to convey the message while
        the avatar stays on screen. This is simpler than face animation.

        Args:
            avatar_image: Path to avatar image file (downloaded by caller)
        Returns:
            (video_path, duration)
        """
        logger.info(f"Creating video from script ({len(script)} chars)")

        # avatar_image parameter is the path to a downloaded avatar image file
        if avatar_image is None:
            raise ValueError("avatar_image path required")
        
        # Read audio
        audio = AudioFileClip(voice_path)
        duration = audio.duration

        # Create a simple video - avatar image for the duration of audio
        bg_clip = ImageClip(avatar_image).with_duration(duration)
        
        # Scale to target resolution
        # resized() returns a new clip with absolute dimensions
        bg_clip = bg_clip.resized((resolution[0], resolution[1]))
        
        # Split script into segments for text overlay
        overlay_clips = self._create_text_clips(script, bg_clip, duration)
        
        # Add audio
        video = bg_clip.with_audio(audio)
        
        # Compose with overlays
        if overlay_clips:
            # CompositeVideoClip expects list where first clip is background
            video = CompositeVideoClip([video, overlay_clips], use_bgclip=True)
        
        # Add background music if provided
        if music_path and os.path.exists(music_path):
            music = AudioFileClip(music_path)
            # Loop music to match video length
            if music.duration < video.duration:
                # Simple approach: repeat the music clip
                music = concatenate_videoclips(
                    [music for _ in range(int(video.duration / music.duration) + 1)]
                )
                music = music.subclip(0, video.duration)
            video = video.with_audio(video.audio.mix_with(music))
        
        # Write video
        import uuid
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        video_path = os.path.join(
            self.output_dir, f"video_{timestamp}_{unique_id}.mp4"
        )
        video.write_videofile(
            video_path,
            codec="libx264",
            audio_codec="libmp3lame",
            fps=25,
            threads=4,
            preset="medium",
            logger=None,
        )
        video.close()
        audio.close()
        if overlay_clips:
            overlay_clips.close()
        if music_path and os.path.exists(music_path):
            music.close()
        
        logger.info(f"Video created: {video_path}")
        return video_path, duration

    def _get_avatar_image(self, avatar_id: str) -> str:
        """
        Download avatar image from URL to a temp file and return the temp path.
        
        Avatar images are fetched live from GitHub avatars. This ensures we
        have a real image to use even if the local assets directory doesn't exist.
        """
        try:
            # Download the avatar image from GitHub
            avatar_url = f"https://avatars.githubusercontent.com/u/{avatar_id}?size=512"
            # Use temp file with .png extension for moviepy
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                urlretrieve(avatar_url, f.name)
                return f.name
        except Exception:
            logger.error(f"Failed to download avatar {avatar_id}")
            # Use a solid color placeholder image
            # This is a minimal 512x512 PNG
            png_base64 = "iVBORw0KGgoAAAANSUhEUgAAAgAAAAIACAYAABgAeJwFAAAACXBIWXMAAC4jAAAuIwF..."
            import base64
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                f.write(base64.b64decode(png_base64))
                return f.name

    def _create_text_clips(
        self, script: str, bg_video: VideoClip, total_duration: float
    ) -> VideoClip | None:
        """Create text overlay clips for the spoken words."""
        from moviepy import TextClip

        words = script.split()
        if not words:
            return None

        # Simple approach: show full script as text
        # For better experience, would sync text to audio segments
        text_clip = TextClip(
            text=script,
            font_size=48,
            stroke_width=3,
            stroke_color=(0, 120, 212),
            color=(0, 0, 0),
            bg_color=None,
            font="Arial",
            size=(int(bg_video.w), int(bg_video.h * 0.4)),
            text_align="center",
        ).with_position(("center", 800)).with_duration(total_duration)
        
        return text_clip
