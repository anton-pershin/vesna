"""Durable issue #15 evidence integrity and acceptance-limit checks."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parents[2]
EVIDENCE = ROOT / "evidence" / "british-tts-voice"


def load(name: str):
    return json.loads((EVIDENCE / name).read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_matched_listening_evidence_is_complete_and_within_memory_limit():
    evaluation = load("voice-evaluation.json")
    assert set(evaluation["configurations"]) == {"joe", "cori", "emma", "george"}
    assert evaluation["selection"]["candidate"] == "george"
    assert "much better than Joe" in evaluation["selection"]["result"]
    assert "certain extent" in evaluation["selection"]["result"]
    assert evaluation["selection"]["user_comment"].startswith(
        "https://github.com/anton-pershin/vesna/issues/15#issuecomment-"
    )
    for candidate in evaluation["candidates"]:
        for text_name, item in candidate["texts"].items():
            assert len(item["runs"]) == 3
            sample = EVIDENCE / item["durable_sample"]
            assert sample.is_file()
            assert sha256(sample) == item["durable_sample_sha256"]
            assert item["maximum_peak_rss_kib"] * 1024 <= evaluation["memory_limit_bytes"]
            for run in item["runs"]:
                assert run["wall_seconds"] > 0
                assert run["audio_seconds"] > 0
                assert run["wall_per_audio"] > 0
                assert run["format"]["streams"][0]["channels"] == 1


def test_final_boundary_and_command_samples_pass_all_limits():
    boundary = load("boundary-evaluation.json")
    assert boundary["status"] == "pass"
    assert boundary["input"]["characters"] == 3999
    assert boundary["input"]["sha256"] == sha256(EVIDENCE / "boundary-text.txt")
    assert boundary["settings"]["max_chunk_characters"] == 150
    final = boundary["final_locked_entry_point"]
    assert final["wall_seconds"] <= boundary["limits"]["wall_seconds"]
    assert final["wav_bytes"] <= boundary["limits"]["wav_bytes"]
    assert final["peak_rss_bytes"] == final["peak_rss_kib"] * 1024
    assert final["peak_rss_bytes"] <= boundary["limits"]["peak_rss_bytes"]
    assert final["memory_pass"] is True
    assert final["time_pass"] is True
    assert final["wav_size_pass"] is True
    assert len(boundary["attempts"]) == 5
    assert [item["memory_pass"] for item in boundary["attempts"]] == [
        False,
        False,
        False,
        False,
        True,
    ]

    command = load("command-adapter-evaluation.json")
    assert command["status"] == "pass"
    assert command["voice_identity"] == boundary["voice_identity"]
    for item in command["samples"].values():
        assert item["existing_wav_validator"] == "pass"
        assert item["format"]["streams"][0]["sample_rate"] == "24000"
        assert item["format"]["streams"][0]["channels"] == 1
        assert sha256(EVIDENCE / item["sample_path"]) == item["output_sha256"]
    generic = command["generic_command_adapter"]
    assert generic["status"] == "pass"
    assert generic["class"] == "vesna.tts.CommandSpeechEngine"
    assert generic["timeout_seconds"] == 600
    assert generic["max_output_bytes"] == 25_000_000
    assert set(generic["samples"]) == {"core", "punctuation"}
    for item in generic["samples"].values():
        assert item["existing_wav_validator"] == "pass"
        assert item["format"]["streams"][0]["sample_rate"] == "24000"
        assert item["format"]["streams"][0]["channels"] == 1
        assert sha256(EVIDENCE / item["sample_path"]) == item["output_sha256"]


def test_real_article_and_markdown_used_verified_george_manifests():
    live = load("live-preparation-results.json")
    assert live["tts_voice_id"] == "kokoro-en-gb-george-beb0d184"
    assert [item["check"] for item in live["results"]] == ["article_live", "markdown_live"]
    for item in live["results"]:
        assert item["status"] == "pass"
        assert item["manifest_voice_id"] == live["tts_voice_id"]
        assert item["audio_bytes"] > 1000
        assert item["complete_ffmpeg_decode"] == "pass"
        assert item["range_206"] is True
        assert item["range_416"] is True
        assert item["unauthenticated_artifact_status"] == 401
        assert item["credentials_recorded"] is False
    markdown = live["results"][1]
    assert markdown["paragraphs"] == 4
    assert markdown["source_sha256"] == sha256(EVIDENCE / "live-sample.markdown")
    assert markdown["timing_version_matches_text"] is True
    assert markdown["preparation_continued_after_disconnect"] is True
    checks = live["deployment_checks"]
    assert checks["tts_listener_loopback_only"] is True
    assert checks["public_tts_exposure"] is False
    assert checks["real_loopback_synthesis_successful_requests"] == 5
    assert checks["controlled_processes_stopped"] is True
    assert checks["credentials_or_password_hashes_in_logs"] is False


def test_model_installation_verified_all_selected_assets():
    installation = load("installation-results.json")
    assert installation["status"] == "pass"
    assert set(installation["assets"]) == {
        "kokoro-v1.0.onnx",
        "voices-v1.0.bin",
        "README.md",
        "VOICES.md",
        "LICENSE",
    }
    for item in installation["assets"].values():
        assert item["installer_hash_check"] == "pass"
        assert len(item["sha256"]) == 64
