"""Tests for scripts.run.run_ci_emulators."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from scripts.run import run_ci_emulators as emulators

# ============================================================================
# Tests
# ============================================================================


def test_collect_readiness_not_ready_when_docker_missing(monkeypatch):
    monkeypatch.setattr(emulators, 'find_executable', lambda _name: None)
    monkeypatch.setattr(emulators.gitlab_ci_validation, 'available_gitlab_validators', lambda: ())
    readiness = emulators._collect_readiness()  # noqa: SLF001
    assert readiness['docker_available'] is False
    assert readiness['act_ready'] is False
    assert readiness['gitlab_ready'] is False
    assert readiness['gitlab_validator_available'] is False


def test_collect_readiness_ready_when_all_available(monkeypatch):
    def _fake_find(name):  # noqa: ANN001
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

    monkeypatch.setattr(emulators, 'find_executable', _fake_find)
    monkeypatch.setattr(
        emulators.gitlab_ci_validation,
        'available_gitlab_validators',
        lambda: ('glab',),
    )
    monkeypatch.setattr(emulators, 'resolve_npx_command', lambda *args, **kwargs: None)
    monkeypatch.setattr(emulators, 'run_command', lambda *args, **kwargs: _Result())  # noqa: ARG005
    readiness = emulators._collect_readiness()  # noqa: SLF001
    assert readiness['docker_daemon_ready'] is True
    assert readiness['act_ready'] is True
    assert readiness['gitlab_ready'] is True
    assert readiness['gitlab_validator_backends'] == ['glab']


def test_collect_readiness_accepts_npx_gitlab_fallback(monkeypatch):
    def _fake_find(name):  # noqa: ANN001
        table = {
            'docker': '/usr/bin/docker',
            'act': '/usr/bin/act',
        }
        return table.get(name)

    class _Result:
        returncode = 0
        stdout = 'ok'
        stderr = ''

    monkeypatch.setattr(emulators, 'find_executable', _fake_find)
    monkeypatch.setattr(
        emulators,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: ['/usr/bin/npx', '--yes', package],
    )
    monkeypatch.setattr(emulators.gitlab_ci_validation, 'available_gitlab_validators', lambda: ())
    monkeypatch.setattr(emulators, 'run_command', lambda *args, **kwargs: _Result())  # noqa: ARG005

    readiness = emulators._collect_readiness()  # noqa: SLF001

    assert readiness['gitlab_ci_local_available'] is True
    assert readiness['gitlab_ready'] is True


def test_run_check_mode_returns_failure_when_not_ready(monkeypatch):
    monkeypatch.setattr(emulators, '_enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(emulators, '_collect_readiness', lambda: {'both_ready': False})
    monkeypatch.setattr(emulators, '_emit_readiness', lambda _payload: None)
    code = emulators._run(SimpleNamespace(mode='check'))  # noqa: SLF001
    assert code == 1


def test_run_both_executes_wrapped_runners(monkeypatch):
    monkeypatch.setattr(emulators, '_enforce_docker_gate_policy', lambda: None)
    calls = {'act': 0, 'gitlab': 0}
    monkeypatch.setattr(
        emulators,
        '_collect_readiness',
        lambda: {'both_ready': True, 'act_ready': True, 'gitlab_ready': True},
    )
    monkeypatch.setattr(emulators, '_emit_readiness', lambda _payload: None)
    monkeypatch.setattr(
        emulators.run_act,
        '_run',
        lambda _args: calls.__setitem__('act', calls['act'] + 1) or 0,  # noqa: SLF001
    )
    monkeypatch.setattr(
        emulators.run_gitlab_ci_local,
        '_run',
        lambda _args: calls.__setitem__('gitlab', calls['gitlab'] + 1) or 0,  # noqa: SLF001
    )
    args = SimpleNamespace(
        mode='both',
        act_event='push',
        act_workflow='README.md',
        act_job='',
        act_dry_run=False,
        act_verbose=False,
        act_actor='',
        act_platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
        act_pull=False,
        act_extra_args=[],
        gitlab_pipeline_file='README.md',
        gitlab_job='',
        gitlab_list_jobs=False,
        gitlab_dry_run=False,
        gitlab_extra_args=[],
    )
    code = emulators._run(args)  # noqa: SLF001
    assert code == 0
    assert calls['act'] == 1
    assert calls['gitlab'] == 1


def test_enforce_docker_gate_policy_rejects_host(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_ALLOW_HOST_GATES', raising=False)
    monkeypatch.delenv('DI_EFFECT_IN_DOCKER_GATE', raising=False)
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    with pytest.raises(RuntimeError, match='Local CI emulators must run inside Docker gate'):
        emulators._enforce_docker_gate_policy()  # noqa: SLF001


def test_enforce_docker_gate_policy_allows_break_glass(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_ALLOW_HOST_GATES', '1')
    monkeypatch.delenv('DI_EFFECT_IN_DOCKER_GATE', raising=False)
    emulators._enforce_docker_gate_policy()  # noqa: SLF001
