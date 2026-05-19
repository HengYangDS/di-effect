"""Tests for di_effect_tooling.repo.ci.gitlab_validation."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.gitlab_validation as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_available_gitlab_validators_reports_glab_only() -> None:
    assert module.available_gitlab_validators(
        resolver=lambda name: f'/usr/bin/{name}' if name == 'glab' else None,
        npx_resolver=lambda *_args, **_kwargs: None,
    ) == ('glab',)


def test_resolve_gitlab_ci_local_command_prefers_primary() -> None:
    command = module.resolve_gitlab_ci_local_command(
        resolver=lambda name: '/usr/bin/gitlab-ci-local' if name == 'gitlab-ci-local' else None,
        npx_resolver=lambda *_args, **_kwargs: None,
    )
    assert command == ['/usr/bin/gitlab-ci-local']


def test_resolve_gitlab_ci_local_command_falls_back_to_npx() -> None:
    command = module.resolve_gitlab_ci_local_command(
        resolver=lambda _name: None,
        npx_resolver=lambda package, install_hint, required=False: [
            '/usr/bin/npx',
            '--yes',
            package,
        ],
    )
    assert command[:2] == ['/usr/bin/npx', '--yes']


def test_resolve_gitlab_ci_local_command_raises_127_when_unavailable() -> None:
    with pytest.raises(SystemExit) as exc:
        module.resolve_gitlab_ci_local_command(
            resolver=lambda _name: None,
            npx_resolver=lambda *_args, **_kwargs: None,
        )
    assert exc.value.code == 127


def test_auto_backend_requires_available_validator(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        module.build_gitlab_validation_command(
            root=tmp_path,
            validator='auto',
            pipeline_file='.gitlab-ci.yml',
            resolver=lambda _name: None,
            npx_resolver=lambda *_args, **_kwargs: None,
            auth_checker=lambda _root: False,
        )

    assert exc.value.code == 127


def test_auto_backend_falls_back_to_gitlab_ci_local_when_glab_auth_unusable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='auto',
        pipeline_file='.gitlab-ci.yml',
        resolver=lambda name: f'/usr/bin/{name}' if name in {'glab', 'gitlab-ci-local'} else None,
        npx_resolver=lambda *_args, **_kwargs: None,
        auth_checker=lambda _root: False,
    )

    assert command == [
        '/usr/bin/gitlab-ci-local',
        '--file',
        '.gitlab-ci.yml',
        '--list',
    ]


def test_auto_backend_rejects_gitlab_ci_local_in_hosted_ci_without_docker(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)

    with pytest.raises(SystemExit) as exc:
        module.build_gitlab_validation_command(
            root=tmp_path,
            validator='auto',
            pipeline_file='.gitlab-ci.yml',
            resolver=lambda name: f'/usr/bin/{name}' if name == 'npx' else None,
            npx_resolver=lambda *_args, **_kwargs: ['/usr/bin/npx', '--yes', 'gitlab-ci-local'],
            auth_checker=lambda _root: False,
        )

    assert exc.value.code == 127


def test_auto_backend_uses_gitlab_ci_local_in_hosted_ci_when_docker_ready(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    monkeypatch.setattr(module, 'run_command', lambda *args, **kwargs: command_result())

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='auto',
        pipeline_file='.gitlab-ci.yml',
        resolver=lambda name: f'/usr/bin/{name}' if name in {'docker', 'npx'} else None,
        npx_resolver=lambda *_args, **_kwargs: ['/usr/bin/npx', '--yes', 'gitlab-ci-local'],
        auth_checker=lambda _root: False,
    )

    assert command == [
        '/usr/bin/npx',
        '--yes',
        'gitlab-ci-local',
        '--file',
        '.gitlab-ci.yml',
        '--list',
    ]


def test_build_glab_validation_command_includes_official_flags(tmp_path: Path) -> None:
    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='glab',
        pipeline_file='.gitlab-ci.yml',
        dry_run=True,
        include_jobs=True,
        ref='main',
        extra_args=['--format', 'json'],
        resolver=lambda name: '/usr/bin/glab' if name == 'glab' else None,
        auth_checker=lambda _root: True,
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


def test_build_glab_validation_command_uses_explicit_repo_target_when_gitlab_host_set(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('GITLAB_HOST', 'gitlab.example.test:18086')
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *args, **kwargs: command_result(
            stdout='ssh://git@gitlab.example.test:1122/cfi-data-foundation/di-effect.git\n'
        ),
    )

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='glab',
        pipeline_file='.gitlab-ci.yml',
        resolver=lambda name: '/usr/bin/glab' if name == 'glab' else '/usr/bin/git',
        auth_checker=lambda _root: True,
    )

    assert command == [
        '/usr/bin/glab',
        'ci',
        'lint',
        '--repo',
        'https://gitlab.example.test:18086/cfi-data-foundation/di-effect',
        '.gitlab-ci.yml',
    ]


def test_build_glab_validation_command_uses_glab_auth_status_when_gitlab_host_unset(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv('GITLAB_HOST', raising=False)

    def _fake_run(command: Sequence[str], **_kwargs: object) -> object:
        if list(command[-2:]) == ['auth', 'status']:
            return command_result(
                stdout='gitlab.example.test:18086\n'
                '  ✓ Logged in to gitlab.example.test:18086 as hengyang (keyring)\n'
                '  ✓ REST API Endpoint: http://gitlab.example.test:18086/api/v4/\n'
            )
        if list(command[1:4]) == ['config', '--get', 'remote.origin.url']:
            return command_result(
                stdout='ssh://git@gitlab.example.test:1122/cfi-data-foundation/di-effect.git\n'
            )
        raise AssertionError(command)

    monkeypatch.setattr(module, 'run_command', _fake_run)

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='glab',
        pipeline_file='.gitlab-ci.yml',
        resolver=lambda name: f'/usr/bin/{name}' if name in {'glab', 'git'} else None,
        auth_checker=lambda _root: True,
    )

    assert command == [
        '/usr/bin/glab',
        'ci',
        'lint',
        '--repo',
        'http://gitlab.example.test:18086/cfi-data-foundation/di-effect',
        '.gitlab-ci.yml',
    ]


def test_build_gitlab_ci_local_validation_command_uses_list_mode(tmp_path: Path) -> None:
    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='gitlab-ci-local',
        pipeline_file='.gitlab-ci.yml',
        dry_run=True,
        include_jobs=True,
        extra_args=['--variable', 'demo=1'],
        resolver=lambda name: '/usr/bin/gitlab-ci-local' if name == 'gitlab-ci-local' else None,
        npx_resolver=lambda *_args, **_kwargs: None,
    )

    assert command == [
        '/usr/bin/gitlab-ci-local',
        '--file',
        '.gitlab-ci.yml',
        '--list',
        '--variable',
        'demo=1',
    ]


def test_invalid_backend_rejected(tmp_path: Path) -> None:
    with pytest.raises(
        ValueError,
        match='validator must be one of: auto, glab, gitlab-ci-local, none',
    ):
        module.build_gitlab_validation_command(
            root=tmp_path,
            validator='bogus',
            pipeline_file='.gitlab-ci.yml',
        )
