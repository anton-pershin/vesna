"""Bounded CPU-only Kokoro synthesis through Vesna's file command contract."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import re
from typing import Any, Callable, Sequence

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MAX_INPUT_CHARS = 4000
MAX_CHUNK_CHARS = 150
SAMPLE_RATE = 24000
BOUNDARY = re.compile(r"(?:[.!?][\"']?|[,;:—])\s+|\n+|\s+")


def _chunks(text: str) -> list[str]:
    """Split at late punctuation or whitespace, with a hard memory bound."""
    result = []
    position = 0
    while position < len(text):
        if len(text) - position <= MAX_CHUNK_CHARS:
            end = len(text)
        else:
            limit = position + MAX_CHUNK_CHARS
            ends = [
                match.end()
                for match in BOUNDARY.finditer(text, position, limit)
                if match.end() > position
            ]
            end = ends[-1] if ends else limit
        chunk = text[position:end].strip()
        if chunk:
            result.append(chunk)
        position = end
    return result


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
    """Load one model and stream bounded chunks into one PCM WAV file."""
    text = input_path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("input text must not be empty")
    if len(text) > max_input_chars:
        raise ValueError(f"input text exceeds the {max_input_chars}-character limit")

    factory = engine_factory if engine_factory is not None else Kokoro
    engine = factory(str(model_path), str(voices_path))
    total_frames = 0
    with sf.SoundFile(
        str(output_path),
        mode="w",
        samplerate=SAMPLE_RATE,
        channels=1,
        subtype="PCM_16",
        format="WAV",
    ) as output:
        for chunk in _chunks(text):
            samples, sample_rate = engine.create(
                chunk,
                voice=voice,
                speed=speed,
                lang="en-gb",
                trim=True,
                sentence_pause=sentence_pause,
                clause_pause=clause_pause,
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
    parser.add_argument("--sentence-pause", type=float, default=0.25)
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
