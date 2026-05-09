"""Sync-state declarative rule models.

Responsibility: define immutable rule records used by sync-state projection modules.
Usage: import inside the sync-state package when declaring reason, status, or follow-up rules.
Boundary: data model only; no projection execution or domain branching.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_ReasonPredicate = Callable[[Dict[str, object], Dict[str, object], Dict[str, object], bool], bool]
_FollowupFactory = Callable[[Dict[str, object], Dict[str, object]], List[Dict[str, object]]]
_LocalFollowupFactory = Callable[[Dict[str, object], str], Dict[str, object]]

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SyncStateReasonRule:
    """One declarative sync-state reason rule."""

    reason: str
    order: int
    refresh_required: bool
    applies: _ReasonPredicate


@frozen
class _SyncStateStatusRule:
    """One declarative state/status projection rule."""

    state: str
    status: str
    reasons: Tuple[str, ...]


@frozen
class _SyncStateStructuralFollowupRule:
    """One declarative structural follow-up projection rule."""

    reason: str
    build: _FollowupFactory


@frozen
class _SyncStateLocalFollowupRule:
    """One declarative selected-agent follow-up projection rule."""

    reason: str
    build: _LocalFollowupFactory
