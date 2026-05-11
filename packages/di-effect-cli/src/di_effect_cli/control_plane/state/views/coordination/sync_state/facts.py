"""Sync-state fact projection helpers.

Responsibility: normalize checkout, changed-scope, agent, peer, and drift facts for sync-state.
Usage: import inside sync-state payload, rule, and guidance modules.
Boundary: pure fact projection only; no status/rule decisions or follow-up rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.execution import project_mapping_list
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_CHECKOUT_FIELDS = projection_fields(
    ('checkout_root', 'checkout_branch', 'checkout_head_sha'),
    normalizer=text_token,
    default='',
)
_CHANGED_SCOPE_FIELDS = (
    projection_field('directive_id', normalizer=text_token, default=''),
    projection_field(
        'directive_revision',
        ('directive_revision', 'revision'),
        normalizer=int_token,
        default=0,
    ),
)
_AGENT_BASE_FIELDS = (
    *projection_fields(
        (
            'agent_id',
            'observed_event_id',
            'observed_ts',
            'last_progress_ts',
            'progress_phase',
            'progress_summary',
            'progress_next_step',
            'directive_id',
        ),
        normalizer=text_token,
        default='',
    ),
    *projection_fields(
        (
            'active_task_ids',
            'coordination_task_ids',
            'active_subject_ids',
            'active_context_refs',
            'coordination_subject_ids',
            'coordination_context_refs',
            'responsible_task_ids',
            'related_task_ids',
            'progress_blockers',
            'progress_owned_paths',
            'progress_evidence_refs',
        ),
        normalizer=list_tokens,
        default=(),
    ),
    projection_field('unread_count', normalizer=int_token, default=0),
    projection_field('progress_revision', normalizer=int_token, default=0),
    projection_field('progress_age_seconds', normalizer=int_token, default=0),
    projection_field('progress_present', normalizer=bool, default=False),
    projection_field('progress_stale', normalizer=bool, default=False),
    projection_field('directive_revision', normalizer=int_token, default=0),
)
_AGENT_FACT_FIELDS = (
    projection_field('heartbeat_present', normalizer=bool, default=False),
    projection_field('stale', normalizer=bool, default=False),
)
_PEER_HEAD_FIELDS = projection_fields(
    ('agent_id', 'checkout_head_sha', 'checkout_head_status'),
    normalizer=text_token,
    default='',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _resolved_base_awareness(
    *,
    awareness: Dict[str, object],
    snapshot_awareness: Dict[str, object],
    base_awareness: Optional[Dict[str, object]],
) -> Dict[str, object]:
    if isinstance(base_awareness, dict):
        return base_awareness
    if _has_agent_awareness(snapshot_awareness):
        return snapshot_awareness
    return awareness


def _has_agent_awareness(awareness: Dict[str, object]) -> bool:
    agents = awareness.get('agents')
    if isinstance(agents, dict):
        return any(text_token(agent_id) for agent_id in agents)
    return any(_agent_view_token(item) for item in mapping_list(agents))


def _agent_view_token(value: object) -> str:
    payload = mapping_payload(value)
    return text_token(payload.get('agent_id'))


def _selected_agent_payload(view: object) -> Dict[str, object]:
    payload = mapping_payload(view)
    if not payload:
        return {}
    selected = _agent_payload_base(payload)
    selected['observation_state'] = text_token(payload.get('observation_state'))
    return selected


def _checkout_payload(current_checkout: object) -> Dict[str, object]:
    return project_mapping(mapping_payload(current_checkout), _CHECKOUT_FIELDS)


def _changed_scope_payload(changed_scope: object) -> Dict[str, object]:
    return project_mapping(mapping_payload(changed_scope), _CHANGED_SCOPE_FIELDS)


def _agent_facts(agent_views: Dict[str, Dict[str, object]]) -> List[Dict[str, object]]:
    facts: List[Dict[str, object]] = []
    for agent_id in sorted(agent_views):
        view = agent_views.get(agent_id)
        payload = mapping_payload(view)
        if not payload:
            continue
        fact = _agent_payload_base(payload)
        fact.update(project_mapping(payload, _AGENT_FACT_FIELDS))
        facts.append(fact)
    return facts


def _agent_payload_base(view: Dict[str, object]) -> Dict[str, object]:
    return project_mapping(view, _AGENT_BASE_FIELDS)


def _peer_head_facts(convergence: Dict[str, object]) -> List[Dict[str, object]]:
    facts = project_mapping_list(_peer_agents(convergence), _PEER_HEAD_FIELDS)
    facts.sort(key=lambda item: text_token(item.get('agent_id')))
    return facts


def _has_peer_head_drift(convergence: Dict[str, object]) -> bool:
    if _stale_peer_agents(convergence):
        return True
    summary = mapping_payload(convergence.get('summary'))
    peers = mapping_payload(convergence.get('peers'))
    return bool(
        int_token(summary.get('stale_head_peers')) or int_token(peers.get('stale_head_agents'))
    )


def _peer_agents(convergence: Dict[str, object]) -> List[Dict[str, object]]:
    peers = mapping_payload(convergence.get('peers'))
    return mapping_list(peers.get('agents'))


def _stale_peer_agents(convergence: Dict[str, object]) -> List[str]:
    stale_agents: List[str] = []
    for peer in _peer_agents(convergence):
        if bool(peer.get('stale')):
            continue
        if text_token(peer.get('checkout_head_status')) != 'stale':
            continue
        agent_id = text_token(peer.get('agent_id'))
        if agent_id:
            stale_agents.append(agent_id)
    return collect_value_tokens(stale_agents)


def _has_mcp_runtime_drift(convergence: Dict[str, object]) -> bool:
    if _stale_server_names(convergence):
        return True
    mcp_runtime = mapping_payload(convergence.get('mcp_runtime'))
    return int_token(mcp_runtime.get('stale_servers')) > 0


def _stale_server_names(convergence: Dict[str, object]) -> List[str]:
    stale_servers = []
    for server in mapping_list(mapping_payload(convergence.get('mcp_runtime')).get('servers')):
        if not bool(server.get('stale')):
            continue
        server_name = text_token(server.get('server_name'))
        if server_name:
            stale_servers.append(server_name)
    return collect_value_tokens(stale_servers)


def _has_repo_local_mcp_drift(convergence: Dict[str, object]) -> bool:
    repo_local_mcp = mapping_payload(convergence.get('repo_local_mcp'))
    return bool(repo_local_mcp.get('repair_required'))


def _repo_local_clients(convergence: Dict[str, object]) -> List[str]:
    repo_local_mcp = mapping_payload(convergence.get('repo_local_mcp'))
    if not _has_repo_local_mcp_drift(convergence):
        return []
    return collect_value_tokens(
        repo_local_mcp.get('missing_clients'),
        repo_local_mcp.get('drifted_clients'),
    )


def _mcp_runtime_message(
    convergence: Dict[str, object],
    *,
    readiness: Dict[str, object],
) -> str:
    message = text_token(readiness.get('message'))
    if text_token(readiness.get('state')) == 'stale_mcp_server' and message:
        return message
    stale_server_count = len(_stale_server_names(convergence))
    if stale_server_count:
        return 'MCP server checkout HEAD drift detected for {} server process{}'.format(
            stale_server_count,
            '' if stale_server_count == 1 else 'es',
        )
    return message or 'MCP server checkout HEAD drift detected.'
