import asyncio
import edge_tts
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def generate_speech(
    text: str,
    voice: str = "en-US-GuyNeural",
    output_path: str = "/tmp",
) -> str:
    """Generate speech using edge-tts and return the path to the audio file."""
    # Generate a unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"tts_{voice}_{timestamp}.mp3"
    audio_path = os.path.join(output_path, filename)

    # Use the edge-tts library directly to generate the audio file
    def run():
        tts = edge_tts.Communicate(text, voice)
        return tts.save(audio_path)

    asyncio.run(run())
    logger.info(f"Generated TTS audio: {audio_path}")
    return audio_path
