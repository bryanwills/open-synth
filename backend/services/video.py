import logging
import os
import shutil
import tempfile
from datetime import datetime
from urllib.request import urlretrieve

from moviepy import (
    VideoFileClip, VideoClip, ImageClip, AudioFileClip, TextClip,
    concatenate_videoclips, concatenate_audioclips, CompositeVideoClip,
)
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
        music_volume: float | None = 0.5,
        resolution: tuple[int, int] = (1920, 1080),
        captions: list[dict] | None = None,
        brand_kit: dict | None = None,
    ) -> tuple[str, float]:
        """
        Create an avatar video from text and voice.

        Avatar images are still; text is overlaid to convey the message while
        the avatar stays on screen. This is simpler than face animation.

        Args:
            avatar_image: Path to avatar image file (downloaded by caller)
            music_path: Path to background music MP3 (optional)
            music_volume: Volume multiplier for music (0.0-1.0, default 0.5)
            captions: Optional list of caption dicts with start/end/text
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
        
        # Add subtitle overlays if captions provided
        if captions:
            logger.info(f"Adding {len(captions)} caption segments")
            subtitle_clips = self._create_caption_clips(captions, video, duration, resolution)
            if subtitle_clips:
                video = CompositeVideoClip([video, subtitle_clips], use_bgclip=True)
        
        # Add background music if provided
        if music_path and os.path.exists(music_path):
            logger.info(f"Adding background music: {music_path} (volume {music_volume})")
            music = AudioFileClip(music_path)
            
            # Loop music to match video length if shorter
            if music.duration < duration:
                num_loops = 1 + int((duration - music.duration) / music.duration)
                music_clips = [music] * num_loops
                music = concatenate_audioclips(music_clips).subclip(0, duration)
            
            # If music is longer than video, trim it
            if music.duration > duration:
                music = music.subclip(0, duration)
            
            # Adjust music volume (duck music during speech)
            if music_volume is not None and music_volume != 1.0:
                music = music.with_volume_scaled(music_volume)
            
            # Mix music with voice audio
            final_audio = audio.with_volume_scaled(1.0).mix_with(music)
            video = video.with_audio(final_audio)
            music.close()
            final_audio.close()
        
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
        
        logger.info(f"Video created: {video_path}")
        return video_path, duration

    def concatenate_videos(
        self,
        video_paths: list[str],
        transition_duration: float = 0.3,
    ) -> str:
        """
        Concatenate multiple video clips into a single video with crossfade transitions.

        Args:
            video_paths: List of paths to video files to concatenate
            transition_duration: Duration of crossfade transition between clips (seconds)

        Returns:
            Path to the concatenated video file
        """
        logger.info(f"Concatenating {len(video_paths)} video clips with {transition_duration}s transitions")

        # Load video clips
        clips = []
        for path in video_paths:
            clip = VideoFileClip(path)
            clips.append(clip)

        # Apply crossfade transitions between clips
        if len(clips) > 1:
            result_clips = []
            for i, clip in enumerate(clips):
                if i > 0:
                    # Apply fade-in for all clips after the first
                    from moviepy.video.compositing.transitions import fade_in
                    clip = clip.with_effects([fade_in(transition_duration)])

                if i < len(clips) - 1:
                    # Apply fade-out for all clips except the last
                    from moviepy.video.compositing.transitions import fade_out
                    clip = clip.with_effects([fade_out(transition_duration)])

                result_clips.append(clip)

            # Use compose method to overlap clips for smooth transitions
            final = CompositeVideoClip(
                result_clips,
                use_bgclip=True,
            )
        else:
            final = clips[0]

        # Write output
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = os.urandom(4).hex()
        output_path = os.path.join(
            self.output_dir, f"concatenated_{timestamp}_{unique_id}.mp4"
        )

        final.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="libmp3lame",
            fps=25,
            threads=4,
            preset="medium",
            logger=None,
        )

        # Cleanup input clips
        for clip in clips:
            clip.close()
        final.close()

        logger.info(f"Concatenated video created: {output_path}")
        return output_path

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
        self, script: str, bg_video: VideoClip, total_duration: float, brand_kit: dict | None = None
    ) -> VideoClip | None:
        """Create text overlay clips for the spoken words."""
        words = script.split()
        if not words:
            return None

        # Use brand kit colors, or defaults
        font_size = 48
        stroke_width = 3
        stroke_color = (0, 120, 212)
        color = (0, 0, 0)
        font = "Arial"

        if brand_kit:
            # Parse HEX colors to RGB tuples
            if brand_kit.get("primary_color"):
                stroke_color = self._hex_to_rgb(brand_kit["primary_color"])
            if brand_kit.get("text_color"):
                color = self._hex_to_rgb(brand_kit["text_color"])
            if brand_kit.get("font_name"):
                font = brand_kit["font_name"]
            if brand_kit.get("font_size"):
                font_size = int(brand_kit["font_size"])
            if brand_kit.get("stroke_width"):
                stroke_width = int(brand_kit["stroke_width"])

        # Simple approach: show full script as text
        # For better experience, would sync text to audio segments
        text_clip = TextClip(
            text=script,
            font_size=font_size,
            stroke_width=stroke_width,
            stroke_color=stroke_color,
            color=color,
            bg_color=None,
            font=font,
            size=(int(bg_video.w), int(bg_video.h * 0.4)),
            text_align="center",
        ).with_position(("center", 800)).with_duration(total_duration)
        
        return text_clip

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
        """Convert hex color string to RGB tuple."""
        hex_color = hex_color.lstrip("#")
        if len(hex_color) != 6:
            return (0, 0, 0)
        try:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
            return (r, g, b)
        except (ValueError, IndexError):
            return (0, 0, 0)

    def _create_caption_clips(
        self,
        captions: list[dict],
        video: VideoClip,
        total_duration: float,
        resolution: tuple[int, int],
    ) -> list[VideoClip]:
        """
        Create subtitle clips from caption segments.
        
        Args:
            captions: List of caption dicts with start, end, text
            video: The base video clip
            total_duration: Total duration of the video
            resolution: Output video resolution (width, height)
            
        Returns:
            List of text position clips to overlay as subtitles
        """
        from moviepy import TextClip
        from services.captions import format_caption_text
        
        subtitle_clips = []
        clip_width = resolution[0]
        subtitle_y = int(resolution[1] * 0.88)  # Bottom 12% of screen
        
        for i, segment in enumerate(captions):
            start = segment.get("start", 0)
            end = segment.get("end", start + 3)
            text = segment.get("text", "")
            
            if not text.strip():
                continue
            
            # Format text into lines for readability
            lines = format_caption_text(text, max_chars=42)
            if not lines:
                continue
            
            # Use the actual script text as fallback
            display_text = " ".join(lines)
            
            duration = max(0.5, end - start)
            
            # Create text clip with white text on semi-transparent background
            text_clip = TextClip(
                text=display_text,
                font_size=36,
                color="(255, 255, 255)",
                stroke_color="black",
                stroke_width=2,
                font="Arial",
            )
            
            # Calculate text clip size and adjust position
            text_w = text_clip.w if hasattr(text_clip, 'w') else clip_width
            if text_w > clip_width * 0.9:
                # Scale down if text is too wide
                scale = (clip_width * 0.9) / text_w
                text_clip = text_clip.resized(scale)
            
            text_clip = text_clip.with_position(("center", subtitle_y))
            text_clip = text_clip.with_start(start)
            text_clip_duration = min(duration, total_duration - start)
            text_clip = text_clip.with_duration(text_clip_duration)
            
            subtitle_clips.append(text_clip)
        
        if not subtitle_clips:
            logger.warning("No subtitle clips generated")
            return []
        
        return subtitle_clips
