# Kokoro token-safe segmentation evidence

## Scope and implementation

Issue #18 replaces token-only rejection with recursive, token-measured segmentation. The selected engine remains full-precision Kokoro v1.0 `bm_george`, `continuous=False`, `trim=True`, `en-gb`, speed 1.0, and voice identity `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`.

**Implementation revision**: `989d4334175af33fc992630aa7a8c036924dfe54`, including the merged spec 17 zero-token behavior. The implementation preserves every previously bounded segment. A segment over 510 tokens is split nearest its middle at clause punctuation, then whitespace, then a Unicode code-point boundary. Every final piece is measured again before inference. Sentence joins remain 0.50 seconds, clause joins 0.10 seconds, token-only whitespace/code-point joins have no added digital silence, and the final piece has no join gap.

No private article text, item/version identifier, password, password hash, cookie, or private endpoint is included. The public fixtures are compact equivalents of the reported failure; the 54-character/554-token spaced fixture is the minimal reported-failure equivalent.

## Real token and PCM audit

`direct-audit.json` records pinned-tokenizer counts and exact PCM join checks on the actual `vesna-kokoro` console-script output. The audit executes that script through `runpy` and replaces only the Kokoro engine constructor with a recording wrapper. Command parsing, token planning, inference, and WAV writing remain the real command path. Each audited output has its own SHA-256 and frame count.

| Public fixture | Characters | Original tokens | Final piece tokens | Join frames | Result |
|---|---:|---:|---|---:|---|
| `notation-clauses.txt` | 59 | 559 | 223, 335 | 2,400 | Pass |
| `notation-spaced.txt` | 54 | 554 | 332, 221 | 0 | Pass |
| `notation-unbroken.txt` | 55 | 584 | 278, 286 | 0 | Pass |

The audit confirms normalized text equality, exact engine settings, one native batch per final piece, exact join positions, and no trailing join gap. Text normalization removes whitespace from the source and concatenated pieces because a forced split can occur between words or inside an unbroken token; the ordered non-whitespace sequence must be identical. The three direct WAVs are retained under `audio/`; their hashes and formats are in `resource-results.json`.

`boundary-token-audit.json` confirms that the existing normal and unpunctuated boundaries keep their original model segments:

- Normal boundary: 3,999 synthesized characters, 50 unchanged segments, maximum 100 tokens.
- Unpunctuated boundary: 395 synthesized characters, one unchanged segment, 421 tokens. The raw file has 396 characters because it ends with LF; the command strips that outer whitespace during segmentation.

## Resource results

All runs used Python 3.12.13, the pinned dependencies, the recorded i7-8550U machine, and sequential CPU-only inference. `/usr/bin/time` maximum RSS includes interpreter startup and model loading. KiB values are converted to bytes by multiplication by 1,024. `environment.txt` records the platform.

| Run | Wall seconds | WAV bytes | Peak RSS | Decimal-1 GB margin | Result |
|---|---:|---:|---:|---:|---|
| Clause notation | 15.36 | 1,651,788 | 923,692 KiB / 945,860,608 bytes | 54,139,392 bytes | Pass |
| Spaced notation | 18.05 | 1,649,708 | 931,916 KiB / 954,281,984 bytes | 45,718,016 bytes | Pass |
| Unbroken notation | 18.43 | 1,678,380 | 917,956 KiB / 939,986,944 bytes | 60,013,056 bytes | Pass |
| Existing normal boundary | 131.81 | 13,778,412 | 684,464 KiB / 700,891,136 bytes | 299,108,864 bytes | Pass |
| Existing unpunctuated boundary | 13.57 | 1,215,532 | 940,656 KiB / 963,231,744 bytes | 36,768,256 bytes | Pass |
| Complete live preparation | 65.85 | Per-paragraph values in JSON | 929,248 KiB / 951,549,952 bytes | 48,450,048 bytes | Pass |

Every direct run is below 600 seconds, 25,000,000 WAV bytes, and 1,000,000,000 bytes peak RSS. These measurements cover the recorded fixtures and sequential execution only; they are not a guarantee for arbitrary text or concurrent TTS. The two repeated boundary WAVs are temporary measurement outputs; their hashes, sizes, formats, and measurements are retained without adding duplicate large files.

## Real loopback preparation and retry

`live-preparation.json` records a controlled Markdown item with one ordinary paragraph followed by the three notation fixtures. It uses the real loopback HTTP TTS adapter, one worker, the existing generic command adapter, and FFmpeg assembly.

- All four paragraphs prepared successfully and produced four ordered, matching paragraph/timing entries.
- Text, timing, and audio response hashes match the prepared-version manifest. The selected voice identity is present.
- The complete 859,245-byte, 107.376-second MP3 decoded with FFmpeg without errors.
- A controlled failure occurred before the second paragraph's private request. The first run generated only paragraph 0. Retry reused paragraph 0 and generated only paragraphs 1, 2, and 3.
- Per-paragraph calls took 3.13–22.84 seconds and returned 163,884–1,678,380 WAV bytes.
- TTS listened only on loopback and was not publicly exposed. The controlled listener stopped. No credentials were recorded.

## Reproduction

Run from the repository root. The commands use ignored workspace-local dependencies, models, and runtime outputs. Do not run concurrent TTS checks.

```sh
UV_PROJECT_ENVIRONMENT="$PWD/.venv" uv sync --project server \
  --extra test --extra tts --locked \
  --python /home/tony/.local/python-3.12.13/bin/python3
bash deploy/install_kokoro_model.sh "$PWD/models/kokoro"
mkdir -p var/token-reproduce/audio
```

Run each direct command sequentially:

```sh
for name in notation-clauses notation-spaced notation-unbroken; do
  /usr/bin/time -v -o "var/token-reproduce/$name.time" \
    .venv/bin/vesna-kokoro \
      --model models/kokoro/kokoro-v1.0.onnx \
      --voices models/kokoro/voices-v1.0.bin \
      --voice bm_george \
      --input "evidence/kokoro-token-segmentation/$name.txt" \
      --output "var/token-reproduce/audio/$name.wav" \
      --speed 1.0 --sentence-pause 0.5 --clause-pause 0.1 \
      --max-input-chars 4000
done
```

Repeat the real token/PCM audit and the controlled loopback preparation without overwriting the retained records:

```sh
.venv/bin/python evidence/kokoro-token-segmentation/direct_command_check.py \
  models/kokoro var/token-reproduce/audit var/token-reproduce/direct-audit.json

/usr/bin/time -v -o var/token-reproduce/live.time \
  .venv/bin/python evidence/kokoro-token-segmentation/live_preparation_check.py \
  models/kokoro var/token-reproduce/live var/token-reproduce/live-preparation.json
```

The live checker creates a random password in memory, never prints or stores it in the result, injects one controlled pre-request failure, retries through the real API operation, and stops its loopback listener in `finally`. The generated result contains no item/version identifier or private TTS address.

The deterministic evidence-integrity tests are in `server/tests/test_kokoro_token_evidence.py`. Hosted CI is reported on the pull request for its exact head; this record does not pre-record CI as passed.
