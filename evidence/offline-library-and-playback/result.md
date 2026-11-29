# Offline library and playback result

Status: **automated and controlled Chromium checks pass; target-phone acceptance is blocked**.

## Test identity

- Issue: #13, approved after the investigation recorded in `.internal/investigations/offline-library-and-playback.md`.
- Baseline: `5f14f73abd4027ff8f34e43558f76662a68852e0`.
- Final browser-tested implementation code commit: `4ed9aad2ca11b0412f0cfe57c12b161a4fdc6e95`.
- Controlled browser origin: `http://127.0.0.1:8769` (temporary loopback fixture).
- Spec: `.internal/specs/13-offline-library-and-playback-general-spec.md`.
- Node: `26.8.1`.
- Python: `3.12.13`.
- Chromium: `141.0.7390.37`.
- Controlled live fixture: loopback FastAPI, durable worker, deterministic WAV speech, real FFmpeg assembly, and a prepared public Markdown item.
- Target phone: on 2026-11-29 the maintainer reported passing download/persistence state, offline reopen/playback/resume, interruption, removal, deletion cleanup, and locked-screen checks. The replacement phone run remains pending; fixed origin and visible build are confirmed. See `device-results.md`.

Credentials, cookies, private item identifiers, source content, and the temporary runtime database are not recorded.

## Acceptance record

| Criterion | Result | Evidence |
|---|---|---|
| AC1 Manifest and explicit download | pass in automated/Chromium scope | Server tests cover authentication, ready/unready versions, and tampering. Browser runner explicitly downloads one item and verifies four prepared resources. Persistent-storage denial shows a warning rather than permanent retention. |
| AC2 Atomic failure and storage handling | pass in automated scope | Tests cover interruption, non-200 and malformed/mismatched resources, index/item-cache write failures, insufficient estimated space, staged and published corruption/truncation/empty/unreadable bodies, concurrent replacement, observer failure, removal, reconciliation, and old-cache cleanup failure. Previous publications survive failed replacements. |
| AC3 Offline library and playback | pass in Chromium and core phone scope | Two full Chromium cold restarts pass. The maintainer also reported passing phone close/reopen without password, offline text/playback/controls/highlighting/scrolling, position/speed restoration, and locked-screen playback. No prepared request fails offline in Chromium. |
| AC4 Reconciliation, updates, and removal | pass in automated/Chromium scope; phone removal/deletion pass | Tests cover update availability, replacement, orphan reconciliation, deletion cleanup, and update preservation. Browser removal preserves the server item. The maintainer reported phone removal and deletion cleanup as pass. Replacement remains covered by automated tests but lacks a phone fixture result. |
| AC5 Security and regression | pass | 199 JavaScript tests and 194 Python tests pass. Browser cache inspection finds zero auth, unrelated library, or source responses. Existing probe, authentication, playback, and deletion tests remain green. |
| AC6 Live browser, target phone, and evidence | **blocked** | The controlled real-Chromium run passes. Phone core workflows, interruption, removal, and deletion cleanup pass. The maintainer retained the replacement phone check; its controlled-fixture result is pending. Fixed origin and visible build are confirmed. No incomplete result is claimed as passed. |

## Automated results

- `automated-javascript.txt`: **199 passed, 0 failed**, plus syntax checks for browser, test, probe, and deployment JavaScript.
- `automated-python.txt`: **194 passed, 0 failed**, including two controlled replacement-fixture tests that prove a different same-item ready version and preserved previous artifacts.
- `browser-result.json`: **pass** for the controlled real-item workflow in Chromium 141.
- `ci-results.json`: hosted CI **pass**, run `46048602867`, at earlier head `7256ab1173cd381c4b9af1560ed57a7f342a3d21`. The final PR head check is recorded in the PR discussion.

## Material correction found by live evidence

The first real download failed its text integrity check because the API reserialized JSON artifacts while manifest hashes identified their raw stored bytes. The text and timings endpoints now return the validated raw artifact bytes. A server regression test compares each HTTP response body with the stored file, and the complete browser workflow then passed.

## Independent review

The first review identified four no-pass items: shallow cached-body verification, completion-observer cleanup, refresh/download races, and all-lost recovery. Corrections and regression tests were applied. The same reviewer re-reviewed implementation code commit `4ed9aad2ca11b0412f0cfe57c12b161a4fdc6e95` and reported **no substantive findings**. The phone status remains blocked.

## Decision

The implementation is suitable for code review and maintainer-assisted phone testing. AC6 and overall issue acceptance remain **blocked** until the phone procedure passes. The separate intermittent shell-launch symptom is excluded from issue #13 and does not affect this record.
