"""Tests for scripts.maintenance.gitlab_ci_validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from scripts.maintenance import gitlab_ci_validation as module

# ============================================================================
# Tests
# ============================================================================


def test_list_gitlab_ci_targets_returns_existing_defaults(tmp_path: Path):
    (tmp_path / '.gitlab-ci.yml').write_text('stages: []\n', encoding='utf-8')
    local_dir = tmp_path / '.config' / 'ci'
    local_dir.mkdir(parents=True, exist_ok=True)
    (local_dir / 'gitlab-ci.local.yml').write_text('stages: []\n', encoding='utf-8')

    targets = module.list_gitlab_ci_targets(tmp_path)

    assert targets == [
        Path('.gitlab-ci.yml'),
        Path('.config/ci/gitlab-ci.local.yml'),
    ]


def test_available_gitlab_validators_reports_glab_only(monkeypatch):
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: '/usr/bin/{0}'.format(name) if name == 'glab' else None,
    )
    monkeypatch.setattr(module, 'resolve_npx_command', lambda *_args, **_kwargs: None)

    assert module.available_gitlab_validators() == ('glab',)
    monkeypatch.setattr(module, '_glab_auth_usable', lambda _root=None: True)
    assert module.resolve_gitlab_validator_backend('auto') == 'glab'


def test_resolve_auto_requires_glab(monkeypatch):
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.setattr(module, 'resolve_npx_command', lambda *_args, **_kwargs: None)

    with pytest.raises(SystemExit) as exc:
        module.resolve_gitlab_validator_backend('auto')

    assert exc.value.code == 127


def test_resolve_auto_falls_back_to_gitlab_ci_local_when_glab_auth_unusable(monkeypatch):
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: '/usr/bin/{0}'.format(name) if name in {'glab', 'gitlab-ci-local'} else None,
    )
    monkeypatch.setattr(module, '_glab_auth_usable', lambda _root=None: False)

    assert module.resolve_gitlab_validator_backend('auto') == 'gitlab-ci-local'


def test_build_glab_validation_command_includes_official_flags(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: '/usr/bin/glab' if name == 'glab' else None,
    )

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='glab',
        pipeline_file='.gitlab-ci.yml',
        dry_run=True,
        include_jobs=True,
        ref='main',
        extra_args=['--format', 'json'],
    )

    assert command == [
        '/usr/bin/glab',
        'ci',
        'lint',
        '.gitlab-ci.yml',
        '--dry-run',
        '--include-jobs',
        '--ref',
        'main',
        '--format',
        'json',
    ]


def test_build_gitlab_ci_local_validation_command_uses_list_mode(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        module, '_resolve_gitlab_ci_local_command', lambda: ['/usr/bin/gitlab-ci-local']
    )

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='gitlab-ci-local',
        pipeline_file='.gitlab-ci.yml',
        dry_run=True,
        include_jobs=True,
        extra_args=['--variable', 'demo=1'],
    )

    assert command == [
        '/usr/bin/gitlab-ci-local',
        '--file',
        '.gitlab-ci.yml',
        '--list',
        '--variable',
        'demo=1',
    ]


def test_invalid_backend_rejected():
    with pytest.raises(
        ValueError, match='validator must be one of: auto, glab, gitlab-ci-local, none'
    ):
        module.build_gitlab_validation_command(
            root=Path('.'),
            validator='bogus',
            pipeline_file='.gitlab-ci.yml',
        )


def test_run_cli_skips_when_validator_none(monkeypatch, tmp_path: Path):
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run_cli(  # noqa: SLF001
        type(
            'Args',
            (),
            {
                'pipeline_file': None,
                'validator': 'none',
                'dry_run': False,
                'include_jobs': False,
                'ref': '',
                'extra_args': None,
            },
        )()
    )

    assert exit_code == 0
    assert emitted == ['GitLab CI validation skipped (validator=none).']


def test_run_cli_discovers_targets_and_runs_each(monkeypatch, tmp_path: Path):
    emitted = []
    calls = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_list_gitlab_ci_targets',
        lambda _root: [Path('.gitlab-ci.yml'), Path('.config/ci/gitlab-ci.local.yml')],
    )
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    def _fake_run(**kwargs):  # noqa: ANN001
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(module, '_run_gitlab_validation', _fake_run)

    exit_code = module._run_cli(  # noqa: SLF001
        type(
            'Args',
            (),
            {
                'pipeline_file': None,
                'validator': 'auto',
                'dry_run': True,
                'include_jobs': True,
                'ref': '',
                'extra_args': ['--format', 'json'],
            },
        )()
    )

    assert exit_code == 0
    assert [row['pipeline_file'] for row in calls] == [
        '.gitlab-ci.yml',
        '.config/ci/gitlab-ci.local.yml',
    ]
    assert all(row['dry_run'] is True for row in calls)
    assert all(row['include_jobs'] is True for row in calls)
    assert emitted[-1] == 'GitLab CI validation passed for 2 target(s).'
