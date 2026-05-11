"""Tests for the local gitleaks package CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.lint.cli.gitleaks_local as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_resolve_local_binary_prefers_plain_binary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe_path = bin_dir / 'gitleaks.exe'
    exe_path.write_text('exe\n', encoding='utf-8')
    plain_path = bin_dir / 'gitleaks'
    plain_path.write_text('plain\n', encoding='utf-8')

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == plain_path


def test_resolve_local_binary_accepts_windows_exe(tmp_path: Path) -> None:
    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe_path = bin_dir / 'gitleaks.exe'
    exe_path.write_text('exe\n', encoding='utf-8')

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == exe_path


def test_resolve_local_binary_prefers_env_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    override_path = tmp_path / 'custom' / 'gitleaks'
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text('env\n', encoding='utf-8')
    monkeypatch.setenv(module.GITLEAKS_BINARY_ENV, str(override_path))

    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / 'gitleaks').write_text('repo-local\n', encoding='utf-8')

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == override_path.resolve()


def test_resolve_local_binary_accepts_env_override_command_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(module.GITLEAKS_BINARY_ENV, 'custom-gitleaks')
    resolved_path = tmp_path / 'tools' / 'custom-gitleaks'
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_path.write_text('env-cmd\n', encoding='utf-8')

    bin_dir = tmp_path / '.bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / 'gitleaks').write_text('repo-local\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: str(resolved_path) if name == 'custom-gitleaks' else None,
    )

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == resolved_path.resolve()


def test_resolve_local_binary_falls_back_to_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(module.GITLEAKS_BINARY_ENV, raising=False)
    path_binary = tmp_path / 'tools' / 'gitleaks'
    path_binary.parent.mkdir(parents=True, exist_ok=True)
    path_binary.write_text('path\n', encoding='utf-8')
    monkeypatch.setattr(module, 'find_executable', lambda _name: str(path_binary))

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == path_binary.resolve()


def test_emit_binary_install_hints_contains_posix_and_windows_commands(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lines = capture_emit_lines(monkeypatch, module)

    module._emit_binary_install_hints()  # noqa: SLF001

    assert any('Linux/macOS' in line for line in lines)
    assert any('PowerShell' in line for line in lines)
    assert any('DI_EFFECT_GITLEAKS_BIN' in line for line in lines)
    assert any('windows_x64.zip' in line for line in lines)


def test_run_skips_binary_report_when_binary_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(module, 'run_labeled_command', lambda *args, **kwargs: 0)
    monkeypatch.setattr(module, '_resolve_local_binary', lambda root: None)
    lines = capture_emit_lines(monkeypatch, module)

    exit_code = module.run(TestNamespace(skip_pre_commit=True))

    assert exit_code == 0
    assert lines[0].startswith('gitleaks binary not found via DI_EFFECT_GITLEAKS_BIN')
    assert any(line == 'Install hints:' for line in lines)


def test_run_executes_pre_commit_and_binary_scan(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    binary = tmp_path / '.bin' / 'gitleaks'
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.write_text('bin\n', encoding='utf-8')
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(module, '_resolve_local_binary', lambda root: binary)
    lines = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd, env: (
            calls.append(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                    'env': env,
                }
            )
            or 0
        ),
    )

    exit_code = module.run(TestNamespace(skip_pre_commit=False))

    assert exit_code == 0
    assert calls == [
        {
            'label': 'Running pre-commit gitleaks',
            'command': [
                'di-effect',
                'repo',
                'pre-commit',
                'run',
                '--hook',
                'gitleaks',
                '--all-files',
                '--hook-stage',
                'manual',
                '--color',
            ],
            'cwd': tmp_path,
            'env': {'PYTHONPATH': 'repo'},
        },
        {
            'label': 'Running gitleaks binary scan',
            'command': [
                str(binary),
                'detect',
                '--no-git',
                '--report-format',
                'json',
                '--report-path',
                str(tmp_path / 'var/reports/gitleaks/report.json'),
                '--redact',
            ],
            'cwd': tmp_path,
            'env': {'PYTHONPATH': 'repo'},
        },
    ]
    assert lines == ['Output: var/reports/gitleaks/report.json']
