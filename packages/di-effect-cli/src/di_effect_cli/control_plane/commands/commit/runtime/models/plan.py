"""Commit plan data contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class LockedCommitPlan:
    """Commit plan resolved while holding the repository git lock."""

    plan_data: dict[str, Any]
    branch_name: str
    push_deferred_reason: str
