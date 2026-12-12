"""Deterministic tests for the bounded local Kokoro command."""

from __future__ import annotations

from pathlib import Path
import wave

import numpy as np
import pytest

from comourat.models import ArticleResult

from conftest import ORIGIN, FakeArticle, sign_in
from vesna.audio import AudioAssembler
import vesna.kokoro_main as kokoro_module
from vesna.kokoro_main import MAX_INPUT_CHARS, MAX_SEGMENT_CHARS, _join_pause_seconds, main
from vesna.worker import Worker


class FakeTokenizer:
    def phonemize(self, text, _lang):
        return text

    def tokenize(self, phonemes, limit=None):
        return list(phonemes)


class ExpandingNumericTokenizer(FakeTokenizer):
    def __init__(self, factor=100, events=None):
        self.factor = factor
        self.events = events

    def phonemize(self, text, lang):
        assert lang == "en-gb"
        if self.events is not None:
            self.events.append(("phonemize", text))
        return text

    def tokenize(self, phonemes, limit=None):
        assert limit is None
        size = sum(
            self.factor if character.isdigit() or character == "+" else 1
            for character in phonemes
        )
        return list(range(size))


class FakeKokoro:
    def __init__(self, model: str, voices: str, *, sample, sample_rate: int = 24000, calls=None):
        self.model = model
        self.voices = voices
        self.sample = sample
        self.sample_rate = sample_rate
        self.tokenizer = FakeTokenizer()
        self.calls = calls if calls is not None else []

    def create(self, text: str, **kwargs):
        self.calls.append((text, kwargs))
        return self.sample.copy(), self.sample_rate


class SelectiveZeroTokenizer(FakeTokenizer):
    def __init__(self, zero_texts):
        self.zero_texts = set(zero_texts)

    def tokenize(self, phonemes, limit=None):
        if phonemes in self.zero_texts:
            return []
        return list(phonemes)


class ZeroRejectingKokoro(FakeKokoro):
    def create(self, text: str, **kwargs):
        if not self.tokenizer.tokenize(text, limit=None):
            raise ValueError("Nothing to synthesize: controlled zero-token segment")
        return super().create(text, **kwargs)


def arguments(input_path, output_path, tmp_path, *extra):
    return [
        "--model", str(tmp_path / "model.onnx"),
        "--voices", str(tmp_path / "voices.bin"),
        "--voice", "bm_george",
        "--input", str(input_path),
        "--output", str(output_path),
        *extra,
    ]


class ControlledKokoroTts:
    def __init__(self, root):
        self.root = root
        self.requests = []
        self.inference_calls = []

    def synthesize(self, text):
        index = len(self.requests)
        self.requests.append(text)
        input_path = self.root / f"controlled-input-{index}.txt"
        output_path = self.root / f"controlled-output-{index}.wav"
        input_path.write_text(text, encoding="utf-8")
        engine = ZeroRejectingKokoro(
            "model",
            "voices",
            sample=np.ones(2400, dtype=np.float32) * 0.1,
            calls=self.inference_calls,
        )
        engine.tokenizer = SelectiveZeroTokenizer({")", "\u200b"})
        main(arguments(input_path, output_path, self.root), engine_factory=lambda *_: engine)
        return output_path.read_bytes()


def test_selected_george_settings_and_pcm_wav(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("Vesna, ready? Yes—clearly!", encoding="utf-8")
    engine = FakeKokoro("unused", "unused", sample=np.array([0.0, 0.25, -0.25, 0.0], dtype=np.float32))

    def factory(model, voices):
        return FakeKokoro(model, voices, sample=engine.sample, calls=engine.calls)

    argv = arguments(input_path, output_path, tmp_path)
    main(argv, engine_factory=factory)

    assert [text for text, _ in engine.calls] == ["Vesna, ready?", "Yes—clearly!"]
    for text, settings in engine.calls:
        assert text not in argv
        assert settings == {
            "voice": "bm_george",
            "speed": 1.0,
            "lang": "en-gb",
            "trim": True,
            "sentence_pause": 0.0,
            "clause_pause": 0.1,
            "continuous": False,
        }
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getframerate() == 24000
        assert wav.getsampwidth() == 2
        assert wav.getnframes() == 8 + 12000
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
        model_audio = np.array([0, 8192, -8192, 0], dtype="<i2")
        expected = np.concatenate(
            [model_audio, np.zeros(12000, dtype="<i2"), model_audio]
        )
        np.testing.assert_array_equal(samples, expected)


@pytest.mark.parametrize("text", [")", "\u200b"])
def test_zero_token_paragraph_returns_fixed_silence_without_inference(tmp_path, text):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text(text, encoding="utf-8")
    engine = ZeroRejectingKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))
    engine.tokenizer = SelectiveZeroTokenizer({text})

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert engine.calls == []
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getframerate() == 24000
        assert wav.getsampwidth() == 2
        assert wav.getnframes() == 2400
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
        assert np.all(samples == 0)


def test_zero_token_segment_is_omitted_without_a_join_gap(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("First sentence. ). Last sentence.", encoding="utf-8")
    engine = ZeroRejectingKokoro("model", "voices", sample=np.ones(4, dtype=np.float32) * 0.1)
    engine.tokenizer = SelectiveZeroTokenizer({")."})

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert [text for text, _ in engine.calls] == ["First sentence.", "Last sentence."]
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnframes() == 8 + 12000
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
        assert np.all(samples[4:12004] == 0)


def test_unicode_ellipsis_creates_a_sentence_join(tmp_path):
    cases = [
        ("Wait… Next.", "Wait…"),
        ('Wait…" Next.', 'Wait…"'),
        ("Wait…” Next.", "Wait…”"),
    ]
    for index, (text, first_segment) in enumerate(cases):
        input_path = tmp_path / f"input-{index}.txt"
        output_path = tmp_path / f"output-{index}.wav"
        input_path.write_text(text, encoding="utf-8")
        engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

        main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

        assert [text for text, _ in engine.calls] == [first_segment, "Next."]
        with wave.open(str(output_path), "rb") as wav:
            assert wav.getnframes() == 4 + 12000
            samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
            assert np.all(samples[2:12002] == 0)


def test_join_pause_distinguishes_sentences_and_clauses():
    assert _join_pause_seconds("Ready?", 0.5, 0.1) == 0.5
    assert _join_pause_seconds("She asked, \"Ready?\"", 0.5, 0.1) == 0.5
    assert _join_pause_seconds("At last,", 0.5, 0.1) == 0.1


@pytest.mark.parametrize(
    "relative",
    [
        "evidence/british-tts-voice/voice-sample-text.txt",
        "evidence/british-tts-voice/punctuation-sample-text.txt",
    ],
)
def test_matched_listening_texts_keep_bounded_ordered_chunks(tmp_path, relative):
    root = Path(__file__).parents[2]
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    source = (root / relative).read_text(encoding="utf-8")
    input_path.write_text(source, encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert all(len(chunk) <= MAX_SEGMENT_CHARS for chunk, _ in engine.calls)
    normalized_source = " ".join(source.split())
    normalized_spoken = " ".join(" ".join(chunk for chunk, _ in engine.calls).split())
    assert normalized_spoken == normalized_source


def test_long_input_uses_bounded_chunks_without_losing_words(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    text = " ".join(f"Sentence {index} has a clear pause." for index in range(100))
    input_path.write_text(text, encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(8, dtype=np.float32) * 0.1)

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert len(engine.calls) > 1
    assert all(len(chunk) <= MAX_SEGMENT_CHARS for chunk, _ in engine.calls)
    normalized_source = " ".join(text.split())
    normalized_spoken = " ".join(" ".join(chunk for chunk, _ in engine.calls).split())
    assert normalized_spoken == normalized_source
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnframes() == 8 * len(engine.calls) + 12000 * (len(engine.calls) - 1)


def test_unbroken_segment_at_limit_is_accepted(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("x" * MAX_SEGMENT_CHARS, encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert len(engine.calls) == 1
    assert len(engine.calls[0][0]) == MAX_SEGMENT_CHARS


def test_later_token_overflow_is_fully_planned_before_output_and_inference(
    tmp_path, monkeypatch
):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("First okay. 123456.", encoding="utf-8")
    events = []

    class RecordingKokoro(FakeKokoro):
        def create(self, text, **kwargs):
            events.append(("create", text))
            return super().create(text, **kwargs)

    engine = RecordingKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))
    engine.tokenizer = ExpandingNumericTokenizer(events=events)
    real_sound_file = kokoro_module.sf.SoundFile

    def recording_sound_file(path, *args, **kwargs):
        events.append(("output", str(path)))
        return real_sound_file(path, *args, **kwargs)

    monkeypatch.setattr(kokoro_module.sf, "SoundFile", recording_sound_file)
    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert [text for text, _ in engine.calls] == ["First okay.", "123", "456."]
    first_inference = next(index for index, (kind, _) in enumerate(events) if kind == "create")
    first_output = next(index for index, (kind, _) in enumerate(events) if kind == "output")
    assert events[first_output][1] == str(output_path)
    assert all(kind == "phonemize" for kind, _ in events[:first_output])
    assert first_output < first_inference
    assert output_path.is_file()


@pytest.mark.parametrize(
    "text,expected,gap_frames",
    [
        ("123, 123 456", ["123,", "123", "456"], [2400, 0]),
        ("123 123", ["123", "123"], [0]),
        ("123456", ["123", "456"], [0]),
        ("12é3456", ["12é", "3456"], [0]),
        ("12+3456", ["12+", "3456"], [0]),
    ],
    ids=[
        "clause-before-space",
        "space",
        "code-point",
        "unicode-code-point",
        "symbol-code-point",
    ],
)
def test_token_overflow_uses_bounded_ordered_splits_and_joins(
    tmp_path, text, expected, gap_frames
):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text(text, encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))
    engine.tokenizer = ExpandingNumericTokenizer()

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert [text for text, _ in engine.calls] == expected
    assert all(
        len(engine.tokenizer.tokenize(segment, limit=None)) <= 510
        for segment, _ in engine.calls
    )
    assert "".join("".join(expected).split()) == "".join(text.split())
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnframes() == 2 * len(expected) + sum(gap_frames)
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    offset = 0
    for index, gap in enumerate(gap_frames):
        offset += 2
        if gap:
            assert np.all(samples[offset:offset + gap] == 0)
        offset += gap
    offset += 2
    assert offset == len(samples)


def test_token_only_split_adds_no_gap_before_the_next_sentence(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("123456. Next.", encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))
    engine.tokenizer = ExpandingNumericTokenizer()

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert [text for text, _ in engine.calls] == ["123", "456.", "Next."]
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnframes() == 6 + 12000
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    assert np.all(samples[4:12004] == 0)
    assert np.all(samples[12004:] != 0)


def test_later_single_code_point_over_token_limit_prevents_all_inference(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("First okay. 1", encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

    class ImpossibleTokenizer(FakeTokenizer):
        def tokenize(self, phonemes, limit=None):
            if phonemes == "1":
                return list(range(511))
            return list(phonemes)

    engine.tokenizer = ImpossibleTokenizer()
    with pytest.raises(SystemExit) as failure:
        main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)
    assert failure.value.code == 1
    assert engine.calls == []
    assert not output_path.exists()


def test_exactly_510_tokens_is_accepted_as_one_native_batch(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("Exact token boundary.", encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

    class BoundaryTokenizer(FakeTokenizer):
        def tokenize(self, phonemes, limit=None):
            assert limit is None
            return list(range(510))

    engine.tokenizer = BoundaryTokenizer()
    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)
    assert len(engine.calls) == 1
    assert output_path.is_file()


def test_unbroken_segment_over_limit_fails_before_model_load(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("x" * (MAX_SEGMENT_CHARS + 1), encoding="utf-8")
    called = False

    def factory(*_):
        nonlocal called
        called = True
        raise AssertionError("model must not load")

    with pytest.raises(SystemExit) as failure:
        main(arguments(input_path, output_path, tmp_path), engine_factory=factory)
    assert failure.value.code == 1
    assert called is False
    assert not output_path.exists()


def test_reported_mid_sentence_pause_boundary_is_not_split(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    text = (
        "I wish I had an uncommon opinion. Most of the folks I talked to were similarly "
        "disillusioned or irritated by the event. Many of them expressed similar frustrations, "
        "that everyone was just a poser and that they all wanted the clout of being a founder "
        "but didn’t want to actually do something in the world. The most cynical among them "
        "said that the best part about the event was the free AI credits they got for attending."
    )
    input_path.write_text(text, encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert any("didn’t want to actually do something in the world" in chunk for chunk, _ in engine.calls)
    assert all(not chunk.endswith("something") for chunk, _ in engine.calls)
    assert all(settings["continuous"] is False for _, settings in engine.calls)


def test_oversized_sentence_uses_clause_punctuation_not_spaces(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    text = ", ".join(
        f"clause {index} contains enough ordinary words to show the intended boundary"
        for index in range(12)
    )
    assert len(text) > MAX_SEGMENT_CHARS
    input_path.write_text(text, encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=np.ones(2, dtype=np.float32))

    main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)

    assert len(engine.calls) > 1
    assert all(len(chunk) <= MAX_SEGMENT_CHARS for chunk, _ in engine.calls)
    assert all(chunk.endswith(",") for chunk, _ in engine.calls[:-1])
    normalized_source = " ".join(text.split())
    normalized_spoken = " ".join(" ".join(chunk for chunk, _ in engine.calls).split())
    assert normalized_spoken == normalized_source
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getnframes() == 2 * len(engine.calls) + 2400 * (len(engine.calls) - 1)
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    offset = 0
    for index in range(len(engine.calls)):
        offset += 2
        if index + 1 < len(engine.calls):
            assert np.all(samples[offset:offset + 2400] == 0)
            offset += 2400
    assert offset == len(samples)


@pytest.mark.parametrize("text", ["", " \n\t", "x" * (MAX_INPUT_CHARS + 1)])
def test_empty_or_over_limit_input_fails_before_model_load(tmp_path, text):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text(text, encoding="utf-8")
    called = False

    def factory(*_):
        nonlocal called
        called = True
        raise AssertionError("model must not load")

    with pytest.raises(SystemExit) as failure:
        main(arguments(input_path, output_path, tmp_path), engine_factory=factory)
    assert failure.value.code == 1
    assert called is False
    assert not output_path.exists()


@pytest.mark.parametrize(
    "extra",
    [
        ("--speed", "0.4"),
        ("--speed", "2.1"),
        ("--sentence-pause", "-0.1"),
        ("--sentence-pause", "10.1"),
        ("--clause-pause", "-0.1"),
        ("--clause-pause", "10.1"),
        ("--max-input-chars", "0"),
        ("--max-input-chars", str(MAX_INPUT_CHARS + 1)),
    ],
)
def test_invalid_engine_settings_fail(tmp_path, extra):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("Controlled text.", encoding="utf-8")

    with pytest.raises(SystemExit) as failure:
        main(arguments(input_path, output_path, tmp_path, *extra), engine_factory=lambda *_: None)
    assert failure.value.code == 1
    assert not output_path.exists()


@pytest.mark.parametrize(
    "sample,sample_rate",
    [
        (np.array([], dtype=np.float32), 24000),
        (np.array([0.0, np.nan], dtype=np.float32), 24000),
        (np.array([0.0, np.inf], dtype=np.float32), 24000),
        (np.zeros((2, 1), dtype=np.float32), 24000),
        (np.zeros(2, dtype=np.float32), 22050),
    ],
)
def test_invalid_engine_audio_fails(tmp_path, sample, sample_rate):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("Controlled text.", encoding="utf-8")
    engine = FakeKokoro("model", "voices", sample=sample, sample_rate=sample_rate)

    with pytest.raises(SystemExit) as failure:
        main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: engine)
    assert failure.value.code == 1


def test_engine_exception_is_a_nonzero_command_failure(tmp_path):
    input_path = tmp_path / "input.txt"
    output_path = tmp_path / "output.wav"
    input_path.write_text("Controlled text.", encoding="utf-8")

    class BrokenEngine:
        tokenizer = FakeTokenizer()

        def create(self, *_args, **_kwargs):
            raise RuntimeError("injected engine failure")

    with pytest.raises(SystemExit) as failure:
        main(arguments(input_path, output_path, tmp_path), engine_factory=lambda *_: BrokenEngine())
    assert failure.value.code == 1


def test_zero_token_article_paragraphs_complete_with_aligned_audio(
    client, database, store, settings, tmp_path
):
    sign_in(client)
    source_url = "https://example.test/zero-token-article"
    response = client.post(
        "/api/items/article",
        json={"url": source_url},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 202
    item_id = response.json()["id"]
    expected_texts = [
        "First playable paragraph.",
        ")",
        "\u200b",
        "Last playable paragraph.",
    ]
    adapter = FakeArticle(
        [
            ArticleResult(
                title="Zero-token article",
                source_url=source_url,
                text="\n".join(expected_texts),
            )
        ]
    )
    tts = ControlledKokoroTts(tmp_path)

    Worker(settings, database, store, article_adapter=adapter, tts_client=tts).run_once()

    detail = client.get(f"/api/items/{item_id}").json()
    expected_paragraphs = [
        {"id": f"p{index}", "text": text} for index, text in enumerate(expected_texts)
    ]
    assert detail["item"]["state"] == "ready"
    assert detail["item"]["paragraph_count"] == len(expected_paragraphs)
    assert detail["paragraphs"] == expected_paragraphs
    assert tts.requests == expected_texts
    assert [text for text, _ in tts.inference_calls] == [
        "First playable paragraph.",
        "Last playable paragraph.",
    ]
    version = detail["item"]["version"]
    text = client.get(f"/api/items/{item_id}/versions/{version}/text").json()
    timings = client.get(f"/api/items/{item_id}/versions/{version}/timings").json()["timings"]
    assert text["paragraphs"] == expected_paragraphs
    assert [position["id"] for position in timings] == [
        paragraph["id"] for paragraph in expected_paragraphs
    ]
    previous_end = 0.0
    for position in timings:
        assert position["start"] == pytest.approx(previous_end, abs=0.000001)
        assert position["end"] > position["start"]
        previous_end = position["end"]
    duration, codec = AudioAssembler(store).probe(store.path(f"versions/{version}/audio.mp3"))
    assert codec == "mp3"
    assert previous_end == pytest.approx(duration, abs=0.001)
    assert client.get(f"/api/items/{item_id}/versions/{version}/audio").status_code == 200
