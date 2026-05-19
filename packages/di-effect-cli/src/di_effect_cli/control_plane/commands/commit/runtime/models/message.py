"""Commit message data contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ResolvedCommitMessage:
    """Rendered commit message and associated JSON context."""

    subject: str
    body: str
    json_context: dict[str, Any]
