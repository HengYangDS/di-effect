"""Tests for the local gitleaks package CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

import shlex
from pathlib import Path
from typing import Any

import pytest
import yaml

import di_effect_tooling.lint.cli.gitleaks_local as module
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._namespace import TestNamespace
from tests._tooling_output_capture import capture_emit_lines

# ============================================================================
# Test Data
# ============================================================================

_HOSTED_GITLEAKS_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
    Path('.config/ci/templates/hosted/github-actions.yml'),
    Path('.github/workflows/ci.yml'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _load_pre_commit_hook(
    root: Path,
    *,
    hook_id: str,
    alias: str | None = None,
) -> dict[str, Any]:
    payload = yaml.safe_load((root / '.pre-commit-config.yaml').read_text(encoding='utf-8'))
    matches = []
    for repo in payload['repos']:
        matches.extend(
            hook
            for hook in repo.get('hooks', [])
            if hook.get('id') == hook_id and hook.get('alias') == alias
        )
    assert len(matches) == 1
    return matches[0]


def _extract_gitleaks_hook_invocations(content: str) -> list[dict[str, str]]:
    invocations = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if line.startswith('- '):
            line = line[2:].strip()
        if '--hook-stage' not in line:
            continue
        tokens = shlex.split(line, posix=True)
        if _tokens_select_local_gitleaks_wrapper(tokens):
            invocations.append(
                {
                    'config': _token_after(tokens, '--pre-commit-config'),
                    'stage': _token_after(tokens, '--hook-stage'),
                }
            )
    return invocations


def _tokens_select_local_gitleaks_wrapper(tokens: list[str]) -> bool:
    return (
        tokens[:4] == ['di-effect', 'repo', 'pre-commit', 'run']
        and '--hook' in tokens
        and _token_after(tokens, '--hook') == 'gitleaks'
        and '--pre-commit-config' in tokens
    )


def _token_after(tokens: list[str], option: str) -> str:
    index = tokens.index(option) + 1
    return tokens[index]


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


def test_run_skips_binary_report_when_requested(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd, env: calls.append(label) or 0,
    )
    monkeypatch.setattr(
        module,
        '_resolve_local_binary',
        lambda root: pytest.fail('binary resolution should be skipped'),
    )

    exit_code = module.run(TestNamespace(skip_pre_commit=False, skip_binary=True))

    assert exit_code == 0
    assert calls == ['Running pre-commit gitleaks']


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
                '--pre-commit-config',
                '.pre-commit-config.yaml',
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
                '--config',
                '.gitleaks.toml',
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


def test_local_gitleaks_stage_contract_keeps_manual_scan_and_adds_staged_guards() -> None:
    root = repo_root()
    manual = _load_pre_commit_hook(root, hook_id='gitleaks')
    manual_stages = manual.get('stages') or []
    manual_args = manual.get('args') or []

    assert 'manual' in manual_stages
    assert '--config' in manual_args
    assert '.gitleaks.toml' in manual_args
    assert (root / '.gitleaks.toml').is_file()
    assert _extract_gitleaks_hook_invocations(' '.join(module._build_pre_commit_command())) == [  # noqa: SLF001
        {'config': '.pre-commit-config.yaml', 'stage': 'manual'}
    ]

    for config_name in ('.pre-commit-config.yaml', '.pre-commit-fast.yaml'):
        payload = yaml.safe_load((root / config_name).read_text(encoding='utf-8'))
        staged = [
            hook
            for repo in payload['repos']
            if repo.get('repo') == 'https://github.com/gitleaks/gitleaks'
            for hook in repo.get('hooks', [])
            if hook.get('alias') == 'gitleaks-staged'
        ]

        assert staged == [
            {
                'id': 'gitleaks',
                'alias': 'gitleaks-staged',
                'entry': 'gitleaks protect',
                'args': [
                    '--staged',
                    '--source',
                    '.',
                    '--config',
                    '.gitleaks.toml',
                    '--redact',
                    '--no-banner',
                ],
                'pass_filenames': False,
                'stages': ['pre-commit'],
            }
        ]


def test_hosted_gitleaks_surfaces_use_binary_config_without_pre_commit_hook() -> None:
    root = repo_root()
    for rel_path in _HOSTED_GITLEAKS_SURFACES:
        content = (root / rel_path).read_text(encoding='utf-8')
        assert '--config .gitleaks.toml' in content
        assert 'pre-commit run gitleaks' not in content
        assert _extract_gitleaks_hook_invocations(content) == []
