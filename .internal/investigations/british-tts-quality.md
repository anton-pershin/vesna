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

Spec 15 defines the implementation. It retains the existing loopback adapter and uses a bounded Vesna Kokoro command with 150-character streaming chunks, a 4,000-character input limit, 600-second TTS deadlines, a 900-second worker lease, and a 25,000,000-byte WAV limit.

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
- Real article and four-paragraph Markdown preparation passed through the generic command adapter and loopback TTS. Both manifests contained George, both MP3 artifacts decoded completely with FFmpeg, and the Quick Tunnel exposed only the API. See `../../evidence/british-tts-voice/live-preparation-results.json`.

#### Tentative or unresolved

- The listening selection covers the unchunked candidate samples. Final command-adapter samples are retained separately so the chunking path is transparent. No new subjective superiority claim is made for those regenerated samples.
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

### Next candidates

- [x] Reproduce C6 through the final locked `vesna-kokoro` entry point and generic command adapter.
- [x] Complete real article and punctuation/Vesna-vocabulary Markdown preparation with verified George manifests.
- [x] Run all deterministic and syntax checks and record the evidence.
- [ ] Integrate the approved implementation. If a later boundary context fails, investigate it without assuming that quantization preserves quality.

### Linked specs

- Spec 03, FR8 and AC4: existing voice-evaluation and real local TTS procedure. This investigation does not revise that spec.
- [Spec 15, British Kokoro voice](../specs/15-british-kokoro-voice-kiss-spec.md): implements the selected George configuration and bounded deployment profile.
