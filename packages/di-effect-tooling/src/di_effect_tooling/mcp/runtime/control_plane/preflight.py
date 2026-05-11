"""Control-plane MCP mutation preflight payloads.

Responsibility: Build fail-closed kernel-convergence payloads before MCP mutation tools run.
Usage: Call mutation_preflight_payload() with the structured status command result.
Boundary: Pure payload rules only; no subprocess execution, MCP registration, or CLI command building.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_OBSERVE_PREVIEW_LIMIT = 3
_SYNC_STATE_STRUCTURAL_REASONS = frozenset(
    {
        'peer-head-drift',
        'mcp-runtime-drift',
        'repo-local-mcp-drift',
    }
)

# ============================================================================
# Public API
# ============================================================================


def mutation_preflight_payload(
    *,
    status_result: Dict[str, object],
    action_label: str,
    payload_task_id: str,
    remediation_task_id: str,
    focus_result: bool,
    leased: Optional[bool],
    require_peer_convergence: bool,
) -> Dict[str, object]:
    """Return one normalized kernel-convergence preflight payload for mutation flows."""
    structured = _mapping_value(status_result.get('stdout'))
    awareness = _mapping_value(structured.get('awareness'))
    agent_view = _mapping_value(awareness.get('agent_view'))
    convergence = _mapping_value(structured.get('convergence'))
    sync_state = _mapping_value(structured.get('sync_state'))
    warnings = collect_text_tokens(structured.get('warnings'), [status_result.get('stderr')])
    blocking_reasons: List[str] = []
    if not bool(status_result.get('ok')):
        blocking_reasons.append(
            f'Control-plane status preflight failed; refusing {action_label} without a readable live snapshot.'
        )
    if not structured:
        blocking_reasons.append(
            'Control-plane status preflight did not return a structured kernel-convergence payload.'
        )
    blocking_reasons.extend(
        _agent_preflight_blocking_reasons(
            agent_view,
            action_label=action_label,
        )
    )
    blocking_reasons.extend(
        _convergence_preflight_blocking_reasons(
            convergence,
            require_peer_convergence=require_peer_convergence,
        )
    )
    blocking_reasons.extend(
        _sync_state_preflight_blocking_reasons(
            sync_state,
            agent_view=agent_view,
            action_label=action_label,
            require_peer_convergence=require_peer_convergence,
        )
    )
    blocking_reasons = collect_text_tokens(blocking_reasons)
    payload: Dict[str, object] = {
        'action': action_label,
        'status': 'blocked' if blocking_reasons else 'ok',
        'blocked': bool(blocking_reasons),
        'message': _mutation_preflight_message(
            action_label=action_label,
            blocked=bool(blocking_reasons),
        ),
        'blocking_reasons': blocking_reasons,
        'summary': _mapping_value(structured.get('summary')),
        'execution_mode': _mapping_value(structured.get('execution_mode')),
        'directive': structured.get('directive'),
        'convergence': convergence,
        'sync_state': sync_state,
        'awareness': awareness,
        'warnings': warnings,
        'remediation': (
            _mutation_preflight_remediation(
                agent_view,
                sync_state=sync_state,
                remediation_task_id=remediation_task_id,
                blocking_reasons=blocking_reasons,
            )
            if blocking_reasons
            else []
        ),
    }
    if payload_task_id:
        payload['task_id'] = payload_task_id
    if focus_result:
        payload['task_id'] = ''
        payload['available'] = False
        payload['leased'] = False
        payload['coordination_actions'] = []
    elif leased is not None:
        payload['leased'] = bool(leased)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping_value(value: object) -> Dict[str, object]:
    if isinstance(value, dict):
        return cast(Dict[str, object], value)
    return {}


def _mapping_list(value: object) -> List[Dict[str, object]]:
    if not isinstance(value, list):
        return []
    mappings: List[Dict[str, object]] = []
    for item in value:
        if isinstance(item, dict):
            mappings.append(dict(cast(Dict[str, object], item)))
    return mappings


def _agent_preflight_blocking_reasons(
    agent_view: Dict[str, object],
    *,
    action_label: str,
) -> List[str]:
    agent_id = str(agent_view.get('agent_id') or '').strip()
    if not agent_id:
        return [
            f'Selected agent view missing from control-plane status; refusing {action_label} until the '
            'current worktree observes live state.'
        ]
    reasons: List[str] = []
    if not bool(agent_view.get('heartbeat_present')):
        reasons.append(
            f'Agent {agent_id} does not publish a current heartbeat; refusing {action_label} from a blind session.'
        )
    elif bool(agent_view.get('stale')):
        reasons.append(
            f'Agent {agent_id} heartbeat is stale; refusing {action_label} from stale checkout state.'
        )
    if str(agent_view.get('observation_state') or '').strip() == 'lagging':
        summary = str(agent_view.get('observation_summary') or '').strip()
        if not summary:
            summary = 'lagging on unread coordination updates'
        reasons.append(
            f'Agent {agent_id} is {summary}; refusing {action_label} until the latest control-plane changes are observed.'
        )
    elif bool(agent_view.get('progress_stale')):
        reasons.append(
            f'Agent {agent_id} is {_stale_progress_summary(agent_view)}; refusing {action_label} '
            'until fresh live progress is published.'
        )
    return reasons


def _convergence_preflight_blocking_reasons(
    convergence: Dict[str, object],
    *,
    require_peer_convergence: bool,
) -> List[str]:
    if not require_peer_convergence:
        return []
    summary = _mapping_value(convergence.get('summary'))
    readiness = _mapping_value(convergence.get('readiness'))
    if bool(readiness.get('blocked')):
        message = str(readiness.get('message') or '').strip()
        if message:
            return [message]
    tracked_peers = normalize_int(summary.get('tracked_peers'))
    active_peers = normalize_int(summary.get('active_peers'))
    if tracked_peers and active_peers <= 0:
        return [
            'All tracked peer heartbeats are stale; multi-agent coordination is operating on stale memory.'
        ]
    return []


def _sync_state_preflight_blocking_reasons(
    sync_state: Dict[str, object],
    *,
    agent_view: Dict[str, object],
    action_label: str,
    require_peer_convergence: bool,
) -> List[str]:
    if not sync_state:
        return []
    reason_tokens = collect_text_tokens(sync_state.get('reasons'))
    active_reasons = [
        reason
        for reason in reason_tokens
        if _sync_state_reason_blocks_preflight(
            reason,
            agent_view=agent_view,
            require_peer_convergence=require_peer_convergence,
        )
    ]
    if not active_reasons and not bool(sync_state.get('blocked')):
        return []
    if not active_reasons and not bool(sync_state.get('refresh_required')):
        return []
    message = str(sync_state.get('message') or '').strip()
    reason_text = ', '.join(active_reasons) if active_reasons else 'blocked'
    detail = f': {message}' if message else ''
    return [
        f'Sync-state reason {reason_text} blocks {action_label}; follow the returned sync_state.followups before retrying{detail}'
    ]


def _sync_state_reason_blocks_preflight(
    reason: str,
    *,
    agent_view: Dict[str, object],
    require_peer_convergence: bool,
) -> bool:
    if reason in _SYNC_STATE_STRUCTURAL_REASONS:
        return require_peer_convergence
    if reason == 'selected-agent-unread':
        return str(agent_view.get('observation_state') or '').strip() != 'lagging'
    if reason == 'selected-agent-missing-heartbeat':
        return bool(agent_view.get('heartbeat_present'))
    if reason == 'selected-agent-stale-heartbeat':
        return not bool(agent_view.get('stale'))
    if reason == 'selected-agent-stale-progress':
        return not bool(agent_view.get('progress_stale'))
    return bool(reason)


def _mutation_preflight_remediation(
    agent_view: Dict[str, object],
    *,
    sync_state: Dict[str, object],
    remediation_task_id: str,
    blocking_reasons: List[str],
) -> List[Dict[str, object]]:
    state = _agent_preflight_state(agent_view)
    if state == 'lagging':
        return [_observe_remediation(agent_view, remediation_task_id=remediation_task_id)]
    if state == 'stale-progress':
        return [_pulse_remediation(agent_view, require_explicit_progress=True)]
    if state in {'missing', 'stale'}:
        return [_pulse_remediation()]
    sync_followups = _sync_state_followups(sync_state)
    if sync_followups:
        return sync_followups
    return _diagnostic_remediation(blocking_reasons)


def _agent_preflight_state(agent_view: Dict[str, object]) -> str:
    if not str(agent_view.get('agent_id') or '').strip():
        return 'unknown'
    if not bool(agent_view.get('heartbeat_present')):
        return 'missing'
    if bool(agent_view.get('stale')):
        return 'stale'
    if str(agent_view.get('observation_state') or '').strip() == 'lagging':
        return 'lagging'
    if bool(agent_view.get('progress_stale')):
        return 'stale-progress'
    return 'current'


def _observe_remediation(
    agent_view: Dict[str, object],
    *,
    remediation_task_id: str,
) -> Dict[str, object]:
    task_ids = collect_text_tokens(
        [remediation_task_id],
        agent_view.get('coordination_task_ids'),
        agent_view.get('active_task_ids'),
        agent_view.get('handoff_task_ids'),
        agent_view.get('closeout_gap_task_ids'),
        agent_view.get('conflict_task_ids'),
    )[:_OBSERVE_PREVIEW_LIMIT]
    refs = collect_text_tokens(
        agent_view.get('coordination_context_refs'),
        agent_view.get('active_context_refs'),
    )[:_OBSERVE_PREVIEW_LIMIT]
    return {
        'tool': 'control_plane_observe',
        'task_ids': task_ids,
        'refs': refs,
        'observation_followup_command': str(
            agent_view.get('observation_followup_command') or ''
        ).strip(),
        'message': (
            'Acknowledge the latest control-plane state and refresh the current agent heartbeat '
            'before retrying.'
        ),
    }


def _pulse_remediation(
    agent_view: Optional[Dict[str, object]] = None,
    *,
    require_explicit_progress: bool = False,
) -> Dict[str, object]:
    remediation: Dict[str, object] = {
        'tool': 'control_plane_pulse',
        'silent': True,
        'message': 'Refresh the current agent heartbeat before retrying.',
    }
    if not require_explicit_progress:
        return remediation
    current_view = agent_view if isinstance(agent_view, dict) else {}
    remediation['require_explicit_progress'] = True
    remediation['required_fields'] = ['phase', 'summary', 'next_step']
    remediation['message'] = 'Publish a fresh live progress update before retrying.'
    progress_age_seconds = normalize_int(current_view.get('progress_age_seconds'))
    if progress_age_seconds > 0:
        remediation['stale_progress_age_seconds'] = progress_age_seconds
    phase_hint = str(current_view.get('progress_phase') or '').strip()
    summary_hint = str(current_view.get('progress_summary') or '').strip()
    next_step_hint = str(current_view.get('progress_next_step') or '').strip()
    blockers_hint = collect_text_tokens(current_view.get('progress_blockers'))
    owned_paths_hint = collect_text_tokens(current_view.get('progress_owned_paths'))
    evidence_refs_hint = collect_text_tokens(current_view.get('progress_evidence_refs'))
    if phase_hint:
        remediation['phase_hint'] = phase_hint
    if summary_hint:
        remediation['summary_hint'] = summary_hint
    if next_step_hint:
        remediation['next_step_hint'] = next_step_hint
    if blockers_hint:
        remediation['blockers_hint'] = blockers_hint
    if owned_paths_hint:
        remediation['owned_paths_hint'] = owned_paths_hint
    if evidence_refs_hint:
        remediation['evidence_refs_hint'] = evidence_refs_hint
    return remediation


def _sync_state_followups(sync_state: Dict[str, object]) -> List[Dict[str, object]]:
    return _mapping_list(sync_state.get('followups'))


def _stale_progress_summary(agent_view: Dict[str, object]) -> str:
    progress_age_seconds = normalize_int(agent_view.get('progress_age_seconds'))
    if progress_age_seconds > 0:
        return f'publishing stale progress; last live progress update was {progress_age_seconds} seconds ago'
    return 'publishing stale progress; fresh live progress has not been published'


def _diagnostic_remediation(blocking_reasons: List[str]) -> List[Dict[str, object]]:
    if not blocking_reasons:
        return []
    return [
        {
            'tool': 'control_plane_doctor',
            'json_lines': False,
            'message': 'Inspect kernel-convergence diagnostics before retrying.',
        }
    ]


def _mutation_preflight_message(*, action_label: str, blocked: bool) -> str:
    if blocked:
        return f'Kernel convergence preflight blocked {action_label}.'
    return f'Kernel convergence preflight satisfied for {action_label}.'
