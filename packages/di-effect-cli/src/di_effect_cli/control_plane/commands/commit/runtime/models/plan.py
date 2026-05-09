"""Commit plan data contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class LockedCommitPlan:
    """Commit plan resolved while holding the repository git lock."""

    plan_data: Dict[str, Any]
    branch_name: str
    push_deferred_reason: str
