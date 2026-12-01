# Issue #15 implementation result

**Implementation revision**: `3332c56fa7a01f38e35e9bf6398942d9808c0319`

**Result**: technical, resource, and regression checks pass. The revised prosody listening decision is pending, and the PR remains draft. There is no separate validation subproject, so full validation is not applicable.

| Spec check | Result | Evidence |
|---|---|---|
| T1 Kokoro command unit tests | pass | Repository tests include 25 focused Kokoro tests: exact continuous George settings, UTF-8, sentence/clause bounds, no ordinary-space split for the reported phrase, PCM-16 WAV, invalid input/settings/audio, and non-zero failures. |
| T2 Deployment and dependency contract | pass | Locked Kokoro dependencies and `vesna-kokoro`; selected examples use George, 4,000 characters in API/worker/TTS/engine, 600-second deadlines, 900-second lease, and 25,000,000-byte WAV limit. Installer and isolated systemd checks pass; see `deployment-syntax.txt`. |
| T3 Compatibility regressions | pass | 230 Python tests and 200 JavaScript tests pass, plus JavaScript syntax. Existing changed-voice retry, loopback, timeout, response-limit, failure-injection, audio, playback, and offline tests pass. See `automated-python.txt` and `automated-javascript.txt`. |
| T4 Installation and selected engine | pass | `installation-results.json`: clean installer run verifies model, voice table, model card, voice information, and license hashes. `command-adapter-evaluation.json`: both matched George texts pass through the direct Vesna entry point and the real generic `CommandSpeechEngine`, with hashes, measurements, and existing-validator results. Real preparation adds assembly coverage on different texts. |
| T5 Boundary resource check | pass | `boundary-evaluation.json`: continuous sentence/clause synthesis; 3,999 characters; 237.19 seconds; 278.900000 audio seconds; ratio 0.8504; 13,387,244 WAV bytes; 701,419,520 bytes peak RSS. A 495-character unpunctuated segment also passes at 923,578,368 bytes; an over-500-character sentence without a boundary is rejected before synthesis. |
| T6 Real local preparation | pass | Fresh `live-preparation-results.json`: the full reported Substack article (31 paragraphs) and four-paragraph punctuation/Vesna Markdown pass through one worker and loopback TTS; 35 requests return 200; both fresh manifests contain the continuous George identity; both MP3 files decode completely; the public revised-article MP3 is retained. The initial example.com record is preserved separately as `live-preparation-initial.json`. |
| T7 Listening and evaluation record | pass | `voice-evaluation.json`, durable WAVs, hashes, candidate measurements, 1 GB comparisons, exact settings, and the qualified user George decision are present. Five evidence-integrity tests pass. Final command samples are stored separately from unchunked selection samples. |
| T8 Prosody review | **pending** | `prosody-review.json`: the exact ordinary-space split is removed and `.`, `?`, and `!` are preserved in complete continuous-sentence contexts. Previous/revised article and intonation WAVs are published. The user has not yet judged the revised audible continuity or question/exclamation tone; the PR remains draft. |

## Scope and limits

- Full-precision Kokoro v1.0 `bm_george` is the only documented live voice. Its identity is `kokoro-en-gb-george-continuous-500-beb0d184`.
- Existing prepared versions remain unchanged. No item regeneration or database migration is included.
- The default application limits remain available to other engine profiles. The versioned Kokoro deployment examples supply the measured 4,000/600/900-second profile.
- No target-phone or Chromium run was repeated for this engine-only change. No new device result is claimed.
- The resource result covers the recorded boundary text and sequential execution only. It does not certify arbitrary text or concurrent requests.
- The original listening result was explicitly qualified. The latest review requires a new listening decision for mid-sentence continuity and question/exclamation tone; `prosody-review.json` records it as pending.
- Hosted CI status is reported on the pull request for its exact final head; this record does not pre-record CI as passed.
