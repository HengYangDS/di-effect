"""Continuity-derived closeout-plan helpers.

Responsibility: derive one actionable closeout plan from task continuity and active lease truth.
Usage: import from focus and loop surfaces when candidate selection must compress diagnosis into
immediate closeout guidance.
Boundary: read-only closeout planning only; no control-plane mutation or CLI output.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.state.analysis.closeout_contract import (
    resolve_transition_capsule_closeout_contract,
)
from di_effect_cli.agents.state.analysis.continuity import resolve_task_continuity_snapshot
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_closeout_gaps

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_task_closeout_plan',
    'resolve_task_closeout_plan_sources',
]

# ============================================================================
# Constants
# ============================================================================

_CLOSEOUT_PLAN_LABELS = {
    'handoff-ready': 'handoff ready',
    'closeout-gap': 'closeout residue',
    'break-glass-debt': 'break-glass debt',
    'tail-close-debt': 'tail-close debt',
}
_CLOSEOUT_PLAN_HINTS = {
    'handoff-ready': (
        'Resume the recorded handoff plan, run the proof closure, and close the task before '
        'opening new scope.'
    ),
    'closeout-gap': (
        'Fill the missing handoff closeout contract, run the recorded proof, and close the '
        'task before opening new scope.'
    ),
    'break-glass-debt': 'Close or release the active forced lease before opening new scope.',
    'tail-close-debt': (
        'Finish the recorded handoff closeout contract and clear the active forced lease before '
        'opening new scope.'
    ),
}

# ============================================================================
# Public API
# ============================================================================


def resolve_task_closeout_plan(
    snapshot: Optional[object],
    *,
    task_id: str,
    agent_id: str = '',
) -> Dict[str, object]:
    """Return one actionable closeout plan for one task from continuity and lease truth."""
    token = str(task_id or '').strip()
    if snapshot is None or not token:
        return {}
    paths = getattr(snapshot, 'paths', None)
    if paths is None:
        return {}
    tasks = getattr(snapshot, 'tasks', {})
    tasks = tasks if isinstance(tasks, dict) else {}
    task = tasks.get(token)
    if not isinstance(task, dict):
        return {}
    leases = getattr(snapshot, 'leases', {})
    leases = leases if isinstance(leases, dict) else {}
    executions = getattr(snapshot, 'task_executions', {})
    executions = executions if isinstance(executions, dict) else {}
    return resolve_task_closeout_plan_sources(
        task,
        task_id=token,
        lease=leases.get(token),
        execution=executions.get(token),
        root=getattr(paths, 'root', None),
        handoffs_dir=getattr(paths, 'handoffs_dir', None),
        agent_id=agent_id,
    )


def resolve_task_closeout_plan_sources(
    task: Optional[Dict[str, object]],
    *,
    task_id: str = '',
    lease: Optional[Dict[str, object]] = None,
    execution: Optional[Dict[str, object]] = None,
    root=None,
    handoffs_dir=None,
    agent_id: str = '',
    continuity: Optional[object] = None,
) -> Dict[str, object]:
    """Return one actionable closeout plan for direct task/lease/execution sources."""
    resolved_task = task if isinstance(task, dict) else {}
    resolved_execution = execution if isinstance(execution, dict) else {}
    resolved_lease = lease if isinstance(lease, dict) else {}
    token = str(
        task_id
        or resolved_task.get('id')
        or resolved_execution.get('task_id')
        or resolved_execution.get('subject_id')
        or ''
    ).strip()
    if not token:
        return {}
    handoff_json_ref = str(
        getattr(continuity, 'handoff_json_ref', '')
        or resolved_task.get('handoff_json_ref')
        or resolved_execution.get('handoff_json_ref')
        or ''
    ).strip()
    transition_capsule = _resolved_transition_capsule(
        resolved_task,
        execution=resolved_execution,
        root=root,
        handoffs_dir=handoffs_dir,
        continuity=continuity,
    )
    transition_capsule = resolve_transition_capsule_closeout_contract(
        task=resolved_task,
        transition_capsule=transition_capsule,
    )
    handoff_ready = _handoff_ready(
        resolved_task,
        resolved_execution,
        handoff_json_ref=handoff_json_ref,
        transition_capsule=transition_capsule,
    )
    break_glass_active = _lease_is_active_break_glass(resolved_lease, agent_id=agent_id)
    if not handoff_ready and not break_glass_active:
        return {}
    closeout_gap_fields = (
        transition_capsule_closeout_gaps(transition_capsule) if handoff_ready else []
    )
    state = _closeout_plan_state(
        handoff_ready=handoff_ready,
        break_glass_active=break_glass_active,
        closeout_gap_fields=closeout_gap_fields,
    )
    return {
        'task_id': token,
        'state': state,
        'label': _CLOSEOUT_PLAN_LABELS[state],
        'operator_hint': _CLOSEOUT_PLAN_HINTS[state],
        'priority_kinds': _priority_kinds(
            handoff_ready=handoff_ready,
            break_glass_active=break_glass_active,
            closeout_gap_fields=closeout_gap_fields,
        ),
        'handoff_ready': handoff_ready,
        'closeout_ready': bool(handoff_ready and not closeout_gap_fields),
        'handoff_json_ref': handoff_json_ref,
        'next_action': str(transition_capsule.get('next_action') or '').strip(),
        'spec_refs': _normalized_list(transition_capsule.get('spec_refs')),
        'recovery_commands': _normalized_list(transition_capsule.get('recovery_commands')),
        'proof_commands': _normalized_list(transition_capsule.get('proof_commands')),
        'closeout_commands': _normalized_list(transition_capsule.get('closeout_commands')),
        'closeout_gap_fields': closeout_gap_fields,
        'owner_surface': str(transition_capsule.get('owner_surface') or '').strip(),
        'proof_closure': str(transition_capsule.get('proof_closure') or '').strip(),
        'integration_destination': str(
            transition_capsule.get('integration_destination') or ''
        ).strip(),
        'projection_policy': str(transition_capsule.get('projection_policy') or '').strip(),
        'rollback_boundary': str(transition_capsule.get('rollback_boundary') or '').strip(),
        'rollback_hint': str(transition_capsule.get('rollback_hint') or '').strip(),
        'file_manifest': _normalized_list(transition_capsule.get('file_manifest')),
        'break_glass_active': break_glass_active,
        'break_glass_reasons': _normalized_list(resolved_lease.get('force_override_reasons')),
        'break_glass_note': str(resolved_lease.get('force_note') or '').strip(),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _closeout_plan_state(
    *,
    handoff_ready: bool,
    break_glass_active: bool,
    closeout_gap_fields: List[str],
) -> str:
    if handoff_ready and break_glass_active:
        return 'tail-close-debt'
    if break_glass_active:
        return 'break-glass-debt'
    if closeout_gap_fields:
        return 'closeout-gap'
    return 'handoff-ready'


def _priority_kinds(
    *,
    handoff_ready: bool,
    break_glass_active: bool,
    closeout_gap_fields: List[str],
) -> List[str]:
    priority_kinds: List[str] = []
    if break_glass_active:
        priority_kinds.append('break-glass')
    if handoff_ready and closeout_gap_fields:
        priority_kinds.append('closeout-gap')
    return priority_kinds


def _handoff_ready(
    task: Dict[str, object],
    execution: Dict[str, object],
    *,
    handoff_json_ref: str,
    transition_capsule: Dict[str, object],
) -> bool:
    if str(task.get('handoff_json_ref') or '').strip():
        return True
    if str(execution.get('handoff_json_ref') or '').strip():
        return True
    if str(handoff_json_ref or '').strip():
        return True
    return str(transition_capsule.get('execution_disposition') or '').strip() == 'handoff'


def _lease_is_active_break_glass(
    lease: Dict[str, object],
    *,
    agent_id: str,
) -> bool:
    if bool(lease.get('stale')):
        return False
    if agent_id and str(lease.get('agent') or '').strip() != str(agent_id or '').strip():
        return False
    return bool(lease.get('forced')) or bool(
        _normalized_list(lease.get('force_override_reasons'))
    )


def _resolved_transition_capsule(
    task: Dict[str, object],
    *,
    execution: Dict[str, object],
    root,
    handoffs_dir,
    continuity: Optional[object],
) -> Dict[str, object]:
    if continuity is not None:
        transition_capsule = getattr(continuity, 'transition_capsule', {})
        return transition_capsule if isinstance(transition_capsule, dict) else {}
    if root is not None:
        resolved = resolve_task_continuity_snapshot(
            task,
            root=root,
            handoffs_dir=handoffs_dir,
            execution=execution,
        )
        transition_capsule = getattr(resolved, 'transition_capsule', {})
        return transition_capsule if isinstance(transition_capsule, dict) else {}
    if isinstance(task.get('transition_capsule'), dict) and task.get('transition_capsule'):
        return resolve_transition_capsule_snapshot(task)
    if isinstance(execution.get('transition_capsule'), dict) and execution.get('transition_capsule'):
        return resolve_transition_capsule_snapshot(execution)
    return {}


def _normalized_list(values: object) -> List[str]:
    if not isinstance(values, list):
        return []
    return [str(value).strip() for value in values if str(value).strip()]
