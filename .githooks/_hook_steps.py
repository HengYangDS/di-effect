#!/usr/bin/env python
"""Shared hook step planning helpers.

Responsibility: define stable hook-step grouping and execution-plan rendering helpers.
Usage: import from hook entrypoints that assemble ordered pre-commit or pre-push stages.
Boundary: pure in-memory planning helpers; no subprocess or filesystem side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import OrderedDict
from typing import Iterable
from typing import List
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HOOK_GROUP_ORDER',
    'build_hook_step',
    'emit_execution_plan',
    'group_steps',
    'has_runnable_steps',
    'runnable_group_steps',
    'steps_require_docker_gate',
]

# ============================================================================
# Types and Constants
# ============================================================================

HOOK_GROUP_ORDER: Tuple[str, ...] = (
    'fix',
    'structural',
    'semantic',
    'integration',
)

_GROUP_INDEX = {name: idx for idx, name in enumerate(HOOK_GROUP_ORDER)}

# ============================================================================
# Public API
# ============================================================================


def build_hook_step(
    *,
    label: str,
    group: str,
    enabled: bool,
    detail: str,
    parallel_safe: bool = False,
    stage_key: str = 'serial_steps',
    **extra,
) -> dict:
    """Build one hook-step payload."""
    step = {
        'label': str(label),
        'group': str(group),
        'enabled': bool(enabled),
        'detail': str(detail),
        'parallel_safe': bool(parallel_safe),
        'stage_key': str(stage_key),
    }
    step.update(extra)
    return step


def group_steps(steps: Iterable[dict]) -> 'OrderedDict[str, List[dict]]':
    """Return steps grouped in stable execution order."""
    ordered: 'OrderedDict[str, List[dict]]' = OrderedDict((group, []) for group in HOOK_GROUP_ORDER)
    for raw_step in steps:
        step = dict(raw_step)
        group = str(step.get('group', 'integration') or 'integration')
        ordered.setdefault(group, []).append(step)
    return OrderedDict(
        sorted(
            ordered.items(),
            key=lambda item: _GROUP_INDEX.get(str(item[0]), len(HOOK_GROUP_ORDER)),
        )
    )


def has_runnable_steps(steps: Iterable[dict]) -> bool:
    """Return whether any hook step is enabled."""
    return any(bool(step.get('enabled')) for step in steps)


def emit_execution_plan(hook_name: str, steps: Iterable[dict], *, emit) -> None:
    """Emit a stable hook execution plan with skip reasons."""
    emit(
        '[{0}] execution order: {1}\n'.format(
            hook_name,
            ' -> '.join(HOOK_GROUP_ORDER),
        )
    )
    for group, group_steps_rows in group_steps(steps).items():
        if not group_steps_rows:
            emit('[{0}][{1}] no configured steps.\n'.format(hook_name, group))
            continue
        for step in group_steps_rows:
            status = 'enabled' if bool(step.get('enabled')) else 'skipped'
            detail = str(step.get('detail', '') or '').strip()
            if detail:
                emit(
                    '[{0}][{1}] {2}: {3} ({4}).\n'.format(
                        hook_name,
                        group,
                        step['label'],
                        status,
                        detail,
                    )
                )
                continue
            emit('[{0}][{1}] {2}: {3}.\n'.format(hook_name, group, step['label'], status))


def runnable_group_steps(steps: Iterable[dict]) -> 'OrderedDict[str, List[dict]]':
    """Return only enabled steps grouped in stable execution order."""
    grouped = group_steps(steps)
    filtered: 'OrderedDict[str, List[dict]]' = OrderedDict()
    for group, group_steps_rows in grouped.items():
        enabled = [step for step in group_steps_rows if bool(step.get('enabled'))]
        filtered[group] = enabled
    return filtered


def steps_require_docker_gate(steps: Iterable[dict], *, host_mode: bool) -> bool:
    """Return whether any runnable step still requires Docker gate startup."""
    if host_mode:
        return False
    return any(bool(step.get('enabled')) and not bool(step.get('host_safe')) for step in steps)
