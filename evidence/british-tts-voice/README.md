# British TTS voice evaluation

## Selected configuration

**Full-precision Kokoro v1.0 `bm_george`**, with voice identity `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`, replaces Piper Joe for new preparations in the documented deployment.

The [user listening decision](https://github.com/anton-pershin/vesna/issues/15#issuecomment-7279938249) is:

> I prefer George. It is much better than Joe. It respects punctuation to a certain extent and has acceptable voice dynamics. We can use it.

This is qualified acceptance. It does not claim perfect punctuation handling. Existing prepared versions keep their previous audio and voice identity and are not regenerated.

Selected settings:

- `kokoro-onnx==0.6.1`, `onnxruntime==1.31.1`, `numpy==2.5.5`, `soundfile==0.13.1`.
- Python 3.12.13, Linux x86_64, Intel Core i7-8550U, sequential CPU-only inference.
- Model SHA-256 `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`.
- Voice table SHA-256 `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`.
- `lang="en-gb"`, speed 1.0, trimming enabled and applied by the non-continuous path, sentence-join pause 0.50 seconds, clause-join pause 0.10 seconds. Kokoro receives `sentence_pause=0.0`; Vesna writes explicit joins and no trailing join gap.
- Default Kokoro CPU session with `continuous=False` and `trim=True`. One complete sentence per initial model segment; clause punctuation is used when a sentence exceeds 500 characters. No synthetic onset lead-in is used. Issue #18 adds recursive token-aware splitting for a segment over 510 tokens: clause punctuation first, then whitespace, then a Unicode code-point boundary. Every final piece fits one native batch; previously bounded text keeps its existing segments. Token-only whitespace/code-point splits add no digital gap. Segments stream into one mono 24,000 Hz PCM-16 WAV. An oversized sentence without a sentence/clause boundary is still rejected before model loading. See `../kokoro-token-segmentation/` for current token-overflow evidence.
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

The candidate samples above used the original unchunked evaluation command. The first implementation revision used bounded 150-character chunks. After the prosody and onset reviews, the current command uses non-continuous trimmed sentence/clause segments bounded by 500 characters and 510 tokens. Regenerated George samples through the current locked entry point are stored separately:

| Text | Durable sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-command.wav` | 28.36 | 26.990667 | 1.0507 | 589,377,536 bytes | `1a7e4ecb9109c150279270690d1d0fb0a597e57fa4b2fea420f7a53a303048e2` |
| Punctuation | `audio/george-punctuation-command.wav` | 27.73 | 27.968000 | 0.9915 | 571,428,864 bytes | `aa0fa9c9a5bb6e7ebba96b4b38e13c3fdaf68c6d6abf9403d613a7f9c6224bc2` |

Both direct samples passed the existing Vesna WAV validator. `command-adapter-evaluation.json` contains formats and complete measurements. These samples document the final chunking path; they do not change the user's recorded selection into a claim of new subjective superiority.

The same two matched texts also passed through the real generic `CommandSpeechEngine`, including its 600-second deadline, 25,000,000-byte output bound, and existing WAV validator:

| Text | Generic-adapter sample | Wall seconds | Audio seconds | Ratio | Peak RSS | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Core | `audio/george-core-generic.wav` | 30.79 | 26.990667 | 1.1408 | 589,295,616 bytes | `507e37df896c9de8c49e5ab1ee7cf634809aeb3c560b77f7c6900442291dab3e` |
| Punctuation | `audio/george-punctuation-generic.wav` | 26.95 | 27.948000 | 0.9643 | 576,638,976 bytes | `2e311e0b738aee572b8af1aa08318a7bad5251f3a1239dc9d6d68e4d299a4099` |

Thus both matched texts have direct-entry-point and generic-command-adapter evidence. The later real article and Markdown run supplies additional generic-adapter and assembly coverage on different texts.

## Prosody review after user feedback

The [user review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7298671390) reported an ordinary-space pause between `something` and `in`, and question/exclamation prosody that sounded like periods. `prosody-review.json` records the exact inputs, previous and revised segments, measurements, hashes, rejected approaches, and listening state.

The exact previous implementation split the 778-character article paragraph after `something`. The current command keeps `didn’t want to actually do something in the world` inside one complete 184-character sentence and uses non-continuous trimmed synthesis for every sentence. It makes no ordinary-space split on that already bounded text. Issue #18 permits a whitespace split only when a segment exceeds 510 tokens and no usable clause boundary exists; this affects text that the issue #15 revision rejected. Across the full extracted article, 31 paragraphs produce 104 sentence/clause segments with a maximum length of 261 characters; the reported phrase remains intact. Unit tests assert the exact regression and preserve `.`, `?`, and `!` as distinct terminal marks.

Previous and revised durable samples:

| Sample | Previous 150-character implementation | Current non-continuous trimmed implementation |
|---|---|---|
| Exact reported article paragraph | `audio/review-current-reported-paragraph.wav` | `audio/review-revised-reported-paragraph.wav` |
| Statement, question, and exclamation | `audio/review-current-intonation.wav` | `audio/review-revised-intonation.wav` |

The latest non-continuous gap500 paragraph used 815,874,048 bytes peak RSS. The latest intonation sample used 547,762,176 bytes. Both are below 1 GB.

**Continuity: accepted. Tonal requirement: removed.** The [user accepted the mid-sentence fix and removed question/exclamation tonal quality from issue #15 scope](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7301845154). These items no longer block completion.

### Sentence-onset review

The user then reported that `Then we go home.` could sound like `En we go home.`. Phoneme timing showed `/ð/` from 0.000 to 0.050 seconds in the original continuous WAV. A 100 ms synthetic lead-in was added, but the [user heard no meaningful difference](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7303509467); that approach is rejected.

The accepted non-continuous mode uses `continuous=False` with `trim=True` per complete sentence/clause segment. Its production first active frame is at 0.030 seconds, and the retained non-continuous timing reference places `/ð/` at 0.0867 seconds. Raw continuous/non-continuous timing records and the RMS/timing methods are retained in `onset-continuous-timing.json`, `onset-noncontinuous-trimmed-timing.json`, and `onset-noncontinuous-untrimmed-timing.json`.

| Onset sample | Audio | Status |
|---|---|---|
| Original continuous, no lead-in | `audio/onset-current-then.wav` | Defect reproduced |
| Continuous plus 100 ms lead-in | `audio/onset-fixed-then.wav` | Rejected by user listening |
| Accepted non-continuous trimmed sentence | `audio/onset-accepted-then.wav` | **Exact sample accepted by user** |

The accepted sample's SHA-256 is `d1d41ec20029d0ebc740638f254ff7dab5ea47ab6fd0113623c1b7b4451ddb1c`. `noncontinuous-batch-check.json` confirms one native batch for every accepted evaluated segment: article maximum 284 tokens, normal boundary 100, valid unpunctuated segment 421. At the issue #15 revision, a 531-token segment was rejected before inference; issue #18 now splits such input and retains the same one-native-batch limit. **Onset accepted.** The [user said the non-continuous version sounds good](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7309176834). The exact accepted WAV is retained as `audio/onset-accepted-then.wav` with SHA-256 `d1d41ec20029d0ebc740638f254ff7dab5ea47ab6fd0113623c1b7b4451ddb1c`. The regenerated gap500-era `audio/onset-noncontinuous-then.wav` is a separate current sample and does not inherit sample-specific acceptance.

### Sentence-gap review

The accepted non-continuous version still had sentence joins around 0.25–0.31 seconds, sometimes shorter than natural within-sentence pauses. The current command passes `sentence_pause=0.0` to Kokoro and writes explicit joins: exactly 0.50 seconds (12,000 frames) after sentence-ending punctuation, 0.10 seconds (2,400 frames) after a forced clause split, and no added gap after the final segment. Closing straight and curly quotes do not hide a sentence mark.

| Gap comparison | Previous accepted onset | Current 0.50-second sentence gap |
|---|---|---|
| Exact article paragraph | `audio/gap-previous-paragraph.wav` | `audio/review-revised-reported-paragraph.wav` |
| Matched core text | `audio/gap-previous-core.wav` | `audio/george-core-command.wav` |

Exact join-frame unit tests pass, including clause-only gaps and no trailing join. **Gap listening passes.** The [user accepted this version](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568) on 2026-12-01. `prosody-review.json` records the acceptance and all three listening states as pass.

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
| Issue #15 non-continuous gap500 command | 254.43 | 13,778,412 | 684,456 KiB | 700,882,944 | Pass; historical |
| Issue #18 token-safe repeat | 182.83 | 13,777,388 | 680,372 KiB | 696,700,928 | Pass; see new evidence |

The issue #15 gap500 ratio was 0.8864. Its output SHA-256 was `0549eb9b19234e091e9901fc2797af748dbb30dc2a1f271cb7f8e8abf8548241`. The margin to decimal 1 GB was 299,117,056 bytes. The run passed the 600-second and 25,000,000-byte limits. A separate 395-character, 421-token unpunctuated sentence completed in 25.77 seconds, produced 1,215,532 bytes, and used 948,100 KiB (970,854,400 bytes) peak RSS. Its remaining decimal-1 GB margin was 29,145,600 bytes, so this is a tested sample, not a general guarantee. At that revision, the 495-character, 531-token sample was rejected before inference. Issue #18 now splits that token-overflow case; its repeated boundaries and notation-heavy results are in `../kokoro-token-segmentation/`. A 3,994-character sentence without a boundary remains rejected before model loading. These are evidence for the recorded boundary texts, not a guarantee for arbitrary text or concurrent TTS.

## Real local preparation

`live-preparation-results.json` records a controlled Quick Tunnel HTTPS run using the selected installed model, the real loopback adapter, and one worker:

- Public reported Substack article: 31 paragraphs, 6,344,493-byte MP3, expected `something in the world` text present. The complete gap500 article is retained as `audio/review-revised-article.mp3`.
- Controlled `live-sample.markdown`: four paragraphs including Vesna vocabulary and the punctuation set, original source SHA-256 preserved, 266,349-byte MP3.
- Both fresh manifests were read through the authenticated API and contained `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`.
- Both complete fresh MP3 artifacts decoded with FFmpeg without errors.
- Paragraph/timing identifiers and versions matched; full and partial audio requests passed `200`/`206`/`416` checks.
- Unauthenticated artifact access returned `401`; sign-out invalidated the session; preparation continued after the submitting client closed.
- API and TTS listened only on loopback. The Quick Tunnel exposed only the API, not TTS. Thirty-five synthesis requests returned `200` through loopback.
- The controlled services and tunnel stopped. No password, password hash, cookie, item ID, or private TTS address was added to this evidence.

The earlier example.com/Markdown run is retained unchanged as `live-preparation-initial.json` under its original `kokoro-en-gb-george-beb0d184` identity. It is historical evidence, not the current non-continuous article result. The no-lead-in continuous Substack run is likewise preserved as `live-preparation-continuous.json` under `kokoro-en-gb-george-continuous-500-beb0d184`, with its own durable `audio/review-continuous-article.mp3`. The failed 100 ms lead-in run is preserved as `live-preparation-onset100.json` and `audio/review-onset100-article.mp3`. The accepted-onset/non-gap run is preserved as `live-preparation-noncontinuous.json` and `audio/review-noncontinuous-article.mp3`.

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
  --speed 1.0 --sentence-pause 0.5 --clause-pause 0.1 \
  --max-input-chars 4000
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels:format=duration,size \
  -of json /tmp/vesna-kokoro-boundary.wav
sha256sum evidence/british-tts-voice/boundary-text.txt /tmp/vesna-kokoro-boundary.wav
```

For the matched command samples, replace the input with `voice-sample-text.txt` or `punctuation-sample-text.txt`. For live article and Markdown preparation, follow `deploy/README.md` and use `live-sample.markdown`. Deterministic evidence integrity is checked by `server/tests/test_british_voice_evidence.py`; real synthesis and external-network checks are never CI dependencies.
