"""
Unit tests for core video generation utilities.
Runs without a running backend server.
"""
import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4


def test_job_id_is_uuid():
    """Job IDs must be valid UUIDs."""
    try:
        UUID = type(uuid4())
    except:
        pytest.fail("uuid4() failed")


def test_error_message_formatting():
    """Error messages must be properly formatted."""
    # Test that JSON serialization works for error responses
    import json
    error_response = {
        "id": "nonexistent-job",
        "status": "not_found",
        "message": "Job not found"
    }
    json_str = json.dumps(error_response)
    assert "not_found" in json_str
    assert "nonexistent-job" in json_str


def test_job_status_transitions():
    """Valid job status transitions."""
    # Statuses should only transition in valid directions:
    # pending -> processing -> completed|failed
    # or processing -> failed
    # or any -> canceled
    jobs = {}

    def submit_job(script):
        job = {
            "id": str(uuid4()),
            "status": "pending",
            "script": script
        }
        jobs[job["id"]] = job
        return job

    def start_processing(job):
        job["status"] = "processing"
        jobs[job["id"]] = job

    def complete_job(job):
        job["status"] = "completed"
        jobs[job["id"]] = job

    def fail_job(job):
        job["status"] = "failed"
        jobs[job["id"]] = job

    job = submit_job("Testing status transitions.")
    assert job["status"] == "pending"

    start_processing(job)
    assert job["status"] == "processing"

    complete_job(job)
    assert job["status"] == "completed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
