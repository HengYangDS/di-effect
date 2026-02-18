"""Mutable logging state container.

Responsibility: Hold shared logging state across helpers so configuration stays coherent.
Usage: Internal module state for logging helpers.
Boundary: No public API.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat import attrs
from di_effect_stdlib.logging._shared import _get_current_pid
from di_effect_stdlib.logging._shared import _get_node_name

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


@attrs.define
class _LoggingState:
    """Encapsulated logging configuration state.

    Benefits:
    - Easier to test (can reset state between tests)
    - Clear ownership of mutable state
    - Single source of truth for logging configuration
    """

    configured: bool = False
    node: str = attrs.field(factory=_get_node_name)
    pid: int = attrs.field(factory=_get_current_pid)


# ============================================================================
# Module State
# ============================================================================

_state = _LoggingState()
