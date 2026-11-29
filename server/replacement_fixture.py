"""Prepare a controlled second version of one public Markdown test item.

This operator-only fixture intentionally uses internal database contracts. Stop the
regular worker before running it. It does not expose an API or print item/version IDs.
"""

from __future__ import annotations

import argparse
import time
from uuid import uuid4

from vesna.artifacts import ArtifactStore
from vesna.config import Settings
from vesna.db import Database
from vesna.worker import Worker


class ReplacementFixtureError(RuntimeError):
    pass


def prepare_markdown_replacement(
    settings: Settings, title: str, *, worker: Worker | None = None
) -> dict[str, str]:
    database = Database(settings.database_path)
    store = ArtifactStore(settings.artifact_root)
    matches = [
        item for item in database.list_items()
        if item["kind"] == "markdown" and item["title"] == title
    ]
    if len(matches) != 1:
        raise ReplacementFixtureError(
            "Exactly one Markdown test item with the supplied title is required."
        )
    selected = database.get_item(matches[0]["id"])
    if not selected or not selected["published_version"]:
        raise ReplacementFixtureError("The test item must have a prepared version.")
    if selected["state"] not in {"ready", "failed"}:
        raise ReplacementFixtureError("The test item is not in a controlled replacement state.")
    job = database.get_item_job(selected["id"])
    if not job or job["state"] not in {"ready", "failed"}:
        raise ReplacementFixtureError("The test item has no controlled preparation job.")

    previous = selected["published_version"]
    candidate = str(uuid4())
    now = time.time()
    with database.transaction() as connection:
        current = connection.execute(
            "SELECT state, published_version FROM items WHERE id = ?", (selected["id"],)
        ).fetchone()
        if (
            not current or current["published_version"] != previous or
            current["state"] not in {"ready", "failed"}
        ):
            raise ReplacementFixtureError("The test item changed before replacement setup.")
        updated = connection.execute(
            "UPDATE jobs SET candidate_version = ?, state = 'accepted', error = NULL, "
            "lease_owner = NULL, lease_expires_at = NULL, attempt = 0, updated_at = ? "
            "WHERE id = ? AND state IN ('ready', 'failed')",
            (candidate, now, job["id"]),
        )
        if updated.rowcount != 1:
            raise ReplacementFixtureError("The test item job changed before replacement setup.")
        connection.execute("DELETE FROM job_stages WHERE job_id = ?", (job["id"],))
        connection.execute(
            "UPDATE items SET state = 'accepted', error = NULL, updated_at = ? WHERE id = ?",
            (now, selected["id"]),
        )

    active_worker = worker or Worker(settings, database, store)
    if not active_worker.run_once():
        raise ReplacementFixtureError("The replacement job was not claimed.")
    result = database.get_item(selected["id"])
    if (
        not result or result["state"] != "ready" or
        not result["published_version"] or result["published_version"] == previous
    ):
        raise ReplacementFixtureError(
            "Replacement preparation failed. The previous published version is retained."
        )
    return {
        "item_id": selected["id"],
        "previous_version": previous,
        "replacement_version": result["published_version"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare a second version of one controlled Markdown test item"
    )
    parser.add_argument("--title", required=True, help="Exact public test-item title")
    arguments = parser.parse_args()
    try:
        prepare_markdown_replacement(Settings.from_env(), arguments.title)
    except ReplacementFixtureError as error:
        parser.exit(1, f"Replacement fixture failed: {error}\n")
    print("Replacement version prepared. Refresh the online library on the phone.")


if __name__ == "__main__":
    main()
