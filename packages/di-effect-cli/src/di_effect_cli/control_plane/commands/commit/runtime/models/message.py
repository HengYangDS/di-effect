"""Commit message data contracts."""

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
class ResolvedCommitMessage:
    """Rendered commit message and associated JSON context."""

    subject: str
    body: str
    json_context: Dict[str, Any]
