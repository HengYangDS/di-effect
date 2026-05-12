"""Shared hook step planning helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections import OrderedDict
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from typing_extensions import TypedDict

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_HOOK_GROUP_ORDER: Tuple[str, ...] = (
    'fix',
    'structural',
    'semantic',
    'integration',
)

# ============================================================================
# Private Helpers
# ============================================================================


class _HookStep(TypedDict, total=False):
    """Hook execution-plan step payload."""

    step_id: str
    label: str
    group: str
    enabled: bool
    detail: str
    parallel_safe: bool
    stage_key: str
    host_safe: bool
    host_mode: bool
    shared_shadow_safe: bool
    soft_fail: bool
    command: Sequence[str]
    command_host: Sequence[str]
    command_docker: Sequence[str]


@frozen
class _HookStepRuntime:
    """Runtime placement and tolerance flags for one hook step."""

    host_safe: bool = False
    host_mode: bool = False
    shared_shadow_safe: bool = False
    soft_fail: bool = False


@frozen
class _HookStepCommands:
    """Host and Docker command payloads for one executable hook step."""

    command: Sequence[str] = ()
    command_host: Sequence[str] = ()
    command_docker: Sequence[str] = ()


def _build_hook_step(
    *,
    step_id: str = '',
    label: str,
    group: str,
    enabled: bool,
    detail: str,
    parallel_safe: bool = False,
    stage_key: str = 'serial_steps',
    runtime: Optional[_HookStepRuntime] = None,
    commands: Optional[_HookStepCommands] = None,
) -> _HookStep:
    """Build one hook-step payload."""
    runtime_fields = runtime or _HookStepRuntime()
    command_fields = commands or _HookStepCommands()
    step = _HookStep(
        label=str(label),
        group=str(group),
        enabled=bool(enabled),
        detail=str(detail),
        parallel_safe=bool(parallel_safe),
        stage_key=str(stage_key),
        host_safe=bool(runtime_fields.host_safe),
        host_mode=bool(runtime_fields.host_mode),
        shared_shadow_safe=bool(runtime_fields.shared_shadow_safe),
        soft_fail=bool(runtime_fields.soft_fail),
    )
    if step_id:
        step['step_id'] = str(step_id)
    if command_fields.command:
        step['command'] = command_fields.command
    if command_fields.command_host:
        step['command_host'] = command_fields.command_host
    if command_fields.command_docker:
        step['command_docker'] = command_fields.command_docker
    return step


def _group_sort_index(group: str) -> int:
    """Return a stable sort index for one hook-step group."""
    group_name = str(group or '').strip()
    if group_name in _HOOK_GROUP_ORDER:
        return _HOOK_GROUP_ORDER.index(group_name)
    return len(_HOOK_GROUP_ORDER)


def _group_steps(steps: Iterable[_HookStep]) -> 'OrderedDict[str, List[_HookStep]]':
    """Return steps grouped in stable execution order."""
    ordered: OrderedDict[str, List[_HookStep]] = OrderedDict(
        (group, []) for group in _HOOK_GROUP_ORDER
    )
    for step in steps:
        group = str(step.get('group', 'integration') or 'integration')
        ordered.setdefault(group, []).append(step)
    return OrderedDict(
        sorted(
            ordered.items(),
            key=lambda item: _group_sort_index(str(item[0])),
        )
    )


def _has_runnable_steps(steps: Iterable[_HookStep]) -> bool:
    """Return whether any hook step is enabled."""
    return any(bool(step.get('enabled')) for step in steps)


def _emit_execution_plan(hook_name: str, steps: Iterable[_HookStep], *, emit: object) -> None:
    """Emit a stable hook execution plan with skip reasons."""
    emit(f'[{hook_name}] execution order: {" -> ".join(_HOOK_GROUP_ORDER)}\n')
    for group, group_steps_rows in _group_steps(steps).items():
        if not group_steps_rows:
            emit(f'[{hook_name}][{group}] no configured steps.\n')
            continue
        for step in group_steps_rows:
            status = 'enabled' if bool(step.get('enabled')) else 'skipped'
            detail = str(step.get('detail', '') or '').strip()
            if detail:
                emit(f'[{hook_name}][{group}] {step["label"]}: {status} ({detail}).\n')
                continue
            emit(f'[{hook_name}][{group}] {step["label"]}: {status}.\n')


def _runnable_group_steps(steps: Iterable[_HookStep]) -> 'OrderedDict[str, List[_HookStep]]':
    """Return only enabled steps grouped in stable execution order."""
    grouped = _group_steps(steps)
    filtered: OrderedDict[str, List[_HookStep]] = OrderedDict()
    for group, group_steps_rows in grouped.items():
        enabled = [step for step in group_steps_rows if bool(step.get('enabled'))]
        filtered[group] = enabled
    return filtered


def _steps_require_docker_gate(steps: Iterable[_HookStep], *, host_mode: bool) -> bool:
    """Return whether any runnable step still requires Docker gate startup."""
    if host_mode:
        return False
    return any(bool(step.get('enabled')) and not bool(step.get('host_safe')) for step in steps)


def _resolve_docker_gate_requirement(
    hook_name: str,
    steps: Iterable[_HookStep],
    *,
    host_mode: bool,
    emit: Callable[[str], object],
    gate_requirement: Callable[..., bool] = _steps_require_docker_gate,
) -> bool:
    """Return whether docker gate startup is required and emit host-safe skip notice."""
    needs_docker_gate = bool(gate_requirement(steps, host_mode=host_mode))
    if not host_mode and not needs_docker_gate:
        emit(f'[{hook_name}] all runnable steps are host-safe; skipping docker gate startup.\n')
    return needs_docker_gate
