"""Sync-state guidance and follow-up projection.

Responsibility: turn ordered sync-state reasons into message, focus, and follow-up payloads.
Usage: import from sync-state payload assembly after selected-agent facts are known.
Boundary: no event tokening or poll protocol; this module only explains and remediates state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    explicit_progress_pulse_followup_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    observe_followup_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    silent_pulse_followup_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.scope import (
    observation_followup_scope,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _mcp_runtime_message,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _repo_local_clients,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import _stale_peer_agents
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _stale_server_names,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.rules import sync_state_reasons
from di_effect_cli.control_plane.state.views.coordination.sync_state.rules import (
    sync_state_refresh_required,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.rules import (
    sync_state_state_status,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.types import (
    _SyncStateLocalFollowupRule,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.types import (
    _SyncStateStructuralFollowupRule,
)
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.control_plane.convergence import convergence_readiness
from di_effect_tooling.repo.control_plane.convergence import convergence_remediation

# ============================================================================
# Public API
# ============================================================================


def sync_state_guidance_payload(
    convergence: Dict[str, object],
    *,
    selected_agent: Dict[str, object],
    base_selected_agent: Dict[str, object],
    base_agent_known: bool,
) -> Dict[str, object]:
    """Return status, reason, focus, and follow-up guidance for one sync-state payload."""
    readiness = convergence.get('readiness')
    readiness = (
        dict(readiness) if isinstance(readiness, dict) else convergence_readiness(convergence)
    )
    reasons = sync_state_reasons(
        convergence,
        selected_agent=selected_agent,
        base_selected_agent=base_selected_agent,
        base_agent_known=base_agent_known,
    )
    state, status = sync_state_state_status(reasons)
    return {
        'status': status,
        'state': state,
        'blocked': status == 'blocked',
        'refresh_required': sync_state_refresh_required(reasons),
        'reasons': reasons,
        'message': _message(
            state,
            reasons=reasons,
            readiness=readiness,
            selected_agent=selected_agent,
        ),
        'focus': _focus(convergence, selected_agent=selected_agent, reasons=reasons),
        'followups': _followups(
            convergence,
            selected_agent=selected_agent,
            reasons=reasons,
            readiness=readiness,
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _message(
    state: str,
    *,
    reasons: List[str],
    readiness: Dict[str, object],
    selected_agent: Dict[str, object],
) -> str:
    if state == 'current':
        return 'Sync state current.'
    if state in ('peer-head-drift', 'mcp-runtime-drift', 'repo-local-mcp-drift'):
        return text_token(readiness.get('message')) or 'Kernel convergence is not ready.'
    if 'selected-agent-unread' in reasons:
        return text_token(selected_agent.get('observation_summary')) or (
            'Selected agent has unread coordination updates.'
        )
    if any(
        reason in reasons
        for reason in ('selected-agent-missing-heartbeat', 'selected-agent-stale-heartbeat')
    ):
        return text_token(selected_agent.get('observation_summary')) or (
            'Selected agent heartbeat is not current.'
        )
    if 'selected-agent-directive-drift' in reasons:
        return 'Selected agent has not acknowledged the active directive revision.'
    progress_age_seconds = int_token(selected_agent.get('progress_age_seconds'))
    if progress_age_seconds > 0:
        return f'Selected agent live progress is stale ({progress_age_seconds}s).'
    return 'Selected agent live progress is stale.'


def _focus(
    convergence: Dict[str, object],
    *,
    selected_agent: Dict[str, object],
    reasons: List[str],
) -> Dict[str, object]:
    local_reasons = [reason for reason in reasons if reason.startswith('selected-agent-')]
    agent_id = text_token(selected_agent.get('agent_id'))
    scope = observation_followup_scope(selected_agent) if agent_id and local_reasons else {}
    owned_paths = (
        list_tokens(selected_agent.get('progress_owned_paths'))
        if 'selected-agent-stale-progress' in reasons
        else []
    )
    return {
        'agents': collect_value_tokens(
            [agent_id] if agent_id and local_reasons else [],
            _stale_peer_agents(convergence) if 'peer-head-drift' in reasons else [],
        ),
        'task_ids': list(scope.get('task_ids') or []),
        'context_refs': list(scope.get('context_refs') or []),
        'owned_paths': owned_paths,
        'clients': _repo_local_clients(convergence),
        'servers': _stale_server_names(convergence),
    }


def _followups(
    convergence: Dict[str, object],
    *,
    selected_agent: Dict[str, object],
    reasons: List[str],
    readiness: Dict[str, object],
) -> List[Dict[str, object]]:
    followups = _structural_followups(convergence, reasons=reasons, readiness=readiness)
    followups.extend(_local_followups(selected_agent, reasons=reasons))
    return followups


def _structural_followups(
    convergence: Dict[str, object],
    *,
    reasons: List[str],
    readiness: Dict[str, object],
) -> List[Dict[str, object]]:
    reason_set = set(reasons)
    followups: List[Dict[str, object]] = []
    context: Dict[str, object] = {'readiness': readiness}
    for rule in _STRUCTURAL_FOLLOWUP_RULES:
        if rule.reason not in reason_set:
            continue
        followups.extend(rule.build(convergence, context))
    return followups


def _local_followups(
    selected_agent: Dict[str, object],
    *,
    reasons: List[str],
) -> List[Dict[str, object]]:
    reason_set = set(reasons)
    return [
        rule.build(selected_agent, rule.reason)
        for rule in _LOCAL_FOLLOWUP_RULES
        if rule.reason in reason_set
    ]


def _priority_for_severity(severity: object) -> str:
    severity_label = text_token(severity)
    if severity_label == 'notice':
        return 'notice'
    return 'required'


def _peer_head_followups(
    convergence: Dict[str, object],
    context: Dict[str, object],
) -> List[Dict[str, object]]:
    readiness = _readiness(context)
    followup: Dict[str, object] = {
        'kind': 'refresh-peer-head',
        'priority': 'required',
        'reason': 'peer-head-drift',
        'message': text_token(readiness.get('message'))
        or 'Peer agent checkout HEAD drift detected.',
    }
    stale_peer_agents = _stale_peer_agents(convergence)
    if stale_peer_agents:
        followup['agent_ids'] = stale_peer_agents
    return [followup]


def _mcp_runtime_followups(
    convergence: Dict[str, object],
    context: Dict[str, object],
) -> List[Dict[str, object]]:
    readiness = _readiness(context)
    followup: Dict[str, object] = {
        'kind': 'restart-mcp-server',
        'priority': 'required',
        'reason': 'mcp-runtime-drift',
        'tool': 'restart_mcp_server',
        'restart_required': True,
        'message': _mcp_runtime_message(convergence, readiness=readiness),
    }
    stale_server_names = _stale_server_names(convergence)
    if stale_server_names:
        followup['server_names'] = stale_server_names
    return [followup]


def _repo_local_mcp_followups(
    convergence: Dict[str, object],
    _context: Dict[str, object],
) -> List[Dict[str, object]]:
    followups: List[Dict[str, object]] = []
    for item in convergence_remediation(convergence):
        payload = dict(item)
        payload['priority'] = _priority_for_severity(payload.get('severity'))
        payload['reason'] = 'repo-local-mcp-drift'
        if not text_token(payload.get('kind')):
            payload['kind'] = 'sync-repo-local-mcp'
        followups.append(payload)
    return followups


def _observe_followup(
    selected_agent: Dict[str, object],
    reason: str,
) -> Dict[str, object]:
    return observe_followup_payload(selected_agent, reasons=[reason])


def _silent_pulse_followup(
    selected_agent: Dict[str, object],
    reason: str,
) -> Dict[str, object]:
    return silent_pulse_followup_payload(
        agent_id=text_token(selected_agent.get('agent_id')),
        reasons=[reason],
    )


def _progress_pulse_followup(
    selected_agent: Dict[str, object],
    reason: str,
) -> Dict[str, object]:
    return explicit_progress_pulse_followup_payload(selected_agent, reasons=[reason])


def _readiness(context: Dict[str, object]) -> Dict[str, object]:
    return mapping_payload(context.get('readiness'))


# ============================================================================
# Module State
# ============================================================================

_STRUCTURAL_FOLLOWUP_RULES = (
    _SyncStateStructuralFollowupRule('peer-head-drift', _peer_head_followups),
    _SyncStateStructuralFollowupRule('mcp-runtime-drift', _mcp_runtime_followups),
    _SyncStateStructuralFollowupRule('repo-local-mcp-drift', _repo_local_mcp_followups),
)
_LOCAL_FOLLOWUP_RULES = (
    _SyncStateLocalFollowupRule('selected-agent-unread', _observe_followup),
    _SyncStateLocalFollowupRule('selected-agent-missing-heartbeat', _silent_pulse_followup),
    _SyncStateLocalFollowupRule('selected-agent-stale-heartbeat', _silent_pulse_followup),
    _SyncStateLocalFollowupRule('selected-agent-directive-drift', _silent_pulse_followup),
    _SyncStateLocalFollowupRule('selected-agent-stale-progress', _progress_pulse_followup),
)
