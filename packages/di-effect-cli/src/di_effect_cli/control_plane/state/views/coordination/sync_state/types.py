"""Sync-state declarative rule models.

Responsibility: define immutable rule records used by sync-state projection modules.
Usage: import inside the sync-state package when declaring reason, status, or follow-up rules.
Boundary: data model only; no projection execution or domain branching.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_ReasonPredicate = Callable[[dict[str, object], dict[str, object], dict[str, object], bool], bool]
_FollowupFactory = Callable[[dict[str, object], dict[str, object]], list[dict[str, object]]]
_LocalFollowupFactory = Callable[[dict[str, object], str], dict[str, object]]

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
    reasons: tuple[str, ...]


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
