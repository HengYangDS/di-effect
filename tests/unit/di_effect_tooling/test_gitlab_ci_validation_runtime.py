"""Tests for di_effect_tooling.repo.gitlab_ci_validation_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.gitlab_ci_validation_runtime as module

# ============================================================================
# Tests
# ============================================================================


def test_available_gitlab_validators_reports_glab_only():
    assert module.available_gitlab_validators(
        resolver=lambda name: '/usr/bin/{0}'.format(name) if name == 'glab' else None,
        npx_resolver=lambda *_args, **_kwargs: None,
    ) == ('glab',)


def test_auto_backend_requires_available_validator(tmp_path: Path):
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
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='auto',
        pipeline_file='.gitlab-ci.yml',
        resolver=lambda name: (
            '/usr/bin/{0}'.format(name) if name in {'glab', 'gitlab-ci-local'} else None
        ),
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
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)

    with pytest.raises(SystemExit) as exc:
        module.build_gitlab_validation_command(
            root=tmp_path,
            validator='auto',
            pipeline_file='.gitlab-ci.yml',
            resolver=lambda name: '/usr/bin/{0}'.format(name) if name == 'npx' else None,
            npx_resolver=lambda *_args, **_kwargs: ['/usr/bin/npx', '--yes', 'gitlab-ci-local'],
            auth_checker=lambda _root: False,
        )

    assert exc.value.code == 127


def test_auto_backend_uses_gitlab_ci_local_in_hosted_ci_when_docker_ready(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    monkeypatch.setattr(
        module, 'run_command', lambda *args, **kwargs: SimpleNamespace(returncode=0)
    )

    command = module.build_gitlab_validation_command(
        root=tmp_path,
        validator='auto',
        pipeline_file='.gitlab-ci.yml',
        resolver=lambda name: '/usr/bin/{0}'.format(name) if name in {'docker', 'npx'} else None,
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


def test_glab_auth_usable_rejects_gitlab_host_remote_mismatch(monkeypatch, tmp_path: Path):
    monkeypatch.setenv('GITLAB_HOST', 'gitlab.example.com')
    monkeypatch.setattr(
        module.subprocess,
        'run',
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout='origin\tssh://git@gitlab-alt.example.com/group/project.git (fetch)\n',
        ),
    )
    called = []

    def fake_run_command(*_args, **_kwargs):
        called.append(True)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    usable = module._glab_auth_usable(  # noqa: SLF001
        tmp_path,
        resolver=lambda name: '/usr/bin/glab' if name == 'glab' else None,
    )

    assert usable is False
    assert called == []


def test_glab_auth_usable_accepts_gitlab_host_remote_match(monkeypatch, tmp_path: Path):
    monkeypatch.setenv('GITLAB_HOST', 'https://gitlab.example.com')
    monkeypatch.setattr(
        module.subprocess,
        'run',
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout='origin\tgit@gitlab.example.com:group/project.git (fetch)\n',
        ),
    )
    commands = []

    def fake_run_command(command, **_kwargs):
        commands.append(command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    usable = module._glab_auth_usable(  # noqa: SLF001
        tmp_path,
        resolver=lambda name: '/usr/bin/glab' if name == 'glab' else None,
    )

    assert usable is True
    assert commands == [['/usr/bin/glab', 'auth', 'status']]


def test_build_glab_validation_command_includes_official_flags(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setattr(
        module.subprocess,
        'run',
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout='origin\tgit@gitlab.example.com:group/project.git (fetch)\n',
        ),
    )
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
        '-R',
        'group/project',
        '--dry-run',
        '--include-jobs',
        '--ref',
        'main',
        '--format',
        'json',
    ]


def test_extract_remote_repo_selector_supports_ssh_url_with_port():
    assert (
        module._extract_remote_repo_selector(  # noqa: SLF001
            'ssh://git@gitlab.example.com:1122/group/project.git'
        )
        == 'group/project'
    )


def test_build_gitlab_ci_local_validation_command_uses_list_mode(tmp_path: Path):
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


def test_invalid_backend_rejected(tmp_path: Path):
    with pytest.raises(
        ValueError,
        match='validator must be one of: auto, glab, gitlab-ci-local, none',
    ):
        module.build_gitlab_validation_command(
            root=tmp_path,
            validator='bogus',
            pipeline_file='.gitlab-ci.yml',
        )
