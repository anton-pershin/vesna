# Target-phone results

Status: **blocked — replacement preservation failed on the phone; the corrected implementation awaits a phone retest. All other phone checks pass**.

## Device and implementation identity

- Device: Huawei Pura 80 Pro used for the earlier milestones.
- Operating system: `Android 12; LMR-LX9 Build/HUAWEILMR-L29; 31; REL`.
- Chrome: `138.0.7204.157`.
- The maintainer confirmed on 2026-11-29 that both versions were unchanged from the earlier runs.
- Procedure target and browser-tested implementation code: `c4026b46932755d7531e90ccb43ed48ac6aaa5b9`.
- Fixed HTTPS origin: `https://identifies-gap-diamonds-recognised.trycloudflare.com`; confirmed by the maintainer on 2026-11-29.
- Visible online build during the initial phone tests: `c4026b4`; confirmed by the maintainer on 2026-11-29.
- Visible build for the failed replacement phone run: `312b302`; confirmed by the maintainer on 2026-11-30.
- The removed intermittent failure to load the shell is not part of this record.

## Baseline

- Baseline online commit: `5f14f73a`.
- Baseline offline observation: the public shell opened and showed the password field, `Failed to fetch`, and the `M4` fallback. No offline library existed.

## Final implementation checks

| Check | Result | Observation |
|---|---|---|
| Operating-system and Chrome versions recorded for final procedure | pass | Maintainer reported on 2026-11-29 that both versions were the same as before; exact values are recorded above. |
| Explicit per-item download and persistent-storage state | pass | Maintainer reported that this worked well. The exact granted/denied persistence value was not separately reported. |
| Network-disabled close and reopen without password | pass | Maintainer reported that this worked well. |
| Offline text, playback, seek, paragraphs, speed, highlighting, and scrolling | pass | Maintainer reported that this worked well. |
| Offline position and speed restoration | pass | Maintainer reported that this worked well. |
| Interrupted download recovery | pass | Maintainer explicitly reported 6A as pass on 2026-11-29 after the separated procedure. |
| Replacement preservation | **fail on original implementation; fix retest pending** | On 2026-11-30, with public test item `6b-replacement-check` (161 paragraphs, about 60 minutes, 28.8 MB), the original download and update offer worked. After the update was interrupted, same-session reopening showed `Failed to fetch` with no listening text or audio. Both server versions remained intact. The cause was the online-only item-detail path. The corrected same-session offline fallback passes controller and real-Chromium tests; phone confirmation is pending. |
| Device-download removal with server-item preservation | pass | Maintainer explicitly reported 7 as pass on 2026-11-29 after the exact button-location procedure. |
| Server deletion with local download/playback cleanup | pass | Maintainer explicitly reported 8 as pass on 2026-11-29 after the disposable-item procedure. |
| Locked-screen offline playback and exposed media controls | pass | Maintainer reported that this worked well. Any unavailable platform controls remain outside a success claim. |
| Advisory: offline launch-to-library latency and approximate audio size | not reported | Requested to assess full-body verification cost; this is advisory and is not counted as an additional no-pass. |

No blocked result is presented as a pass. The Chromium result in `browser-result.json` is separate supporting evidence. AC6 remains blocked until the retained replacement phone check passes.
