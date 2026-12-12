"""Audit the actual vesna-kokoro console output with an instrumented engine."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

from kokoro_onnx import Kokoro
import numpy as np
import soundfile as sf

import vesna.kokoro_main as kokoro_command
from vesna.kokoro_main import (
    MAX_NATIVE_BATCH_TOKENS,
    SAMPLE_RATE,
    _join_pause_seconds,
    _segments,
    _token_count,
    _token_safe_segments,
)

VOICE_ID = "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"


class RecordingKokoro:
    def __init__(self, model: str, voices: str):
        self.engine = Kokoro(model, voices)
        self.tokenizer = self.engine.tokenizer
        self.calls = []
        self.samples = []

    def create(self, text: str, **kwargs):
        samples, sample_rate = self.engine.create(text, **kwargs)
        self.calls.append((text, kwargs))
        self.samples.append(np.asarray(samples).copy())
        return samples, sample_rate


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if len(sys.argv) not in {4, 5}:
        raise SystemExit(
            "usage: direct_command_check.py MODEL_DIR RUNTIME_DIR OUTPUT_JSON "
            "[IMPLEMENTATION_COMMIT]"
        )
    root = Path(__file__).parents[2].resolve()
    model_dir = Path(sys.argv[1]).resolve()
    runtime = Path(sys.argv[2]).resolve()
    output_path = Path(sys.argv[3]).resolve()
    implementation_commit = (
        sys.argv[4]
        if len(sys.argv) == 5
        else subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip()
    )
    console = Path(sys.executable).with_name("vesna-kokoro")
    assert console.is_file()
    runtime.mkdir(parents=True, exist_ok=True)
    evidence = Path(__file__).parent
    results = {}
    for name in ("notation-clauses", "notation-spaced", "notation-unbroken"):
        input_path = evidence / f"{name}.txt"
        output = runtime / f"{name}.wav"
        text = input_path.read_text(encoding="utf-8")
        recorder = None

        def factory(model, voices):
            nonlocal recorder
            recorder = RecordingKokoro(model, voices)
            return recorder

        argv = [
            str(console),
            "--model", str(model_dir / "kokoro-v1.0.onnx"),
            "--voices", str(model_dir / "voices-v1.0.bin"),
            "--voice", "bm_george",
            "--input", str(input_path),
            "--output", str(output),
            "--speed", "1.0",
            "--sentence-pause", "0.5",
            "--clause-pause", "0.1",
            "--max-input-chars", "4000",
        ]
        # Execute the actual console script. Only the engine constructor is
        # replaced so the exact command output can be audited in this process.
        with patch.object(sys, "argv", argv), patch.object(
            kokoro_command, "Kokoro", factory
        ):
            try:
                runpy.run_path(str(console), run_name="__main__")
            except SystemExit as exit_status:
                assert exit_status.code in {None, 0}
        assert recorder is not None
        initial = _segments(text)
        original_tokens = [_token_count(recorder, segment) for segment in initial]
        assert max(original_tokens) > MAX_NATIVE_BATCH_TOKENS
        planned = []
        for segment in initial:
            planned.extend(
                _token_safe_segments(
                    recorder,
                    segment,
                    _join_pause_seconds(segment, 0.5, 0.1),
                    0.1,
                )
            )
        assert [call[0] for call in recorder.calls] == [segment.text for segment in planned]
        for _, settings in recorder.calls:
            assert settings == {
                "voice": "bm_george",
                "speed": 1.0,
                "lang": "en-gb",
                "trim": True,
                "sentence_pause": 0.0,
                "clause_pause": 0.1,
                "continuous": False,
            }
        final_tokens = [_token_count(recorder, segment.text) for segment in planned]
        assert max(final_tokens) <= MAX_NATIVE_BATCH_TOKENS
        normalized_text_equal = "".join(
            "".join(segment.text for segment in planned).split()
        ) == "".join(text.split())
        assert normalized_text_equal

        pcm, sample_rate = sf.read(output, dtype="int16", always_2d=False)
        assert sample_rate == SAMPLE_RATE and pcm.ndim == 1
        offset = 0
        checked_gaps = []
        for index, (segment, samples) in enumerate(zip(planned, recorder.samples, strict=True)):
            offset += len(samples)
            if index + 1 < len(planned):
                gap_frames = int(segment.join_pause * SAMPLE_RATE)
                assert np.all(pcm[offset:offset + gap_frames] == 0)
                checked_gaps.append(gap_frames)
                offset += gap_frames
        assert offset == len(pcm)

        results[name] = {
            "status": "pass",
            "input_path": input_path.name,
            "input_sha256": sha256(input_path),
            "input_characters": len(text),
            "original_segments": len(initial),
            "original_tokens": original_tokens,
            "final_segments": len(planned),
            "final_segment_tokens": final_tokens,
            "final_segment_characters": [len(segment.text) for segment in planned],
            "join_frames": checked_gaps,
            "join_pcm_exact": True,
            "no_trailing_join_gap": True,
            "output_sha256": sha256(output),
            "output_frames": len(pcm),
            "direct_console_script": "vesna-kokoro",
            "normalized_text_equal": True,
            "non_whitespace_text_equal": True,
            "engine_settings_exact": True,
            "all_segments_one_native_batch": True,
        }
    result = {
        "status": "pass",
        "implementation_commit": implementation_commit,
        "command_execution": "actual vesna-kokoro console script through runpy; only Kokoro constructor instrumented",
        "voice_identity": VOICE_ID,
        "token_limit": MAX_NATIVE_BATCH_TOKENS,
        "fixtures": results,
    }
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
