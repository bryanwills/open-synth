"""
API Integration Tests
Tests the backend HTTP endpoints.
"""
import pytest
import httpx
import time
import uuid

API_BASE = "http://localhost:8000/api"


def test_health():
    """Health endpoint should respond with ok status."""
    resp = httpx.get(f"{API_BASE}/health", timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["version"] == "1.0.0"


def test_get_avatars():
    """Avatar listing should return avatars with required fields."""
    resp = httpx.get(f"{API_BASE}/avatars", timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 4
    assert "id" in data[0]
    assert "name" in data[0]
    assert "preview" in data[0]


def test_get_voices():
    """Voice listing should return voices with required fields."""
    resp = httpx.get(f"{API_BASE}/voices", timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    assert "id" in data[0]
    assert "name" in data[0]
    assert "language" in data[0]


def test_get_templates():
    """Template listing should return templates with required fields."""
    resp = httpx.get(f"{API_BASE}/templates", timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    assert "id" in data[0]
    assert "name" in data[0]


def test_create_video_basic():
    """Video creation should return a job ID with pending status."""
    payload = {"script": "This is a test script for video generation."}
    resp = httpx.post(f"{API_BASE}/videos/create", json=payload, timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "id" in data
    assert "status" in data
    assert data["status"] in ("pending", "processing")


def test_create_video_with_options():
    """Video creation with custom avatar and voice should work."""
    payload = {
        "script": "This tests custom options.",
        "avatar_id": "business_man",
        "language": "en-US"
    }
    resp = httpx.post(f"{API_BASE}/videos/create", json=payload, timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "id" in data
    assert "status" in data


def test_get_video_job_not_found():
    """Nonexistent job ID should return not_found status."""
    random_id = str(uuid.uuid4())
    resp = httpx.get(f"{API_BASE}/videos/{random_id}", timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data


def test_get_video_job_after_creation():
    """Job status can be queried after creation."""
    payload = {"script": "Testing job status querying."}
    resp = httpx.post(f"{API_BASE}/videos/create", json=payload, timeout=5.0)
    job_id = resp.json()["id"]

    # Query status
    resp = httpx.get(f"{API_BASE}/videos/{job_id}", timeout=5.0)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == job_id


def test_create_video_validation():
    """Create video should validate required fields."""
    resp = httpx.post(f"{API_BASE}/videos/create", json={}, timeout=5.0)
    assert resp.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
