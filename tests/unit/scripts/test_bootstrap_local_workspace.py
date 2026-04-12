"""Tests for scripts.ops.bootstrap_local_workspace."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.env import manage_host_env
from scripts.ops import bootstrap_local_workspace as module

# ============================================================================
# Tests
# ============================================================================


def test_apply_runs_canonical_bootstrap_sequence(monkeypatch, tmp_path: Path):
    commands = []
    (tmp_path / '.idea').mkdir(parents=True, exist_ok=True)
    status = manage_host_env.HostEnvStatus(
        contract=None,  # type: ignore[arg-type]
        manager='conda',
        ready=True,
        env_exists=True,
        python_path='/envs/di-effect/bin/python',
        python_version='3.12.8',
        requirements_path='/repo/.config/requirements/requirements-dev.lock',
        issues=(),
    )
    monkeypatch.setattr(module.manage_host_env, '_apply_host_env', lambda *args, **kwargs: status)
    monkeypatch.setattr(
        module,
        '_resolve_provider_context',
        lambda **_kwargs: {
            'provider': 'gitlab',
            'profile': 'agentic-team-gitlab',
            'single_master': 'control_plane',
            'adapter_only': True,
        },
    )
    monkeypatch.setattr(
        module,
        '_run_steps',
        lambda *, root, steps, dry_run: commands.extend([list(step) for step in steps]) or 0,
    )

    code = module._apply(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            host_env_manager='',
            work_provider='gitlab',
            mcp_profile='',
            ide='pycharm',
            dry_run=False,
        ),
    )

    assert code == 0
    assert commands[0] == [
        '/envs/di-effect/bin/python',
        '-m',
        'scripts.checks.check_execution_boundary',
    ]
    assert commands[4] == [
        '/envs/di-effect/bin/python',
        '-m',
        'scripts.sync.sync_pycharm_sdk',
        '--python',
        '/envs/di-effect/bin/python',
    ]
    assert commands[5] == [
        '/envs/di-effect/bin/python',
        '-m',
        'scripts.run.run_ide_apply',
        '--ide-dir',
        '.idea',
    ]
    assert commands[6][0:4] == [
        '/envs/di-effect/bin/python',
        '-m',
        'scripts.run.run_ai_ide_audit',
        '--with-mcp',
    ]
    assert '--allow-adapter-work-provider' in commands[7]


def test_apply_auto_mode_skips_pycharm_steps_without_local_idea(monkeypatch, tmp_path: Path):
    commands = []
    status = manage_host_env.HostEnvStatus(
        contract=None,  # type: ignore[arg-type]
        manager='conda',
        ready=True,
        env_exists=True,
        python_path='/envs/di-effect/bin/python',
        python_version='3.12.8',
        requirements_path='/repo/.config/requirements/requirements-dev.lock',
        issues=(),
    )
    monkeypatch.setattr(module.manage_host_env, '_apply_host_env', lambda *args, **kwargs: status)
    monkeypatch.setattr(
        module,
        '_resolve_provider_context',
        lambda **_kwargs: {
            'provider': 'control_plane',
            'profile': 'agentic-team',
            'single_master': 'control_plane',
            'adapter_only': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_run_steps',
        lambda *, root, steps, dry_run: commands.extend([list(step) for step in steps]) or 0,
    )

    code = module._apply(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            host_env_manager='',
            work_provider='',
            mcp_profile='',
            ide='',
            dry_run=False,
        ),
    )

    assert code == 0
    assert all('scripts.sync.sync_pycharm_sdk' not in command for command in commands)
    assert all('scripts.run.run_ide_apply' not in command for command in commands)
    assert all('scripts.run.run_ai_ide_audit' not in command for command in commands)


def test_doctor_requires_ready_host_env(monkeypatch, tmp_path: Path):
    status = manage_host_env.HostEnvStatus(
        contract=None,  # type: ignore[arg-type]
        manager='conda',
        ready=False,
        env_exists=False,
        python_path='',
        python_version='',
        requirements_path='',
        issues=('broken',),
    )
    monkeypatch.setattr(module.manage_host_env, '_doctor_host_env', lambda *args, **kwargs: status)
    monkeypatch.setattr(module.manage_host_env, '_emit_status', lambda value: 1)

    code = module._doctor(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            host_env_manager='',
            work_provider='',
            mcp_profile='',
            ide='',
            dry_run=False,
        ),
    )

    assert code == 1
