"""Tests for agentic workflow planning helpers.

Responsibility: Verify workflow step builders and stable workflow planning seams.
Usage: Execute with pytest when editing `workflow.execution.planning` internals.
Boundary: Focus on planning leaves rather than full end-to-end command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import pytest

import di_effect_tooling.workflow.execution.planning.commands as runtime_command_kernel
import di_effect_tooling.workflow.execution.planning.steps as runtime_step_kernel
import di_effect_tooling.workflow.execution.runtime.provider as runtime_provider_kernel
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _workflow_args(**overrides: object) -> TestNamespace:
    payload = {
        'autopilot_interval': 5,
        'autopilot_cycles': 1,
        'autopilot_sync_files': True,
        'git_config': '',
        'commit_plan': True,
        'commit_execute': False,
        'commit_push': False,
        'require_work_provider_ready': True,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


def _step_plan_options(**overrides: object) -> runtime_step_kernel.StepPlanOptions:
    payload = {
        'policy_mode': 'fast',
        'test_mode': 'none',
        'docs_mode': 'none',
        'workflow_id': 'wf-1',
        'runtime_provider': 'control_plane',
        'mcp_profile': 'agentic-memory',
        'work_provider': 'gitlab',
        'require_work_provider_ready': True,
        'enforce_single_master_lock': True,
        'allow_adapter_work_provider': False,
        'enforce_mcp_gates': True,
        'mcp_gate_strict': True,
    }
    payload.update(overrides)
    return runtime_step_kernel.StepPlanOptions(**payload)


def _provider_status_command() -> List[str]:
    return build_required_command_plane_tool_command(
        'repo.check.runtime.work-tracking.provider-status',
        '--provider',
        'gitlab',
        '--mcp-profile',
        'agentic-memory',
        '--json-output',
        '--require-ready',
        '--enforce-single-master',
        '--disallow-adapter-mode',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_steps_includes_mcp_gates_when_enforced() -> None:
    steps = runtime_step_kernel.build_steps(
        _workflow_args(commit_execute=True),
        options=_step_plan_options(),
    )
    labels = [str(step['label']) for step in steps]
    assert labels[0] == 'Work provider readiness'
    assert labels[1] == 'MCP gate (plan)'
    assert 'MCP gate (edit)' in labels
    assert 'MCP gate (validate)' in labels
    assert 'MCP gate (release)' in labels
    assert 'Runtime commit execute (control_plane)' in labels
    assert steps[0]['command'] == _provider_status_command()


def test_build_steps_skips_mcp_gates_when_disabled() -> None:
    steps = runtime_step_kernel.build_steps(
        _workflow_args(commit_plan=False, require_work_provider_ready=False),
        options=_step_plan_options(
            policy_mode='none',
            require_work_provider_ready=False,
            enforce_mcp_gates=False,
            mcp_gate_strict=False,
        ),
    )
    assert all(not str(step['label']).startswith('MCP gate') for step in steps)


@pytest.mark.parametrize(
    (
        'work_provider',
        'runtime_provider',
        'expected_provider',
        'expected_native',
        'expected_strategy',
        'expected_forced',
    ),
    [
        ('gitlab', None, 'gitlab', True, 'provider-native', False),
        ('gitlab', 'control_plane', 'control_plane', False, 'runtime-override', True),
    ],
)
def test_resolve_runtime_provider(
    work_provider: str,
    runtime_provider: Optional[str],
    expected_provider: str,
    expected_native: bool,
    expected_strategy: str,
    expected_forced: bool,
) -> None:
    resolved = runtime_provider_kernel.resolve_runtime_provider(
        work_provider,
        runtime_provider=runtime_provider,
    )
    assert resolved['runtime_provider'] == expected_provider
    assert resolved['native'] is expected_native
    assert resolved['strategy'] == expected_strategy
    assert resolved['forced_override'] is expected_forced


def test_resolve_runtime_provider_rejects_unknown_override() -> None:
    with pytest.raises(ConfigError, match='Unsupported runtime provider'):
        runtime_provider_kernel.resolve_runtime_provider('gitlab', runtime_provider='unknown')


@pytest.mark.parametrize('provider', ['gitlab'])
def test_runtime_capabilities_for_adapter_provider(provider: str) -> None:
    caps = runtime_provider_kernel.runtime_provider_capabilities(provider)
    assert caps['runtime_provider'] == provider
    assert caps['init_supported'] is True
    assert caps['execution_supported'] is True
    assert caps['commit_supported'] is True
    assert caps['task_bootstrap_supported'] is False
    assert caps['events_supported'] is False


def test_build_runtime_init_step_rejects_unsupported_runtime_provider() -> None:
    with pytest.raises(ConfigError, match='Unsupported runtime provider for init step'):
        runtime_command_kernel.build_runtime_init_step(runtime_provider='unknown')


def test_build_runtime_execution_steps_rejects_unsupported_runtime_provider() -> None:
    with pytest.raises(ConfigError, match='Unsupported runtime provider for execution steps'):
        runtime_command_kernel.build_runtime_execution_steps(
            args=_workflow_args(),
            workflow_id='wf-x',
            runtime_provider='unknown',
        )


@pytest.mark.parametrize(
    ('provider', 'expected_head', 'expect_require_ready'),
    [
        (
            'gitlab',
            ['di-effect', 'repo', 'check', 'runtime', 'work-tracking', 'provider-status'],
            True,
        ),
        (
            'noop',
            build_required_command_plane_tool_command(
                'repo.check.runtime.work-tracking.provider-status',
                '--help',
            ),
            False,
        ),
    ],
)
def test_build_runtime_steps_for_supported_provider(
    provider: str,
    expected_head: List[str],
    expect_require_ready: bool,
) -> None:
    init_step = runtime_command_kernel.build_runtime_init_step(runtime_provider=provider)
    assert init_step['label'] == f'Runtime init ({provider})'
    assert list(init_step['command'])[: len(expected_head)] == expected_head

    steps = runtime_command_kernel.build_runtime_execution_steps(
        args=_workflow_args(require_work_provider_ready=True),
        workflow_id='wf-x',
        runtime_provider=provider,
    )
    assert [str(step['label']) for step in steps] == [
        f'Runtime health check ({provider})',
        f'Runtime autopilot ({provider})',
    ]
    health = list(steps[0]['command'])
    assert health[: len(expected_head)] == expected_head
    if expect_require_ready:
        assert '--require-ready' in health
    else:
        assert '--help' in health


def test_build_autopilot_command_uses_canonical_max_leases_flag() -> None:
    command = runtime_command_kernel._build_autopilot_command(  # noqa: SLF001
        _workflow_args(),
        workflow_id='wf-1',
    )
    assert '--max-leases' in command
    assert '--max-claims' not in command


def test_runtime_command_builder_missing_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    providers = runtime_command_kernel._runtime_command_builders()  # noqa: SLF001
    control_plane_builders = dict(providers['control_plane'])
    missing_init_builders = dict(providers)
    missing_init_builders['control_plane'] = {
        'execution': control_plane_builders['execution'],
        'commit': control_plane_builders['commit'],
    }
    monkeypatch.setattr(
        runtime_command_kernel,
        '_runtime_command_builders',
        lambda: missing_init_builders,
    )
    with pytest.raises(ConfigError, match='Runtime init command builder missing'):
        runtime_command_kernel.build_runtime_init_step(runtime_provider='control_plane')


def test_build_commit_command_rejects_unsupported_runtime_provider() -> None:
    with pytest.raises(ConfigError, match='Unsupported runtime provider for commit command'):
        runtime_command_kernel.build_commit_command(
            plan=True,
            workflow_id='wf-x',
            git_config='',
            push=False,
            runtime_provider='unknown',
        )


@pytest.mark.parametrize(
    ('provider', 'expected_command'),
    [
        (
            'gitlab',
            build_required_command_plane_module_command(
                'di_effect_tooling.work_tracking.sync.project',
            ),
        ),
        (
            'noop',
            build_required_command_plane_tool_command(
                'repo.check.runtime.work-tracking.provider-status',
                '--help',
            ),
        ),
    ],
)
def test_build_commit_command_for_supported_provider(
    provider: str,
    expected_command: List[str],
) -> None:
    command = runtime_command_kernel.build_commit_command(
        plan=True,
        workflow_id='wf-x',
        git_config='',
        push=False,
        runtime_provider=provider,
    )
    assert expected_command is not None
    assert command[: len(expected_command)] == expected_command
    if provider == 'gitlab':
        assert '--responsible-agent-id' in command
        assert '--owner' not in command


@pytest.mark.parametrize(
    ('mode', 'flag'),
    [
        ('fast', None),
        ('full', '--fallback-full-scope'),
    ],
)
def test_build_docs_auto_optimize_command(mode: str, flag: Optional[str]) -> None:
    command = runtime_step_kernel.build_docs_auto_optimize_command(mode)
    assert command is not None
    assert command == runtime_step_kernel.docs_command_kernel.build_docs_automation_command(
        apply=True,
        checks=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        fallback_full_scope=mode == 'full',
    )
    if flag is not None:
        assert flag in command
