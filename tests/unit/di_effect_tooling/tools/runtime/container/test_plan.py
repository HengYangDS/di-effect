"""Tests for declarative container runtime plans."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_tooling.tools.runtime.container.plan as plan_module
from di_effect_tooling.tools.runtime.container.plan import CommandStep
from di_effect_tooling.tools.runtime.container.plan import ContainerRuntimePlan

# ============================================================================
# Tests
# ============================================================================


def test_run_container_plan_validates_required_env_before_exec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runtime = ContainerRuntimePlan(
        summary='demo',
        required_env=('REQUIRED_KEY',),
        final=CommandStep(('demo',)),
    )
    monkeypatch.setattr(plan_module, 'repo_root', Path.cwd)
    try:
        plan_module.run_container_plan(runtime, [], command_name='di-effect tools demo', env={})
    except RuntimeError as exc:
        assert 'REQUIRED_KEY' in str(exc)
    else:  # pragma: no cover - assertion clarity
        raise AssertionError('expected missing env failure')


def test_run_container_plan_executes_declarative_sequence(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    env: Dict[str, str] = {'REQUIRED_KEY': 'value', 'PORT': '1234'}
    runtime = ContainerRuntimePlan(
        summary='demo',
        required_env=('REQUIRED_KEY',),
        before=(CommandStep(('prepare', '{PORT}')),),
        background=(CommandStep(('daemon',)),),
        final=CommandStep(('serve', '{PORT}')),
        include_repo_pythonpath=False,
    )
    monkeypatch.setattr(plan_module, 'repo_root', Path.cwd)

    def record_install(_plan: object, _env: object) -> None:
        calls.append(('install',))

    def record_run(step: object, **_: object) -> None:
        calls.append(('run', step.argv))

    def record_background(step: object, **_: object) -> None:
        calls.append(('background', step.argv))

    def record_exec(step: object, **_: object) -> None:
        calls.append(('exec', step.argv))

    monkeypatch.setattr(plan_module, '_install_bootstrap_packages', record_install)
    monkeypatch.setattr(plan_module, '_run_step', record_run)
    monkeypatch.setattr(plan_module, '_start_background', record_background)
    monkeypatch.setattr(plan_module, '_exec_step', record_exec)
    assert (
        plan_module.run_container_plan(runtime, [], command_name='di-effect tools demo', env=env)
        == 127
    )
    assert calls == [
        ('install',),
        ('run', ('prepare', '{PORT}')),
        ('background', ('daemon',)),
        ('exec', ('serve', '{PORT}')),
    ]
    assert 'PYTHONPATH' not in env


def test_container_plan_main_delegates_with_default_and_command_plane_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    runtime = ContainerRuntimePlan(
        summary='demo',
        required_env=(),
        final=CommandStep(('demo',)),
    )

    def record_run_container_plan(plan: object, argv: object, *, command_name: str) -> int:
        calls.append((plan, argv, command_name))
        return 7

    monkeypatch.setattr(plan_module, 'run_container_plan', record_run_container_plan)
    main = plan_module.container_plan_main(runtime, command_name='di-effect tools demo')

    assert main(['--help']) == 7
    assert main([], command_name='di-effect tools renamed') == 7
    assert calls == [
        (runtime, ['--help'], 'di-effect tools demo'),
        (runtime, [], 'di-effect tools renamed'),
    ]
