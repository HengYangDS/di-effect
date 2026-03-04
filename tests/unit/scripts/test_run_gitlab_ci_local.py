"""Tests for scripts.run.run_gitlab_ci_local."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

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
    def _fake_find(name: str):  # noqa: ANN001
        if name == 'npx':
            return '/usr/bin/npx'
        return None

    monkeypatch.setattr(run_gitlab_ci_local, 'find_executable', _fake_find)
    command = run_gitlab_ci_local._resolve_executable()  # noqa: SLF001
    assert command[:2] == ['/usr/bin/npx', '--yes']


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
