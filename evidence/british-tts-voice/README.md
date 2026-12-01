# British TTS voice evaluation

## Selected configuration

**Full-precision Kokoro v1.0 `bm_george`**, with voice identity `kokoro-en-gb-george-continuous-500-beb0d184`, replaces Piper Joe for new preparations in the documented deployment.

The [user listening decision](https://github.com/anton-pershin/vesna/issues/15#issuecomment-7279938249) is:

> I prefer George. It is much better than Joe. It respects punctuation to a certain extent and has acceptable voice dynamics. We can use it.

This is qualified acceptance. It does not claim perfect punctuation handling. Existing prepared versions keep their previous audio and voice identity and are not regenerated.

Selected settings:

- `kokoro-onnx==0.6.1`, `onnxruntime==1.31.1`, `numpy==2.5.5`, `soundfile==0.13.1`.
- Python 3.12.13, Linux x86_64, Intel Core i7-8550U, sequential CPU-only inference.
- Model SHA-256 `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`.
- Voice table SHA-256 `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`.
- `lang="en-gb"`, speed 1.0, sentence pause 0.25 seconds, clause pause 0.10 seconds. The command passes `trim=True` for interface compatibility, but Kokoro's continuous path uses overlap/crossfade rather than batch trimming.
- Default Kokoro CPU session with `continuous=True`. One complete sentence per model call; clause punctuation is used only when a sentence exceeds 500 characters. No ordinary-space splits. Segments stream into one mono 24,000 Hz PCM-16 WAV. An oversized sentence without a sentence/clause boundary is rejected before model loading.
- Maximum input 4,000 characters; engine and worker TTS deadlines 600 seconds; worker lease 900 seconds; WAV limit 25,000,000 bytes.

The engine and model terms are separate. `kokoro-LICENSE` retains Apache-2.0. `kokoro-README.md` and `kokoro-VOICES.md` retain upstream model and voice information. Piper model cards remain with the historical candidate samples.

`environment.txt` records the base checkout used for the candidate experiments. The implementation revision is identified separately in `result.md`; the PR and CI record the exact reviewed head.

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

The candidate samples above used the original unchunked evaluation command. The first implementation revision used bounded 150-character chunks. After the prosody review, the current command uses continuous sentence/clause segments of at most 500 characters. Regenerated George samples through the current locked entry point are stored separately:

| Text | Durable sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-command.wav` | 26.52 | 26.500000 | 1.0008 | 589,602,816 bytes | `8bf763ff5832906f119f40fd6a4e4c028c0466584786d0731182d37228b93cce` |
| Punctuation | `audio/george-punctuation-command.wav` | 28.63 | 27.000000 | 1.0604 | 585,281,536 bytes | `ef42d00673631d4362d4de13fe36ae943474693b9331b508b5e68d283d3cdb60` |

Both direct samples passed the existing Vesna WAV validator. `command-adapter-evaluation.json` contains formats and complete measurements. These samples document the final chunking path; they do not change the user's recorded selection into a claim of new subjective superiority.

The same two matched texts also passed through the real generic `CommandSpeechEngine`, including its 600-second deadline, 25,000,000-byte output bound, and existing WAV validator:

| Text | Generic-adapter sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-generic.wav` | 28.73 | 26.500000 | 1.0842 | 595,230,720 bytes | `77b1a327a3dd1bdaad7875eeacafd33644d88854f04dc5f2c7ef74f8d2d38ed3` |
| Punctuation | `audio/george-punctuation-generic.wav` | 26.20 | 27.000000 | 0.9704 | 584,871,936 bytes | `0a0d3c8f7d7891cfaf39c412ef58115a565d33f060a825b70079c7e92e91a873` |

Thus both matched texts have direct-entry-point and generic-command-adapter evidence. The later real article and Markdown run supplies additional generic-adapter and assembly coverage on different texts.

## Prosody review after user feedback

The [user review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7298671390) reported an ordinary-space pause between `something` and `in`, and question/exclamation prosody that sounded like periods. `prosody-review.json` records the exact inputs, previous and revised segments, measurements, hashes, rejected approaches, and listening state.

The exact previous implementation split the 778-character article paragraph after `something`. The revised command keeps `didn’t want to actually do something in the world` inside one complete 184-character sentence and uses continuous synthesis for every sentence. It makes no ordinary-space splits. Across the full extracted article, 31 paragraphs produce 104 sentence/clause segments with a maximum length of 261 characters; the reported phrase remains intact. Unit tests assert the exact regression and preserve `.`, `?`, and `!` as distinct terminal marks.

Previous and revised durable samples:

| Sample | Previous 150-character implementation | Revised continuous-sentence implementation |
|---|---|---|
| Exact reported article paragraph | `audio/review-current-reported-paragraph.wav` | `audio/review-revised-reported-paragraph.wav` |
| Statement, question, and exclamation | `audio/review-current-intonation.wav` | `audio/review-revised-intonation.wav` |

The revised reported paragraph used 788,376 KiB (807,297,024 bytes) peak RSS. The revised intonation sample used 540,268 KiB (553,234,432 bytes). Both are below 1 GB.

**Listening status: pending.** The segmentation fix and punctuation preservation are verified, but the user must judge the audible continuity and question/exclamation tone. Kokoro exposes no direct pitch control here; pause settings change timing only. Vesna adds no artificial pitch shift. The PR remains draft until this listening decision is recorded.

Rejected approaches include whole-text continuous synthesis (1,377,600 KiB on the normal boundary), a 3,994-character unpunctuated continuous sentence (1,403,972 KiB), Misaki G2P (1,284,316 KiB on the short intonation set), and packed 500-character sentence groups (1,114,440 KiB on the reported paragraph). None is part of the implementation.

## Boundary experiments

The controlled 3,999-character `boundary-text.txt` has SHA-256 `9f774fb05a923772cd49141c9f2775cbd4b9674ba31aad11c22b700c1092e69a`. All runs used full-precision George, sequential execution, and the same machine. `boundary-evaluation.json` retains every attempt.

| Context | Wall seconds | WAV bytes | Peak RSS | Peak bytes | Decision |
|---|---:|---:|---:|---:|---|
| Unchunked, default session | 180.40 | 11,726,922 | 1,432,284 KiB | 1,466,658,816 | Fail: memory |
| 400-character chunks, default session | 132.79 | 11,606,022 | 979,768 KiB | 1,003,282,432 | Fail: memory |
| 400-character chunks, custom session | 192.91 | 11,606,022 | 1,330,604 KiB | 1,362,538,496 | Fail: memory and slower |
| 250-character chunks, default session | 165.78 | 12,519,690 | 981,420 KiB | 1,004,974,080 | Fail: memory |
| 150-character chunks, default session | 169.91 | 12,806,664 | 872,604 KiB | 893,546,496 | Pass |
| Previous locked `vesna-kokoro`, 150-character chunks | 156.52 | 12,805,640 | 872,852 KiB | 893,800,448 | Pass; superseded by prosody review |
| **Final continuous sentence/clause command** | **237.19** | **13,387,244** | **684,980 KiB** | **701,419,520** | **Pass** |

The final continuous-sentence ratio is 0.8504. Its output SHA-256 is `418126058b82ed755e33bd0fc90c3dcceffc840e39964faa2e7c3859d0324bda`. The margin to decimal 1 GB is 298,580,480 bytes. The final run passes the 600-second and 25,000,000-byte limits. A separate 495-character unpunctuated sentence completed in 34.09 seconds, produced 1,485,644 bytes, and used 901,932 KiB (923,578,368 bytes) peak RSS. Its remaining decimal-1 GB margin is only 76,421,632 bytes, so 500 characters is a tested bound for this sample, not a general guarantee. A 3,994-character sentence without a boundary was rejected before synthesis with no output file. This is evidence for the recorded boundary texts, not a guarantee for arbitrary text or concurrent TTS.

## Real local preparation

`live-preparation-results.json` records a controlled Quick Tunnel HTTPS run using the selected installed model, the real loopback adapter, and one worker:

- Public reported Substack article: 31 paragraphs, 6,327,597-byte MP3, expected `something in the world` text present. The complete revised article is retained as `audio/review-revised-article.mp3`.
- Controlled `live-sample.markdown`: four paragraphs including Vesna vocabulary and the punctuation set, original source SHA-256 preserved, 268,653-byte MP3.
- Both fresh manifests were read through the authenticated API and contained `kokoro-en-gb-george-continuous-500-beb0d184`.
- Both complete fresh MP3 artifacts decoded with FFmpeg without errors.
- Paragraph/timing identifiers and versions matched; full and partial audio requests passed `200`/`206`/`416` checks.
- Unauthenticated artifact access returned `401`; sign-out invalidated the session; preparation continued after the submitting client closed.
- API and TTS listened only on loopback. The Quick Tunnel exposed only the API, not TTS. Thirty-five synthesis requests returned `200` through loopback.
- The controlled services and tunnel stopped. No password, password hash, cookie, item ID, or private TTS address was added to this evidence.

The earlier example.com/Markdown run is retained unchanged as `live-preparation-initial.json` under its original `kokoro-en-gb-george-beb0d184` identity. It is historical evidence, not the current continuous-article result.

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
