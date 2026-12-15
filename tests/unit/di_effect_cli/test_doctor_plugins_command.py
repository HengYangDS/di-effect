"""Tests for doctor plugins command output."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from cyclopts import App

import di_effect_cli.doctor.extensions.inspection as plugins
import di_effect_cli.doctor.runtime.app as doctor_app
from tests._cli_app import invoke
from tests._cli_output import plain_output
from tests._doctor_plugin_doubles import DummyDistribution
from tests._doctor_plugin_doubles import DummyEntryPoint
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_plugins_command_no_plugins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: [])
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins"])
    assert result.exit_code == 0
    assert "No plugins discovered." in result.output


def test_plugins_command_strict_no_plugins_writes_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: [])
    monkeypatch.setenv("DI_EFFECT_EVIDENCE_DIR", str(tmp_path))
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--check"])
    assert result.exit_code == 0
    assert "No plugins discovered." in result.output
    snapshot = tmp_path / plugins.PLUGIN_SNAPSHOT_NAME
    assert snapshot.exists()
    payload = load_json_mapping_file(snapshot)
    assert payload["plugins"] == []


def test_plugins_command_strict_without_evidence_writes_repo_report_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: [])
    monkeypatch.delenv("DI_EFFECT_EVIDENCE_DIR", raising=False)
    (tmp_path / "build" / "evidence").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--check"])
    assert result.exit_code == 0
    snapshot = tmp_path / "build" / "evidence" / "system" / plugins.PLUGIN_SNAPSHOT_NAME
    assert snapshot.exists()
    payload = load_json_mapping_file(snapshot)
    assert payload["plugins"] == []


def test_plugins_command_verbose_output(monkeypatch: pytest.MonkeyPatch) -> None:
    entries = [
        DummyEntryPoint(
            "alpha",
            App(),
            value="alpha.cli:app",
            dist=DummyDistribution("alpha-dist", "1.2.3"),
        ),
    ]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--verbose"])
    assert result.exit_code == 0
    output = plain_output(result.output)
    assert "Entrypoint" in output
    assert "alpha.cli:app" in output
    assert "Distribution" in output
    assert "alpha-dist 1.2.3" in output


def test_plugins_command_verbose_missing_details(monkeypatch: pytest.MonkeyPatch) -> None:
    entries = [DummyEntryPoint("alpha", App())]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--verbose"])
    assert result.exit_code == 0
    assert "Entrypoint" not in result.output
    assert "Distribution" not in result.output


def test_plugins_command_strict_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    entries = [DummyEntryPoint("bad", object())]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    monkeypatch.setenv("DI_EFFECT_EVIDENCE_DIR", str(tmp_path))
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--check"])
    assert result.exit_code == 1
    assert "Plugin check failed." in result.output
    payload = load_json_mapping_file(tmp_path / plugins.PLUGIN_SNAPSHOT_NAME)
    assert payload["plugins"][0]["status"] == "invalid"


def test_plugins_command_manifest_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def app() -> App:
        return App()

    app.manifest = lambda: {"name": "", "plugin_type": "", "schema_version": "bad", "events": [""]}
    entries = [DummyEntryPoint("alpha", app)]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    cli = doctor_app.build_app()
    result = invoke(cli, ["doctor", "plugins", "--verbose"])
    assert result.exit_code == 0
    assert "manifest." in result.output


def test_plugins_command_json_output(monkeypatch: pytest.MonkeyPatch) -> None:
    entries = [DummyEntryPoint("alpha", App())]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--json"])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload["plugins"][0]["name"] == "alpha"


def test_plugins_command_json_strict_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    entries = [DummyEntryPoint("bad", object())]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    monkeypatch.setenv("DI_EFFECT_EVIDENCE_DIR", str(tmp_path))
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--json", "--check"])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    assert payload["plugins"][0]["status"] == "invalid"


def test_plugins_command_strict_cache_hit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    cache_path = tmp_path / plugins.PLUGIN_SNAPSHOT_NAME
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, "1")
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    monkeypatch.setenv("DI_EFFECT_EVIDENCE_DIR", str(tmp_path))
    monkeypatch.setattr(plugins, "compute_plugins_fingerprint", lambda: "abc")
    monkeypatch.setattr(
        plugins, "_iter_entry_points", lambda _group: [DummyEntryPoint("alpha", App())]
    )
    app = doctor_app.build_app()
    initial = invoke(app, ["doctor", "plugins", "--check"])
    assert initial.exit_code == 0
    assert cache_path.is_file()
    monkeypatch.setattr(
        plugins,
        "inspect_plugins",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("inspect called")),
    )
    result = invoke(app, ["doctor", "plugins", "--check"])
    assert result.exit_code == 0
    assert "CLI plugins cache hit; skipping." in result.output


def test_plugins_command_updates_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    entries = [DummyEntryPoint("alpha", App())]
    cache_path = tmp_path / plugins.PLUGIN_SNAPSHOT_NAME
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, "1")
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    monkeypatch.setattr(plugins, "compute_plugins_fingerprint", lambda: "abc")
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins"])
    assert result.exit_code == 0
    loaded = load_json_mapping_file(cache_path)
    assert loaded["entries"][plugins.PLUGIN_CACHE_KEY]["fingerprint"] == "abc"
