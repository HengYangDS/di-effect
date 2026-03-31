"""Tests for scripts.maintenance.gitlab_ci_validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import gitlab_ci_validation as module

# ============================================================================
# Tests
# ============================================================================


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
        'list_gitlab_ci_targets',
        lambda _root: [Path('.gitlab-ci.yml'), Path('.config/ci/gitlab-ci.local.yml')],
    )
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    def _fake_run(**kwargs):  # noqa: ANN001
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(module, 'run_gitlab_validation', _fake_run)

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


def test_run_cli_skips_unavailable_auto_backend_in_hosted_ci(monkeypatch, tmp_path: Path):
    emitted = []
    monkeypatch.setenv('GITLAB_CI', 'true')
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'list_gitlab_ci_targets', lambda _root: [Path('.gitlab-ci.yml')])
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        'run_gitlab_validation',
        lambda **_kwargs: (_ for _ in ()).throw(SystemExit(127)),
    )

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
                'extra_args': None,
            },
        )()
    )

    assert exit_code == 0
    assert emitted == [
        'GitLab CI validation skipped (no CI-safe validator backend available in hosted CI).'
    ]
