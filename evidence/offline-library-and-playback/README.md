# Offline library and playback verification

This directory records issue #13 evidence. Automated and real-Chromium results do not replace target-phone acceptance. The removed intermittent shell-launch symptom is outside this procedure.

## Evidence rules

Record the exact tested commit, public origin, Android and Chrome versions, steps, and pass/fail/blocked outcomes. Use public test content. Do not record passwords, password hashes, session cookies, authentication response bodies, private generation endpoints, item identifiers, or unintended private content.

## Automated checks

From the repository root:

```sh
npm test
npm run check:syntax
UV_PROJECT_ENVIRONMENT=/tmp/opencode/vesna-issue13-venv uv sync --project server --extra test --locked
/tmp/opencode/vesna-issue13-venv/bin/python -m pytest server/tests
```

Raw final outputs are in `automated-javascript.txt` and `automated-python.txt`.

## Controlled real-Chromium check

`deploy/browser_offline_check.cjs` requires a prepared public test item and a temporary Playwright installation. See `deploy/README.md` for its environment variables. It deletes its temporary browser profile before starting. It does not delete the server item.

The recorded run used a temporary loopback FastAPI application, a controlled Markdown item named `offline-sample`, deterministic WAV speech assembled through the real worker and FFmpeg, Chromium `141.0.7390.37`, and no external provider. The runner:

1. Signed in and explicitly downloaded the prepared item.
2. Verified exactly four prepared resources and zero unrelated private/auth/source responses in Cache Storage.
3. Closed Chromium and cold-started with the same profile and networking disabled.
4. Opened the offline library and reader without a password; checked playback, restored speed, selected-paragraph playback, previous/next controls, highlighting, and automatic scrolling.
5. Fetched the cached audio through the worker and verified full `200`, satisfiable-range `206`, and unsatisfiable-range `416` responses.
6. Changed position and speed, performed a second offline cold restart, and checked both restored.
7. Removed the device download offline and verified online that the server item remained.
8. Verified zero failed prepared-resource requests while offline.

`browser-result.json` is the sanitized raw result. Persistent storage was not granted in this headless context; the UI displayed the required retention warning and the item remained usable during the test. This is not a persistent-storage or Android acceptance result.

The optional replacement phase also ran with `VESNA_REPLACEMENT_SCRIPT`. Its `replacement_same_session` result proves that after the update action and real temporary-server shutdown, the same browser session enters offline mode and restores the original reader and playback. The separate controller test covers the exact failed-update ordering. Deterministic download tests cover mid-resource interruption and atomic preservation. Item paths are redacted from failure evidence.

## Target-phone procedure

Use one fixed HTTPS origin and the installed Vesna PWA on the Huawei Pura 80 Pro. Record the current Android and Chrome versions and visible online commit before starting.

### Download and offline use

1. Online, sign in and open a prepared public test item.
2. Select **Download for offline use**. Wait for **Available offline**. Record whether persistent storage was granted or a retention warning appeared.
3. Close the PWA fully. Disable Wi-Fi and mobile data.
4. Reopen the same installed entry. Pass only if the offline library appears without a password and identifies offline mode.
5. Open the item. Verify its listening text, play/pause, direct seek, previous/next paragraph, selected-paragraph playback, speed, highlighting, and automatic scrolling.
6. Pause at a nonzero position with a non-default speed. Close and reopen offline again. Verify actual position and speed restoration.
7. Verify that content input, source inspection, retry, and server deletion are unavailable offline.

### Interrupted download

This checks that a half-finished download never becomes offline-ready. Use a prepared item that is not downloaded yet. A longer item makes this test easier.

1. While online, open the item and select **Download for offline use**.
2. Immediately disable Wi-Fi and mobile data before the download completes.
3. Expected: a download failure or another incomplete state appears. **Available offline** must not appear. If the download finishes before networking is disabled, mark this check blocked and retry with a longer item; do not claim an interruption.
4. Reconnect and retry the download. Expected: one complete item becomes **Available offline**.

If an earlier downloaded version of the same item already exists, also verify after the interruption that this earlier version still opens and plays offline.

### Replacement preservation

This checks that a failed update does not destroy the earlier downloaded version. It requires **two prepared versions of the same server item**. The current phone UI does not provide an action that creates a new prepared version of an already ready item. A controlled server-side fixture must first prepare that second version. Use the operator-only `server/replacement_fixture.py` on the deployment machine. It selects one ready Markdown test item by its exact public title, retains its previous version, and prepares one new candidate version through the normal worker and TTS path. Stop other preparation first and use only a controlled test library.

```sh
TEST_TITLE='exact public title of the downloaded test item'
sudo systemctl stop vesna-worker
set -a
. /etc/vesna/worker.env
set +a
/opt/vesna/venv/bin/python /opt/vesna/server/replacement_fixture.py --title "$TEST_TITLE"
sudo systemctl start vesna-worker
```

Always restart `vesna-worker`, including after a fixture failure. The script prints no item or version identifiers. A successful run ends with `Replacement version prepared. Refresh the online library on the phone.`

Do not delete and add the item again: that creates a different item and is not a replacement test. If the fixture cannot be run, mark this phone check **blocked**. Automated tests already cover the behavior, but they do not turn the blocked phone check into a pass.

With a controlled second version:

1. Keep the original device download. Online, return to the library and use the **Refresh library** button. Open the item and confirm **Offline update available** or **Download offline update** appears.
2. Select **Download offline update** and disable networking before it completes. The original version must remain playable offline.
3. Reconnect and complete the update. The new version must work after an offline restart.

### Device-download removal

This removes only the copy on the phone. It does not delete the saved server item.

1. While online, open a downloaded item.
2. Below the item actions and above the listening text, select **Remove offline download**.
3. Expected: the item remains in the online library, but its offline-ready state disappears.
4. Close the PWA, disable networking, and reopen it. The removed item must not appear in the offline library. If no other downloads remain, the connect-and-sign-in message is expected.

### Server deletion and local cleanup

Use a disposable downloaded item. Keep another downloaded item to check that it is unaffected.

1. While online, open the disposable item.
2. Open **Item actions** (the ⋮ button near **Source**), select **Delete item**, and confirm **Delete item** in the dialog.
3. Expected: the item disappears from the online library.
4. Close the PWA, disable networking, and reopen it. The deleted item must not appear or play. The other downloaded item must still open and play. If no other downloads remain, the connect-and-sign-in message is expected.

The automated suite separately verifies local playback-state removal and other-item isolation.

### Locked-screen playback

With a fully downloaded item, start playback, lock the screen, and keep networking disabled. Verify continuity for the complete public test item. Record exposed lock-screen and headset controls; unavailable controls are not presented as working.

Record every result in `device-results.md`. Any unperformed required check is **blocked**. Do not mark AC6 or the issue accepted until the required phone results pass.
