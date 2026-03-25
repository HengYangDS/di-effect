"""Tests for scripts.run.run_gitleaks_local helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_gitleaks_local

# ============================================================================
# Tests
# ============================================================================


def test_resolve_local_binary_prefers_plain_binary(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(run_gitleaks_local, 'SCRIPT_ROOT', tmp_path)
    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe_path = bin_dir / 'gitleaks.exe'
    exe_path.write_text('exe\n', encoding='utf-8')
    plain_path = bin_dir / 'gitleaks'
    plain_path.write_text('plain\n', encoding='utf-8')

    resolved = run_gitleaks_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == plain_path


def test_resolve_local_binary_accepts_windows_exe(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(run_gitleaks_local, 'SCRIPT_ROOT', tmp_path)
    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe_path = bin_dir / 'gitleaks.exe'
    exe_path.write_text('exe\n', encoding='utf-8')

    resolved = run_gitleaks_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == exe_path


def test_resolve_local_binary_prefers_env_override(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(run_gitleaks_local, 'SCRIPT_ROOT', tmp_path)
    override_path = tmp_path / 'custom' / 'gitleaks'
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text('env\n', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_GITLEAKS_BIN', str(override_path))

    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / 'gitleaks').write_text('repo-local\n', encoding='utf-8')

    resolved = run_gitleaks_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == override_path.resolve()


def test_resolve_local_binary_accepts_env_override_command_name(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(run_gitleaks_local, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.setenv('DI_EFFECT_GITLEAKS_BIN', 'custom-gitleaks')
    resolved_path = tmp_path / 'tools' / 'custom-gitleaks'
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_path.write_text('env-cmd\n', encoding='utf-8')

    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / 'gitleaks').write_text('repo-local\n', encoding='utf-8')
    monkeypatch.setattr(
        run_gitleaks_local,
        'find_executable',
        lambda name: str(resolved_path) if name == 'custom-gitleaks' else None,
    )

    resolved = run_gitleaks_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == resolved_path.resolve()


def test_resolve_local_binary_falls_back_to_path(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(run_gitleaks_local, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.delenv('DI_EFFECT_GITLEAKS_BIN', raising=False)
    path_binary = tmp_path / 'tools' / 'gitleaks'
    path_binary.parent.mkdir(parents=True, exist_ok=True)
    path_binary.write_text('path\n', encoding='utf-8')
    monkeypatch.setattr(run_gitleaks_local, 'find_executable', lambda _name: str(path_binary))

    resolved = run_gitleaks_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == path_binary.resolve()


def test_emit_binary_install_hints_contains_posix_and_windows_commands(monkeypatch):
    lines = []
    monkeypatch.setattr(run_gitleaks_local, 'emit_line', lines.append)
    run_gitleaks_local._emit_binary_install_hints()  # noqa: SLF001

    assert any('Linux/macOS' in line for line in lines)
    assert any('PowerShell' in line for line in lines)
    assert any('DI_EFFECT_GITLEAKS_BIN' in line for line in lines)
    assert any('windows_x64.zip' in line for line in lines)
