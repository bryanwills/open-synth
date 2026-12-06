import os
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_scripts_generate_missing_topic():
    r = client.post("/api/scripts/generate", json={})
    assert r.status_code == 422
    assert "topic is required" in r.json()["detail"]


def test_scripts_vary_missing_script():
    r = client.post("/api/scripts/vary", json={})
    assert r.status_code == 422
    assert "script is required" in r.json()["detail"]


def test_scripts_improve_missing_script():
    r = client.post("/api/scripts/improve", json={})
    assert r.status_code == 422
    assert "script is required" in r.json()["detail"]


@pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set (integration test would be ~real)")
def test_scripts_generate_success():
    """Integration test that actually calls the API (requires real API key)."""
    r = client.post("/api/scripts/generate", json={"topic": "Introduction to Python"})
    assert r.status_code == 200
    data = r.json()
    assert "script" in data
    assert len(data["script"]) > 100
    assert data["topic"] == "Introduction to Python"
    assert data["tone"] == "professional"
    assert data["length"] == "medium"


@pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set (integration test would be ~real)")
def test_scripts_generate_custom_options():
    r = client.post("/api/scripts/generate", json={
        "topic": "How to use Git",
        "tone": "casual",
        "length": "short"
    })
    assert r.status_code == 200
    data = r.json()
    assert "script" in data
    assert len(data["script"]) > 50
    assert data["tone"] == "casual"
    assert data["length"] == "short"


@pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set (integration test would be ~real)")
def test_scripts_vary_success():
    r = client.post("/api/scripts/vary", json={
        "script": "Welcome to the demonstration of our platform.",
        "style": "slightly shorter"
    })
    assert r.status_code == 200
    data = r.json()
    assert "script" in data
    assert len(data["script"]) > 0
    assert data["style"] == "slightly shorter"


@pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set (integration test would be ~real)")
def test_scripts_improve_success():
    r = client.post("/api/scripts/improve", json={
        "script": "Welcome to the demonstration of our platform.",
        "feedback": "Make it more professional"
    })
    assert r.status_code == 200
    data = r.json()
    assert "script" in data
    assert len(data["script"]) > 0
    assert data["feedback"] == "Make it more professional"
