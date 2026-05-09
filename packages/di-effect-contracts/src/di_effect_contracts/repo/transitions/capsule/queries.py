"""Transition capsule query helpers.

Responsibility: derive handoff and closeout status from normalized transition capsules.
Usage: import from state projection and handoff surfaces that inspect capsule readiness.
Boundary: query helpers only; normalization and builder logic live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from .fields import TRANSITION_CAPSULE_CLOSEOUT_REQUIRED_FIELDS
from .fields import TRANSITION_CAPSULE_LIST_FIELDS
from .normalization import resolve_handoff_json_ref_fields
from .normalization import resolve_transition_capsule_snapshot

# ============================================================================
# Public API
# ============================================================================


def transition_capsule_has_handoff(source: object) -> bool:
    """Return whether one source carries handoff continuity semantics."""
    if resolve_handoff_json_ref_fields(source):
        return True
    capsule = resolve_transition_capsule_snapshot(source)
    return bool(str(capsule.get('next_action') or '').strip())


def transition_capsule_closeout_gaps(source: object) -> List[str]:
    """Return missing closeout-contract fields for one normalized transition capsule."""
    capsule = resolve_transition_capsule_snapshot(source)
    gaps: List[str] = []
    for field in TRANSITION_CAPSULE_CLOSEOUT_REQUIRED_FIELDS:
        value = capsule.get(field)
        if field in TRANSITION_CAPSULE_LIST_FIELDS:
            if value:
                continue
        elif str(value or '').strip():
            continue
        gaps.append(field)
    return gaps


def transition_capsule_closeout_ready(source: object) -> bool:
    """Return whether one capsule carries the full closeout contract."""
    return not transition_capsule_closeout_gaps(source)
