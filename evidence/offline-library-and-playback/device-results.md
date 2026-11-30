# Target-phone results

Status: **pass — all required target-phone checks, including replacement preservation, passed**.

## Device and implementation identity

- Device: Huawei Pura 80 Pro used for the earlier milestones.
- Operating system: `Android 12; LMR-LX9 Build/HUAWEILMR-L29; 31; REL`.
- Chrome: `138.0.7204.157`.
- The maintainer confirmed on 2026-11-29 that both versions were unchanged from the earlier runs.
- Procedure target and browser-tested implementation code: `c4026b46932755d7531e90ccb43ed48ac6aaa5b9`.
- Fixed HTTPS origin: `https://identifies-gap-diamonds-recognised.trycloudflare.com`; confirmed by the maintainer on 2026-11-29.
- Visible online build during the initial phone tests: `c4026b4`; confirmed by the maintainer on 2026-11-29.
- Visible build for the failed replacement phone run: `312b302`; confirmed by the maintainer on 2026-11-30.
- Corrected same-session replacement retest: `e82855471e01eeb6e10c9ea12202a1563aa75dbb`; the maintainer reported 6B as pass on 2026-11-30 after the retest instructions for this head.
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
| Replacement preservation | **pass after correction** | The original `312b302` run failed same-session reopening after interruption with `Failed to fetch`. After deployment of corrected head `e828554`, the maintainer explicitly reported on 2026-11-30 that 6B passed. The retest used the same fixed origin and preserved the original download through interruption before completing the replacement. |
| Device-download removal with server-item preservation | pass | Maintainer explicitly reported 7 as pass on 2026-11-29 after the exact button-location procedure. |
| Server deletion with local download/playback cleanup | pass | Maintainer explicitly reported 8 as pass on 2026-11-29 after the disposable-item procedure. |
| Locked-screen offline playback and exposed media controls | pass | Maintainer reported that this worked well. Any unavailable platform controls remain outside a success claim. |
| Advisory: offline launch-to-library latency and approximate audio size | not reported | Requested to assess full-body verification cost; this is advisory and is not counted as an additional no-pass. |

The retained replacement phone check passed after the correction. The Chromium result in `browser-result.json` is separate supporting evidence. AC6 passes.
