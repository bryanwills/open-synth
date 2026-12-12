"""
Scripts API Integration Tests
Tests the scripts (AI writing) endpoints.
"""
import pytest
import httpx

API_BASE = "http://localhost:8000/api"


def test_scripts_generate_missing_topic():
    resp = httpx.post(f"{API_BASE}/scripts/generate", json={}, timeout=5.0)
    assert resp.status_code == 422
    assert "topic is required" in resp.json()["detail"]


def test_scripts_generate_success():
    """Generate a script from a topic (requires real ANTHROPIC_API_KEY)."""
    payload = {"topic": "Introduction to Python"}
    resp = httpx.post(f"{API_BASE}/scripts/generate", json=payload, timeout=60.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "script" in data
    assert len(data["script"]) > 50
    assert data["topic"] == "Introduction to Python"
    assert data["tone"] == "professional"
    assert data["length"] == "medium"


def test_scripts_generate_custom_options():
    """Generate a script with custom tone and length options."""
    payload = {
        "topic": "How to use Git",
        "tone": "casual",
        "length": "short"
    }
    resp = httpx.post(f"{API_BASE}/scripts/generate", json=payload, timeout=60.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "script" in data
    assert len(data["script"]) > 50
    assert data["tone"] == "casual"
    assert data["length"] == "short"


def test_scripts_vary_missing_script():
    resp = httpx.post(f"{API_BASE}/scripts/vary", json={}, timeout=5.0)
    assert resp.status_code == 422
    assert "script is required" in resp.json()["detail"]


def test_scripts_vary_success():
    """Generate a variation of an existing script."""
    payload = {
        "script": "Welcome to the demonstration of our platform. This tool helps teams collaborate more effectively.",
        "style": "slightly shorter"
    }
    resp = httpx.post(f"{API_BASE}/scripts/vary", json=payload, timeout=60.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "script" in data
    assert len(data["script"]) > 0
    # Different from original (not just empty)
    assert data["script"] != ""
    assert data["style"] == "slightly shorter"


def test_scripts_improve_missing_script():
    resp = httpx.post(f"{API_BASE}/scripts/improve", json={}, timeout=5.0)
    assert resp.status_code == 422
    assert "script is required" in resp.json()["detail"]


def test_scripts_improve_success():
    """Improve an existing script."""
    payload = {
        "script": "Welcome to the demo.",
        "feedback": "Make it more professional and detailed"
    }
    resp = httpx.post(f"{API_BASE}/scripts/improve", json=payload, timeout=60.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "script" in data
    assert len(data["script"]) > 0
    assert data["feedback"] == "Make it more professional and detailed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
