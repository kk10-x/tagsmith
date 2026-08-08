"""API + mock-synth tests. No API key required — the app runs in mock mode."""

from __future__ import annotations

import io
import wave

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_config_reports_mock_without_key():
    r = client.get("/api/config")
    body = r.json()
    assert body["mock"] is True
    assert body["live_enabled"] is False
    assert body["sample_script"]


def test_tags_dictionary():
    r = client.get("/api/tags")
    cats = r.json()["categories"]
    assert "emotion" in cats
    assert "whispers" in cats["delivery"]


def test_lint_endpoint():
    r = client.post("/api/lint", json={"script": "[laughts] typo here"})
    findings = r.json()["findings"]
    assert any(f["rule"] == "unknown-tag" for f in findings)


def test_synth_returns_wav_in_mock_mode():
    r = client.post("/api/synth", json={"text": "[whispers] hello", "variant": "A"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/wav"
    assert r.headers["x-tagsmith-live"] == "false"
    assert r.headers["x-tagsmith-variant"] == "A"
    # It is a real, parseable WAV with audio in it.
    with wave.open(io.BytesIO(r.content), "rb") as w:
        assert w.getnchannels() == 1
        assert w.getnframes() > 0


def test_synth_is_deterministic_and_tag_sensitive():
    a1 = client.post("/api/synth", json={"text": "[whispers] hello world"}).content
    a2 = client.post("/api/synth", json={"text": "[whispers] hello world"}).content
    b = client.post("/api/synth", json={"text": "[shouts] hello world"}).content
    assert a1 == a2  # deterministic
    assert a1 != b  # tags change the audio
