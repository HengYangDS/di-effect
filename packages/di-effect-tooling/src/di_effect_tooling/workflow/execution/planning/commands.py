"""Agentic workflow runtime command planning.

Responsibility: build provider-specific runtime init, execution, and commit command steps.
Usage: import from agentic workflow orchestration and focused planning tests.
Boundary: command metadata only; no subprocess execution side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider

# ============================================================================
# Types and Constants
# ============================================================================

Command = List[str]
Step = Dict[str, object]
CommandBuilder = Callable[..., object]
_RUNTIME_PROVIDER_STATUS_PROVIDERS = frozenset({'control_plane', 'gitlab', 'youtrack'})
_PROVIDER_STATUS_TOOL = 'repo.check.runtime.work-tracking.provider-status'
_PROJECTION_TOOL = 'repo.workflow.projection'
_PROJECTION_SOURCE_PROVIDER = 'control_plane'

# ============================================================================
# Public API
# ============================================================================


def build_runtime_init_step(*, runtime_provider: str) -> Step:
    """Build one runtime init step for the selected provider."""
    provider = _normalize_runtime_provider(runtime_provider, purpose='init step')
    builder = _require_runtime_builder(provider, 'init', purpose='init command')
    command = builder()
    return {
        'label': f'Runtime init ({provider})',
        'command': _as_command(command),
        'required': True,
    }


def build_runtime_execution_steps(
    *,
    args: RuntimeNamespace,
    workflow_id: str,
    runtime_provider: str,
) -> List[Step]:
    """Build runtime health/autopilot execution steps for the selected provider."""
    provider = _normalize_runtime_provider(runtime_provider, purpose='execution steps')
    builder = _require_runtime_builder(provider, 'execution', purpose='execution steps')
    steps = builder(args=args, workflow_id=workflow_id)
    return [dict(step) for step in _as_steps(steps)]


def build_commit_command(
    *,
    plan: bool,
    workflow_id: str,
    git_config: str,
    push: bool,
    runtime_provider: str,
) -> Command:
    """Build the provider-specific commit/projection command."""
    provider = _normalize_runtime_provider(runtime_provider, purpose='commit command')
    builder = _require_runtime_builder(provider, 'commit', purpose='commit command')
    return _as_command(
        builder(
            plan=plan,
            workflow_id=workflow_id,
            git_config=git_config,
            push=push,
            runtime_provider=provider,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_runtime_provider(value: str, *, purpose: str) -> str:
    provider = str(value or '').strip().lower()
    if provider not in _runtime_command_builders():
        message = f'Unsupported runtime provider for {purpose}'
        raise ConfigError(message, key='runtime_provider', provider=provider)
    return provider


def _require_runtime_builder(provider: str, kind: str, *, purpose: str) -> CommandBuilder:
    builders = _runtime_command_builders().get(provider) or {}
    builder = builders.get(kind)
    if not callable(builder):
        message = f'Runtime {purpose} builder missing'
        raise ConfigError(message, key='runtime_provider', provider=provider, kind=kind)
    return builder


def _as_command(value: object) -> Command:
    if isinstance(value, list):
        return [str(item) for item in value]
    message = 'Runtime command builder returned invalid command payload'
    raise ConfigError(message, key='runtime_command')


def _as_steps(value: object) -> List[Mapping[str, object]]:
    if isinstance(value, list):
        rows: List[Mapping[str, object]] = []
        for item in value:
            if isinstance(item, Mapping):
                rows.append({str(key): row_value for key, row_value in item.items()})
        return rows
    message = 'Runtime execution builder returned invalid step payload'
    raise ConfigError(message, key='runtime_steps')


def _build_provider_status_command(provider: str, *, require_ready: bool) -> Command:
    if provider not in _RUNTIME_PROVIDER_STATUS_PROVIDERS:
        return _build_noop_command()
    command = build_required_command_plane_tool_command(
        _PROVIDER_STATUS_TOOL,
        '--provider',
        provider,
    )
    profile = str(mcp_profile_for_provider(provider) or '').strip()
    if profile:
        command.extend(['--mcp-profile', profile])
    command.extend(['--json-output', '--enforce-single-master', '--disallow-adapter-mode'])
    if require_ready:
        command.append('--require-ready')
    return command


def _build_control_plane_init_command() -> Command:
    return _build_provider_status_command('control_plane', require_ready=False)


def _build_gitlab_init_command() -> Command:
    return _build_provider_status_command('gitlab', require_ready=False)


def _build_youtrack_init_command() -> Command:
    return _build_provider_status_command('youtrack', require_ready=False)


def _build_noop_commit_command(**_kwargs: object) -> Command:
    return _build_noop_command()


def _build_noop_command() -> Command:
    return build_required_command_plane_tool_command(_PROVIDER_STATUS_TOOL, '--help')


def _build_runtime_execution_steps_for_provider(
    provider: str,
    *,
    args: RuntimeNamespace,
    workflow_id: str,
) -> List[Step]:
    return [
        {
            'label': f'Runtime health check ({provider})',
            'command': _build_provider_status_command(
                provider,
                require_ready=bool(getattr(args, 'require_work_provider_ready', False)),
            ),
            'required': True,
        },
        {
            'label': f'Runtime autopilot ({provider})',
            'command': _build_autopilot_command(args, workflow_id=workflow_id),
            'required': True,
        },
    ]


def _build_runtime_execution_steps_for_noop(workflow_id: str) -> List[Step]:
    _ = workflow_id
    return [
        {
            'label': 'Runtime health check (noop)',
            'command': _build_noop_command(),
            'required': True,
        },
        {
            'label': 'Runtime autopilot (noop)',
            'command': _build_noop_command(),
            'required': True,
        },
    ]


def _build_autopilot_command(args: RuntimeNamespace, *, workflow_id: str) -> Command:
    command = [
        'di-effect',
        'control-plane',
        'autopilot',
        '--workflow-id',
        str(workflow_id),
        '--interval',
        str(getattr(args, 'autopilot_interval', 5)),
        '--cycles',
        str(getattr(args, 'autopilot_cycles', 1)),
        '--max-leases',
        '1',
    ]
    if bool(getattr(args, 'autopilot_sync_files', False)):
        command.append('--sync-files')
    return command


def _build_projection_commit_command(
    workflow_id: str,
    *,
    target_provider: str,
    plan: bool,
    git_config: str,
    push: bool,
) -> Command:
    _ = (git_config, push)
    command = build_required_command_plane_tool_command(
        _PROJECTION_TOOL,
        '--source-provider',
        _PROJECTION_SOURCE_PROVIDER,
        '--target-provider',
        target_provider,
        '--responsible-agent-id',
        str(workflow_id),
    )
    command.append('--dry-run' if bool(plan) else '--apply')
    return command


def _build_control_plane_execution_command(**kwargs: object) -> List[Step]:
    return _build_runtime_execution_steps_for_provider(
        'control_plane',
        args=_runtime_args(kwargs),
        workflow_id=str(kwargs['workflow_id']),
    )


def _build_gitlab_execution_command(**kwargs: object) -> List[Step]:
    return _build_runtime_execution_steps_for_provider(
        'gitlab',
        args=_runtime_args(kwargs),
        workflow_id=str(kwargs['workflow_id']),
    )


def _build_youtrack_execution_command(**kwargs: object) -> List[Step]:
    return _build_runtime_execution_steps_for_provider(
        'youtrack',
        args=_runtime_args(kwargs),
        workflow_id=str(kwargs['workflow_id']),
    )


def _build_noop_execution_command(**kwargs: object) -> List[Step]:
    return _build_runtime_execution_steps_for_noop(str(kwargs['workflow_id']))


def _runtime_args(kwargs: Mapping[str, object]) -> RuntimeNamespace:
    args = kwargs.get('args')
    if isinstance(args, RuntimeNamespace):
        return args
    values = getattr(args, '__dict__', None)
    if isinstance(values, Mapping):
        return RuntimeNamespace(**{str(key): value for key, value in values.items()})
    message = 'Runtime execution builder requires RuntimeNamespace args'
    raise ConfigError(message, key='args')


def _build_projection_commit_command_from_kwargs(**kwargs: object) -> Command:
    return _build_projection_commit_command(
        str(kwargs['workflow_id']),
        target_provider=str(kwargs['runtime_provider']),
        plan=bool(kwargs['plan']),
        git_config=str(kwargs['git_config']),
        push=bool(kwargs['push']),
    )


def _runtime_command_builders() -> Dict[str, Dict[str, CommandBuilder]]:
    return _RUNTIME_COMMAND_BUILDERS


# ============================================================================
# Module State
# ============================================================================

_RUNTIME_COMMAND_BUILDERS: Dict[str, Dict[str, CommandBuilder]] = {
    'control_plane': {
        'init': _build_control_plane_init_command,
        'execution': _build_control_plane_execution_command,
        'commit': _build_projection_commit_command_from_kwargs,
    },
    'gitlab': {
        'init': _build_gitlab_init_command,
        'execution': _build_gitlab_execution_command,
        'commit': _build_projection_commit_command_from_kwargs,
    },
    'youtrack': {
        'init': _build_youtrack_init_command,
        'execution': _build_youtrack_execution_command,
        'commit': _build_projection_commit_command_from_kwargs,
    },
    'noop': {
        'init': _build_noop_command,
        'execution': _build_noop_execution_command,
        'commit': _build_noop_commit_command,
    },
}
