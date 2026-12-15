"""Tests for the init command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.doctor.extensions.scaffold as scaffold
import di_effect_cli.doctor.runtime.app as doctor_app
from tests._cli_app import invoke
from tests._cli_output import plain_output

# ============================================================================
# Tests
# ============================================================================


def test_init_requires_a_plugin_name() -> None:
    result = invoke(doctor_app.build_app(), ["init"])

    assert result.exit_code == 2
    assert "--plugin-name requires an argument" in plain_output(result.stderr)


@pytest.mark.parametrize("option", ["--surface", "--key", "--completions", "--shell"])
def test_init_no_longer_takes_config_template_or_completion_options(option: str) -> None:
    result = invoke(doctor_app.build_app(), ["init", "--plugin-name", "demo", option, "x"])

    assert result.exit_code == 2
    assert "Unknown option" in plain_output(result.stderr)


def test_init_reserved_plugin_name() -> None:
    app = doctor_app.build_app()
    result = invoke(app, ["init", "--plugin-name", "doctor"])
    assert result.exit_code == 2
    assert "reserved" in plain_output(result.output).lower()


def test_init_plugin_dry_run_existing_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()
    calls = {}

    def _fake_scaffold(path: object, name: object, *, force: object, dry_run: object) -> object:
        calls["path"] = path
        calls["name"] = name
        calls["force"] = force
        calls["dry_run"] = dry_run
        return [path / "pyproject.toml"]

    monkeypatch.setattr(scaffold, "scaffold_plugin", _fake_scaffold)
    cli = doctor_app.build_app()
    result = invoke(
        cli,
        [
            "init",
            "--plugin-name",
            "demo",
            "--plugin-dir",
            str(plugin_dir),
            "--dry-run",
        ],
    )
    assert result.exit_code == 0
    assert "Would overwrite existing plugin directory" in plain_output(result.output)
    assert calls["force"] is True
    assert calls["dry_run"] is True


def test_init_plugin_preview_writes_nothing_and_names_the_default_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(scaffold, "find_repo_root", lambda _start=None: tmp_path)

    result = invoke(doctor_app.build_app(), ["init", "--plugin-name", "demo", "--dry-run"])

    target = tmp_path / "plugins" / "demo"
    assert result.exit_code == 0
    assert not target.exists()
    output = plain_output(result.output)
    assert "Init Preview" in output
    assert "Planned" in output
    assert "Files    : 4" in output
    # Rich wraps a long path at the terminal width, so compare the output without whitespace.
    assert f"{target.resolve()}/" in "".join(output.split())


def test_init_plugin_creates_files(tmp_path: Path) -> None:
    plugin_dir = tmp_path / "plugin"
    app = doctor_app.build_app()
    result = invoke(
        app,
        ["init", "--plugin-name", "demo", "--plugin-dir", str(plugin_dir)],
    )
    assert result.exit_code == 0
    assert (plugin_dir / "pyproject.toml").exists()
    assert "Init Results" in plain_output(result.output)
    assert "Created" in plain_output(result.output)
