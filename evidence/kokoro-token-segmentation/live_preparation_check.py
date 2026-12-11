"""Controlled issue #18 loopback preparation check; never prints credentials."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import secrets
import shlex
import socket
import subprocess
import sys
import threading
import time

from fastapi.testclient import TestClient
import httpx
import uvicorn

from vesna.api import create_app
from vesna.artifacts import ArtifactStore
from vesna.auth import hash_password
from vesna.config import Settings
from vesna.db import Database
from vesna.tts import TtsClient, create_tts_app
from vesna.worker import Worker

VOICE_ID = "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"
ORIGIN = "https://app.test"


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


class RecordingTts:
    def __init__(self, settings: Settings, fail_before: str | None = None):
        self.client = TtsClient(
            settings.tts_url,
            connect_timeout=settings.tts_connect_timeout,
            overall_timeout=settings.tts_overall_timeout,
            max_response_bytes=settings.tts_response_max_bytes,
        )
        self.fail_before = fail_before
        self.failed = False
        self.calls = []
        self.successes = []

    def synthesize(self, text: str) -> bytes:
        self.calls.append(text)
        if self.fail_before == text and not self.failed:
            self.failed = True
            raise RuntimeError("controlled failure before the private request")
        started = time.monotonic()
        audio = self.client.synthesize(text)
        self.successes.append(
            {
                "text": text,
                "wall_seconds": round(time.monotonic() - started, 2),
                "wav_bytes": len(audio),
                "wav_sha256": sha256(audio),
            }
        )
        return audio


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit("usage: live_preparation_check.py MODEL_DIR RUNTIME_DIR OUTPUT_JSON")
    root = Path(__file__).parents[2].resolve()
    model_dir = Path(sys.argv[1]).resolve()
    runtime = Path(sys.argv[2]).resolve()
    output_path = Path(sys.argv[3]).resolve()
    runtime.mkdir(parents=True, exist_ok=True)

    port = free_port()
    command = shlex.join(
        [
            str(Path(sys.executable).with_name("vesna-kokoro")),
            "--model",
            str(model_dir / "kokoro-v1.0.onnx"),
            "--voices",
            str(model_dir / "voices-v1.0.bin"),
            "--voice",
            "bm_george",
            "--input",
            "{input}",
            "--output",
            "{output}",
            "--speed",
            "1.0",
            "--sentence-pause",
            "0.5",
            "--clause-pause",
            "0.1",
            "--max-input-chars",
            "4000",
        ]
    )
    common = {
        "database_path": runtime / "vesna.sqlite3",
        "artifact_root": runtime / "artifacts",
        "public_origin": ORIGIN,
        "max_paragraph_chars": 4000,
        "tts_url": f"http://127.0.0.1:{port}/synthesize",
        "tts_overall_timeout": 600.0,
        "tts_response_max_bytes": 25_000_000,
        "tts_engine_timeout": 600.0,
        "worker_lease_seconds": 900.0,
        "voice_id": VOICE_ID,
    }
    password = secrets.token_urlsafe(32)
    settings = Settings(
        **common,
        password_hash=hash_password(password, salt=secrets.token_bytes(16)),
        static_dir=root / "public",
        build_commit=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
    )
    tts_settings = Settings(**common, tts_engine_command=command).for_tts()
    config = uvicorn.Config(
        create_tts_app(tts_settings),
        host="127.0.0.1",
        port=port,
        proxy_headers=False,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="controlled-loopback-tts")
    thread.start()
    stopped = False
    try:
        deadline = time.monotonic() + 30
        while not server.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("controlled TTS listener did not start")
            time.sleep(0.05)

        database = Database(settings.database_path)
        store = ArtifactStore(settings.artifact_root)
        evidence = Path(__file__).parent
        fixture_names = ["notation-clauses", "notation-spaced", "notation-unbroken"]
        paragraphs = ["Preparation retains this ordinary sentence."] + [
            (evidence / f"{name}.txt").read_text(encoding="utf-8")
            for name in fixture_names
        ]
        markdown = "\n\n".join(paragraphs).encode("utf-8")
        with TestClient(create_app(settings, database=database, store=store), base_url=ORIGIN) as client:
            response = client.post(
                "/api/auth/sign-in", json={"password": password}, headers={"Origin": ORIGIN}
            )
            assert response.status_code == 204
            response = client.post(
                "/api/items/markdown",
                files={"file": ("token-preparation.markdown", markdown, "text/markdown")},
                headers={"Origin": ORIGIN},
            )
            assert response.status_code == 202, response.text
            item_id = response.json()["id"]

            first_tts = RecordingTts(settings, fail_before=paragraphs[1])
            Worker(settings, database, store, tts_client=first_tts).run_once()
            assert database.get_item(item_id)["state"] == "failed"
            assert first_tts.calls == paragraphs[:2]
            assert [item["text"] for item in first_tts.successes] == paragraphs[:1]

            response = client.post(f"/api/items/{item_id}/retry", headers={"Origin": ORIGIN})
            assert response.status_code == 202
            retry_tts = RecordingTts(settings)
            Worker(settings, database, store, tts_client=retry_tts).run_once()
            detail = client.get(f"/api/items/{item_id}")
            assert detail.status_code == 200
            item = detail.json()["item"]
            assert item["state"] == "ready", item
            assert retry_tts.calls == paragraphs[1:]

            version = item["version"]
            base = f"/api/items/{item_id}/versions/{version}"
            manifest_response = client.get(f"{base}/manifest")
            text_response = client.get(f"{base}/text")
            timings_response = client.get(f"{base}/timings")
            audio_response = client.get(f"{base}/audio")
            assert all(
                response.status_code == 200
                for response in (manifest_response, text_response, timings_response, audio_response)
            )
            manifest = manifest_response.json()
            text = text_response.json()
            timings = timings_response.json()
            assert manifest["voice_id"] == VOICE_ID
            assert text["version"] == timings["version"] == version
            assert [paragraph["text"] for paragraph in text["paragraphs"]] == paragraphs
            assert len(timings["timings"]) == len(paragraphs)
            assert [entry["id"] for entry in timings["timings"]] == [
                paragraph["id"] for paragraph in text["paragraphs"]
            ]
            assert all(
                entry["end"] > entry["start"] for entry in timings["timings"]
            )
            assert all(
                timings["timings"][index]["start"]
                >= timings["timings"][index - 1]["end"]
                for index in range(1, len(paragraphs))
            )
            assert sha256(text_response.content) == manifest["text_sha256"]
            assert sha256(timings_response.content) == manifest["timings_sha256"]
            assert sha256(audio_response.content) == manifest["audio_sha256"]

            audio_path = runtime / "prepared.mp3"
            audio_path.write_bytes(audio_response.content)
            decode = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(audio_path), "-f", "null", "-"],
                check=False,
                capture_output=True,
            )
            assert decode.returncode == 0, decode.stderr.decode("utf-8", errors="replace")
            probe = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            successes = first_tts.successes + retry_tts.successes
            assert [item["text"] for item in successes] == paragraphs
            assert all(item["wall_seconds"] <= 600 for item in successes)
            assert all(item["wav_bytes"] <= 25_000_000 for item in successes)
            result = {
                "status": "pass",
                "implementation_commit": settings.build_commit,
                "voice_identity": VOICE_ID,
                "source_sha256": sha256(markdown),
                "paragraphs": len(paragraphs),
                "timing_entries": len(timings["timings"]),
                "timing_ids_match": True,
                "timings_ordered": True,
                "version_hashes_match": True,
                "audio_bytes": len(audio_response.content),
                "audio_sha256": sha256(audio_response.content),
                "audio_seconds": float(probe.stdout.strip()),
                "complete_ffmpeg_decode": "pass",
                "initial_real_tts_paragraphs": [0],
                "injected_failure_before_paragraph": 1,
                "retry_real_tts_paragraphs": [1, 2, 3],
                "retry_reused_paragraphs": [0],
                "per_paragraph_tts": [
                    {key: value for key, value in item.items() if key != "text"}
                    | {"paragraph_index": index}
                    for index, item in enumerate(successes)
                ],
                "tts_listener_loopback_only": True,
                "public_tts_exposure": False,
                "credentials_recorded": False,
            }
    finally:
        server.should_exit = True
        thread.join(30)
        stopped = not thread.is_alive()
        if not stopped:
            raise RuntimeError("controlled TTS listener did not stop")
    result["controlled_processes_stopped"] = stopped
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
