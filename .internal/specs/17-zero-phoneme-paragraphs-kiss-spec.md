## Zero-phoneme paragraphs KISS spec

### 1. Requirement analysis

Issue #17 reports that Kokoro raises `ValueError` when an extracted paragraph produces no phonemes or tokens. The private TTS adapter then returns `503`, and preparation stops before later playable paragraphs. Spec 11 requires each non-empty cleaned source line to remain a listening paragraph. Spec 15 requires bounded Kokoro preflight and one native batch per accepted segment. This change preserves both contracts.

Only `anton-pershin/vesna` changes. No comourat change, constitution amendment, new terminology, database migration, API change, or presentation change is required.

**R1. Token-based non-speech detection**

During the existing Kokoro preflight, phonemize and tokenize every sentence/clause segment. Classify a segment as non-speech only when the selected tokenizer returns zero tokens. Do not use a list of punctuation characters or Unicode categories. Never call `Kokoro.create()` for a zero-token segment. Retain the existing rejection of a speakable segment above 510 tokens before inference or output creation.

**R2. Deliberate non-speech audio**

If every segment in a non-empty paragraph produces zero tokens, return a valid mono 24,000 Hz PCM-16 WAV containing exactly 0.10 seconds (2,400 frames) of digital silence. The command must exit successfully without model inference. If a paragraph also contains speakable segments, omit only its zero-token segments, synthesize the remaining segments in their original order, and apply join pauses only between the remaining spoken segments. Empty and whitespace-only input remains invalid.

**R3. Paragraph and timing alignment**

Keep every non-empty listening paragraph, its text, and its sequential identifier unchanged. Continue to make one worker TTS request per paragraph and store one returned WAV per paragraph. Audio assembly must therefore produce one positive, contiguous timing entry per paragraph, including a wholly non-speech paragraph. Later playable paragraphs must still be synthesized, and the prepared item must become ready. Existing prepared versions, retry behavior, voice identity, and artifact schemas remain unchanged.

**R4. Focused compatibility and documentation**

Document the zero-token and fixed-silence behavior in the server documentation. Preserve the selected George voice settings, bounded input behavior, generic command adapter, private TTS failure handling, audio verification, browser timing contract, and offline behavior.

**Expected behavior variants**

- **B1:** A punctuation-only paragraph that produces zero tokens returns the fixed silence WAV and does not call Kokoro inference.
- **B2:** Another formatting fragment, including a zero-width fragment, receives the same handling when its tokenizer result is empty.
- **B3:** A paragraph with both speakable and zero-token segments synthesizes only the speakable segments, without adding a join gap for an omitted segment.
- **B4:** An article with playable paragraphs before and after punctuation-only and other zero-token paragraphs completes with unchanged text, sequential identifiers, matching positive timings, and playable subsequent speech.
- **B5:** Existing invalid-input, oversized-token, inference-failure, and audio-validation behavior remains unchanged.

### 2. Tests

**T1. Wholly non-speech command tests**

Parameterize the Kokoro command test over a closing-punctuation paragraph and a zero-width formatting paragraph. Use a controlled tokenizer that returns no tokens and an engine that fails if inference is called. Assert successful command completion, no inference, and an exact 2,400-frame mono 24,000 Hz PCM-16 WAV whose samples are all zero. Cover R1, R2, B1, and B2.

**T2. Mixed-segment command test**

Use a controlled paragraph containing two speakable sentences separated by a zero-token sentence segment. Make the fake engine reproduce Kokoro's failure if inference receives that segment. Assert that only the two speakable sentences reach inference, their order is preserved, exactly one normal sentence-join gap is written, and no audio or join gap is added for the omitted segment. Cover R1, R2, B3, and B5.

**T3. Complete article preparation regression**

Submit a controlled extracted article through the public API and run the real worker and FFmpeg assembly with a controlled Kokoro engine and tokenizer. Include closing-punctuation and zero-width paragraphs between two playable paragraphs. Assert that the worker requests every paragraph, inference runs only for playable text, the item becomes ready, published text and identifiers are unchanged, every timing has positive duration, timings are contiguous and cover the final audio, and the later paragraph is synthesized. Cover R2, R3, B1, B2, and B4.

**T4. Existing regression coverage**

Run all Python tests, JavaScript tests, syntax checks, and deployment syntax checks. Existing tests must continue to cover empty-input rejection, the 510-token upper bound, inference and adapter failures, real audio verification, timing validation, and read-along playback. Cover R4 and B5.

### 3. High-level solution design

The constitution's layered architecture remains unchanged. Green marks the changed private TTS engine. The worker, artifact contracts, audio assembly, API, and presentation remain unchanged.

```mermaid
flowchart TB
  subgraph Presentation["Presentation layer — phone / Chrome PWA"]
    UI["PWA interface<br/>unchanged"]
    Player["HTML audio player<br/>unchanged read-along"]
    Device["Device storage<br/>unchanged offline artifacts"]
    UI -->|play / seek| Player
    UI -->|download / save state| Device
  end
  subgraph Application["Application layer — HTTPS host"]
    API["Authenticated HTTPS API<br/>unchanged"]
    Worker["Preparation worker<br/>one TTS request per paragraph"]
    Integration["Comourat integration<br/>unchanged"]
    Assembly["Audio assembly<br/>unchanged positive timings"]
    Worker -->|prepare URL content| Integration
    Worker -->|assemble generated audio| Assembly
  end
  subgraph Persistence["Persistence layer — HTTPS host"]
    Records["Server records / job storage<br/>unchanged schemas"]
    Artifacts["Artifact store<br/>one WAV per paragraph"]
  end
  subgraph Home["Application layer — home server"]
    TTS["Private Kokoro TTS service<br/>zero-token filtering · fixed silence"]
  end
  Worker -->|protected private HTTP| TTS
  TTS -->|speech or fixed-silence WAV| Worker
  UI -->|HTTPS| API
  API --> Records
  API --> Artifacts
  Worker --> Records
  Worker --> Artifacts
  classDef changed fill:#d9fdd3,stroke:#248a24,stroke-width:3px
  class TTS changed
```

Keep the change inside the existing Vesna-owned Kokoro command. Preflight already loads the selected engine and tokenizes every segment, so it is the narrowest boundary that can detect both punctuation-only and other zero-token content without guessing from source characters.

```mermaid
flowchart LR
  Input["Non-empty listening paragraph"] --> Segments["Existing sentence/clause segments"]
  Segments --> Preflight["Existing phonemize and tokenize preflight"]
  Preflight --> Decision{"Tokens present?"}
  Decision -->|yes, at most 510| Speakable["Retain ordered speakable segment"]
  Decision -->|no| Omit["Changed: omit segment from inference"]
  Speakable --> Any{"Any speakable segments?"}
  Omit --> Any
  Any -->|yes| Speech["Existing Kokoro inference<br/>joins between spoken segments only"]
  Any -->|no| Silence["Changed: 0.10 s digital silence<br/>2,400 frames · 24 kHz · mono PCM-16"]
  Speech --> WAV["One valid paragraph WAV"]
  Silence --> WAV
  WAV --> Assembly["Existing worker and audio assembly<br/>text and timings stay aligned"]
  classDef changed fill:#d9fdd3,stroke:#248a24,stroke-width:3px
  class Omit,Silence changed
```

#### Modification summary

| File | Action |
|------|--------|
| `.internal/specs/17-zero-phoneme-paragraphs-kiss-spec.md` | New: define token-based non-speech handling and regression coverage. |
| `server/src/vesna/kokoro_main.py` | Modified: omit zero-token segments and emit fixed silence for a wholly non-speech paragraph. |
| `server/tests/test_kokoro_main.py` | Modified: cover punctuation-only, zero-width, mixed-segment, and complete article preparation behavior. |
| `server/README.md` | Modified: document the non-speech audio contract. |
