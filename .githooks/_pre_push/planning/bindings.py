"""Private pre-push planning helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import _hook.planning.steps as hook_steps
import _hook.runtime.changed_scope as hook_changed_scope
from _hook.planning.steps import _HookStep

from _pre_push.planning.step_builders.assembly import _build_pre_push_steps
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_MCP_EVENT_LOG_PATH_ENV = 'DI_EFFECT_MCP_EVENT_LOG_PATH'
_MCP_EVENT_LOG_RELATIVE = 'var/tools/mcp/events.jsonl'

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushPlanningRuntimeBindings:
    """Bound pre-push planning helpers for one runtime assembly."""

    build_shared_env: Callable[..., Dict[str, str]]
    build_pre_push_steps: Callable[..., List[_HookStep]]
    resolve_docker_gate_requirement: Callable[..., bool]
    materialize_group_steps: Callable[..., List[_HookStep]]
    parallel_named_commands: Callable[..., List[Tuple[str, Sequence[str]]]]


def _build_shared_env(
    root: Path,
    *,
    governance_manifest_rel_path: Optional[str] = None,
    governance_manifest_env: Optional[str] = None,
) -> Dict[str, str]:
    """Build shared child-process env from one governance-facts manifest."""
    env = hook_changed_scope._build_control_plane_runtime_env(
        root=root,
        governance_manifest_rel_path=governance_manifest_rel_path,
        governance_manifest_env=governance_manifest_env,
        require_governance_facts=True,
    )
    event_log_path = root / _MCP_EVENT_LOG_RELATIVE
    if event_log_path.is_file():
        env[_MCP_EVENT_LOG_PATH_ENV] = _MCP_EVENT_LOG_RELATIVE
    return env


def _materialize_group_steps(
    group: str,
    group_steps: Sequence[_HookStep],
    *,
    default_host_mode: bool,
    force_docker_mode: bool = False,
) -> List[_HookStep]:
    """Project planned group steps into executable runtime payloads."""
    runtime_steps: List[_HookStep] = []
    for step in group_steps:
        step_host_mode = default_host_mode or (
            not force_docker_mode and bool(step.get('host_safe'))
        )
        runtime_steps.append(
            _HookStep(
                host_mode=step_host_mode,
                label=f'[{group}] {step["label"]}',
                command_host=step['command_host'],
                command_docker=step['command_docker'],
                command=step['command_host'] if step_host_mode else step['command_docker'],
                parallel_safe=bool(step.get('parallel_safe', False)),
                shared_shadow_safe=bool(step.get('shared_shadow_safe', False)),
                soft_fail=bool(step.get('soft_fail', False)),
                stage_key=str(step.get('stage_key', 'serial_steps')),
            )
        )
    return runtime_steps


def _parallel_named_commands(
    steps: Sequence[_HookStep],
    *,
    host_mode: bool,
) -> List[Tuple[str, Sequence[str]]]:
    """Return label-command pairs for parallel execution helpers."""
    return [
        (
            str(step.get('label', 'unnamed step')),
            tuple(step.get('command_host', ()) if host_mode else step.get('command_docker', ())),
        )
        for step in steps
    ]


def _build_pre_push_planning_runtime_bindings(
    *,
    hook_name: str,
    emit: Callable[[str], object],
    gate_requirement: Callable[..., bool] = hook_steps._steps_require_docker_gate,
) -> _PrePushPlanningRuntimeBindings:
    """Return typed pre-push planning bindings for one runtime assembly."""
    return _PrePushPlanningRuntimeBindings(
        build_shared_env=_build_shared_env,
        build_pre_push_steps=partial(
            _build_pre_push_steps,
            governance_manifest_rel_path=None,
        ),
        resolve_docker_gate_requirement=partial(
            hook_steps._resolve_docker_gate_requirement,
            hook_name,
            emit=emit,
            gate_requirement=gate_requirement,
        ),
        materialize_group_steps=_materialize_group_steps,
        parallel_named_commands=_parallel_named_commands,
    )
