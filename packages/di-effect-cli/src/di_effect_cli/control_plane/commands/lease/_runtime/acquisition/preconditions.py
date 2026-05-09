"""Lease start precondition runtime.

Responsibility: evaluate task, directive, dependency, and continuity gates before leasing.
Usage: called from lease acquisition after the active directive has been converged.
Boundary: validation only; no control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def lease_acquire_precondition_error(
    *,
    task_id: str,
    task: Dict,
    tasks: Dict[str, Dict],
    directive: Dict[str, object],
    execution: Optional[Dict[str, object]] = None,
    root: object = None,
    handoffs_dir: object = None,
    task_convergence_profile: Optional[Dict[str, object]] = None,
    deps: DynamicValue,
) -> str:
    """Return the first lease-acquire precondition error for one task, if any."""
    directive_error = _directive_alignment_error(
        task_id=task_id,
        task=task,
        directive=directive,
        deps=deps,
    )
    if directive_error:
        return directive_error
    dependency_error = deps.lease_dependency_error(task, tasks)
    if dependency_error:
        return dependency_error
    return deps.lease_start_contract_error(
        task,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
        task_convergence_profile=task_convergence_profile,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _directive_alignment_error(
    *,
    task_id: str,
    task: Dict,
    directive: Dict[str, object],
    deps: DynamicValue,
) -> str:
    if not directive:
        return ''
    report = deps.evaluate_task_directive_alignment(task, directive)
    if not bool(report.get('applies')) or bool(report.get('aligned')):
        return ''
    return 'Task {} does not satisfy active directive {}@r{}: {}.'.format(
        task_id,
        directive.get('directive_id') or 'unknown',
        directive.get('revision') or 0,
        ', '.join([str(item) for item in report.get('missing') or []]) or 'unknown drift',
    )
