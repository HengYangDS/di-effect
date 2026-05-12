"""Closeout state primitives.

Responsibility: classify closeout debt from already-resolved continuity facts.
Usage: import from closeout read-models that must agree on close-first state semantics.
Boundary: pure state classification only; no filesystem, snapshot, or task selection IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_closeout_gaps
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_CLOSEOUT_STATE_LABELS = {
    'tail-close-debt': 'tail-close debt',
    'break-glass-debt': 'break-glass debt',
    'closeout-gap': 'closeout residue',
    'handoff-ready': 'handoff ready',
    'live-unreplayed': 'live unreplayed',
}
_CLOSEOUT_STATE_HINTS = {
    'handoff-ready': (
        'Resume the recorded handoff plan, run the proof closure, and close the task before '
        'opening new scope.'
    ),
    'closeout-gap': (
        'Fill the missing handoff closeout contract, run the recorded proof, and close the '
        'task before opening new scope.'
    ),
    'break-glass-debt': 'Close or release the active forced lease before opening new scope.',
    'tail-close-debt': (
        'Finish the recorded handoff closeout contract and clear the active forced lease before '
        'opening new scope.'
    ),
    'live-unreplayed': 'Replay or release the live execution before opening same-owner scope.',
}
_CLOSEOUT_STATE_ORDER = {
    'tail-close-debt': 0,
    'break-glass-debt': 1,
    'closeout-gap': 2,
    'handoff-ready': 3,
    'live-unreplayed': 4,
}

# ============================================================================
# Public API
# ============================================================================


def closeout_state_payload(
    transition_capsule: object,
    *,
    handoff_ready: bool,
    break_glass_active: bool = False,
    live_unreplayed: bool = False,
) -> Dict[str, object]:
    """Return canonical closeout state fields for resolved continuity facts."""
    closeout_gap_fields = (
        transition_capsule_closeout_gaps(transition_capsule) if handoff_ready else []
    )
    state = _closeout_state(
        handoff_ready=handoff_ready,
        break_glass_active=break_glass_active,
        closeout_gap_fields=closeout_gap_fields,
        live_unreplayed=live_unreplayed,
    )
    if not state:
        return {}
    payload: Dict[str, object] = {
        'state': state,
        'label': _CLOSEOUT_STATE_LABELS[state],
        'operator_hint': _CLOSEOUT_STATE_HINTS[state],
        'priority_kinds': _closeout_priority_kinds(
            handoff_ready=handoff_ready,
            break_glass_active=break_glass_active,
            closeout_gap_fields=closeout_gap_fields,
        ),
        'handoff_ready': bool(handoff_ready),
        'closeout_ready': bool(handoff_ready and not closeout_gap_fields),
        'closeout_gap_fields': closeout_gap_fields,
    }
    if break_glass_active:
        payload['break_glass_active'] = True
    if live_unreplayed:
        payload['live_unreplayed'] = True
    return payload


def closeout_state_sort_rank(state: object) -> int:
    """Return deterministic ordering rank for closeout state strings."""
    token = text_token(state)
    return _CLOSEOUT_STATE_ORDER.get(token, len(_CLOSEOUT_STATE_ORDER))


def continuity_handoff_ready(
    task: Mapping[str, object],
    execution: Mapping[str, object],
    *,
    handoff_json_ref: str = '',
    transition_capsule: Optional[Mapping[str, object]] = None,
) -> bool:
    """Return whether task/execution continuity represents a handoff."""
    if text_token(task.get('handoff_json_ref')):
        return True
    if text_token(execution.get('handoff_json_ref')):
        return True
    if text_token(handoff_json_ref):
        return True
    capsule = transition_capsule if isinstance(transition_capsule, MappingABC) else {}
    return text_token(capsule.get('execution_disposition')) == 'handoff'


# ============================================================================
# Private Helpers
# ============================================================================


def _closeout_state(
    *,
    handoff_ready: bool,
    break_glass_active: bool,
    closeout_gap_fields: List[str],
    live_unreplayed: bool,
) -> str:
    if handoff_ready and break_glass_active:
        return 'tail-close-debt'
    if break_glass_active:
        return 'break-glass-debt'
    if handoff_ready and closeout_gap_fields:
        return 'closeout-gap'
    if handoff_ready:
        return 'handoff-ready'
    if live_unreplayed:
        return 'live-unreplayed'
    return ''


def _closeout_priority_kinds(
    *,
    handoff_ready: bool,
    break_glass_active: bool,
    closeout_gap_fields: List[str],
) -> List[str]:
    priority_kinds: List[str] = []
    if break_glass_active:
        priority_kinds.append('break-glass')
    if handoff_ready and closeout_gap_fields:
        priority_kinds.append('closeout-gap')
    return priority_kinds
