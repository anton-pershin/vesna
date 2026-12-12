"""Configuration isolation, migration idempotence, and entry-point contracts."""

from __future__ import annotations

from pathlib import Path
import shlex
import tomllib

import pytest

from vesna.api import create_app
from vesna.config import Settings
from vesna.db import Database


def test_only_api_requires_auth_environment(settings, monkeypatch, tmp_path):
    monkeypatch.delenv("VESNA_PUBLIC_ORIGIN", raising=False)
    monkeypatch.delenv("VESNA_PASSWORD_HASH", raising=False)
    monkeypatch.setenv("VESNA_DATABASE", str(tmp_path / "worker.sqlite3"))
    monkeypatch.setenv("VESNA_ARTIFACT_ROOT", str(tmp_path / "artifacts"))
    worker_settings = Settings.from_env()
    assert worker_settings.password_hash == ""
    with pytest.raises(ValueError, match="must be supplied externally"):
        Settings.from_env(require_auth=True)
    monkeypatch.setenv("VESNA_PUBLIC_ORIGIN", settings.public_origin)
    monkeypatch.setenv("VESNA_PASSWORD_HASH", settings.password_hash)
    assert Settings.from_env(require_auth=True).password_hash == settings.password_hash


def test_database_migrations_are_idempotent(settings):
    first = Database(settings.database_path)
    second = Database(settings.database_path)
    with second.connect() as connection:
        versions = connection.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
        assert [row[0] for row in versions] == [1, 2]


def test_private_artifacts_cannot_be_mounted_as_static(settings, tmp_path):
    public = tmp_path / "public"
    public.mkdir()
    unsafe = Settings(
        database_path=settings.database_path,
        artifact_root=public / "artifacts",
        public_origin=settings.public_origin,
        password_hash=settings.password_hash,
        static_dir=public,
    )
    with pytest.raises(ValueError, match="outside"):
        create_app(unsafe)


def test_requested_console_entry_points_are_declared():
    root = Path(__file__).parents[2]
    with (root / "server" / "pyproject.toml").open("rb") as source:
        project = tomllib.load(source)
    scripts = project["project"]["scripts"]
    assert scripts["vesna-api"] == "vesna.api_main:main"
    assert scripts["vesna-worker"] == "vesna.worker_main:main"
    assert scripts["vesna-tts"] == "vesna.tts_main:main"
    assert scripts["vesna-kokoro"] == "vesna.kokoro_main:main"


def _environment(path: Path) -> dict[str, str]:
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, value = line.split("=", 1)
        result[name] = value.strip('"')
    return result


def test_kokoro_dependencies_and_bounded_selected_profile():
    root = Path(__file__).parents[2]
    with (root / "server" / "pyproject.toml").open("rb") as source:
        project = tomllib.load(source)
    tts_dependencies = project["project"]["optional-dependencies"]["tts"]
    assert tts_dependencies == [
        "onnxruntime==1.31.1",
        "kokoro-onnx==0.6.1",
        "numpy==2.5.5",
        "soundfile==0.13.1",
    ]
    lock = (root / "server" / "uv.lock").read_text(encoding="utf-8")
    assert 'name = "kokoro-onnx"' in lock
    assert 'name = "piper-tts"' not in lock

    api = _environment(root / "deploy" / "vesna-api.env.example")
    worker = _environment(root / "deploy" / "vesna-worker.env.example")
    tts = _environment(root / "deploy" / "vesna-tts.env.example")
    assert api["VESNA_MAX_PARAGRAPH_CHARS"] == "4000"
    assert worker["VESNA_MAX_PARAGRAPH_CHARS"] == "4000"
    assert tts["VESNA_MAX_PARAGRAPH_CHARS"] == "4000"
    assert worker["VESNA_TTS_OVERALL_TIMEOUT"] == "600"
    assert tts["VESNA_TTS_ENGINE_TIMEOUT"] == "600"
    assert worker["VESNA_WORKER_LEASE_SECONDS"] == "900"
    assert worker["VESNA_TTS_RESPONSE_MAX_BYTES"] == "25000000"
    assert tts["VESNA_TTS_RESPONSE_MAX_BYTES"] == "25000000"
    assert worker["VESNA_VOICE_ID"] == "kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"

    command = shlex.split(tts["VESNA_TTS_ENGINE_COMMAND"])
    assert command[0] == "/opt/vesna/venv/bin/vesna-kokoro"
    assert "{input}" in command
    assert "{output}" in command
    for option, value in (
        ("--model", "/opt/vesna/models/kokoro/kokoro-v1.0.onnx"),
        ("--voices", "/opt/vesna/models/kokoro/voices-v1.0.bin"),
        ("--voice", "bm_george"),
        ("--speed", "1.0"),
        ("--sentence-pause", "0.5"),
        ("--clause-pause", "0.1"),
        ("--max-input-chars", "4000"),
    ):
        assert command[command.index(option) + 1] == value
    selected_text = "\n".join([*worker.values(), *tts.values()])
    assert "piper" not in selected_text.lower()
    assert "joe" not in selected_text.lower()
    live_runner = (root / "server" / "application_live_checks.py").read_text(encoding="utf-8")
    assert 'default="kokoro-en-gb-george-sentence-500-trim-gap500-beb0d184"' in live_runner
    assert 'default=3600' in live_runner
    assert 'manifest["voice_id"] == voice_id' in live_runner


def test_kokoro_installer_pins_and_verifies_every_asset():
    root = Path(__file__).parents[2]
    installer = (root / "deploy" / "install_kokoro_model.sh").read_text(encoding="utf-8")
    for value in (
        "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
        "91dcabced89db6f109b8786642f50402d3ee87450e8189589b6f85520e7f4d78",
        "ec7e4941ad7e194af61e3455928528a9ff5360c7c505e412efab27d6a69ea106",
        "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
        "f3ff3571791e39611d31c381e3a41a3af07b4987",
        "dfb907a02bba8152ca444717ca5d78747ccb4bec",
        "sha256sum --check",
    ):
        assert value in installer
    assert "http://" not in installer


def test_deployment_guide_pins_reviewed_revision_and_browser_sample():
    root = Path(__file__).parents[2]
    guide = (root / "deploy" / "README.md").read_text(encoding="utf-8")
    assert "git checkout 989d4334175af33fc992630aa7a8c036924dfe54" in guide
    assert "git checkout main" not in guide
    assert "export VESNA_SAMPLE_TITLE=live-sample" in guide
    assert "After the live source runner has prepared `live-sample.markdown`" in guide


def test_comourat_pin_is_unchanged():
    root = Path(__file__).parents[2]
    with (root / "server" / "pyproject.toml").open("rb") as source:
        project = tomllib.load(source)
    dependencies = project["project"]["dependencies"]
    assert any("c9bfb1604a5286d073aaceef1513e0d7496d0e33" in value for value in dependencies)
