"""Tests for di_effect_tooling.lint.vale_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.lint.vale_runtime as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_vale_bin_prefers_env_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    override = tmp_path / 'tools' / 'vale'
    override.parent.mkdir(parents=True, exist_ok=True)
    override.write_text('vale\n', encoding='utf-8')
    monkeypatch.setenv(module.VALE_BIN_ENV, str(override))
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    resolved = module.resolve_vale_bin()

    assert resolved == override.resolve()


def test_resolve_vale_bin_accepts_env_override_command_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path_binary = tmp_path / 'bin' / 'vale-custom'
    path_binary.parent.mkdir(parents=True, exist_ok=True)
    path_binary.write_text('vale\n', encoding='utf-8')
    monkeypatch.setenv(module.VALE_BIN_ENV, 'vale-custom')
    monkeypatch.setattr(
        module, 'find_executable', lambda name: str(path_binary) if name == 'vale-custom' else None
    )

    resolved = module.resolve_vale_bin()

    assert resolved == path_binary.resolve()


def test_resolve_vale_bin_falls_back_to_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path_binary = tmp_path / 'bin' / 'vale'
    path_binary.parent.mkdir(parents=True, exist_ok=True)
    path_binary.write_text('vale\n', encoding='utf-8')
    monkeypatch.delenv(module.VALE_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: str(path_binary))

    resolved = module.resolve_vale_bin()

    assert resolved == path_binary.resolve()


def test_resolve_vale_bin_falls_back_to_winget_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    winget_link = tmp_path / 'localapp' / 'Microsoft' / 'WinGet' / 'Links' / 'vale.exe'
    winget_link.parent.mkdir(parents=True, exist_ok=True)
    winget_link.write_text('vale\n', encoding='utf-8')
    monkeypatch.delenv(module.VALE_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'localapp'))
    monkeypatch.delenv('APPDATA', raising=False)

    resolved = module.resolve_vale_bin()

    assert resolved == winget_link.resolve()
    assert module.has_vale() is True


def test_resolve_vale_bin_falls_back_to_scoop_env_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scoop_shim = tmp_path / 'scoop-root' / 'shims' / 'vale.exe'
    scoop_shim.parent.mkdir(parents=True, exist_ok=True)
    scoop_shim.write_text('vale\n', encoding='utf-8')
    monkeypatch.delenv(module.VALE_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.delenv('LOCALAPPDATA', raising=False)
    monkeypatch.delenv('APPDATA', raising=False)
    monkeypatch.setenv('SCOOP', str(tmp_path / 'scoop-root'))

    resolved = module.resolve_vale_bin()

    assert resolved == scoop_shim.resolve()


def test_resolve_vale_bin_falls_back_to_chocolatey_install(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chocolatey_bin = tmp_path / 'choco-root' / 'bin' / 'vale.exe'
    chocolatey_bin.parent.mkdir(parents=True, exist_ok=True)
    chocolatey_bin.write_text('vale\n', encoding='utf-8')
    monkeypatch.delenv(module.VALE_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.delenv('LOCALAPPDATA', raising=False)
    monkeypatch.delenv('APPDATA', raising=False)
    monkeypatch.setenv('ChocolateyInstall', str(tmp_path / 'choco-root'))

    resolved = module.resolve_vale_bin()

    assert resolved == chocolatey_bin.resolve()


def test_resolve_vale_bin_falls_back_to_common_candidates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    candidate = tmp_path / 'usr' / 'local' / 'bin' / 'vale'
    home = tmp_path / 'home'
    candidate.parent.mkdir(parents=True, exist_ok=True)
    home.mkdir()
    candidate.write_text('vale\n', encoding='utf-8')
    monkeypatch.delenv(module.VALE_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.delenv('LOCALAPPDATA', raising=False)
    monkeypatch.delenv('APPDATA', raising=False)
    monkeypatch.setattr(module.Path, 'home', lambda: home)
    monkeypatch.setattr(module, '_COMMON_VALE_BIN_CANDIDATES', (candidate,))

    resolved = module.resolve_vale_bin()

    assert resolved == candidate.resolve()
