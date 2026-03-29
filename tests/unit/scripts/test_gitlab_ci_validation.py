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

    assert module.available_gitlab_validators() == ('glab',)
    assert module.resolve_gitlab_validator_backend('auto') == 'glab'


def test_resolve_auto_requires_glab(monkeypatch):
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    with pytest.raises(SystemExit) as exc:
        module.resolve_gitlab_validator_backend('auto')

    assert exc.value.code == 127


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


def test_invalid_backend_rejected():
    with pytest.raises(ValueError, match='validator must be one of: auto, glab, none'):
        module.build_gitlab_validation_command(
            root=Path('.'),
            validator='bogus',
            pipeline_file='.gitlab-ci.yml',
        )
