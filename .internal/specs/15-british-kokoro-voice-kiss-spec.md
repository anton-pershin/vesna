## British Kokoro voice

### 1. Requirement analysis

Issue #15 replaces the current American Piper voice with a higher-quality British voice. The open-ended candidate selection is recorded in [the British TTS quality investigation](../investigations/british-tts-quality.md). The user selected full-precision Kokoro v1.0 `bm_george` after listening to matched Joe, Cori, Emma, and George samples. The user judged George much better than Joe, acceptable in voice dynamics, and respectful of punctuation to a certain extent. This qualified listening result does not claim perfect punctuation handling.

Only `anton-pershin/vesna` changes. No comourat or other external-repository change is required. The constitution and its layered architecture remain unchanged. Spec 03 FR8 and AC4 supply the existing evaluation procedure; this spec adds the selected engine and its bounded operating profile.

**R1. Selected British voice**

Use local CPU-only Kokoro v1.0 with the full-precision `kokoro-v1.0.onnx` model and British male voice `bm_george` as the single configured voice for new preparations in the documented development deployment. Use `kokoro-onnx==0.6.1`, `onnxruntime==1.31.1`, `numpy==2.5.5`, `soundfile==0.13.1`, Python 3.12, `lang="en-gb"`, speed 1.0, trimming enabled, sentence-join pause 0.50 seconds, and clause-join pause 0.10 seconds. Use voice identity `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`.

Remove Joe and Piper from the selected installation and configuration examples. Historical evidence and existing prepared versions remain unchanged. Do not regenerate existing items.

**B1. New or retried preparation**

Generate every paragraph through the selected George configuration. Record the new voice identity in the prepared-version manifest. A retry after the voice change must not reuse Joe segments; the existing voice-keyed speech-stage cache already supplies this behavior.

**B2. Existing prepared version**

Keep its audio, manifest, voice identity, downloads, and playback behavior unchanged. The new dependency and deployment configuration must not mutate stored artifacts.

**B3. Accepted continuity and removed tonal requirement**

For the reported article paragraph, keep `didn’t want to actually do something in the world` in one model segment and never end a segment at `something` merely because of a space limit. Preserve all article words in order. The user accepted the revised mid-sentence continuity in the [latest review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7301845154). The same comment removes the question/exclamation tonal requirement from issue #15. Preserve `.`, `?`, and `!` as text, but no further question/exclamation pitch improvement or listening approval is required.

**B4. Accepted non-continuous sentence onset**

Synthesize every complete sentence/clause segment with `continuous=False` and `trim=True`. The user accepted this onset in the [latest review](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7309176834). Preserve original continuous and failed lead-in records only as history; do not restore either approach.

**B5. Natural sentence-join gaps**

Set the configured sentence pause to 0.50 seconds. Pass `sentence_pause=0.0` to each one-sentence Kokoro call and add explicit digital silence between segments instead: exactly 0.50 seconds after sentence-ending punctuation, exactly 0.10 seconds after a forced clause split, and no added join gap after the final segment. Detect sentence marks through closing straight or curly quotes. Preserve the accepted non-continuous onset and no-space segmentation. Publish previous/new audio; the user must accept the new gap before completion.

**R2. Reproducible local engine command**

Add a small Vesna-owned command entry point that accepts a UTF-8 input-file path, WAV-output path, model path, voice-asset path, and voice name. It must call Kokoro with the R1 settings and write non-empty, finite, mono 24,000 Hz PCM-16 WAV. Use the default `Kokoro` CPU session; custom arena, memory-pattern, and thread settings were measured and rejected because they increased peak memory.

Split input into individual sentences. If one sentence exceeds 500 characters, split it at the latest available clause punctuation before that bound; never split at an ordinary space. Reject an over-500-character sentence with no sentence/clause boundary before loading the model. After model loading but before any inference or output creation, phonemize and tokenize every segment and reject any segment over 510 tokens. Thus every accepted non-continuous segment uses one native Kokoro batch and cannot be split internally at a word gap. Load the model once per input paragraph and stream each sentence/clause segment into one output WAV. Chunking must not drop or reorder words. Use `continuous=False` with `trim=True` for every segment. Pass `sentence_pause=0.0` to Kokoro and apply configured join gaps explicitly after each returned segment: 0.50 seconds after `.`, `?`, `!`, or `…`, including through closing quotes; 0.10 seconds after a forced clause boundary; no gap after the final segment. Preserve `.`, `?`, and `!` in their complete sentence context; pause settings control timing only and must not replace one mark with another. Do not add artificial pitch shifts or a synthetic onset lead-in. Regenerate the final George command-adapter samples through this exact implementation so the durable evidence does not confuse earlier candidate selection with the deployed prosody path.

Reject empty input, input longer than 4,000 characters, invalid settings, and engine failures with a non-zero exit status. Do not place source text in process arguments, use a shell, access a network service during synthesis, or expose a public listener.

Retain the existing generic `CommandSpeechEngine`, loopback HTTP adapter, worker client, output validation, and audio assembly. Do not add a second HTTP service or a browser speech path.

**R3. Hash-verified and pinned installation**

Pin all new Python dependencies in `server/uv.lock`. Supply a model installer that downloads only HTTPS assets from immutable or explicitly pinned public locations and verifies SHA-256 before installation. Pin the full-precision ONNX asset at `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a` and voice assets at `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`. Retain the upstream model license and voice information with the installed assets. Do not commit model binaries, credentials, private endpoints, or runtime data.

**R4. Bounded Kokoro deployment**

The documented Kokoro profile must set `VESNA_MAX_PARAGRAPH_CHARS=4000` in the API, worker, and private TTS environments, set the engine command's maximum to 4,000 characters, and bound every non-continuous sentence/clause segment to 500 characters and 510 tokens. A longer sentence without a clause boundary is rejected before model loading. Set both `VESNA_TTS_ENGINE_TIMEOUT` and `VESNA_TTS_OVERALL_TIMEOUT` to 600 seconds. Set `VESNA_WORKER_LEASE_SECONDS=900` so a permitted TTS call cannot outlive the lease. The private TTS endpoint must apply the configured 4,000-character limit rather than only the model's independent 20,000-character upper bound. Retain one worker and one sequential TTS request. Retain the 25,000,000-byte WAV response/output limit.

A real 4,000-character-or-less boundary sample must complete within 600 seconds, produce no more than 25,000,000 bytes, and remain at or below 1,000,000,000 bytes peak RSS. Convert the kernel-reported KiB value explicitly. This is a deployment-profile bound, not a claim that arbitrary input length is safe. The application-code defaults for other engine profiles remain unchanged.

**R5. Durable voice and quality evidence**

Store the matched evaluation in `evidence/british-tts-voice/`. Include at least Cori, Emma, and George as British candidates and Joe as the baseline, identical source paragraphs, all three-run measurements, durable third-run WAV samples, SHA-256 hashes, model identities and settings, dependency versions, generation-time/audio-duration ratios, and maximum peak RSS. Show the 1 GB comparison for every candidate. Link the user's George selection and record the qualified punctuation and dynamics judgement.

Add the real selected-engine boundary result, the bounded unpunctuated-segment result, and real reported-article and Markdown preparation evidence. Retain previous/new audio for the exact mid-sentence pause excerpt, accepted non-continuous onset, and new 0.50-second sentence-gap comparison. Record the user's accepted continuity, accepted onset, removed tonal requirement, and sentence-gap decision explicitly. Identify the Vesna commit, commands, environment, user review link, and explicit pass/fail/blocked/pending outcomes. An unperformed check or missing required sentence-gap listening decision is not a pass.

**R6. Focused compatibility and documentation**

Update the README, server documentation, deployment instructions, environment examples, live-check voice default, dependency locks, and model-installation procedure so a clean checkout installs and runs only George as the documented live voice. Preserve the existing loopback-only security boundary, authentication, preparation states, retry behavior, read-along timings, offline downloads, and target-phone contracts. No constitution, validation-spec, terminology, PWA, API-schema, or database-schema amendment is needed.

### 2. Tests

**T1. Kokoro command unit tests**

Use controlled fake Kokoro objects and temporary files. Verify exact R1 engine arguments, including `continuous=False`, `trim=True`, and engine `sentence_pause=0.0`, UTF-8 input handling, mono PCM-16 output, exact 12,000-frame sentence joins, 2,400-frame clause joins, and no trailing join gap. Verify valid output acceptance, empty and over-4,000-character rejection, invalid speed/pause/limit rejection, missing output, non-finite audio, and non-zero failure behavior. Verify that sentences remain intact, the exact reported `something in the world` phrase is not split, oversized sentences use only clause punctuation, and an over-500-character sentence without a boundary fails before model loading and a 511-token fake segment fails before inference or output creation. Verify that both matched listening texts preserve their words and that `.`, `?`, and `!` remain unchanged. Assert that text is read from the input path and is not added to argv. Cover R1, R2, B1, B3, and the engine side of R4.

**T2. Deployment and dependency contract tests**

Inspect the versioned project and environment examples. Assert the `vesna-kokoro` entry point and locked TTS dependencies; assert the George model/voice paths and voice identity; assert matching 4,000-character API, worker, private-TTS, and engine bounds; assert matching 600-second engine and worker deadlines; assert the 900-second worker lease and unchanged 25,000,000-byte limit; and assert no selected example still invokes Piper or Joe. Assert that clean-checkout instructions select the exact reviewed implementation revision and that the live-runner and Chromium instructions use the same `live-sample` title. Run shell syntax checks for the installer and service definitions. Cover R1–R4 and R6.

**T3. Existing compatibility regression tests**

Run the complete deterministic Python and JavaScript suites and syntax checks. Retain the existing changed-voice retry test, which must regenerate both paragraphs, and the audio assembly tests, which must accept and convert the selected 24 kHz WAV. Run TTS loopback, timeout, response-limit, and failure-injection tests unchanged. Cover B1, B2, R2, and R6.

**T4. Installation and selected-engine checks**

From a clean temporary model directory, run the installer and verify the pinned model, voice assets, license, and voice information hashes. Synthesize the matched George samples through the Vesna entry point and the generic command adapter. Validate the WAV through the existing validator and assemble a controlled multi-paragraph item. Cover R1–R3 and R6.

**T5. Boundary resource check**

Run George on the recorded boundary text with interpreter startup and model loading included. Record wall time, audio duration, ratio, WAV bytes, format, SHA-256, and `/usr/bin/time` maximum RSS. Pass only if wall time is at most 600 seconds, WAV size is at most 25,000,000 bytes, and peak RSS is at most 1,000,000,000 bytes. Repeat the resource measurement on a near-400-character single-batch sentence with no punctuation, and verify that an over-500-character sentence without a boundary is rejected before model loading and a 531-token segment is rejected before inference. Run sequentially with no concurrent TTS. Cover R4 and R5.

**T6. Real local preparation checks**

Using the selected installed model and documented environment, prepare the reported public Substack article and one controlled UTF-8 Markdown document through the real loopback TTS adapter and one worker. Verify the reported phrase in the extracted article, non-empty playable audio, exact paragraph/timing consistency, the selected non-continuous George voice identity, and no public TTS exposure. Include punctuation and Vesna vocabulary in the controlled Markdown check. Cover B1, B3, R5, and R6.

**T7. Listening and evaluation record check**

Confirm that the durable record contains all required candidates, texts, samples, hashes, measurements, memory comparisons, model settings, and the user's George decision. The selected voice must be the one used in T4–T6. A missing listening judgement or a missing/blocked required check prevents completion. Cover R5.

**T8. Accepted continuity and removed tonal requirement**

Retain previous and revised audio for the exact reported article paragraph and the historical statement/question/exclamation set. Verify through unit tests and segmentation records that no ordinary-space split occurs. Record the user's mid-sentence acceptance as pass and the question/exclamation requirement as removed; these items no longer block completion. Cover B3 and R5.

**T9. Accepted non-continuous sentence onset**

Retain original continuous, failed 100 ms lead-in, the exact user-accepted `audio/onset-accepted-then.wav`, and regenerated current onset audio as a separately identified file. Record the user's onset acceptance as pass; no further onset work is required. Cover B4 and R5.

**T10. Sentence-gap review**

Record previous and new exact-paragraph/core audio, exact join-frame unit checks, refreshed direct/generic samples and boundaries, and the full fresh article. Publish the comparison. Record the user's decision explicitly: after acceptance, set the overall and gap listening states to pass; before acceptance, record the gap as pending and keep the PR draft. Cover B5, R2, and R5.

### 3. High-level solution design

The constitution's layered and deployment design remains unchanged. Green marks the configured API/worker boundary and the changed private TTS engine. Presentation, comourat, persistence schemas, artifact contracts, and audio assembly are unchanged.

```mermaid
flowchart TB
  subgraph Presentation["Presentation layer — phone / Chrome PWA"]
    UI["PWA interface<br/>input · library · reader"]
    Player["HTML audio player<br/>read-along · Media Session"]
    SW["Service worker<br/>offline launch · audio byte ranges"]
    Device["Device storage<br/>text · audio · timings · position"]
    UI -->|play / seek| Player
    UI -->|download / save state| Device
    Player -->|offline audio requests| SW
    SW -->|read offline files| Device
    UI -->|offline launch| SW
  end
  subgraph Application["Application layer — HTTPS host"]
    API["Authenticated HTTPS API<br/>4,000-character Kokoro profile"]
    Worker["Preparation worker<br/>600-second bounded TTS call"]
    Integration["Comourat integration<br/>unchanged"]
    Assembly["Audio assembly<br/>unchanged mono 24 kHz MP3"]
    Worker -->|prepare URL content| Integration
    Worker -->|assemble generated audio| Assembly
  end
  subgraph Persistence["Persistence layer — HTTPS host"]
    Records["Server records / job storage<br/>unchanged schemas"]
    Artifacts["Artifact store<br/>voice-keyed segments · versions"]
  end
  subgraph Home["Application layer — home server / no public HTTPS"]
    TTS["Private HTTP TTS service<br/>Kokoro v1.0 · bm_george · en-gb"]
  end
  Worker -->|loopback in M3 / protected private HTTP later| TTS
  TTS -->|generated paragraph WAV| Worker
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
  class API,Worker,TTS changed;
```

The command-level design adds one replaceable engine executable inside the existing TTS service. It does not move text into command arguments or change the worker's paragraph interface.

```mermaid
flowchart LR
  Input["Listening paragraph<br/>UTF-8 · at most 4,000 chars"] --> Adapter["Existing loopback TTS adapter"]
  Adapter -->|input/output file placeholders| Command["Existing CommandSpeechEngine<br/>600-second timeout · 25 MB limit"]
  Command --> CLI["New vesna-kokoro command<br/>non-continuous sentence/clause segments<br/>500-char bound · no space splits"]
  CLI --> Kokoro["kokoro-onnx 0.6.1 · continuous=False · trim=True<br/>engine sentence_pause=0.0<br/>en-gb · speed 1.0"]
  Kokoro --> Join["Explicit joins<br/>0.50 s sentence · 0.10 s clause<br/>none after final segment"]
  Join --> WAV["Mono PCM-16 WAV<br/>24,000 Hz"]
  WAV --> Validate["Existing WAV validation"]
  Validate --> Cache["Existing voice-keyed stage cache<br/>kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"]
  Cache --> Assemble["Existing audio assembly<br/>paragraph timings preserved"]
  classDef changed fill:#c7f9cc,stroke:#16732d,stroke-width:2px;
  class CLI,Kokoro,Join changed;
```

Installation downloads the pinned full-precision model, voice table, Apache-2.0 license, and upstream voice information, verifies their hashes, and installs them outside source control. Deployment examples configure only the worker to call loopback TTS. Existing published artifacts are read-only during this change. New and retried stages use the new voice identity, which invalidates earlier voice-specific cache entries through the existing worker rule.
