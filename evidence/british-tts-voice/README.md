# British TTS voice evaluation

## Selected configuration

**Full-precision Kokoro v1.0 `bm_george`**, with voice identity `kokoro-en-gb-george-beb0d184`, replaces Piper Joe for new preparations in the documented deployment.

The [user listening decision](https://github.com/anton-pershin/vesna/issues/15#issuecomment-7279938249) is:

> I prefer George. It is much better than Joe. It respects punctuation to a certain extent and has acceptable voice dynamics. We can use it.

This is qualified acceptance. It does not claim perfect punctuation handling. Existing prepared versions keep their previous audio and voice identity and are not regenerated.

Selected settings:

- `kokoro-onnx==0.6.1`, `onnxruntime==1.31.1`, `numpy==2.5.5`, `soundfile==0.13.1`.
- Python 3.12.13, Linux x86_64, Intel Core i7-8550U, sequential CPU-only inference.
- Model SHA-256 `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`.
- Voice table SHA-256 `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`.
- `lang="en-gb"`, speed 1.0, trimming enabled, sentence pause 0.25 seconds, clause pause 0.10 seconds.
- Default Kokoro CPU session. Bounded 150-character chunks, preferring punctuation and whitespace, streamed into one mono 24,000 Hz PCM-16 WAV.
- Maximum input 4,000 characters; engine and worker TTS deadlines 600 seconds; worker lease 900 seconds; WAV limit 25,000,000 bytes.

The engine and model terms are separate. `kokoro-LICENSE` retains Apache-2.0. `kokoro-README.md` and `kokoro-VOICES.md` retain upstream model and voice information. Piper model cards remain with the historical candidate samples.

## Candidate listening comparison

Each candidate synthesized the same two text sets three times sequentially. Startup and model loading are included. The third run is the durable sample. `voice-evaluation.json` contains every run, format, hash, duration, ratio, exact model identity, and settings.

- `voice-sample-text.txt` is the unchanged M3 source (369 characters). It contains only full stops.
- `punctuation-sample-text.txt` adds commas, colon, question, exclamation, quotation marks, semicolon, and em dash (368 characters).
- `audio/` contains Joe, Cori, Emma, and George samples for both sets. Joe is an American baseline, not a replacement candidate.

| Candidate | Role | Core median generation time ÷ audio duration | Punctuation median ratio | Maximum peak RSS | Peak bytes | Decimal 1 GB |
|---|---|---:|---:|---:|---:|---|
| Joe | Baseline | 0.2684 | 0.2424 | 255,408 KiB | 261,537,792 | Pass on samples |
| Cori | British Piper fallback | 0.8694 | 0.8497 | 318,772 KiB | 326,422,528 | Pass on samples |
| Emma | British Kokoro | 0.9974 | 1.0026 | 931,404 KiB | 953,717,696 | Pass on samples |
| George | Selected British Kokoro | 0.9463 | 0.9438 | 921,896 KiB | 944,021,504 | Pass on samples |

The ratios compare only configurations within this run. They do not establish a subjective quality winner. The listening decision supplies that judgement.

## Final command-adapter samples

The candidate samples above used the original unchunked evaluation command. The final Vesna command uses bounded 150-character streaming chunks. Regenerated George samples through that exact locked entry point are stored separately:

| Text | Durable sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-command.wav` | 13.83 | 24.905333 | 0.5553 | 699,498,496 bytes | `816b0f4d5585271f99a7fa2596e6a46231598709abbf1592e2e222134fb149e6` |
| Punctuation | `audio/george-punctuation-command.wav` | 17.95 | 24.928667 | 0.7201 | 704,073,728 bytes | `314ff88431b7874b6a6a2207b2e41fcbbdb81ac6f23b86df0e9f30ebf7971c0e` |

Both direct samples passed the existing Vesna WAV validator. `command-adapter-evaluation.json` contains formats and complete measurements. These samples document the final chunking path; they do not change the user's recorded selection into a claim of new subjective superiority.

The same two matched texts also passed through the real generic `CommandSpeechEngine`, including its 600-second deadline, 25,000,000-byte output bound, and existing WAV validator:

| Text | Generic-adapter sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-generic.wav` | 14.10 | 24.905333 | 0.5661 | 694,308,864 bytes | `3e72d0c0c29d58c1b2a194392218a8b1294158ba8843d6973a8c479e92026d5e` |
| Punctuation | `audio/george-punctuation-generic.wav` | 16.76 | 24.928667 | 0.6723 | 704,106,496 bytes | `8a5d84707597d0fbd98b4ea49a8aec192ab43c82bc6429e7ab0bf3b42179d6ab` |

Thus both matched texts have direct-entry-point and generic-command-adapter evidence. The later real article and Markdown run supplies additional generic-adapter and assembly coverage on different texts.

## Boundary experiments

The controlled 3,999-character `boundary-text.txt` has SHA-256 `9f774fb05a923772cd49141c9f2775cbd4b9674ba31aad11c22b700c1092e69a`. All runs used full-precision George, sequential execution, and the same machine. `boundary-evaluation.json` retains every attempt.

| Context | Wall seconds | WAV bytes | Peak RSS | Peak bytes | Decision |
|---|---:|---:|---:|---:|---|
| Unchunked, default session | 180.40 | 11,726,922 | 1,432,284 KiB | 1,466,658,816 | Fail: memory |
| 400-character chunks, default session | 132.79 | 11,606,022 | 979,768 KiB | 1,003,282,432 | Fail: memory |
| 400-character chunks, custom session | 192.91 | 11,606,022 | 1,330,604 KiB | 1,362,538,496 | Fail: memory and slower |
| 250-character chunks, default session | 165.78 | 12,519,690 | 981,420 KiB | 1,004,974,080 | Fail: memory |
| 150-character chunks, default session | 169.91 | 12,806,664 | 872,604 KiB | 893,546,496 | Pass |
| **Final locked `vesna-kokoro`, 150-character chunks** | **156.52** | **12,805,640** | **872,852 KiB** | **893,800,448** | **Pass** |

The final ratio is 0.5867. Its output SHA-256 is `f5b2eb89ecf995c61bb8b9141a13c8c2497a0b1d05ce8444adc8c65a08241d6e`. The margin to decimal 1 GB is 106,199,552 bytes. The final run passes the 600-second and 25,000,000-byte limits. This is evidence for the recorded boundary text, not a guarantee for arbitrary text or concurrent TTS.

## Real local preparation

`live-preparation-results.json` records a controlled Quick Tunnel HTTPS run using the selected installed model, the real loopback adapter, and one worker:

- Public `https://example.com/` article: one paragraph, 90,093-byte MP3, expected text present.
- Controlled `live-sample.markdown`: four paragraphs including Vesna vocabulary and the punctuation set, original source SHA-256 preserved, 249,453-byte MP3.
- Both manifests were read through the authenticated API and contained `kokoro-en-gb-george-beb0d184`.
- Both complete MP3 artifacts decoded with FFmpeg without errors.
- Paragraph/timing identifiers and versions matched; full and partial audio requests passed `200`/`206`/`416` checks.
- Unauthenticated artifact access returned `401`; sign-out invalidated the session; preparation continued after the submitting client closed.
- API and TTS listened only on loopback. The Quick Tunnel exposed only the API, not TTS. Five synthesis requests returned `200` through loopback.
- The controlled services and tunnel stopped. No password, password hash, cookie, item ID, or private TTS address was added to this evidence.

The temporary public application origin is recorded in the JSON and is not a stable deployment URL. No target-phone or Chromium run was repeated for this engine-only change; those unperformed checks are not claimed as new device evidence. Existing deterministic playback and assembly regressions passed.

## Reproduction

Install locked dependencies and the selected public assets into controlled temporary locations:

```sh
UV_PROJECT_ENVIRONMENT=/tmp/vesna-kokoro-venv uv sync --project server --extra test --extra tts --locked
bash deploy/install_kokoro_model.sh /tmp/vesna-kokoro-model
```

Run the final boundary check without concurrent TTS:

```sh
/usr/bin/time -v -o /tmp/vesna-kokoro-boundary.time \
  /tmp/vesna-kokoro-venv/bin/vesna-kokoro \
  --model /tmp/vesna-kokoro-model/kokoro-v1.0.onnx \
  --voices /tmp/vesna-kokoro-model/voices-v1.0.bin \
  --voice bm_george \
  --input evidence/british-tts-voice/boundary-text.txt \
  --output /tmp/vesna-kokoro-boundary.wav \
  --speed 1.0 --sentence-pause 0.25 --clause-pause 0.1 \
  --max-input-chars 4000
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels:format=duration,size \
  -of json /tmp/vesna-kokoro-boundary.wav
sha256sum evidence/british-tts-voice/boundary-text.txt /tmp/vesna-kokoro-boundary.wav
```

For the matched command samples, replace the input with `voice-sample-text.txt` or `punctuation-sample-text.txt`. For live article and Markdown preparation, follow `deploy/README.md` and use `live-sample.markdown`. Deterministic evidence integrity is checked by `server/tests/test_british_voice_evidence.py`; real synthesis and external-network checks are never CI dependencies.
