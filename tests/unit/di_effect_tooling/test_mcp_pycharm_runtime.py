"""Tests for di_effect_tooling.mcp.runtime.pycharm."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.mcp.runtime.pycharm as module

# ============================================================================
# Tests
# ============================================================================


def test_default_pycharm_root_prefers_explicit_env_override(monkeypatch):
    monkeypatch.setenv(module.PYCHARM_CONFIG_ROOT_ENV, '/tmp/pycharm-config')

    resolved = module.default_pycharm_root()

    assert resolved == '/tmp/pycharm-config'


def test_default_pycharm_root_respects_xdg_config_home_on_linux(monkeypatch, tmp_path):
    home = tmp_path / 'home'
    xdg_config_home = tmp_path / 'xdg-config'
    home.mkdir()
    xdg_config_home.mkdir()
    monkeypatch.delenv(module.PYCHARM_CONFIG_ROOT_ENV, raising=False)
    monkeypatch.delenv(module.JETBRAINS_CONFIG_HOME_ENV, raising=False)
    monkeypatch.setenv(module.XDG_CONFIG_HOME_ENV, str(xdg_config_home))
    monkeypatch.setattr(module.sys, 'platform', 'linux')
    monkeypatch.setattr(module.os.path, 'expanduser', lambda _value: str(home))

    resolved = module.default_pycharm_root('PyCharm2026.1')

    assert resolved == str(xdg_config_home / 'JetBrains' / 'PyCharm2026.1')


def test_default_pycharm_root_uses_windows_roaming_fallback_without_appdata(
    monkeypatch,
    tmp_path,
):
    home = tmp_path / 'home'
    home.mkdir()
    monkeypatch.delenv(module.PYCHARM_CONFIG_ROOT_ENV, raising=False)
    monkeypatch.delenv(module.JETBRAINS_CONFIG_HOME_ENV, raising=False)
    monkeypatch.delenv('APPDATA', raising=False)
    monkeypatch.delenv(module.XDG_CONFIG_HOME_ENV, raising=False)
    monkeypatch.setattr(module.sys, 'platform', 'win32')
    monkeypatch.setattr(module.os.path, 'expanduser', lambda _value: str(home))

    resolved = module.default_pycharm_root('PyCharm2026.1')

    assert resolved == str(home / 'AppData' / 'Roaming' / 'JetBrains' / 'PyCharm2026.1')


def test_default_pycharm_root_uses_jetbrains_config_home_when_present(monkeypatch, tmp_path):
    base = tmp_path / 'jetbrains-config'
    target = base / 'PyCharm2025.3'
    target.mkdir(parents=True)
    monkeypatch.delenv(module.PYCHARM_CONFIG_ROOT_ENV, raising=False)
    monkeypatch.setenv(module.JETBRAINS_CONFIG_HOME_ENV, str(base))
    monkeypatch.delenv(module.XDG_CONFIG_HOME_ENV, raising=False)

    resolved = module.default_pycharm_root('PyCharm2025.3')

    assert resolved == str(target)


def test_default_pycharm_root_prefers_latest_installed_version_without_override(
    monkeypatch,
    tmp_path,
):
    base = tmp_path / 'jetbrains-config'
    (base / 'PyCharm2025.3').mkdir(parents=True)
    latest = base / 'PyCharm2026.1'
    latest.mkdir(parents=True)
    monkeypatch.delenv(module.PYCHARM_CONFIG_ROOT_ENV, raising=False)
    monkeypatch.delenv(module.PYCHARM_VERSION_ENV, raising=False)
    monkeypatch.setenv(module.JETBRAINS_CONFIG_HOME_ENV, str(base))
    monkeypatch.delenv(module.XDG_CONFIG_HOME_ENV, raising=False)

    resolved = module.default_pycharm_root()

    assert resolved == str(latest)


def test_default_pycharm_root_requires_explicit_target_when_no_install_exists(
    monkeypatch,
    tmp_path,
):
    base = tmp_path / 'jetbrains-config'
    base.mkdir(parents=True)
    monkeypatch.delenv(module.PYCHARM_CONFIG_ROOT_ENV, raising=False)
    monkeypatch.delenv(module.PYCHARM_VERSION_ENV, raising=False)
    monkeypatch.setenv(module.JETBRAINS_CONFIG_HOME_ENV, str(base))
    monkeypatch.delenv(module.XDG_CONFIG_HOME_ENV, raising=False)

    with pytest.raises(ValueError, match='No installed PyCharm config directory was found'):
        module.default_pycharm_root()
