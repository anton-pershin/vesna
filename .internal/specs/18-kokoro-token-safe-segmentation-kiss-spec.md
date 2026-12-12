## Kokoro token-safe segmentation

### 1. Requirement analysis

Issue #18 reports that a valid 135-character notation-heavy paragraph expands to 696 Kokoro tokens and fails preparation. The [British TTS quality investigation](../investigations/british-tts-quality.md), especially E28, explains why the existing 510-token preflight must remain: each `continuous=False`, `trim=True` model call must fit one native Kokoro batch. The fix must split such input instead of rejecting it.

Only `anton-pershin/vesna` changes. No comourat change, constitution amendment, validation-spec amendment, or new terminology is required. This spec supersedes only the spec 15 rule that rejects a segment solely because it exceeds 510 tokens. The 4,000-character paragraph bound, 500-character initial segment bound, and rejection of an over-500-character sentence without a usable clause boundary remain unchanged.

**R1. Token-safe model segmentation**

Retain the existing sentence and clause segmentation first. After loading Kokoro once, phonemize each resulting segment with `en-gb` and tokenize it with `limit=None`. Keep a segment unchanged when it has at most 510 tokens. Recursively split an over-limit segment until every non-empty piece has at most 510 tokens. Select the split nearest the middle of the current piece, using this priority:

1. A clause punctuation boundary from the existing `CLAUSE_END` rule.
2. A whitespace boundary, but only when token overflow makes a split necessary.
3. A boundary between Unicode code points when no clause or whitespace boundary exists.

Do not drop or reorder non-whitespace characters. Whitespace consumed at a split must leave both sides non-empty. Every final piece must be measured again through the same tokenizer path. Complete this token-aware plan for the whole paragraph before inference or output-file creation. A single code point that independently exceeds 510 tokens remains invalid because no smaller text piece exists. Retain spec 17 behavior for zero-token segments: omit them without inference or joins, and emit exactly 0.10 seconds of silence if no speakable piece remains.

**R2. Accepted speech behavior and alignment**

Preserve `continuous=False`, `trim=True`, `lang="en-gb"`, the selected George voice settings, and one model load per paragraph. Text that already satisfies the token limit must produce the same model segments as before. The exact accepted `didn’t want to actually do something in the world` phrase must remain intact. Existing prepared versions and their cached artifacts remain unchanged.

Preserve all listening-text words in order and return one WAV for the original paragraph so the existing worker keeps one paragraph-to-timing entry per listening paragraph. Do not change the worker/API schema, voice identity, audio assembly, playback, or offline contract.

Apply explicit joins as follows:

- 0.50 seconds after sentence-ending punctuation, including through closing quotes.
- 0.10 seconds after a split at clause punctuation.
- No additional digital join gap at a token-forced whitespace or code-point split. This avoids adding a mid-sentence pause that was not in the source. Kokoro's accepted non-continuous onset and trimming remain unchanged.
- No join gap after the final piece.

**B1. Already bounded prose or notation**

A paragraph whose existing sentence/clause segments all fit 510 tokens follows the current path without further splits or changed pauses. Exact 510-token segments remain valid.

**B2. Over-limit text with clause punctuation**

Split at a usable clause boundary nearest the middle, then recurse. A non-final piece ending at that boundary receives the existing 0.10-second clause join. Any remaining over-limit side uses the same priority rules.

**B3. Over-limit text with spaces but no usable clause boundary**

Split at the whitespace nearest the middle, remove only the separating whitespace, and recurse. Add no digital join gap at that token-forced split. Preserve every word in order.

**B4. Over-limit unbroken numeric or notation-heavy text**

Split between Unicode code points at the middle and recurse. Add no digital join gap at that split. Do not reject merely because the original segment exceeds 510 tokens.

**B5. Mixed paragraph**

Apply the rules independently across sentence and clause segments. Preserve sentence joins and map the combined result to the original single paragraph timing.

**R3. Bounded and compatible deployment**

Retain the documented 4,000-character paragraph limit, 600-second engine and worker TTS deadlines, 900-second worker lease, sequential TTS requests, 25,000,000-byte WAV limit, and 1,000,000,000-byte peak-RSS deployment bound. Do not add concurrent inference, a custom ONNX session, continuous synthesis, packing, a synthetic lead-in, or a network dependency.

Real selected-engine checks must cover the public notation fixtures with clause punctuation, spaces, and no separators. Include a minimal public fixture equivalent to the reported 135-character/696-token failure; private article text and item identifiers are not needed. Measure wall time, WAV bytes, audio format and duration, SHA-256, segment token counts, and `/usr/bin/time` peak RSS with startup and model loading included. Repeat the existing normal and unpunctuated boundaries sequentially. A missing or blocked required real check is not a pass.

**R4. Documentation and durable evidence**

Update the server and deployment guides and the British TTS investigation so they describe token-forced splitting rather than rejection. Retain the accepted issue 15 behavior as a constraint. Add a focused `evidence/kokoro-token-segmentation/` record with public inputs, commands, implementation revision, environment, token audits, resource results, paragraph/timing checks, hashes, and explicit pass/fail/blocked outcomes. Do not record credentials, private endpoints, article item identifiers, or runtime secrets.

### 2. Tests

**T1. Token-aware unit segmentation**

Use controlled fake Kokoro tokenizers whose numeric and symbol expansions force segments above 510 tokens. Cover B2 with clause punctuation, B3 with spaces and no clause punctuation, and B4 with an unbroken segment. Assert recursive progress, non-empty pieces, at most 510 measured tokens per model call, the split priority, normalized source-text equality, and no lost or reordered words. Cover B1 and the exact 510-token boundary without additional splits. Cover B5 with an earlier valid sentence and a later over-limit sentence, and prove that all token planning finishes before the first inference or output creation. Cover the single-code-point over-limit failure without inference. Cover R1, B1–B5, and R2.

**T2. Exact prosody and WAV regressions**

Assert the existing engine arguments, 12,000-frame sentence joins, 2,400-frame clause joins, zero-frame token-only joins, no trailing gap, and mono 24,000 Hz PCM-16 output. Verify that token-forced clause, whitespace, and code-point splits receive their specified joins. Retain the exact accepted mid-sentence phrase, matched listening texts, Unicode ellipsis, closing-quote, input-limit, settings, invalid-audio, and command-failure tests. Cover R1–R2 and B1–B5.

**T3. Application compatibility regressions**

Run the complete deterministic Python and JavaScript suites and syntax/deployment checks. Retain TTS loopback, timeout, output-limit, retry, audio-assembly, manifest, timing, playback, and offline tests. Retain spec 17's zero-token omission, fixed-silence, and aligned-article tests alongside token-overflow splitting. Verify that deployment examples retain the selected voice identity and all documented bounds. Cover R2–R3.

**T4. Real token audit and notation synthesis**

With pinned Kokoro v1.0 and `bm_george`, run the direct `vesna-kokoro` command on the public clause, spaced, and unbroken fixtures. Use the 54-character/554-token spaced fixture as the minimal public equivalent of the reported failure. Record original and final segment counts and token maxima. Require every model segment to fit 510 tokens, normalized text equality, correct joins, non-empty finite mono 24,000 Hz PCM-16 WAV, and no trailing join gap. Record the SHA-256 and frame count of the exact direct-command output used for the PCM join audit; a separate internal `synthesize()` call is not a substitute. Include at least one fixture with no spaces or clause punctuation. Cover R1–R3 and B2–B5.

**T5. Real preparation and timing alignment**

Prepare a controlled Markdown item containing a normal paragraph and the notation-heavy fixtures through the real loopback TTS adapter and one worker. Require complete preparation, one listening paragraph and one timing entry per source paragraph, ordered timing entries, matching text/audio/timing version hashes, the selected voice identity, complete FFmpeg decode, and reuse of compatible earlier stages on retry. Do not expose TTS publicly. Cover R2–R3 and B5.

**T6. Resource boundaries**

Measure each real notation fixture and the combined real preparation with startup/model loading included. Require at most 600 seconds per paragraph TTS call, 25,000,000 WAV bytes per paragraph response, and 1,000,000,000 bytes peak RSS for each direct notation run. Repeat the existing 3,999-character normal boundary and 395-character/421-token unpunctuated boundary sequentially with the same limits. Record actual margins; do not infer a guarantee for arbitrary text or concurrent requests. Cover R3.

**T7. Evidence and documentation integrity**

Add deterministic checks that every required public fixture, hash, token audit, resource result, and preparation result exists and satisfies its stated bound. Verify that current documentation no longer says an over-510-token segment is rejected merely for its token count and that it documents the no-gap token-only joins. Record hosted CI separately on the exact final PR head. Cover R3–R4.

### 3. High-level solution design

The constitution's layered architecture remains unchanged. Green marks the private TTS command whose internal segmentation changes. The worker still requests one speech result per paragraph, and existing audio assembly still owns paragraph timing data.

```mermaid
flowchart TB
  subgraph Presentation["Presentation layer — phone / Chrome PWA"]
    UI["PWA interface<br/>unchanged"]
    Player["HTML audio player<br/>unchanged"]
    SW["Service worker<br/>unchanged"]
    Device["Device storage<br/>unchanged"]
    UI -->|play / seek| Player
    UI -->|download / save state| Device
    Player -->|offline audio requests| SW
    SW -->|read offline files| Device
    Device -->|offline launch| UI
  end
  subgraph Application["Application layer — HTTPS host"]
    API["Authenticated HTTPS API<br/>unchanged"]
    Worker["Preparation worker<br/>one request per paragraph"]
    Integration["Comourat integration<br/>unchanged"]
    Assembly["Audio assembly<br/>unchanged paragraph timings"]
    Worker -->|prepare URL content| Integration
    Worker -->|assemble generated audio| Assembly
  end
  subgraph Persistence["Persistence layer — HTTPS host"]
    Records["Server records / job storage<br/>unchanged"]
    Artifacts["Artifact store<br/>compatible voice-keyed cache"]
  end
  subgraph Home["Application layer — home server / no public HTTPS"]
    TTS["Private Kokoro command<br/>token-safe recursive segmentation"]
  end
  Worker -->|loopback in M3 / protected private HTTP later| TTS
  TTS -->|one generated paragraph WAV| Worker
  subgraph External["External dependency and providers"]
    Comourat["comourat library<br/>unchanged"]
    Providers["Content sources<br/>unchanged"]
    Comourat -->|retrieve / search / generate| Providers
  end
  UI -->|HTTPS: submit / status / library / downloads| API
  Player -->|HTTPS: authorized online audio| API
  API -->|save jobs / read library| Records
  API -->|read prepared artifacts| Artifacts
  Worker -->|claim jobs / save stage outputs| Records
  Records -->|stored source / Markdown upload| Worker
  Worker -->|save segments / publish versions| Artifacts
  Integration -->|library calls| Comourat
  classDef changed fill:#c7f9cc,stroke:#16732d,stroke-width:2px;
  class TTS changed;
```

The command adds a token-aware planning stage after the existing character-bounded splitter and before output creation. It retains one loaded engine and streams all resulting pieces into the same paragraph WAV.

```mermaid
flowchart LR
  Input["Listening paragraph<br/>at most 4,000 chars"] --> Existing["Existing sentence/clause splitter<br/>500-char bound"]
  Existing --> Measure["Phonemize + tokenize<br/>limit=None"]
  Measure -->|zero tokens| Omit["Spec 17: omit without inference/join"]
  Measure -->|1–510 tokens| Keep["Keep existing segment"]
  Measure -->|over 510 tokens| Split["Split nearest the middle<br/>clause → whitespace → code point"]
  Split --> Measure
  Keep --> Preflight["Complete whole-paragraph plan<br/>before inference/output"]
  Omit --> Preflight
  Preflight -->|speakable pieces| Kokoro["Kokoro continuous=False · trim=True<br/>one native batch per piece"]
  Preflight -->|no speakable pieces| Silence["Spec 17: 0.10 s fixed silence"]
  Kokoro --> Join["Explicit joins<br/>sentence 0.50 s · clause 0.10 s<br/>token-only 0 s · no trailing gap"]
  Join --> WAV["One mono PCM-16 WAV<br/>per original paragraph"]
  Silence --> WAV
  WAV --> ExistingAssembly["Existing worker and audio assembly<br/>one paragraph timing entry"]
  classDef changed fill:#c7f9cc,stroke:#16732d,stroke-width:2px;
  class Measure,Split,Omit,Preflight,Silence,Join changed;
```

The selected voice identity remains `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`: every previously accepted paragraph follows the same model segmentation and audio path, so compatible cached stages remain valid. Only paragraphs that previously failed the token preflight gain additional model pieces.
