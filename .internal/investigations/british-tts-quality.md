# British TTS quality investigation

**Status**: active

### Objective

Select and deploy a locally hosted British English voice with better punctuation response and voice dynamics than Piper `en_US-joe-medium`, subject to the approved conditions on issue #15 and the voice-selection requirements in spec 03 FR8 and AC4.

### Current constraints

- Peak resident memory must not exceed 1 GB on the TTS machine. The implementation uses the conservative decimal boundary of 1,000,000,000 bytes.
- One British voice replaces Joe for new prepared versions. Existing versions remain unchanged.
- Compare at least two British candidates on identical paragraphs. Retain audio, SHA-256 hashes, generation time, audio duration, generation-time/audio-duration ratio, and peak RSS.
- A user listening selection is required. Acoustic metrics do not replace it.
- The selected deployment must have explicit input, time, memory, output-size, and worker-lease bounds.

### Current state

The historical baseline is Piper `en_US-joe-medium` with `piper-tts==1.8.0`. Earlier M3 evidence reports a median generation-time/audio-duration ratio of 0.1152 and maximum peak RSS of 251,008 KiB. The earlier comparison did not include British voices or another engine.

The user selected **full-precision Kokoro v1.0 `bm_george`** on 2026-11-30. The [selection comment](https://github.com/anton-pershin/vesna/issues/15#issuecomment-7279938249) says George is much better than Joe, respects punctuation to a certain extent, and has acceptable voice dynamics. This is a qualified acceptance, not a claim of perfect punctuation handling.

Spec 15 defines the implementation. The initial revision used 150-character streaming chunks. A [PR review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7298671390) then identified a reproducible ordinary-space split between `something` and `in`, plus unacceptable question/exclamation prosody. An intermediate revision used `continuous=True` on individual sentence/clause segments; the active non-continuous candidate is described below. It keeps the 4,000-character input limit, 600-second TTS deadlines, 900-second worker lease, and 25,000,000-byte WAV limit. Its voice identity is `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`, so old cached segments are not reused.

The [next user review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7301845154) accepted mid-sentence continuity and removed question/exclamation tonal quality from scope. It reported sentence-onset clipping. A 100 ms lead-in was tested but the [user heard no difference](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7303509467), so it was removed. The active candidate instead uses `continuous=False` with `trim=True` per complete sentence/clause segment. The [user accepted that onset](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7309176834) and requested longer sentence gaps. The current revision adds explicit 0.50-second sentence joins and 0.10-second clause joins with no trailing join gap. The [user accepted the resulting version](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568).

Issue #18 exposes a separate deterministic limit in that accepted revision: a 135-character notation-heavy segment produces 696 tokens and is rejected by E28's preflight. Spec 18 retains one-native-batch safety but replaces that token-only rejection with recursive clause, whitespace, and code-point splitting. Previously accepted segments remain unchanged. Token-only whitespace and code-point splits receive no added digital gap so the fix does not introduce an avoidable mid-sentence pause.

### Contexts

| ID | Solution implementation | Validation setup | Runtime and environment | Baseline |
|----|-------------------------|------------------|-------------------------|----------|
| C1 | Original command-based TTS adapter; no application changes | Three sequential runs per candidate and text set; startup and model loading included | Python 3.12.13, Linux x86_64, Intel Core i7-8550U, CPU-only ONNX Runtime 1.31.1 | Existing M3 Joe measurements plus fresh matched runs |
| C2 | Unchunked full-precision George | 3,999-character boundary text; default Kokoro session | Same as C1 | C1 George short samples |
| C3 | Full-precision George; 400-character streaming chunks | Same boundary text; default Kokoro session | Same as C1 | C2 |
| C4 | Full-precision George; 400-character streaming chunks | Same boundary text; four intra-op threads, one inter-op thread, CPU arena and memory pattern disabled | Same as C1 | C3 |
| C5 | Full-precision George; 250-character streaming chunks | Same boundary text; default Kokoro session | Same as C1 | C3 |
| C6 | Full-precision George; 150-character streaming chunks | Same boundary text; default Kokoro session | Same as C1 | C5 |
| C7 | Final locked `vesna-kokoro`; 150-character streaming chunks | Boundary text, final command samples, and real article/Markdown loopback preparation | Python 3.12.13; locked NumPy 2.5.5; same hardware as C1; Quick Tunnel HTTPS to API only | C6 |
| C8 | Prosody review: current/native/sentence/continuous/sentence-continuous variants | Exact reported excerpt, intonation set, normal boundary, and unpunctuated long sentence | Same as C7 | C7 |
| C9 | Misaki British G2P with Kokoro | Short intonation and reported excerpt; spaCy non-transformer model | Same hardware; Misaki 0.9.4 plus its PyTorch/CUDA dependency set | C8 |
| C10 | Final no-packing continuous sentence/clause command | Exact reported paragraph, intonation, matched samples, normal boundary, and 495-character unpunctuated segment | Same as C7 | C8 |
| C11 | C10 plus 100 ms digital-silence lead-in per segment | Exact `Then we go home.` onset, refreshed matched samples and boundaries, full article | Same as C7 | C10 |
| C12 | Non-continuous `trim=True` per sentence/clause segment; no synthetic lead-in | Exact onset, matched samples, normal and unpunctuated boundaries, full article | Same as C7 | C11 |
| C13 | C12 plus explicit 0.50-second sentence joins and 0.10-second clause joins | Exact join PCM tests, previous/new gap samples, refreshed boundaries, full article | Same as C7 | C12 |
| C14 | Spec 18 token-safe recursive segmentation | Public clause, spaced, and unbroken numeric/notation fixtures; pinned tokenizer audit before implementation | Python 3.12.13; locked Kokoro 0.6.1; same hardware as C1 | C13 |

### Current understanding

#### Supported by evidence

- The existing adapter accepts a local engine command with input/output placeholders, so an engine change does not require an HTTP or worker contract redesign.
- Kokoro v1.0 supplies four female and four male British voices and Apache-2.0 model weights.
- Piper supplies British voices; Cori high is a public-domain LibriVox voice trained from about 24 hours of recordings.
- All 24 matched candidate runs completed and produced mono 16-bit PCM WAV. Every short-sample configuration remained below 1 GB peak RSS.
- The worker includes `voice_id` in the speech-stage input hash and metadata, so changing voices invalidates cached segments and prevents mixed-voice retries.
- FFmpeg assembly already converts inputs to mono 24 kHz MP3, so both Piper's 22,050 Hz and Kokoro's 24,000 Hz outputs fit the current assembly path.
- Unchunked, 400-character, and 250-character long-input configurations failed the decimal 1 GB limit. The custom ONNX session also failed and was slower than the default 400-character run.
- The final locked Vesna entry point reproduced the boundary pass: 156.52 seconds, 12,805,640 WAV bytes, and 872,852 KiB (893,800,448 bytes) peak RSS, leaving 106,199,552 bytes below decimal 1 GB.
- The original 150-character implementation split the exact reported paragraph after `something`, with the next call starting at `in the world`. This confirms the reported seam location.
- Whole-text continuous synthesis and a 3,994-character unpunctuated continuous sentence exceeded 1 GB. Misaki also exceeded 1 GB on short inputs and added large PyTorch/CUDA dependencies. Both paths were rejected.
- Packing sentences into 500-character continuous segments reached 1,114,440 KiB on the reported paragraph and was rejected. One continuous call per sentence avoided that growth in the measured samples.
- The final no-packing command passes the normal boundary in 237.19 seconds at 684,980 KiB (701,419,520 bytes), and a 495-character unpunctuated sentence in 34.09 seconds at 901,932 KiB (923,578,368 bytes). An over-500-character sentence without a boundary fails before model loading.
- The 100 ms lead-in technically moved first activity to 0.100 seconds but failed user listening and was removed. The non-continuous production candidate has first active audio at 0.030 seconds and reference `/ð/` timing at 0.0867 seconds. The current C13 sequential boundaries pass at 254.43 seconds and 684,456 KiB (700,882,944 bytes) for normal text, and 25.77 seconds and 948,100 KiB (970,854,400 bytes) for the 395-character, 421-token unpunctuated sample. The 531-token sample is rejected before inference. Earlier C12 measurements remain historical experiment records, not current boundaries.
- A pinned-tokenizer audit selected compact public issue #18 fixtures: 54 spaced digits produce 554 tokens, 59 clause-separated digits produce 559 tokens, and 55 unbroken digits/plus signs produce 584 tokens. The implemented recursive planner produces two safe pieces for each fixture, with maxima of 332, 335, and 286 tokens respectively.
- Real C14 synthesis passes exact PCM joins and all resource limits. After integration with spec 17, the three notation runs take 15.36–18.43 seconds and use 939,986,944–954,281,984 bytes peak RSS. The normal boundary remains 50 unchanged segments with maximum 100 tokens; the 395-synthesized-character unpunctuated boundary remains one unchanged 421-token segment. Its integrated peak RSS is 963,231,744 bytes, leaving 36,768,256 bytes below decimal 1 GB. Detailed evidence is in `../../evidence/kokoro-token-segmentation/`.
- The real four-paragraph loopback preparation preserves four ordered paragraph/timing entries and completes MP3 decoding. A controlled retry reuses the completed ordinary paragraph and requests only the three notation paragraphs. The integrated check peaks at 951,549,952 bytes and stops its controlled listener.

#### Tentative or unresolved

- The listening selection covers the unchunked candidate samples. Final command-adapter samples are retained separately so the chunking path is transparent. No new subjective superiority claim is made for those regenerated samples.
- Mid-sentence continuity, non-continuous onset, and the 0.50-second sentence gaps are accepted; question/exclamation tonal quality is removed. No listening decision remains pending.
- The 1 GB result applies to the recorded boundary text and sequential execution, not to arbitrary text or concurrent requests.
- No new target-phone or Chromium device result is claimed for this engine-only change. Existing deterministic playback and assembly regressions passed.

### Experiments and decisions

| ID | Idea or question | Context | Result and evidence links | Decision and rationale |
|----|------------------|---------|---------------------------|------------------------|
| E1 | Inspect existing TTS boundary and M3 evaluation | C1 | Spec 03 FR8/AC4 and existing voice-evaluation record | Reuse the command boundary and measurement procedure. Add a punctuation-focused text set because the old set has only full stops. |
| E2 | Measure Joe, Cori, Kokoro Emma, and Kokoro George on both text sets | C1 | `../../evidence/british-tts-voice/voice-evaluation.json`; 24 successful runs; durable third-run WAVs and hashes in `../../evidence/british-tts-voice/audio/` | All short-sample configurations satisfy the 1 GB limit. Advance Cori, Emma, and George to user listening selection; Joe remains the baseline. |
| E3 | Check prepared-version and retry compatibility | C1 | `server/src/vesna/worker.py` speech-stage input hash and metadata include `voice_id`; assembly resamples to mono 24 kHz | Keep the API, persistence, and audio-assembly contracts unchanged. Change only engine packaging, command adapter, deployment identity, and evaluation evidence. |
| E4 | Compare observed short-sample operating cost | C1 | Core median ratios: Joe 0.2684, Cori 0.8694, Emma 0.9974, George 0.9463. Maximum RSS across both texts: Joe 255,408 KiB, Cori 318,772 KiB, Emma 931,404 KiB, George 921,896 KiB. | Prefer full-precision Kokoro for the listening decision because quality is the objective. Do not select a quantized variant without a new listening comparison. |
| E5 | Obtain the user listening selection | C1 | [User selection](https://github.com/anton-pershin/vesna/issues/15#issuecomment-7279938249): George preferred, much better than Joe, punctuation respected to a certain extent, acceptable dynamics | Select George. Record the qualified judgement exactly. |
| E6 | Test an unchunked near-4,000-character paragraph | C2 | 180.40 seconds; 11,726,922 WAV bytes; 1,432,284 KiB peak RSS | Reject: 1,466,658,816 bytes exceeds 1 GB despite acceptable time and output size. |
| E7 | Reduce activation size with 400-character streaming chunks | C3 | 132.79 seconds; 11,606,022 WAV bytes; 979,768 KiB peak RSS | Reject: 1,003,282,432 bytes slightly exceeds decimal 1 GB. |
| E8 | Test custom ONNX allocation and thread settings | C4 | 192.91 seconds; 11,606,022 WAV bytes; 1,330,604 KiB peak RSS | Reject: memory increased and generation was slower. Retain the default Kokoro session. |
| E9 | Test 250-character streaming chunks | C5 | 165.78 seconds; 12,519,690 WAV bytes; 981,420 KiB peak RSS | Reject: 1,004,974,080 bytes exceeds decimal 1 GB. |
| E10 | Test 150-character streaming chunks | C6 | 169.91 seconds; 266.804583 audio seconds; 12,806,664 WAV bytes; 872,604 KiB peak RSS; input SHA-256 `9f774fb05a923772cd49141c9f2775cbd4b9674ba31aad11c22b700c1092e69a`; output SHA-256 `bb7bdf4ad8fd8c24153ea1c94425e5b312e2cb14d38f36cec4ec4f481a352aeb` | Select for final verification: 893,546,496 bytes passes 1 GB with 106,453,504 bytes margin; time and WAV limits also pass. |
| E11 | Reproduce the boundary through the final locked entry point | C7 | `../../evidence/british-tts-voice/boundary-evaluation.json`: 156.52 seconds; 266.783250 audio seconds; 12,805,640 WAV bytes; 893,800,448 bytes peak RSS; output SHA-256 `f5b2eb89ecf995c61bb8b9141a13c8c2497a0b1d05ce8444adc8c65a08241d6e` | Pass all resource bounds. Keep the default session and 150-character streaming design. |
| E12 | Verify real selected-engine preparation | C7 | `../../evidence/british-tts-voice/live-preparation-results.json`: article and four-paragraph Markdown pass; five loopback TTS requests; verified George manifests; complete FFmpeg MP3 decode; no public TTS route | The selected engine works through the existing adapter and worker without schema or API redesign. |
| E13 | Close the matched-sample adapter gap from pre-commit review | C7 | `../../evidence/british-tts-voice/command-adapter-evaluation.json`: both matched texts pass through direct `vesna-kokoro` and real `CommandSpeechEngine`; generic core/punctuation outputs and hashes retained separately | Both required paths are now measured directly. Do not substitute different live texts for the matched-sample requirement. |
| E14 | Locate the reported mid-sentence pause | C8 | The exact 778-character paragraph was split into six chunks; chunk 2 ended at `something`, chunk 3 began at `in the world` | Ordinary-space synthesis calls directly explain the defect. |
| E15 | Compare current, native, sentence, continuous, and sentence-continuous short variants | C8 | All ten short runs completed below 1 GB; sentence variants used less memory than whole-text native/continuous | Retain sentence and continuous candidates for long-boundary tests; do not infer tone from silence detection. |
| E16 | Test upstream-recommended Misaki British G2P | C9 | Intonation 1,284,316 KiB; reported excerpt 1,602,448 KiB; large PyTorch/CUDA dependencies | Reject: violates the 1 GB requirement. |
| E17 | Test whole-text continuous synthesis on the normal boundary | C8 | 322.32 seconds; 1,377,600 KiB | Reject: 1,410,662,400 bytes exceeds 1 GB. |
| E18 | Test continuous synthesis on a 3,994-character sentence without punctuation | C8 | 362.66 seconds; 1,403,972 KiB | Reject: 1,437,667,328 bytes exceeds 1 GB. A separate segment bound is required. |
| E19 | Measure a bounded unpunctuated continuous segment | C8 | 495 characters; 48.57 seconds; 902,280 KiB | A 500-character segment bound passed this experiment at 923,934,720 bytes; retain for final production verification. |
| E20 | Test packed 500-character continuous segments | C10 | Reported paragraph reached 1,114,440 KiB; matched samples also used more memory than sentence-level calls | Reject packing. Use one continuous call per sentence, with clause splitting only when required. |
| E21 | Verify final no-packing production command | C10 | Reported paragraph 788,376 KiB; normal boundary 237.19 seconds and 684,980 KiB; 495-character segment 34.09 seconds and 901,932 KiB; overlong unpunctuated input rejected before synthesis | Resource and segmentation checks pass. Keep the new voice identity and publish previous/revised listening samples. |
| E22 | Run the full reported article through the real service | C10 | `../../evidence/british-tts-voice/live-preparation-continuous.json`: 31 Substack paragraphs plus four Markdown paragraphs, 35 successful loopback requests, continuous-voice manifests, complete MP3 decodes | Historical continuous run passed. Preserve it separately while testing onset protection. |
| E23 | Diagnose sentence-onset clipping | C11 | Continuous `/ð/` timing 0.000–0.050 seconds; non-continuous trimmed reference first phoneme 0.0867 seconds; first active continuous frame 0.0 | The phoneme was present but unprotected at sample zero. Prepend silence rather than replacing model audio or abandoning accepted continuous synthesis. |
| E24 | Verify the 100 ms lead-in in production | C11 | Fixed onset first active frame 0.100 seconds; 2,400 zero PCM frames; fixed sample exactly 100 ms longer; refreshed normal boundary 373.76 seconds and 679,600 KiB; 495-character segment 56.08 seconds and 896,992 KiB | Technical checks passed, but the subsequent user listening result rejected this approach. |
| E25 | Run full article with onset lead-in | C11 | `../../evidence/british-tts-voice/live-preparation-onset100.json` and `audio/review-onset100-article.mp3`: fresh onset100 manifests and complete MP3 decode | Preserve as failed-listening history under its own identity and audio path. |
| E26 | Reject the lead-in and change generation mode | C12 | [User feedback](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7303509467): no audible difference, model onset still clipped. Non-continuous production first active frame 0.030 seconds; reference `/ð/` start 0.0867 seconds | Remove the lead-in and use `continuous=False`, `trim=True` per sentence/clause. Do not claim a fix before user listening. |
| E27 | Verify final non-continuous sequential resources | C12 | Normal boundary 187.17 seconds, 13,011,826 WAV bytes, 679,356 KiB; 395-character/421-token segment 18.75 seconds, 1,215,532 bytes, 942,916 KiB; matched direct/generic samples pass | All resource checks pass without concurrent TTS. |
| E28 | Prevent hidden native word-gap batches | C12 | Token audit: article max 284, normal boundary max 100, valid unpunctuated segment 421. A 495-character unpunctuated segment had 531 tokens and would split internally. | Add a 510-token preflight before inference/output. Retain `noncontinuous-batch-check.json`; reject the 531-token case. Focused command coverage is now 27 tests including exact-510 acceptance and later-segment rejection. |
| E29 | Resume accepted-onset article after external tunnel failure | C12 | `../../evidence/british-tts-voice/live-preparation-noncontinuous.json` and `audio/review-noncontinuous-article.mp3`: tunnel 530 after 20 requests; same two items resumed without duplicates, remaining 15 completed; non-continuous manifests and complete MP3 decodes | Historical accepted-onset run passed and is preserved separately. |
| E30 | Accept non-continuous onset and request longer sentence gaps | C13 | [User feedback](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7309176834): onset sounds good; sentence gaps are shorter than natural within-sentence pauses | Mark onset pass. Test 0.50-second sentence joins while preserving 0.10-second clause joins. |
| E31 | Implement and verify explicit join gaps | C13 | Engine `sentence_pause=0.0`; exact 12,000-frame sentence joins, 2,400-frame clause joins, no trailing join; Unicode ellipsis segmentation and closing-quote handling tested; 29 focused command tests pass | Technical gap behavior passes, including exact clause PCM and ellipsis regression coverage. |
| E32 | Run fresh gap500 article and final boundaries | C13 | `../../evidence/british-tts-voice/live-preparation-results.json`: 31 article paragraphs plus four Markdown paragraphs, 35 requests, fresh gap500 manifests, complete MP3 decodes; article 6,344,493 bytes, Markdown 266,349 bytes. Final normal boundary 254.43 seconds/684,456 KiB; valid unpunctuated segment 25.77 seconds/948,100 KiB | T6 and resource checks pass on fresh current evidence. |
| E33 | Preserve accepted onset and correct gap review coverage | C13 | Exact accepted WAV retained as `audio/onset-accepted-then.wav` with SHA-256 `d1d41ec2…`; regenerated current onset is separate. Ellipsis joins and exact clause PCM were added after focused review. | Do not transfer sample-specific acceptance to regenerated audio. Initial review no-pass items resolved. |
| E34 | Close follow-up gap review findings | C13 | Current understanding now reports C13 boundaries of 254.43 seconds/700,882,944 bytes and 25.77 seconds/970,854,400 bytes. Direct unquoted, straight-quote, and curly-quote Unicode ellipsis joins pass; 234 Python tests pass. | Follow-up no-pass and advisory items resolved. Obtain CI on the new exact head. |
| E35 | Record user acceptance of sentence gaps | C13 | [User acceptance](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568): "This version is great! Accepted!" | Mark overall prosody review and all three listening states pass. Retain the accepted audio and exact technical evidence; no further listening experiment is required. |
| E36 | Reproduce issue #18 with compact public fixtures | C14 | Pinned tokenizer counts: spaced 54 chars/554 tokens; clauses 59 chars/559 tokens; unbroken 55 chars/584 tokens | Use these inputs for deterministic and real selected-engine regression coverage. Preserve the E28 one-native-batch check but split instead of reject. |
| E37 | Verify token-safe synthesis and resource margins | C14 | `../../evidence/kokoro-token-segmentation/direct-audit.json` and `resource-results.json`: all three fixtures split into two measured native batches; exact clause/zero token-only joins pass; every notation and repeated boundary run meets time, WAV, and RSS limits | Select the recursive middle-split design. Retain no-gap token-only joins and the existing voice identity because bounded inputs keep identical model segments. |
| E38 | Verify real preparation alignment and retry reuse | C14 | `../../evidence/kokoro-token-segmentation/live-preparation.json`: four paragraphs/four timings, matching version hashes, complete MP3 decode, controlled failure before paragraph 1, retry reuses paragraph 0 and generates paragraphs 1–3 | Keep the existing worker/API/assembly contracts unchanged. No external dependency or schema change is needed. |
| E39 | Run issue #18 deterministic compatibility checks | C14 | Initial pre-review run: 245 Python tests and 200 JavaScript tests passed; syntax/deployment checks passed. E40 refreshes the current Python log | Retain the implementation for draft review. Hosted CI remains a separate exact-head check. |
| E40 | Close direct-command evidence review | C14 | The initial audit called `synthesize()` internally. The revised audit executes the actual `vesna-kokoro` console script with only the engine constructor instrumented, and records each exact output's SHA-256/frame count, normalized text equality, and PCM joins. Output-open ordering and a `+` unit case were added. The pre-merge review revision passed 246 Python tests | Resolve the review no-pass and both advisory items. Production segmentation is unchanged; repeat CI on the new PR head. |
| E41 | Integrate spec 17 and repeat final verification | C14 | Merged `origin/main` zero-token omission/fixed-silence behavior into token planning without force-push. Commit `989d433` passes the actual-console and real-preparation checks, refreshed resource limits, 250 Python tests, and 200 JavaScript tests; `automated-python.txt` records the final local suite | Keep both zero-token and token-overflow behavior. Update the deployment pin to the integrated implementation and obtain CI on the final PR head. |

### Next candidates

- [x] Reproduce C6 through the final locked `vesna-kokoro` entry point and generic command adapter.
- [x] Complete real article and punctuation/Vesna-vocabulary Markdown preparation with verified George manifests.
- [x] Run all deterministic and syntax checks and record the evidence.
- [x] Replace ordinary-space chunks with bounded continuous sentence/clause synthesis and repeat resource boundaries.
- [x] Obtain the user's listening decision on the 0.50-second sentence gaps. The user accepted this version on 2026-12-01.
- [x] Implement spec 18 token-safe segmentation and run deterministic regressions.
- [x] Measure the public notation fixtures and real preparation/resource boundaries on the selected engine.

### Linked specs

- Spec 03, FR8 and AC4: existing voice-evaluation and real local TTS procedure. This investigation does not revise that spec.
- [Spec 15, British Kokoro voice](../specs/15-british-kokoro-voice-kiss-spec.md): implements the selected George configuration and bounded deployment profile.
- [Spec 18, Kokoro token-safe segmentation](../specs/18-kokoro-token-safe-segmentation-kiss-spec.md): preserves spec 15's native-batch and accepted prosody constraints while splitting notation-heavy token overflow. Its final branch integrates spec 17 zero-token omission and fixed silence.
