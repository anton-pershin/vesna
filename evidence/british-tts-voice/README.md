# British TTS voice evaluation

## Selected configuration

**Full-precision Kokoro v1.0 `bm_george`**, with voice identity `kokoro-en-gb-george-continuous-500-onset100-beb0d184`, replaces Piper Joe for new preparations in the documented deployment.

The [user listening decision](https://github.com/anton-pershin/vesna/issues/15#issuecomment-7279938249) is:

> I prefer George. It is much better than Joe. It respects punctuation to a certain extent and has acceptable voice dynamics. We can use it.

This is qualified acceptance. It does not claim perfect punctuation handling. Existing prepared versions keep their previous audio and voice identity and are not regenerated.

Selected settings:

- `kokoro-onnx==0.6.1`, `onnxruntime==1.31.1`, `numpy==2.5.5`, `soundfile==0.13.1`.
- Python 3.12.13, Linux x86_64, Intel Core i7-8550U, sequential CPU-only inference.
- Model SHA-256 `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`.
- Voice table SHA-256 `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`.
- `lang="en-gb"`, speed 1.0, sentence pause 0.25 seconds, clause pause 0.10 seconds. The command passes `trim=True` for interface compatibility, but Kokoro's continuous path uses overlap/crossfade rather than batch trimming.
- Default Kokoro CPU session with `continuous=True`. One complete sentence per model call; clause punctuation is used only when a sentence exceeds 500 characters. No ordinary-space splits. Exactly 100 ms of digital silence precedes every segment's retained model audio to protect its first phoneme. Segments stream into one mono 24,000 Hz PCM-16 WAV. An oversized sentence without a sentence/clause boundary is rejected before model loading.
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
| Core | `audio/george-core-command.wav` | 38.22 | 27.100000 | 1.4103 | 594,952,192 bytes | `b388eb5a9c87c877cabae32ed2cfde521a62fa14dfb2eb09257f8903265c8a19` |
| Punctuation | `audio/george-punctuation-command.wav` | 37.97 | 27.700000 | 1.3708 | 590,397,440 bytes | `c1a8d60bb9b90633e79bdbd207637c77c77fb61ff24a12c220daffa0ffc636d5` |

Both direct samples passed the existing Vesna WAV validator. `command-adapter-evaluation.json` contains formats and complete measurements. These samples document the final chunking path; they do not change the user's recorded selection into a claim of new subjective superiority.

The same two matched texts also passed through the real generic `CommandSpeechEngine`, including its 600-second deadline, 25,000,000-byte output bound, and existing WAV validator:

| Text | Generic-adapter sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-generic.wav` | 41.26 | 27.100000 | 1.5225 | 594,792,448 bytes | `f34a03439dde9ad2f34339ca042ffe7fff46c8e30a16f19219454ef37cb3e1fb` |
| Punctuation | `audio/george-punctuation-generic.wav` | 48.09 | 27.690000 | 1.7367 | 590,077,952 bytes | `893790f045bd6a32f68711744daa50911c90b95b6221f06aa1196bed4555214a` |

Thus both matched texts have direct-entry-point and generic-command-adapter evidence. The later real article and Markdown run supplies additional generic-adapter and assembly coverage on different texts.

## Prosody review after user feedback

The [user review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7298671390) reported an ordinary-space pause between `something` and `in`, and question/exclamation prosody that sounded like periods. `prosody-review.json` records the exact inputs, previous and revised segments, measurements, hashes, rejected approaches, and listening state.

The exact previous implementation split the 778-character article paragraph after `something`. The revised command keeps `didn’t want to actually do something in the world` inside one complete 184-character sentence and uses continuous synthesis for every sentence. It makes no ordinary-space splits. Across the full extracted article, 31 paragraphs produce 104 sentence/clause segments with a maximum length of 261 characters; the reported phrase remains intact. Unit tests assert the exact regression and preserve `.`, `?`, and `!` as distinct terminal marks.

Previous and revised durable samples:

| Sample | Previous 150-character implementation | Revised continuous-sentence implementation |
|---|---|---|
| Exact reported article paragraph | `audio/review-current-reported-paragraph.wav` | `audio/review-revised-reported-paragraph.wav` |
| Statement, question, and exclamation | `audio/review-current-intonation.wav` | `audio/review-revised-intonation.wav` |

The latest revised reported paragraph used 793,224 KiB (812,261,376 bytes) peak RSS. The latest intonation sample used 535,460 KiB (548,311,040 bytes). Both are below 1 GB.

**Continuity: accepted. Tonal requirement: removed.** The [user accepted the mid-sentence fix and removed question/exclamation tonal quality from issue #15 scope](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7301845154). These items no longer block completion.

### Sentence-onset review

The same user review reported that `Then we go home.` could sound like `En we go home.`. Phoneme timing showed that `/ð/` was present from 0.000 to 0.050 seconds in the previous continuous WAV, with no protective lead-in. Non-continuous trimmed reference audio placed its first phoneme at about 0.0867 seconds.

The current command prepends exactly 100 ms (2,400 PCM frames) of digital silence before every sentence/clause segment's retained model audio. The fixed onset WAV's first active frame is at 0.100 seconds. No model audio is removed by the lead-in. Retention is established by the implementation's write order and an exact complete-output PCM unit test; previous and fixed WAVs are separate inference runs and are not expected to have byte-identical model portions. Raw continuous/non-continuous timing records and the RMS/timing methods are retained in `onset-continuous-timing.json`, `onset-noncontinuous-trimmed-timing.json`, and `onset-noncontinuous-untrimmed-timing.json`.

| Onset sample | Audio |
|---|---|
| Previous continuous, no lead-in | `audio/onset-current-then.wav` |
| Fixed continuous, 100 ms lead-in | `audio/onset-fixed-then.wav` |

The fixed sample is exactly 100 ms longer than the previous sample. Its SHA-256 is `71d24ec718c7aa38fe495363f6dbd8605f8eb847604d572298149a6a6ffcd093`. **Onset listening remains pending** until the user confirms the complete first word; the PR remains draft.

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
| **Final continuous command with 100 ms onset lead-in** | **373.76** | **13,627,244** | **679,600 KiB** | **695,910,400** | **Pass** |

The final onset-protected ratio is 1.3165. Its output SHA-256 is `e3f18975022170c268ddce97090b32e83d0886bea1b7c378527d0350ea326607`. The margin to decimal 1 GB is 304,089,600 bytes. The final run passes the 600-second and 25,000,000-byte limits. A separate 495-character unpunctuated sentence completed in 56.08 seconds, produced 1,490,444 bytes, and used 896,992 KiB (918,519,808 bytes) peak RSS. Its remaining decimal-1 GB margin is 81,480,192 bytes, so 500 characters is a tested bound for this sample, not a general guarantee. A 3,994-character sentence without a boundary was rejected before synthesis with no output file. This is evidence for the recorded boundary texts, not a guarantee for arbitrary text or concurrent TTS.

## Real local preparation

`live-preparation-results.json` records a controlled Quick Tunnel HTTPS run using the selected installed model, the real loopback adapter, and one worker:

- Public reported Substack article: 31 paragraphs, 6,411,309-byte MP3, expected `something in the world` text present. The complete onset-protected article is retained as `audio/review-revised-article.mp3`.
- Controlled `live-sample.markdown`: four paragraphs including Vesna vocabulary and the punctuation set, original source SHA-256 preserved, 275,181-byte MP3.
- Both fresh manifests were read through the authenticated API and contained `kokoro-en-gb-george-continuous-500-onset100-beb0d184`.
- Both complete fresh MP3 artifacts decoded with FFmpeg without errors.
- Paragraph/timing identifiers and versions matched; full and partial audio requests passed `200`/`206`/`416` checks.
- Unauthenticated artifact access returned `401`; sign-out invalidated the session; preparation continued after the submitting client closed.
- API and TTS listened only on loopback. The Quick Tunnel exposed only the API, not TTS. Thirty-five synthesis requests returned `200` through loopback.
- The controlled services and tunnel stopped. No password, password hash, cookie, item ID, or private TTS address was added to this evidence.

The earlier example.com/Markdown run is retained unchanged as `live-preparation-initial.json` under its original `kokoro-en-gb-george-beb0d184` identity. It is historical evidence, not the current continuous-article result. The no-lead-in continuous Substack run is likewise preserved as `live-preparation-continuous.json` under `kokoro-en-gb-george-continuous-500-beb0d184`, with its own durable `audio/review-continuous-article.mp3`.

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
