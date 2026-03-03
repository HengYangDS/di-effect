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


def test_emit_binary_install_hints_contains_posix_and_windows_commands(monkeypatch):
    lines = []
    monkeypatch.setattr(run_gitleaks_local, 'emit_line', lines.append)
    run_gitleaks_local._emit_binary_install_hints()  # noqa: SLF001

    assert any('Linux/macOS' in line for line in lines)
    assert any('PowerShell' in line for line in lines)
    assert any('windows_x64.zip' in line for line in lines)
