"""Tests for doctor scaffold helpers."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

import pytest

import di_effect_cli.doctor.extensions.scaffold as scaffold
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_dist_slug_normalizes_and_rejects_empty(tmp_path: Path) -> None:
    plugin_dir = tmp_path / "demo"
    scaffold.scaffold_plugin(plugin_dir, "my_plugin", force=True, dry_run=False)
    pyproject = (plugin_dir / "pyproject.toml").read_text(encoding="utf-8")
    assert "di-effect-cli-plugin-my-plugin" in pyproject


def test_package_slug_normalizes_and_prefixes_digits() -> None:
    plugin_dir = Path("unused")
    created = scaffold.scaffold_plugin(plugin_dir, "my-plugin", force=True, dry_run=True)
    assert (plugin_dir / "src" / "my_plugin" / "cli.py") in created

    plugin_dir = Path("unused_digits")
    created = scaffold.scaffold_plugin(plugin_dir, "123", force=True, dry_run=True)
    assert (plugin_dir / "src" / "plugin_123" / "cli.py") in created


def test_scaffold_plugin_rejects_empty_dist_slug(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(scaffold, "PLUGIN_NAME_RE", re.compile(r".*"))
    with pytest.raises(ValueError, match="Invalid plugin name"):
        scaffold.scaffold_plugin(tmp_path / "demo", "___", dry_run=True)


def test_scaffold_plugin_rejects_empty_package_slug(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    original_sub = scaffold.re.sub

    def _fake_sub(
        pattern: object, repl: object, value: object, *args: object, **kwargs: object
    ) -> object:
        if pattern == r"[^a-z0-9]+":
            return "ok"
        if pattern == r"[^A-Za-z0-9]+":
            return "_"
        return original_sub(pattern, repl, value, *args, **kwargs)

    monkeypatch.setattr(scaffold.re, "sub", _fake_sub)
    with pytest.raises(ValueError, match="Invalid plugin name"):
        scaffold.scaffold_plugin(tmp_path / "demo", "Ok", dry_run=True)


def test_scaffold_plugin_dry_run(tmp_path: Path) -> None:
    plugin_dir = tmp_path / "demo"
    created = scaffold.scaffold_plugin(plugin_dir, "demo_plugin", dry_run=True)
    assert plugin_dir.exists() is False
    assert (plugin_dir / "pyproject.toml") in created
    assert (plugin_dir / "README.md") in created
    assert (plugin_dir / "src" / "demo_plugin" / "__init__.py") in created
    assert (plugin_dir / "src" / "demo_plugin" / "cli.py") in created


def test_scaffold_plugin_creates_files(tmp_path: Path) -> None:
    plugin_dir = tmp_path / "demo"
    created = scaffold.scaffold_plugin(plugin_dir, "demo_plugin", force=True, dry_run=False)
    for path in created:
        assert path.exists()
    readme = (plugin_dir / "README.md").read_text(encoding="utf-8")
    assert "di-effect CLI Plugin Scaffold" in readme
    pyproject = (plugin_dir / "pyproject.toml").read_text(encoding="utf-8")
    assert "di-effect-cli-plugin-demo-plugin" in pyproject
    version = (repository_root() / "VERSION").read_text(encoding="utf-8").strip()
    assert f"di-effect-core>={version}" in pyproject
    assert "cyclopts>=5.5.0" in pyproject
    cli = (plugin_dir / "src" / "demo_plugin" / "cli.py").read_text(encoding="utf-8")
    assert "from di_effect_core.hooks.plugins import Manifest" in cli
    assert 'entry_point_group="di_effect_cli.plugins"' in cli
    assert 'extension_point="demo_plugin"' in cli
    assert "app.manifest = manifest" in cli


def test_scaffold_plugin_rejects_reserved_name(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="reserved"):
        scaffold.scaffold_plugin(tmp_path / "plugin", "doctor", dry_run=True)


def test_scaffold_plugin_rejects_invalid_name(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="alphanumeric"):
        scaffold.scaffold_plugin(tmp_path / "plugin", "bad name!", dry_run=True)


def test_scaffold_plugin_rejects_existing_file(tmp_path: Path) -> None:
    plugin_path = tmp_path / "plugin"
    plugin_path.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="file"):
        scaffold.scaffold_plugin(plugin_path, "demo", dry_run=True)


def test_scaffold_plugin_rejects_existing_dir_without_force(tmp_path: Path) -> None:
    plugin_path = tmp_path / "plugin"
    plugin_path.mkdir()
    with pytest.raises(ValueError, match="already exists"):
        scaffold.scaffold_plugin(plugin_path, "demo", dry_run=True)


def test_scaffold_plugin_existing_dir_with_force(tmp_path: Path) -> None:
    plugin_path = tmp_path / "plugin"
    plugin_path.mkdir()
    created = scaffold.scaffold_plugin(plugin_path, "demo", force=True, dry_run=True)
    assert (plugin_path / "pyproject.toml") in created


def test_find_repo_root(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir(parents=True)
    (root / "pyproject.toml").write_text(
        '[tool.uv.workspace]\nmembers = ["packages/*"]\n', encoding="utf-8"
    )

    member = root / "packages" / "member"
    nested = member / "src" / "deep"
    nested.mkdir(parents=True)
    # Only the workspace table ends the search: a member's manifest and an unreadable one do not.
    (member / "pyproject.toml").write_text('[project]\nname = "member"\n', encoding="utf-8")
    (member / "src" / "pyproject.toml").write_text("[tool.uv", encoding="utf-8")
    assert scaffold.find_repo_root(nested) == root
    assert scaffold.find_repo_root(tmp_path / "missing") is None
