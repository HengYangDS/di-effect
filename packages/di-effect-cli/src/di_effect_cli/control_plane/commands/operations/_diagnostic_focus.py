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
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.control_plane.state.analysis.closeout.priority import (
    agent_tail_close_priority_entries,
)
from di_effect_cli.control_plane.state.analysis.task.convergence import (
    resolve_task_convergence_profile,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_takeover_allowed,
)
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens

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
# Public API
# ============================================================================


def prioritize_focus_candidate_with_selector(
    candidate: Optional[Dict[str, object]],
    *,
    snapshot: Optional[object],
    awareness: Dict[str, object],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    agent_id: str,
    select_candidate_fn: Callable[..., Optional[Dict[str, object]]],
) -> Optional[Dict[str, object]]:
    """Return one focus candidate after coordination-priority overrides are applied."""
    if not str(agent_id or '').strip():
        return dict(candidate) if isinstance(candidate, dict) else candidate
    task_executions = getattr(snapshot, 'task_executions', {}) if snapshot is not None else {}
    priority_actions = focus_coordination_actions(awareness, agent_id=agent_id)
    priority_task_kinds = _focus_priority_task_kinds(priority_actions, agent_id=agent_id)
    priority_task_ids = list(priority_task_kinds)
    payload = dict(candidate) if isinstance(candidate, dict) else None
    payload = _priority_subset_candidate(
        payload,
        priority_task_ids=priority_task_ids,
        priority_task_kinds=priority_task_kinds,
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        root=getattr(getattr(snapshot, 'paths', None), 'root', None)
        if snapshot is not None
        else None,
        handoffs_dir=(
            getattr(getattr(snapshot, 'paths', None), 'handoffs_dir', None)
            if snapshot is not None
            else None
        ),
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        select_candidate_fn=select_candidate_fn,
    )
    tail_close_entries = agent_tail_close_priority_entries(
        snapshot,
        awareness=awareness,
        agent_id=agent_id,
    )
    closeout_priority_task_kinds = _tail_close_priority_task_kinds(tail_close_entries)
    closeout_priority_task_ids = list(closeout_priority_task_kinds)
    payload = _priority_subset_candidate(
        payload,
        priority_task_ids=closeout_priority_task_ids,
        priority_task_kinds=closeout_priority_task_kinds,
        tasks=tasks,
        leases=leases,
        task_executions=task_executions,
        root=getattr(getattr(snapshot, 'paths', None), 'root', None)
        if snapshot is not None
        else None,
        handoffs_dir=(
            getattr(getattr(snapshot, 'paths', None), 'handoffs_dir', None)
            if snapshot is not None
            else None
        ),
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        select_candidate_fn=select_candidate_fn,
    )
    return _attach_task_convergence_profile(payload, snapshot=snapshot, agent_id=agent_id)


def focus_coordination_summary(
    actions: List[Dict[str, object]],
    *,
    overridden: bool,
    priority_kinds: List[str],
) -> str:
    """Return one stable summary for coordination-driven focus priority."""
    prefix = 'coordination override' if overridden else 'coordination priority'
    if not actions:
        label = _focus_priority_label(priority_kinds)
        return f'{prefix}: {label}' if label else ''
    label = str(actions[0].get('kind') or '').strip().replace('-', ' ')
    return f'{prefix}: {label}'


def focus_coordination_actions(
    awareness: Dict[str, object],
    *,
    agent_id: str,
    task_id: str = '',
) -> List[Dict[str, object]]:
    """Return coordination actions relevant to one agent and optional task."""
    agent_token = str(agent_id or '').strip()
    task_token = str(task_id or '').strip()
    actions: List[Dict[str, object]] = []
    for action in _dict_items(awareness.get('coordination_actions')):
        agent_ids = list_tokens(action.get('agent_ids'))
        if agent_token and agent_token not in agent_ids:
            continue
        if task_token and task_token not in list_tokens(action.get('task_ids')):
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
            tuple(list_tokens(action.get('task_ids'))),
        )
    )
    return actions


# ============================================================================
# Private Helpers
# ============================================================================


def _dict_items(value: object) -> List[Dict[str, object]]:
    """Return dictionary items from one dynamic JSON-like list."""
    if not isinstance(value, list):
        return []
    return [
        {str(key): item_value for key, item_value in item.items()}
        for item in value
        if isinstance(item, dict)
    ]


def _focus_priority_label(priority_kinds: List[str]) -> str:
    """Return the summary label for one set of fallback coordination priorities."""
    if 'break-glass' in priority_kinds and 'closeout-gap' in priority_kinds:
        return 'tail close'
    if 'break-glass' in priority_kinds:
        return 'break-glass'
    if 'closeout-gap' in priority_kinds:
        return 'closeout gap'
    return ''


def _focus_priority_task_ids(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> List[str]:
    return list(_focus_priority_task_kinds(actions, agent_id=agent_id))


def _focus_priority_task_kinds(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> Dict[str, List[str]]:
    task_ids: List[str] = []
    task_kinds: Dict[str, List[str]] = {}
    for action in actions:
        kind = str(action.get('kind') or '').strip()
        reclaimable_claim = coordination_action_takeover_allowed(action, agent_id=agent_id)
        if kind not in _FOCUS_OVERRIDE_ACTION_KINDS and not reclaimable_claim:
            continue
        if not coordination_action_is_actionable_for_agent(action, agent_id=agent_id):
            continue
        if _coordination_action_claimed_by_other(action, agent_id=agent_id):
            continue
        for task_id in list_tokens(action.get('task_ids')):
            if task_id not in task_kinds:
                task_ids.append(task_id)
                task_kinds[task_id] = []
            if kind and kind not in task_kinds[task_id]:
                task_kinds[task_id].append(kind)
    return {task_id: list(task_kinds.get(task_id) or []) for task_id in task_ids}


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


def _priority_subset_candidate(  # noqa: PLR0913
    candidate: Optional[Dict[str, object]],
    *,
    priority_task_ids: List[str],
    priority_task_kinds: Dict[str, List[str]],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    task_executions: Optional[Dict[str, Dict[str, object]]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    select_candidate_fn: Callable[..., Optional[Dict[str, object]]],
) -> Optional[Dict[str, object]]:
    payload = dict(candidate) if isinstance(candidate, dict) else None
    if not priority_task_ids:
        return payload
    current_task_id = str((payload or {}).get('task_id') or '').strip()
    if current_task_id in priority_task_ids:
        current_kinds = _priority_kinds_for_task(priority_task_kinds, current_task_id)
        if payload is None:
            payload = {}
        payload['coordination_priority_task_ids'] = _merge_task_priority_ids(
            payload,
            current_task_id=current_task_id,
            priority_task_ids=priority_task_ids,
        )
        payload['coordination_priority_kinds'] = _merge_priority_task_kinds(
            payload,
            task_id=current_task_id,
            task_kinds=current_kinds,
        )
        payload['coordination_priority_override'] = bool(
            payload.get('coordination_priority_override')
        )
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
        root=root,
        handoffs_dir=handoffs_dir,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
    )
    if not priority_candidate:
        direct_candidate = _direct_priority_candidate(
            priority_task_ids=priority_task_ids,
            priority_task_kinds=priority_task_kinds,
            tasks=tasks,
            leases=leases,
        )
        if not direct_candidate:
            return payload if current_task_id else None
        priority_candidate = direct_candidate
    priority_task_id = str(priority_candidate.get('task_id') or '').strip()
    if priority_task_id not in priority_tasks:
        return payload
    overridden = dict(priority_candidate)
    overridden['coordination_priority_override'] = True
    overridden['coordination_priority_task_ids'] = _merge_task_priority_ids(
        candidate,
        current_task_id=priority_task_id,
        priority_task_ids=priority_task_ids,
    )
    overridden['coordination_priority_kinds'] = _merge_priority_task_kinds(
        candidate,
        task_id=priority_task_id,
        task_kinds=_priority_kinds_for_task(priority_task_kinds, priority_task_id),
    )
    return overridden


def _direct_priority_candidate(
    *,
    priority_task_ids: List[str],
    priority_task_kinds: Dict[str, List[str]],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
) -> Optional[Dict[str, object]]:
    """Return one synthetic candidate when priority routing targets score-ineligible debt."""
    for task_id in priority_task_ids:
        task = tasks.get(task_id)
        if not isinstance(task, dict):
            continue
        lease = leases.get(task_id)
        lease = lease if isinstance(lease, dict) else {}
        return {
            'task_id': task_id,
            'score': 0.0,
            'reasons': [
                _focus_priority_reason(_priority_kinds_for_task(priority_task_kinds, task_id))
            ],
            'stale': bool(lease.get('stale')),
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
            'status': str(task.get('status') or '').strip(),
        }
    return None


def _attach_task_convergence_profile(
    candidate: Optional[Dict[str, object]],
    *,
    snapshot: Optional[object],
    agent_id: str,
) -> Optional[Dict[str, object]]:
    """Attach the canonical task convergence profile to the selected candidate."""
    if not isinstance(candidate, dict):
        return candidate
    payload = dict(candidate)
    task_id = str(payload.get('task_id') or '').strip()
    if not task_id:
        return payload
    convergence_profile = resolve_task_convergence_profile(
        snapshot,
        task_id=task_id,
        agent_id=agent_id,
    )
    if convergence_profile:
        payload.update(convergence_profile)
    return payload


def _focus_priority_reason(priority_kinds: List[str]) -> str:
    """Return one machine-readable reason string for a priority-routed candidate."""
    label = _focus_priority_label(priority_kinds)
    return f'{label} debt' if label else 'coordination priority'


def _tail_close_priority_task_kinds(
    entries: List[Dict[str, object]],
) -> Dict[str, List[str]]:
    task_kinds: Dict[str, List[str]] = {}
    task_ids: List[str] = []
    for entry in entries:
        task_id = str(entry.get('task_id') or '').strip()
        if not task_id:
            continue
        if task_id not in task_kinds:
            task_ids.append(task_id)
            task_kinds[task_id] = []
        for kind in list_tokens(entry.get('priority_kinds')):
            token = str(kind or '').strip()
            if token and token not in task_kinds[task_id]:
                task_kinds[task_id].append(token)
    return {task_id: list(task_kinds.get(task_id) or []) for task_id in task_ids}


def _priority_kinds_for_task(
    priority_task_kinds: Dict[str, List[str]],
    task_id: str,
) -> List[str]:
    return [
        str(kind).strip()
        for kind in list(priority_task_kinds.get(str(task_id or '').strip()) or [])
        if str(kind).strip()
    ]


def _merge_priority_task_kinds(
    candidate: Optional[Dict[str, object]],
    *,
    task_id: str,
    task_kinds: List[str],
) -> List[str]:
    merged = []
    if (
        isinstance(candidate, dict)
        and str(candidate.get('task_id') or '').strip() == str(task_id or '').strip()
    ):
        merged = list_tokens(candidate.get('coordination_priority_kinds'))
    return merge_list_tokens(merged, task_kinds)


def _merge_task_priority_ids(
    candidate: Optional[Dict[str, object]],
    *,
    current_task_id: str,
    priority_task_ids: List[str],
) -> List[str]:
    merged = []
    if (
        isinstance(candidate, dict)
        and str(candidate.get('task_id') or '').strip() == str(current_task_id or '').strip()
    ):
        merged = list_tokens(candidate.get('coordination_priority_task_ids'))
    return merge_list_tokens(merged, priority_task_ids)


def _select_candidate_with_task_executions(
    select_candidate_fn: Callable[..., Optional[Dict[str, object]]],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    *,
    task_executions: Optional[Dict[str, Dict[str, object]]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
) -> Optional[Dict[str, object]]:
    """Call the injected selector with execution facts only when it supports them."""
    kwargs: Dict[str, object] = {
        'include_stale': include_stale,
        'avoid_overlap': avoid_overlap,
        'score_config': score_config,
    }
    if _supports_select_candidate_kwarg(select_candidate_fn, 'task_executions') and isinstance(
        task_executions, dict
    ):
        kwargs['task_executions'] = task_executions
    if _supports_select_candidate_kwarg(select_candidate_fn, 'root') and root is not None:
        kwargs['root'] = root
    if (
        _supports_select_candidate_kwarg(select_candidate_fn, 'handoffs_dir')
        and handoffs_dir is not None
    ):
        kwargs['handoffs_dir'] = handoffs_dir
    return select_candidate_fn(tasks, leases, **kwargs)


def _supports_select_candidate_kwarg(
    select_candidate_fn: Callable[..., object], kwarg_name: str
) -> bool:
    """Return whether one candidate selector accepts one keyword."""
    try:
        params = signature(select_candidate_fn).parameters
    except (TypeError, ValueError):
        return False
    if kwarg_name in params:
        return True
    return any(param.kind == Parameter.VAR_KEYWORD for param in params.values())
