"""Durable issue #18 token-segmentation evidence checks."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import wave

ROOT = Path(__file__).parents[2]
EVIDENCE = ROOT / "evidence" / "kokoro-token-segmentation"
IMPLEMENTATION = "989d4334175af33fc992630aa7a8c036924dfe54"


def load(name: str):
    return json.loads((EVIDENCE / name).read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_public_fixtures_are_split_into_measured_native_batches():
    audit = load("direct-audit.json")
    assert audit["status"] == "pass"
    assert audit["implementation_commit"] == IMPLEMENTATION
    assert audit["token_limit"] == 510
    assert audit["command_execution"].startswith("actual vesna-kokoro console script")
    expected = {
        "notation-clauses": (59, 559, [223, 335], [2400]),
        "notation-spaced": (54, 554, [332, 221], [0]),
        "notation-unbroken": (55, 584, [278, 286], [0]),
    }
    assert set(audit["fixtures"]) == set(expected)
    for name, (characters, original, final_tokens, joins) in expected.items():
        item = audit["fixtures"][name]
        assert item["status"] == "pass"
        source = EVIDENCE / item["input_path"]
        assert item["input_sha256"] == sha256(source)
        assert item["input_characters"] == characters == len(source.read_text(encoding="utf-8"))
        assert item["original_segments"] == 1
        assert item["original_tokens"] == [original]
        assert item["final_segments"] == 2
        assert item["final_segment_tokens"] == final_tokens
        assert max(final_tokens) <= 510
        assert item["join_frames"] == joins
        assert item["join_pcm_exact"] is True
        assert item["no_trailing_join_gap"] is True
        assert item["output_frames"] > 0
        assert len(item["output_sha256"]) == 64
        assert item["direct_console_script"] == "vesna-kokoro"
        assert item["normalized_text_equal"] is True
        assert item["non_whitespace_text_equal"] is True
        assert item["engine_settings_exact"] is True
        assert item["all_segments_one_native_batch"] is True


def test_real_resource_runs_and_retained_wavs_pass_all_limits():
    resource = load("resource-results.json")
    assert resource["status"] == "pass"
    assert resource["implementation_commit"] == IMPLEMENTATION
    assert resource["limits"] == {
        "wall_seconds": 600,
        "wav_bytes": 25_000_000,
        "peak_rss_bytes": 1_000_000_000,
    }
    assert resource["sequential_no_concurrent_tts"] is True
    assert set(resource["runs"]) == {
        "notation-clauses",
        "notation-spaced",
        "notation-unbroken",
        "normal-boundary",
        "unpunctuated-boundary",
    }
    for name, item in resource["runs"].items():
        assert item["peak_rss_bytes"] == item["peak_rss_kib"] * 1024
        assert item["peak_rss_bytes"] <= 1_000_000_000
        assert item["margin_to_1gb_bytes"] == 1_000_000_000 - item["peak_rss_bytes"]
        assert item["wall_seconds"] <= 600
        assert item["wav_bytes"] <= 25_000_000
        assert item["memory_pass"] is True
        assert item["time_pass"] is True
        assert item["wav_size_pass"] is True
        assert item["input_sha256"] == sha256(ROOT / item["input_path"])
        stream = item["format"]["streams"][0]
        assert stream["codec_name"] == "pcm_s16le"
        assert stream["sample_rate"] == "24000"
        assert stream["channels"] == 1
        if item["retained_audio_path"] is not None:
            audio = EVIDENCE / item["retained_audio_path"]
            assert item["output_sha256"] == sha256(audio)
            assert item["wav_bytes"] == audio.stat().st_size
            with wave.open(str(audio), "rb") as wav:
                assert wav.getnchannels() == 1
                assert wav.getframerate() == 24000
                assert wav.getsampwidth() == 2
                assert wav.getnframes() > 0
    assert resource["runs"]["normal-boundary"]["synthesized_characters"] == 3999
    assert resource["runs"]["unpunctuated-boundary"]["synthesized_characters"] == 395
    assert resource["live_preparation"]["memory_pass"] is True
    assert resource["live_preparation"]["peak_rss_bytes"] <= 1_000_000_000


def test_existing_boundaries_keep_their_original_model_segments():
    audit = load("boundary-token-audit.json")
    assert audit["status"] == "pass"
    assert audit["implementation_commit"] == IMPLEMENTATION
    normal = audit["boundaries"]["normal-boundary"]
    assert normal["synthesized_characters"] == 3999
    assert normal["initial_segments"] == normal["final_segments"] == 50
    assert normal["maximum_initial_tokens"] == normal["maximum_final_tokens"] == 100
    unpunctuated = audit["boundaries"]["unpunctuated-boundary"]
    assert unpunctuated["synthesized_characters"] == 395
    assert unpunctuated["initial_segments"] == unpunctuated["final_segments"] == 1
    assert unpunctuated["maximum_initial_tokens"] == unpunctuated["maximum_final_tokens"] == 421
    for item in audit["boundaries"].values():
        assert item["initial_tokens"] == item["final_tokens"]
        assert item["unchanged_from_character_bounded_segments"] is True
        assert item["all_segments_one_native_batch"] is True


def test_real_preparation_preserves_paragraph_timings_and_retry_cache():
    live = load("live-preparation.json")
    assert live["status"] == "pass"
    assert live["implementation_commit"] == IMPLEMENTATION
    assert live["paragraphs"] == live["timing_entries"] == 4
    assert live["timing_ids_match"] is True
    assert live["timings_ordered"] is True
    assert live["version_hashes_match"] is True
    assert live["complete_ffmpeg_decode"] == "pass"
    assert live["audio_bytes"] > 1000
    assert live["audio_seconds"] > 0
    assert live["initial_real_tts_paragraphs"] == [0]
    assert live["injected_failure_before_paragraph"] == 1
    assert live["retry_real_tts_paragraphs"] == [1, 2, 3]
    assert live["retry_reused_paragraphs"] == [0]
    assert [item["paragraph_index"] for item in live["per_paragraph_tts"]] == [0, 1, 2, 3]
    for item in live["per_paragraph_tts"]:
        assert item["wall_seconds"] <= 600
        assert item["wav_bytes"] <= 25_000_000
        assert len(item["wav_sha256"]) == 64
        assert "text" not in item
    assert live["tts_listener_loopback_only"] is True
    assert live["public_tts_exposure"] is False
    assert live["controlled_processes_stopped"] is True
    assert live["credentials_recorded"] is False


def test_evidence_scripts_and_current_documentation_match_the_contract():
    for name in ("direct_command_check.py", "live_preparation_check.py"):
        ast.parse((EVIDENCE / name).read_text(encoding="utf-8"))
    for relative in ("server/README.md", "deploy/README.md"):
        documentation = (ROOT / relative).read_text(encoding="utf-8")
        assert "510" in documentation
        assert "code-point" in documentation
        assert "larger segments are rejected before inference" not in documentation
    deploy = (ROOT / "deploy" / "README.md").read_text(encoding="utf-8")
    assert f"git checkout {IMPLEMENTATION}" in deploy
    assert "evidence/kokoro-token-segmentation/" in deploy
    root_guide = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "evidence/kokoro-token-segmentation/" in root_guide
    environment = (EVIDENCE / "environment.txt").read_text(encoding="utf-8")
    assert "python=Python 3.12.13" in environment
    assert f"implementation_commit={IMPLEMENTATION}" in environment
