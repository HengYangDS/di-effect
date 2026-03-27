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

import di_effect_compat.attrs as attrs  # noqa: PLR0402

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

    Attributes:
        configured (bool): Whether logging has already been configured.
        auto_configure (bool): Whether helpers may auto-configure logging.
        default_config (Optional[Dict[str, Any]]): Default config payload for auto-configuration.
    """

    configured: bool = False
    auto_configure: bool = True
    default_config: Optional[Dict[str, Any]] = None


# ============================================================================
# Module State
# ============================================================================

_state = _LoggingState()
