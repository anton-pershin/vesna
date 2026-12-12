# Vesna server

This directory contains the authenticated FastAPI application, durable SQLite preparation worker, private filesystem artifact store, FFmpeg/FFprobe audio assembly, loopback-only TTS adapter, and the M2 comourat integration contracts. The browser application is served from `public/`; prepared artifacts and SQLite records are never mounted as static files.

The article path composes `ComouratAdapter` with only comourat's public `PageFetcher`. It does not construct Reddit, arXiv, enrichment, summarization, or LLM collaborators and needs none of their credentials. Markdown parsing is local, produces inert plain paragraphs, preserves the original bytes, and never retrieves linked resources.

## Requirements, installation, and tests

Use Python 3.12 and install FFmpeg and FFprobe as system dependencies. The selected live engine is full-precision Kokoro v1.0 with the British male `bm_george` voice; install its optional locked dependencies and pinned public model as described in `deploy/README.md`.

```sh
UV_PROJECT_ENVIRONMENT=/tmp/vesna-venv uv sync --project server --extra test --extra tts --locked
/tmp/vesna-venv/bin/python -m pytest server/tests
```

Comourat remains pinned to `c9bfb1604a5286d073aaceef1513e0d7496d0e33`. `uv.lock` resolves the complete application, test, and TTS dependency sets. Deterministic tests use fake source/TTS fixtures and controlled loopback listeners only. The real assembly tests require `ffmpeg` and `ffprobe` on `PATH`; they do not use the real TTS model.

## Password setup

Passwords are supplied only to the interactive helper, which uses `getpass` and never accepts a password command argument:

```sh
vesna-password-hash
```

Store the resulting `scrypt$...` value in externally managed configuration for `VESNA_PASSWORD_HASH`. Only the API process needs this hash. Do not commit it, place it in browser assets, or include it in logs/evidence. The helper prints a hash, not the password.

## Processes

Run three separate processes from the same configuration directory:

```sh
vesna-api --host 127.0.0.1 --port 8000
vesna-worker
vesna-tts --host 127.0.0.1 --port 8765
```

`vesna-worker --once` claims at most one durable job, which is useful for controlled checks. Run exactly one worker in the single-machine deployment. Worker concurrency is fixed at one process, one claimed job at a time, and one paragraph synthesis request at a time; do not start additional workers to increase throughput. `vesna-tts` rejects every non-loopback bind address. The TTS engine command uses `{input}` and `{output}` placeholders for a UTF-8 text-file path and WAV-output path. It is split into argv and executed directly without a shell; source text is never placed in process arguments. Configure only the worker with the private TTS URL and expose only the API port through the Quick Tunnel.

The selected `vesna-kokoro` command loads full-precision Kokoro v1.0 once per paragraph and synthesizes `bm_george` with British `en-gb`, speed 1.0, a 0.50-second sentence-join pause, and a 0.10-second clause-join pause. It uses `continuous=False` with `trim=True` on each planned segment, preserving the user-accepted non-continuous onset. The engine receives `sentence_pause=0.0`; Vesna adds explicit digital silence of 0.50 seconds after sentence-ending punctuation and 0.10 seconds after a clause split. A token-forced whitespace or code-point split adds no digital gap, and no gap follows the final segment. If a sentence exceeds 500 characters, the initial splitter uses only clause punctuation; an over-500-character sentence without a sentence/clause boundary is rejected before model loading. After model loading, a segment over Kokoro's 510-token single-batch limit is split recursively at the middle, preferring clause punctuation, then whitespace, then a Unicode code-point boundary. Every resulting nonzero-token piece is measured again, and the whole paragraph is planned before inference or output creation, so native word-gap batching cannot reappear. A single code point over 510 tokens remains invalid because it cannot be split. Segments that produce zero tokens are omitted without inference or join gaps. If every segment in a non-empty paragraph produces zero tokens, the command returns exactly 0.10 seconds of digital silence so the paragraph retains a positive timing interval. The command streams all speakable pieces, or that fixed silence, into one mono 24,000 Hz PCM-16 WAV and accepts at most 4,000 characters overall. The deployment examples also set the API/worker/private-TTS paragraph limit to 4,000, both TTS deadlines to 600 seconds, and the worker lease to 900 seconds. Existing prepared versions and their voice identities are not regenerated. See `evidence/kokoro-token-segmentation/` for real notation-heavy regression and resource results.

Question and exclamation marks stay in their original sentence context. The user removed question/exclamation tonal quality from issue #15 scope; no further pitch tuning is required. The [user accepted the 0.50-second sentence gaps](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568).

The splitter requires whitespace after terminal punctuation. It can split abbreviations such as `Mr.` into separate segments. This is a known limit of the bounded profile.

The API uses the configured `VESNA_PUBLIC_ORIGIN` for strict mutation `Origin` checks. It ignores Host and forwarded headers for security decisions and never constructs artifact URLs from them. A changed Quick Tunnel URL is a new origin and requires a corresponding configuration change and a new sign-in.

## Environment variables

All values are read from the process environment; there is no implicit credential lookup. Defaults shown below are non-secret development defaults.

| Variable | Used by | Meaning / default |
| --- | --- | --- |
| `VESNA_PUBLIC_ORIGIN` | API | **Required for API.** Exact public HTTP(S) origin, without path/query/fragment. Use the temporary HTTPS tunnel origin for remote access. |
| `VESNA_PASSWORD_HASH` | API | **Required for API.** Externally generated stdlib-scrypt hash. |
| `VESNA_DATABASE` | API, worker | SQLite path; default `var/vesna.sqlite3`. |
| `VESNA_ARTIFACT_ROOT` | API, worker | Private artifact directory; default `var/artifacts`; must not be inside the static directory. |
| `VESNA_STATIC_DIR` | API | Optional static-shell override; defaults to repository `public/` when present. |
| `VESNA_BUILD_COMMIT` | API | Public build identifier returned by `/api/build`; default `development`. Set this to the running Git commit for update verification. |
| `VESNA_SESSION_TTL_SECONDS` | API | Server-side session lifetime; default `604800`. |
| `VESNA_UPLOAD_MAX_BYTES` | API | Maximum Markdown file bytes; default `1048576`; the limit is inclusive. |
| `VESNA_REQUEST_MAX_BYTES` | API | Maximum complete mutation request; default `1261568`; must exceed upload limit by at least 4096 bytes. |
| `VESNA_MAX_PARAGRAPHS` | worker | Maximum source paragraphs; default `500`. |
| `VESNA_MAX_PARAGRAPH_CHARS` | API, worker, TTS | Maximum characters per paragraph; application default `20000`. The selected Kokoro environment examples set `4000`; the private TTS endpoint enforces the same configured value. |
| `VESNA_ARTICLE_CONNECT_TIMEOUT` | worker | comourat connection timeout seconds; default `10`. |
| `VESNA_ARTICLE_READ_TIMEOUT` | worker | comourat read timeout seconds; default `30`. |
| `VESNA_ARTICLE_OVERALL_TIMEOUT` | worker | comourat overall deadline seconds; default `60`. |
| `VESNA_TTS_URL` | worker | Private HTTP URL with literal `127.0.0.1` or `::1` and a synthesis path; default `http://127.0.0.1:8765/synthesize`. Hostnames, HTTPS, credentials, and query strings are rejected. |
| `VESNA_TTS_CONNECT_TIMEOUT` | worker | TTS connection timeout seconds; default `2`. |
| `VESNA_TTS_OVERALL_TIMEOUT` | worker | Overall deadline for each sequential TTS request; application default `120`, selected Kokoro profile `600`. |
| `VESNA_TTS_RESPONSE_MAX_BYTES` | worker, TTS | Maximum WAV response/output bytes; default `25000000`. |
| `VESNA_TTS_ENGINE_COMMAND` | TTS | **Required for TTS.** Local argv command containing `{input}` and `{output}` placeholders. The selected profile uses `vesna-kokoro` with the pinned model, `bm_george`, and explicit voice settings. |
| `VESNA_TTS_ENGINE_TIMEOUT` | TTS | Local engine process deadline seconds; application default `120`, selected Kokoro profile `600`. |
| `VESNA_WORKER_POLL_SECONDS` | worker | Idle database poll interval; default `0.25`. |
| `VESNA_WORKER_LEASE_SECONDS` | worker | Renewable transactional claim lease; application default `300`, selected Kokoro profile `900` so it exceeds the 600-second TTS call deadline. |
| `VESNA_VOICE_ID` | worker | Non-secret selected voice/configuration identity recorded in manifests; application default `local-default`. The selected Kokoro profile uses `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`. |
| `VESNA_FFMPEG` | worker | FFmpeg executable/argv; default `ffmpeg`. |
| `VESNA_FFPROBE` | worker | FFprobe executable/argv; default `ffprobe`. |

The API additionally accepts `--host` and `--port`; TTS accepts loopback-only `--host` and `--port`. Keep the database and artifact root outside `public/` and on durable local storage.

## Durability and publication

Schema migrations run at process construction. Accepted items and jobs are committed before the API returns `202`. The worker uses `BEGIN IMMEDIATE` claims and leases, records source and per-paragraph speech stages, and resumes expired claims after interruption. Retries are allowed only for failed items, keep the same item/version candidate, and reuse a stage only when its source, version, paragraph text, voice identity, and artifact hashes match.

Each paragraph WAV is encoded and probed. FFmpeg concatenates the encoded MP3 segments; timings use their encoded durations and are checked against the final FFprobe duration. A manifest binds item, version, voice, text, timings, audio hashes, and paragraph identities. Files are verified in staging and the version directory is atomically renamed before the database ready pointer is committed. Candidate/staging artifacts are never API-visible. Failure leaves any previously published version intact.

The original Markdown, version manifest, listening text, timings, and audio require the same opaque SQLite-backed session. `GET /api/items/{item_id}/versions/{version}/manifest` verifies and returns the ready-version integrity metadata without filesystem paths. Text and timings responses preserve the exact raw JSON artifact bytes covered by the manifest hashes; item-detail responses continue to use parsed documents. Cookies are `Secure`, `HttpOnly`, `SameSite=Strict`, host-only, and invalidated on sign-out. Audio supports full `200`, single-range `206`, unsatisfiable-range `416`, and HEAD responses. Private API/artifact responses use no-store cache headers. An explicit browser download may store these prepared responses in a separate per-item Cache Storage cache; no-store prevents implicit HTTP caching but does not prevent that deliberate Cache Storage publication.

## Item deletion

`DELETE /api/items/{item_id}` requires the same authenticated owner and same-origin mutation checks as other private operations. A SQLite transaction creates a minimal deletion receipt and deletes the item, which cascades to its jobs, stages, and version records. The receipt contains artifact identifiers and timestamps, not titles, URLs, filenames, source text, or audio.

The API and worker share a persistent per-item Linux filesystem lock. The worker revalidates its claim after acquiring the lock, and deletion removes all recorded candidate and published artifacts under that lock before reporting `204`. Late source, TTS, or assembly output cannot republish a deleted item. Unknown items return `404`, a pre-commit failure returns a sanitized `500`, and incomplete post-commit cleanup returns `503` so a repeated request can resume from the pending receipt. Lock files contain no user content and remain in place to preserve lock identity.

## Explicit live checks

Use `deploy/README.md` for the single-machine Kokoro/Quick Tunnel deployment, the `application_live_checks.py` source and artifact runner, the `deploy/browser_live_check.cjs` real-Chromium runner, controlled redirect setup, and target-phone procedures. These checks require explicit external configuration and are never part of deterministic CI.

The M2 protected-fetch and source checks remain separate explicit procedures; they are not run by deterministic tests:

```sh
PYTHONPATH=server/src python server/security_live_checks.py \
  --redirect-base https://httpbin.org/redirect-to \
  --tts-host vesna-test-tts.invalid \
  --output evidence/comourat-integration/live-security-results.json
```

The legacy `source_live_checks.py` still supports the M2 Reddit/arXiv/LLM checks when explicitly invoked with externally supplied credentials. Those collaborators and credentials are not part of the current application composition. Do not interpret deterministic fake-engine tests as live English-speech, voice-evaluation, public-article, tunnel, or target-phone acceptance results.
