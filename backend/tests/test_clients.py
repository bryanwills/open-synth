"""
Test Client API Tests
Uses FastAPI's TestClient for API testing without requiring the server to be running.
"""
import sys
import pytest
sys.path.insert(0, "/Users/bryanwills/code/llc/rea/video-studio/backend")
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    """Test the health endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "1.0.0"


def test_get_avatars():
    """Test listing avatars."""
    response = client.get("/api/avatars")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 4


def test_get_voices():
    """Test listing voices."""
    response = client.get("/api/voices")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_get_templates():
    """Test listing templates."""
    response = client.get("/api/templates")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_create_video():
    """Test creating a new video job."""
    response = client.post("/api/videos/create", json={"script": "Test video"})
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["status"] == "pending"


def test_create_video_with_options():
    """Test creating a video job with custom options."""
    response = client.post("/api/videos/create", json={
        "script": "Test video with options",
        "avatar_id": "business_man",
        "language": "en-US"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "pending"


def test_get_video_not_found():
    """Test getting a video that doesn't exist."""
    response = client.get("/api/videos/nonexistent-job-id")
    assert response.status_code == 200
    data = response.json()
    # Should return status not_found or fail
    assert isinstance(data, dict)


def test_validation_error():
    """Test validation when script is missing."""
    response = client.post("/api/videos/create", json={})
    assert response.status_code == 422


def test_video_job_status():
    """Test querying job status."""
    # Create a job
    response = client.post("/api/videos/create", json={"script": "Status test"})
    assert response.status_code == 200
    job_id = response.json()["id"]

    # Query its status
    response = client.get(f"/api/videos/{job_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == job_id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
