"""Lease directive convergence runtime.

Responsibility: apply active control-plane directives to lease task records.
Usage: called by lease acquisition before precondition checks.
Boundary: directive patching only; callers own snapshots, persistence, and finalization.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def converge_task_to_active_directive(
    *,
    task_id: str,
    task: Dict,
    agent_id: str,
    directive: Dict[str, object],
    paths: DynamicValue,
    deps: DynamicValue,
) -> Dict:
    """Apply active directive defaults to one task before lease acquisition."""
    patch = deps.build_task_directive_kernel_patch(task, directive)
    if not patch:
        return task
    deps.append_event(
        {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            **patch,
        },
        paths=paths,
    )
    merged = dict(task)
    merged.update(patch)
    return merged
