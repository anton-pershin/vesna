"""Durable issue #15 evidence integrity and acceptance-limit checks."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vesna.kokoro_main import MAX_NATIVE_BATCH_TOKENS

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
    assert evaluation["latest_review"]["current_voice_identity"] == (
        "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"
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
    assert boundary["settings"]["max_segment_characters"] == 500
    assert boundary["settings"]["continuous"] is False
    assert boundary["settings"]["join_sentence_gap_seconds"] == 0.5
    assert boundary["settings"]["join_clause_gap_seconds"] == 0.1
    assert boundary["settings"]["trailing_join_gap"] is False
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
    unpunctuated = boundary["unpunctuated_segment"]
    assert unpunctuated["input_sha256"] == sha256(EVIDENCE / unpunctuated["input_path"])
    assert unpunctuated["result"]["memory_pass"] is True
    assert unpunctuated["result"]["time_pass"] is True
    assert unpunctuated["result"]["wav_size_pass"] is True
    assert unpunctuated["result"]["peak_rss_bytes"] == unpunctuated["result"]["peak_rss_kib"] * 1024
    assert unpunctuated["result"]["peak_rss_bytes"] <= 1_000_000_000
    assert unpunctuated["result"]["wall_seconds"] <= 600
    assert unpunctuated["result"]["wav_bytes"] <= 25_000_000
    rejected = boundary["overlong_unpunctuated_rejection"]
    assert rejected["input_sha256"] == sha256(EVIDENCE / rejected["input_path"])
    assert rejected["status"] == "pass"
    assert rejected["exit_status"] != 0
    assert rejected["output_created"] is False
    assert rejected["rejected_before_model_loading"] is True
    over_token = boundary["over_token_rejection"]
    assert over_token["tokens"] > over_token["token_limit"]
    assert over_token["rejected_before_inference"] is True
    assert over_token["output_created"] is False
    assert over_token["input_sha256"] == sha256(EVIDENCE / over_token["input_path"])
    batch = load("noncontinuous-batch-check.json")
    assert all(item["all_segments_one_native_batch"] for item in batch["sources"].values())
    assert all(item["maximum_tokens"] <= MAX_NATIVE_BATCH_TOKENS for item in batch["sources"].values())
    assert batch["limit"] == MAX_NATIVE_BATCH_TOKENS
    source_paths = {
        "normal-boundary": "boundary-text.txt",
        "unpunctuated-boundary": "boundary-unpunctuated-text.txt",
        "core": "voice-sample-text.txt",
        "punctuation": "punctuation-sample-text.txt",
    }
    for name, relative in source_paths.items():
        assert batch["sources"][name]["sha256"] == sha256(EVIDENCE / relative)
    assert batch["sources"]["article"]["sha256"] == load("prosody-review.json")[
        "article_segmentation"
    ]["extracted_text_sha256"]
    assert batch["rejected_over_token_segment"]["tokens"] == 531

    command = load("command-adapter-evaluation.json")
    assert command["status"] == "pass"
    assert command["voice_identity"] == boundary["voice_identity"]
    assert command["max_segment_characters"] == 500
    assert command["continuous"] is False
    assert command["sentence_join_gap_seconds"] == 0.5
    assert command["clause_join_gap_seconds"] == 0.1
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


def test_prosody_review_separates_technical_fix_from_listening_decision():
    review = load("prosody-review.json")
    assert review["technical_checks"] == "pass"
    assert review["status"] in {"pending-user-listening", "pass"}
    listening_states = [
        review["mid_sentence_regression"]["listening_status"],
        review["onset_regression"]["listening_status"],
        review["gap_review"]["listening_status"],
    ]
    if review["status"] == "pending-user-listening":
        assert any(state == "pending" for state in listening_states)
    else:
        assert listening_states == ["pass", "pass", "pass"]
    assert review["settings"]["continuous"] is False
    assert review["settings"]["trim"] is True
    assert review["settings"]["onset_lead_in_seconds"] == 0.0
    assert review["settings"]["ordinary_space_splits"] is False
    assert review["settings"]["artificial_pitch_shift"] is False
    mid = review["mid_sentence_regression"]
    assert mid["previous_split_between_something_and_in"] is True
    assert mid["revised_phrase_intact"] is True
    assert mid["segmentation_status"] == "pass"
    assert all(item["characters"] <= 500 for item in mid["revised_segments"])
    intonation = review["intonation_regression"]
    assert intonation["terminal_marks"] == [".", "?", "!"]
    assert intonation["punctuation_preservation_status"] == "pass"
    assert intonation["question_and_exclamation_listening_status"] == "removed"
    onset = review["onset_regression"]
    assert onset["previous_first_active_frame_seconds"] == 0.0
    assert onset["previous_first_phoneme"]["phoneme"] == "ð"
    assert onset["previous_first_phoneme"]["start"] == 0.0
    assert onset["lead_in_seconds"] == 0.1
    assert onset["lead_in_frames"] == 2400
    assert onset["fixed_first_active_frame_seconds"] == 0.1
    assert onset["leading_silence_verified"] is True
    assert onset["model_audio_discarded_by_lead_in"] is False
    assert onset["technical_status"] == "pass"
    assert onset["lead_in_listening_status"] == "fail"
    assert onset["candidate_mode"] == "noncontinuous-trim"
    assert onset["candidate_first_active_frame_seconds"] == 0.03
    assert onset["candidate_first_phoneme_start_seconds"] == 0.08666666666666667
    assert onset["candidate_listening_status"] == "pass"
    assert onset["accepted_sample_path"] == "audio/onset-accepted-then.wav"
    assert onset["accepted_sample_sha256"] == "d1d41ec20029d0ebc740638f254ff7dab5ea47ab6fd0113623c1b7b4451ddb1c"
    assert sha256(EVIDENCE / onset["accepted_sample_path"]) == onset["accepted_sample_sha256"]
    assert onset["current_sample_path"] != onset["accepted_sample_path"]
    assert (EVIDENCE / onset["current_sample_path"]).is_file()
    gap = review["gap_review"]
    assert gap["configured_sentence_gap_seconds"] == 0.5
    assert gap["configured_clause_gap_seconds"] == 0.1
    assert gap["sentence_gap_frames"] == 12000
    assert gap["clause_gap_frames"] == 2400
    assert gap["trailing_join_gap"] is False
    assert gap["technical_status"] == "pass"
    assert gap["listening_status"] == "pass"
    assert gap["user_feedback"] == "https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568"
    assert review["latest_user_feedback"] == gap["user_feedback"]
    for relative in gap["previous_samples"] + gap["current_samples"]:
        assert (EVIDENCE / relative).is_file()
        assert gap["sample_sha256"][relative] == sha256(EVIDENCE / relative)
    raw_continuous = load("onset-continuous-timing.json")
    raw_trimmed = load("onset-noncontinuous-trimmed-timing.json")
    assert raw_continuous["first_timings"][0] == onset["previous_first_phoneme"]
    assert raw_continuous["first_active_frame_seconds"] == 0.0
    assert raw_trimmed["first_timings"][0]["start"] == onset[
        "noncontinuous_trimmed_reference"
    ]["first_phoneme_start_seconds"]
    assert len(load("onset-noncontinuous-untrimmed-timing.json")["first_timings"]) > 0
    duration_delta = (
        review["samples"]["fixed-onset"]["audio_seconds"]
        - review["samples"]["current-onset"]["audio_seconds"]
    )
    assert abs(duration_delta - 0.1) < 0.000001
    article = review["article_segmentation"]
    assert article["paragraphs"] == 31
    assert article["segments"] > article["paragraphs"]
    assert article["maximum_segment_characters"] <= 500
    assert article["all_segments_within_500_character_bound"] is True
    assert article["reported_phrase_intact"] is True
    assert len(review["rejected_memory_candidates"]) == 4
    for item in review["samples"].values():
        assert item["peak_rss_bytes"] == item["peak_rss_kib"] * 1024
        assert item["peak_rss_bytes"] <= 1_000_000_000
        assert item["existing_wav_validator"] == "pass"
        assert sha256(EVIDENCE / item["sample_path"]) == item["output_sha256"]


def test_real_article_and_markdown_used_verified_george_manifests():
    live = load("live-preparation-results.json")
    assert live["tts_voice_id"] == "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"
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
    article = live["results"][0]
    assert article["source_url"] == "https://moresystem02.substack.com/p/at-yc-startup-school-no-one-cares"
    assert article["title"] == "At YC Startup School, No One Cares About Anything"
    assert article["paragraphs"] == 31
    assert article["expected_text_present"] is True
    assert article["durable_audio_path"] == "audio/review-revised-article.mp3"
    assert sha256(EVIDENCE / article["durable_audio_path"]) == article["audio_sha256"]
    assert markdown["paragraphs"] == 4
    assert markdown["source_sha256"] == sha256(EVIDENCE / "live-sample.markdown")
    assert markdown["timing_version_matches_text"] is True
    assert markdown["preparation_continued_after_disconnect"] is True
    checks = live["deployment_checks"]
    assert checks["tts_listener_loopback_only"] is True
    assert checks["public_tts_exposure"] is False
    assert checks["real_loopback_synthesis_successful_requests"] == sum(
        item["paragraphs"] for item in live["results"]
    )
    assert checks["controlled_processes_stopped"] is True
    assert checks["credentials_or_password_hashes_in_logs"] is False
    initial = load("live-preparation-initial.json")
    assert initial["tts_voice_id"] == "kokoro-en-gb-george-beb0d184"
    assert initial["results"][0]["source_url"] == "https://example.com/"
    continuous = load("live-preparation-continuous.json")
    assert continuous["tts_voice_id"] == "kokoro-en-gb-george-continuous-500-beb0d184"
    assert "substack.com" in continuous["results"][0]["source_url"]
    continuous_audio = continuous["results"][0]["durable_audio_path"]
    assert continuous_audio == "audio/review-continuous-article.mp3"
    assert sha256(EVIDENCE / continuous_audio) == continuous["results"][0]["audio_sha256"]
    onset100 = load("live-preparation-onset100.json")
    assert onset100["tts_voice_id"] == "kokoro-en-gb-george-continuous-500-onset100-beb0d184"
    onset100_audio = onset100["results"][0]["durable_audio_path"]
    assert onset100_audio == "audio/review-onset100-article.mp3"
    assert sha256(EVIDENCE / onset100_audio) == onset100["results"][0]["audio_sha256"]
    noncontinuous = load("live-preparation-noncontinuous.json")
    assert noncontinuous["tts_voice_id"] == "kokoro-en-gb-george-sentence-500-trim-beb0d184"
    noncontinuous_audio = noncontinuous["results"][0]["durable_audio_path"]
    assert noncontinuous_audio == "audio/review-noncontinuous-article.mp3"
    assert sha256(EVIDENCE / noncontinuous_audio) == noncontinuous["results"][0]["audio_sha256"]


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
