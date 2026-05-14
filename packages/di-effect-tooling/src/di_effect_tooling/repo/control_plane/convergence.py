"""Canonical control-plane convergence signal helpers.

Responsibility: own the repo-level signals that decide whether convergence-sensitive gates should
activate for a checkout.
Usage: import from CLI convergence/read-model boundaries that need the semantic gate predicate.
Boundary: pure projection and gate-signal evaluation only; file IO and process inspection stay in
caller-specific owners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import activation_skill_names
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_PLANE_DIRECTIVE_ID = 'repo.command_plane_convergence'
_KERNEL_CONVERGENCE_SKILL = 'kernel-convergence'
_CONTROL_PLANE_SYNC_COMMAND = build_command_plane_tool_text(
    'control-plane.sync-state',
    '--json-lines',
)
_FAIL_CLOSED_READINESS_STATES = (
    'stale_peer_head',
    'stale_mcp_server',
    'current_worktree_mutation_disabled',
    'peer_dirty_worktree',
    'current_worktree_directive_drift',
)

# ============================================================================
# Public API
# ============================================================================


def convergence_gate_required(payload: Mapping[str, Any]) -> bool:
    """Return whether repo-local convergence gates should activate for one payload."""
    current_checkout = _mapping_payload(payload.get('current_checkout'))
    checkout_kind = text_token(current_checkout.get('checkout_kind'))
    changed_scope = _mapping_payload(payload.get('changed_scope'))
    summary = _mapping_payload(payload.get('summary'))
    current_skill_names = list(activation_skill_names(changed_scope))
    governance_facts = _mapping_payload(changed_scope.get('governance_facts'))
    current_directive_id = text_token(
        changed_scope.get('directive_id') or governance_facts.get('directive_id')
    )
    peer_payload = _mapping_payload(payload.get('peers'))
    peer_agents = mapping_sequence(peer_payload.get('agents'))
    peer_signals = any(
        isinstance(peer, Mapping)
        and (
            _KERNEL_CONVERGENCE_SKILL in activation_skill_names(peer)
            or text_token(peer.get('directive_id')) == _COMMAND_PLANE_DIRECTIVE_ID
        )
        for peer in peer_agents
    )
    current_signals = (
        _KERNEL_CONVERGENCE_SKILL in current_skill_names
        or current_directive_id == _COMMAND_PLANE_DIRECTIVE_ID
    )
    linked_peer_coordination = (
        checkout_kind == 'linked' and int_token(summary.get('tracked_peers')) > 0
    )
    return current_signals or peer_signals or linked_peer_coordination


def convergence_remediation(convergence: object) -> List[Dict[str, Any]]:
    """Return one stable top-level remediation list from a convergence payload."""
    payload = _mapping_payload(convergence)
    repo_local_mcp = _mapping_payload(payload.get('repo_local_mcp'))
    return [_mapping_payload(item) for item in mapping_sequence(repo_local_mcp.get('remediation'))]


def convergence_action_gate(convergence: object, *, action_label: str) -> Dict[str, Any]:
    """Return one fail-closed mutation gate when convergence prerequisites are missing."""
    payload = _mapping_payload(convergence)
    readiness = convergence_readiness(payload)
    readiness_state = text_token(readiness.get('state'))
    if readiness.get('blocked') and readiness_state in _FAIL_CLOSED_READINESS_STATES:
        normalized_action = text_token(action_label) or 'operation'
        message = '{}; refusing {}.'.format(readiness['message'], normalized_action)
        return {
            'action': normalized_action,
            'status': 'blocked',
            'blocked': True,
            'message': message,
            'blocking_reasons': [message],
            'remediation': readiness.get('remediation') or convergence_remediation(payload),
            'error': message,
        }
    repo_local_mcp = _mapping_payload(payload.get('repo_local_mcp'))
    if not repo_local_mcp:
        return _convergence_gate_ok()
    if not bool(repo_local_mcp.get('repair_required')):
        return _convergence_gate_ok()
    if not convergence_gate_required(payload):
        return _convergence_gate_ok()
    missing_clients = text_tokens(repo_local_mcp.get('missing_clients'), split_commas=True)
    drifted_clients = text_tokens(repo_local_mcp.get('drifted_clients'), split_commas=True)
    blocked_clients = text_tokens(
        list(missing_clients) + list(drifted_clients),
        split_commas=True,
    )
    if not blocked_clients:
        return _convergence_gate_ok()
    normalized_action = text_token(action_label) or 'operation'
    if drifted_clients and not missing_clients:
        message = (
            'Repo-local MCP config drifted for {}; refusing {} until local agentic clients are '
            're-projected to the current checkout.'
        ).format(', '.join(drifted_clients), normalized_action)
    elif missing_clients and drifted_clients:
        message = (
            'Repo-local MCP config missing or drifted for {}; refusing {} until local '
            'agentic clients are projected to the current checkout.'
        ).format(', '.join(blocked_clients), normalized_action)
    else:
        message = (
            'Repo-local MCP config missing for {}; refusing {} until local agentic clients are '
            'projected to the current checkout.'
        ).format(', '.join(missing_clients), normalized_action)
    return {
        'action': normalized_action,
        'status': 'blocked',
        'blocked': True,
        'message': message,
        'blocking_reasons': [message],
        'remediation': convergence_remediation(payload),
        'error': message,
    }


def convergence_readiness(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Return the strongest machine-readable convergence readiness state."""
    summary = _mapping_payload(payload.get('summary'))
    stale_head_peers = int_token(summary.get('stale_head_peers'))
    if stale_head_peers:
        message = 'Peer agent checkout HEAD drift detected for {} active session{}'.format(
            stale_head_peers,
            '' if stale_head_peers == 1 else 's',
        )
        return {
            'state': 'stale_peer_head',
            'blocked': True,
            'message': message,
            'remediation': [
                {
                    'tool': 'control_plane_observe',
                    'message': 'Ask stale peers to observe or pulse from the current checkout HEAD.',
                }
            ],
        }
    mcp_runtime = _mapping_payload(payload.get('mcp_runtime'))
    stale_servers = int_token(mcp_runtime.get('stale_servers'))
    if stale_servers:
        message = 'MCP server checkout HEAD drift detected for {} server process{}'.format(
            stale_servers,
            '' if stale_servers == 1 else 'es',
        )
        return {
            'state': 'stale_mcp_server',
            'blocked': True,
            'message': message,
            'remediation': [
                {
                    'tool': 'restart_mcp_server',
                    'restart_required': True,
                    'message': 'Reconnect or restart stale MCP server processes.',
                }
            ],
        }
    current_mutation_disabled = _current_worktree_mutation_disabled(payload)
    if current_mutation_disabled:
        message = _current_worktree_mutation_disabled_message(current_mutation_disabled)
        recovery_command = (
            text_token(current_mutation_disabled.get('mutation_disabled_recovery_command'))
            or _CONTROL_PLANE_SYNC_COMMAND
        )
        return {
            'state': 'current_worktree_mutation_disabled',
            'blocked': True,
            'message': message,
            'remediation': [
                {
                    'kind': 'reinitialize-control-plane-runtime',
                    'severity': 'action',
                    'tool': 'control_plane_init',
                    'command': recovery_command,
                    'message': 'Reinitialize this checkout before mutation.',
                }
            ],
        }
    peer_dirty_worktrees = _peer_dirty_worktrees(payload)
    if peer_dirty_worktrees:
        message = _peer_dirty_worktree_message(peer_dirty_worktrees)
        return {
            'state': 'peer_dirty_worktree',
            'blocked': True,
            'message': message,
            'remediation': [
                {
                    'tool': 'control_plane_status',
                    'message': 'Close out, hand off, or explicitly coordinate dirty peer worktrees before mutation.',
                }
            ],
        }
    current_directive_drift = _current_worktree_directive_drift(payload)
    if current_directive_drift:
        message = _current_worktree_directive_drift_message(current_directive_drift)
        return {
            'state': 'current_worktree_directive_drift',
            'blocked': True,
            'message': message,
            'remediation': [
                {
                    'kind': 'sync-active-directive',
                    'severity': 'action',
                    'tool': 'control_plane_sync',
                    'command': _CONTROL_PLANE_SYNC_COMMAND,
                    'message': (
                        'Re-project the active directive from the current checkout before mutation.'
                    ),
                }
            ],
        }
    repo_local_mcp = _mapping_payload(payload.get('repo_local_mcp'))
    if bool(repo_local_mcp.get('repair_required')):
        return {
            'state': text_token(repo_local_mcp.get('status')) or 'mcp_projection_drift',
            'blocked': True,
            'message': 'Repo-local MCP projection is not current',
            'remediation': convergence_remediation(payload),
        }
    return {
        'state': 'ready',
        'blocked': False,
        'message': 'Kernel convergence ready.',
        'remediation': [],
    }


def convergence_action_error(convergence: object, *, action_label: str) -> str:
    """Return one user-facing convergence gate error string, if present."""
    return str(convergence_action_gate(convergence, action_label=action_label).get('error') or '')


def focus_convergence_gate(convergence: object, *, task_id: str) -> Dict[str, Any]:
    """Return one fail-closed focus gate when convergence prerequisites are missing."""
    return convergence_action_gate(
        convergence,
        action_label=(
            f'focus recommendation for task {task_id}'
            if text_token(task_id)
            else 'focus recommendation'
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _convergence_gate_ok() -> Dict[str, Any]:
    return {
        'action': '',
        'status': 'ok',
        'blocked': False,
        'message': '',
        'blocking_reasons': [],
        'remediation': [],
        'error': '',
    }


def _mapping_payload(value: object) -> Dict[str, Any]:
    return dict(mapping_or_empty(value))


def _current_worktree_directive_drift(payload: Mapping[str, Any]) -> Dict[str, Any]:
    worktree_intent = _mapping_payload(payload.get('worktree_intent'))
    for row in mapping_sequence(worktree_intent.get('worktrees')):
        if bool(row.get('current')) and bool(row.get('directive_drift')):
            return _mapping_payload(row)
    summary = _mapping_payload(worktree_intent.get('summary'))
    if int_token(summary.get('current_directive_drift_worktrees')):
        return {'name': 'current worktree', 'directive_drift': True, 'current': True}
    return {}


def _current_worktree_mutation_disabled(payload: Mapping[str, Any]) -> Dict[str, Any]:
    worktree_intent = _mapping_payload(payload.get('worktree_intent'))
    for row in mapping_sequence(worktree_intent.get('worktrees')):
        if bool(row.get('current')) and bool(row.get('mutation_disabled')):
            return _mapping_payload(row)
    summary = _mapping_payload(worktree_intent.get('summary'))
    if int_token(summary.get('current_mutation_disabled_worktrees')):
        return {'name': 'current worktree', 'mutation_disabled': True, 'current': True}
    return {}


def _current_worktree_mutation_disabled_message(row: Mapping[str, Any]) -> str:
    label = _worktree_label(row)
    reason = text_token(row.get('mutation_disabled_reason'))
    marker = text_token(row.get('mutation_disabled_marker'))
    detail_parts = []
    if reason:
        detail_parts.append(reason)
    if marker:
        detail_parts.append(f'marker {marker}')
    detail = ': {}'.format('; '.join(detail_parts)) if detail_parts else ''
    return f'Current worktree mutation disabled for {label}{detail}'


def _peer_dirty_worktrees(payload: Mapping[str, Any]) -> List[Dict[str, Any]]:
    worktree_intent = _mapping_payload(payload.get('worktree_intent'))
    return [
        _mapping_payload(row)
        for row in mapping_sequence(worktree_intent.get('worktrees'))
        if bool(row.get('dirty')) and not bool(row.get('current'))
    ]


def _peer_dirty_worktree_message(rows: List[Dict[str, Any]]) -> str:
    count = len(rows)
    labels = [_worktree_label(row) for row in rows[:3]]
    suffix = ''
    if count > len(labels):
        suffix = f', +{count - len(labels)} more'
    return 'Peer worktree dirty changes detected in {}; refusing mutation until coordination is closed.'.format(
        ', '.join(labels) + suffix
    )


def _current_worktree_directive_drift_message(row: Mapping[str, Any]) -> str:
    label = _worktree_label(row)
    tracked = _directive_label(row.get('tracked_directive'))
    runtime = _directive_label(row.get('runtime_directive')) or 'missing runtime projection'
    if tracked:
        return f'Current worktree runtime directive drift detected for {label}: tracked {tracked}, runtime {runtime}'
    return f'Current worktree runtime directive drift detected for {label}'


def _worktree_label(row: Mapping[str, Any]) -> str:
    name = text_token(row.get('name')) or 'current worktree'
    branch = text_token(row.get('branch'))
    return f'{name}@{branch}' if branch else name


def _directive_label(value: object) -> str:
    directive = _mapping_payload(value)
    directive_id = text_token(directive.get('directive_id'))
    revision = int_token(directive.get('revision'))
    if directive_id and revision:
        return f'{directive_id}@r{revision}'
    if directive_id:
        return directive_id
    if revision:
        return f'r{revision}'
    return ''
