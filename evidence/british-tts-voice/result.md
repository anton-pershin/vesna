# Issue #15 implementation result

**Implementation revision**: `a6449bb29b43a02d525e519536a954e7ca835c45`

**Result**: all spec 15 local acceptance checks pass. Hosted CI and independent review remain required before integration. There is no separate validation subproject, so full validation is not applicable.

| Spec check | Result | Evidence |
|---|---|---|
| T1 Kokoro command unit tests | pass | `../` repository tests include 22 focused Kokoro tests: exact George settings, UTF-8, bounded ordered chunks, PCM-16 WAV, invalid input/settings/audio, and non-zero failures. |
| T2 Deployment and dependency contract | pass | Locked Kokoro dependencies and `vesna-kokoro`; selected examples use George, 4,000 characters in API/worker/TTS/engine, 600-second deadlines, 900-second lease, and 25,000,000-byte WAV limit. Installer and isolated systemd checks pass; see `deployment-syntax.txt`. |
| T3 Compatibility regressions | pass | 226 Python tests and 200 JavaScript tests pass, plus JavaScript syntax. Existing changed-voice retry, loopback, timeout, response-limit, failure-injection, audio, playback, and offline tests pass. See `automated-python.txt` and `automated-javascript.txt`. |
| T4 Installation and selected engine | pass | `installation-results.json`: clean installer run verifies model, voice table, model card, voice information, and license hashes. `command-adapter-evaluation.json`: both matched George texts pass through the direct Vesna entry point and the real generic `CommandSpeechEngine`, with hashes, measurements, and existing-validator results. Real preparation adds assembly coverage on different texts. |
| T5 Boundary resource check | pass | `boundary-evaluation.json`: 3,999 characters; 156.52 seconds; 266.783250 audio seconds; ratio 0.5867; 12,805,640 WAV bytes; 893,800,448 bytes peak RSS, below 1,000,000,000 bytes with 106,199,552 bytes margin. |
| T6 Real local preparation | pass | `live-preparation-results.json`: real article and four-paragraph punctuation/Vesna Markdown pass through one worker and loopback TTS; both manifests contain George; both MP3 files decode completely; no public TTS route; controlled processes stopped. |
| T7 Listening and evaluation record | pass | `voice-evaluation.json`, durable WAVs, hashes, candidate measurements, 1 GB comparisons, exact settings, and the qualified user George decision are present. Four evidence-integrity tests pass. Final command samples are stored separately from unchunked selection samples. |

## Scope and limits

- Full-precision Kokoro v1.0 `bm_george` is the only documented live voice. Its identity is `kokoro-en-gb-george-beb0d184`.
- Existing prepared versions remain unchanged. No item regeneration or database migration is included.
- The default application limits remain available to other engine profiles. The versioned Kokoro deployment examples supply the measured 4,000/600/900-second profile.
- No target-phone or Chromium run was repeated for this engine-only change. No new device result is claimed.
- The resource result covers the recorded boundary text and sequential execution only. It does not certify arbitrary text or concurrent requests.
- The listening result is explicitly qualified: the user found George much better than Joe, with acceptable dynamics and punctuation respected to a certain extent.
- Hosted CI status is reported on the pull request for its exact final head; this record does not pre-record CI as passed.
