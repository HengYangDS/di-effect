"""Tests for scripts.run.run_gitlab_ci_local."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.run import run_gitlab_ci_local

# ============================================================================
# Tests
# ============================================================================


def test_resolve_executable_prefers_primary(monkeypatch):
    monkeypatch.setattr(
        run_gitlab_ci_local,
        'find_executable',
        lambda name: '/usr/bin/gitlab-ci-local' if name == 'gitlab-ci-local' else None,
    )
    command = run_gitlab_ci_local._resolve_executable()  # noqa: SLF001
    assert command == ['/usr/bin/gitlab-ci-local']


def test_resolve_executable_falls_back_to_npx(monkeypatch):
    monkeypatch.setattr(run_gitlab_ci_local, 'find_executable', lambda _name: None)
    monkeypatch.setattr(
        run_gitlab_ci_local,
        'resolve_npx_command',
        lambda package, install_hint: ['/usr/bin/npx', '--yes', package],
    )
    command = run_gitlab_ci_local._resolve_executable()  # noqa: SLF001
    assert command[:2] == ['/usr/bin/npx', '--yes']


def test_resolve_executable_raises_127_when_npx_resolution_fails(monkeypatch):
    monkeypatch.setattr(run_gitlab_ci_local, 'find_executable', lambda _name: None)

    def _raise_system_exit(package, install_hint):  # noqa: ANN001
        _ = (package, install_hint)
        raise SystemExit(1)

    monkeypatch.setattr(run_gitlab_ci_local, 'resolve_npx_command', _raise_system_exit)

    try:
        run_gitlab_ci_local._resolve_executable()  # noqa: SLF001
    except SystemExit as exc:
        assert exc.code == 127
    else:
        raise AssertionError('expected SystemExit')


def test_build_command_includes_job_and_flags(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_resolve_executable',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )
    args = SimpleNamespace(
        pipeline_file='.gitlab-ci.yml',
        job='policy',
        list_jobs=True,
        dry_run=True,
        extra_args=['--shell-isolation'],
    )
    command = run_gitlab_ci_local._build_command(  # noqa: SLF001
        root=tmp_path,
        args=args,
    )
    assert command[0] == '/usr/bin/gitlab-ci-local'
    assert '--file' in command
    assert '--list' in command
    assert '--dry-run' in command
    assert 'policy' in command


def test_build_command_keeps_relative_pipeline_path(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_resolve_executable',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )
    args = SimpleNamespace(
        pipeline_file='.gitlab-ci.yml',
        job='',
        list_jobs=False,
        dry_run=False,
        extra_args=[],
    )
    command = run_gitlab_ci_local._build_command(  # noqa: SLF001
        root=tmp_path,
        args=args,
    )
    file_index = command.index('--file') + 1
    assert command[file_index] == '.gitlab-ci.yml'


def test_build_command_forces_shell_executor_inside_docker_gate(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_resolve_executable',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )
    monkeypatch.setenv('DI_EFFECT_IN_DOCKER_GATE', '1')
    args = SimpleNamespace(
        pipeline_file='.gitlab-ci.yml',
        job='',
        list_jobs=False,
        dry_run=False,
        extra_args=[],
    )

    command = run_gitlab_ci_local._build_command(  # noqa: SLF001
        root=tmp_path,
        args=args,
    )

    assert '--force-shell-executor' in command


def test_build_command_respects_explicit_shell_executor_override(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_resolve_executable',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )
    monkeypatch.setenv('DI_EFFECT_IN_DOCKER_GATE', '1')
    args = SimpleNamespace(
        pipeline_file='.gitlab-ci.yml',
        job='',
        list_jobs=False,
        dry_run=False,
        extra_args=['--no-force-shell-executor'],
    )

    command = run_gitlab_ci_local._build_command(  # noqa: SLF001
        root=tmp_path,
        args=args,
    )

    assert command.count('--force-shell-executor') == 0
    assert '--no-force-shell-executor' in command


def test_cleanup_transient_builds_removes_gitlab_build_dir(tmp_path):
    builds_dir = tmp_path / '.gitlab-ci-local' / 'builds' / 'nested'
    builds_dir.mkdir(parents=True)
    (builds_dir / 'artifact.txt').write_text('artifact', encoding='utf-8')

    run_gitlab_ci_local._cleanup_transient_builds(tmp_path)  # noqa: SLF001

    assert not (tmp_path / '.gitlab-ci-local' / 'builds').exists()


def test_run_executes_command(monkeypatch, tmp_path):
    captured = {}
    monkeypatch.setattr(run_gitlab_ci_local, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_build_command',
        lambda **_kwargs: ['gitlab-ci-local', '--list'],
    )

    def _fake_run(command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_gitlab_ci_local, 'run_command', _fake_run)
    code = run_gitlab_ci_local._run(  # noqa: SLF001
        SimpleNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=True,
            dry_run=False,
            extra_args=[],
        )
    )
    assert code == 0
    assert captured['command'][0] == 'gitlab-ci-local'


def test_run_cleans_transient_builds_before_and_after_command(monkeypatch, tmp_path):
    builds_dir = tmp_path / '.gitlab-ci-local' / 'builds'
    builds_dir.mkdir(parents=True)
    (builds_dir / 'stale.txt').write_text('stale', encoding='utf-8')

    monkeypatch.setattr(run_gitlab_ci_local, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_build_command',
        lambda **_kwargs: ['gitlab-ci-local', '--list'],
    )

    def _fake_run(command, **_kwargs):  # noqa: ANN001
        assert command == ['gitlab-ci-local', '--list']
        assert not builds_dir.exists()
        builds_dir.mkdir(parents=True)
        (builds_dir / 'fresh.txt').write_text('fresh', encoding='utf-8')
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_gitlab_ci_local, 'run_command', _fake_run)

    code = run_gitlab_ci_local._run(  # noqa: SLF001
        SimpleNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=True,
            dry_run=False,
            extra_args=[],
        )
    )

    assert code == 0
    assert not builds_dir.exists()


def test_run_executes_validation_before_local_command(monkeypatch, tmp_path):
    captured = {}
    monkeypatch.setattr(run_gitlab_ci_local, 'repo_root', lambda: tmp_path)

    def _fake_validate(**kwargs):  # noqa: ANN001
        captured['validation'] = kwargs
        return 0

    def _fake_run(command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_gitlab_ci_local, 'run_gitlab_validation', _fake_validate)
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_build_command',
        lambda **_kwargs: ['gitlab-ci-local', '--list'],
    )
    monkeypatch.setattr(run_gitlab_ci_local, 'run_command', _fake_run)

    code = run_gitlab_ci_local._run(  # noqa: SLF001
        SimpleNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=True,
            dry_run=False,
            extra_args=[],
            validate_backend='auto',
            validate_dry_run=True,
            validate_include_jobs=True,
            validate_ref='main',
            validate_extra_args=['--format', 'json'],
        )
    )

    assert code == 0
    assert captured['validation']['validator'] == 'auto'
    assert captured['validation']['pipeline_file'] == '.gitlab-ci.yml'
    assert captured['validation']['dry_run'] is True
    assert captured['command'][0] == 'gitlab-ci-local'


def test_run_short_circuits_when_validation_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(run_gitlab_ci_local, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_gitlab_ci_local, 'run_gitlab_validation', lambda **_kwargs: 2)
    monkeypatch.setattr(
        run_gitlab_ci_local,
        '_build_command',
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError('should not build command')),
    )

    code = run_gitlab_ci_local._run(  # noqa: SLF001
        SimpleNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=False,
            dry_run=False,
            extra_args=[],
            validate_backend='glab',
            validate_dry_run=False,
            validate_include_jobs=False,
            validate_ref='',
            validate_extra_args=[],
        )
    )

    assert code == 2


def test_run_wraps_validation_configuration_errors(monkeypatch, tmp_path):
    monkeypatch.setattr(run_gitlab_ci_local, 'repo_root', lambda: tmp_path)

    def _raise(**_kwargs):  # noqa: ANN001
        raise ValueError('unsupported validator flags')

    monkeypatch.setattr(run_gitlab_ci_local, 'run_gitlab_validation', _raise)

    with pytest.raises(typer.BadParameter, match='unsupported validator flags'):
        run_gitlab_ci_local._run(  # noqa: SLF001
            SimpleNamespace(
                pipeline_file='.gitlab-ci.yml',
                job='',
                list_jobs=False,
                dry_run=False,
                extra_args=[],
                validate_backend='glab',
                validate_dry_run=True,
                validate_include_jobs=False,
                validate_ref='',
                validate_extra_args=[],
            )
        )
