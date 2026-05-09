"""Continuity-derived closeout-plan helpers.

Responsibility: derive one actionable closeout plan from task continuity and active lease truth.
Usage: import from focus and loop surfaces when candidate selection must compress diagnosis into
immediate closeout guidance.
Boundary: read-only closeout planning only; no control-plane mutation or CLI output.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.state.analysis.closeout.contract import (
    resolve_task_continuity_closeout_contract,
)
from di_effect_cli.control_plane.state.analysis.closeout.contract import (
    resolve_transition_capsule_closeout_contract,
)
from di_effect_cli.control_plane.state.analysis.closeout.state import closeout_state_payload
from di_effect_cli.control_plane.state.analysis.closeout.state import continuity_handoff_ready
from di_effect_core.normalize.tokens.sequences.lists import list_tokens

# ============================================================================
# Public API
# ============================================================================


def closeout_plan_summary_lines(
    closeout_plan: Optional[Dict[str, object]],
    *,
    include_operator_hint: bool = True,
) -> List[str]:
    """Return one bounded actionable summary for closeout-plan-like payloads."""
    plan = closeout_plan if isinstance(closeout_plan, dict) else {}
    if not plan:
        return []
    lines: List[str] = []
    operator_hint = str(plan.get('operator_hint') or '').strip()
    if include_operator_hint and operator_hint:
        lines.append(f'closeout: {operator_hint}')
    next_action = str(plan.get('next_action') or '').strip()
    if next_action:
        lines.append(f'next: {next_action}')
    closeout_gap_fields = list_tokens(plan.get('closeout_gap_fields'))
    if closeout_gap_fields:
        lines.append('gaps: {}'.format(', '.join(closeout_gap_fields)))
    proof_commands = list_tokens(plan.get('proof_commands'))
    if proof_commands:
        lines.append(f'prove: {proof_commands[0]}')
    closeout_commands = list_tokens(plan.get('closeout_commands'))
    if closeout_commands:
        lines.append(f'close: {closeout_commands[0]}')
    break_glass_note = str(plan.get('break_glass_note') or '').strip()
    if break_glass_note:
        lines.append(f'break-glass note: {break_glass_note}')
    return lines


def closeout_plan_summary_text(
    closeout_plan: Optional[Dict[str, object]],
    *,
    include_operator_hint: bool = True,
) -> str:
    """Return one sentence-joined actionable closeout summary text."""
    sentences: List[str] = []
    for line in closeout_plan_summary_lines(
        closeout_plan,
        include_operator_hint=include_operator_hint,
    ):
        sentence = _sentence_from_summary_line(line)
        if sentence:
            sentences.append(sentence)
    return ' '.join(sentences)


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
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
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
    if continuity is not None:
        handoff_json_ref = str(
            getattr(continuity, 'handoff_json_ref', '')
            or resolved_task.get('handoff_json_ref')
            or resolved_execution.get('handoff_json_ref')
            or ''
        ).strip()
        transition_capsule = object_dict(getattr(continuity, 'transition_capsule', {}))
        closeout_contract = resolve_transition_capsule_closeout_contract(
            task=resolved_task,
            transition_capsule=transition_capsule,
        )
        handoff_ready = continuity_handoff_ready(
            resolved_task,
            resolved_execution,
            handoff_json_ref=handoff_json_ref,
            transition_capsule=closeout_contract,
        )
    else:
        continuity_payload = resolve_task_continuity_closeout_contract(
            task=resolved_task,
            execution=resolved_execution,
            root=root,
            handoffs_dir=handoffs_dir,
        )
        closeout_contract = object_dict(continuity_payload.get('closeout_contract'))
        handoff_json_ref = str(continuity_payload.get('handoff_json_ref') or '').strip()
        handoff_ready = bool(continuity_payload.get('handoff_ready'))
    return resolve_transition_closeout_plan(
        closeout_contract,
        task=resolved_task,
        task_id=token,
        lease=resolved_lease,
        handoff_json_ref=handoff_json_ref,
        handoff_ready=handoff_ready,
        agent_id=agent_id,
    )


def resolve_transition_closeout_plan(
    transition_capsule: Optional[Dict[str, object]],
    *,
    task: Optional[Dict[str, object]] = None,
    task_id: str = '',
    lease: Optional[Dict[str, object]] = None,
    handoff_json_ref: str = '',
    handoff_ready: bool = False,
    agent_id: str = '',
) -> Dict[str, object]:
    """Return one actionable closeout plan for one transition-capsule-like source."""
    resolved_task = task if isinstance(task, dict) else {}
    resolved_lease = lease if isinstance(lease, dict) else {}
    resolved_transition_capsule = resolve_transition_capsule_closeout_contract(
        task=resolved_task,
        transition_capsule=transition_capsule,
    )
    token = str(
        task_id or resolved_task.get('id') or resolved_transition_capsule.get('subject_id') or ''
    ).strip()
    if not token:
        return {}
    break_glass_active = _lease_is_active_break_glass(resolved_lease, agent_id=agent_id)
    if not handoff_ready and not break_glass_active:
        return {}
    state_payload = closeout_state_payload(
        resolved_transition_capsule,
        handoff_ready=handoff_ready,
        break_glass_active=break_glass_active,
    )
    if not state_payload:
        return {}
    return {
        'task_id': token,
        **state_payload,
        'handoff_json_ref': handoff_json_ref,
        'next_action': str(resolved_transition_capsule.get('next_action') or '').strip(),
        'spec_refs': list_tokens(resolved_transition_capsule.get('spec_refs')),
        'recovery_commands': list_tokens(resolved_transition_capsule.get('recovery_commands')),
        'proof_commands': list_tokens(resolved_transition_capsule.get('proof_commands')),
        'closeout_commands': list_tokens(resolved_transition_capsule.get('closeout_commands')),
        'owner_surface': str(resolved_transition_capsule.get('owner_surface') or '').strip(),
        'proof_closure': str(resolved_transition_capsule.get('proof_closure') or '').strip(),
        'integration_destination': str(
            resolved_transition_capsule.get('integration_destination') or ''
        ).strip(),
        'projection_policy': str(
            resolved_transition_capsule.get('projection_policy') or ''
        ).strip(),
        'rollback_boundary': str(
            resolved_transition_capsule.get('rollback_boundary') or ''
        ).strip(),
        'rollback_hint': str(resolved_transition_capsule.get('rollback_hint') or '').strip(),
        'file_manifest': list_tokens(resolved_transition_capsule.get('file_manifest')),
        'break_glass_reasons': list_tokens(resolved_lease.get('force_override_reasons')),
        'break_glass_note': str(resolved_lease.get('force_note') or '').strip(),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _lease_is_active_break_glass(
    lease: Dict[str, object],
    *,
    agent_id: str,
) -> bool:
    if bool(lease.get('stale')):
        return False
    if agent_id and str(lease.get('agent') or '').strip() != str(agent_id or '').strip():
        return False
    return bool(lease.get('forced')) or bool(list_tokens(lease.get('force_override_reasons')))


def _sentence_from_summary_line(line: str) -> str:
    normalized = str(line or '').strip()
    if not normalized:
        return ''
    sentence = normalized[0].upper() + normalized[1:]
    if sentence[-1] not in '.!?':
        sentence = f'{sentence}.'
    return sentence
