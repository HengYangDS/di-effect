"""Mutable logging state container.

Responsibility: Hold shared logging state across helpers so configuration stays coherent.
Usage: Internal module state for logging helpers.
Boundary: No public API.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional

from di_effect_compat import attrs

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
    auto_configure: bool = True
    default_config: Optional[Dict[str, Any]] = None


# ============================================================================
# Module State
# ============================================================================

_state = _LoggingState()
