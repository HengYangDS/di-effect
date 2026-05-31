"""Focused command-plane regression coverage for tracked `.githooks` builders."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from tests._githooks import HOOK_WORKTREE_PRIMARY_MODULE_PATH
from tests._githooks import load_repo_githook_module

# ============================================================================
# Test Data
# ============================================================================

_PRE_PUSH_COMMANDS_MODULE_PATH = Path('.githooks/_pre_push/planning/commands.py')
_PRE_PUSH_SEMANTIC_STEP_BUILDERS_MODULE_PATH = Path(
    '.githooks/_pre_push/planning/step_builders/semantic.py'
)
_PRE_PUSH_STEP_ASSEMBLY_MODULE_PATH = Path('.githooks/_pre_push/planning/step_builders/assembly.py')
_PRE_COMMIT_CONFIG_MODULE_PATH = Path('.githooks/_pre_commit/planning/config.py')
_PRE_COMMIT_PRE_COMMIT_MODULE_PATH = Path(
    '.githooks/_pre_commit/runtime/step_runners/pre_commit/command.py'
)
_PRE_COMMIT_PRE_COMMIT_DOCKER_MODULE_PATH = Path(
    '.githooks/_pre_commit/runtime/step_runners/pre_commit/docker.py'
)
_PRE_COMMIT_PRE_COMMIT_HOST_MODULE_PATH = Path(
    '.githooks/_pre_commit/runtime/step_runners/pre_commit/host.py'
)
_PRE_COMMIT_PRE_COMMIT_MODEL_MODULE_PATH = Path(
    '.githooks/_pre_commit/runtime/step_runners/pre_commit/model.py'
)
_PRE_COMMIT_ROOT_ARTIFACT_MODULE_PATH = Path(
    '.githooks/_pre_commit/runtime/step_runners/root_artifact.py'
)
_PRE_COMMIT_SEMANTIC_MODULE_PATH = Path('.githooks/_pre_commit/runtime/step_runners/semantic.py')

# ============================================================================
# Tests
# ============================================================================


def test_pre_push_semantic_commands_use_public_command_plane() -> None:
    module = load_repo_githook_module(
        '_test_pre_push_planning_commands',
        _PRE_PUSH_COMMANDS_MODULE_PATH,
    )

    commands = module._pre_push_semantic_commands(  # noqa: SLF001
        governance_manifest_rel_path='var/reports/governance.json',
    )

    assert commands.skill_activation_host == [
        'di-effect',
        'control-plane',
        'check',
        'skill-activation',
        '--governance-facts-manifest',
        'var/reports/governance.json',
    ]
    assert commands.policy_host == [
        'di-effect',
        'policy',
        'run',
        '--mode',
        'local',
        '--profile',
        'fast-cached',
        '--changed-only',
        '--governance-facts-manifest',
        'var/reports/governance.json',
    ]
    assert commands.policy_full_host == [
        'di-effect',
        'policy',
        'run',
        '--mode',
        'full',
        '--profile',
        'full-cached',
        '--governance-facts-manifest',
        'var/reports/governance.json',
    ]
    assert commands.changed_tests_host == [
        'di-effect',
        'test',
        'changed',
        '--fast',
        '--fallback',
        'none',
        '--governance-facts-manifest',
        'var/reports/governance.json',
    ]
    assert commands.skill_activation_docker == commands.skill_activation_host
    assert commands.policy_docker == commands.policy_host
    assert commands.policy_full_docker == commands.policy_full_host
    assert commands.changed_tests_docker == commands.changed_tests_host


def test_pre_push_full_policy_step_uses_dedicated_timing_stage() -> None:
    module = load_repo_githook_module(
        '_test_pre_push_semantic_step_builders',
        _PRE_PUSH_SEMANTIC_STEP_BUILDERS_MODULE_PATH,
    )

    step = module._full_policy_step(  # noqa: SLF001
        enabled=True,
        detail='full policy required',
        commands=SimpleNamespace(policy_full_host=['host'], policy_full_docker=['docker']),
        host_safe=lambda _step_id: True,
    )

    assert step['step_id'] == 'policy_full_triggered'
    assert step['stage_key'] == 'policy_full'


def test_pre_push_full_policy_trigger_also_runs_changed_tests() -> None:
    module = load_repo_githook_module(
        '_test_pre_push_step_assembly',
        _PRE_PUSH_STEP_ASSEMBLY_MODULE_PATH,
    )

    steps = module._build_pre_push_steps(  # noqa: SLF001
        strict_mode=False,
        run_hardening=False,
        template_checks_required=False,
        full_policy_required=True,
        governance_manifest_rel_path='var/reports/governance.json',
    )
    steps_by_id = {step['step_id']: step for step in steps}

    assert steps_by_id['policy_fast_changed_only']['enabled'] is False
    assert steps_by_id['policy_full_triggered']['enabled'] is True
    assert steps_by_id['changed_tests_fast']['enabled'] is True
    assert steps_by_id['changed_tests_fast']['detail'] == 'governance-critical path changed'


def test_pre_commit_command_prefers_public_pre_commit_executable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_repo_githook_module(
        '_test_pre_commit_planning_config',
        _PRE_COMMIT_CONFIG_MODULE_PATH,
    )

    monkeypatch.setattr(
        module.shutil,
        'which',
        lambda name: '/usr/bin/pre-commit' if name == 'pre-commit' else None,
    )
    assert module._pre_commit_command() == ['pre-commit']  # noqa: SLF001

    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)
    assert module._pre_commit_command() is None  # noqa: SLF001


def test_scoped_pre_commit_dispatch_uses_public_command_plane() -> None:
    docker_module = load_repo_githook_module(
        '_test_pre_commit_docker_dispatch',
        _PRE_COMMIT_PRE_COMMIT_DOCKER_MODULE_PATH,
    )
    host_module = load_repo_githook_module(
        '_test_pre_commit_host_dispatch',
        _PRE_COMMIT_PRE_COMMIT_HOST_MODULE_PATH,
    )
    model_module = load_repo_githook_module(
        '_test_pre_commit_dispatch_model',
        _PRE_COMMIT_PRE_COMMIT_MODEL_MODULE_PATH,
    )
    runner_module = load_repo_githook_module(
        '_test_pre_commit_dispatch',
        _PRE_COMMIT_PRE_COMMIT_MODULE_PATH,
    )

    runtime = model_module._PreCommitCommandRuntime(  # noqa: SLF001
        resolve_pre_commit_config_path=lambda root: root,
        completed_process=lambda *args, **kwargs: {'args': args, 'kwargs': kwargs},
        build_pre_commit_env=lambda **_kwargs: {},
        use_scoped_pre_commit_runner=lambda _path: True,
        pre_commit_command=lambda: ['pre-commit'],
        docker_pre_commit_config_arg=lambda _root, path: str(path),
        run_docker_shadow_result=lambda *args, **kwargs: {'args': args, 'kwargs': kwargs},
        run_with_index_lock_retry_result=lambda *args, **kwargs: {'args': args, 'kwargs': kwargs},
        scoped_pre_commit_runner_tool_id='repo.pre-commit.scoped',
        docker_gate_service='gate-dev',
    )

    assert host_module._build_host_pre_commit_command(  # noqa: SLF001
        runtime,
        config_path=Path('.pre-commit-fast.yaml'),
        file_args=['--files', 'packages/demo.py'],
        use_scoped_runner=True,
    ) == [
        'di-effect',
        'repo',
        'pre-commit',
        'scoped',
        '--hook-stage',
        'pre-commit',
        '--pre-commit-config',
        '.pre-commit-fast.yaml',
    ]
    assert docker_module._build_docker_pre_commit_command(  # noqa: SLF001
        runtime,
        docker_config_arg='.pre-commit-fast.yaml',
        file_args=['--files', 'packages/demo.py'],
        use_scoped_runner=True,
    ) == [
        'di-effect',
        'repo',
        'pre-commit',
        'scoped',
        '--hook-stage',
        'pre-commit',
        '--pre-commit-config',
        '.pre-commit-fast.yaml',
    ]
    assert docker_module._build_docker_pre_commit_command(  # noqa: SLF001
        runtime,
        docker_config_arg='.pre-commit-fast.yaml',
        file_args=['--files', 'packages/demo.py'],
        use_scoped_runner=False,
    ) == [
        'pre-commit',
        'run',
        '--hook-stage',
        'pre-commit',
        '--config',
        '.pre-commit-fast.yaml',
        '--files',
        'packages/demo.py',
    ]


def test_pre_commit_semantic_actions_use_public_command_plane() -> None:
    module = load_repo_githook_module(
        '_test_pre_commit_semantic_commands',
        _PRE_COMMIT_SEMANTIC_MODULE_PATH,
    )

    assert module._skill_activation_command(  # noqa: SLF001
        governance_manifest_rel_path='var/reports/governance.json',
    ) == [
        'di-effect',
        'control-plane',
        'check',
        'skill-activation',
        '--governance-facts-manifest',
        'var/reports/governance.json',
    ]


def test_root_artifact_actions_use_public_command_plane(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = load_repo_githook_module(
        '_test_pre_commit_root_artifacts',
        _PRE_COMMIT_ROOT_ARTIFACT_MODULE_PATH,
    )
    captured = {}

    class _Result:
        returncode = 0

    def _run_command(command: object, **kwargs: object) -> object:
        captured['command'] = command
        captured['kwargs'] = kwargs
        return _Result()

    monkeypatch.setattr(module, '_repo_python_env', lambda _root: {})  # noqa: SLF001

    assert (
        module._run_root_artifact_policy(  # noqa: SLF001
            tmp_path,
            host_mode=True,
            run_command=_run_command,
            mark_root_artifact_check_success=lambda _root: None,
        )
        == 0
    )
    assert captured['command'] == [
        'di-effect',
        'repo',
        'check',
        'artifacts',
        'root',
    ]
    assert captured['kwargs']['cwd'] == tmp_path


def test_primary_worktree_guards_use_public_command_plane(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = load_repo_githook_module(
        '_test_hook_worktree_primary',
        HOOK_WORKTREE_PRIMARY_MODULE_PATH,
    )
    captured = {}

    def _run_command(command: object, **kwargs: object) -> int:
        captured['command'] = command
        captured['kwargs'] = kwargs
        return 0

    monkeypatch.setattr(module, '_repo_python_env', lambda _root: {})  # noqa: SLF001

    assert (
        module._run_primary_worktree_branch_guard(  # noqa: SLF001
            tmp_path,
            run_command=_run_command,
        )
        == 0
    )
    assert captured == {
        'command': ['di-effect', 'repo', 'check', 'worktree', 'primary-branch'],
        'kwargs': {'cwd': tmp_path, 'env': {}},
    }
