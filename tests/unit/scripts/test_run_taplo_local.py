"""Tests for scripts.run.run_taplo_local helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_taplo_local

# ============================================================================
# Tests
# ============================================================================


def test_resolve_local_binary_prefers_env_override(tmp_path: Path, monkeypatch):
    override_path = tmp_path / 'tools' / 'taplo'
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text('taplo\n', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_TAPLO_BIN', str(override_path))

    resolved = run_taplo_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == override_path.resolve()


def test_resolve_local_binary_prefers_repo_local_candidate(tmp_path: Path, monkeypatch):
    candidate = tmp_path / 'var' / 'tmp' / 'ci' / 'bin' / 'taplo'
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text('taplo\n', encoding='utf-8')
    monkeypatch.setattr(run_taplo_local, 'REPO_LOCAL_BINARY_CANDIDATES', (candidate,))
    monkeypatch.delenv('DI_EFFECT_TAPLO_BIN', raising=False)
    monkeypatch.setattr(run_taplo_local, 'find_executable', lambda _name: None)

    resolved = run_taplo_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == candidate.resolve()


def test_resolve_local_binary_accepts_command_name_override(tmp_path: Path, monkeypatch):
    resolved_path = tmp_path / 'tools' / 'custom-taplo'
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_path.write_text('taplo\n', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_TAPLO_BIN', 'custom-taplo')
    monkeypatch.setattr(
        run_taplo_local,
        'find_executable',
        lambda name: str(resolved_path) if name == 'custom-taplo' else None,
    )

    resolved = run_taplo_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == resolved_path.resolve()


def test_resolve_local_binary_falls_back_to_path(monkeypatch, tmp_path: Path):
    path_binary = tmp_path / 'bin' / 'taplo'
    path_binary.parent.mkdir(parents=True, exist_ok=True)
    path_binary.write_text('taplo\n', encoding='utf-8')
    monkeypatch.delenv('DI_EFFECT_TAPLO_BIN', raising=False)
    monkeypatch.setattr(run_taplo_local, 'find_executable', lambda _name: str(path_binary))
    monkeypatch.setattr(run_taplo_local, 'REPO_LOCAL_BINARY_CANDIDATES', ())

    resolved = run_taplo_local._resolve_local_binary()  # noqa: SLF001
    assert resolved == path_binary.resolve()


def test_emit_binary_install_hints_contains_env_and_platform_guidance(monkeypatch):
    lines = []
    monkeypatch.setattr(run_taplo_local, 'emit_line', lines.append)

    run_taplo_local._emit_binary_install_hints()  # noqa: SLF001

    assert any('DI_EFFECT_TAPLO_BIN' in line for line in lines)
    assert any('Linux/macOS' in line for line in lines)
    assert any('PowerShell' in line for line in lines)
    assert any('taplo-windows-x86_64.zip' in line for line in lines)
