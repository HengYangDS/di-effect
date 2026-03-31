"""Tests for scripts.maintenance.hosted_ci_validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from scripts.maintenance import hosted_ci_validation as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_target_selection_rejects_unknown_target():
    with pytest.raises(ValueError, match='target must be one of: all, github, gitlab'):
        module._resolve_target_selection('bogus')  # noqa: SLF001


def test_build_github_validation_command_includes_extra_args(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: '/usr/bin/actionlint' if name == 'actionlint' else None,
    )

    command = module._build_github_validation_command(  # noqa: SLF001
        root=tmp_path,
        workflow_files=['.github/workflows/ci.yml'],
        extra_args=['-color'],
    )

    assert command == [
        '/usr/bin/actionlint',
        str((tmp_path / '.github' / 'workflows' / 'ci.yml').resolve()),
        '-color',
    ]


def test_run_cli_skips_when_no_targets_exist(monkeypatch, tmp_path: Path):
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'list_workflow_style_targets', lambda _root: [])
    monkeypatch.setattr(module, 'list_gitlab_ci_targets', lambda _root: [])
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run_cli(  # noqa: SLF001
        type(
            'Args',
            (),
            {
                'target': 'all',
                'github_workflow': None,
                'github_extra_args': None,
                'gitlab_pipeline_file': None,
                'gitlab_validator': 'auto',
                'gitlab_dry_run': False,
                'gitlab_include_jobs': False,
                'gitlab_ref': '',
                'gitlab_extra_args': None,
            },
        )()
    )

    assert exit_code == 0
    assert emitted == [
        'GitHub workflow validation skipped (no workflow targets).',
        'GitLab CI validation skipped (no pipeline targets).',
        'Hosted CI validation skipped (no validation targets executed).',
    ]


def test_run_cli_runs_github_and_gitlab_validators(monkeypatch, tmp_path: Path):
    emitted = []
    calls = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module, 'list_workflow_style_targets', lambda _root: [Path('.github/workflows/ci.yml')]
    )
    monkeypatch.setattr(module, 'list_gitlab_ci_targets', lambda _root: [Path('.gitlab-ci.yml')])
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    def _fake_run_github(**kwargs):  # noqa: ANN001
        calls.append(('github', kwargs))
        return 0

    def _fake_run_gitlab(**kwargs):  # noqa: ANN001
        calls.append(('gitlab', kwargs))
        return 0

    monkeypatch.setattr(module, '_run_github_validation', _fake_run_github)
    monkeypatch.setattr(module, '_run_gitlab_validation_targets', _fake_run_gitlab)

    exit_code = module._run_cli(  # noqa: SLF001
        type(
            'Args',
            (),
            {
                'target': 'all',
                'github_workflow': None,
                'github_extra_args': ['-color'],
                'gitlab_pipeline_file': None,
                'gitlab_validator': 'auto',
                'gitlab_dry_run': True,
                'gitlab_include_jobs': True,
                'gitlab_ref': 'main',
                'gitlab_extra_args': ['--format', 'json'],
            },
        )()
    )

    assert exit_code == 0
    assert calls == [
        (
            'github',
            {
                'root': tmp_path,
                'workflow_files': ['.github/workflows/ci.yml'],
                'extra_args': ['-color'],
            },
        ),
        (
            'gitlab',
            {
                'root': tmp_path,
                'pipeline_files': ['.gitlab-ci.yml'],
                'validator': 'auto',
                'dry_run': True,
                'include_jobs': True,
                'ref': 'main',
                'extra_args': ['--format', 'json'],
            },
        ),
    ]
    assert emitted[-1] == 'Hosted CI validation passed (github=1, gitlab=1).'


def test_run_cli_returns_127_when_actionlint_missing(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module, 'list_workflow_style_targets', lambda _root: [Path('.github/workflows/ci.yml')]
    )
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    exit_code = module._run_cli(  # noqa: SLF001
        type(
            'Args',
            (),
            {
                'target': 'github',
                'github_workflow': None,
                'github_extra_args': None,
                'gitlab_pipeline_file': None,
                'gitlab_validator': 'auto',
                'gitlab_dry_run': False,
                'gitlab_include_jobs': False,
                'gitlab_ref': '',
                'gitlab_extra_args': None,
            },
        )()
    )

    assert exit_code == 127


def test_run_cli_skips_gitlab_when_hosted_ci_has_no_safe_auto_backend(
    monkeypatch,
    tmp_path: Path,
):
    emitted = []
    monkeypatch.setenv('GITLAB_CI', 'true')
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module, 'list_workflow_style_targets', lambda _root: [Path('.github/workflows/ci.yml')]
    )
    monkeypatch.setattr(module, 'list_gitlab_ci_targets', lambda _root: [Path('.gitlab-ci.yml')])
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(module, '_run_github_validation', lambda **_kwargs: 0)
    monkeypatch.setattr(
        module,
        '_run_gitlab_validation_targets',
        lambda **_kwargs: (_ for _ in ()).throw(SystemExit(127)),
    )

    exit_code = module._run_cli(  # noqa: SLF001
        type(
            'Args',
            (),
            {
                'target': 'all',
                'github_workflow': None,
                'github_extra_args': None,
                'gitlab_pipeline_file': None,
                'gitlab_validator': 'auto',
                'gitlab_dry_run': True,
                'gitlab_include_jobs': True,
                'gitlab_ref': '',
                'gitlab_extra_args': None,
            },
        )()
    )

    assert exit_code == 0
    assert emitted == [
        'GitLab CI validation skipped (no CI-safe validator backend available in hosted CI).',
        'Hosted CI validation passed (github=1, gitlab=0).',
    ]
