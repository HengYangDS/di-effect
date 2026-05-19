"""Commit mutation state contracts."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import define

# ============================================================================
# Public API
# ============================================================================


@define
class CommitMutationRuntime:
    """Mutable state for side effects emitted during commit execution."""

    dirty: bool = False
