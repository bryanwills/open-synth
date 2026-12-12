"""
Integration tests for the API service endpoints.
Tests external app integration via service API with API key authentication.
"""
import json
import sys
import pytest
from pathlib import Path

# Add parent directory to path so imports work
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import time

API_BASE = "http://localhost:8000"


@pytest.fixture(scope="module", autouse=True)
def setup_client():
    """Create API key for tests and clean up afterward."""
    # Create API key for our test app
    payload = {"name": "integration_tests", "app_id": "integration_tests", "max_requests": 100}
    r = requests.post(f"{API_BASE}/api/api-keys/create", json=payload)
    if r.status_code != 200:
        pytest.skip(f"Could not create API key: {r.text}")

    test_key = r.json()["key"]
    yield test_key

    # Clean up - find and revoke the key we created
    keys = requests.get(f"{API_BASE}/api/api-keys/list?app_id=integration_tests").json()
    for k in keys:
        if k["name"] == "integration_tests":
            requests.post(f"{API_BASE}/api/api-keys/revoke/{k['id']}")


@pytest.mark.order(1)
def test_no_api_key(setup_client):
    """Should require API key."""
    r = requests.post(f"{API_BASE}/api/service/videos", json={"text": "test"})
    assert r.status_code in [401, 422]


@pytest.mark.order(2)
def test_invalid_api_key(setup_client):
    """Should reject invalid API key."""
    r = requests.post(f"{API_BASE}/api/service/videos",
                      json={"text": "test"},
                      headers={"X-API-Key": "invalid"})
    assert r.status_code == 403


@pytest.mark.order(3)
def test_create_video(setup_client):
    """Should create a video generation job."""
    headers = {"X-API-Key": setup_client}
    payload = {
        "text": "This is a test video generated via the API service.",
        "voice": "en-US-GuyNeural",
        "avatar": "business_woman"
    }
    r = requests.post(f"{API_BASE}/api/service/videos", json=payload, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "job_id" in data
    assert data["status"] == "pending"
    return data["job_id"]


@pytest.mark.order(4)
def test_get_video_status(setup_client):
    """Should return job status."""
    # Create a job first
    headers = {"X-API-Key": setup_client}
    payload = {"text": "test status", "voice": "", "avatar": ""}
    r = requests.post(f"{API_BASE}/api/service/videos", json=payload, headers=headers)
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    # Check status
    r = requests.get(f"{API_BASE}/api/service/videos/{job_id}", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "status" in data
    assert data["id"] == job_id


@pytest.mark.order(5)
def test_list_jobs(setup_client):
    """Should list jobs."""
    headers = {"X-API-Key": setup_client}

    # Filter by our app_id
    r = requests.get(f"{API_BASE}/api/service/jobs?app_id=integration_tests", headers=headers)
    assert r.status_code == 200
    jobs = r.json()
    assert isinstance(jobs, list)


@pytest.mark.order(6)
def test_list_jobs_by_status(setup_client):
    """Should filter jobs by status."""
    headers = {"X-API-Key": setup_client}

    r = requests.get(f"{API_BASE}/api/service/jobs?status=pending&app_id=integration_tests",
                     headers=headers)
    assert r.status_code == 200
    jobs = r.json()
    assert isinstance(jobs, list)

    # All jobs should have status "pending" or "processing"
    for job in jobs:
        assert job["status"] in ["pending", "processing"]


@pytest.mark.order(7)
def test_revoke_job(setup_client):
    """Should be able to revoke a pending job."""
    headers = {"X-API-Key": setup_client}

    # Create a job
    payload = {"text": "test revoke", "voice": "", "avatar": ""}
    r = requests.post(f"{API_BASE}/api/service/videos", json=payload, headers=headers)
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    # Revoke it
    r = requests.post(f"{API_BASE}/api/service/jobs/{job_id}/revoke", headers=headers)
    assert r.status_code == 200


@pytest.mark.order(8)
def test_api_key_management(setup_client):
    """Should be able to list API keys."""
    r = requests.get(f"{API_BASE}/api/api-keys/list?app_id=integration_tests")
    assert r.status_code == 200
    keys = r.json()
    assert isinstance(keys, list)
    # Should have our test key
    assert len(keys) >= 1


@pytest.mark.order(9)
def test_api_key_validation(setup_client):
    """Should validate API keys."""
    r = requests.get(f"{API_BASE}/api/api-keys/validate/{setup_client}")
    assert r.status_code == 200
    data = r.json()
    assert data["valid"] is True
    assert data["info"]["app_id"] == "integration_tests"

    # Invalid key
    r = requests.get(f"{API_BASE}/api/api-keys/validate/invalid_key")
    assert r.status_code == 200
    data = r.json()
    assert data["valid"] is False


@pytest.mark.order(10)
def test_service_status(setup_client):
    """Health check should work."""
    headers = {"X-API-Key": setup_client}
    r = requests.get(f"{API_BASE}/api/service/status", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
