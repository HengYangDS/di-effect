"""Tests for scripts.env.bootstrap_env."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.env import bootstrap_env as module

# ============================================================================
# Tests
# ============================================================================


def test_venv_python_path_uses_posix_layout(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module.os, 'name', 'posix', raising=False)
    assert module._venv_python_path(tmp_path) == tmp_path / 'bin' / 'python'  # noqa: SLF001


def test_venv_python_path_uses_windows_layout(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module.os, 'name', 'nt', raising=False)
    assert module._venv_python_path(tmp_path) == tmp_path / 'Scripts' / 'python.exe'  # noqa: SLF001


def test_pip_section_binds_install_and_check_to_created_venv(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module.os, 'name', 'posix', raising=False)

    name, lines = module._pip_section(  # noqa: SLF001
        tmp_path,
        None,
        'python3.12',
        'python3.11',
    )

    venv_root = tmp_path / 'var' / 'venvs' / 'dev'
    venv_python = venv_root / 'bin' / 'python'
    assert name == 'pip + venv'
    assert lines[0] == f'python3.12 -m venv {venv_root.as_posix()}'
    assert lines[2] == f'{venv_python.as_posix()} -m pip install --upgrade pip'
    assert lines[3].startswith(f'{venv_python.as_posix()} -c ')
    assert lines[4] == f'{venv_python.as_posix()} -m scripts.checks.check_dev_toolchain_runtime'


def test_uv_section_binds_sync_and_check_to_created_venv(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module.os, 'name', 'posix', raising=False)

    name, lines = module._uv_section(  # noqa: SLF001
        tmp_path,
        None,
        'python3.12',
        'python3.11',
    )

    venv_root = tmp_path / 'var' / 'venvs' / 'dev'
    venv_python = venv_root / 'bin' / 'python'
    assert name == 'uv'
    assert lines[0] == f'uv venv {venv_root.as_posix()} --python python3.12'
    assert (
        lines[1]
        == f'uv pip sync --python {venv_python.as_posix()} .config/requirements/requirements-dev.lock'
    )
    assert lines[2] == f'{venv_python.as_posix()} -m scripts.checks.check_dev_toolchain_runtime'
