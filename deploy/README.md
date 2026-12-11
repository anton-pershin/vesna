# Single-machine deployment (M3 and M4)

This procedure runs the application, worker, storage, and TTS on one development machine. Cloudflare Quick Tunnel provides a temporary public HTTPS origin. No domain or inbound port 443 is required. This is not the final stable or split-host deployment.

## Required versions and accounts

The verified development configuration uses:

- Ubuntu 24.04 and systemd 255.
- Python 3.12 (verified with 3.12.13) and `uv 0.13.6`.
- Node.js 24 for JavaScript checks; no npm runtime packages are used by the application.
- FFmpeg and FFprobe `6.1.1-3ubuntu5`.
- `cloudflared 2026.10.7`.
- `kokoro-onnx==0.6.1`, `onnxruntime==1.31.1`, `numpy==2.5.5`, and `soundfile==0.13.1`.
- Full-precision Kokoro v1.0 `kokoro-v1.0.onnx`, SHA-256 `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`, with British male voice `bm_george`.

A Quick Tunnel requires no Cloudflare account. Cloudflare terminates public TLS and provides no uptime guarantee. A changed temporary URL creates a new browser origin, installation, sign-in, and browser-local playback state.

Install missing tools from their official packages. For example, the verified Cloudflare package is:

```sh
curl --fail --location \
  https://github.com/cloudflare/cloudflared/releases/download/2026.10.7/cloudflared-linux-amd64.deb \
  --output /tmp/cloudflared-linux-amd64.deb
sudo dpkg -i /tmp/cloudflared-linux-amd64.deb
cloudflared --version
sudo apt-get install -y ffmpeg
```

Install `uv 0.13.6` from the official Astral installation procedure and confirm `uv --version`.

## Clean-checkout installation

Use a clean checkout at `/opt/vesna`:

```sh
sudo git clone https://github.com/anton-pershin/vesna.git /opt/vesna
cd /opt/vesna
git checkout 1e32eb43b741113531364959208706dcdcbe3811
UV_PROJECT_ENVIRONMENT=/opt/vesna/venv uv sync --project server --extra tts --locked
bash deploy/install_kokoro_model.sh
```

The checkout is pinned to the issue #18 token-safe implementation head. Do not substitute a moving branch when reproducing this evidence. Later specification, documentation, evidence, and review-record commits do not change that implementation. Record a different reviewed commit explicitly if you deploy a later revision.

The model script downloads only public HTTPS files from pinned locations and verifies SHA-256 for the ONNX model, voice table, upstream model card, voice information, and Apache-2.0 license before installation. Keep all five files together under `/opt/vesna/models/kokoro`. Do not commit the downloaded assets. Synthesis uses no network service.

The selected voice identity is `kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184`. Only new or failed-and-retried preparations use it; existing prepared versions keep their stored voice identity and audio and are not regenerated. The supplied environment examples set a 4,000-character paragraph limit in the API, worker, private TTS service, and engine command. They set the engine and worker TTS deadlines to 600 seconds and the worker lease to 900 seconds. Keep exactly one worker and sequential TTS requests. The WAV limit remains 25,000,000 bytes. See `evidence/british-tts-voice/` for the measured resource boundary and listening selection.

The command starts with one complete sentence per model call using `continuous=False` and `trim=True`, preserving the accepted non-continuous onset. A sentence over 500 characters is split only at clause punctuation; if no such boundary exists, the command rejects it before model loading. If the resulting segment exceeds 510 tokens, recursive token-aware planning splits nearest the middle at clause punctuation, then whitespace, then a Unicode code-point boundary. Every final piece fits one native batch, and all planning finishes before inference or output creation. Existing bounded text keeps its previous segments and never gains an ordinary-space split. Explicit joins remain 0.50 seconds after sentence-ending punctuation and 0.10 seconds after a clause split. Token-forced whitespace and code-point splits add no digital gap, and no trailing join gap is added. Question and exclamation marks remain in their full sentence context, but tonal quality for those marks is no longer an issue #15 requirement. The [user accepted the 0.50-second sentence gaps](https://github.com/anton-pershin/vesna/pull/16#issuecomment-7316388568). See `evidence/kokoro-token-segmentation/` for the notation-heavy checks.

Create the service account, data directory, and secret directory:

```sh
sudo useradd --system --home-dir /var/lib/vesna --shell /usr/sbin/nologin vesna
sudo install -d -o vesna -g vesna /var/lib/vesna
sudo install -d -m 0700 /etc/vesna
sudo cp deploy/vesna-api.env.example /etc/vesna/api.env
sudo cp deploy/vesna-worker.env.example /etc/vesna/worker.env
sudo cp deploy/vesna-tts.env.example /etc/vesna/tts.env
sudo chmod 0600 /etc/vesna/*.env
```

Generate the password hash interactively. Do not put the password in an argument, log, or repository file:

```sh
/opt/vesna/venv/bin/vesna-password-hash
```

Put only the resulting hash in `/etc/vesna/api.env`. The worker does not receive that hash. The TTS command is confined to `/etc/vesna/tts.env`.

## Start the Quick Tunnel and application

Start the connector first and keep its terminal open:

```sh
cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate
```

Copy the printed `https://…trycloudflare.com` origin into `VESNA_PUBLIC_ORIGIN` in `/etc/vesna/api.env`. Use only the origin, without a path, query, or fragment. Set `VESNA_BUILD_COMMIT` to the running Git commit from `git rev-parse HEAD`; the public `/api/build` endpoint and small header label use it for update verification. Static shell resources send `Cache-Control: no-cache` so the service worker and modules revalidate. Then install and start the services:

```sh
sudo cp deploy/vesna-api.service deploy/vesna-worker.service deploy/vesna-tts.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vesna-tts.service vesna-api.service vesna-worker.service
systemd-analyze verify /opt/vesna/deploy/vesna-api.service /opt/vesna/deploy/vesna-worker.service /opt/vesna/deploy/vesna-tts.service
```

Run exactly one worker. API and TTS listen only on loopback. The Quick Tunnel exposes only port 8000 and never TTS port 8765. Check the listeners and public authentication boundary:

```sh
ss -ltnp '( sport = :8000 or sport = :8765 )'
curl --include https://TEMPORARY_ORIGIN/api/items
```

The listener addresses must be `127.0.0.1` or `::1`. The unauthenticated API request must return `401`, not private data.

If the Quick Tunnel URL changes, update `VESNA_PUBLIC_ORIGIN`, restart `vesna-api`, and install/sign in again on the phone. Do not reuse browser-local state from a different origin.

## Live source and artifact checks

Read the password into the environment without echoing it:

```sh
read -rsp 'Vesna password: ' VESNA_PASSWORD
export VESNA_PASSWORD
```

Run the versioned live runner against the current public origin:

```sh
/opt/vesna/venv/bin/python /opt/vesna/server/application_live_checks.py \
  --public-origin https://TEMPORARY_ORIGIN \
  --markdown-file /opt/vesna/evidence/british-tts-voice/live-sample.markdown \
  --output /tmp/vesna-live-source-results.json
```

The runner verifies public article extraction, Markdown preservation, real prepared audio and timings, preparation after the submitting client disconnects, unauthenticated denial, sign-out, and `206`/`416` audio ranges. It reads each ready-version manifest and verifies the configured George voice identity. Its sequential article-and-Markdown deadline defaults to 3,600 seconds. Its output contains no password, cookie, item identifier, or private TTS address.

For the issue #15 prosody regression, add these arguments to the same command and use the recorded evidence text:

```sh
  --article-url https://moresystem02.substack.com/p/at-yc-startup-school-no-one-cares \
  --article-title-contains 'At YC Startup School' \
  --article-text-contains 'something in the world'
```

The expected phrase is in `evidence/british-tts-voice/review-reported-paragraph.txt`. The previous and revised audio samples are in that directory.

## Live Chromium check

Install Playwright only in a temporary verification directory:

```sh
npm install --prefix /tmp/vesna-browser playwright@1.56.1
/tmp/vesna-browser/node_modules/.bin/playwright install chromium
```

After the live source runner has prepared `live-sample.markdown`, run:

```sh
export PLAYWRIGHT_MODULE=/tmp/vesna-browser/node_modules/playwright
export VESNA_PUBLIC_ORIGIN=https://TEMPORARY_ORIGIN
export VESNA_SAMPLE_TITLE=live-sample
export VESNA_BROWSER_RESULT=/tmp/vesna-browser-result.json
node /opt/vesna/deploy/browser_live_check.cjs
```

Set `VESNA_BROWSER_SCREENSHOT_DIR` to a directory if sanitized phone and desktop screenshots are needed. Set `CHROMIUM_EXECUTABLE` only when using a custom Chromium installation. The check covers focused screens, article and Markdown submission, real audio decoding and playback, navigation, selected paragraphs, speed, restore, source inspection, bottom-bar geometry, touch targets, 200% text scaling, private-cache exclusion, and cancellation/confirmation of a uniquely named disposable deletion item. It creates real preparation jobs and deletes only that disposable Markdown item.

## Offline Chromium check

Prepare a Markdown item with the title `offline-sample`, or set `VESNA_SAMPLE_TITLE` to another prepared public test item. The runner downloads that item, closes Chromium, performs two network-disabled cold restarts with the same browser profile, checks the offline library/reader, paragraph controls, highlighting, automatic scrolling, cached `200`/`206`/`416` audio responses, and saved playback state, removes the device download offline, and verifies online that the server item remains. Use a disposable test library and public test content.

```sh
export VESNA_PUBLIC_ORIGIN=https://TEMPORARY_ORIGIN
export PLAYWRIGHT_MODULE=/tmp/vesna-browser/node_modules/playwright
export VESNA_SAMPLE_TITLE=offline-sample
export VESNA_OFFLINE_PROFILE=/tmp/vesna-offline-browser-profile
export VESNA_OFFLINE_RESULT=/tmp/vesna-offline-browser-result.json
node deploy/browser_offline_check.cjs
```

Keep `VESNA_PASSWORD` in the environment without logging it. The runner deletes only its temporary browser profile; it does not delete the server item. Its JSON result contains no password, cookie, item identifier, or private source content. This explicit check is not part of deterministic CI and does not replace the target-phone procedure.

For the same-session interrupted-replacement check, set `VESNA_REPLACEMENT_SCRIPT` to `server/replacement_fixture.py` and `VESNA_REPLACEMENT_PYTHON` to the deployment Python. After the standard workflow, the runner downloads the original again, prepares the replacement, starts the update, and verifies that a failed update can reopen the original download without leaving the browser session. For a disposable loopback fixture only, `VESNA_REPLACEMENT_SERVER_PID` may identify the temporary API process to stop immediately after the update action. Do not set that variable for a real deployment; use an actual network-disabled run instead. Intentional interruption failures are separated from unexpected prepared-request failures, and item paths are redacted in the result.

## Controlled replacement fixture

For the issue #13 phone replacement check, `server/replacement_fixture.py` prepares a second version of one existing Markdown test item without adding an application API or UI operation. Use only a controlled test item and stop the regular worker first. See `evidence/offline-library-and-playback/README.md` for the exact operator and phone procedure. The script uses the existing worker/TTS configuration, retains the previous version, and prints no item or version identifiers.

## Controlled redirect security checks

Use a separate controlled redirect fixture and a separate Quick Tunnel. Do not expose TTS through this fixture.

Terminal one:

```sh
/opt/vesna/venv/bin/python /opt/vesna/server/redirect_fixture.py --bind 127.0.0.1 --port 8766
```

Terminal two:

```sh
cloudflared tunnel --url http://127.0.0.1:8766 --no-autoupdate
```

Use the printed redirect origin in this command:

```sh
PYTHONPATH=/opt/vesna/server/src /opt/vesna/venv/bin/python \
  /opt/vesna/server/security_live_checks.py \
  --redirect-base https://TEMPORARY_REDIRECT_ORIGIN/ \
  --tts-host 127.0.0.1 \
  --output /tmp/vesna-live-security-results.json
```

All direct and redirect results must pass with zero prohibited connections. A blocked redirect source is not a pass.

## Target-phone checks

Follow `evidence/first-usable-listening-application/README.md`. Use mobile data or another external network for the real remote-access check. Run the synthetic M1 regression probe from `probe/README.md` on a different origin from the application. Record unavailable controls explicitly, and do not claim real-item offline readiness from the probe result.

## Secret and runtime-file handling

Keep `/etc/vesna/*.env` at mode `0600`. Do not commit those files, generated hashes, session cookies, temporary credentials, models, SQLite files, or generated artifacts. The repository ignore rules cover common local runtime locations, but operators must also protect external secret and data directories.
