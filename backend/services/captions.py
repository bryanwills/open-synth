"""
Auto-captions service using Vosk speech recognition.
Extracts subtitles from TTS audio with timestamps.
"""

import logging
import json
import os
import wave

import numpy as np

logger = logging.getLogger(__name__)

# Lazy load Vosk to avoid import errors
vosk = None
VOSK_MODEL_DIR = "/opt/video-studio/backend/models/vosk/vosk-model-small-en-us-0.15"


def _load_vosk_model():
    """Load the Vosk ASR model."""
    global vosk
    if vosk is None:
        try:
            import vosk as _vosk
            vosk = _vosk
            logger.info("Initializing Vosk ASR model")
            model_dir = os.environ.get("VOSK_MODEL_DIR", VOSK_MODEL_DIR)
            logger.info(f"Loading Vosk model from {model_dir}")
            vosk_model = vosk.Model(model_dir)
            return vosk_model
        except Exception as e:
            logger.warning(f"Failed to load Vosk model: {e}")
            return None


def generate_captions(audio_path: str) -> list[dict]:
    """
    Generate captions with timestamps from an audio file using Vosk ASR.

    Args:
        audio_path: Path to MP3 audio file

    Returns:
        List of caption objects: [{"start": float, "end": float, "text": str}, ...]
    """
    logger.info(f"Generating captions from {audio_path}")

    try:
        import speech_recognition as sr

        # Convert MP3 to raw PCM for Vosk
        recognizer = sr.Recognizer()
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)

        # Convert to PCM bytes (16-bit, 16kHz, mono)
        raw_bytes = audio_data.get_raw_data(
            convert_rate=16000,
            convert_width=2,
            convert_mono=True,
        )

        return _transcribe_vosk(raw_bytes)

    except Exception as e:
        logger.error(f"Failed to generate captions: {e}")
        # Fallback: return the full audio as one block
        return [{"start": 0.0, "end": 60.0, "text": ""}]


def _transcribe_vosk(pcm_bytes: bytes) -> list[dict]:
    """
    Transcribe PCM audio using Vosk and generate caption segments.

    Args:
        pcm_bytes: Raw PCM audio bytes (16-bit, 16kHz, mono)

    Returns:
        List of caption segments with timestamps
    """
    model = _load_vosk_model()
    if model is None:
        return [{"start": 0.0, "end": 60.0, "text": ""}]

    sample_rate = 16000.0
    recognizer = vosk.KaldiRecognizer(model, sample_rate)
    recognizer.SetMaxAlternatives(1)
    recognizer.SetWords(True)

    chunks = []
    # Process audio in chunks (0.5s = 8000 bytes at 16kHz 16-bit)
    chunk_size = 8000
    for i in range(0, len(pcm_bytes), chunk_size):
        chunk = pcm_bytes[i : i + chunk_size]
        if i + chunk_size >= len(pcm_bytes):
            # Final chunk
            recognizer.Finalize()
        if recognizer.AcceptWaveform(chunk):
            result = recognizer.Result()
            if result:
                chunks.append(result)

    # Parse all results into caption segments
    segments = []
    for chunk_json in chunks:
        try:
            data = json.loads(chunk_json)
            text = data.get("text", "").strip()
            if not text:
                continue

            # Try to get word-level timestamps
            if "result" in data and len(data["result"]) > 0:
                word_start = data["result"][0].get("start", 0.0)
                word_end = data["result"][-1].get("end", 0.0)
                segments.append({
                    "start": word_start,
                    "end": word_end,
                    "text": text,
                })
            else:
                # No word timestamps available
                # Estimate based on chunk position
                seg_index = len(segments)
                est_start = seg_index * 3.0
                est_end = est_start + len(text) / 15.0  # ~15 chars per second
                segments.append({
                    "start": est_start,
                    "end": est_end,
                    "text": text,
                })
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse Vosk result: {e}")

    logger.info(f"Generated {len(segments)} caption segments")
    return segments


def format_caption_text(text: str, max_chars: int = 42) -> list[str]:
    """
    Split caption text into multiple lines for readability.

    Args:
        text: Raw caption text
        max_chars: Maximum characters per line

    Returns:
        List of lines
    """
    words = text.split()
    lines = []
    current_line = []

    for word in words:
        if len(" ".join(current_line)) + len(word) + 1 <= max_chars:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]

    if current_line:
        lines.append(" ".join(current_line))

    return lines
