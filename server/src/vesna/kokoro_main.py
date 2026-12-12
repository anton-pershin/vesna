"""Bounded CPU-only Kokoro synthesis through Vesna's file command contract."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import Any, Callable, Sequence

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MAX_INPUT_CHARS = 4000
MAX_SEGMENT_CHARS = 500
MAX_NATIVE_BATCH_TOKENS = 510
SAMPLE_RATE = 24000
NON_SPEECH_FRAMES = SAMPLE_RATE // 10
SENTENCE_END = re.compile(r"[.!?…]+[\"'”’]?\s+")
SENTENCE_MARKS = frozenset(".!?…")
CLAUSE_END = re.compile(r"[,;:—]\s*")
WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class _PlannedSegment:
    text: str
    join_pause: float


def _segments(text: str) -> list[str]:
    """Keep sentences intact and synthesize each segment independently."""
    sentences = []
    start = 0
    for match in SENTENCE_END.finditer(text):
        sentences.append(text[start:match.end()].strip())
        start = match.end()
    if text[start:].strip():
        sentences.append(text[start:].strip())

    result = []
    for sentence in sentences:
        if len(sentence) <= MAX_SEGMENT_CHARS:
            result.append(sentence)
            continue

        # Split only at clause punctuation when one sentence exceeds the bound.
        # Do not pack separate sentences: larger context increased peak memory.
        remaining = sentence
        while len(remaining) > MAX_SEGMENT_CHARS:
            ends = [
                match.end()
                for match in CLAUSE_END.finditer(remaining, 0, MAX_SEGMENT_CHARS)
                if remaining[:match.end()].strip()
            ]
            if not ends:
                raise ValueError(
                    "a sentence exceeds 500 characters without a clause boundary"
                )
            end = ends[-1]
            result.append(remaining[:end].strip())
            remaining = remaining[end:].strip()
        if remaining:
            result.append(remaining)
    return result


def _join_pause_seconds(segment: str, sentence_pause: float, clause_pause: float) -> float:
    terminal = segment.rstrip(" \t\r\n\"'”’")[-1:]
    return sentence_pause if terminal in SENTENCE_MARKS else clause_pause


def _token_count(engine: Any, text: str) -> int:
    phonemes = engine.tokenizer.phonemize(text, "en-gb")
    return len(engine.tokenizer.tokenize(phonemes, limit=None))


def _nearest_candidate(
    candidates: list[tuple[int, str, str]], midpoint: int
) -> tuple[int, str, str]:
    return min(candidates, key=lambda candidate: abs(candidate[0] - midpoint))


def _split_for_token_limit(
    text: str, clause_pause: float
) -> tuple[str, str, float]:
    """Split only when needed, preferring punctuation over spaces and characters."""
    midpoint = len(text) // 2
    clauses = []
    for match in CLAUSE_END.finditer(text):
        left = text[:match.end()].strip()
        right = text[match.end():].strip()
        if left and right:
            clauses.append((match.end(), left, right))
    if clauses:
        _, left, right = _nearest_candidate(clauses, midpoint)
        return left, right, clause_pause

    spaces = []
    for match in WHITESPACE.finditer(text):
        left = text[:match.start()].strip()
        right = text[match.end():].strip()
        if left and right:
            spaces.append(((match.start() + match.end()) // 2, left, right))
    if spaces:
        _, left, right = _nearest_candidate(spaces, midpoint)
        return left, right, 0.0

    if len(text) < 2:
        raise ValueError("a single character exceeds the 510-token single-batch limit")
    return text[:midpoint], text[midpoint:], 0.0


def _token_safe_segments(
    engine: Any,
    text: str,
    terminal_pause: float,
    clause_pause: float,
) -> list[_PlannedSegment]:
    token_count = _token_count(engine, text)
    if token_count == 0:
        return []
    if token_count <= MAX_NATIVE_BATCH_TOKENS:
        return [_PlannedSegment(text, terminal_pause)]
    left, right, split_pause = _split_for_token_limit(text, clause_pause)
    return _token_safe_segments(
        engine, left, split_pause, clause_pause
    ) + _token_safe_segments(engine, right, terminal_pause, clause_pause)


def _validate_settings(
    speed: float,
    sentence_pause: float,
    clause_pause: float,
    max_input_chars: int,
) -> None:
    if not math.isfinite(speed) or not 0.5 <= speed <= 2.0:
        raise ValueError("speed must be between 0.5 and 2.0")
    if not math.isfinite(sentence_pause) or not 0.0 <= sentence_pause <= 10.0:
        raise ValueError("sentence pause must be between 0 and 10 seconds")
    if not math.isfinite(clause_pause) or not 0.0 <= clause_pause <= 10.0:
        raise ValueError("clause pause must be between 0 and 10 seconds")
    if not 1 <= max_input_chars <= MAX_INPUT_CHARS:
        raise ValueError(f"maximum input characters must be between 1 and {MAX_INPUT_CHARS}")


def synthesize(
    *,
    input_path: Path,
    output_path: Path,
    model_path: Path,
    voices_path: Path,
    voice: str,
    speed: float,
    sentence_pause: float,
    clause_pause: float,
    max_input_chars: int,
    engine_factory: Callable[[str, str], Any] | None = None,
) -> None:
    """Load one model and stream speakable segments or fixed silence into one WAV."""
    text = input_path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("input text must not be empty")
    if len(text) > max_input_chars:
        raise ValueError(f"input text exceeds the {max_input_chars}-character limit")
    initial_segments = _segments(text)

    factory = engine_factory if engine_factory is not None else Kokoro
    engine = factory(str(model_path), str(voices_path))
    segments = []
    for segment in initial_segments:
        terminal_pause = _join_pause_seconds(segment, sentence_pause, clause_pause)
        segments.extend(
            _token_safe_segments(engine, segment, terminal_pause, clause_pause)
        )
    total_frames = 0
    with sf.SoundFile(
        str(output_path),
        mode="w",
        samplerate=SAMPLE_RATE,
        channels=1,
        subtype="PCM_16",
        format="WAV",
    ) as output:
        if not segments:
            output.write(np.zeros(NON_SPEECH_FRAMES, dtype=np.float32))
            total_frames = NON_SPEECH_FRAMES
        for index, segment in enumerate(segments):
            samples, sample_rate = engine.create(
                segment.text,
                voice=voice,
                speed=speed,
                lang="en-gb",
                trim=True,
                sentence_pause=0.0,
                clause_pause=clause_pause,
                continuous=False,
            )
            samples = np.asarray(samples)
            if (
                sample_rate != SAMPLE_RATE
                or samples.ndim != 1
                or samples.size == 0
                or not np.isfinite(samples).all()
            ):
                raise RuntimeError("Kokoro returned invalid audio")
            output.write(samples)
            total_frames += len(samples)
            if index + 1 < len(segments):
                gap_frames = int(segment.join_pause * SAMPLE_RATE)
                output.write(np.zeros(gap_frames, dtype=samples.dtype))
                total_frames += gap_frames
    if total_frames == 0:
        raise RuntimeError("Kokoro returned no audio")


def main(
    argv: Sequence[str] | None = None,
    *,
    engine_factory: Callable[[str, str], Any] | None = None,
) -> None:
    parser = argparse.ArgumentParser(description="Generate bounded British Kokoro WAV audio")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--voices", type=Path, required=True)
    parser.add_argument("--voice", required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--sentence-pause", type=float, default=0.5)
    parser.add_argument("--clause-pause", type=float, default=0.1)
    parser.add_argument("--max-input-chars", type=int, default=MAX_INPUT_CHARS)
    arguments = parser.parse_args(argv)
    try:
        _validate_settings(
            arguments.speed,
            arguments.sentence_pause,
            arguments.clause_pause,
            arguments.max_input_chars,
        )
        synthesize(
            input_path=arguments.input,
            output_path=arguments.output,
            model_path=arguments.model,
            voices_path=arguments.voices,
            voice=arguments.voice,
            speed=arguments.speed,
            sentence_pause=arguments.sentence_pause,
            clause_pause=arguments.clause_pause,
            max_input_chars=arguments.max_input_chars,
            engine_factory=engine_factory,
        )
    except Exception as error:
        parser.exit(
            1,
            f"vesna-kokoro: speech generation failed ({type(error).__name__})\n",
        )


if __name__ == "__main__":
    main()
