"""Control-loop coordination reporting helpers.

Responsibility: Render candidate coordination context for watch and autopilot loops.
Usage: Import from control-loop orchestration to explain focus picks and observation blocks.
Boundary: Presentation and filtering only; callers provide projection and report emission hooks.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_lines
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_claim_status,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_takeover_allowed,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    observation_followup_command,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import selected_agent_view
from di_effect_core.normalize.tokens.numbers import int_token

# ============================================================================
# Public API
# ============================================================================


def emit_candidate_coordination_report(
    prefix: str,
    *,
    snapshot: Optional[object],
    candidate: Optional[Dict[str, object]],
    agent_id: str,
    awareness_override: Optional[Dict[str, object]] = None,
    emit_runtime_report_fn: Callable[..., None],
    resolve_report_awareness_fn: Callable[..., Dict[str, object]],
) -> None:
    """Emit one candidate-specific coordination report when actionable context exists."""
    if snapshot is None or not candidate or not str(agent_id or '').strip():
        return
    task_id = str(candidate.get('task_id') or '').strip()
    if not task_id:
        return
    awareness = awareness_override
    if not isinstance(awareness, dict):
        awareness = resolve_report_awareness_fn(
            snapshot,
            task_id=task_id,
            agent_id=agent_id,
        )
    actions = _candidate_coordination_actions_from_awareness(
        awareness,
        task_id=task_id,
        agent_id=agent_id,
    )
    agent_view = selected_agent_view(awareness, agent_id) or {}
    closeout_lines = _candidate_closeout_lines(
        candidate=candidate,
        agent_view=agent_view,
        task_id=task_id,
    )
    observation_lines = _candidate_observation_lines(
        agent_view,
        task_id=task_id,
    )
    if not actions and not observation_lines and not closeout_lines:
        return
    rows: List[Tuple[str, object]] = [('Task', task_id)]
    if actions:
        kinds = sorted(
            {
                str(action.get('kind') or '').strip()
                for action in actions
                if str(action.get('kind') or '').strip()
            }
        )
        claimed_by = sorted(
            {
                str(action.get('claimed_by_agent_id') or '').strip()
                for action in actions
                if str(action.get('claimed_by_agent_id') or '').strip()
            }
        )
        rows.extend(
            [
                ('Coordination', ', '.join(kinds) or 'coordination'),
                ('Escalated', len([action for action in actions if bool(action.get('escalated'))])),
                ('Claimed by', ', '.join(claimed_by) or 'unclaimed'),
                (
                    'Reclaimable',
                    len(
                        [
                            action
                            for action in actions
                            if coordination_action_takeover_allowed(action, agent_id='')
                        ]
                    ),
                ),
            ]
        )
    elif closeout_lines:
        rows.append(('Coordination', _candidate_tail_close_label(candidate)))
    elif observation_lines:
        rows.append(('Coordination', 'observation debt'))
    if 'coordination_priority_override' in candidate:
        rows.append(
            (
                'Priority override',
                bool(candidate.get('coordination_priority_override')),
            )
        )
    body = (
        observation_lines
        + closeout_lines
        + [candidate_coordination_line(action, agent_id=agent_id) for action in actions[:4]]
    )
    emit_runtime_report_fn(
        f'{prefix} Coordination',
        rows=rows,
        body=body,
    )


def candidate_coordination_actions(
    snapshot: object,
    *,
    task_id: str,
    agent_id: str,
    resolve_report_awareness_fn: Callable[..., Dict[str, object]],
) -> List[Dict[str, object]]:
    """Return candidate-scoped coordination actions visible to one agent."""
    awareness = resolve_report_awareness_fn(
        snapshot,
        task_id=task_id,
        agent_id=agent_id,
    )
    return _candidate_coordination_actions_from_awareness(
        awareness,
        task_id=task_id,
        agent_id=agent_id,
    )


def emit_autopilot_observation_block_report(
    *,
    candidate_task_id: str,
    agent_id: str,
    error: str,
    emit_runtime_report_fn: Callable[..., None],
) -> None:
    """Emit an autopilot report when stale observation blocks lease acquisition."""
    body = [error] if error else []
    body.append('Skipped lease acquisition until current control-plane state is observed.')
    emit_runtime_report_fn(
        'Autopilot Freshness',
        rows=[
            ('Task', candidate_task_id),
            ('Agent', agent_id),
            ('Blocked by', 'lagging observation'),
        ],
        body=body,
    )


def candidate_coordination_line(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> str:
    """Render one concise coordination action line for loop reports."""
    kind = str(action.get('kind') or '').strip() or 'coordination'
    details = _coordination_claim_details(action, agent_id=agent_id)
    details.extend(_coordination_takeover_details(action, agent_id=agent_id))
    escalation_detail = _coordination_escalation_detail(action)
    if escalation_detail:
        details.append(escalation_detail)
    cycle_detail = _coordination_cycle_detail(action)
    if cycle_detail:
        details.append(cycle_detail)
    if not details:
        return kind
    return '{}: {}'.format(kind, '; '.join(details))


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_coordination_actions_from_awareness(
    awareness: Dict[str, object],
    *,
    task_id: str,
    agent_id: str,
) -> List[Dict[str, object]]:
    actions: List[Dict[str, object]] = []
    for raw_action in object_list(awareness.get('coordination_actions')):
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        task_ids = [
            str(item).strip() for item in object_list(action.get('task_ids')) if str(item).strip()
        ]
        if task_id not in task_ids:
            continue
        if not coordination_action_is_actionable_for_agent(action, agent_id=agent_id):
            continue
        actions.append(action)
    return actions


def _candidate_observation_lines(
    agent_view: Dict[str, object],
    *,
    task_id: str,
) -> List[str]:
    lines: List[str] = []
    summary = str(agent_view.get('observation_summary') or '').strip()
    if summary:
        lines.append(f'observation: {summary}')
    followup_command = str(agent_view.get('observation_followup_command') or '').strip()
    if not followup_command:
        followup_command = observation_followup_command(agent_view, task_id=task_id)
    if followup_command:
        lines.append(f'observe: {followup_command}')
    return lines


def _candidate_closeout_lines(
    candidate: Dict[str, object],
    *,
    agent_view: Dict[str, object],
    task_id: str,
) -> List[str]:
    token = str(task_id or '').strip()
    if not token:
        return []
    closeout_plan = object_dict(candidate.get('closeout_plan'))
    plan_lines = _candidate_closeout_plan_lines(closeout_plan)
    if plan_lines:
        return plan_lines
    closeout_gap_task_ids = {
        str(item).strip()
        for item in object_list(agent_view.get('closeout_gap_task_ids'))
        if str(item).strip()
    }
    break_glass_task_ids = {
        str(item).strip()
        for item in object_list(agent_view.get('break_glass_task_ids'))
        if str(item).strip()
    }
    priority_kinds = {
        str(item).strip()
        for item in object_list(candidate.get('coordination_priority_kinds'))
        if str(item).strip()
    }
    lines: List[str] = []
    if token in break_glass_task_ids or 'break-glass' in priority_kinds:
        lines.append('break-glass: close the active forced lease before opening new scope')
    if token in closeout_gap_task_ids or 'closeout-gap' in priority_kinds:
        lines.append(
            'closeout: finish the recorded handoff closeout contract before opening new scope'
        )
    if not lines:
        return []
    return lines


def _candidate_closeout_plan_lines(closeout_plan: Dict[str, object]) -> List[str]:
    """Return actionable quiet-mode lines from one attached closeout plan."""
    state = str(closeout_plan.get('state') or '').strip()
    if not closeout_plan or state == 'handoff-ready':
        return []
    return closeout_plan_summary_lines(closeout_plan)


def _candidate_tail_close_label(candidate: Dict[str, object]) -> str:
    closeout_plan = object_dict(candidate.get('closeout_plan'))
    label = str(closeout_plan.get('label') or '').strip()
    if label and str(closeout_plan.get('state') or '').strip() != 'handoff-ready':
        return label
    priority_kinds = {
        str(item).strip()
        for item in object_list(candidate.get('coordination_priority_kinds'))
        if str(item).strip()
    }
    if priority_kinds == {'break-glass'}:
        return 'break-glass debt'
    if priority_kinds == {'closeout-gap'}:
        return 'closeout residue'
    return 'tail-close debt'


def _coordination_claim_details(
    action: Dict[str, object],
    *,
    agent_id: str,
) -> List[str]:
    claim_status = coordination_action_claim_status(action, agent_id=agent_id)
    details: List[str] = []
    claimed_by_agent_id = str(claim_status.get('claimed_by_agent_id') or '').strip()
    if claimed_by_agent_id:
        details.append(f'claimed by {claimed_by_agent_id}')
    claim_state_detail = str(claim_status.get('claim_state_detail') or '').strip()
    if claim_state_detail:
        details.append(claim_state_detail)
    if bool(claim_status.get('takeover_requires_force')):
        details.append('force required')
    return details


def _coordination_takeover_details(
    action: Dict[str, object],
    *,
    agent_id: str,
) -> List[str]:
    claim_status = coordination_action_claim_status(action, agent_id=agent_id)
    details: List[str] = []
    if bool(claim_status.get('takeover_now')):
        details.append('takeover now')
    else:
        takeover_in_seconds = int_token(claim_status.get('takeover_in_seconds'))
        if takeover_in_seconds > 0:
            details.append(f'takeover in {takeover_in_seconds}s')
    takeover_overdue_seconds = int_token(claim_status.get('takeover_overdue_seconds'))
    if takeover_overdue_seconds > 0:
        details.append(f'overdue {takeover_overdue_seconds}s')
    return details


def _coordination_escalation_detail(action: Dict[str, object]) -> str:
    if bool(action.get('escalated')):
        return 'escalated'
    escalation_in_seconds = int_token(action.get('blocking_escalation_in_seconds'))
    if escalation_in_seconds > 0:
        return f'escalates in {escalation_in_seconds}s'
    return ''


def _coordination_cycle_detail(action: Dict[str, object]) -> str:
    cycle = int_token(action.get('coordination_cycle'))
    if cycle > 1:
        return f'cycle {cycle}'
    return ''


def _first_token(values: object) -> str:
    if not isinstance(values, list):
        return ''
    for value in values:
        token = str(value or '').strip()
        if token:
            return token
    return ''


def _preview_tokens(values: object, *, limit: int = 4) -> str:
    if not isinstance(values, list):
        return ''
    tokens = [str(value).strip() for value in values if str(value).strip()]
    if not tokens:
        return ''
    preview = ', '.join(tokens[:limit])
    if len(tokens) > limit:
        preview = f'{preview}, ...'
    return preview
