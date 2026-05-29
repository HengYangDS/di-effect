"""Tests for the CI emulation control runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.emulation.control as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_rejects_invalid_mode() -> None:
    with pytest.raises(module.typer.BadParameter, match='mode must be one of'):
        module.run(TestNamespace(mode='bogus'))


def test_run_check_mode_returns_failure_when_not_ready(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'collect_readiness', lambda **_kwargs: {'both_ready': False})
    monkeypatch.setattr(module, 'emit_readiness', lambda _payload: None)
    code = module.run(TestNamespace(mode='check'))
    assert code == 1


def test_run_both_executes_wrapped_runners(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = {'act': 0, 'gitlab': 0}
    monkeypatch.setattr(
        module,
        'collect_readiness',
        lambda **_kwargs: {'both_ready': True, 'act_ready': True, 'gitlab_ready': True},
    )
    monkeypatch.setattr(module, 'emit_readiness', lambda _payload: None)
    monkeypatch.setattr(
        module, 'resolve_repo_path', lambda *_args, **_kwargs: tmp_path / 'README.md'
    )
    monkeypatch.setattr(
        module.act_emulation,
        'run',
        lambda _args: calls.__setitem__('act', calls['act'] + 1) or 0,
    )
    monkeypatch.setattr(
        module.gitlab_local_emulation,
        'run',
        lambda _args: calls.__setitem__('gitlab', calls['gitlab'] + 1) or 0,
    )
    args = TestNamespace(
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
    code = module.run(args)
    assert code == 0
    assert calls['act'] == 1
    assert calls['gitlab'] == 1


def test_run_syncs_missing_default_templates_before_lane_execution(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_readiness',
        lambda **_kwargs: {'both_ready': True, 'act_ready': True, 'gitlab_ready': True},
    )
    monkeypatch.setattr(module, 'emit_readiness', lambda _payload: None)
    missing = tmp_path / '.config' / 'ci' / 'emulators' / 'act.yml'
    monkeypatch.setattr(module, 'resolve_repo_path', lambda *_args, **_kwargs: missing)
    captured = {}
    monkeypatch.setattr(
        module,
        'sync_hosted_ci_templates',
        lambda **kwargs: captured.update(kwargs) or True,
    )
    monkeypatch.setattr(module.act_emulation, 'run', lambda _args: 0)

    code = module.run(TestNamespace(mode='github', act_workflow=''))

    assert code == 0
    assert captured['root'] == tmp_path
    assert captured['target'] == 'github'
