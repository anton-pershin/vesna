# Issue #18 implementation result

**Implementation revision**: `989d4334175af33fc992630aa7a8c036924dfe54` (includes the merged spec 17 zero-token behavior)

**Result**: all specification, real-engine, resource, preparation, and regression checks pass locally. Hosted CI is recorded separately on the pull request for its exact head. There is no separate validation subproject, so full validation is not applicable.

| Spec check | Result | Evidence |
|---|---|---|
| T1 Token-aware unit segmentation | pass | 40 focused Kokoro command tests cover clause/whitespace/code-point recursion, Unicode and symbols, exact 510 acceptance, ordered text, mixed paragraphs, whole-plan preflight before output opening/inference, and the unsplittable single-code-point failure. |
| T2 Exact prosody and WAV regressions | pass | Exact engine settings, 12,000-frame sentence joins, 2,400-frame clause joins, zero-frame token-only joins, no trailing gap, accepted phrase continuity, Unicode ellipsis/quotes, PCM-16 WAV, and existing failure cases pass. |
| T3 Application compatibility | pass | 250 Python tests and 200 JavaScript tests pass. JavaScript, Python, and installer syntax checks pass. Existing retry, zero-token, loopback, limits, assembly, manifest, timing, playback, and offline contracts remain green. See `automated-python.txt`, `automated-javascript.txt`, and `syntax-checks.txt`. |
| T4 Real token audit and notation synthesis | pass | `direct-audit.json`: the actual `vesna-kokoro` console script processes 559-, 554-, and 584-token public fixtures into two native-batch pieces with maxima 335, 332, and 286. Output-specific SHA-256 hashes, real PCM joins, and text preservation pass. Three separate timed direct-command WAVs are retained with hashes in `resource-results.json`. |
| T5 Real preparation and timing alignment | pass | `live-preparation.json`: four paragraphs produce four ordered matching timing entries and matching version hashes. Complete MP3 decode passes. Retry reuses paragraph 0 and requests only paragraphs 1–3 through real loopback TTS. |
| T6 Resource boundaries | pass | `resource-results.json`: every notation and repeated boundary run is within 600 seconds, 25,000,000 WAV bytes, and 1,000,000,000 bytes peak RSS. The tightest unpunctuated run uses 963,231,744 bytes, leaving 36,768,256 bytes. Complete live preparation uses 951,549,952 bytes. |
| T7 Evidence and documentation integrity | pass | Five issue #18 evidence tests check fixtures, hashes, native batches, WAV formats, resource bounds, timing alignment, retry reuse, script syntax, and current guides. The issue #15 rejection record remains explicitly historical. |

## Scope and limits

- The 4,000-character input limit, 500-character initial segment limit, 600-second TTS deadlines, 900-second worker lease, 25,000,000-byte WAV limit, and sequential TTS deployment remain unchanged.
- The selected voice identity remains `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`. Previously bounded inputs keep their original model segments, so compatible cached speech stages remain valid. Existing prepared versions are not regenerated.
- A sentence over 500 characters without a usable sentence/clause boundary remains invalid before model loading. A single code point over 510 tokens remains invalid after token measurement because no smaller piece exists.
- No API, database, audio-assembly, playback, offline, comourat, or external-repository change is included.
- Resource evidence covers the recorded public fixtures and sequential execution on the recorded machine. It does not guarantee arbitrary text or concurrent inference.
- No new subjective listening acceptance is claimed. The issue #15 continuity, non-continuous onset, and sentence-gap decisions apply to unchanged bounded-text behavior; token-only splits avoid added digital pauses.
- The deployment guide pins the immutable implementation revision above. Later specification, documentation, evidence, and review commits do not alter that implementation.
