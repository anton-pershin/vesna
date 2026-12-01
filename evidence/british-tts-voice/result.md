# Issue #15 implementation result

**Implementation revision**: `02acc0b44144e6215b287d1609d0866730b08b5d` (last reviewed implementation head; the acceptance-record commit changes no production code)

**Result**: all technical, resource, regression, and listening checks pass. The user accepted the 0.50-second sentence gap in [the acceptance comment](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568). There is no separate validation subproject, so full validation is not applicable.

| Spec check | Result | Evidence |
|---|---|---|
| T1 Kokoro command unit tests | pass | Repository tests include 29 focused Kokoro tests: exact non-continuous `trim=True` settings, 12,000-frame sentence joins, 2,400-frame clause joins, no trailing join gap, UTF-8, sentence/clause bounds, no ordinary-space split, PCM-16 WAV, invalid input/settings/audio, and non-zero failures. |
| T2 Deployment and dependency contract | pass | Locked Kokoro dependencies and `vesna-kokoro`; selected examples use George, 4,000 characters in API/worker/TTS/engine, 600-second deadlines, 900-second lease, and 25,000,000-byte WAV limit. Installer and isolated systemd checks pass; see `deployment-syntax.txt`. |
| T3 Compatibility regressions | pass | 234 Python tests and 200 JavaScript tests pass, plus JavaScript syntax. Existing changed-voice retry, loopback, timeout, response-limit, failure-injection, audio, playback, and offline tests pass. See `automated-python.txt` and `automated-javascript.txt`. |
| T4 Installation and selected engine | pass | `installation-results.json`: clean installer run verifies model, voice table, model card, voice information, and license hashes. `command-adapter-evaluation.json`: both matched George texts pass through the direct Vesna entry point and the real generic `CommandSpeechEngine`, with hashes, measurements, and existing-validator results. Real preparation adds assembly coverage on different texts. |
| T5 Boundary resource check | pass | `boundary-evaluation.json`: non-continuous gap500 synthesis; 3,999 characters; 254.43 seconds; 287.049333 audio seconds; ratio 0.8864; 13,778,412 WAV bytes; 700,882,944 bytes peak RSS. A 395-character, 421-token unpunctuated segment passes at 970,854,400 bytes. A 531-token segment is rejected before inference; an over-500-character sentence without a boundary is rejected before model loading. |
| T6 Real local preparation | pass | Fresh `live-preparation-results.json`: the full reported Substack article (31 paragraphs, 6,344,493-byte MP3) and four-paragraph Markdown (266,349-byte MP3) pass with gap500 manifests and complete decoding. The earlier non-continuous tunnel-resume history is preserved separately. The initial example.com record is preserved separately as `live-preparation-initial.json`. The no-lead-in continuous Substack record and its article MP3 are preserved as `live-preparation-continuous.json` and `audio/review-continuous-article.mp3`. |
| T7 Listening and evaluation record | pass | `voice-evaluation.json`, durable WAVs, hashes, candidate measurements, 1 GB comparisons, exact settings, and the qualified user George decision are present. Five evidence-integrity tests pass. Final command samples are stored separately from unchunked selection samples. |
| T8 Accepted continuity and removed tonal scope | pass | The user accepted the mid-sentence-pause fix and removed question/exclamation tonal quality from issue #15. `prosody-review.json` records continuity listening as pass and intonation as removed. Punctuation preservation remains verified. |
| T9 Accepted non-continuous onset | pass | The exact user-accepted WAV is retained as `audio/onset-accepted-then.wav` with hash `d1d41ec2…`; regenerated current onset audio is identified separately. Original continuous and failed lead-in history plus raw timings remain available. |
| T10 Sentence-gap review | pass | Engine sentence pause is disabled and explicit joins are 0.50 seconds after sentence-ending punctuation, 0.10 seconds after forced clause splits, and none after the final segment. Exact frame tests and previous/new samples pass technical checks. The [user accepted the new spacing](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568); `prosody-review.json` records pass for continuity, onset, and gap listening. |

## Scope and limits

- Full-precision Kokoro v1.0 `bm_george` is the only documented live voice. Its identity is `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`.
- Existing prepared versions remain unchanged. No item regeneration or database migration is included.
- The default application limits remain available to other engine profiles. The versioned Kokoro deployment examples supply the measured 4,000/600/900-second profile.
- No target-phone or Chromium run was repeated for this engine-only change. No new device result is claimed.
- The resource result covers the recorded boundary text and sequential execution only. It does not certify arbitrary text or concurrent requests.
- The user accepted mid-sentence continuity, non-continuous sentence onsets, and the 0.50-second sentence gaps, and removed question/exclamation tonal scope. `prosody-review.json` records all three listening decisions as pass and links the acceptance comments.
- Hosted CI status is reported on the pull request for its exact final head; this record does not pre-record CI as passed.
