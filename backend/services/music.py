"""
Music service - manages music track selection from free music library.

Tracks are sourced from Bensound (royalty-free) and similar sources.
"""

AVAILABLE_TRACKS = [
    {"id": "ukulele", "name": "Ukulele", "artist": "Bensound", "category": "uplifting", "duration": 160, "url": "https://www.bensound.com/bensound-music/bensound-ukulele.mp3"},
    {"id": "dreams", "name": "Dreams", "artist": "Bensound", "category": "ambient", "duration": 164, "url": "https://www.bensound.com/bensound-music/bensound-dreams.mp3"},
    {"id": "happy-rock", "name": "Happy Rock", "artist": "Bensound", "category": "uplifting", "duration": 174, "url": "https://www.bensound.com/bensound-music/bensound-happyrock.mp3"},
    {"id": "creative-minds", "name": "Creative Minds", "artist": "Bensound", "category": "corporate", "duration": 172, "url": "https://www.bensound.com/bensound-music/bensound-creativeminds.mp3"},
    {"id": "together", "name": "Together", "artist": "Bensound", "category": "corporate", "duration": 163, "url": "https://www.bensound.com/bensound-music/bensound-together.mp3"},
    {"id": "sunny-day", "name": "Sunny Day", "artist": "Bensound", "category": "uplifting", "duration": 114, "url": "https://www.bensound.com/bensound-music/bensound-sunnyday.mp3"},
]


def available_tracks() -> list[dict]:
    """Return list of available music tracks."""
    return AVAILABLE_TRACKS


def get_track(track_id: str) -> dict | None:
    """Get a specific track by ID."""
    for track in AVAILABLE_TRACKS:
        if track["id"] == track_id:
            return track
    return None


def download_track(track_id: str, output_dir: str = "/tmp/music") -> str | None:
    """Download a music track to a local file. Returns path or None on failure."""
    import os
    from urllib.request import urlretrieve
    track = get_track(track_id)
    if not track:
        return None
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"music_{track_id}.mp3")
    try:
        urlretrieve(track["url"], output_path)
        return output_path
    except Exception as e:
        print(f"Error downloading music track {track_id}: {e}")
        return None
