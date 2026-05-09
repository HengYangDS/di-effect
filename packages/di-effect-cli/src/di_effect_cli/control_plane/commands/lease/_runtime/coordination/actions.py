"""Lease coordination runtime.

Responsibility: Build lease-focused coordination gates, claims, previews, and force reasons.
Usage: Import from lease command orchestration when preflighting or reporting coordination debt.
Boundary: Lease coordination only; command surfaces provide all side-effect dependencies.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.control_plane.state.analysis.closeout.plan import resolve_task_closeout_plan
from di_effect_cli.control_plane.state.analysis.closeout.priority import (
    agent_tail_close_priority_entries,
)
from di_effect_cli.control_plane.state.analysis.closeout.priority import tail_close_debt_label
from di_effect_cli.control_plane.state.analysis.closeout.priority import (
    tail_close_entry_detail_text,
)
from di_effect_cli.control_plane.state.analysis.task.convergence import (
    resolve_task_convergence_profile,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_claim_status,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_in
from di_effect_core.normalize.tokens.text import text_token_is

# ============================================================================
# Types and Constants
# ============================================================================

_COORDINATION_PAIR_LABEL_MIN_AGENT_COUNT = 2

# ============================================================================
# Public API
# ============================================================================


def blocking_coordination_action_preview(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> str:
    """Return operator-facing preview text for one blocking coordination action."""
    claim_status = coordination_action_claim_status(action, agent_id=agent_id)
    kind = text_token(action.get('kind')) or 'coordination debt'
    agent_ids = list_tokens(action.get('agent_ids'))
    if len(agent_ids) >= _COORDINATION_PAIR_LABEL_MIN_AGENT_COUNT:
        agents = f'{agent_ids[0]}<->{agent_ids[1]}'
    else:
        agents = agent_ids[0] if agent_ids else 'peers'
    preview = f'{kind} via {agents}'
    claimed_by_agent_id = text_token(claim_status.get('claimed_by_agent_id'))
    if claimed_by_agent_id:
        preview = f'{preview}; claimed by {claimed_by_agent_id}'
    claim_state = text_token(claim_status.get('claim_state'))
    if claim_state and claim_state != 'active':
        preview = f'{preview}; claim-state={claim_state}'
    if bool(claim_status.get('takeover_requires_force')):
        preview = f'{preview}; force-required'
    if bool(claim_status.get('takeover_now')):
        preview = f'{preview}; takeover=now'
    else:
        takeover_in_seconds = int_token(claim_status.get('takeover_in_seconds'))
        if takeover_in_seconds > 0:
            preview = f'{preview}; takeover-in={takeover_in_seconds}s'
    escalation_in_seconds = int_token(action.get('blocking_escalation_in_seconds'))
    if escalation_in_seconds > 0:
        preview = f'{preview}; escalates-in={escalation_in_seconds}s'
    return preview


def lease_coordination_priority_error(
    *,
    task_id: str,
    agent_id: str,
    snapshot: DynamicValue,
    force: bool,
    deps: DynamicValue,
) -> str:
    """Return the coordination-priority lease gate error, if any."""
    if force:
        return ''
    awareness = deps.resolve_agent_awareness(
        snapshot,
        agent_id,
        surface='selection',
        project_awareness_fn=deps.project_agent_awareness,
    )
    tail_close_entries = [
        entry
        for entry in agent_tail_close_priority_entries(
            snapshot,
            awareness=awareness,
            agent_id=agent_id,
        )
        if text_token(entry.get('task_id')) != task_id
    ]
    if tail_close_entries:
        preview_limit = int(getattr(deps, 'coordination_action_preview_limit', 2) or 2)
        tail_close_task_ids = [
            text_token(entry.get('task_id'))
            for entry in tail_close_entries
            if text_token(entry.get('task_id'))
        ]
        preview = ', '.join(tail_close_task_ids[:preview_limit])
        if len(tail_close_task_ids) > preview_limit:
            preview = f'{preview}, +{len(tail_close_task_ids) - preview_limit} more'
        closeout_detail = _tail_close_detail_text(
            tail_close_entries[0] if tail_close_entries else {},
            snapshot=snapshot,
            agent_id=agent_id,
        )
        return (
            'Agent {} has {} on {}; close {} before acquiring {}. {}Use --force to override.'
        ).format(
            agent_id,
            tail_close_debt_label(tail_close_entries),
            preview,
            'it' if len(tail_close_task_ids) == 1 else 'them',
            task_id,
            f'{closeout_detail} ' if closeout_detail else '',
        )
    blocking_actions = blocking_coordination_actions(awareness, agent_id=agent_id, deps=deps)
    if not blocking_actions:
        return ''
    blocking_task_ids = _coordination_task_ids(blocking_actions)
    if task_id in blocking_task_ids:
        return ''
    action_preview = ', '.join(
        [
            blocking_coordination_action_preview(action, agent_id=agent_id)
            for action in blocking_actions[: deps.coordination_action_preview_limit]
        ]
    )
    if len(blocking_actions) > deps.coordination_action_preview_limit:
        action_preview = (
            f'{action_preview}, '
            f'+{len(blocking_actions) - deps.coordination_action_preview_limit} more'
        )
    message_prefix = _lease_coordination_priority_prefix(blocking_actions)
    if blocking_task_ids:
        return (
            '{} requires attention before leasing {}: '
            'resolve {} first ({}). Use --force to override.'
        ).format(
            message_prefix,
            task_id,
            ', '.join(blocking_task_ids),
            action_preview,
        )
    return ('{} requires attention before leasing {} ({}). Use --force to override.').format(
        message_prefix,
        task_id,
        action_preview or 'coordination convergence pending',
    )


def lease_force_override_reasons(
    *,
    task_id: str,
    agent_id: str,
    snapshot: DynamicValue,
    awareness: Optional[Dict[str, object]],
    deps: DynamicValue,
) -> List[str]:
    """Return structured reasons for a forced lease-acquire override."""
    projected_awareness = (
        awareness
        if isinstance(awareness, dict)
        else deps.resolve_agent_awareness(
            snapshot,
            agent_id,
            surface='selection',
            project_awareness_fn=deps.project_agent_awareness,
        )
    )
    reasons: List[str] = []
    tail_close_entries = [
        entry
        for entry in agent_tail_close_priority_entries(
            snapshot,
            awareness=projected_awareness,
            agent_id=agent_id,
        )
        if text_token(entry.get('task_id')) != task_id
    ]
    if any(
        'break-glass' in list_tokens(entry.get('priority_kinds')) for entry in tail_close_entries
    ):
        reasons.append('break-glass-override')
    if any(
        'closeout-gap' in list_tokens(entry.get('priority_kinds')) for entry in tail_close_entries
    ):
        reasons.append('closeout-debt-override')
    blocking_actions = blocking_coordination_actions(
        projected_awareness,
        agent_id=agent_id,
        deps=deps,
    )
    blocking_task_ids = _coordination_task_ids(blocking_actions)
    if blocking_actions and task_id not in blocking_task_ids:
        reasons.append('coordination-priority-override')
    task_convergence_profile = resolve_task_convergence_profile(
        snapshot,
        task_id=task_id,
        agent_id=agent_id,
    )
    if list_tokens(task_convergence_profile.get('owner_wip_blocking_task_ids')):
        reasons.append('owner-surface-wip-override')
    return reasons


def claim_coordination_actions_for_task(
    *,
    agent_id: str,
    snapshot: DynamicValue,
    task_id: str,
    paths: DynamicValue,
    deps: DynamicValue,
) -> List[Dict[str, object]]:
    """Claim actionable coordination debt related to one acquired task."""
    task_token = text_token(task_id)
    if not task_token:
        return []
    awareness = deps.resolve_agent_awareness(
        snapshot,
        agent_id,
        surface='selection',
        project_awareness_fn=deps.project_agent_awareness,
    )
    claimable_actions: List[Dict[str, object]] = []
    for raw_action in list(awareness.get('coordination_actions') or []):
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        if task_token not in list_tokens(action.get('task_ids')):
            continue
        if not deps.coordination_action_is_actionable_for_agent(action, agent_id=agent_id):
            continue
        claimable_actions.append(action)
    if not claimable_actions:
        return []
    claimed_actions = deps.claim_coordination_actions(
        claimable_actions,
        actor_agent_id=agent_id,
        paths=paths,
        enforce_single_writer=False,
    )
    if claimed_actions:
        _append_coordination_claim_event(
            claimed_actions,
            agent_id=agent_id,
            paths=paths,
            deps=deps,
        )
    return claimed_actions


def blocking_coordination_actions(
    awareness: Dict[str, object],
    *,
    agent_id: str,
    deps: DynamicValue,
) -> List[Dict[str, object]]:
    """Return blocking coordination actions relevant to one agent."""
    agent_token = text_token(agent_id)
    actions: List[Dict[str, object]] = []
    raw_actions = awareness.get('coordination_actions')
    coordination_actions_payload = raw_actions if isinstance(raw_actions, list) else []
    for raw_action in coordination_actions_payload:
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        if not _lease_coordination_action_blocks_new_work(action, agent_id=agent_token):
            continue
        agent_ids = list_tokens(action.get('agent_ids'))
        if agent_token and agent_token not in agent_ids:
            continue
        if not deps.coordination_action_is_actionable_for_agent(action, agent_id=agent_token):
            continue
        if deps.coordination_action_blocking_claim_owner(action, agent_id=agent_token):
            continue
        actions.append(action)
    return actions


# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_task_ids(actions: List[Dict[str, object]]) -> List[str]:
    return collect_value_tokens(*(action.get('task_ids') for action in actions))


def _coordination_peer_ids(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> List[str]:
    peer_agent_ids: List[str] = []
    seen = set()
    agent_token = text_token(agent_id)
    for peer_agent_id in collect_value_tokens(*(action.get('agent_ids') for action in actions)):
        if peer_agent_id == agent_token or peer_agent_id in seen:
            continue
        peer_agent_ids.append(peer_agent_id)
        seen.add(peer_agent_id)
    return peer_agent_ids


def _lease_coordination_action_blocks_new_work(
    action: Dict[str, object],
    *,
    agent_id: str,
) -> bool:
    if not coordination_action_is_actionable_for_agent(action, agent_id=agent_id):
        return False
    if text_token_in(
        action.get('kind'),
        (
            'stalled-observation-gap',
            'handoff-observation-gap',
            'pending-observation-gap',
        ),
    ):
        return True
    return text_token_is(action.get('severity'), 'blocking')


def _lease_coordination_priority_prefix(actions: List[Dict[str, object]]) -> str:
    if any(text_token_is(action.get('severity'), 'blocking') for action in actions):
        return 'Blocking coordination debt'
    return 'Pending coordination debt'


def _tail_close_detail_text(
    entry: Dict[str, object],
    *,
    snapshot: DynamicValue,
    agent_id: str,
) -> str:
    return tail_close_entry_detail_text(
        entry,
        snapshot=snapshot,
        agent_id=agent_id,
        resolve_task_closeout_plan_fn=resolve_task_closeout_plan,
    )


def _append_coordination_claim_event(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
    paths: DynamicValue,
    deps: DynamicValue,
) -> None:
    task_ids = _coordination_task_ids(actions)
    peer_agent_ids = _coordination_peer_ids(actions, agent_id=agent_id)
    event = {
        'type': 'coordination.claim',
        'agent': agent_id,
        'coordination_keys': [
            deps.coordination_action_key(action)
            for action in actions
            if deps.coordination_action_key(action)
        ],
        'coordination_kinds': sorted(
            {text_token(action.get('kind')) for action in actions if text_token(action.get('kind'))}
        ),
        'peer_agent_ids': peer_agent_ids,
    }
    if task_ids:
        event['task_id'] = task_ids[0]
        if len(task_ids) > 1:
            event['related_task_ids'] = task_ids[1:]
    reclaimed_from_agent_ids = sorted(
        {
            text_token(action.get('reclaimed_from_agent_id'))
            for action in actions
            if text_token(action.get('reclaimed_from_agent_id'))
        }
    )
    if reclaimed_from_agent_ids:
        event['reclaimed_from_agent_ids'] = reclaimed_from_agent_ids
    deps.append_event(event, paths=paths)
