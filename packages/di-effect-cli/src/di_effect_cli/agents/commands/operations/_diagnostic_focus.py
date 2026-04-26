"""Diagnostic focus-priority helpers.

Responsibility: Rank coordination-driven focus overrides for control-plane recommendations.
Usage: Import from diagnostics or loop commands when coordination debt can supersede score-only focus.
Boundary: Pure selection logic only; no CLI output, observation gating, or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from inspect import Parameter
from inspect import signature
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.agents.state.analysis.closeout_contract import resolve_task_owner_surface_wip
from di_effect_cli.agents.state.analysis.closeout_contract import resolve_task_start_contract
from di_effect_cli.agents.state.analysis.closeout_plan import resolve_task_closeout_plan
from di_effect_cli.agents.state.analysis.closeout_priority import agent_tail_close_priority_entries
from di_effect_cli.agents.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.agents.state.runtime.coordination_claims import (
    coordination_action_takeover_allowed,
)

# ============================================================================
# Types and Constants
# ============================================================================

_COORDINATION_PRIORITY_SEVERITY_ORDER = {
    'blocking': 0,
    'action': 1,
    'notice': 2,
}
_FOCUS_OVERRIDE_ACTION_KINDS = {
    'stalled-observation-gap',
    'handoff-observation-gap',
    'pending-observation-gap',
}

# ============================================================================
# Private Helpers
# ============================================================================


def _prioritize_focus_candidate(
    candidate: Dict[str, object],
    *,
    snapshot: Optional[object],
    awareness: Dict[str, object],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    agent_id: str,
    select_candidate_fn,
) -> Dict[str, object]:
    """Return one focus candidate after coordination-priority overrides are applied."""
    task_executions = getattr(snapshot, 'task_executions', {}) if snapshot is not None else {}
    priority_actions = _focus_coordination_actions(awareness, agent_id=agent_id)
    priority_task_ids = _focus_priority_task_ids(priority_actions, agent_id=agent_id)
    payload = dict(candidate)
    payload = _priority_subset_candidate(
        payload,
        priority_task_ids=priority_task_ids,
        priority_kinds=sorted(
            {
                str(action.get('kind') or '').strip()
                for action in priority_actions
                if str(action.get('kind') or '').strip()
            }
        ),
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        select_candidate_fn=select_candidate_fn,
    )
    if bool(payload.get('coordination_priority_override')):
        return _attach_closeout_plan(payload, snapshot=snapshot, agent_id=agent_id)
    if priority_task_ids:
        return _attach_closeout_plan(payload, snapshot=snapshot, agent_id=agent_id)
    tail_close_entries = agent_tail_close_priority_entries(
        snapshot,
        awareness=awareness,
        agent_id=agent_id,
    )
    closeout_priority_task_ids = [
        str(entry.get('task_id') or '').strip()
        for entry in tail_close_entries
        if str(entry.get('task_id') or '').strip()
    ]
    payload = _priority_subset_candidate(
        payload,
        priority_task_ids=closeout_priority_task_ids,
        priority_kinds=_merge_unique_tokens(
            [
                str(kind).strip()
                for entry in tail_close_entries
                for kind in list(entry.get('priority_kinds') or [])
                if str(kind).strip()
            ]
        ),
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        select_candidate_fn=select_candidate_fn,
    )
    return _attach_closeout_plan(payload, snapshot=snapshot, agent_id=agent_id)


def _focus_coordination_summary(
    actions: List[Dict[str, object]],
    *,
    overridden: bool,
    priority_kinds: List[str],
) -> str:
    prefix = 'coordination override' if overridden else 'coordination priority'
    if not actions:
        label = _focus_priority_label(priority_kinds)
        return '{0}: {1}'.format(prefix, label) if label else ''
    label = str(actions[0].get('kind') or '').strip().replace('-', ' ')
    return '{0}: {1}'.format(prefix, label)


def _focus_priority_label(priority_kinds: List[str]) -> str:
    """Return the summary label for one set of fallback coordination priorities."""
    if 'break-glass' in priority_kinds and 'closeout-gap' in priority_kinds:
        return 'tail close'
    if 'break-glass' in priority_kinds:
        return 'break-glass'
    if 'closeout-gap' in priority_kinds:
        return 'closeout gap'
    return ''


def _focus_coordination_actions(
    awareness: Dict[str, object],
    *,
    agent_id: str,
    task_id: str = '',
) -> List[Dict[str, object]]:
    agent_token = str(agent_id or '').strip()
    task_token = str(task_id or '').strip()
    actions: List[Dict[str, object]] = []
    for raw_action in list(awareness.get('coordination_actions') or []):
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        agent_ids = _normalized_tokens(action.get('agent_ids'))
        if agent_token and agent_token not in agent_ids:
            continue
        if task_token and task_token not in _normalized_tokens(action.get('task_ids')):
            continue
        actions.append(action)
    actions.sort(
        key=lambda action: (
            _coordination_action_claim_rank(action, agent_id=agent_token),
            0 if bool(action.get('escalated')) else 1,
            0 if not bool(action.get('acked')) else 1,
            _COORDINATION_PRIORITY_SEVERITY_ORDER.get(
                str(action.get('severity') or '').strip(),
                len(_COORDINATION_PRIORITY_SEVERITY_ORDER),
            ),
            str(action.get('kind') or '').strip(),
            tuple(_normalized_tokens(action.get('task_ids'))),
        )
    )
    return actions


def _focus_priority_task_ids(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> List[str]:
    task_ids: List[str] = []
    seen = set()
    for action in actions:
        kind = str(action.get('kind') or '').strip()
        reclaimable_claim = coordination_action_takeover_allowed(action, agent_id=agent_id)
        if kind not in _FOCUS_OVERRIDE_ACTION_KINDS and not reclaimable_claim:
            continue
        if not coordination_action_is_actionable_for_agent(action, agent_id=agent_id):
            continue
        if _coordination_action_claimed_by_other(action, agent_id=agent_id):
            continue
        for task_id in _normalized_tokens(action.get('task_ids')):
            if task_id in seen:
                continue
            task_ids.append(task_id)
            seen.add(task_id)
    return task_ids


def _coordination_action_claim_rank(
    action: Dict[str, object],
    *,
    agent_id: str,
) -> int:
    claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip()
    agent_token = str(agent_id or '').strip()
    if claimed_by_agent_id and agent_token and claimed_by_agent_id == agent_token:
        return 0
    if coordination_action_takeover_allowed(action, agent_id=agent_token):
        return 1
    if not claimed_by_agent_id:
        return 2
    return 3


def _coordination_action_claimed_by_other(
    action: Dict[str, object],
    *,
    agent_id: str,
) -> bool:
    return bool(coordination_action_blocking_claim_owner(action, agent_id=agent_id))


def _priority_subset_candidate(
    candidate: Dict[str, object],
    *,
    priority_task_ids: List[str],
    priority_kinds: List[str],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    task_executions: Optional[Dict[str, Dict[str, object]]],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    select_candidate_fn,
) -> Dict[str, object]:
    payload = dict(candidate)
    if not priority_task_ids:
        return payload
    payload['coordination_priority_task_ids'] = priority_task_ids
    payload['coordination_priority_kinds'] = _merge_unique_tokens(
        payload.get('coordination_priority_kinds'),
        priority_kinds,
    )
    payload['coordination_priority_override'] = False
    current_task_id = str(payload.get('task_id') or '').strip()
    if current_task_id in priority_task_ids:
        return payload
    priority_tasks = {
        task_id: dict(tasks.get(task_id) or {})
        for task_id in priority_task_ids
        if isinstance(tasks.get(task_id), dict)
    }
    if not priority_tasks:
        return payload
    priority_candidate = _select_candidate_with_task_executions(
        select_candidate_fn,
        priority_tasks,
        leases,
        task_executions=task_executions,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
    )
    if not priority_candidate:
        return payload
    priority_task_id = str(priority_candidate.get('task_id') or '').strip()
    if priority_task_id not in priority_tasks:
        return payload
    overridden = dict(priority_candidate)
    overridden['coordination_priority_override'] = True
    overridden['coordination_priority_task_ids'] = priority_task_ids
    overridden['coordination_priority_kinds'] = _merge_unique_tokens(
        overridden.get('coordination_priority_kinds'),
        priority_kinds,
    )
    return overridden


def _attach_closeout_plan(
    candidate: Dict[str, object],
    *,
    snapshot: Optional[object],
    agent_id: str,
) -> Dict[str, object]:
    """Attach derived start and closeout contracts to the selected candidate."""
    payload = dict(candidate)
    task_id = str(payload.get('task_id') or '').strip()
    if not task_id:
        return payload
    tasks = getattr(snapshot, 'tasks', {}) if snapshot is not None else {}
    leases = getattr(snapshot, 'leases', {}) if snapshot is not None else {}
    task_executions = getattr(snapshot, 'task_executions', {}) if snapshot is not None else {}
    task = dict(tasks.get(task_id) or {}) if isinstance(tasks, dict) else {}
    if task:
        start_contract = resolve_task_start_contract(
            task=task,
            transition_capsule=task.get('transition_capsule'),
        )
        payload['start_contract'] = start_contract
        payload['start_gap_fields'] = list(start_contract.get('start_gap_fields') or [])
        payload['start_ready'] = bool(start_contract.get('start_ready'))
        owner_surface_wip = resolve_task_owner_surface_wip(
            task_id=task_id,
            task=task,
            tasks=tasks if isinstance(tasks, dict) else {},
            leases=leases if isinstance(leases, dict) else {},
            task_executions=task_executions if isinstance(task_executions, dict) else {},
        )
        payload['owner_surface_wip'] = owner_surface_wip
        payload['owner_wip_blocking_task_ids'] = list(
            owner_surface_wip.get('wip_blocking_task_ids') or []
        )
        payload['owner_wip_ready'] = bool(owner_surface_wip.get('wip_cap_ready', True))
    closeout_plan = resolve_task_closeout_plan(
        snapshot,
        task_id=task_id,
        agent_id=agent_id,
    )
    if closeout_plan:
        payload['closeout_plan'] = closeout_plan
    return payload


def _normalized_tokens(values: object) -> List[str]:
    if not isinstance(values, list):
        return []
    return [str(value).strip() for value in values if str(value).strip()]


def _merge_unique_tokens(*values: object) -> List[str]:
    tokens: List[str] = []
    seen = set()
    for value in values:
        if not isinstance(value, list):
            continue
        for item in value:
            token = str(item or '').strip()
            if not token or token in seen:
                continue
            tokens.append(token)
            seen.add(token)
    return tokens


def _select_candidate_with_task_executions(
    select_candidate_fn,
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    *,
    task_executions: Optional[Dict[str, Dict[str, object]]],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
) -> Optional[Dict[str, object]]:
    """Call the injected selector with execution facts only when it supports them."""
    kwargs = {
        'include_stale': include_stale,
        'avoid_overlap': avoid_overlap,
        'score_config': score_config,
    }
    if _supports_task_execution_kwarg(select_candidate_fn) and isinstance(task_executions, dict):
        kwargs['task_executions'] = task_executions
    return select_candidate_fn(tasks, leases, **kwargs)


def _supports_task_execution_kwarg(select_candidate_fn) -> bool:
    """Return whether one candidate selector accepts ``task_executions``."""
    try:
        params = signature(select_candidate_fn).parameters
    except (TypeError, ValueError):
        return False
    if 'task_executions' in params:
        return True
    return any(param.kind == Parameter.VAR_KEYWORD for param in params.values())
