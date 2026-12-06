"""Brand Kit service - manages user brand configuration."""
import json
import threading

# In-memory store keyed by user_id (for now, "default" user)
_brand_store = {
    "default": {
        "primary_color": "#1a73e8",
        "secondary_color": "#f5f5f5",
        "font_name": "Arial",
        "logo_url": None,
        "apply_to_all": False,
    }
}
_lock = threading.Lock()


def save_brand_kit(user_id: str, kit: dict) -> dict:
    """Save a user's brand kit configuration."""
    with _lock:
        _brand_store[user_id] = kit
    return kit


def get_brand_kit(user_id: str) -> dict:
    """Get a user's brand kit configuration, or defaults."""
    with _lock:
        kit = _brand_store.get(user_id)
        if kit:
            return kit
        # Return defaults
        return {
            "primary_color": "#1a73e8",
            "secondary_color": "#f5f5f5",
            "font_name": "Arial",
            "logo_url": None,
            "apply_to_all": False,
        }


def list_brand_kits() -> list[dict]:
    """List all brand kit user IDs."""
    with _lock:
        return [{"id": uid, "name": uid} for uid in _brand_store.keys()]
