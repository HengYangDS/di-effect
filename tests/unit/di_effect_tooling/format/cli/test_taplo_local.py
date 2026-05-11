"""Tests for the local taplo package runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.format.cli.taplo_local as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_build_taplo_command_includes_format_check_defaults(tmp_path: Path) -> None:
    command = module.build_taplo_command(
        tmp_path / 'bin' / 'taplo',
        mode='format',
        config_path=tmp_path / '.config/lint/toml/taplo.toml',
        files=['a.toml', 'b.toml'],
        check=True,
    )

    assert command == [
        str(tmp_path / 'bin' / 'taplo'),
        'format',
        '--check',
        '--config',
        str(tmp_path / '.config/lint/toml/taplo.toml'),
        '--colors',
        'always',
        'a.toml',
        'b.toml',
    ]


def test_resolve_local_binary_prefers_env_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    override_path = tmp_path / 'tools' / 'taplo'
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text('taplo\n', encoding='utf-8')
    monkeypatch.setenv(module.TAPLO_BIN_ENV, str(override_path))

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == override_path.resolve()


def test_resolve_local_binary_prefers_repo_local_candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    candidate = tmp_path / 'var' / 'tmp' / 'ci' / 'bin' / 'taplo'
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text('taplo\n', encoding='utf-8')

    monkeypatch.setattr(
        module,
        'REPO_LOCAL_BINARY_CANDIDATES',
        (Path('var/tmp/ci/bin/taplo'),),
    )
    monkeypatch.delenv(module.TAPLO_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == candidate.resolve()


def test_resolve_local_binary_accepts_command_name_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resolved_path = tmp_path / 'tools' / 'custom-taplo'
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_path.write_text('taplo\n', encoding='utf-8')

    monkeypatch.setenv(module.TAPLO_BIN_ENV, 'custom-taplo')
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: str(resolved_path) if name == 'custom-taplo' else None,
    )

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == resolved_path.resolve()


def test_resolve_local_binary_falls_back_to_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path_binary = tmp_path / 'bin' / 'taplo'
    path_binary.parent.mkdir(parents=True, exist_ok=True)
    path_binary.write_text('taplo\n', encoding='utf-8')

    monkeypatch.delenv(module.TAPLO_BIN_ENV, raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: str(path_binary))
    monkeypatch.setattr(module, 'REPO_LOCAL_BINARY_CANDIDATES', ())

    resolved = module._resolve_local_binary(tmp_path)  # noqa: SLF001

    assert resolved == path_binary.resolve()


def test_emit_binary_install_hints_contains_env_and_platform_guidance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lines = capture_emit_lines(monkeypatch, module)

    module._emit_binary_install_hints()  # noqa: SLF001

    assert any('DI_EFFECT_TAPLO_BIN' in line for line in lines)
    assert any('Linux/macOS' in line for line in lines)
    assert any('PowerShell' in line for line in lines)
    assert any('taplo-windows-x86_64.zip' in line for line in lines)


def test_run_returns_error_when_binary_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lines = capture_emit_lines(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_local_binary', lambda root: None)
    monkeypatch.setattr(module, '_emit_binary_install_hints', lambda: lines.append('Install hints'))

    exit_code = module.run(
        TestNamespace(files=['demo.toml'], config=None, mode='lint', check=False)
    )

    assert exit_code == 1
    assert lines == [
        'taplo binary not found via DI_EFFECT_TAPLO_BIN, repo-local var/tmp|var/tools bin paths, or PATH.',
        'Install hints',
    ]


def test_run_skips_when_no_files_are_provided(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lines = capture_emit_lines(monkeypatch, module)
    binary = tmp_path / 'bin' / 'taplo'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_local_binary', lambda root: binary)

    exit_code = module.run(TestNamespace(files=[], config=None, mode='lint', check=False))

    assert exit_code == 0
    assert lines == ['No TOML files were provided to taplo; skipping.']


def test_run_executes_canonical_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    binary = tmp_path / 'bin' / 'taplo'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_local_binary', lambda root: binary)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'configured'})
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd, env: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                    'env': env,
                }
            )
            or 7
        ),
    )

    exit_code = module.run(
        TestNamespace(
            files=['a.toml', 'b.toml'],
            config='tooling.toml',
            mode='format',
            check=True,
        )
    )

    assert exit_code == 7
    assert captured == {
        'label': 'Running taplo format',
        'command': [
            str(binary),
            'format',
            '--check',
            '--config',
            str(tmp_path / 'tooling.toml'),
            '--colors',
            'always',
            'a.toml',
            'b.toml',
        ],
        'cwd': tmp_path,
        'env': {'PYTHONPATH': 'configured'},
    }
