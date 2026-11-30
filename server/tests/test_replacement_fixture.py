"""Controlled same-item second-version fixture for phone acceptance."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from conftest import sign_in, submit_markdown

_path = Path(__file__).parents[1] / "replacement_fixture.py"
_spec = importlib.util.spec_from_file_location("replacement_fixture", _path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
ReplacementFixtureError = _module.ReplacementFixtureError
prepare_markdown_replacement = _module.prepare_markdown_replacement


def test_fixture_prepares_a_different_version_and_preserves_the_previous_artifacts(
    client, settings, database, store, worker_factory
):
    sign_in(client)
    original = submit_markdown(
        client, b"First replacement paragraph.\n\nSecond replacement paragraph.", "replacement.md"
    )
    assert worker_factory().run_once() is True
    before = database.get_item(original["id"])
    previous = before["published_version"]
    previous_raw = store.read_bytes(f"versions/{previous}/audio.mp3")

    result = prepare_markdown_replacement(
        settings, "replacement", worker=worker_factory()
    )

    after = database.get_item(original["id"])
    assert result["item_id"] == original["id"]
    assert result["previous_version"] == previous
    assert result["replacement_version"] == after["published_version"]
    assert after["published_version"] != previous
    assert after["state"] == "ready"
    assert database.get_ready_version(original["id"], previous) is not None
    assert database.get_ready_version(original["id"], after["published_version"]) is not None
    assert store.read_bytes(f"versions/{previous}/audio.mp3") == previous_raw
    for version in (previous, after["published_version"]):
        response = client.get(f"/api/items/{original['id']}/versions/{version}/manifest")
        assert response.status_code == 200
        assert response.json()["version"] == version


def test_fixture_requires_one_prepared_markdown_item(
    client, settings, database, worker_factory
):
    with pytest.raises(ReplacementFixtureError, match="Exactly one"):
        prepare_markdown_replacement(settings, "missing", worker=worker_factory())

    sign_in(client)
    item = submit_markdown(client, filename="not-ready.md")
    with pytest.raises(ReplacementFixtureError, match="prepared version"):
        prepare_markdown_replacement(settings, "not-ready", worker=worker_factory())
    assert database.get_item(item["id"])["published_version"] is None
