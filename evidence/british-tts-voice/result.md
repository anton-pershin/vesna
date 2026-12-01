# Issue #15 implementation result

**Implementation revision**: `805e70df1793cdb858fa6ddb3f5bcb47a35535d2`

**Result**: technical, resource, regression, and accepted-continuity checks pass. The 100 ms lead-in failed listening; non-continuous trimmed sentence synthesis is the active onset candidate. Its listening decision is pending, and the PR remains draft. There is no separate validation subproject, so full validation is not applicable.

| Spec check | Result | Evidence |
|---|---|---|
| T1 Kokoro command unit tests | pass | Repository tests include 27 focused Kokoro tests: exact non-continuous `trim=True` settings, retained model samples without a synthetic lead-in, UTF-8, sentence/clause bounds, no ordinary-space split for the reported phrase, PCM-16 WAV, invalid input/settings/audio, and non-zero failures. |
| T2 Deployment and dependency contract | pass | Locked Kokoro dependencies and `vesna-kokoro`; selected examples use George, 4,000 characters in API/worker/TTS/engine, 600-second deadlines, 900-second lease, and 25,000,000-byte WAV limit. Installer and isolated systemd checks pass; see `deployment-syntax.txt`. |
| T3 Compatibility regressions | pass | 232 Python tests and 200 JavaScript tests pass, plus JavaScript syntax. Existing changed-voice retry, loopback, timeout, response-limit, failure-injection, audio, playback, and offline tests pass. See `automated-python.txt` and `automated-javascript.txt`. |
| T4 Installation and selected engine | pass | `installation-results.json`: clean installer run verifies model, voice table, model card, voice information, and license hashes. `command-adapter-evaluation.json`: both matched George texts pass through the direct Vesna entry point and the real generic `CommandSpeechEngine`, with hashes, measurements, and existing-validator results. Real preparation adds assembly coverage on different texts. |
| T5 Boundary resource check | pass | `boundary-evaluation.json`: non-continuous trimmed sentence/clause synthesis; 3,999 characters; 187.17 seconds; 271.078792 audio seconds; ratio 0.6905; 13,011,826 WAV bytes; 695,660,544 bytes peak RSS. A 395-character, 421-token unpunctuated segment passes at 965,545,984 bytes. A 531-token segment is rejected before inference; an over-500-character sentence without a boundary is rejected before model loading. |
| T6 Real local preparation | pass | Fresh `live-preparation-results.json`: the full reported Substack article (31 paragraphs, 6,186,669-byte MP3) and four-paragraph Markdown (260,013-byte MP3) pass with non-continuous manifests and complete decoding. A tunnel 530 interrupted the first attempt after 20 requests; the same two items resumed without duplicates and completed the remaining 15. The initial example.com record is preserved separately as `live-preparation-initial.json`. The no-lead-in continuous Substack record and its article MP3 are preserved as `live-preparation-continuous.json` and `audio/review-continuous-article.mp3`. |
| T7 Listening and evaluation record | pass | `voice-evaluation.json`, durable WAVs, hashes, candidate measurements, 1 GB comparisons, exact settings, and the qualified user George decision are present. Five evidence-integrity tests pass. Final command samples are stored separately from unchunked selection samples. |
| T8 Accepted continuity and removed tonal scope | pass | The user accepted the mid-sentence-pause fix and removed question/exclamation tonal quality from issue #15. `prosody-review.json` records continuity listening as pass and intonation as removed. Punctuation preservation remains verified. |
| T9 Non-continuous sentence-onset review | **pending** | The 100 ms lead-in failed user listening. The active candidate uses `continuous=False` and `trim=True`: production first active frame 0.030 seconds, reference `/ð/` start 0.0867 seconds. Original continuous, failed lead-in, and non-continuous WAVs plus raw timing records are retained. User listening is pending and the PR remains draft. |

## Scope and limits

- Full-precision Kokoro v1.0 `bm_george` is the only documented live voice. Its identity is `kokoro-en-gb-george-sentence-500-trim-beb0d184`.
- Existing prepared versions remain unchanged. No item regeneration or database migration is included.
- The default application limits remain available to other engine profiles. The versioned Kokoro deployment examples supply the measured 4,000/600/900-second profile.
- No target-phone or Chromium run was repeated for this engine-only change. No new device result is claimed.
- The resource result covers the recorded boundary text and sequential execution only. It does not certify arbitrary text or concurrent requests.
- The user accepted mid-sentence continuity and removed question/exclamation tonal scope. The 100 ms lead-in did not fix onset clipping. The remaining listening decision is whether non-continuous trimmed sentence onsets are complete; `prosody-review.json` records it as pending.
- Hosted CI status is reported on the pull request for its exact final head; this record does not pre-record CI as passed.
