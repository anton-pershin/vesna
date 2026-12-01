"""Deterministic voice-manifest checks for the explicit application live runner."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


def load_application_live_module():
    path = Path(__file__).parents[1] / "application_live_checks.py"
    spec = importlib.util.spec_from_file_location("application_live_checks", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, status_code, *, document=None, content=b"", headers=None):
        self.status_code = status_code
        self._document = document
        self.content = content
        self.headers = headers or {}

    def json(self):
        return self._document


class FakeClient:
    def __init__(self, voice_id="kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184", authenticated=True):
        self.voice_id = voice_id
        self.authenticated = authenticated
        self.base_url = "https://app.test"
        self.audio = b"x" * 1001
        self.requests = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def get(self, path, headers=None):
        self.requests.append((path, headers))
        if not self.authenticated:
            return FakeResponse(401)
        if path.endswith("/manifest"):
            return FakeResponse(200, document={"voice_id": self.voice_id})
        if path.endswith("/text"):
            return FakeResponse(200, document={"version": "v1", "paragraphs": [{"id": "p0"}]})
        if path.endswith("/timings"):
            return FakeResponse(200, document={"version": "v1", "timings": [{"id": "p0"}]})
        if path.endswith("/audio") and headers and "Range" in headers:
            if headers["Range"] == "bytes=100-199":
                return FakeResponse(
                    206,
                    content=self.audio[100:200],
                    headers={"Content-Range": f"bytes 100-199/{len(self.audio)}"},
                )
            return FakeResponse(416)
        if path.endswith("/audio"):
            return FakeResponse(200, content=self.audio)
        raise AssertionError(path)


def test_live_artifact_check_accepts_manifest_with_selected_voice(monkeypatch):
    module = load_application_live_module()
    monkeypatch.setattr(
        module.httpx,
        "Client",
        lambda **_kwargs: FakeClient(authenticated=False),
    )
    client = FakeClient()

    _, _, audio, checks = module.artifact_data(
        client,
        {"id": "item", "version": "v1"},
        "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184",
    )

    assert len(audio) == 1001
    assert checks["manifest_voice_id"] == "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"
    assert checks["unauthenticated_artifact_status"] == 401


def test_live_artifact_check_rejects_wrong_manifest_voice_before_artifacts():
    module = load_application_live_module()
    client = FakeClient(voice_id="piper-en-us-joe-medium-cf910fb5")

    with pytest.raises(AssertionError):
        module.artifact_data(
            client,
            {"id": "item", "version": "v1"},
            "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184",
        )
    assert client.requests == [("/api/items/item/versions/v1/manifest", None)]
