"""Sync-state reason and status rules.

Responsibility: map convergence and selected-agent facts into ordered sync-state reasons/status.
Usage: import from sync-state guidance when deriving the machine state contract.
Boundary: declarative rule evaluation only; no payload assembly or follow-up construction.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _has_mcp_runtime_drift,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _has_peer_head_drift,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _has_repo_local_mcp_drift,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.types import (
    _SyncStateReasonRule,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.types import (
    _SyncStateStatusRule,
)
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_SYNC_STATE_REASON_RULES = (
    _SyncStateReasonRule(
        'peer-head-drift',
        0,
        refresh_required=True,
        applies=lambda convergence, *_: _has_peer_head_drift(convergence),
    ),
    _SyncStateReasonRule(
        'mcp-runtime-drift',
        1,
        refresh_required=True,
        applies=lambda convergence, *_: _has_mcp_runtime_drift(convergence),
    ),
    _SyncStateReasonRule(
        'repo-local-mcp-drift',
        2,
        refresh_required=True,
        applies=lambda convergence, *_: _has_repo_local_mcp_drift(convergence),
    ),
    _SyncStateReasonRule(
        'selected-agent-unread',
        3,
        refresh_required=True,
        applies=lambda _convergence, selected_agent, *_: (
            _observation_state(selected_agent) == 'lagging'
        ),
    ),
    _SyncStateReasonRule(
        'selected-agent-directive-drift',
        4,
        refresh_required=True,
        applies=lambda convergence, selected_agent, *_: _selected_agent_directive_drift(
            convergence,
            selected_agent,
        ),
    ),
    _SyncStateReasonRule(
        'selected-agent-missing-heartbeat',
        5,
        refresh_required=True,
        applies=lambda _convergence, selected_agent, base_selected_agent, base_agent_known: (
            _base_observation_state(base_selected_agent) == 'missing-heartbeat'
            if base_agent_known
            else bool(text_token(selected_agent.get('agent_id')))
        ),
    ),
    _SyncStateReasonRule(
        'selected-agent-stale-heartbeat',
        6,
        refresh_required=True,
        applies=lambda _convergence, _selected_agent, base_selected_agent, base_agent_known: (
            base_agent_known and _base_observation_state(base_selected_agent) == 'stale-heartbeat'
        ),
    ),
    _SyncStateReasonRule(
        'selected-agent-stale-progress',
        7,
        refresh_required=False,
        applies=lambda _convergence, selected_agent, *_: bool(selected_agent.get('progress_stale')),
    ),
)
_SYNC_STATE_STATUS_RULES = (
    _SyncStateStatusRule('peer-head-drift', 'blocked', ('peer-head-drift',)),
    _SyncStateStatusRule('mcp-runtime-drift', 'blocked', ('mcp-runtime-drift',)),
    _SyncStateStatusRule('repo-local-mcp-drift', 'blocked', ('repo-local-mcp-drift',)),
    _SyncStateStatusRule('needs-observe', 'stale', ('selected-agent-unread',)),
    _SyncStateStatusRule(
        'needs-pulse',
        'stale',
        (
            'selected-agent-missing-heartbeat',
            'selected-agent-stale-heartbeat',
            'selected-agent-directive-drift',
            'selected-agent-stale-progress',
        ),
    ),
)

# ============================================================================
# Public API
# ============================================================================


def sync_state_reasons(
    convergence: dict[str, object],
    *,
    selected_agent: dict[str, object],
    base_selected_agent: dict[str, object],
    base_agent_known: bool,
) -> list[str]:
    """Return ordered sync-state reasons for the selected projection context."""
    reasons = [
        rule.reason
        for rule in _SYNC_STATE_REASON_RULES
        if rule.applies(convergence, selected_agent, base_selected_agent, base_agent_known)
    ]
    return _sort_reasons(reasons)


def sync_state_state_status(reasons: list[str]) -> tuple[str, str]:
    """Return the primary sync-state and status for ordered reasons."""
    reason_set = set(reasons)
    for rule in _SYNC_STATE_STATUS_RULES:
        if any(reason in reason_set for reason in rule.reasons):
            return rule.state, rule.status
    return 'current', 'current'


def sync_state_refresh_required(reasons: list[str]) -> bool:
    """Return whether any reason requires a local refresh."""
    reason_set = set(reasons)
    return any(
        rule.refresh_required for rule in _SYNC_STATE_REASON_RULES if rule.reason in reason_set
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _sort_reasons(reasons: object) -> list[str]:
    tokens = list_tokens(reasons)
    order = {rule.reason: rule.order for rule in _SYNC_STATE_REASON_RULES}
    return sorted(tokens, key=lambda item: order.get(item, 99))


def _observation_state(selected_agent: dict[str, object]) -> str:
    return text_token(selected_agent.get('observation_state'))


def _base_observation_state(base_selected_agent: dict[str, object]) -> str:
    return text_token(base_selected_agent.get('observation_state'))


def _selected_agent_directive_drift(
    convergence: dict[str, object],
    selected_agent: dict[str, object],
) -> bool:
    changed_scope = mapping_payload(convergence.get('changed_scope'))
    expected_id = text_token(changed_scope.get('directive_id'))
    expected_revision = int_token(changed_scope.get('directive_revision'))
    if not expected_id or expected_revision <= 0:
        return False
    if not text_token(selected_agent.get('agent_id')):
        return False
    current_id = text_token(selected_agent.get('directive_id'))
    current_revision = int_token(selected_agent.get('directive_revision'))
    if not current_id and current_revision <= 0:
        return False
    return current_id != expected_id or current_revision != expected_revision
