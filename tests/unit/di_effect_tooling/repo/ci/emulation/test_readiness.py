"""Tests for CI emulation readiness helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.emulation.readiness as readiness
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_collect_readiness_not_ready_when_docker_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(readiness, 'find_executable', lambda _name: None)
    monkeypatch.setattr(readiness, 'available_gitlab_validators', lambda **_kwargs: ())
    result = readiness.collect_readiness(root=tmp_path)
    assert result['docker_available'] is False
    assert result['act_ready'] is False
    assert result['gitlab_ready'] is False
    assert result['gitlab_validator_available'] is False


def test_collect_readiness_ready_when_all_available(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _fake_find(name: object) -> object:  # noqa: ANN001
        table = {
            'docker': '/usr/bin/docker',
            'act': '/usr/bin/act',
            'gitlab-ci-local': '/usr/bin/gitlab-ci-local',
        }
        return table.get(name)

    class _Result:
        returncode = 0
        stdout = 'ok'
        stderr = ''

    monkeypatch.setattr(readiness, 'find_executable', _fake_find)
    monkeypatch.setattr(
        readiness,
        'available_gitlab_validators',
        lambda **_kwargs: ('glab',),
    )
    monkeypatch.setattr(readiness, 'resolve_npx_command', lambda *args, **kwargs: None)
    monkeypatch.setattr(readiness, 'run_command', lambda *args, **kwargs: _Result())  # noqa: ARG005
    result = readiness.collect_readiness(root=tmp_path)
    assert result['docker_daemon_ready'] is True
    assert result['act_ready'] is True
    assert result['gitlab_ready'] is True
    assert result['gitlab_validator_backends'] == ['glab']


def test_collect_readiness_accepts_npx_gitlab_fallback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _fake_find(name: object) -> object:  # noqa: ANN001
        table = {
            'docker': '/usr/bin/docker',
            'act': '/usr/bin/act',
        }
        return table.get(name)

    class _Result:
        returncode = 0
        stdout = 'ok'
        stderr = ''

    monkeypatch.setattr(readiness, 'find_executable', _fake_find)
    monkeypatch.setattr(
        readiness,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: ['/usr/bin/npx', '--yes', package],
    )
    monkeypatch.setattr(readiness, 'available_gitlab_validators', lambda **_kwargs: ())
    monkeypatch.setattr(readiness, 'run_command', lambda *args, **kwargs: _Result())  # noqa: ARG005

    result = readiness.collect_readiness(root=tmp_path)

    assert result['gitlab_ci_local_available'] is True
    assert result['gitlab_ready'] is True


def test_enforce_docker_gate_policy_rejects_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(readiness.HOOKS_ENV, raising=False)
    monkeypatch.delenv(readiness.DOCKER_GATE_MARKER_ENV, raising=False)
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    with pytest.raises(RuntimeError, match='Local CI emulators must run inside Docker gate'):
        readiness.enforce_docker_gate_policy()


def test_enforce_docker_gate_policy_allows_break_glass(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(readiness.HOOKS_ENV, 'runtime=host')
    monkeypatch.delenv(readiness.DOCKER_GATE_MARKER_ENV, raising=False)
    readiness.enforce_docker_gate_policy()


def test_sync_hosted_ci_templates_applies_repo_pythonpath(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    monkeypatch.setattr(readiness.sys, 'executable', '/repo/.pixi/python')
    monkeypatch.setattr(
        readiness,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': 'repo-src', 'ROOT': root.as_posix()},
    )
    silence_emit_lines(monkeypatch, readiness)

    class _Result:
        returncode = 0
        stdout = ''
        stderr = ''

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['command'] = list(command)
        calls['kwargs'] = dict(kwargs)
        return _Result()

    monkeypatch.setattr(readiness, 'run_command', _fake_run_command)

    assert readiness.sync_hosted_ci_templates(root=tmp_path, target='github') is True
    assert calls == {
        'command': [
            'di-effect',
            'ci',
            'templates',
            'sync',
            '--target',
            'github',
            '--force',
        ],
        'kwargs': {
            'cwd': tmp_path,
            'env': {'PYTHONPATH': 'repo-src', 'ROOT': tmp_path.as_posix()},
            'check': False,
            'capture_output': True,
        },
    }
